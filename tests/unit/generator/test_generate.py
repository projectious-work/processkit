"""The release data generator and its drift check (PK-MODEL-004)."""

from __future__ import annotations

import json
import re
import shutil
import tomllib
from pathlib import Path
from urllib.parse import urldefrag, urljoin

import jsonschema
import pytest
import yaml

from tools import generate

REPO = Path(__file__).resolve().parents[3]
DATA = REPO / "src" / "processkit" / "_data"
SPECS = ("ontology", "repository-storage", "content-kinds", "cli", "security")


@pytest.fixture()
def tree(tmp_path: Path) -> Path:
    for name in ("docs/specs", "ontology", "fixtures"):
        shutil.copytree(REPO / name, tmp_path / name)
    shutil.copy(REPO / "pyproject.toml", tmp_path / "pyproject.toml")
    assert generate.main([], tmp_path) == 0
    return tmp_path


@pytest.mark.req("PK-MODEL-004", "PK-ARCH-013")
def test_committed_outputs_have_no_drift() -> None:
    assert generate.main(["--check"], REPO) == 0


@pytest.mark.req("PK-MODEL-004")
def test_two_runs_are_byte_identical(tree: Path) -> None:
    assert generate.build(tree) == generate.build(tree)
    assert generate.main(["--check"], tree) == 0


@pytest.mark.req("PK-MODEL-004", "PK-MODEL-058")
def test_check_reports_drift(tree: Path, capsys) -> None:
    target = tree / generate.DATA / "kinds.json"
    target.write_text(target.read_text("utf-8") + " ", encoding="utf-8")
    (tree / generate.DATA / "stray.json").write_text("{}", encoding="utf-8")
    assert generate.main(["--check"], tree) == 1
    err = capsys.readouterr().err
    assert "ontology.gen.drift: src/processkit/_data/kinds.json" in err
    assert "stray.json" in err
    source = tree / "ontology" / "source" / "kinds.json"
    source.write_text(
        source.read_text("utf-8").replace('"std"', '"sd"'), encoding="utf-8"
    )
    assert generate.main(["--check"], tree) == 1


@pytest.mark.req("PK-ARCH-013")
def test_changed_frozen_file_fails(tree: Path, capsys) -> None:
    target = tree / "docs" / "specs" / "cli" / "v1" / "overview.md"
    target.write_text("changed", encoding="utf-8")
    assert generate.main(["--check"], tree) == 1
    assert (
        "frozen file docs/specs/cli/v1/overview.md" in capsys.readouterr().err
    )


@pytest.mark.req("PK-ARCH-013")
def test_same_id_with_different_bytes_fails(tree: Path) -> None:
    path = (
        tree
        / "docs/specs/content-kinds/v1/schemas/resource-metadata.schema.json"
    )
    path.write_text(path.read_text("utf-8") + "\n", encoding="utf-8")
    with pytest.raises(generate.GenerationError):
        generate.packaged_schemas(tree)


@pytest.mark.req("PK-ARCH-012")
def test_packaged_schemas_are_valid_and_closed_under_ref() -> None:
    store = {}
    for path in (DATA / "schemas").rglob("*.json"):
        schema = json.loads(path.read_text("utf-8"))
        jsonschema.Draft202012Validator.check_schema(schema)
        store[schema["$id"]] = schema
        rel = path.relative_to(DATA / "schemas").as_posix()
        assert schema["$id"] == generate.ID_BASE + rel

    def refs(node, base):
        if isinstance(node, dict):
            if isinstance(node.get("$ref"), str):
                yield urljoin(base, node["$ref"])
            for value in node.values():
                yield from refs(value, base)
        elif isinstance(node, list):
            for value in node:
                yield from refs(value, base)

    for identifier, schema in store.items():
        for ref in refs(schema, identifier):
            url, fragment = urldefrag(ref)
            node = store[url]
            for part in [p for p in fragment.split("/") if p]:
                node = node[part.replace("~1", "/").replace("~0", "~")]


