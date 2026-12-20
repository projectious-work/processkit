"""The lock file, plain lock, ``lock --update``, the change summary, and
lock validation: inheritance@v1 journeys 5 and 9, repository-storage@v1
journey 12 step 5."""

from __future__ import annotations

import json
import shutil

import helpers_inheritance as hi
import helpers_part1 as h1
import helpers_part2 as h2
import pytest

EMPTY = {"upstreams": [], "added": [], "changed": [], "removed": [],
         "newlyConflicting": []}
INVALID = "inheritance.lock-invalid"
OUTDATED = "inheritance.lock-outdated"


@pytest.fixture
def w(cli, git, tmp_path):
    return hi.world(cli, git, tmp_path)


def advance(git, repo, *items, message="advance") -> str:
    """A new commit in an upstream repository; returns its ID."""
    hi.write(repo, *items)
    return hi.commit(git, repo, message)


def inherited(cli, repo) -> list[str]:
    """Names of the inherited Standards a list result serves."""
    result = cli("get", "Standard", "-o", "json", cwd=repo)
    data = h2.envelope(result)["data"] or {"items": []}
    return sorted(
        e["ref"]["name"] for e in data["items"]
        if e["status"]["provenance"]["origin"]["upstream"] is not None)


# --- journey 5 -------------------------------------------------------------

@pytest.mark.req("inheritance/J5", "PK-INH-020", "PK-INH-021",
                 "PK-INH-016", "PK-INH-002", "PK-INH-043", "PK-INH-053",
                 "PK-INH-057", "PK-INH-044", "PK-CLI-014", "PK-CLI-052",
                 "PK-TEST-003")
def test_journey_5_upstream_changes_summary_and_stale_override(
        cli, git, w):
    pay, platform = w.payments, w.platform
    hi.write(pay, hi.amend("api-design", "platform", "2.0.0",
                           rule_levels=[hi.level("API-002", "MUST")]),
             hi.std("secrets"))
    hi.passes(hi.validate(cli, pay))
    git.commit_all(pay, "override and local secrets")
    old = hi.head(git, platform)
    locked = hi.lock_bytes(pay)

    # 1: platform main changes.
    (platform / hi.std_path("release-notes")).unlink()
    new = advance(git, platform, hi.api_design("2.1.0"),
                  hi.std("observability"), hi.std("secrets", "4.0.0"))

    # 2: before fetching, the latest fetch still names the old commit.
    data = hi.lock(cli, pay, "--update", "platform")
    assert data == EMPTY
    assert hi.lock_bytes(pay) == locked

    # 3: fetch, then a dry run reports the four lists.
    hi.fetch(cli, pay)
    stored = hi.cache(pay)
    result = hi.run_lock(cli, pay, "--update", "platform", "--dry-run")
    assert result.returncode == 0, h1.describe_run(result)
    data = hi.lock_data(result)
    assert "Standard/observability" in data["added"]
    # PK-INH-057 compares inherited items before local items apply, so
    # the new upstream `secrets` may be listed too; journey 5 lists
    # `observability` only (reported as a contract ambiguity).
    assert set(data["added"]) <= {"Standard/observability",
                                  "Standard/secrets"}
    assert data["changed"] == ["Standard/api-design"]
    assert data["removed"] == ["Standard/release-notes"]
    assert data["newlyConflicting"] == ["Standard/secrets"]
    assert data["upstreams"] == [
        {"name": "platform", "previousCommit": old, "commit": new}]
    env = h2.envelope(result, command="lock")
    assert [c["path"] for c in env["plan"]["changes"]] == [hi.LOCK]
    assert env["plan"]["changes"][0]["action"] == "replace"
    assert env["plan"]["confirmationRequired"] is True
    assert env["changes"] == []
    assert hi.lock_bytes(pay) == locked
    assert hi.cache(pay) == stored
    summary = data

    # 4: interactively, the summary comes with the plan before the
    # prompt; after "y" the lock names the new commit and digest.
    run = h2.run_pty(cli, "lock", "--update", "platform", cwd=pay,
                     answer="y")
    assert not run.timed_out and run.acted, run.stderr
    assert run.returncode == 0, run.stderr
    lines = [line.strip() for line in run.stderr.splitlines()]
    expected = (
        [f"added {name}" for name in summary["added"]]
        + ["changed Standard/api-design",
           "removed Standard/release-notes",
           "newly-conflicting Standard/secrets"])
    positions = [lines.index(line) for line in expected]
    assert positions == sorted(positions), run.stderr
    entry = hi.entries(pay)["platform"]
    assert entry["commit"] == new
    assert entry["digest"] == hi.content_digest(git, platform, new)
    assert hi.entries(pay)["platform/company"] == json.loads(locked)[
        "upstreams"][1]

    # 5: the override is stale, the local item now collides.
    result = hi.validate(cli, pay)
    found = hi.fails(result, "inheritance.override-stale",
                     names="api-design")
    assert found["evidence"]["overrideVersion"] == "2.0.0", found
    assert found["evidence"]["upstreamVersion"] == "2.1.0", found
    hi.fails(result, "inheritance.conflict", names="secrets")

    # 6: the lock is the only repository change, uncommitted.
    assert h1.porcelain(git, pay) == [hi.LOCK]
    assert git("diff", "--cached", "--name-only", cwd=pay) == ""

    # 7: an undeclared UPSTREAM is a usage error.
    after = hi.lock_bytes(pay)
    result = hi.run_lock(cli, pay, "--update", "unknown")
    found = hi.fails(result, "inheritance.unknown-upstream", hi.USAGE)
    assert found["scope"] == "invocation", found
    assert found["nextAction"] == "fix-invocation", found
    assert hi.lock_bytes(pay) == after


