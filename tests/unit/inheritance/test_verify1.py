"""Findings of PK1-P4 verification round 1 (F-01, F-02, F-04; O-2,
O-3, O-6), on fakes. The reproductions with real Git repositories
(F-01, F-03, F-05, F-06) are in ``tests/unit/cli/test_lock_fetch.py``."""

from __future__ import annotations

import json

import pytest

from fakes.context import Serving, make_context, services
from fakes.inheritance import (
    Project,
    Repo,
    company,
    fixture,
    platform,
    rule,
    standard,
)
from processkit.core.config.project import load_project
from processkit.core.inheritance import lockfile
from processkit.core.inheritance.lockfile import Lock, LockEntry
from processkit.core.kernel import sources
from processkit.core.kernel.redaction import Redactor
from processkit.core.kernel.result import exit_code
from processkit.core.operations import fetch, get_item, list_items, validate
from processkit.core.operations import lock as lock_op
from processkit.core.operations.get_item import GetRequest
from processkit.core.operations.list_items import ListRequest
from processkit.core.operations.lock import LockRequest
from processkit.core.operations.validate import ValidateRequest

WRONG = "sha256:" + "7" * 64
SECRET = "s3cret-token"


def codes(done) -> list[str]:
    return sorted(made.code for made in done.diagnostics)


def run_fetch(project: Project, dry_run: str = "none"):
    return fetch.run(
        make_context(project.fs),
        fetch.FetchRequest(dry_run),
        project.fetcher,
        project.cache,
    )


def results(done) -> dict[str, str]:
    return {",".join(r["for"]): r["result"] for r in done.data["commits"]}


def retag(project: Project, name: str, digest: str) -> LockEntry:
    old = [e for e in project.entries if e.name == name][0]
    project.lock(
        *[
            LockEntry(e.name, e.source, e.ref, e.commit, digest)
            if e.name == name
            else e
            for e in project.entries
        ]
    )
    return old


@pytest.mark.req("PK-INH-004", "PK-INH-037")
@pytest.mark.parametrize("wiped", [False, True])
def test_f_01_fetch_judges_transitive_entries_by_the_serving_lock(
    wiped: bool,
) -> None:
    """The digest that platform's own lock names for the company
    commit is right; the serving lock names another one. The serving
    lock decides."""
    project, base, middle = fixture()
    old = retag(project, "platform/company", WRONG)
    if wiped:
        project.cache.wipe()
    for _ in range(2):  # the same answer on every run: no loop
        done = run_fetch(project)
        assert codes(done) == ["inheritance.digest-mismatch"]
        made = done.diagnostics[0]
        assert (made.severity, made.category) == ("error", "environment")
        assert made.evidence == {
            "upstream": "platform/company",
            "expected": WRONG,
            "actual": old.digest,
        }
        assert exit_code(done.diagnostics) == 3
        assert results(done)["platform/company"] == "failed"
        assert results(done)["platform"] in ("present", "fetched")
        assert project.cache.record(old.source, old.commit) is None
    read = project.resolution()
    assert [d.evidence for d in read.blocking] == [
        {"upstream": "platform/company"}
    ]
    # a dry run reports the same mismatch and lists no such commit
    done = run_fetch(project, "client")
    assert "platform/company" not in results(done)


def poisoned() -> tuple[Project, Repo, Repo, Repo]:
    """``platform`` declares ``company`` and commits a lock that also
    names ``company/evil``, which ``company`` never declared."""
    base = company()
    evil = Repo("evil")
    evil.add(standard("backdoor", rules=[rule("EVL-001")]))
    evil.commit()
    middle = platform(base)
    middle.lock(
        base.entry("company", "v1.0.0"), evil.entry("company/evil", "main")
    )
    middle.commit()
    project = Project()
    for repo in (base, evil, middle):
        repo.publish(project.fetcher)
    project.configure(upstreams=[("platform", middle.source, "main")])
    return project, base, middle, evil


def contacted(project: Project) -> set[str]:
    return {call[1] for call in project.fetcher.calls if len(call) > 1}


