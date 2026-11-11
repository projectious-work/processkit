"""Offline serving and validation (inheritance@v1 journey 7), offline
reads and fetch-then-lock (cli@v1 journey 4), the disposable cache
(repository-storage@v1 journey 3), and the lock and the local cache as
inputs of the stdio MCP server (mcp-context-serving@v1 journeys 2, 9,
and 10).

"Network disabled" is arranged by making every upstream source
unreachable: the source paths do not exist while a block runs.
"""

from __future__ import annotations

import shutil

import helpers_inheritance as hi
import helpers_mcp as hm
import helpers_part1 as h1
import helpers_part2 as h2
import pytest

TASK = "working on api design"
CHECK_IDS = ["working-copy", "project-configuration", "lock",
             "upstreams-fetched", "content"]


@pytest.fixture
def w(cli, git, tmp_path):
    """Journey 1 after step 6, everything committed."""
    return hi.world(cli, git, tmp_path)


@pytest.fixture
def w7(cli, git, w):
    """Journey 1 after step 7, everything committed."""
    hi.write(w.payments, hi.amend(
        "api-design", "platform", "2.0.0",
        rule_levels=[hi.level("API-002", "MUST")]))
    git.commit_all(w.payments, "override api-design")
    return w


def outcomes(report: dict) -> dict[str, str]:
    assert [c["id"] for c in report["checks"]] == CHECK_IDS
    return {c["id"]: c["outcome"] for c in report["checks"]}


def code_of(report: dict, check_id: str) -> str | None:
    return {c["id"]: c.get("code") for c in report["checks"]}[check_id]


def serve_calls(server) -> list[str]:
    """Journey 7 step 2: get_context, list, and explain."""
    calls = [
        server.ok("get_context", task=TASK, level=1),
        server.ok("list", kind="Standard"),
        server.ok("explain", kind="Standard", name="api-design"),
    ]
    return [call.raw for call in calls]


# --- inheritance journey 7 -------------------------------------------------

@pytest.mark.req("inheritance/J7", "PK-INH-003", "PK-INH-021",
                 "PK-INH-002", "PK-PROD-026", "PK-SEC-005", "PK-SEC-018",
                 "PK-CLI-005", "PK-CLI-044", "PK-INH-044")
def test_journey_7_offline_serving_and_validation(cli, git, w7):
    w = w7
    pay, platform = w.payments, w.platform
    main = hi.head(git, platform)
    locked = hi.lock_bytes(pay)
    stat = (pay / hi.LOCK).stat()
    state = hi.boundary(git, pay)
    files = h1.repo_files(pay)

    with hi.unreachable(*w.repos):
        # 1: every read command and lock work without any source.
        hi.passes(hi.validate(cli, pay))
        assert sorted(hi.listing(cli, pay)) == sorted(hi.FOUR)
        described = hi.describe(cli, pay, "Standard", "api-design")
        assert described["status"]["provenance"]["origin"]["commit"] == (
            main)
        result = hi.run_lock(cli, pay)
        assert result.returncode == 0, h1.describe_run(result)
        env = h2.envelope(result, command="lock")
        assert env["plan"]["changes"] == [] and env["changes"] == []

        # 2: the stdio server serves offline.
        with hm.serve(cli, pay) as server:
            first = serve_calls(server)
            listed = server.ok("list", kind="Standard").data
            assert sorted(hm.names(listed["items"])) == sorted(hi.FOUR)
            origin = hm.entry(listed, "api-design")["status"][
                "provenance"]["origin"]
            assert origin == hi.location(
                "platform", platform, main, hi.std_path("api-design"))

    # 3: meanwhile the upstream branch moves.
    hi.write(platform, hi.api_design("2.1.0"), hi.std("observability"))
    newer = hi.commit(git, platform, "newer main")
    assert newer != main

    with hi.unreachable(*w.repos):
        # 4: nothing served changed; the lock is byte-identical.
        with hm.serve(cli, pay) as server:
            assert serve_calls(server) == first
        hi.passes(hi.validate(cli, pay))
    assert hi.lock_bytes(pay) == locked
    after = (pay / hi.LOCK).stat()
    assert after.st_mtime_ns == stat.st_mtime_ns  # never rewritten
    assert h1.porcelain(git, pay) == []
    assert hi.boundary(git, pay) == state
    assert h1.repo_files(pay) == files


