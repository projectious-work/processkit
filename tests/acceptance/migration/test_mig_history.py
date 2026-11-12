"""v0-migration@v1 journey 3: v0 logs, events, work items, and memory
records stay untouched (PK-MIG-002, PK-MIG-008, PK-MIG-011)."""

from __future__ import annotations

import helpers_migration as m
import helpers_part2 as h2
import pytest

UNREADABLE = "context/logs/2026/04/LOG-20260411_0000-Broken.md"
PRIVATE = "context/notes/private/NOTE-20260405_0000-Private.md"
HISTORY_DIRS = ("context/logs/", "context/workitems/", "context/notes/")


@pytest.fixture
def v(cli, git, repo):
    """Journey 3 state: v0.28 content, an unreadable log file
    (tracked), and an untracked note below context/notes/private/."""
    v = m.build(cli, git, repo, "v0.28", commit=False)
    v.write(UNREADABLE, "---\nkind: [LogEntry\nmetadata: {id: 1\n---\n"
                        "\nBroken front matter.\n")
    git.commit_all(repo, "v0 content")
    v.write(PRIVATE, m.history_text("Note", "NOTE-20260405_0000-Private"))
    return v


def _history(repo) -> dict[str, bytes]:
    """Every log, work-item, and note file, tracked or not."""
    return {p: b for p, b in m.files(repo).items()
            if p.startswith(HISTORY_DIRS)}


@pytest.mark.req("PK-MIG-002", "PK-MIG-008", "PK-MIG-011",
                 "v0-migration/J3")
def test_apply_leaves_history_byte_identical(cli, v):
    before = _history(v.repo)
    assert set(v.history) - {
        "context/artifacts/ART-20260503_1424-ModelSpec-x.md"} <= set(
        before)
    assert UNREADABLE in before and PRIVATE in before
    env = m.result(m.migrate(cli, v.repo, "--yes"), rc=0)
    assert env["outcome"] == "succeeded"
    for change in env["plan"]["changes"] + env["changes"]:
        assert not change["path"].startswith(HISTORY_DIRS), change
    assert _history(v.repo) == before


@pytest.mark.req("PK-MIG-011", "v0-migration/J3")
def test_unreadable_file_elsewhere_is_a_warning(cli, v):
    env = m.result(m.migrate(cli, v.repo, "--dry-run"), rc=0)
    found = m.diags(env, m.UNREADABLE_FILE, UNREADABLE)
    assert len(found) == 1
    assert found[0]["severity"] == "warning"
    assert m.errors(env) == []
    assert not [i for i in env["data"]["items"]
                if UNREADABLE in i["sourcePaths"]]


@pytest.mark.req("PK-MIG-011")
def test_non_utf8_file_elsewhere_is_a_warning(cli, git, repo):
    v = m.build(cli, git, repo, "v0.28", commit=False)
    path = "context/notes/NOTE-20260406_0000-Latin1.md"
    raw = b"---\nkind: Note\nmetadata:\n  id: NOTE-\xff\xfe\n---\n"
    v.write(path, raw)
    git.commit_all(repo, "v0 content")
    env = m.result(m.migrate(cli, repo, "--yes"), rc=0)
    found = m.diags(env, m.UNREADABLE_FILE, path)
    assert found and found[0]["severity"] == "warning"
    assert (repo / path).read_bytes() == raw


@pytest.mark.req("PK-MIG-002", "PK-MIG-008", "PK-MIG-022",
                 "v0-migration/J3")
def test_untouched_counts_tracked_items_per_kind(cli, v):
    data = m.result(m.migrate(cli, v.repo, "--dry-run"), rc=0)["data"]
    assert data["untouched"] == [
        {"kind": "Artifact", "count": 1},
        {"kind": "LogEntry", "count": 2},
        {"kind": "Note", "count": 1},
        {"kind": "WorkItem", "count": 1},
    ]


