"""``processkit migrate`` through the real CLI entry point in temporary
Git repositories built from the golden corpora (PK1-P7 WP7-08, WP7-10:
corpus conformance and the proofs of baseline section 7)."""

from __future__ import annotations

import hashlib
import io
import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

from fakes.context import services
from fakes.corpora import GOLDEN, NAMES, WITH_TREE, golden_diagnostics, shape
from fakes.gitrepo import git
from processkit.cli import table
from processkit.cli.main import main

S = services()
B = "https://schemas.projectious.work/processkit/v1/"
ENVELOPE = S.schemas.validator(B + "cli/result-envelope.schema.json")
DATA = S.schemas.validator(B + "v0-migration/migrate-result.schema.json")
SKILL = "context/skills/process/release-notes/scripts/collect.sh"


class Run:
    def __init__(self, code: int, out: str, err: str) -> None:
        self.code, self.out, self.err = code, out, err

    @property
    def json(self) -> dict:
        document = json.loads(self.out)
        ENVELOPE.validate(document)
        if document["command"] == "migrate" and document.get("data"):
            DATA.validate(document["data"])
        return document

    @property
    def codes(self) -> list[str]:
        return sorted(d["code"] for d in self.json["diagnostics"])


def run(*argv: str, cwd: Path) -> Run:
    out, err = io.StringIO(), io.StringIO()
    previous = os.getcwd()
    os.chdir(cwd)
    try:
        code = main(
            list(argv),
            stdin=io.StringIO(""),
            stdout=out,
            stderr=err,
            environ={},
        )
    finally:
        os.chdir(previous)
    return Run(code, out.getvalue(), err.getvalue())


def migrate(*argv: str, cwd: Path) -> Run:
    return run("migrate", "--from", "v0", *argv, cwd=cwd)


def digests(root: Path) -> dict[str, str]:
    """Every file of the working tree, tracked or not, without .git."""
    return {
        path.relative_to(root).as_posix(): hashlib.sha256(
            path.read_bytes()
        ).hexdigest()
        for path in sorted(root.rglob("*"))
        if path.is_file() and ".git" not in path.relative_to(root).parts
    }


def git_state(root: Path) -> tuple[str, str, str]:
    return (
        git(root, "rev-parse", "HEAD"),
        git(root, "ls-files", "--stage"),
        git(root, "for-each-ref"),
    )


@pytest.fixture()
def corpus(git_env: Path):
    def make(name: str) -> Path:
        root = git_env / name
        shutil.copytree(GOLDEN / name / "input", root)
        git(root, "init", "-q", "-b", "main")
        git(root, "add", "-A")
        git(root, "commit", "-q", "-m", "input")
        return root

    return make


