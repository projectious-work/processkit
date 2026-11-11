"""v0-migration@v1 journeys 9 and 10: unsupported sources and options,
``migrate`` without ``--from``, nothing to migrate, and leftovers in
v1 locations (PK-MIG-012, PK-MIG-023, PK-MIG-024, PK-MIG-027,
PK-COMPAT-003)."""

from __future__ import annotations

import helpers_migration as m
import helpers_part1 as h1
import helpers_part2 as h2
import pytest


@pytest.fixture
def v1_repo(cli, git, repo):
    """An initialized repository that holds only v1 content."""
    h2.rule_repo(cli, git, repo)
    h2.write_item(repo, h2.decision("trunk-based"))
    git.commit_all(repo, "decision")
    return repo


def _nothing(env: dict, mode: str) -> None:
    found = m.diags(env, m.NOTHING)
    assert len(found) == 1
    assert found[0]["severity"] == "info"
    assert m.errors(env) == []
    assert env["data"]["mode"] == mode
    assert env["data"]["items"] == []
    assert env.get("changes", []) == []
    assert not m.diags(env, "cli.confirmation-required")


@pytest.mark.req("PK-MIG-023", "PK-MIG-024", "PK-COMPAT-003",
                 "PK-CLI-034", "v0-migration/J9")
@pytest.mark.parametrize("args", [(), ("--yes",), ("--dry-run",),
                                  ("--dry-run=server",)])
def test_migrate_without_from_has_nothing_to_rewrite(
        cli, git, v1_repo, args):
    before = m.snapshot(v1_repo)
    state = h2.git_state(git, v1_repo)
    env = m.result(m.migrate(cli, v1_repo, *args, from_v0=False), rc=0)
    _nothing(env, "content-api")
    assert env["data"]["source"] == {"v0Release": None}
    assert env["data"]["untouched"] == []
    assert m.snapshot(v1_repo) == before
    assert h2.git_state(git, v1_repo) == state


@pytest.mark.req("PK-MIG-023", "v0-migration/J9")
def test_migrate_without_from_asks_nothing_on_a_terminal(cli, v1_repo):
    before = m.snapshot(v1_repo)
    run = h2.run_pty(cli, "migrate", cwd=v1_repo, timeout=30)
    assert not run.timed_out, run.stderr
    assert run.returncode == 0, run.stderr
    assert m.NOTHING in run.stderr
    assert m.snapshot(v1_repo) == before


@pytest.mark.req("PK-MIG-023")
@pytest.mark.parametrize("args", [(), ("--dry-run",)])
def test_from_v0_without_v0_content_has_nothing_to_convert(
        cli, v1_repo, args):
    before = m.snapshot(v1_repo)
    env = m.result(m.migrate(cli, v1_repo, *args), rc=0)
    _nothing(env, "v0")
    assert env["data"]["source"] == {"v0Release": None}
    assert m.snapshot(v1_repo) == before


@pytest.mark.req("PK-MIG-023", "PK-MIG-002")
def test_only_history_is_nothing_to_convert(cli, git, repo):
    m.minimal(cli, git, repo, {
        "context/logs/LOG-20260409_2102-QuietLake.md": m.history_text(
            "LogEntry", "LOG-20260409_2102-QuietLake"),
    }, release="v0.28.8")
    before = m.snapshot(repo)
    env = m.result(m.migrate(cli, repo), rc=0)
    _nothing(env, "v0")
    assert env["data"]["untouched"] == [{"kind": "LogEntry", "count": 1}]
    assert m.snapshot(repo) == before


@pytest.mark.req("PK-MIG-024", "v0-migration/J9")
@pytest.mark.parametrize("value", ["v1", "v2", "V0", "0", "v0.28.8"])
def test_from_accepts_only_v0(cli, v1_repo, value):
    before = m.snapshot(v1_repo)
    res = cli("migrate", "--from", value, cwd=v1_repo)
    h2.expect_error(res, "cli.invalid-option-value", 2)
    res = cli("migrate", f"--from={value}", "-o", "json", cwd=v1_repo)
    h2.expect_error(res, "cli.invalid-option-value", 2)
    assert m.snapshot(v1_repo) == before


@pytest.mark.req("PK-MIG-012", "PK-CLI-008", "v0-migration/J9")
def test_missing_processkit_toml_fails(cli, git, repo):
    v = m.build(cli, git, repo, "v0.28")
    git("rm", "-q", "processkit.toml", cwd=repo)
    git("commit", "-q", "-m", "drop configuration", cwd=repo)
    before = m.snapshot(repo)
    for args in (("migrate", "--from", "v0"),
                 ("migrate", "--from", "v0", "--yes", "-o", "json"),
                 ("migrate", "--from", "v0", "--dry-run")):
        res = cli(*args, cwd=repo)
        h2.expect_error(res, "cli.root-not-found", 3)
    assert m.snapshot(repo) == before
    assert (repo / v.dec_main).is_file()


@pytest.mark.req("PK-MIG-024", "PK-MIG-001", "PK-COMPAT-003")
def test_migrate_without_from_does_not_convert_v0_content(
        cli, git, repo):
    """v0 content is converted only by the explicit ``--from v0``."""
    m.build(cli, git, repo, "v0.28")
    before = m.snapshot(repo)
    res = m.migrate(cli, repo, "--yes", from_v0=False)
    env = h2.envelope(res, command="migrate")
    assert env.get("changes", []) == []
    if env["data"] is not None:
        m.check_data(env["data"])
        assert env["data"]["mode"] == "content-api"
        assert env["data"]["items"] == []
    assert m.snapshot(repo) == before