@pytest.mark.req("PK-INH-003", "PK-INH-021", "PK-PROD-026", "PK-MCP-042")
def test_serving_does_not_fetch_or_relock_a_moved_upstream(cli, git, w):
    """interfaces.yaml serving.check: with the sources reachable, a moved
    ref target changes no served result until fetch and lock run."""
    pay, platform = w.payments, w.platform
    main = hi.head(git, platform)
    with hm.serve(cli, pay) as server:
        first = serve_calls(server)
        locked = hi.lock_bytes(pay)
        hi.write(platform, hi.api_design("2.1.0"))
        newer = hi.commit(git, platform, "newer main")
        assert serve_calls(server) == first
        assert hi.lock_bytes(pay) == locked
        # Serving stored no upstream commit: lock still sees the old one.
        data = hi.lock(cli, pay, "--update")
        assert data["upstreams"] == []
        assert hi.entries(pay)["platform"]["commit"] == main
        # Only fetch and lock move the pin.
        hi.fetch(cli, pay)
        assert serve_calls(server) == first
        hi.lock(cli, pay, "--update")
        explained = server.ok("explain", kind="Standard",
                              name="api-design").data["item"]
        assert explained["status"]["provenance"]["origin"]["commit"] == (
            newer)
        assert explained["spec"]["version"] == "2.1.0"


# --- cli journey 4 ---------------------------------------------------------

@pytest.mark.req("cli/J4", "PK-CLI-003", "PK-CLI-004", "PK-CLI-005",
                 "PK-CLI-044", "PK-CLI-052", "PK-OUT-007", "PK-SEC-018",
                 "PK-SEC-005", "PK-INH-036")
def test_cli_journey_4_offline_reads_fetch_then_lock(cli, git, w):
    pay = w.payments
    shutil.rmtree(pay / hi.CACHE)   # locked, but not fetched
    locked = hi.lock_bytes(pay)
    files = h1.repo_files(pay)

    def step_1():
        return [cli("get", "standards", "-o", "json", cwd=pay),
                cli("get", "standard", "secure-coding", "-o", "json",
                    cwd=pay)]

    with hi.unreachable(*w.repos):
        # 1: reads fail as an environment failure that names the fix.
        for result in step_1():
            found = hi.not_fetched(result, "platform")
            assert found["category"] == "environment"
            assert hi.NOT_FETCHED in result.stderr
            assert "processkit fetch" in (
                result.stderr.rstrip().splitlines()[-1])
        # 2: lock --update fails the same way; the lock is unchanged.
        hi.not_fetched(hi.run_lock(cli, pay, "--update"), "platform")
        assert hi.lock_bytes(pay) == locked
        # 3a: the server dry run resolves refs at the source.
        result = hi.run_fetch(cli, pay, "--dry-run=server")
        assert result.returncode == 3, h1.describe_run(result)
        assert h2.envelope(result)["outcome"] == "failed"

    # 3b: with the sources back, a dry run writes nothing; fetch changes
    # only the local cache.
    before = hi.cache(pay)
    result = hi.run_fetch(cli, pay, "--dry-run")
    assert result.returncode == 0, h1.describe_run(result)
    assert hi.cache(pay) == before
    assert h1.repo_files(pay) == files
    hi.fetch(cli, pay)
    assert hi.cache(pay) != before
    assert h1.repo_files(pay) == files
    assert h1.porcelain(git, pay) == []

    with hi.unreachable(*w.repos):
        # 4: the reads now succeed offline.
        listed, single = step_1()
        env = h2.envelope(listed, command="get", rc=0)
        assert sorted(e["ref"]["name"] for e in env["data"]["items"]) == (
            sorted(hi.FOUR))
        env = h2.envelope(single, command="get item", rc=0)
        assert env["data"]["metadata"]["name"] == "secure-coding"
        text = cli("describe", "standard", "secure-coding", cwd=pay)
        assert text.returncode == 0, h1.describe_run(text)
        # 5: lock --update resolves from the cache.
        result = hi.run_lock(cli, pay, "--update")
        assert result.returncode == 0, h1.describe_run(result)
        hi.lock_data(result)
    assert hi.lock_bytes(pay) == locked


# --- repository-storage journey 3 ------------------------------------------

@pytest.mark.req("repository-storage/J3", "PK-STORE-003", "PK-STORE-004",
                 "PK-INH-036", "PK-INH-010")
