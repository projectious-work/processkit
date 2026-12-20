"""Layout and content of the golden corpora of the v0 migration
(PK-MIG-025; PK1-P7 WP7-03; plan review finding 2, C1 checklist).

The corpora are hand-written data. Nothing here converts anything:
the tests check the layout the specification fixes, the cases the
journeys need, and that the hand-written v1 trees are valid."""

from __future__ import annotations

import hashlib
import io
import json
import os
import shutil
from pathlib import Path

import pytest
import yaml

from fakes.gitrepo import git
from processkit.cli.main import main

REPO = Path(__file__).resolve().parents[3]
GOLDEN = REPO / "tests" / "golden" / "v0-migration"
SPEC = REPO / "docs" / "specs" / "v0-migration" / "v1" / "interfaces.yaml"
MANIFEST = GOLDEN / "GOLDEN.sha256"
WITH_TREE = ("v0.8-flat", "v0.24-nested", "v0.28-v2")
V0_DIRECTORIES = (
    "context/decisions/",
    "context/processes/",
    "context/artifacts/",
    "context/skills/",
)
PREFIX = "v0.processkit.projectious.work/"


def corpora() -> list[str]:
    contract = yaml.safe_load(SPEC.read_text("utf-8"))
    listed = contract["verification"]["golden_corpora"]["corpora"]
    return [entry["name"] for entry in listed]


def files(root: Path) -> dict[str, bytes]:
    return {
        path.relative_to(root).as_posix(): path.read_bytes()
        for path in sorted(root.rglob("*"))
        if path.is_file()
    }


def front_matter(data: bytes):
    """(mapping, body), ``None`` when the first line is not ``---``,
    or the string ``unreadable``. Test-side reading with PyYAML."""
    text = data.decode("utf-8")
    lines = text.split("\n")
    if lines[0] != "---":
        return None
    if "---" not in lines[1:]:
        return "unreadable"
    end = lines.index("---", 1)
    try:
        front = yaml.load("\n".join(lines[1:end]), Loader=yaml.BaseLoader)
    except yaml.YAMLError:
        return "unreadable"
    if not isinstance(front, dict):
        return "unreadable"
    return front, "\n".join(lines[end + 1 :])


def v0_items(name: str) -> dict[str, tuple[dict, str]]:
    out = {}
    for path, data in files(GOLDEN / name / "input").items():
        if not path.startswith("context/") or "/templates/" in path:
            continue
        found = front_matter(data)
        if isinstance(found, tuple):
            out[path] = found
    return out


def kinds(name: str) -> set[str]:
    out = set()
    for path, (front, _) in v0_items(name).items():
        meta = front.get("metadata") or {}
        if path.endswith("/SKILL.md") and "processkit" in meta:
            out.add("Skill")
        elif front.get("kind") == "Artifact":
            if (front.get("spec") or {}).get("kind") == "process-definition":
                out.add("Process")
        elif isinstance(meta.get("id"), str):
            out.add(front.get("kind"))
    return out


def diagnostics(name: str) -> list[dict]:
    path = GOLDEN / name / "expected-diagnostics.json"
    return json.loads(path.read_text("utf-8"))


def reference_json(value: object) -> str:
    return (
        json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    )


@pytest.mark.req("PK-MIG-025")
def test_the_listed_corpora_exist_with_the_fixed_layout() -> None:
    names = corpora()
    assert len(names) == 6
    present = {p.name for p in GOLDEN.iterdir() if p.is_dir()}
    assert present == set(names)
    for name in names:
        base = GOLDEN / name
        assert (base / "input" / "processkit.toml").is_file(), name
        toml = (base / "input" / "processkit.toml").read_text("utf-8")
        assert 'directory = "context"' in toml
        assert (base / "expected-diagnostics.json").is_file(), name
        assert (base / "README.md").is_file(), name
        assert "depend on a reading" in (base / "README.md").read_text("utf-8")
        failing = any(d["severity"] == "error" for d in diagnostics(name))
        assert (base / "expected").is_dir() != failing, name
        assert (name in WITH_TREE) != failing, name
        allowed = {
            "input",
            "expected",
            "expected-diagnostics.json",
            "README.md",
        }
        assert {p.name for p in base.iterdir()} <= allowed, name