@pytest.mark.req("PK-MIG-007", "PK-MIG-025", "PK-MIG-012", "PK-MIG-013")
@pytest.mark.parametrize("name", NAMES)
def test_corpus_conformance(name: str, corpus) -> None:
    root = corpus(name)
    before, state = digests(root), git_state(root)
    done = migrate("--yes", "-o", "json", cwd=root)
    result = done.json
    assert result["command"] == "migrate"
    assert shape(result["diagnostics"]) == golden_diagnostics(name)
    assert git_state(root) == state
    after = digests(root)
    if name not in WITH_TREE:
        assert done.code == 1 and result["outcome"] == "failed"
        assert result["changes"] == [] and after == before
        assert git(root, "status", "--porcelain") == ""
        return
    assert done.code == 0 and result["outcome"] == "succeeded"
    expected = digests(GOLDEN / name / "expected")
    assert after == expected
    changed = {c["path"]: c["action"] for c in result["changes"]}
    assert result["changes"] == result["plan"]["changes"]
    # The reported changes are exactly what Git sees; nothing is staged.
    status = git(root, "status", "--porcelain", "--untracked-files=all", "-z")
    seen = {entry[3:]: entry[:2] for entry in status.split("\0") if entry}
    assert set(seen) == set(changed)
    for path, action in changed.items():
        assert (
            seen[path]
            == {"create": "??", "delete": " D", "replace": " M"}[action]
        )
    # History: every file that is no plan target keeps its digest.
    for path in set(before) | set(after):
        if path not in changed:
            assert before.get(path) == after.get(path), path
    # No empty directory remains below context/.
    for directory in (root / "context").rglob("*"):
        if directory.is_dir():
            assert any(directory.iterdir()), directory
    assert not [p for p in after if "processkit-tmp" in p or p.endswith(".bak")]
    valid = run("validate", "-o", "json", cwd=root).json
    assert valid["diagnostics"] == [] and valid["outcome"] == "succeeded"
    listed = run("get", "DecisionRecord", "-o", "json", cwd=root).json
    assert listed["outcome"] == "succeeded"
    # Second run: uncommitted, then committed.
    for commit in (False, True):
        if commit:
            git(root, "add", "-A")
            git(root, "commit", "-q", "-m", "migrated")
        tree = digests(root)
        again = migrate("-o", "json", cwd=root)
        assert again.code == 0
        assert "migration.nothing-to-migrate" in again.codes
        assert again.json["changes"] == [] and again.json["data"]["items"] == []
        assert digests(root) == tree


@pytest.mark.req("PK-MIG-003", "PK-MIG-001", "PK-MIG-022", "PK-CLI-004")
def test_journey_1_analyse_and_plan_without_writing(corpus) -> None:
    root = corpus("v0.28-v2")
    before, state = digests(root), git_state(root)
    text = migrate("--dry-run", cwd=root)
    assert text.code == 0 and "error:" not in text.err
    assert "warning: migration.unreadable-file" in text.err
    lines = text.out.splitlines()
    assert lines[0] == "Migration from v0 (release v0.28.8):"
    assert (
        "  convert DecisionRecord "
        "DEC-20260701_0900-GrandGlade-no-state-directories -> DecisionRecord/"
        "dec-20260701-0900-grandglade-no-state-directories" in lines
    )
    assert "  convert Skill SKILL-event-log -> Skill/event-log" in lines
    assert (
        "  convert Artifact ART-20260702_1000-CalmRiver-release-process -> "
        "ProcessSpecification/release-process" in lines
    )
    assert "Untouched v0 items: LogEntry 1, Note 1, WorkItem 1" in lines
    plan_at = next(i for i, line in enumerate(lines) if line.startswith("Plan"))
    assert plan_at > lines.index(
        "Untouched v0 items: LogEntry 1, Note 1, WorkItem 1"
    )
    assert "  create context/processes/release-process.json" in lines
    assert "\x1b" not in text.out
    done = migrate("--dry-run", "-o", "json", cwd=root)
    result = done.json
    assert done.code == 0
    assert "Migration from v0" not in done.out and "Plan for" not in done.out
    assert result["data"]["source"] == {"v0Release": "v0.28.8"}
    assert {i["status"] for i in result["data"]["items"]} == {"convertible"}
    assert [u["kind"] for u in result["data"]["untouched"]] == [
        "LogEntry",
        "Note",
        "WorkItem",
    ]
    assert result["changes"] == [] and len(result["plan"]["changes"]) == 12
    assert digests(root) == before and git_state(root) == state
    assert git(root, "status", "--porcelain") == ""
    again = migrate("--dry-run", "-o", "json", cwd=root)
    assert again.out == done.out


