"""Findings of PK1-P4 integration loop 1 (IL4-01, -02, -05, -06) and
the health check ``lock`` (PK1-P3 review amendment F-14)."""

from __future__ import annotations

import json

import pytest

from fakes import repos
from fakes.context import Serving, make_context
from fakes.inheritance import (
    Project,
    Repo,
    company,
    fixture,
    platform,
    rule,
    standard,
    toml,
)
from processkit.core.inheritance.lockfile import Lock, LockEntry, serialize
from processkit.core.kernel.result import exit_code
from processkit.core.operations import (
    fetch,
    get_context,
    get_item,
    list_items,
    validate,
)
from processkit.core.operations import lock as lock_op
from processkit.core.operations.get_item import GetRequest
from processkit.core.operations.list_items import ListRequest
from processkit.core.operations.lock import LockRequest
from processkit.core.operations.validate import ValidateRequest

LOCK = "/repo/processkit.lock"
WRONG = "sha256:" + "9" * 64


def codes(done) -> list[str]:
    return [made.code for made in done.diagnostics]


def with_digest(project: Project, name: str, digest: str) -> LockEntry:
    entries = [
        LockEntry(e.name, e.source, e.ref, e.commit, digest)
        if e.name == name
        else e
        for e in project.entries
    ]
    old = [e for e in project.entries if e.name == name][0]
    project.lock(*entries)
    return old


@pytest.mark.req("PK-INH-004", "PK-INH-037")
@pytest.mark.parametrize("name", ["platform", "platform/company"])
def test_il4_01_lock_fails_on_a_cached_digest_mismatch(name: str) -> None:
    project, base, middle = fixture()
    old = with_digest(project, name, WRONG)
    before = project.fs.files[LOCK]
    for request in (LockRequest(yes=True), LockRequest(dry_run="client")):
        done = lock_op.run(make_context(project.fs), request)
        assert codes(done) == ["inheritance.digest-mismatch"]
        made = done.diagnostics[0]
        assert (made.severity, made.category) == ("error", "environment")
        assert made.evidence == {
            "upstream": name,
            "expected": WRONG,
            "actual": old.digest,
        }
        assert exit_code(done.diagnostics) == 3 and done.data is None
        assert project.fs.files[LOCK] == before
        assert project.fs.written == []
    # an absent cache is no mismatch: a kept entry needs no data (N-09)
    project.cache.wipe()
    done = lock_op.run(make_context(project.fs), LockRequest(yes=True))
    assert codes(done) == [] and done.plan["changes"] == []


@pytest.mark.req("PK-INH-035", "PK-INH-036", "PK-INH-039")
def test_il4_02_a_commit_id_the_source_lacks_resolves_to_null() -> None:
    base = company()
    project = Project()
    base.publish(project.fetcher)
    absent = "0123456789abcdef0123456789abcdef01234567"
    known = base.resolve("v1.0.0")
    project.configure(
        upstreams=[
            ("gone", base.source, absent),
            ("pinned", base.source, known),
        ]
    )
    done = fetch.run(
        make_context(project.fs),
        fetch.FetchRequest(),
        project.fetcher,
        project.cache,
    )
    assert codes(done) == ["inheritance.upstream-missing"]
    assert done.diagnostics[0].evidence == {
        "upstream": "gone",
        "commit": absent,
    }
    assert exit_code(done.diagnostics) == 3
    assert [(r["upstream"], r["commit"]) for r in done.data["refs"]] == [
        ("gone", None),
        ("pinned", known),
    ]
    assert project.cache.resolution(base.source, absent) is None
    assert project.cache.resolution(base.source, known) == known


@pytest.mark.req("PK-INH-045", "PK-CLI-028")
def test_il4_05_outdated_is_an_error_of_validate_when_not_fetched() -> None:
    project, base, middle = fixture()
    entries = [
        LockEntry(e.name, e.source, "other-ref", e.commit, e.digest)
        if e.name == "platform"
        else e
        for e in project.entries
    ]
    project.lock(*entries)
    project.cache.wipe()
    draft = json.dumps(standard("draft", rules=[rule("DRA-001")]))
    runs = [
        validate.run(make_context(project.fs), ValidateRequest()),
        validate.run(
            make_context(project.fs), ValidateRequest(draft=draft.encode())
        ),
        Serving(project.fs).call("validate", kind="Standard", content=draft),
    ]
    for done in runs:
        found = {made.code: made for made in done.diagnostics}
        assert sorted(found) == [
            "cli.upstream-not-fetched",
            "inheritance.lock-outdated",
        ]
        outdated = found["inheritance.lock-outdated"]
        assert (outdated.severity, outdated.category) == ("error", "validation")
        assert exit_code(done.diagnostics) == 3  # environment precedes
    # every other command keeps the warning
    done = list_items.run(
        make_context(project.fs), ListRequest("Standard", None, "root")
    )
    severities = {made.code: made.severity for made in done.diagnostics}
    assert severities["inheritance.lock-outdated"] == "warning"
    tool = Serving(project.fs).call("list", kind="Standard")
    assert {m.code: m.severity for m in tool.diagnostics} == severities