@pytest.mark.req("PK-MIG-025")
def test_every_corpus_holds_each_kind_of_content() -> None:
    need = {
        "DecisionRecord",
        "Skill",
        "Process",
        "LogEntry",
        "WorkItem",
        "Note",
    }
    for name in corpora():
        assert need <= kinds(name), (name, need - kinds(name))


@pytest.mark.req("PK-MIG-025")
def test_files_are_plain_utf8_with_one_final_line_feed() -> None:
    for path, data in files(GOLDEN).items():
        if path == "GOLDEN.sha256":
            continue
        assert b"\r" not in data and not data.startswith(b"\xef\xbb\xbf"), path
        data.decode("utf-8")
        assert data.endswith(b"\n") and not data.endswith(b"\n\n"), path
    attributes = (REPO / ".gitattributes").read_text("utf-8")
    assert "tests/golden/** -text" in attributes.splitlines()


@pytest.mark.req("PK-MIG-025")
def test_golden_diagnostics_have_the_fixed_shape_and_order() -> None:
    codes = json.loads(
        (REPO / "ontology/source/diagnostics.json").read_text("utf-8")
    )["codes"]
    seen_severities = set()
    for name in corpora():
        entries = diagnostics(name)
        raw = (GOLDEN / name / "expected-diagnostics.json").read_text("utf-8")
        assert raw == reference_json(entries), name
        inputs = files(GOLDEN / name / "input")
        for entry in entries:
            assert set(entry) <= {"code", "severity", "file", "pointer"}
            assert {"code", "severity", "file"} <= set(entry), entry
            assert entry["code"].startswith("migration."), entry
            assert codes[entry["code"]]["severity"] == entry["severity"]
            assert entry["file"] in inputs, entry
            seen_severities.add(entry["severity"])
        keys = [
            (e["file"], e["code"], "pointer" in e, e.get("pointer", ""))
            for e in entries
        ]
        assert keys == sorted(keys), name
    assert seen_severities == {"error", "warning"}


@pytest.mark.req("PK-MIG-025", "PK-MIG-002", "PK-MIG-013")
def test_expected_trees_keep_everything_but_sources_and_targets() -> None:
    for name in WITH_TREE:
        before = files(GOLDEN / name / "input")
        after = files(GOLDEN / name / "expected")
        deleted = set(before) - set(after)
        created = set(after) - set(before)
        for path in set(before) & set(after):
            assert before[path] == after[path], (name, path)
        assert deleted and created, name
        for path in deleted:
            assert path.startswith(V0_DIRECTORIES), (name, path)
            assert "/templates/" not in path
        for path in created:
            assert path.startswith(
                ("context/decisions/", "context/processes/", "context/skills/")
            ), (name, path)
        # No v0 source of a converted type remains outside a v1 Skill.
        skill_dirs = {
            path[: -len("skill.json")]
            for path in after
            if path.endswith("/skill.json")
        }
        for path, data in after.items():
            if not path.startswith(V0_DIRECTORIES) or path in created:
                continue
            if path.startswith(tuple(skill_dirs)):
                continue
            found = front_matter(data)
            if isinstance(found, tuple):
                meta = found[0].get("metadata") or {}
                assert not isinstance(meta.get("id"), str), (name, path)
        # A moved skill file keeps its bytes.
        for path in created:
            if path.endswith("skill.json") or not path.startswith(
                "context/skills/"
            ):
                continue
            tail = path[len("context/skills/") :]
            sources = [p for p in deleted if p.endswith("/" + tail)]
            assert len(sources) == 1, (name, path)
            assert before[sources[0]] == after[path], (name, path)