@pytest.mark.req("PK-STORE-030", "PK-PROC-006")
def test_templates_and_fixtures_are_packaged_byte_identical() -> None:
    examples = REPO / "docs" / "specs" / "content-kinds" / "v1" / "examples"
    for path in examples.iterdir():
        assert (
            DATA / "templates" / path.name
        ).read_bytes() == path.read_bytes()
    fixtures = REPO / "fixtures" / "discriminators"
    names = {p.name for p in fixtures.iterdir()}
    assert len(names) == 24
    for name in names:
        packaged = DATA / "fixtures" / "discriminators" / name
        assert (packaged / "valid-1.json").is_file()
        assert (packaged / "invalid-1.json").is_file()


@pytest.mark.req("PK-MODEL-061", "PK-CONT-017", "PK-OUT-007")
def test_catalog_covers_every_code_of_the_errors_blocks() -> None:
    codes = json.loads((DATA / "diagnostics.json").read_text("utf-8"))["codes"]
    found = set()
    for spec in SPECS:
        text = (
            REPO / "docs" / "specs" / spec / "v1" / "interfaces.yaml"
        ).read_text("utf-8")
        errors = yaml.safe_load(text)["errors"]
        dumped = json.dumps(errors)
        found |= set(
            re.findall(
                r"\b(?:cli|storage|ontology|content-kinds|security)"
                r"\.[a-z][a-z0-9-]*\b",
                dumped,
            )
        )
    found = {c for c in found if not c.startswith("ontology.gen")}
    assert len(found) > 100
    assert not found - set(codes)


@pytest.mark.req("PK-OUT-010")
def test_release_is_the_semver_form_of_the_package_version() -> None:
    project = tomllib.loads((REPO / "pyproject.toml").read_text("utf-8"))
    release = json.loads((DATA / "release.json").read_text("utf-8"))
    version = project["project"]["version"]
    assert release["release"] == generate.semver_release(version)
    assert generate.semver_release("1.0.0b1.dev0") == "1.0.0-beta.1.dev.0"
    assert generate.semver_release("1.2.3") == "1.2.3"
    assert generate.semver_release("2.0.0rc2") == "2.0.0-rc.2"


@pytest.mark.req("PK-SEC-031")
def test_every_runtime_dependency_has_a_documented_row() -> None:
    project = tomllib.loads((REPO / "pyproject.toml").read_text("utf-8"))
    rows = (REPO / "docs" / "dependencies.md").read_text("utf-8")
    for entry in project["project"]["dependencies"]:
        name = re.split(r"[<>=!~ ]", entry)[0]
        assert f"| `{name}` |" in rows


def test_the_shared_server_page_matches_the_code() -> None:
    """The tables of ``tools/gen/server.py`` equal the constants of
    the server (PK1-P5 review F-22)."""
    from processkit.adapters.jwt_pyjwt import ALGORITHMS
    from processkit.server import startup
    from processkit.server.auth import chain
    from processkit.server.http import responses
    from tools.gen import server

    assert server.STATUS == responses.STATUS
    assert server.REASONS == chain.REASONS
    assert server.ALGORITHMS == ALGORITHMS
    assert [code for _, code, _ in server.STARTUP][:5] == [
        startup.TLS_NOT_CONFIGURED,
        startup.NO_AUTHENTICATOR,
        startup.MISSING_KEY,
        startup.PERMISSIONS,
        startup.FILE_UNUSABLE,
    ]


@pytest.mark.req("PK-CLI-027", "PK-CLI-029")
def test_the_reference_states_the_signal_window_at_start_up() -> None:
    """PK1-P8 FU-03 (PK1-P3 verification round 2, R2-02), documented:
    before the handlers exist the process ends by the signal itself."""
    page = (REPO / "docs/reference/exit-codes.md").read_text("utf-8")
    assert "## A signal during start-up" in page
    for phrase in ("by the signal itself", "130 or 143", "traceback"):
        assert phrase in page, phrase
    server = (REPO / "docs/reference/mcp-server.md").read_text("utf-8")
    assert "[exit codes](exit-codes.md#a-signal-during-start-up)" in server
