"""inheritance@v1 journey 1 (release acceptance journey 4): a project
inheriting from two governing levels, plus the first fetch and lock."""

from __future__ import annotations

import shutil

import helpers_inheritance as hi
import helpers_part1 as h1
import helpers_part2 as h2
import pytest

REASON = "public API must version endpoints"


def api_amend() -> dict:
    return hi.amend("api-design", "platform", "2.0.0", reason=REASON,
                    rule_levels=[hi.level("API-002", "MUST")])


@pytest.fixture
def unlocked(cli, git, tmp_path):
    return hi.world(cli, git, tmp_path, locked=False)


@pytest.fixture
def w(cli, git, tmp_path):
    return hi.world(cli, git, tmp_path)


@pytest.mark.req(
    "inheritance/J1", "PK-PROD-009", "PK-PROD-026", "PK-INH-001",
    "PK-INH-002", "PK-INH-003", "PK-INH-010", "PK-INH-011", "PK-INH-012",
    "PK-INH-015", "PK-INH-021", "PK-INH-036", "PK-INH-039", "PK-INH-040",
    "PK-INH-046", "PK-INH-050", "PK-INH-055", "PK-INH-057", "PK-CLI-005",
    "PK-CLI-044", "PK-CLI-004", "PK-CLI-006", "PK-STORE-040",
    "PK-DEC-004", "repository-storage/J9", "content-kinds/J5")