@pytest.mark.req("PK-MIG-002", "PK-MIG-008", "PK-MIG-011")
def test_journey_3_history_stays_untouched(corpus) -> None:
    root = corpus("v0.28-v2")
    private = (
        "context/notes/private/NOTE-20260704_0600-ShyMole-private-thought.md"
    )
    assert private not in git(root, "ls-files")
    history = {
        path: digest
        for path, digest in digests(root).items()
        if path.startswith(
            ("context/logs/", "context/notes/", "context/workitems/")
        )
    }
    assert private in history and len(history) == 5
    done = migrate("--yes", "-o", "json", cwd=root)
    result = done.json
    assert done.code == 0
    assert not [c for c in result["plan"]["changes"] if c["path"] in history]
    warnings = [d for d in result["diagnostics"] if d["severity"] == "warning"]
    assert [d["code"] for d in warnings] == ["migration.unreadable-file"]
    assert {u["kind"]: u["count"] for u in result["data"]["untouched"]} == {
        "LogEntry": 1,
        "Note": 1,
        "WorkItem": 1,
    }
    after = digests(root)
    assert {path: after[path] for path in history} == history
    valid = run("validate", "-o", "json", cwd=root).json
    assert valid["diagnostics"] == []


@pytest.mark.req("PK-MIG-004", "PK-CLI-036", "PK-CLI-052")
def test_journey_4_an_uncommitted_target_refuses(corpus) -> None:
    root = corpus("v0.24-nested")
    (root / SKILL).write_text("#!/bin/sh\nedited\n", encoding="utf-8")
    (root / "notes.txt").write_text("mine\n", encoding="utf-8")
    before = digests(root)
    done = migrate("--dry-run", "-o", "json", cwd=root)
    found = [
        d
        for d in done.json["diagnostics"]
        if d["code"] == "storage.target-not-committed"
    ]
    assert [(d["file"], d["severity"]) for d in found] == [(SKILL, "warning")]
    assert done.code == 0 and digests(root) == before
    for argv in (("--dry-run=server",), ("--yes",)):
        done = migrate(*argv, "-o", "json", cwd=root)
        result = done.json
        found = [d for d in result["diagnostics"] if d["severity"] == "error"]
        assert [(d["code"], d["file"], d["category"]) for d in found] == [
            ("storage.target-not-committed", SKILL, "refused")
        ]
        assert done.code == 4 and result["outcome"] == "refused"
        assert result["changes"] == [] and digests(root) == before
    command = next(c for c in table.COMMANDS if c.path == "migrate")
    assert set(command.options) == {"from_version", "dry_run", "yes"}
    git(root, "add", SKILL)
    git(root, "commit", "-q", "-m", "edit")
    done = migrate("--yes", cwd=root)
    assert done.code == 0
    assert "create context/skills/release-notes/skill.json" in done.out
    assert f"delete {SKILL}" in done.out
    moved = root / "context/skills/release-notes/scripts/collect.sh"
    assert moved.read_text("utf-8") == "#!/bin/sh\nedited\n"
    assert (root / "notes.txt").read_text("utf-8") == "mine\n"


@pytest.mark.req("PK-MIG-005", "PK-MIG-016", "PK-MIG-017")
def test_journey_5_unknown_fields_are_kept_or_the_run_stops(corpus) -> None:
    root = corpus("unknown-fields")
    done = migrate("--dry-run", "-o", "json", cwd=root)
    assert done.code == 1
    long = "context/decisions/DEC-20260802_1000-DeepFjord-archive-research.md"
    errors = [d for d in done.json["diagnostics"] if d["severity"] == "error"]
    assert [(d["code"], d["file"], d["pointer"]) for d in errors] == [
        ("migration.field-not-preservable", long, "/spec/research_notes")
    ]
    git(root, "rm", "-q", long)
    git(root, "commit", "-q", "-m", "remove")
    assert migrate("--yes", cwd=root).code == 0
    name = "dec-20260801-0900-brightelk-conventional-commits"
    text = (root / f"context/decisions/{name}.md").read_text("utf-8")
    front = json.loads(text[8:].split("\n---\n")[0])
    prefix = "v0.processkit.projectious.work/"
    notes = front["metadata"]["annotations"]
    assert notes[prefix + "spec/related"] == (
        '["DEC-20260620_1030-MerryWren-squash-merge",'
        '"BACK-20260802_0900-NeatSwan-follow-up"]'
    )
    assert notes[prefix + "owner_team"] == '"platform"'
    assert notes[prefix + "metadata/reviewed_by"] == '"ACTOR-ada"'
    assert run("validate", cwd=root).code == 0


