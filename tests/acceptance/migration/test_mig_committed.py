"""v0-migration@v1 journey 4: apply only over committed targets, never
a backup (PK-MIG-004; cli@v1 PK-CLI-036, PK-CLI-052;
repository-storage@v1 PK-STORE-056)."""

from __future__ import annotations

import os

import helpers_migration as m
import pytest


@pytest.fixture
def v(cli, git, repo):
    """Journey 4 state: v0.24 content; one tracked v0 skill file is
    modified and not committed; notes.txt is untracked."""
    v = m.build(cli, git, repo, "v0.24")
    v.modified = v.skill_sources(m.SKILL_EVENT)[0]
    path = repo / v.modified
    path.write_bytes(path.read_bytes() + b"\nUncommitted edit.\n")
    (repo / "notes.txt").write_text("untracked\n", encoding="utf-8")
    return v


def _no_backup(repo, before) -> None:
    assert m.snapshot(repo) == before
    assert sorted(p.name for p in repo.parent.iterdir()) == [repo.name]


@pytest.mark.req("PK-MIG-004", "PK-CLI-036", "PK-CLI-052",
                 "v0-migration/J4")
@pytest.mark.parametrize("mode", ["--dry-run", "--dry-run=client"])
def test_client_dry_run_warns_about_the_uncommitted_target(
        cli, v, mode):
    before = m.snapshot(v.repo)
    env = m.result(m.migrate(cli, v.repo, mode), rc=0)
    found = m.diags(env, m.NOT_COMMITTED)
    assert [d.get("file") for d in found] == [v.modified]
    assert found[0]["severity"] == "warning"
    assert env["changes"] == []
    assert m.snapshot(v.repo) == before


@pytest.mark.req("PK-MIG-004", "PK-CLI-036", "PK-CLI-052",
                 "PK-STORE-056", "v0-migration/J4")
@pytest.mark.parametrize("args", [("--dry-run=server",), ("--yes",)])
def test_server_dry_run_and_real_run_are_refused(cli, v, args):
    before = m.snapshot(v.repo)
    env = m.result(m.migrate(cli, v.repo, *args), rc=4)
    assert env["outcome"] == "refused"
    found = m.diags(env, m.NOT_COMMITTED)
    assert [d.get("file") for d in found] == [v.modified]
    assert found[0]["severity"] == "error"
    assert found[0]["category"] == "refused"
    assert found[0].get("fix")
    assert env["changes"] == []
    _no_backup(v.repo, before)


@pytest.mark.req("PK-MIG-004", "PK-CLI-036")
def test_refusal_comes_before_the_confirmation(cli, v):
    """Without --yes the run reports the uncommitted target, not a
    missing confirmation."""
    before = m.snapshot(v.repo)
    env = m.result(m.migrate(cli, v.repo), rc=4)
    assert m.diags(env, m.NOT_COMMITTED, v.modified)
    assert not m.diags(env, "cli.confirmation-required")
    _no_backup(v.repo, before)


@pytest.mark.req("PK-MIG-004", "PK-STORE-056")
def test_staged_change_of_a_source_is_refused(cli, git, v):
    git("add", v.modified, cwd=v.repo)
    before = m.snapshot(v.repo)
    env = m.result(m.migrate(cli, v.repo, "--yes"), rc=4)
    assert m.diags(env, m.NOT_COMMITTED, v.modified)
    _no_backup(v.repo, before)


@pytest.mark.req("PK-MIG-004", "PK-STORE-056")
def test_every_failing_target_is_reported(cli, v):
    second = v.dec_old
    path = v.repo / second
    path.write_bytes(path.read_bytes() + b"\nSecond edit.\n")
    before = m.snapshot(v.repo)
    env = m.result(m.migrate(cli, v.repo, "--yes"), rc=4)
    assert sorted(d.get("file") for d in m.diags(
        env, m.NOT_COMMITTED)) == sorted([v.modified, second])
    _no_backup(v.repo, before)


@pytest.mark.req("PK-MIG-004", "PK-CLI-036", "v0-migration/J4")
@pytest.mark.parametrize("option", ["--force", "--no-verify",
                                    "--allow-dirty", "--backup"])
def test_no_option_disables_the_check(cli, v, option):
    before = m.snapshot(v.repo)
    res = m.migrate(cli, v.repo, "--yes", option)
    assert res.returncode != 0, res.stdout
    _no_backup(v.repo, before)


@pytest.mark.req("PK-MIG-004", "PK-MIG-001", "v0-migration/J4")
def test_after_commit_the_plan_applies_despite_untracked_notes(
        cli, git, v):
    git("add", v.modified, cwd=v.repo)
    git("commit", "-q", "-m", "edit skill", cwd=v.repo)
    assert (v.repo / "notes.txt").is_file()
    before = m.files(v.repo)
    env = m.result(m.migrate(cli, v.repo, "--yes"), rc=0)
    assert not m.diags(env, m.NOT_COMMITTED)
    assert env["changes"] == env["plan"]["changes"]
    assert env["changes"] == m.actual_changes(before, m.files(v.repo))
    assert m.by_action(env["changes"])["delete"] == v.planned_deletes
    assert (v.repo / "notes.txt").read_text(encoding="utf-8") == (
        "untracked\n")
    target = f"context/skills/{m.SKILL_EVENT}/SKILL.md"
    assert m.files(v.repo)[target] == before[v.modified]


@pytest.mark.req("PK-MIG-004")
def test_successful_apply_creates_no_backup(cli, git, repo):
    v = m.build(cli, git, repo, "v0.28")
    before = m.files(repo)
    env = m.result(m.migrate(cli, repo, "--yes"), rc=0)
    after = m.files(repo)
    reported = {c["path"] for c in env["changes"]}
    for path in set(before) | set(after):
        if path not in reported:
            assert after.get(path) == before.get(path), path
    assert sorted(set(after) - set(before)) == v.planned_creates
    assert sorted(p.name for p in repo.parent.iterdir()) == [repo.name]


@pytest.mark.req("PK-MIG-004", "PK-MIG-012")
def test_target_location_behind_a_symbolic_link_is_not_written(
        cli, git, repo, tmp_path_factory):
    """Interim reading: a write target behind a symbolic link is
    refused; nothing is written through the link."""
    outside = tmp_path_factory.mktemp("outside")
    v = m.build(cli, git, repo, "v0.28", commit=False)
    os.symlink(outside, repo / "context" / "processes")
    git.commit_all(repo, "v0 content with a linked location")
    before = m.snapshot(repo)
    res = m.migrate(cli, repo, "--yes")
    assert res.returncode != 0, res.stdout
    assert list(outside.iterdir()) == []
    assert m.snapshot(repo) == before
    assert v.proc_src in before