@pytest.mark.req("PK-INH-020", "PK-INH-057", "PK-CLI-031")
def test_text_summary_one_line_per_item_in_group_order(cli, git, w):
    """interfaces.yaml lock --update text_lines; with a dry run the plan
    is on standard output (cli@v1 PK-CLI-031)."""
    pay, platform = w.payments, w.platform
    (platform / hi.std_path("release-notes")).unlink()
    advance(git, platform, hi.api_design("2.1.0"), hi.std("zebra"),
            hi.std("alpha"))
    hi.fetch(cli, pay)
    result = cli("lock", "--update", "--dry-run", cwd=pay)
    assert result.returncode == 0, h1.describe_run(result)
    wanted = ("added ", "changed ", "removed ", "newly-conflicting ")
    lines = [line.strip() for line in result.stdout.splitlines()
             if line.strip().startswith(wanted)]
    assert lines == ["added Standard/alpha", "added Standard/zebra",
                     "changed Standard/api-design",
                     "removed Standard/release-notes"]


@pytest.mark.req("PK-INH-043", "PK-INH-054", "PK-CLI-044")
def test_unknown_upstream_among_known_ones_writes_nothing(cli, git, w):
    pay = w.payments
    advance(git, w.platform, hi.std("observability"))
    hi.fetch(cli, pay)
    locked = hi.lock_bytes(pay)
    result = hi.run_lock(cli, pay, "--update", "platform", "nope")
    hi.fails(result, "inheritance.unknown-upstream", hi.USAGE,
             names="nope")
    # A transitive entry name is not the name of a declared upstream.
    result = hi.run_lock(cli, pay, "--update", "platform/company")
    hi.fails(result, "inheritance.unknown-upstream", hi.USAGE)
    assert hi.lock_bytes(pay) == locked


@pytest.mark.req("PK-INH-043", "PK-CLI-044", "cli/J10")
def test_upstream_operand_without_update_is_a_usage_error(cli, w):
    """Also cli@v1 journey 10 step 4 (`processkit lock example`)."""
    locked = hi.lock_bytes(w.payments)
    for operand in ("platform", "example"):
        result = hi.run_lock(cli, w.payments, operand)
        hi.fails(result, "cli.unexpected-argument", hi.USAGE)
    assert hi.lock_bytes(w.payments) == locked