def two_commits() -> Project:
    """The inputs of IL4-06: two paths reach company at two commits; a
    winner is declared for code-review only."""
    base = company()
    middle = platform(base)
    security = Repo("security")
    base.add(standard("code-review", "1.1.0", rules=[rule("REV-002")]))
    base.commit("refs/tags/v1.1.0")
    security.configure(upstreams=[("company", base.source, "v1.1.0")])
    security.lock(base.entry("company", "v1.1.0")).commit()
    project = Project().store(base, middle, security)
    project.use(
        ("platform", middle, "main"),
        ("security", security, "main"),
        winners=[("Standard/code-review", "security")],
    )
    return project


@pytest.mark.req("PK-INH-014", "PK-INH-047", "PK-CLI-028", "PK-MCP-058")
def test_il4_06_an_unresolved_identity_fails_only_what_addresses_it() -> None:
    project = two_commits()
    done = validate.run(make_context(project.fs), ValidateRequest())
    assert codes(done) == ["inheritance.winner-missing"]
    assert done.diagnostics[0].severity == "error"
    assert done.diagnostics[0].evidence["item"] == "Standard/secure-coding"
    assert exit_code(done.diagnostics) == 1
    serving = Serving(project.fs)
    other = GetRequest("Standard", "code-review")
    singles = [
        get_item.describe(make_context(project.fs), other),
        get_item.get(make_context(project.fs), other),
        serving.call("explain", kind="Standard", name="code-review"),
        serving.call("get", kind="Standard", name="code-review"),
    ]
    for done in singles:
        assert done.diagnostics == () and exit_code(done.diagnostics) == 0
        item = done.data.get("item", done.data)
        origin = item["status"]["provenance"]["origin"]
        assert origin["upstream"] == "security/company"
        assert item["status"]["validation"]["outcome"] == "valid"
        assert item["spec"]["version"] == "1.1.0"
    assert singles[0].data == singles[2].data
    # the unresolved identity itself: not found, with the reason
    mine = GetRequest("Standard", "secure-coding")
    for done in (
        get_item.describe(make_context(project.fs), mine),
        serving.call("get", kind="Standard", name="secure-coding"),
    ):
        assert sorted(codes(done)) == [
            "inheritance.winner-missing",
            "mcp-context-serving.item-not-found",
        ]
        assert done.data is None and exit_code(done.diagnostics) != 0
    # results with many items: a warning, never a failure
    many = [
        list_items.run(
            make_context(project.fs), ListRequest("Standard", None, "root")
        ),
        get_context.run(
            make_context(project.fs),
            get_context.ContextRequest("review a change"),
        ),
        serving.call("list", kind="Standard"),
        serving.call("get_context", task="review a change"),
    ]
    for done in many:
        assert codes(done) == ["inheritance.winner-missing"]
        assert done.diagnostics[0].severity == "warning"
        assert exit_code(done.diagnostics) == 0 and done.data is not None
    names = {row["ref"]["name"] for row in many[0].data["items"]}
    assert "secure-coding" not in names and "code-review" in names
    # item findings that an item carries stay in its status
    project.add(standard("api-design", rules=[rule("LOC-001")]))
    done = get_item.describe(make_context(project.fs), other)
    assert done.diagnostics == () and exit_code(done.diagnostics) == 0
    conflicting = get_item.get(
        make_context(project.fs), GetRequest("Standard", "api-design")
    )
    status = conflicting.data["status"]["validation"]
    assert status["outcome"] == "invalid"
    assert [d["code"] for d in status["diagnostics"]] == [
        "inheritance.conflict"
    ]
    assert exit_code(conflicting.diagnostics) == 0


def lock_check(fs) -> tuple:
    serving = Serving(fs)
    report = serving.session.health(serving.request())
    row = [c for c in report["checks"] if c["id"] == "lock"][0]
    return report["state"], row["outcome"], row.get("code")


@pytest.mark.req("PK-MCP-047", "PK-MCP-089", "PK-INH-045")
def test_the_lock_health_check_evaluates_the_lock() -> None:
    """PK1-P3 amendment F-14: passed only when the lock is valid for
    the declarations, or absent with no upstream declared."""
    passed = ("healthy", "passed", None)
    assert lock_check(repos.governed()) == passed
    empty = repos.governed()
    empty.put(LOCK, serialize(Lock()))
    assert lock_check(empty) == passed
    invalid = ("blocked", "failed", "inheritance.lock-invalid")
    for content, expected in (
        (
            "garbage, not JSON",
            ("blocked", "failed", "security.malformed-input"),
        ),
        ("{}\n", invalid),
        ('{"apiVersion": "x/v9", "kind": "Lock", "upstreams": []}', invalid),
        ('{"kind": "Lock", "upstreams": [{"name": "x"}]}', invalid),
        ("[]", invalid),
    ):
        broken = repos.governed()
        broken.put(LOCK, content)
        assert lock_check(broken) == expected, content
    base = company()
    declared = toml(upstreams=[("company", base.source, "v1.0.0")])
    outdated = ("blocked", "failed", "inheritance.lock-outdated")
    assert lock_check(repos.governed(toml=declared)) == outdated
    stale = repos.governed()
    stale.put(LOCK, serialize(Lock.of([base.entry("company", "v1.0.0")])))
    assert lock_check(stale) == outdated  # entries, nothing declared
    project, _, _ = fixture()
    assert lock_check(project.fs) == passed
    project.configure(upstreams=[("platform", "/srv/git/moved", "main")])
    assert lock_check(project.fs) == outdated
