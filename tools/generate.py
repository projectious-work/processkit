"""Generate the release-owned package data and reference documentation.

One source of truth (PK-ARCH-013, PK-MODEL-004): the frozen ``docs/specs/``
trees and ``ontology/source/``. Usage::

    uv run python tools/generate.py           # write outputs
    uv run python tools/generate.py --check   # compare; exit 1 on drift
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
import tomllib
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

import yaml  # noqa: E402

from tools.gen import (  # noqa: E402
    cli,
    docs,
    fixtures,
    inheritance,
    mcp_tools,
    migration,
    ontology,
    server,
)

ID_BASE = "https://schemas.projectious.work/processkit/v1/"
DATA = "src/processkit/_data"
GENERATED_FIXTURES = "fixtures/generated"
CATALOGS = ("kinds", "diagnostics", "config-keys")


class GenerationError(Exception):
    """Generation failed; ``failures`` holds (code, subject) pairs."""

    def __init__(self, failures: list[tuple[str, str]]) -> None:
        super().__init__("; ".join(f"{c} {s}" for c, s in failures))
        self.failures = failures


def canonical(value: object) -> bytes:
    """Deterministic serialization of repository-storage@v1."""
    text = json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True)
    return (text + "\n").encode("utf-8")


def semver_release(version: str) -> str:
    """Rewrite a PEP 440 version to SemVer 2.0.0 (baseline N-11)."""
    match = re.fullmatch(
        r"(\d+)\.(\d+)\.(\d+)(?:(a|b|rc)(\d+))?(?:\.dev(\d+))?", version
    )
    if not match:
        raise GenerationError([("ontology.gen.drift", f"version {version}")])
    major, minor, patch, stage, number, dev = match.groups()
    names = {"a": "alpha", "b": "beta", "rc": "rc"}
    pre = []
    if stage:
        pre += [names[stage], number]
    if dev is not None:
        pre += ["dev", dev]
    core = f"{int(major)}.{int(minor)}.{int(patch)}"
    return core + ("-" + ".".join(pre) if pre else "")


def check_freeze(repo: Path) -> list[tuple[str, str]]:
    """Verify every ``FREEZE.sha256`` of the frozen specifications."""
    failures = []
    for freeze in sorted(repo.glob("docs/specs/*/v1/FREEZE.sha256")):
        for line in freeze.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            digest, name = line.split(maxsplit=1)
            target = freeze.parent / name.lstrip("*")
            actual = (
                hashlib.sha256(target.read_bytes()).hexdigest()
                if target.is_file()
                else "missing"
            )
            if actual != digest:
                rel = target.relative_to(repo).as_posix()
                failures.append(("ontology.gen.drift", f"frozen file {rel}"))
    return failures


def packaged_schemas(repo: Path) -> dict[str, bytes]:
    """Frozen schemas keyed by their ``$id`` path below the id base."""
    out: dict[str, bytes] = {}
    failures = []
    for path in sorted(repo.glob("docs/specs/*/v1/schemas/*.json")):
        data = path.read_bytes()
        identifier = json.loads(data)["$id"]
        if not identifier.startswith(ID_BASE):
            failures.append(("ontology.gen.drift", f"schema id {identifier}"))
            continue
        name = identifier[len(ID_BASE) :]
        if out.setdefault(name, data) != data:
            failures.append(("ontology.gen.drift", f"schema id {identifier}"))
    if failures:
        raise GenerationError(failures)
    return out


def derived_fixtures(repo: Path, schemas: dict[str, dict]) -> dict[str, bytes]:
    """A valid and an invalid fixture for every published schema that
    has neither reviewed fixtures (``fixtures/schemas``) nor
    discriminator fixtures (``fixtures/discriminators``), keyed by
    repository path (PK-TEST-001). ``schemas`` maps the path of a
    schema below the id base to its document."""
    reviewed_dir = repo / "fixtures" / "schemas"
    discriminators = repo / "fixtures" / "discriminators"

    def reviewed(uri: str) -> object:
        flat = uri[len(ID_BASE) :].replace("/", "__")
        path = reviewed_dir / flat / "valid-1.json"
        if not uri.startswith(ID_BASE) or not path.is_file():
            raise KeyError(uri)
        return json.loads(path.read_text("utf-8"))

    deriver = fixtures.Deriver(
        {ID_BASE + name: schema for name, schema in schemas.items()}, reviewed
    )
    out: dict[str, bytes] = {}
    failures = []
    for name, schema in sorted(schemas.items()):
        flat = name.replace("/", "__")
        if fixtures.is_container(schema):
            targets = [
                (f"{ID_BASE}{name}#/$defs/{part}", f"{flat}/{part}")
                for part in sorted(schema["$defs"])
            ]
        elif (reviewed_dir / flat).is_dir():
            continue
        elif (
            name.startswith(("concepts/", "fragments/"))
            and (
                discriminators / name.split("/")[1].removesuffix(".schema.json")
            ).is_dir()
        ):
            continue
        else:
            targets = [(ID_BASE + name, flat)]
        for uri, folder in targets:
            try:
                valid, invalid = deriver.fixtures(uri)
            except fixtures.Underivable:
                failures.append(
                    ("ontology.gen.drift", f"no fixtures for schema {folder}")
                )
                continue
            base = f"{GENERATED_FIXTURES}/{folder}"
            out[f"{base}/valid-1.json"] = canonical(valid)
            out[f"{base}/invalid-1.json"] = canonical(invalid)
    if failures:
        raise GenerationError(failures)
    return out


def build(repo: Path = REPO) -> dict[str, bytes]:
    """Return every generated file as repository path -> bytes."""
    failures = check_freeze(repo)
    source = repo / "ontology" / "source"
    release = json.loads((source / "release.json").read_text("utf-8"))
    project = tomllib.loads((repo / "pyproject.toml").read_text("utf-8"))
    release["release"] = semver_release(project["project"]["version"])
    result = ontology.generate(
        source,
        repo / "docs" / "specs",
        repo / "fixtures" / "discriminators",
        release["ontologyVersion"],
    )
    failures += result.failures
    if failures:
        raise GenerationError(sorted(failures))

    files: dict[str, bytes] = {}
    origin: dict[str, str] = {}

    def put(name: str, data: bytes, source_name: str) -> None:
        files[f"{DATA}/{name}"] = data
        origin[name] = source_name

    frozen = packaged_schemas(repo)
    for name, data in frozen.items():
        put(f"schemas/{name}", data, "spec (frozen schema)")
    tools_source = json.loads((source / "mcp-tools.json").read_text("utf-8"))
    tools, problems = mcp_tools.manifest(tools_source, frozen)
    if problems:
        raise GenerationError(sorted(problems))
    put("mcp-tools.json", canonical(tools), "ontology/source/mcp-tools.json")
    for name, schema in sorted(result.schemas.items()):
        put(f"schemas/{name}", canonical(schema), "ontology/source")
    put("ontology-registry.json", canonical(result.registry), "ontology/source")
    mapping = json.loads((source / "v0-mapping.json").read_text("utf-8"))
    contract = yaml.safe_load(
        (repo / "docs/specs/v0-migration/v1/interfaces.yaml").read_text("utf-8")
    )
    problems = migration.check(mapping, contract["field_mapping"])
    limits, wrong = migration.annotation_limits(
        json.loads(frozen["resource-metadata.schema.json"]),
        contract["preservation"],
    )
    problems += wrong
    if problems:
        raise GenerationError(sorted(problems))
    put(
        "v0-mapping.json", canonical(mapping), "ontology/source/v0-mapping.json"
    )
    examples = repo / "docs" / "specs" / "content-kinds" / "v1" / "examples"
    for path in sorted(examples.iterdir()):
        put(f"templates/{path.name}", path.read_bytes(), "spec (example)")
    fixtures = repo / "fixtures" / "discriminators"
    for path in sorted(fixtures.rglob("*.json")):
        rel = path.relative_to(fixtures).as_posix()
        put(f"fixtures/discriminators/{rel}", path.read_bytes(), "fixtures")
    catalogs = {"release": release}
    for name in CATALOGS:
        catalogs[name] = json.loads(
            (source / f"{name}.json").read_text("utf-8")
        )
        catalogs[name].pop("basis", None)
    for name, value in catalogs.items():
        put(f"{name}.json", canonical(value), f"ontology/source/{name}.json")
    manifest = [
        {
            "path": name,
            "sha256": hashlib.sha256(files[f"{DATA}/{name}"]).hexdigest(),
            "origin": origin[name],
        }
        for name in sorted(origin)
    ]
    files[f"{DATA}/MANIFEST.json"] = canonical({"files": manifest})

    pages = docs.render(catalogs, examples)
    pages["ontology.md"] = result.reference_md
    pages.update(mcp_tools.render(tools, release, catalogs["config-keys"]))
    pages.update(inheritance.render(release, catalogs["diagnostics"]))
    pages.update(
        server.render(release, catalogs["config-keys"], catalogs["diagnostics"])
    )
    limits.update(
        migration.field_limits(json.loads(frozen["content-common.schema.json"]))
    )
    pages.update(migration.render(mapping, contract["compatibility"], limits))
    # The command table is product source. A partial tree (tests copy
    # only the specification inputs) is rendered from this checkout.
    table = repo / cli.TABLE
    pages.update(
        cli.render(table if table.is_file() else REPO / cli.TABLE, release)
    )
    for name, text in pages.items():
        files[f"docs/reference/{name}"] = text.encode("utf-8")
    published = {name: json.loads(data) for name, data in frozen.items()}
    published.update(result.schemas)
    files.update(derived_fixtures(repo, published))
    return files


def drift(repo: Path, files: dict[str, bytes]) -> list[str]:
    """Paths whose committed bytes differ from the generated ones."""
    changed = [
        name
        for name, data in sorted(files.items())
        if not (repo / name).is_file() or (repo / name).read_bytes() != data
    ]
    for base in (DATA, "docs/reference", GENERATED_FIXTURES):
        root = repo / base
        if not root.is_dir():
            continue
        for path in sorted(root.rglob("*")):
            rel = path.relative_to(repo).as_posix()
            if path.is_file() and rel not in files:
                if "__pycache__" not in rel and not rel.endswith(".py"):
                    changed.append(rel)
    return changed


def main(argv: list[str] | None = None, repo: Path = REPO) -> int:
    """Write the outputs, or with ``--check`` report drift."""
    args = sys.argv[1:] if argv is None else argv
    try:
        files = build(repo)
    except GenerationError as error:
        for code, subject in error.failures:
            print(f"{code}: {subject}", file=sys.stderr)
        return 1
    if "--check" in args:
        changed = drift(repo, files)
        for name in changed:
            print(f"ontology.gen.drift: {name}", file=sys.stderr)
        return 1 if changed else 0
    for name in drift(repo, files):
        target = repo / name
        if name in files:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(files[name])
        else:
            target.unlink()
    return 0


if __name__ == "__main__":
    sys.exit(main())