@pytest.mark.req("PK-MIG-012", "PK-STORE-049", "PK-MIG-017")
def test_expected_items_are_in_deterministic_serialization() -> None:
    count = 0
    for name in WITH_TREE:
        before = files(GOLDEN / name / "input")
        for path, data in files(GOLDEN / name / "expected").items():
            if path in before:
                continue
            text = data.decode("utf-8")
            if path.endswith(".json"):
                document = json.loads(text)
                assert text == reference_json(document), (name, path)
            elif path.startswith("context/decisions/"):
                assert text.startswith("---json\n"), (name, path)
                raw, mark, _ = text[8:].partition("\n---\n")
                assert mark, (name, path)
                document = json.loads(raw)
                assert raw + "\n" == reference_json(document), (name, path)
            else:
                continue
            count += 1
            assert document["apiVersion"] == "processkit.projectious.work/v1"
            assert "namespace" not in document["metadata"]
            notes = document["metadata"].get("annotations", {})
            assert (document["kind"] == "Skill") == (not notes), (name, path)
            assert len(notes) <= 64
            for key, value in notes.items():
                assert key.startswith(PREFIX) and len(key) <= 317
                assert isinstance(value, str) and len(value) <= 4096
                if key != PREFIX + "body":
                    json.loads(value)
                    assert value == json.dumps(
                        json.loads(value),
                        ensure_ascii=False,
                        separators=(",", ":"),
                    ), (name, path, key)
            if document["kind"] != "Skill":
                assert PREFIX + "metadata/id" in notes, (name, path)
    assert count == 13


def _validate(root: Path) -> dict:
    out, err = io.StringIO(), io.StringIO()
    previous = os.getcwd()
    os.chdir(root)
    try:
        main(
            ["validate", "-o", "json"],
            stdin=io.StringIO(""),
            stdout=out,
            stderr=err,
            environ={},
        )
    finally:
        os.chdir(previous)
    return json.loads(out.getvalue())


@pytest.mark.req("PK-MIG-018", "PK-MIG-025")
@pytest.mark.parametrize("name", WITH_TREE)
def test_the_validator_accepts_every_expected_tree(
    name: str, git_env: Path
) -> None:
    root = git_env / "repo"
    shutil.copytree(GOLDEN / name / "expected", root)
    git(root, "init", "-q", "-b", "main")
    result = _validate(root)
    assert result["diagnostics"] == [], result["diagnostics"]
    assert result["outcome"] == "succeeded"