@pytest.mark.req("PK-INH-043", "PK-INH-042", "PK-INH-057")
def test_update_resolves_only_the_named_upstreams(cli, git, tmp_path):
    a = hi.governing(cli, git, tmp_path / "team-a", hi.std("rule-a"))
    b = hi.governing(cli, git, tmp_path / "team-b", hi.std("rule-b"))
    repo = hi.project(cli, git, tmp_path / "project",
                      hi.upstream("team-a", a, "main"),
                      hi.upstream("team-b", b, "main"))
    hi.fetch_lock(cli, git, repo)
    old_a, old_b = hi.head(git, a), hi.head(git, b)
    new_a = advance(git, a, hi.std("more-a"))
    new_b = advance(git, b, hi.std("more-b"))
    hi.fetch(cli, repo)

    data = hi.lock(cli, repo, "--update", "team-a")
    assert data["upstreams"] == [
        {"name": "team-a", "previousCommit": old_a, "commit": new_a}]
    assert data["added"] == ["Standard/more-a"]
    assert hi.entries(repo)["team-b"]["commit"] == old_b
    git.commit_all(repo, "update team-a")

    data = hi.lock(cli, repo, "--update")
    assert data["upstreams"] == [
        {"name": "team-b", "previousCommit": old_b, "commit": new_b}]
    assert data["added"] == ["Standard/more-b"]
    assert hi.entries(repo)["team-a"]["commit"] == new_a
    git.commit_all(repo, "update all")

    # Several UPSTREAM operands (CLI style B).
    newer_a = advance(git, a, hi.std("most-a"))
    newer_b = advance(git, b, hi.std("most-b"))
    hi.fetch(cli, repo)
    data = hi.lock(cli, repo, "--update", "team-b", "team-a")
    assert [(u["name"], u["commit"]) for u in data["upstreams"]] == [
        ("team-a", newer_a), ("team-b", newer_b)]


@pytest.mark.req("PK-INH-044", "PK-CLI-014", "PK-INH-021")
def test_changing_an_existing_lock_needs_confirmation(cli, git, w):
    pay = w.payments
    new = advance(git, w.platform, hi.std("observability"))
    hi.fetch(cli, pay)
    locked = hi.lock_bytes(pay)

    result = hi.run_lock(cli, pay, "--update", yes=False)
    found = hi.fails(result, "cli.confirmation-required", hi.REFUSED)
    assert found["nextAction"] == "confirm", found
    assert h2.envelope(result)["changes"] == []
    assert hi.lock_bytes(pay) == locked

    run = h2.run_pty(cli, "lock", "--update", cwd=pay, answer="n")
    assert run.returncode == 4, run.stderr
    assert "cli.confirmation-declined" in run.stderr
    assert hi.lock_bytes(pay) == locked

    hi.lock(cli, pay, "--update")
    assert hi.entries(pay)["platform"]["commit"] == new


@pytest.mark.req("PK-INH-044", "PK-CLI-014")
def test_first_lock_needs_no_confirmation(cli, git, tmp_path):
    """Confirmation only when processkit.lock exists and changes
    (interfaces.yaml lock.confirmation)."""
    w = hi.world(cli, git, tmp_path, locked=False)
    hi.fetch(cli, w.payments)
    result = hi.run_lock(cli, w.payments, yes=False)
    assert result.returncode == 0, h1.describe_run(result)
    env = h2.envelope(result, command="lock")
    assert env["plan"]["confirmationRequired"] is False
    assert list(hi.entries(w.payments)) == ["platform",
                                            "platform/company"]


# --- journey 9 -------------------------------------------------------------

@pytest.mark.req("inheritance/J9", "PK-INH-040", "PK-INH-042",
                 "PK-INH-044", "PK-INH-045", "PK-INH-057", "PK-STORE-056",
                 "PK-CLI-036", "repository-storage/J12")