@pytest.mark.req("PK-MIG-021", "PK-MIG-020")
def test_journey_6_manual_actions_in_text_mode(corpus) -> None:
    root = corpus("manual-actions")
    before = digests(root)
    done = migrate("--yes", cwd=root)
    assert done.code == 1 and digests(root) == before
    assert done.out == ""
    assert "Migration from v0 (no provenance marker):" in done.err
    assert "  blocked Process PROC-code-review (manual action required)" in (
        done.err
    )
    assert "Plan for migrate" in done.err
    assert done.err.count("error: migration.") == 10
    assert done.err.count("fix: ") >= 10
    assert "context/processes/PROC-code-review.md" in done.err
    assert "?" not in done.err.split("Plan for migrate")[0]
    assert "[y/N]" not in done.err and "confirm" not in done.err.lower()


@pytest.mark.req("PK-MIG-009", "PK-MIG-012", "PK-MIG-023", "PK-MIG-024")
def test_journey_9_unsupported_sources_and_options(corpus, repo: Path) -> None:
    root = corpus("unsupported-release")
    before = digests(root)
    done = migrate("-o", "json", cwd=root)
    assert done.codes == ["migration.unsupported-v0-release"]
    assert done.code == 1 and digests(root) == before
    assert "plan" not in done.json
    assert run("init", "--yes", cwd=repo).code == 0
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "init")
    state = digests(repo)
    done = run("migrate", "-o", "json", cwd=repo)
    result = done.json
    assert done.code == 0 and result["data"]["mode"] == "content-api"
    assert [(d["code"], d["severity"]) for d in result["diagnostics"]] == [
        ("migration.nothing-to-migrate", "info")
    ]
    assert digests(repo) == state and result["changes"] == []
    done = run("migrate", "--from", "v1", "-o", "json", cwd=repo)
    assert done.code == 2 and done.codes == ["cli.invalid-option-value"]
    git(root, "rm", "-q", "processkit.toml")
    git(root, "commit", "-q", "-m", "no config")
    before = digests(root)
    done = migrate("-o", "json", cwd=root)
    assert done.codes == ["cli.root-not-found"] and done.code != 0
    assert digests(root) == before


@pytest.mark.req("PK-MIG-027")
def test_journey_10_leftovers_are_reported_and_not_changed(corpus) -> None:
    root = corpus("v0.24-nested")
    done = migrate("--dry-run", "-o", "json", cwd=root)
    result = done.json
    left = [
        d
        for d in result["diagnostics"]
        if d["code"] == "migration.leftover-in-content-location"
    ]
    assert [(d["file"], d["severity"]) for d in left] == [
        ("context/skills/INDEX.md", "warning"),
        ("context/skills/_lib/processkit/__init__.py", "warning"),
    ]
    planned = {c["path"] for c in result["plan"]["changes"]}
    assert not planned & {d["file"] for d in left} and done.code == 0


@pytest.mark.req("PK-MIG-008", "PK-STORE-013")
def test_a_link_or_fifo_in_place_of_a_tracked_source(corpus, git_env) -> None:
    root = corpus("v0.24-nested")
    source = root / (
        "context/decisions/DEC-20260620_1030-MerryWren-squash-merge.md"
    )
    outside = git_env / "outside.md"
    outside.write_text(
        source.read_text("utf-8").replace("Squash-merge", "LEAKED"), "utf-8"
    )
    source.unlink()
    os.symlink(outside, source)
    done = migrate("--dry-run", "-o", "json", cwd=root)
    assert "LEAKED" not in done.out and done.code == 1
    assert "migration.unreadable-source" in done.codes
    source.unlink()
    os.mkfifo(source)
    done = migrate("--dry-run", "-o", "json", cwd=root)
    assert "migration.unreadable-source" in done.codes
    source.unlink()
    skills = root / "context" / "skills"
    shutil.move(str(skills), str(git_env / "moved-skills"))
    os.symlink(git_env / "moved-skills", skills)
    done = migrate("--yes", "-o", "json", cwd=root)
    assert done.code == 1 and done.json["changes"] == []
    assert (git_env / "moved-skills/INDEX.md").is_file()