@pytest.mark.req("PK-MIG-025")
def test_journey_preconditions_are_in_the_corpora() -> None:
    def text(name: str, path: str) -> str:
        return (GOLDEN / name / "input" / path).read_text("utf-8")

    # Journey 1 and 3: v0.28-v2.
    marker = text("v0.28-v2", "context/.processkit-provenance.toml")
    assert 'processkit_version = "v0.28.8"' in marker
    counted = {
        front["kind"]
        for path, (front, _) in v0_items("v0.28-v2").items()
        if not path.startswith(V0_DIRECTORIES) and "/private/" not in path
    }
    assert counted == {"LogEntry", "Note", "WorkItem"}
    assert "context/**/private/" in text("v0.28-v2", ".gitignore").splitlines()
    inputs = files(GOLDEN / "v0.28-v2" / "input")
    private = [p for p in inputs if p.startswith("context/notes/private/")]
    assert len(private) == 1 and isinstance(
        front_matter(inputs[private[0]]), tuple
    )
    broken = [
        p
        for p in inputs
        if p.startswith("context/logs/")
        and front_matter(inputs[p]) == "unreadable"
    ]
    assert len(broken) == 1
    assert [d["file"] for d in diagnostics("v0.28-v2")] == broken
    assert any(p.startswith("context/templates/processkit/") for p in inputs)
    assert not any("&" in line for line in _front_lines("v0.28-v2"))
    for path, (front, _) in v0_items("v0.28-v2").items():
        if path.startswith(("context/decisions/", "context/artifacts/")):
            assert front["apiVersion"].endswith("/v2"), path
    # Journey 4 and 10: v0.24-nested.
    nested = files(GOLDEN / "v0.24-nested" / "input")
    assert "context/skills/_lib/processkit/__init__.py" in nested
    assert "context/skills/INDEX.md" in nested
    skills = [p for p in nested if p.endswith("/SKILL.md")]
    assert all(p.count("/") == 4 for p in skills) and len(skills) == 2
    assert "context/skills/process/release-notes/scripts/collect.sh" in nested
    assert "context/.processkit-provenance.toml" not in nested
    assert "context/processes/PROC-release.md" in nested
    assert sorted(d["file"] for d in diagnostics("v0.24-nested")) == [
        "context/skills/INDEX.md",
        "context/skills/_lib/processkit/__init__.py",
    ]
    # v0.8-flat.
    flat = files(GOLDEN / "v0.8-flat" / "input")
    assert all(p.count("/") == 3 for p in flat if p.endswith("/SKILL.md"))
    assert "context/processes/bug-fix.md" in flat
    # Journey 5: unknown-fields.
    items = v0_items("unknown-fields")
    related = [
        f for f, _ in items.values() if "related" in (f.get("spec") or {})
    ]
    assert len(related) == 1 and len(related[0]["spec"]["related"]) == 2
    long = [
        (path, key)
        for path, (front, _) in items.items()
        for key, value in (front.get("spec") or {}).items()
        if len(json.dumps(value, ensure_ascii=False)) > 4096
    ]
    golden = diagnostics("unknown-fields")
    assert [(d["file"], d["pointer"]) for d in golden] == [
        (path, f"/spec/{key}") for path, key in long
    ]
    assert len(long) == 1
    assert golden[0]["code"] == "migration.field-not-preservable"
    # Journey 6: manual-actions.
    items = v0_items("manual-actions")
    manual = diagnostics("manual-actions")
    by_code: dict[str, list[dict]] = {}
    for entry in manual:
        by_code.setdefault(entry["code"], []).append(entry)
    assert {code: len(found) for code, found in by_code.items()} == {
        "migration.converted-item-invalid": 4,
        "migration.invalid-supplement": 1,
        "migration.unreadable-source": 2,
        "migration.target-conflict": 2,
        "migration.unsupported-source": 1,
    }
    process = by_code["migration.converted-item-invalid"][0]["file"]
    assert items[process][0]["kind"] == "Process"
    assert "v1" not in items[process][0]["spec"]
    assert [
        d["pointer"] for d in by_code["migration.converted-item-invalid"]
    ] == [
        "/spec/owner",
        "/spec/stateMachine",
        "/spec/status",
        "/spec/workItemType",
    ]
    bad = by_code["migration.invalid-supplement"][0]["file"]
    supplement = items[bad][0]["spec"]["v1"]
    assert set(supplement) - {"name", "spec"} == {"triggers"}
    manual_inputs = files(GOLDEN / "manual-actions" / "input")
    for entry in by_code["migration.unreadable-source"]:
        assert front_matter(manual_inputs[entry["file"]]) == "unreadable" or (
            b"&id001" in manual_inputs[entry["file"]]
        )
    assert (
        sum(
            e["file"].startswith("context/decisions/")
            for e in by_code["migration.unreadable-source"]
        )
        == 1
    )
    conflict = [
        items[e["file"]][0] for e in by_code["migration.target-conflict"]
    ]
    ids = [front["metadata"]["id"] for front in conflict]
    assert len(set(ids)) == 2
    assert len({i.lower().replace("_", "-") for i in ids}) == 1
    unsupported = by_code["migration.unsupported-source"][0]["file"]
    declared = items[unsupported][0]["metadata"]["processkit"]["apiVersion"]
    assert declared == "processkit.projectious.work/v3"
    # Journey 9: unsupported-release.
    marker = text("unsupported-release", "context/.processkit-provenance.toml")
    assert 'processkit_version = "v0.7.0"' in marker
    assert [d["code"] for d in diagnostics("unsupported-release")] == [
        "migration.unsupported-v0-release"
    ]


def _front_lines(name: str) -> list[str]:
    out: list[str] = []
    for path, data in files(GOLDEN / name / "input").items():
        if "/skills/" in path or "/templates/" in path:
            continue
        lines = data.decode("utf-8").split("\n")
        if lines[0] == "---" and "---" in lines[1:]:
            out += lines[1 : lines.index("---", 1)]
    return out


@pytest.mark.req("PK-MIG-025")
def test_golden_files_equal_the_frozen_manifest() -> None:
    """After checkpoint C1 the integration owner commits
    ``GOLDEN.sha256`` (``sha256sum`` lines, paths relative to the
    corpus directory). From then on no golden file may differ from it,
    be missing, or be added (plan review, finding 2)."""
    if not MANIFEST.is_file():
        pytest.skip("the corpora are not frozen yet (before C1)")
    listed = {}
    for line in MANIFEST.read_text("utf-8").splitlines():
        if line.strip():
            digest, _, name = line.partition("  ")
            listed[name.lstrip("*")] = digest
    actual = {
        path: hashlib.sha256(data).hexdigest()
        for path, data in files(GOLDEN).items()
        if path != MANIFEST.name
    }
    assert actual == listed