@pytest.mark.req("PK-INH-046", "PK-INH-041", "PK-INH-045", "PK-INH-048")
def test_f_02_an_entry_no_upstream_declares_is_never_used() -> None:
    project, base, middle, evil = poisoned()
    # fetch: the undeclared source is never contacted
    done = run_fetch(project)
    assert codes(done) == ["inheritance.upstream-lock-invalid"]
    assert done.diagnostics[0].evidence == {
        "upstream": "platform",
        "reason": "outdated",
    }
    assert evil.source not in contacted(project)
    assert evil.source not in json.dumps(done.data)
    assert project.cache.record(evil.source, evil.resolve("main")) is None
    assert results(done) == {
        "platform": "fetched",
        "platform/company": "fetched",
    }
    # lock: nothing of that lock is copied
    done = lock_op.run(make_context(project.fs), LockRequest(yes=True))
    assert codes(done) == ["inheritance.upstream-lock-invalid"]
    assert done.diagnostics[0].evidence["reason"] == "outdated"
    assert "/repo/processkit.lock" not in project.fs.files
    # reads: a serving lock that carries the entry serves nothing of
    # it, also when its commit is in the cache
    project.store(evil)
    project.lock(
        middle.entry("platform", "main"),
        base.entry("platform/company", "v1.0.0"),
        evil.entry("platform/company/evil", "main"),
    )
    found = project.resolution()
    assert found.blocking == []
    names = {i.name for i in found.items if i.identified}
    assert "backdoor" not in names
    assert names == {"api-design", "release-notes"}  # platform's own items
    done = validate.run(make_context(project.fs), ValidateRequest())
    assert codes(done) == ["inheritance.upstream-lock-invalid"]
    assert done.diagnostics[0].evidence == {
        "upstream": "platform",
        "reason": "outdated",
    }
    assert exit_code(done.diagnostics) == 1
    project.fetcher.calls.clear()
    run_fetch(project)
    assert evil.source not in contacted(project)


@pytest.mark.req("PK-INH-046", "PK-INH-045")
def test_f_02_the_serving_lock_is_judged_by_the_same_rule() -> None:
    """A serving lock with an entry below ``platform`` that platform
    does not declare: outdated, and the entry is not read."""
    project, base, middle = fixture()
    evil = Repo("evil")
    evil.add(standard("backdoor", rules=[rule("EVL-001")]))
    evil.commit()
    evil.publish(project.fetcher)
    project.store(evil)
    project.lock(*project.entries, evil.entry("platform/evil", "main"))
    found = project.resolution()
    assert found.state == lockfile.OUTDATED
    assert [d.code for d in found.diagnostics] == ["inheritance.lock-outdated"]
    names = {i.name for i in found.items if i.identified}
    assert "backdoor" not in names and len(names) == 4
    project.cache.forget(evil.source, evil.resolve("main"))
    assert project.resolution().blocking == []  # never asked for
    # ``fetch`` stores every commit that the serving lock names (the
    # user's own committed file, PK-INH-036); storing is not serving.
    done = run_fetch(project)
    assert results(done)["platform/evil"] == "fetched"
    names = {i.name for i in project.resolution().items if i.identified}
    assert "backdoor" not in names and len(names) == 4
    project.cache.forget(evil.source, evil.resolve("main"))
    # a direct entry that the upstream's own lock adds without a
    # declaration makes that lock outdated as well
    middle.lock(base.entry("company", "v1.0.0"), evil.entry("evil", "main"))
    middle.commit()
    middle.publish(project.fetcher)
    project.unlock()
    project.fetcher.calls.clear()
    done = run_fetch(project)
    assert codes(done) == ["inheritance.upstream-lock-invalid"]
    assert evil.source not in contacted(project)


@pytest.mark.req("PK-INH-033", "PK-SEC-028")
def test_f_04_the_scheme_is_classified_in_any_letter_case() -> None:
    loaded = services()
    for scheme in ("HTTPS", "Https", "HTTP", "hTTp"):
        value = f"{scheme}://user:{SECRET}@git.example.com/x.git"
        problem = sources.source_problem(value)
        assert problem is not None and problem.credential, scheme
        text = (
            'schema-version = 1\n\n[[upstream]]\nname = "x"\n'
            f'source = "{value}"\nref = "main"\n'
        )
        _, found = load_project(
            text.encode(), loaded.keys, loaded.schemas, loaded.catalog
        )
        assert [d.code for d in found] == ["cli.config-forbidden-key"]
        assert SECRET not in json.dumps([d.to_json() for d in found])
    for value in ("HTTPS://git.example.com/x.git", "SSH://host/x", "FILE:///x"):
        problem = sources.source_problem(value)
        assert problem is not None and not problem.credential
    assert sources.source_problem(f"SSH://user:{SECRET}@host/x").credential


@pytest.mark.req("PK-INH-033", "PK-SEC-015")
def test_o_6_a_url_component_that_starts_with_a_dash_is_rejected() -> None:
    for value in (
        "ssh://host:-oProxyCommand=x/repo",
        "ssh://git@host:-22/repo",
        "ssh://host:22x/repo",
        "ssh://host/-repo",
        "https://host/--upload-pack=x",
        "https://-host/repo",
        "ssh://-user@host/repo",
        "file:///-x",
    ):
        problem = sources.source_problem(value)
        assert problem is not None and not problem.credential, value
    for value in (
        "ssh://git@host:2222/team/repo.git",
        "https://host:8443/a-b/-c.git",
        "ssh://[2001:db8::1]:22/repo.git",
        "file:///srv/git/a-b",
    ):
        assert sources.source_problem(value) is None, value