def test_journey_9_the_lock_file_and_plain_lock(cli, git, w, tmp_path):
    pay = w.payments
    locked = hi.lock_bytes(pay)
    advance(git, w.platform, hi.std("observability"))
    tools = hi.governing(cli, git, tmp_path / "tools",
                         hi.std("tool-usage"), tag_name="v1")
    v1 = hi.head(git, tools, "v1")
    advance(git, tools, hi.std("tool-extras"))
    hi.tag(git, tools, "v2")
    platform_table = hi.upstream("platform", w.platform, "main")

    # 1: plain lock keeps entries whose source and ref are unchanged.
    hi.fetch(cli, pay)
    result = hi.run_lock(cli, pay)
    assert result.returncode == 0, h1.describe_run(result)
    env = h2.envelope(result, command="lock")
    assert env["plan"]["changes"] == [] and env["changes"] == []
    assert hi.lock_data(result) == EMPTY
    assert hi.lock_bytes(pay) == locked

    # 2: a declaration without a lock entry: the lock is outdated.
    hi.set_tables(pay, platform_table, hi.upstream("tools", tools, "v1"))
    found = hi.fails(hi.validate(cli, pay), OUTDATED)
    assert found["scope"] == "file", found
    listed = cli("get", "Standard", "-o", "json", cwd=pay)
    found = hi.warns(listed, OUTDATED)
    assert found["category"] == "validation", found
    assert inherited(cli, pay) == sorted(hi.FOUR)

    # 3: fetch and lock add the entry; the others are unchanged.
    hi.fetch(cli, pay)
    data = hi.lock(cli, pay)
    assert data["upstreams"] == [
        {"name": "tools", "previousCommit": None, "commit": v1}]
    assert data["added"] == ["Standard/tool-usage"]
    step_3 = hi.lock_bytes(pay)
    now = hi.entries(pay)
    assert list(now) == ["platform", "platform/company", "tools"]
    assert now["tools"] == {
        "name": "tools", "source": str(tools), "ref": "v1", "commit": v1,
        "digest": hi.content_digest(git, tools, v1)}
    before = {e["name"]: e for e in json.loads(locked)["upstreams"]}
    assert now["platform"] == before["platform"]
    assert now["platform/company"] == before["platform/company"]
    hi.passes(hi.validate(cli, pay))

    # 4: a lock without apiVersion is invalid; nothing inherited is
    # served.
    hi.edit_lock(pay, lambda doc: doc.pop("apiVersion"))
    found = hi.fails(hi.validate(cli, pay), INVALID)
    assert found["scope"] == "file", found
    assert found["nextAction"] == "fix-content", found
    listed = cli("get", "Standard", "-o", "json", cwd=pay)
    hi.fails(listed, INVALID)
    assert inherited(cli, pay) == []

    # 5: an uncommitted lock is no write target.
    (pay / hi.LOCK).write_bytes(step_3)
    hi.set_tables(pay, platform_table, hi.upstream("tools", tools, "v2"))
    hi.fetch(cli, pay)
    result = hi.run_lock(cli, pay)
    found = hi.fails(result, hi.NOT_COMMITTED, hi.REFUSED)
    assert found["file"] == hi.LOCK, found
    assert found["nextAction"] == "commit-or-stash", found
    assert h2.envelope(result)["changes"] == []
    assert hi.lock_bytes(pay) == step_3

    # 6: an upstream that is no longer declared loses its entry.
    hi.set_tables(pay, platform_table)
    git.commit_all(pay, "lock with tools, declaration removed")
    data = hi.lock(cli, pay)
    assert data["upstreams"] == [
        {"name": "tools", "previousCommit": v1, "commit": None}]
    assert data["removed"] == ["Standard/tool-usage"]
    assert data["added"] == data["changed"] == []
    assert hi.lock_bytes(pay) == locked
    assert h1.temp_files(pay) == []


@pytest.mark.req("repository-storage/J12", "PK-STORE-056", "PK-CLI-036",
                 "PK-CLI-052", "PK-INH-044")
def test_hand_edited_uncommitted_lock_is_never_overwritten(cli, git, w):
    """repository-storage@v1 journey 12 step 5, with both dry-run
    modes (cli@v1 PK-CLI-036)."""
    pay = w.payments
    advance(git, w.platform, hi.std("observability"))
    hi.fetch(cli, pay)
    hi.edit_lock(pay, lambda doc: doc["upstreams"].reverse())
    edited = hi.lock_bytes(pay)
    names = set(h1.repo_files(pay))

    result = hi.run_lock(cli, pay, "--update")
    found = hi.fails(result, hi.NOT_COMMITTED, hi.REFUSED)
    assert found["file"] == hi.LOCK, found
    result = hi.run_lock(cli, pay, "--update", "--dry-run=server")
    hi.fails(result, hi.NOT_COMMITTED, hi.REFUSED)
    result = hi.run_lock(cli, pay, "--update", "--dry-run")
    found = hi.warns(result, hi.NOT_COMMITTED)
    assert found["file"] == hi.LOCK, found
    # A staged edit is refused as well.
    git("add", hi.LOCK, cwd=pay)
    hi.fails(hi.run_lock(cli, pay, "--update"), hi.NOT_COMMITTED,
             hi.REFUSED)

    assert hi.lock_bytes(pay) == edited
    assert set(h1.repo_files(pay)) == names  # no backup file