@pytest.mark.req("PK-MIG-004", "PK-STORE-056")
def test_untracked_and_staged_sources_are_not_migrated(corpus) -> None:
    root = corpus("v0.24-nested")
    extra = root / "context/decisions/DEC-20260701_0000-NewOne-untracked.md"
    text = (
        root / "context/decisions/DEC-20260620_1030-MerryWren-squash-merge.md"
    ).read_text("utf-8")
    extra.write_text(text.replace("MerryWren", "NewOne"), encoding="utf-8")
    done = migrate("--dry-run", "-o", "json", cwd=root)
    ids = [i["sourceId"] for i in done.json["data"]["items"]]
    assert not [i for i in ids if "NewOne" in i]
    git(root, "add", str(extra))
    done = migrate("--yes", "-o", "json", cwd=root)
    assert done.code == 4
    assert [
        d["file"] for d in done.json["diagnostics"] if d["severity"] == "error"
    ] == [extra.relative_to(root).as_posix()]


def test_migrate_is_not_a_stub_and_help_names_both_modes(repo: Path) -> None:
    command = next(c for c in table.COMMANDS if c.path == "migrate")
    assert not command.later_phase and command.needs_root and command.writing
    assert "migrate" not in S.release["laterPhaseCommands"]
    done = subprocess.run(
        ["git", "status", "--porcelain"], cwd=repo, capture_output=True
    )
    assert done.returncode == 0
    shown = run("migrate", "--help", cwd=repo)
    assert shown.code == 0 and "--from" in shown.out


@pytest.mark.req("PK-CLI-036", "PK-CLI-052", "PK-MIG-004")
def test_fu10_a_merge_conflict_in_a_history_file(corpus) -> None:
    """PK1-P7 verification round 2, R-02, with its reproduction."""
    root = corpus("v0.28-v2")
    plain = migrate("--dry-run", "-o", "json", cwd=root).json
    log = next(
        path for path in sorted(digests(root)) if "context/logs/" in path
    )
    git(root, "checkout", "-q", "-b", "other")
    (root / log).write_text("theirs\n", encoding="utf-8")
    git(root, "commit", "-q", "-am", "theirs")
    git(root, "checkout", "-q", "main")
    (root / log).write_text("ours\n", encoding="utf-8")
    git(root, "commit", "-q", "-am", "ours")
    merged = subprocess.run(
        ["git", "merge", "other"], cwd=root, capture_output=True, check=False
    )
    assert merged.returncode != 0
    before, state = digests(root), git_state(root)
    dry = migrate("--dry-run", "-o", "json", cwd=root)
    added = [
        d for d in dry.json["diagnostics"] if d not in plain["diagnostics"]
    ]
    assert [(d["code"], d["severity"], d["file"]) for d in added] == [
        ("storage.target-not-committed", "warning", log)
    ]
    assert "target" not in added[0]["message"].lower()
    assert dry.code == 0 and dry.json["outcome"] == "succeeded"
    assert dry.json["data"]["items"] == plain["data"]["items"]
    assert dry.json["plan"]["changes"] == plain["plan"]["changes"]
    for mode in (("--dry-run=server",), ("--yes",)):
        real = migrate(*mode, "-o", "json", cwd=root)
        assert real.code == 4 and real.json["outcome"] == "refused"
        assert [
            (d["code"], d["severity"], d["file"])
            for d in real.json["diagnostics"]
        ] == [("storage.target-not-committed", "error", log)]
        assert real.json["changes"] == []
    assert digests(root) == before and git_state(root) == state