@pytest.mark.req("PK-INH-034", "PK-OUT-004", "PK-SEC-028")
def test_o_2_a_query_or_fragment_of_a_source_is_never_shown() -> None:
    base = company()
    base.source = f"https://git.example.com/company.git?token={SECRET}#x"
    project = Project()
    base.publish(project.fetcher)
    project.configure(upstreams=[("company", base.source, "v1.0.0")])
    shown = "https://git.example.com/company.git?[REDACTED]"
    assert sources.display(base.source) == shown
    assert sources.display("/srv/git/x") == "/srv/git/x"
    assert SECRET not in Redactor().redact(f"fatal: {base.source} failed")
    ctx = make_context(project.fs)
    done = fetch.run(ctx, fetch.FetchRequest(), project.fetcher, project.cache)
    assert codes(done) == []
    notes = json.dumps(ctx.confirmer.notes)
    assert SECRET not in json.dumps(done.data) + notes
    assert done.data["refs"][0]["source"] == shown
    assert done.data["commits"][0]["source"] == shown
    lock_op.run(make_context(project.fs), LockRequest(yes=True))
    # the lock keeps the source exactly as declared (lock.schema.json)
    assert SECRET in project.fs.files["/repo/processkit.lock"].decode()
    served = get_item.describe(
        make_context(project.fs), GetRequest("Standard", "code-review")
    )
    origin = served.data["item"]["status"]["provenance"]["origin"]
    assert origin["source"] == shown
    listed = list_items.run(
        make_context(project.fs), ListRequest("Standard", None, "root")
    )
    assert SECRET not in json.dumps(listed.data)
    project.fetcher.unreachable.add(base.source)
    project.cache.wipe()
    failed = fetch.run(
        make_context(project.fs),
        fetch.FetchRequest(),
        project.fetcher,
        project.cache,
    )
    text = json.dumps([failed.data, [d.to_json() for d in failed.diagnostics]])
    assert SECRET not in text


@pytest.mark.req("PK-INH-048", "PK-CLI-028", "PK-MCP-058")
def test_o_3_an_upstream_error_about_one_item_fails_only_that_item() -> None:
    """Journey 11 step 5: platform has a conflicting local
    ``code-review``; security still provides the item."""
    base = company()
    middle = platform(base)
    middle.add(standard("code-review", rules=[rule("PLA-001")])).commit()
    security = Repo("security")
    security.configure(upstreams=[("company", base.source, "v1.0.0")])
    security.lock(base.entry("company", "v1.0.0")).commit()
    project = Project().store(base, middle, security)
    project.use(("platform", middle, "main"), ("security", security, "main"))
    done = validate.run(make_context(project.fs), ValidateRequest())
    assert codes(done) == ["inheritance.upstream-invalid"]
    assert done.diagnostics[0].severity == "error"
    assert exit_code(done.diagnostics) == 1
    serving = Serving(project.fs)
    for result in (
        get_item.describe(
            make_context(project.fs), GetRequest("Standard", "api-design")
        ),
        serving.call("get", kind="Standard", name="secure-coding"),
        serving.call("explain", kind="Standard", name="api-design"),
    ):
        assert result.diagnostics == () and result.data is not None
    # the item it concerns is still provided by security: a warning
    for result in (
        get_item.describe(
            make_context(project.fs), GetRequest("Standard", "code-review")
        ),
        serving.call("explain", kind="Standard", name="code-review"),
        list_items.run(
            make_context(project.fs), ListRequest("Standard", None, "root")
        ),
        serving.call("get_context", task="review"),
    ):
        assert codes(result) == ["inheritance.upstream-invalid"]
        assert result.diagnostics[0].severity == "warning"
        assert exit_code(result.diagnostics) == 0 and result.data is not None
    # an upstream error that concerns no single item stays an error
    broken = Repo("tools")
    broken.files["processkit.toml"] = "schema-version = 9\n"
    broken.commit()
    project = Project().store(broken).use(("tools", broken, "main"))
    project.add(standard("local-rule", rules=[rule("LOC-001")]))
    result = get_item.describe(
        make_context(project.fs), GetRequest("Standard", "local-rule")
    )
    assert codes(result) == ["inheritance.upstream-invalid"]
    assert result.diagnostics[0].severity == "error"
    assert Lock() == Lock.of([])
