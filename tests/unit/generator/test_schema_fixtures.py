"""Every published schema has a valid and an invalid fixture
(PK-TEST-001; PK1-P8 follow-up of the PK1-P2 implementation log).

Three sources of fixtures exist. Reviewed, hand-written ones in
``fixtures/schemas``; the discriminator fixtures that ``ontology@v1``
requires in ``fixtures/discriminators``; and, for every other schema,
the ones the generator derives into ``fixtures/generated``.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from fakes.context import services
from tools import generate
from tools.gen.fixtures import Deriver, Underivable, is_container

REPO = Path(__file__).resolve().parents[3]
DATA = REPO / "src" / "processkit" / "_data"
REVIEWED = REPO / "fixtures" / "schemas"
DISCRIMINATORS = REPO / "fixtures" / "discriminators"
GENERATED = REPO / "fixtures" / "generated"
S = services()
B = generate.ID_BASE


def published() -> list[str]:
    root = DATA / "schemas"
    return sorted(p.relative_to(root).as_posix() for p in root.rglob("*.json"))


def folders(name: str) -> list[tuple[str, Path]]:
    """The fixture folders of a published schema, each with the
    identifier of the schema or definition its fixtures belong to."""
    flat = name.replace("/", "__")
    found = [(B + name, base / flat) for base in (REVIEWED, GENERATED)]
    if name.startswith(("concepts/", "fragments/")):
        concept = name.split("/")[1].removesuffix(".schema.json")
        found.append((B + name, DISCRIMINATORS / concept))
    return [(uri, path) for uri, path in found if path.is_dir()]


def load(path: Path):
    return json.loads(path.read_text("utf-8"))


@pytest.mark.req("PK-TEST-001", "PK-ARCH-012")
def test_every_published_schema_has_a_valid_and_an_invalid_fixture() -> None:
    names = published()
    assert len(names) == len(S.schemas.ids()) > 130
    for name in names:
        schema = S.schemas.schema(B + name)
        if is_container(schema):
            # Only definitions: each definition has its own fixtures.
            for definition in schema["$defs"]:
                folder = GENERATED / name.replace("/", "__") / definition
                assert list(folder.glob("valid-*.json")), (name, definition)
                assert list(folder.glob("invalid-*.json")), (name, definition)
            continue
        valid = [p for _, d in folders(name) for p in d.glob("valid-*.json")]
        invalid = [
            p for _, d in folders(name) for p in d.glob("invalid-*.json")
        ]
        assert valid, name
        assert invalid, name


def generated_cases() -> list[tuple[str, Path]]:
    cases = []
    for name in published():
        folder = GENERATED / name.replace("/", "__")
        if not folder.is_dir():
            continue
        cases.append((B + name, folder))
        for sub in sorted(p for p in folder.iterdir() if p.is_dir()):
            cases.append((f"{B}{name}#/$defs/{sub.name}", sub))
    return cases


@pytest.mark.req("PK-TEST-001")
@pytest.mark.parametrize(
    ("uri", "folder"),
    generated_cases(),
    ids=lambda value: value.name if isinstance(value, Path) else None,
)
def test_generated_fixtures_hold_with_the_product_validator(
    uri: str, folder: Path
) -> None:
    validator = S.schemas.validator(uri)
    files = sorted(folder.glob("*.json"))
    if not files:
        return
    assert [p.name for p in files] == ["invalid-1.json", "valid-1.json"]
    errors = list(validator.iter_errors(load(folder / "valid-1.json")))
    assert not errors, errors[0].message
    assert not validator.is_valid(load(folder / "invalid-1.json"))


@pytest.mark.req("PK-TEST-001", "PK-MODEL-004")
def test_the_generated_tree_is_complete_and_holds_nothing_else() -> None:
    files = generate.build(REPO)
    prefix = "fixtures/generated/"
    built = {name for name in files if name.startswith(prefix)}
    on_disk = {
        path.relative_to(REPO).as_posix()
        for path in GENERATED.rglob("*")
        if path.is_file()
    }
    assert built == on_disk and len(built) >= 2 * 66
    # A schema with reviewed fixtures gets no derived ones.
    for name in published():
        flat = name.replace("/", "__")
        schema = S.schemas.schema(B + name)
        if (REVIEWED / flat).is_dir() and not is_container(schema):
            assert not (GENERATED / flat).exists(), name


@pytest.mark.req("PK-MODEL-004")
def test_a_stray_or_changed_generated_fixture_is_drift(
    tmp_path: Path, capsys
) -> None:
    import shutil

    for name in ("docs/specs", "ontology", "fixtures"):
        shutil.copytree(REPO / name, tmp_path / name)
    shutil.copy(REPO / "pyproject.toml", tmp_path / "pyproject.toml")
    assert generate.main([], tmp_path) == 0
    assert generate.main(["--check"], tmp_path) == 0
    base = tmp_path / "fixtures" / "generated"
    (base / "stray.json").write_text("{}", encoding="utf-8")
    target = base / "fragments__Lifecycle.schema.json" / "valid-1.json"
    target.write_text("{}", encoding="utf-8")
    assert generate.main(["--check"], tmp_path) == 1
    err = capsys.readouterr().err
    assert "fixtures/generated/stray.json" in err
    assert "fragments__Lifecycle.schema.json/valid-1.json" in err
    assert generate.main([], tmp_path) == 0
    assert not (base / "stray.json").exists()
    assert generate.main(["--check"], tmp_path) == 0


# -- the deriver ---------------------------------------------------------

ID = "https://example.invalid/"


def deriver(*schemas: dict, reviewed=None) -> Deriver:
    return Deriver({s["$id"]: s for s in schemas}, reviewed)


@pytest.mark.req("PK-TEST-001")
def test_the_deriver_builds_the_smallest_instance_and_breaks_it() -> None:
    inner = {
        "$id": ID + "inner",
        "type": "object",
        "required": ["stage"],
        "properties": {
            "stage": {"enum": ["a", "b"]},
            "why": {"type": "string"},
        },
        "additionalProperties": False,
    }
    outer = {
        "$id": ID + "outer",
        "type": "object",
        "required": ["kind", "inner", "when", "items", "count"],
        "properties": {
            "kind": {"const": "Outer"},
            "inner": {"$ref": ID + "inner"},
            "when": {"type": "string", "format": "date"},
            "items": {
                "type": "array",
                "minItems": 2,
                "items": {"type": "string", "pattern": "^[a-z]+$"},
            },
            "count": {"type": "integer", "exclusiveMinimum": 3},
            "optional": {"type": "string"},
        },
    }
    made = deriver(inner, outer)
    valid, invalid = made.fixtures(ID + "outer")
    assert valid == {
        "kind": "Outer",
        "inner": {"stage": "a"},
        "when": "2026-01-01",
        "items": ["example", "example"],
        "count": 4,
    }
    # One required member is missing; everything else is the same.
    assert invalid == {k: v for k, v in valid.items() if k != "count"}
    assert made.fixtures(ID + "inner") == ({"stage": "a"}, {})
    plain = {"$id": ID + "plain", "enum": ["one", "two"]}
    assert deriver(plain).fixtures(ID + "plain") == (
        "one",
        "one (not a listed value)",
    )


@pytest.mark.req("PK-TEST-001")
def test_the_deriver_follows_conditions_and_reviewed_fixtures() -> None:
    conditional = {
        "$id": ID + "conditional",
        "type": "object",
        "required": ["mode"],
        "properties": {
            "mode": {"enum": ["plain", "full"]},
            "detail": {"type": "string", "minLength": 1},
            "extra": {"type": "boolean"},
        },
        "if": {"properties": {"mode": {"const": "plain"}}},
        "then": {"required": ["detail"]},
        "dependentSchemas": {"detail": {"required": ["extra"]}},
    }
    valid, invalid = deriver(conditional).fixtures(ID + "conditional")
    assert valid == {"mode": "plain", "detail": "example", "extra": True}
    assert invalid == {"mode": "plain", "extra": True}
    embedded = {"$id": ID + "embedded", "type": "object", "minProperties": 1}
    user = {
        "$id": ID + "user",
        "type": "object",
        "required": ["part"],
        "properties": {"part": {"$ref": ID + "embedded"}},
    }

    def reviewed(uri: str):
        return {ID + "embedded": {"reviewed": True}}[uri]

    valid, _ = deriver(embedded, user, reviewed=reviewed).fixtures(ID + "user")
    assert valid == {"part": {"reviewed": True}}


@pytest.mark.req("PK-TEST-001")
def test_a_schema_without_a_derivable_fixture_is_reported() -> None:
    anything = {"$id": ID + "anything", "description": "accepts everything"}
    with pytest.raises(Underivable):
        deriver(anything).fixtures(ID + "anything")
    odd = {"$id": ID + "odd", "type": "string", "pattern": "^§{3}$"}
    with pytest.raises(Underivable):
        deriver(odd).fixtures(ID + "odd")
    loop = {
        "$id": ID + "loop",
        "type": "object",
        "required": ["next"],
        "properties": {"next": {"$ref": ID + "loop"}},
    }
    with pytest.raises(Underivable):
        deriver(loop).fixtures(ID + "loop")
    assert is_container({"$id": ID, "title": "t", "$defs": {"a": {}}})
    assert not is_container({"$id": ID, "$defs": {"a": {}}, "type": "object"})
    assert not is_container({"$id": ID, "title": "no definitions"})