def test_journey_1_project_inherits_from_two_governing_levels(
        cli, git, tmp_path):
    company = hi.company_repo(cli, git, tmp_path)
    platform = hi.platform_repo(cli, git, tmp_path, company)
    pay = git.init(tmp_path / "payments-api")
    git_before = hi.boundary(git, pay)
    main = hi.head(git, platform, "main")
    v1 = hi.head(git, company, "v1.0.0")

    # Step 1: init and declare one upstream.
    h1.init_repo(cli, pay, "--project")
    hi.set_tables(pay, hi.upstream("platform", platform, "main"))
    files = h1.repo_files(pay)
    status = h1.porcelain(git, pay)

    # Step 2: lock before fetching fails; no lock is written.
    hi.not_fetched(hi.run_lock(cli, pay), "platform")
    assert not (pay / hi.LOCK).exists()
    assert h1.repo_files(pay) == files

    # Step 3: fetch reports refs and commits; only the cache changed.
    data = hi.fetch(cli, pay)
    assert data["refs"] == [{"upstream": "platform",
                             "source": str(platform), "ref": "main",
                             "commit": main}]
    expected = [
        {"source": str(platform), "commit": main, "for": ["platform"],
         "result": "fetched"},
        {"source": str(company), "commit": v1,
         "for": ["platform/company"], "result": "fetched"},
    ]
    assert data["commits"] == sorted(
        expected, key=lambda c: (c["source"], c["commit"]))
    assert h1.repo_files(pay) == files
    assert h1.porcelain(git, pay) == status
    assert hi.cache(pay), "fetch stored nothing in .processkit/"

    # Step 4: lock writes the lock as an uncommitted file change.
    result = hi.run_lock(cli, pay)
    assert result.returncode == 0, h1.describe_run(result)
    data = hi.lock_data(result)
    env = h2.envelope(result, command="lock")
    assert hi.lock_doc(pay) == {
        "apiVersion": hi.LOCK_API,
        "kind": "Lock",
        "upstreams": [
            {"name": "platform", "source": str(platform), "ref": "main",
             "commit": main,
             "digest": hi.content_digest(git, platform, main)},
            {"name": "platform/company", "source": str(company),
             "ref": "v1.0.0", "commit": v1,
             "digest": hi.content_digest(git, company, v1)},
        ],
    }
    change = {"path": hi.LOCK, "action": "create", "digest_before": None,
              "digest_after": h2.sha(hi.lock_bytes(pay))}
    assert env["plan"]["operation"] == "lock"
    assert env["plan"]["changes"] == [change]
    assert env["changes"] == [change]
    assert [a for a in data["added"] if a.startswith("Standard/")] == (
        hi.typed(*hi.FOUR))
    assert data["changed"] == data["removed"] == []
    assert data["newlyConflicting"] == []
    assert data["upstreams"] == [
        {"name": "platform", "previousCommit": None, "commit": main},
        {"name": "platform/company", "previousCommit": None,
         "commit": v1},
    ]
    assert h1.porcelain(git, pay) == sorted(status + [hi.LOCK])
    files_locked = h1.repo_files(pay)
    assert set(files_locked) == set(files) | {hi.LOCK}
    assert {k: v for k, v in files_locked.items() if k != hi.LOCK} == files
    assert hi.boundary(git, pay) == git_before  # nothing staged, committed

    # Step 5: without the cache, reads fail and name the fix; fetch
    # rebuilds the cache from processkit.toml and the lock.
    shutil.rmtree(pay / hi.CACHE)
    hi.not_fetched(cli("get", "Standard", "-o", "json", cwd=pay),
                   "platform")
    again = hi.fetch(cli, pay)
    assert {(c["commit"], c["result"]) for c in again["commits"]} == {
        (main, "fetched"), (v1, "fetched")}
    assert h1.repo_files(pay) == files_locked

    # Step 6: the four Standards are served with their upstream identity.
    def step_6() -> list[str]:
        listed = cli("get", "Standard", "-o", "json", cwd=pay)
        single = cli("get", "Standard", "api-design", "-o", "json",
                     cwd=pay)
        assert listed.returncode == single.returncode == 0
        return [listed.stdout, single.stdout]

    listed = hi.listing(cli, pay)
    assert sorted(listed) == sorted(hi.FOUR)
    for name, entry_name, source, commit_id in [
            ("api-design", "platform", platform, main),
            ("release-notes", "platform", platform, main),
            ("secure-coding", "platform/company", company, v1),
            ("code-review", "platform/company", company, v1)]:
        prov = listed[name]["status"]["provenance"]
        assert prov["origin"] == hi.location(
            entry_name, source, commit_id, hi.std_path(name)), name
        assert prov["overrides"] == [] and prov["restricted"] is False
    single = hi.item(cli, pay, "Standard", "api-design")
    assert single["status"]["provenance"] == (
        listed["api-design"]["status"]["provenance"])
    assert hi.rules(single) == [("API-001", "MUST"),
                                ("API-002", "SHOULD")]
    first_6 = step_6()

    # Step 7: an explicit, reasoned amend override validates.
    hi.write(pay, api_amend())
    hi.passes(hi.validate(cli, pay))

    # Step 8: provenance of the overridden and of a transitive item.
    def step_8() -> list[str]:
        out = []
        for name in ("api-design", "secure-coding"):
            run = cli("describe", "Standard", name, "-o", "json", cwd=pay)
            assert run.returncode == 0, h1.describe_run(run)
            out.append(run.stdout)
        return out

    prov = hi.describe(cli, pay, "Standard", "api-design")["status"][
        "provenance"]
    assert prov["origin"] == hi.location(
        "platform", platform, main, hi.std_path("api-design"))
    assert prov["overrides"] == [{
        "declaredAt": hi.location(None, None, hi.head(git, pay),
                                  hi.std_path("api-design")),
        "upstream": "platform", "name": "api-design", "version": "2.0.0",
        "reason": REASON, "effect": "amend", "stale": False}]
    served = hi.item(cli, pay, "Standard", "api-design")
    assert served["spec"]["version"] == "2.0.0"
    assert hi.rules(served) == [("API-001", "MUST"), ("API-002", "MUST")]
    prov = hi.describe(cli, pay, "Standard", "secure-coding")["status"][
        "provenance"]
    assert prov["origin"] == hi.location(
        "platform/company", company, v1, hi.std_path("secure-coding"))
    assert prov["overrides"] == []
    first_8 = step_8()

    # Step 9: repeated output is byte-identical.
    second_6 = step_6()
    assert second_6 == step_6()
    assert first_8 == step_8()
    assert first_6[0] != second_6[0], "the override changed nothing"

    # Step 10: processkit created no commit, branch, remote, or ref.
    assert hi.boundary(git, pay) == git_before
    assert hi.boundary(git, platform)["head"].strip() == main


@pytest.mark.req("PK-INH-002", "PK-CLI-044", "PK-SEC-018", "PK-SEC-005",
                 "PK-INH-003", "cli/J4", "security/J8")
def test_lock_resolves_from_the_cache_with_sources_unreachable(
        cli, git, unlocked):
    """ADR 0002: after fetch, lock needs no source. The sources are moved
    away, the stand-in for a disabled network."""
    pay = unlocked.payments
    hi.fetch(cli, pay)
    main = hi.head(git, unlocked.platform)
    with hi.unreachable(*unlocked.repos):
        data = hi.lock(cli, pay)
        assert hi.entries(pay)["platform"]["commit"] == main
        assert [u["name"] for u in data["upstreams"]] == [
            "platform", "platform/company"]
        hi.passes(hi.validate(cli, pay))
        assert sorted(hi.listing(cli, pay)) == sorted(hi.FOUR)