def test_storage_journey_3_the_cache_is_disposable(cli, git, w):
    pay = w.payments

    def context() -> str:
        result = cli("get", "context", "--task", TASK, "--level", "1",
                     "-o", "json", cwd=pay)
        assert result.returncode == 0, h1.describe_run(result)
        return result.stdout

    first = context()
    assert context() == first          # warm cache
    assert "api-design" in first
    files = h1.repo_files(pay)
    shutil.rmtree(pay / hi.CACHE)
    hi.fetch(cli, pay)
    assert context() == first
    assert (pay / hi.CACHE).is_dir()
    assert git("ls-files", hi.CACHE, cwd=pay) == ""   # nothing tracked
    assert h1.porcelain(git, pay) == []
    assert h1.repo_files(pay) == files


# --- MCP: health checks `lock` and `upstreams-fetched` ---------------------

@pytest.mark.req("mcp-context-serving/J10", "PK-MCP-046", "PK-MCP-047",
                 "PK-MCP-089", "PK-MCP-088")
def test_health_is_healthy_with_fetched_upstreams(cli, w):
    with hm.serve(cli, w.payments) as server:
        content = server.read_resource("processkit:health")
        report = server.health()
        assert report["state"] == "healthy"
        assert set(outcomes(report).values()) == {"passed"}
        for name in hi.FOUR:
            assert name not in content["text"], name


@pytest.mark.req("mcp-context-serving/J10", "PK-MCP-046", "PK-MCP-047",
                 "PK-MCP-089", "PK-MCP-042", "PK-CLI-005")
def test_health_blocked_while_a_locked_upstream_is_not_fetched(cli, w):
    """Journey 10 variant (b), at start and after start."""
    pay = w.payments
    shutil.rmtree(pay / hi.CACHE)
    with hm.serve(cli, pay) as server:
        report = server.health()
        assert report["state"] == "blocked"
        assert outcomes(report) == {
            "working-copy": "passed", "project-configuration": "passed",
            "lock": "passed", "upstreams-fetched": "failed",
            "content": "unavailable"}
        assert code_of(report, "upstreams-fetched") == hi.NOT_FETCHED
        found = server.fail("list", hi.NOT_FETCHED, kind="Standard")
        assert found["nextAction"] == "run-fetch", found
        assert found["category"] == "environment", found
        server.fail("get", hi.NOT_FETCHED, kind="Standard",
                    name="secure-coding")
        # The explicit fetch heals the running server.
        hi.fetch(cli, pay)
        assert server.health()["state"] == "healthy"
        server.ok("list", kind="Standard")
        shutil.rmtree(pay / hi.CACHE)
        assert server.health()["state"] == "blocked"


@pytest.mark.req("PK-MCP-046", "PK-MCP-047", "PK-MCP-089", "PK-INH-045")
@pytest.mark.parametrize("fault, code", [
    ("invalid", "inheritance.lock-invalid"),
    ("outdated", "inheritance.lock-outdated"),
    ("absent", "inheritance.lock-outdated"),
])
def test_health_blocked_by_the_lock_check(cli, git, w, fault, code):
    """health.checks: `lock` passes when processkit.lock is valid and
    not outdated; every later check is unavailable."""
    pay = w.payments
    with hm.serve(cli, pay) as server:
        assert server.health()["state"] == "healthy"
        original = hi.lock_bytes(pay)
        if fault == "invalid":
            hi.edit_lock(pay, lambda doc: doc.pop("kind"))
        elif fault == "outdated":
            hi.edit_lock(pay, lambda doc: doc["upstreams"][0].update(
                ref="develop"))
        else:
            (pay / hi.LOCK).unlink()
        report = server.health()
        assert report["state"] == "blocked"
        assert outcomes(report) == {
            "working-copy": "passed", "project-configuration": "passed",
            "lock": "failed", "upstreams-fetched": "unavailable",
            "content": "unavailable"}
        assert code_of(report, "lock") == code
        (pay / hi.LOCK).write_bytes(original)
        assert server.health()["state"] == "healthy"


# --- MCP: the lock as assembly and cache input -----------------------------

@pytest.mark.req("mcp-context-serving/J2", "mcp-context-serving/J9",
                 "PK-MCP-030", "PK-MCP-032", "PK-MCP-042", "PK-MCP-092",
                 "PK-PROD-006", "PK-PROD-007", "PK-INH-010")
