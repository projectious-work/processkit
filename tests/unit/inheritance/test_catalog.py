"""The inheritance codes of the catalog (PK-INH-054; baseline N-19)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
import yaml

REPO = Path(__file__).resolve().parents[3]
DATA = REPO / "src" / "processkit" / "_data"
SCHEMA = (
    REPO
    / "docs"
    / "specs"
    / "cli"
    / "v1"
    / "schemas"
    / "diagnostic.schema.json"
)


def owned() -> list[dict]:
    text = (
        REPO / "docs" / "specs" / "inheritance" / "v1" / "interfaces.yaml"
    ).read_text("utf-8")
    return yaml.safe_load(text)["errors"]["owned"]


def catalog() -> dict:
    return json.loads((DATA / "diagnostics.json").read_text("utf-8"))["codes"]


@pytest.mark.req("PK-INH-054")
def test_catalog_equals_the_errors_block_of_inheritance() -> None:
    codes = catalog()
    listed = owned()
    assert len(listed) == 20
    mine = {c for c in codes if c.startswith("inheritance.")}
    assert mine == {entry["code"] for entry in listed}
    for entry in listed:
        made = codes[entry["code"]]
        assert made["scope"] == entry["scope"], entry["code"]
        # Warning-only codes have no category in the specification;
        # the catalog uses ``validation`` (baseline N-19).
        assert made["category"] == entry.get("category", "validation")
        severity = entry.get("severity", "error")
        if entry["code"] == "inheritance.lock-outdated":
            # error in validate; warning elsewhere (PK-INH-045)
            assert made["severity"] == "warning"
        else:
            assert made["severity"] == severity
        if "next_action" in entry:
            assert made["nextAction"] == entry["next_action"]


@pytest.mark.req("PK-INH-054", "PK-MCP-048")
def test_every_code_has_a_next_action_of_the_closed_set() -> None:
    allowed = json.loads(SCHEMA.read_text("utf-8"))["properties"]
    allowed = set(allowed["nextAction"]["enum"])
    for code, made in catalog().items():
        assert made.get("nextAction") in allowed, code
    codes = catalog()
    assert codes["cli.upstream-not-fetched"]["nextAction"] == "run-fetch"
    assert codes["inheritance.lock-outdated"]["nextAction"] == "run-fetch"
    assert codes["inheritance.upstream-unreachable"]["nextAction"] == "rerun"
    assert (
        codes["inheritance.unknown-upstream"]["nextAction"] == "fix-invocation"
    )
