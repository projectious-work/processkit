"""The migration codes, the v0 mapping table, and its drift check
(PK-MIG-020, PK-MIG-026; PK1-P7 WP7-01)."""

from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest
import yaml

from tools import generate
from tools.gen import migration

REPO = Path(__file__).resolve().parents[3]
DATA = REPO / "src" / "processkit" / "_data"
SPEC = REPO / "docs" / "specs" / "v0-migration" / "v1" / "interfaces.yaml"


def contract() -> dict:
    return yaml.safe_load(SPEC.read_text("utf-8"))


def table() -> dict:
    path = REPO / "ontology" / "source" / "v0-mapping.json"
    return json.loads(path.read_text("utf-8"))


@pytest.mark.req("PK-MIG-020")
def test_catalog_holds_every_owned_code() -> None:
    codes = json.loads((DATA / "diagnostics.json").read_text("utf-8"))["codes"]
    owned = contract()["errors"]["owned"]
    assert len(owned) == 10
    mine = {code for code in codes if code.startswith("migration.")}
    assert mine == {entry["code"] for entry in owned}
    for entry in owned:
        made = codes[entry["code"]]
        assert made["severity"] == entry["severity"], entry["code"]
        # Warnings and the info have no category in the contract.
        assert made["category"] == entry.get("category", "validation")
        assert made["nextAction"] == "fix-content"
        assert made["owner"] == "v0-migration@v1"
        if entry.get("manual_action"):
            assert made["scope"] == "item" and made["fix"]
            assert made["severity"] == "error"
    assert codes["migration.unreadable-file"]["scope"] == "file"
    assert codes["migration.leftover-in-content-location"]["scope"] == "file"
    assert codes["migration.unsupported-v0-release"]["scope"] == "repository"
    assert codes["migration.nothing-to-migrate"]["scope"] == "repository"


@pytest.mark.req("PK-MIG-026", "PK-ARCH-013")
def test_table_equals_the_frozen_field_mapping() -> None:
    assert migration.check(table(), contract()["field_mapping"]) == []
    packaged = json.loads((DATA / "v0-mapping.json").read_text("utf-8"))
    assert packaged == table()
    page = (REPO / "docs/reference/migration.md").read_text("utf-8")
    assert "| `/spec/decided_at` | mapped | `/spec/date` |" in page
    assert "a deterministic order changes" in page


def _change(edit) -> list:
    changed = copy.deepcopy(table())
    edit(changed["mappings"])
    return migration.check(changed, contract()["field_mapping"])


@pytest.mark.req("PK-MIG-026", "PK-ARCH-013")
def test_a_changed_table_fails_the_drift_check() -> None:
    def rows(mappings, name="DecisionRecord"):
        return mappings[name]["rows"]

    edits = [
        lambda m: rows(m).pop(0),
        lambda m: rows(m)[1].update(target="/spec/kind"),
        lambda m: rows(m)[0].update(treatment="mapped"),
        lambda m: rows(m)[9].update(transform="copy"),
        lambda m: rows(m)[9].update(transform="guess"),
        lambda m: rows(m)[1].update(value="Decision"),
        lambda m: rows(m).reverse(),
        lambda m: m["DecisionRecord"].update(other="kept"),
        lambda m: m["DecisionRecord"].update(supplementName=False),
        lambda m: m["DecisionRecord"]["supplementOnly"].append("/spec/date"),
        lambda m: m["DecisionRecord"]["fixed"][0].update(value="v2"),
        lambda m: m["DecisionRecord"].pop("name"),
        lambda m: m["Skill"]["fixed"].pop(),
        lambda m: m["Skill"]["files"].pop(),
        lambda m: m.pop("Skill"),
        lambda m: m.update(Extra=m["Skill"]),
    ]
    for index, edit in enumerate(edits):
        assert _change(edit), index