def test_lock_change_gives_a_new_cache_key_and_generation(cli, git, w):
    pay, platform = w.payments, w.platform
    with hm.serve(cli, pay) as server:
        first = server.ok("get_context", task=TASK, level=1)
        again = server.ok("get_context", task=TASK, level=1)
        assert again.raw == first.raw
        key = first.data["cacheKey"]
        generation = first.doc["generation"]

        # Journey 2 (b): another upstream pin, fetched and locked.
        hi.write(platform, hi.api_design("2.1.0"))
        newer = hi.commit(git, platform, "api-design 2.1.0")
        hi.fetch(cli, pay)
        assert server.ok("get_context", task=TASK, level=1).raw == (
            first.raw), "fetch alone changed a served result"
        hi.lock(cli, pay, "--update")
        git.commit_all(pay, "update lock")
        second = server.ok("get_context", task=TASK, level=1)
        assert second.data["cacheKey"] != key
        assert second.doc["generation"] != generation
        entry = hm.entry(second.data, "api-design")
        assert entry["item"]["spec"]["version"] == "2.1.0"
        prov = entry["status"]["provenance"]
        assert prov["origin"]["commit"] == newer
        assert prov["overrides"] == []
        # No stale entry: every inherited item of platform names the new
        # commit.
        for item in second.data["items"]:
            origin = item["status"]["provenance"]["origin"]
            if origin["upstream"] == "platform":
                assert origin["commit"] == newer, item["ref"]

        # Journey 9: deleting and rebuilding the cache restores the
        # generation of equal content.
        shutil.rmtree(pay / hi.CACHE)
        server.fail("get_context", hi.NOT_FETCHED, task=TASK, level=1)
        hi.fetch(cli, pay)
        rebuilt = server.ok("get_context", task=TASK, level=1)
        assert rebuilt.raw == second.raw
    # A restarted server gives the same result for equal inputs.
    with hm.serve(cli, pay) as server:
        assert server.ok("get_context", task=TASK, level=1).raw == (
            second.raw)


@pytest.mark.req("PK-MCP-030", "PK-MCP-032", "PK-MCP-042",
                 "PK-STORE-062", "PK-STORE-041")
def test_uncommitted_lock_change_is_served_and_marked(cli, git, w):
    """repository-storage@v1 PK-STORE-062: a changed processkit.lock
    marks the result as uncommitted; the generation carries the lock
    digest."""
    pay = w.payments
    with hm.serve(cli, pay) as server:
        first = server.ok("list", kind="Standard")
        assert first.doc["revision"]["uncommitted"] is False
        hi.write(w.platform, hi.std("observability"))
        git.commit_all(w.platform, "observability")
        hi.fetch(cli, pay)
        hi.lock(cli, pay, "--update")
        second = server.ok("list", kind="Standard")
        assert second.doc["revision"]["uncommitted"] is True
        assert second.doc["revision"]["commit"] == (
            first.doc["revision"]["commit"])
        assert second.doc["generation"] != first.doc["generation"]
        assert "observability" in hm.names(second.data["items"])
        assert "observability" not in hm.names(first.data["items"])


# --- MCP: profiles of locked upstreams (PK-MCP-090) ------------------------

@pytest.mark.req("PK-MCP-090", "PK-MCP-075", "PK-INH-046")
def test_profiles_of_locked_upstreams_are_known(cli, git, tmp_path):
    company = tmp_path / "company"
    git.init(company)
    h2.init_repo(cli, git, company, profiles=("backend",), commit=False)
    hi.write(company, hi.std(
        "backend-rules", applicability={"profiles": ["backend"]}))
    git.commit_all(company, "backend profile")
    repo = hi.project(cli, git, tmp_path / "project",
                      hi.upstream("company", company, "main"))
    hi.fetch_lock(cli, git, repo)

    result = cli("mcp", "serve", "--stdio", "--profile", "marketing",
                 cwd=repo)
    assert result.returncode == 2, result.stderr
    assert hm.UNKNOWN_PROFILE in result.stderr

    with hm.serve(cli, repo, pin=("backend",)) as server:
        data = server.ok("get_context", profiles=["backend"]).data
        assert "backend-rules" in hm.names(data["items"])
        entry = hm.entry(data, "backend-rules")
        assert ("profile", "backend") in hm.basis(entry)
        assert entry["status"]["provenance"]["origin"]["upstream"] == (
            "company")
    with hm.serve(cli, repo) as server:
        server.fail("get_context", hm.UNKNOWN_PROFILE,
                    profiles=["marketing"])
        server.ok("get_context", profiles=["backend"])