@pytest.mark.req("PK-COMPAT-003", "PK-MIG-024")
def test_unsupported_api_version_is_reported_and_not_rewritten(
        cli, git, v1_repo):
    """An item under an apiVersion the release does not support is
    reported by validation and is not rewritten by migrate
    (``without_from.unsupported_apiVersion``)."""
    item = h2.standard("future-rule")
    item["apiVersion"] = "processkit.projectious.work/v9"
    path = h2.write_item(v1_repo, item)
    git.commit_all(v1_repo, "future item")
    raw = path.read_bytes()
    before = m.snapshot(v1_repo)
    res = m.migrate(cli, v1_repo, "--yes", from_v0=False)
    env = h2.envelope(res, command="migrate")
    assert env.get("changes", []) == []
    assert m.snapshot(v1_repo) == before
    assert path.read_bytes() == raw
    check = m.validate(cli, v1_repo)
    assert [d for d in check["diagnostics"]
            if d["code"] == "storage.unsupported-api-version"
            and d.get("file") == h2.rel_path(item)]


@pytest.mark.req("PK-COMPAT-003", "PK-COMPAT-001")
def test_converted_items_declare_the_current_content_api_version(
        cli, git, repo):
    v = m.build(cli, git, repo, "v0.28")
    m.applied(cli, v)
    versions = h2.envelope(cli("version", "-o", "json", cwd=repo))[
        "data"]["contentApiVersions"]
    declared = {
        m.read_decision(repo / v.dec_main_target)[0]["apiVersion"],
        m.read_json(repo / v.proc_target)["apiVersion"],
        m.read_json(repo / "context/skills" / m.SKILL_EVENT
                    / "skill.json")["apiVersion"],
    }
    assert declared == {versions[-1]}


@pytest.mark.req("PK-DEC-004", "content-kinds/J5")
@pytest.mark.parametrize("args", [("--dry-run",), ("--yes",)])
def test_migrate_creates_no_decision_record_as_a_side_effect(
        cli, v1_repo, args):
    folder = v1_repo / "context" / "decisions"
    before = sorted(p.name for p in folder.iterdir())
    for from_v0 in (False, True):
        m.result(m.migrate(cli, v1_repo, *args, from_v0=from_v0), rc=0)
    assert sorted(p.name for p in folder.iterdir()) == before


# --- journey 10: leftovers in v1 locations --------------------------------

LEFTOVERS = [
    "context/skills/_lib/processkit/__init__.py",
    "context/skills/INDEX.md",
    "context/decisions/INDEX.md",
]


@pytest.fixture
def leftovers(cli, git, repo):
    """Journey 10 state: v0.24 content with files that no conversion
    covers at locations of v1 kinds."""
    v = m.build(cli, git, repo, "v0.24", commit=False)
    v.write(LEFTOVERS[0], '"""Shared library."""\n')
    v.write(LEFTOVERS[1], "# Skills\n\nIndex of skills.\n")
    v.write(LEFTOVERS[2], "# Decisions\n\nIndex of decisions.\n")
    git.commit_all(repo, "v0 content")
    return v


@pytest.mark.req("PK-MIG-027", "v0-migration/J10")
def test_dry_run_warns_about_each_leftover(cli, leftovers):
    env = m.result(m.migrate(cli, leftovers.repo, "--dry-run"), rc=0)
    found = m.diags(env, m.LEFTOVER)
    assert sorted(d.get("file") for d in found) == sorted(LEFTOVERS)
    assert {d["severity"] for d in found} == {"warning"}
    planned = {c["path"] for c in env["plan"]["changes"]}
    assert not planned & set(LEFTOVERS)
    assert all(i["status"] == "convertible"
               for i in env["data"]["items"])


@pytest.mark.req("PK-MIG-027", "PK-MIG-013", "v0-migration/J10")
def test_apply_neither_moves_nor_deletes_leftovers(cli, leftovers):
    before = m.files(leftovers.repo)
    env = m.result(m.migrate(cli, leftovers.repo, "--yes"), rc=0)
    assert sorted(d.get("file") for d in m.diags(env, m.LEFTOVER)) == (
        sorted(LEFTOVERS))
    after = m.files(leftovers.repo)
    for path in LEFTOVERS:
        assert after[path] == before[path], path
    assert not {c["path"] for c in env["changes"]} & set(LEFTOVERS)


@pytest.mark.req("PK-MIG-027")
def test_history_outside_v1_locations_is_not_a_leftover(cli, git, repo):
    v = m.build(cli, git, repo, "v0.28")
    env = m.result(m.migrate(cli, v.repo, "--dry-run"), rc=0)
    assert m.diags(env, m.LEFTOVER) == []


@pytest.mark.req("PK-MIG-027", "PK-MIG-012")
def test_no_leftover_when_context_is_not_the_content_directory(
        cli, git, repo):
    v = m.build(cli, git, repo, "v0.24", commit=False)
    v.write(LEFTOVERS[1], "# Skills\n")
    h1.set_content_directory(repo, "governance")
    git.commit_all(repo, "v0 content")
    env = m.result(m.migrate(cli, repo, "--dry-run"), rc=0)
    assert m.diags(env, m.LEFTOVER) == []