@pytest.mark.req("PK-MIG-026", "PK-ARCH-013")
def test_a_changed_frozen_rule_fails_the_drift_check() -> None:
    frozen = contract()["field_mapping"]
    row = next(
        r for r in frozen["DecisionRecord"] if r["source"] == "/spec/context"
    )
    row["rule"] = "copied, upper-cased"
    failures = migration.check(table(), frozen)
    assert failures and all(code == migration.DRIFT for code, _ in failures)
    frozen = contract()["field_mapping"]
    frozen["Skill"].append({"source": "none", "target": "/x", "rule": "new"})
    assert migration.check(table(), frozen)


@pytest.mark.req("PK-MIG-026")
def test_generation_fails_on_a_drifting_table(tmp_path: Path) -> None:
    import shutil

    for name in ("docs/specs", "ontology", "fixtures"):
        shutil.copytree(REPO / name, tmp_path / name)
    shutil.copy(REPO / "pyproject.toml", tmp_path / "pyproject.toml")
    assert generate.main([], tmp_path) == 0
    source = tmp_path / "ontology" / "source" / "v0-mapping.json"
    changed = json.loads(source.read_text("utf-8"))
    changed["mappings"]["Skill"]["rows"].pop()
    source.write_text(json.dumps(changed), encoding="utf-8")
    assert generate.main(["--check"], tmp_path) == 1
    with pytest.raises(generate.GenerationError):
        generate.build(tmp_path)


@pytest.mark.req("PK-MIG-026")
def test_every_inventory_field_has_a_row_or_the_other_row() -> None:
    path = REPO / "tests/fixtures/v0-schemas/field-inventory.json"
    inventory = json.loads(path.read_text("utf-8"))
    assert len(inventory["tags"]) == 67
    assert inventory["tags"][0] == "v0.8.0"
    assert inventory["tags"][-1] == "v0.28.8"
    mappings = table()["mappings"]
    by_kind = {m["sourceKind"]: m for m in mappings.values()}
    assert set(inventory["sources"]) == set(by_kind)
    for kind, source in inventory["sources"].items():
        assert source["fields"] and source["blobs"], kind
        mapping = by_kind[kind]
        named = {row["source"] for row in mapping["rows"]}
        derived = mapping.get("name")
        if derived:
            named.add(derived["source"])
        for field in source["fields"]:
            assert field in named or mapping["other"] in (
                "annotated",
                "kept",
            ), (kind, field)
    # Every field of the decision record and process schemas has a row
    # of its own; only Artifact and Skill rely on the other row (N-22).
    for kind in ("DecisionRecord", "Process"):
        named = {row["source"] for row in by_kind[kind]["rows"]}
        assert set(inventory["sources"][kind]["fields"]) <= named, kind


def test_every_transformation_of_the_table_is_in_the_closed_set() -> None:
    used = {
        row["transform"]
        for mapping in table()["mappings"].values()
        for row in mapping["rows"]
        if "transform" in row
    }
    used |= {
        mapping["name"]["transform"]
        for mapping in table()["mappings"].values()
        if "name" in mapping
    }
    assert used == set(migration.TRANSFORMS)
    assert set(migration.RULES.values()) <= set(migration.TRANSFORMS)


@pytest.mark.req("PK-MIG-007", "PK-MIG-017", "PK-ARCH-013")
def test_annotation_limits_come_from_the_metadata_schema() -> None:
    """Verification round 1, F-07: one source, with a drift check."""
    schema = json.loads(
        (DATA / "schemas" / "resource-metadata.schema.json").read_text("utf-8")
    )
    preservation = contract()["preservation"]
    limits, failures = migration.annotation_limits(schema, preservation)
    assert failures == []
    assert limits == {"annotations": 64, "key": 317, "value": 4096}
    changed = copy.deepcopy(schema)
    changed["properties"]["annotations"]["additionalProperties"][
        "maxLength"
    ] = 8192
    _, failures = migration.annotation_limits(changed, preservation)
    assert failures == [(migration.DRIFT, "v0-mapping annotation limits")]
    page = (REPO / "docs/reference/migration.md").read_text("utf-8")
    assert "at most 4096 characters, its key at most 317" in page
    assert "sideEffects: project-mutating" in page
    assert 'applicability: {profiles: ["*"]}' in page