@pytest.mark.req("PK-MIG-002", "PK-MIG-022")
def test_every_other_v0_kind_is_counted_and_untouched(cli, git, repo):
    v = m.build(cli, git, repo, "v0.24", commit=False)
    v.add_history("context/actors/ACTOR-owner.md", "Actor", "ACTOR-owner")
    v.add_history("context/roles/ROLE-reviewer.md", "Role",
                  "ROLE-reviewer")
    v.add_history("context/roles/ROLE-author.md", "Role", "ROLE-author")
    v.add_history("context/bindings/BIND-20260401_0000-Owner.md",
                  "Binding", "BIND-20260401_0000-Owner")
    v.add_history("context/migrations/MIG-20260401_0000-Upgrade.md",
                  "Migration", "MIG-20260401_0000-Upgrade")
    v.add_history("context/state-machines/workitem.md", "StateMachine",
                  "SM-workitem")
    git.commit_all(repo, "v0 content")
    before = m.files(repo)
    env = m.result(m.migrate(cli, repo, "--yes"), rc=0)
    assert env["data"]["untouched"] == v.untouched
    after = m.files(repo)
    for path in v.history:
        assert after[path] == before[path], path


@pytest.mark.req("PK-MIG-002", "PK-MIG-013")
@pytest.mark.parametrize("layout", list(m.LAYOUTS))
@pytest.mark.parametrize("args", [("--dry-run",), ("--dry-run=server",),
                                  ("--yes",)])
def test_every_file_that_is_not_a_source_keeps_path_and_bytes(
        cli, git, repo, layout, args):
    v = m.build(cli, git, repo, layout)
    before = m.files(repo)
    m.result(m.migrate(cli, repo, *args), rc=0)
    after = m.files(repo)
    for path, raw in before.items():
        if path not in v.source_files:
            assert after.get(path) == raw, path


@pytest.mark.req("PK-MIG-002", "PK-MIG-008")
def test_templates_stay_byte_identical(cli, v):
    before = {p: b for p, b in m.files(v.repo).items()
              if p.startswith("context/templates/")}
    assert before
    m.result(m.migrate(cli, v.repo, "--yes"), rc=0)
    after = {p: b for p, b in m.files(v.repo).items()
             if p.startswith("context/templates/")}
    assert after == before


@pytest.mark.req("PK-MIG-002", "v0-migration/J3")
def test_no_v1_item_originates_from_history(cli, v):
    m.result(m.migrate(cli, v.repo, "--yes"), rc=0)
    forbidden = {
        m.name_from_id(p.rsplit("/", 1)[1][:-len(".md")])
        for p in list(_history(v.repo)) + v.history
    }
    for kind, _plural, _short in h2.TYPE_NAMES:
        names = m.listed(cli, v.repo, kind, "-A")
        assert not forbidden & set(names), kind
        if kind in v.names:
            assert names == v.names[kind], kind


@pytest.mark.req("PK-MIG-002", "v0-migration/J3")
def test_history_is_not_reported_as_invalid_items(cli, v):
    m.result(m.migrate(cli, v.repo, "--yes"), rc=0)
    env = m.validate(cli, v.repo)
    history = set(_history(v.repo)) | set(v.history)
    bad = [d for d in env["diagnostics"] if d["severity"] == "error"
           and d.get("file") in history]
    assert bad == []


@pytest.mark.req("PK-MIG-002", "PK-MIG-004")
def test_uncommitted_history_edit_neither_blocks_nor_changes(
        cli, v):
    """A changed file that is not a plan target does not count
    (``apply_precondition.does_not_count``)."""
    log = v.repo / v.history[0]
    edited = log.read_bytes() + b"\nLocal note.\n"
    log.write_bytes(edited)
    env = m.result(m.migrate(cli, v.repo, "--yes"), rc=0)
    assert not m.diags(env, m.NOT_COMMITTED)
    assert log.read_bytes() == edited