@pytest.mark.req("PK-INH-002", "PK-INH-044", "PK-CLI-044", "PK-SEC-018",
                 "PK-INH-004", "PK-OUT-007", "security/J8")
def test_lock_before_fetch_names_the_upstream_and_writes_nothing(
        cli, git, unlocked):
    pay = unlocked.payments
    files, state = h1.repo_files(pay), hi.boundary(git, pay)
    for args in ((), ("--update",), ("--update", "platform"),
                 ("--dry-run",)):
        result = hi.run_lock(cli, pay, *args)
        found = hi.not_fetched(result, "platform")
        assert found["category"] == "environment"
        env = h2.envelope(result)
        assert env.get("changes", []) == []
        assert h1.repo_files(pay) == files, args
        assert hi.boundary(git, pay) == state
    # The text form names the code, and the fix is its last line
    # (cli@v1 diagnostics.text_form).
    text = cli("lock", "--yes", cwd=pay)
    assert text.returncode == 3
    assert hi.NOT_FETCHED in text.stderr
    assert "processkit fetch" in text.stderr.rstrip().splitlines()[-1]
    assert not (pay / hi.LOCK).exists()


@pytest.mark.req("PK-INH-033", "PK-INH-032", "PK-INH-040", "PK-INH-055")
def test_file_url_source_is_fetched_locked_and_reported_as_declared(
        cli, git, tmp_path):
    company = hi.company_repo(cli, git, tmp_path)
    source = company.as_uri()
    assert source.startswith("file:///")
    repo = hi.project(cli, git, tmp_path / "project",
                      hi.upstream("company", source, "v1.0.0"))
    data = hi.fetch(cli, repo)
    assert data["refs"][0]["source"] == source
    hi.lock(cli, repo)
    v1 = hi.head(git, company, "v1.0.0")
    # "The source exactly as declared" (lock.schema.json).
    assert hi.entries(repo)["company"] == {
        "name": "company", "source": source, "ref": "v1.0.0",
        "commit": v1, "digest": hi.content_digest(git, company, v1)}
    assert hi.origin(cli, repo, "Standard", "code-review") == hi.location(
        "company", source, v1, hi.std_path("code-review"))


@pytest.mark.req("PK-INH-001", "PK-INH-040", "PK-INH-045", "PK-INH-044")
def test_repository_without_upstreams_needs_no_lock(cli, git, tmp_path):
    repo = hi.project(cli, git, tmp_path / "solo")
    hi.write(repo, hi.std("local-only"))
    hi.passes(hi.validate(cli, repo))
    data = hi.fetch(cli, repo)
    assert data == {"refs": [], "commits": []}
    data = hi.lock(cli, repo)
    assert data["upstreams"] == [] and data["added"] == []
    if (repo / hi.LOCK).exists():
        # interfaces.yaml files.no_upstreams
        assert hi.lock_doc(repo)["upstreams"] == []
    hi.passes(hi.validate(cli, repo))
    prov = hi.listing(cli, repo)["local-only"]["status"]["provenance"]
    assert prov["origin"]["upstream"] is None
    assert prov["origin"]["source"] is None
    assert prov["origin"]["path"] == hi.std_path("local-only")
    assert prov["overrides"] == [] and prov["restricted"] is False


@pytest.mark.req("PK-INH-039", "PK-INH-036", "PK-CLI-004", "PK-CLI-052",
                 "PK-PROD-026", "cli/J4")
def test_fetch_dry_run_changes_neither_files_nor_cache(
        cli, git, unlocked):
    pay = unlocked.payments
    files, state = h1.repo_files(pay), hi.boundary(git, pay)
    empty = hi.cache(pay)
    result = hi.run_fetch(cli, pay, "--dry-run")
    assert result.returncode == 0, h1.describe_run(result)
    assert hi.cache(pay) == empty
    assert h1.repo_files(pay) == files
    hi.fetch(cli, pay)
    stored = hi.cache(pay)
    assert stored
    assert h1.repo_files(pay) == files
    assert hi.boundary(git, pay) == state
    assert h1.porcelain(git, pay) == []  # the cache is ignored by Git
    # A dry run after the fetch leaves the cache byte-identical.
    assert hi.run_fetch(cli, pay, "--dry-run").returncode == 0
    assert hi.cache(pay) == stored
    # --dry-run=server resolves refs at the source: it fails when the
    # source is unreachable, and still writes nothing.
    with hi.unreachable(*unlocked.repos):
        result = hi.run_fetch(cli, pay, "--dry-run=server")
        assert result.returncode == 3, h1.describe_run(result)
        assert hi.cache(pay) == stored
        assert h1.repo_files(pay) == files
