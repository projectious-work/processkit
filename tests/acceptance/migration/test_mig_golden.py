"""v0-migration@v1 journey 8: the conversion against every golden
corpus at ``tests/golden/v0-migration/`` (PK-MIG-007, PK-MIG-025,
PK-MIG-026).

The corpora are part of the contract (``verification.golden_corpora``);
these tests read them as data and run the command on a copy.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import helpers_migration as m
import helpers_part2 as h2
import pytest


def _tree(root: Path) -> dict[str, bytes]:
    return {p: b for p, b in m.snapshot(root).items()
            if not p.startswith(".processkit/")}


def _golden_diagnostics(corpus: Path) -> list[dict]:
    path = corpus / "expected-diagnostics.json"
    return json.loads(path.read_text(encoding="utf-8"))


def _key(entry: dict) -> tuple:
    return (entry.get("file", ""), entry["code"],
            entry.get("pointer", ""))


def _run(cli, git, repo: Path, name: str) -> dict:
    """Step 1: copy input/, commit, run ``migrate --from v0 --yes``."""
    shutil.copytree(m.GOLDEN / name / "input", repo, dirs_exist_ok=True,
                    symlinks=True)
    git.commit_all(repo, f"corpus {name}")
    return h2.envelope(m.migrate(cli, repo, "--yes"), command="migrate")


@pytest.mark.req("PK-MIG-025", "v0-migration/J8")
@pytest.mark.parametrize("name", m.CORPORA)
def test_corpus_exists_with_input_and_golden_diagnostics(name):
    corpus = m.GOLDEN / name
    assert (corpus / "input").is_dir(), corpus
    assert (corpus / "input" / "processkit.toml").is_file()
    golden = _golden_diagnostics(corpus)
    assert isinstance(golden, list)
    for entry in golden:
        assert {"code", "severity", "file"} <= set(entry) <= {
            "code", "severity", "file", "pointer"}, entry
    order = [(e["file"], e["code"]) for e in golden]
    assert order == sorted(order)
    manual = [e for e in golden if e["code"] in m.MANUAL_ACTIONS]
    if not manual and name != "unsupported-release":
        assert (corpus / "expected").is_dir(), corpus


@pytest.mark.req("PK-MIG-025", "v0-migration/J8")
@pytest.mark.parametrize("name", ["v0.8-flat", "v0.24-nested", "v0.28-v2"])
def test_format_corpus_holds_every_converted_type(name):
    """``every_corpus_contains``: a decision record, a skill, and a
    process definition."""
    base = m.GOLDEN / name / "input" / "context"
    assert list((base / "decisions").glob("*.md"))
    assert list((base / "skills").rglob("SKILL.md"))
    assert (list((base / "processes").glob("*.md"))
            or list((base / "artifacts").glob("*.md")))


@pytest.mark.req("PK-MIG-025", "v0-migration/J8")
@pytest.mark.parametrize("name", m.CORPORA)
def test_corpus_holds_a_log_entry_a_work_item_and_a_note(name):
    base = m.GOLDEN / name / "input" / "context"
    for folder in ("logs", "workitems", "notes"):
        assert list((base / folder).rglob("*.md")), folder


@pytest.mark.req("PK-MIG-007", "PK-MIG-025", "v0-migration/J8")
@pytest.mark.parametrize("name", m.CORPORA)
def test_corpus_yields_its_golden_tree(cli, git, repo, name):
    _run(cli, git, repo, name)
    expected = m.GOLDEN / name / "expected"
    if not expected.is_dir():
        expected = m.GOLDEN / name / "input"
    assert _tree(repo) == _tree(expected)


@pytest.mark.req("PK-MIG-007", "PK-MIG-025", "PK-MIG-020",
                 "v0-migration/J8")
@pytest.mark.parametrize("name", m.CORPORA)
def test_corpus_yields_its_golden_diagnostics(cli, git, repo, name):
    env = _run(cli, git, repo, name)
    golden = sorted(_golden_diagnostics(m.GOLDEN / name), key=_key)
    actual = sorted(
        ({k: d[k] for k in ("code", "severity", "file", "pointer")
          if k in d} for d in env["diagnostics"]), key=_key)
    assert [(d["code"], d["severity"], d.get("file")) for d in actual] == [
        (d["code"], d["severity"], d.get("file")) for d in golden]
    for got, want in zip(actual, golden):
        if "pointer" in want:
            assert got.get("pointer") == want["pointer"], want


@pytest.mark.req("PK-MIG-007", "PK-MIG-026", "v0-migration/J8")
@pytest.mark.parametrize("name", m.CORPORA)
def test_every_member_of_a_corpus_source_has_a_treatment(
        cli, git, repo, name):
    """Step 2: every member of the front matter root, of ``metadata``,
    of ``spec``, and of ``metadata.processkit`` of every converted
    source appears in the per-run ``fields`` of its item."""
    env = _run(cli, git, repo, name)
    source_root = m.GOLDEN / name / "input"
    for entry in env["data"]["items"]:
        if entry["status"] != "convertible":
            continue
        main = [p for p in entry["sourcePaths"] if p.endswith(".md") and (
            entry["sourceKind"] != "Skill" or p.endswith("/SKILL.md"))]
        text = (source_root / main[0]).read_bytes().decode("utf-8")
        text = text.replace("\r\n", "\n")
        front = h2.yaml12_load_all(
            text[len("---\n"):text.index("\n---\n") + 1])[0]
        expanded = ["metadata", "spec"]
        members = []
        for name_, value in front.items():
            if name_ in expanded and isinstance(value, dict):
                for inner, deep in value.items():
                    if (entry["sourceKind"] == "Skill"
                            and name_ == "metadata"
                            and inner == "processkit"
                            and isinstance(deep, dict)):
                        members += [f"/metadata/processkit/{k}"
                                    for k in deep]
                    else:
                        members.append(f"/{name_}/{inner}")
            else:
                members.append(f"/{name_}")
        reported = {f["source"] for f in entry["fields"]}
        missing = [p for p in members if p not in reported]
        assert missing == [], (entry["sourcePaths"][0], missing)
        assert {f["treatment"] for f in entry["fields"]} <= {
            "mapped", "annotated", "kept", "supplement"}