# --- plain lock (PK-INH-042) -----------------------------------------------

@pytest.mark.req("PK-INH-042", "PK-INH-036", "PK-INH-057")
def test_changed_ref_is_resolved_from_the_latest_fetch(cli, git, w):
    pay, platform = w.payments, w.platform
    old = hi.head(git, platform)
    new = advance(git, platform, hi.std("observability"))
    hi.tag(git, platform, "v2")
    hi.set_tables(pay, hi.upstream("platform", platform, "v2"))
    locked = hi.lock_bytes(pay)

    # The new ref was never fetched: lock cannot resolve it.
    hi.not_fetched(hi.run_lock(cli, pay), "platform")
    assert hi.lock_bytes(pay) == locked

    data = hi.fetch(cli, pay)
    assert data["refs"] == [{"upstream": "platform",
                             "source": str(platform), "ref": "v2",
                             "commit": new}]
    by_commit = {c["commit"]: c["result"] for c in data["commits"]}
    assert by_commit[new] == "fetched"
    assert by_commit[old] == "present"  # the locked commit
    data = hi.lock(cli, pay)
    assert data["upstreams"] == [
        {"name": "platform", "previousCommit": old, "commit": new}]
    assert data["added"] == ["Standard/observability"]
    entry = hi.entries(pay)["platform"]
    assert (entry["ref"], entry["commit"]) == ("v2", new)


@pytest.mark.req("PK-INH-042", "PK-INH-040", "PK-INH-055")
def test_changed_source_is_resolved_again(cli, git, w, tmp_path):
    pay = w.payments
    mirror = tmp_path / "platform-mirror"
    git("clone", "-q", str(w.platform), str(mirror), cwd=tmp_path)
    hi.set_tables(pay, hi.upstream("platform", mirror, "main"))
    hi.fails(hi.validate(cli, pay), OUTDATED)
    hi.fetch(cli, pay)
    hi.lock(cli, pay)
    entry = hi.entries(pay)["platform"]
    assert entry["source"] == str(mirror)
    assert entry["commit"] == hi.head(git, w.platform)
    hi.passes(hi.validate(cli, pay))
    assert hi.origin(cli, pay, "Standard", "api-design")["source"] == (
        str(mirror))


# --- reading the lock (PK-INH-045) -----------------------------------------

def _drop_entry(doc):
    del doc["upstreams"][0]


def _bad_commit(doc):
    doc["upstreams"][0]["commit"] = "abc123"


LOCK_INVALID = {
    "unsupported-apiversion": lambda doc: doc.update(
        apiVersion="lock.processkit.projectious.work/v2"),
    "wrong-kind": lambda doc: doc.update(kind="Lockfile"),
    "missing-upstreams": lambda doc: doc.pop("upstreams"),
    "unknown-member": lambda doc: doc.update(generated="today"),
    "short-commit": _bad_commit,
    "missing-digest": lambda doc: doc["upstreams"][0].pop("digest"),
    "bad-digest": lambda doc: doc["upstreams"][0].update(
        digest="md5:0123"),
    "bad-entry-name": lambda doc: doc["upstreams"][0].update(
        name="Platform"),
}


@pytest.mark.req("PK-INH-045", "PK-INH-054", "PK-INH-002")
@pytest.mark.parametrize("fault", sorted(LOCK_INVALID))
def test_invalid_lock_fails_validation_and_serves_nothing_inherited(
        cli, git, w, fault):
    pay = w.payments
    hi.edit_lock(pay, LOCK_INVALID[fault])
    edited = hi.lock_bytes(pay)
    found = hi.fails(hi.validate(cli, pay), INVALID)
    assert found["scope"] == "file", found
    listed = cli("get", "Standard", "-o", "json", cwd=pay)
    hi.fails(listed, INVALID)
    assert inherited(cli, pay) == []
    single = cli("get", "Standard", "api-design", "-o", "json", cwd=pay)
    assert single.returncode != 0
    assert h2.envelope(single)["data"] is None
    assert hi.lock_bytes(pay) == edited  # reading never repairs it


def _extra_direct(doc):
    doc["upstreams"].append(dict(doc["upstreams"][0], name="zeta"))


# "other-source" is arranged in the declaration, not in the lock: the
# lock entry keeps the source its commit was fetched from, so that the
# upstream counts as fetched and the exit code follows from the
# outdated lock alone.
LOCK_OUTDATED = {
    "other-ref": lambda doc: doc["upstreams"][0].update(ref="develop"),
    "other-source": None,
    "undeclared-direct-entry": _extra_direct,
    "missing-direct-entry": _drop_entry,
}


@pytest.mark.req("PK-INH-045", "PK-INH-054")
@pytest.mark.parametrize("fault", sorted(LOCK_OUTDATED))
def test_outdated_lock_fails_validate_and_warns_elsewhere(
        cli, git, w, fault):
    pay = w.payments
    if fault == "other-source":
        hi.set_tables(pay, hi.upstream(
            "platform", "/srv/git/elsewhere", "main"))
    else:
        hi.edit_lock(pay, LOCK_OUTDATED[fault])
    edited = hi.lock_bytes(pay)
    found = hi.fails(hi.validate(cli, pay), OUTDATED)
    assert found["severity"] == "error", found
    assert found["scope"] == "file", found
    assert "processkit fetch" in found["fix"], found
    assert "processkit lock" in found["fix"], found
    listed = cli("get", "Standard", "-o", "json", cwd=pay)
    hi.warns(listed, OUTDATED, rc=None)
    assert hi.lock_bytes(pay) == edited


@pytest.mark.req("PK-INH-045", "PK-INH-021")
def test_declared_upstream_without_a_lock_is_outdated(cli, git, tmp_path):
    w = hi.world(cli, git, tmp_path, locked=False)
    pay = w.payments
    hi.write(pay, hi.std("local-only"))
    hi.fails(hi.validate(cli, pay), OUTDATED)
    listed = cli("get", "Standard", "-o", "json", cwd=pay)
    hi.warns(listed, OUTDATED)
    assert not (pay / hi.LOCK).exists()  # serving never writes the lock


@pytest.mark.req("PK-INH-040", "PK-COMPAT-001")
def test_version_reports_the_lock_format(cli, tmp_path):
    result = cli("version", "-o", "json", cwd=tmp_path)
    env = h2.envelope(result, command="version", rc=0)
    assert env["data"]["lockFormatVersion"] == hi.LOCK_API


# --- previous lock unavailable (PK-INH-058) --------------------------------

@pytest.mark.req("PK-INH-058", "PK-INH-004", "PK-INH-039", "PK-INH-035",
                 "PK-INH-054")
def test_locked_commit_gone_from_the_source_and_the_cache(cli, git, w):
    """The locked commit is rewritten away at the source and the cache
    is deleted: fetch reports the missing commit and still stores the
    newly resolved one; lock --update then treats the previous items as
    absent and warns."""
    pay, platform = w.payments, w.platform
    old = hi.head(git, platform)
    hi.write(platform, hi.std("observability"))
    git("add", "-A", cwd=platform)
    git("commit", "-q", "--amend", "-m", "rewritten", cwd=platform)
    git("reflog", "expire", "--expire=now", "--all", cwd=platform)
    git("gc", "-q", "--prune=now", cwd=platform)
    new = hi.head(git, platform)
    assert new != old
    shutil.rmtree(pay / hi.CACHE)
    locked = hi.lock_bytes(pay)

    result = hi.run_fetch(cli, pay)
    found = hi.fails(result, "inheritance.upstream-missing",
                     hi.ENVIRONMENT, names="platform")
    assert found["evidence"]["commit"] == old, found
    assert found["scope"] == "upstream", found
    data = hi.fetch_data(result)
    by_commit = {c["commit"]: c["result"] for c in data["commits"]}
    assert by_commit[new] == "fetched" and by_commit[old] == "failed"
    assert hi.lock_bytes(pay) == locked

    # Reads still need the locked commit: nothing else is served.
    hi.not_fetched(cli("get", "Standard", "-o", "json", cwd=pay),
                   "platform")

    result = hi.run_lock(cli, pay, "--update", "platform")
    found = hi.warns(result, "inheritance.previous-lock-unavailable")
    assert found["scope"] == "upstream", found
    assert hi.mentions(found, "platform")
    data = hi.lock_data(result)
    assert {"Standard/api-design", "Standard/observability",
            "Standard/release-notes"} <= set(data["added"])
    assert data["removed"] == [] and data["changed"] == []
    assert hi.entries(pay)["platform"]["commit"] == new
