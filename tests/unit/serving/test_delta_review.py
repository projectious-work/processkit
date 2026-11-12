"""Negative tests of the delta plan review of PK1-P5
(``plan-review-delta.md``): DR-02 (blocked state), DR-03 (recorded
verbs), DR-04 and DR-11 (one assembly of rule sources), DR-06
(override drafts), DR-08 (health without the snapshot lock)."""

from __future__ import annotations

import json
import random
import threading

import pytest

from fakes import ListLog, repos
from fakes import access as fixture
from fakes.access import CI_BOT, NOW, Shared, grant, rule
from fakes.context import make_context
from fakes.inheritance import Project, Repo, override, standard
from fakes.inheritance import rule as std_rule
from processkit.adapters.access_rules import RuleAccess
from processkit.adapters.log_sinks import AuditSink
from processkit.core.access import declarations, evaluate, model
from processkit.core.kernel import jcs
from processkit.core.kernel.result import OperationResult
from processkit.core.operations import auth
from processkit.core.operations.disclosure import blocked_for_remote
from processkit.core.operations.resources import Refused
from processkit.core.ports import Principal

CAROL = Principal("carol", (), "oidc")


def company() -> Repo:
    repo = Repo("company")
    repo.add(
        standard("secure-coding", rules=[std_rule("SEC-001")]),
        standard("hidden-rule", rules=[std_rule("HID-001")]),
    )
    repo.commit("refs/tags/v1.0.0")
    return repo


def project() -> Project:
    made = Project().store(base := company())
    made.use(("company", base, "v1.0.0"))
    made.add(
        fixture.access_role("reader", rule(names=["secure-coding"])),
        grant("carol-reads", ("User", "carol"), "reader", "root"),
    )
    return made


def render(done) -> bytes:
    if isinstance(done, OperationResult):
        done = {
            "data": done.data,
            "diagnostics": [made.to_json() for made in done.diagnostics],
        }
    return jcs.canonical_bytes(done)


@pytest.mark.req("PK-ACC-023", "PK-PROD-011")
def test_dr_02_a_blocked_state_shows_no_operator_finding() -> None:
    """An upstream that is not fetched blocks the server; the
    operator's import-list finding is in the blocking findings and
    must not reach a non-local principal through any surface."""
    made = project()
    made.cache.wipe()
    operator = {"inheritance.import-access-rules": ["company", "unknown"]}
    shared = Shared(made.fs, imports=("company", "unknown"), operator=operator)
    blocking = shared.serving.manager.current().loaded.blocking
    codes = [finding.code for finding in blocking]
    assert "inheritance.import-unknown-upstream" in codes
    assert shared.serving.manager.current().snapshot is None
    local = shared.serving.call("list", kind="Standard")
    assert "inheritance.import-unknown-upstream" in [
        finding.code for finding in local.diagnostics
    ]
    surfaces = [
        ("call", "list", {"kind": "Standard"}),
        ("call", "get", {"kind": "Standard", "name": "secure-coding"}),
        ("call", "get_context", {}),
        ("call", "ontology", {}),
        ("call", "validate", {"kind": "Standard", "content": "{}"}),
        ("resource_read", "processkit://root/Standard/secure-coding"),
        ("prompt_get", "Skill/nope"),
        ("resources_list", None),
        ("prompts_list", None),
        ("briefing",),
    ]
    for step in surfaces:
        try:
            found = render(shared.run(CAROL, step)).decode()
        except Refused as refused:
            found = json.dumps(refused.diagnostic.to_json())
        assert "import-unknown-upstream" not in found, step
        assert "import-access-rules" not in found, step
        assert '"unknown"' not in found, step
    blocked = shared.call(CAROL, "list", kind="Standard")
    assert blocked.data is None
    assert [finding.code for finding in blocked.diagnostics] == [
        "cli.upstream-not-fetched"
    ]


@pytest.mark.req("PK-ACC-023")
def test_dr_02_the_filter_keeps_a_reason_and_no_names() -> None:
    catalog = make_context().catalog
    operator = catalog.make(
        "inheritance.import-unknown-upstream",
        evidence={"key": "inheritance.import-access-rules", "upstream": "x"},
        upstream="x",
    )
    plain = catalog.make("cli.upstream-not-fetched", upstream="company")
    named = catalog.make(
        "inheritance.upstream-invalid",
        evidence={"upstream": "company", "item": "Standard/secret"},
        upstream="company",
    )
    assert blocked_for_remote([operator, plain], catalog) == [plain]
    assert blocked_for_remote([], catalog) == []
    assert blocked_for_remote([operator], catalog) == []
    reduced = blocked_for_remote([operator, named], catalog)
    assert [made.code for made in reduced] == ["inheritance.upstream-invalid"]
    assert reduced[0].evidence is None
    assert "secret" not in json.dumps(reduced[0].to_json())


OPERATIONS = {
    "get_context": ("call", "get_context", {}),
    "list": ("call", "list", {"kind": "Standard"}),
    "get": (
        "call",
        "get",
        {"kind": "Standard", "namespace": "engineering", "name": "eng-std"},
    ),
    "explain": (
        "call",
        "explain",
        {"kind": "Standard", "namespace": "engineering", "name": "eng-std"},
    ),
    "validate": (
        "call",
        "validate",
        {
            "kind": "Standard",
            "content": repos.dumps(
                fixture.standard("draft", "engineering", "internal")
            ),
        },
    ),
    "ontology": ("call", "ontology", {}),
    "resources/list": ("resources_list", None),
    "resources/read": (
        "resource_read",
        "processkit://engineering/Standard/eng-std",
    ),
    "resources/read of processkit:health": (
        "resource_read",
        "processkit:health",
    ),
    "prompts/list": ("prompts_list", None),
    "prompts/get": ("prompt_get", "Skill/engineering/helper"),
}


@pytest.mark.req("PK-ACC-022", "PK-ACC-045", "PK-ACC-053")
def test_dr_03_recorded_verbs_equal_the_declarations() -> None:
    """Each MCP operation writes decision records with exactly the
    verb its declaration names, and none when it declares none."""
    fs = fixture.common(
        repos.skill(
            "helper", "engineering", {"sensitivity": "internal"}, title="H"
        )
    )
    shared = Shared(fs)
    covered = set()
    for entry in declarations.MCP_OPERATIONS:
        name = entry.operation
        if name not in OPERATIONS:
            continue
        covered.add(name)
        shared.audit.records.clear()
        try:
            shared.run(CI_BOT, OPERATIONS[name])
        except Refused:
            pass
        verbs = {row[0] for row in shared.audit.decisions()}
        if entry.verb is None:
            # Baseline N-38: a filter of an operation declared
            # ``verb: none`` is a projection and writes no record.
            assert verbs == set(), name
        else:
            assert verbs == {entry.verb}, name
    shared.audit.records.clear()
    shared.run(CI_BOT, ("briefing",))
    assert {row[0] for row in shared.audit.decisions()} == {
        declarations.operation("briefing index").verb,
        declarations.operation("briefing rules of always-on standards").verb,
    }
    left = {entry.operation for entry in declarations.MCP_OPERATIONS} - covered
    assert left == {
        "briefing index",
        "briefing rules of always-on standards",
        "excluded-item report (PK-MCP-045)",
        "reference resolution",
    }


def can_i_decision(fs, principal, verb, key, operator=None):
    ctx = make_context(fs)
    ctx.settings.operator.update(
        {"access.impersonators": ["tester"], **(operator or {})}
    )
    ctx.sink = ListLog()
    done = auth.can_i(
        ctx,
        auth.CanIRequest(
            verb,
            key[0],
            key[2],
            principal.user,
            tuple(principal.groups),
            key[1],
        ),
        AuditSink(ctx.sink),
        lambda: True,
    )
    assert done.data is not None, done.diagnostics
    granted = done.data["grantedBy"] or {}
    return done.data["decision"] == "allow", granted.get("binding")


@pytest.mark.req("PK-ACC-027", "PK-ACC-047", "PK-ACC-044")
def test_dr_11_can_i_agrees_with_the_server_for_every_item() -> None:
    """Property: for random principals ``auth can-i`` allows exactly
    the rows of the server's access set, with the same granting
    Binding, on the common fixture and with imported rule sources."""
    generator = random.Random(11)
    users = ["alice", "carol", "ci-bot", "zed"]
    groups = ["engineering@example.com", "ops", "writers"]
    extra = [
        grant("zed-fin", ("User", "zed"), "ops-reader", "finance"),
        grant("aaa-eng", ("Group", "writers"), "standards-reader", "root"),
    ]
    fs = fixture.common(*extra)
    snapshot = fixture.snapshot(fs)
    items = snapshot.served()
    policy = RuleAccess()
    for _ in range(12):
        principal = Principal(
            generator.choice(users),
            tuple(sorted(generator.sample(groups, generator.randint(0, 3)))),
            "local",
        )
        remote = Principal(principal.user, principal.groups, "oidc")
        granted = policy.access_set(
            remote, items, 0.0 + NOW, snapshot.upstreams
        )
        for item in items:
            if not item.name or item.kind is None:
                continue
            for verb in ("get", "list"):
                key = (item.kind, item.namespace, item.name)
                allowed, binding = can_i_decision(fs, principal, verb, key)
                assert allowed == granted.may(verb, *key), (principal, key)
                assert binding == granted.binding(verb, *key)


@pytest.mark.req("PK-INH-030", "PK-INH-059", "PK-ACC-047")
def test_dr_11_both_use_the_same_imports() -> None:
    made = project()
    made.add(grant("bob-local", ("User", "bob"), "reader", "root"))
    upstream = Repo("company")
    upstream.add(
        standard("secure-coding", rules=[std_rule("SEC-001")]),
        fixture.access_role("up-reader", rule()),
        grant("dora-up", ("User", "dora"), "up-reader", "root"),
    )
    upstream.commit("refs/tags/v1.0.0")
    served = Project().store(upstream).use(("company", upstream, "v1.0.0"))
    dora = Principal("dora", (), "local")
    key = ("Standard", "root", "secure-coding")
    snapshot = fixture.snapshot(served.fs)
    for imports, expected in (
        ((), False),
        (("company",), True),
        (("x",), False),
    ):
        operator = {"inheritance.import-access-rules": list(imports)}
        allowed, _ = can_i_decision(served.fs, dora, "get", key, operator)
        policy = RuleAccess(imports)
        granted = policy.access_set(
            Principal("dora", (), "oidc"),
            snapshot.served(),
            NOW,
            snapshot.upstreams,
        )
        assert allowed is granted.may("get", *key) is expected, imports
    base = model.build(snapshot.served())
    grants = evaluate.bound_grants(base, dora, NOW, ("company",), None)
    assert grants == []


@pytest.mark.req("PK-ACC-044")
def test_dr_04_the_memo_key_names_binding_and_source() -> None:
    """Two grants with one Binding reference from different sources
    never share a memo entry."""
    made = project()
    snapshot = fixture.snapshot(made.fs)
    items = snapshot.served()
    policy = RuleAccess(("company",))
    policy.access_set(CAROL, items, NOW, snapshot.upstreams)
    keys = list(policy._sets)
    assert keys == [(("Binding/carol-reads", None),)]
    assert all(
        isinstance(pair, tuple) and len(pair) == 2
        for key in keys
        for pair in key
    )


def draft_of(document: dict) -> dict:
    return {"kind": document["kind"], "content": repos.dumps(document)}


@pytest.mark.req("PK-PROD-011", "PK-ACC-023")
def test_dr_06_override_drafts_resolve_readable_targets_only() -> None:
    made = project()
    shared = Shared(made.fs)

    def validate(name: str, version: str = "1.0.0"):
        document = override(
            name, "company", version, addRules=[std_rule("LOC-001")]
        )
        done = shared.call(CAROL, "validate", **draft_of(document))
        return done, sorted(finding.code for finding in done.diagnostics)

    # A readable target: the override is resolved as for the local
    # user, here with the finding of a stale version.
    readable, codes = validate("secure-coding", "0.9.0")
    assert codes == ["inheritance.override-stale"]
    assert validate("secure-coding")[1] == []
    # An unreadable target is answered exactly as a missing one.
    hidden, hidden_codes = validate("hidden-rule")
    missing, missing_codes = validate("no-such-rule")
    assert (
        hidden_codes
        == missing_codes
        == ["inheritance.override-target-not-found"]
    )
    assert render(hidden).replace(b"hidden-rule", b"X") == render(
        missing
    ).replace(b"no-such-rule", b"X")
    stale_hidden, _ = validate("hidden-rule", "0.9.0")
    stale_missing, _ = validate("no-such-rule", "0.9.0")
    assert render(stale_hidden).replace(b"hidden-rule", b"X") == render(
        stale_missing
    ).replace(b"no-such-rule", b"X")
    # The local user gets the same answers for the readable and the
    # missing target, and resolves the hidden one.
    local = shared.serving
    document = override(
        "secure-coding", "company", "0.9.0", addRules=[std_rule("LOC-001")]
    )
    done = local.call("validate", **draft_of(document))
    assert sorted(f.code for f in done.diagnostics) == codes
    assert render(done) == render(readable)
    document = override(
        "hidden-rule", "company", "0.9.0", addRules=[std_rule("LOC-001")]
    )
    done = local.call("validate", **draft_of(document))
    assert [f.code for f in done.diagnostics] == ["inheritance.override-stale"]
    # A plain draft named like an unreadable inherited item gives no
    # conflict finding.
    plain = standard("hidden-rule", rules=[std_rule("X-001")])
    fresh = standard("brand-new", rules=[std_rule("X-001")])
    one = shared.call(CAROL, "validate", **draft_of(plain))
    two = shared.call(CAROL, "validate", **draft_of(fresh))
    assert render(one) == render(two)
    assert one.diagnostics == ()


@pytest.mark.req("PK-ACC-052", "PK-ACC-033")
def test_dr_08_health_never_queues_behind_a_change_check() -> None:
    shared = Shared(fixture.common())
    manager = shared.serving.manager
    assert shared.session.state() == "healthy"
    loads = manager.loads
    stamps = shared.serving.probe.stamps
    held = threading.Event()
    release = threading.Event()

    def hold() -> None:
        with manager._lock:
            held.set()
            release.wait(5)

    holder = threading.Thread(target=hold)
    holder.start()
    assert held.wait(5)
    results: list[str] = []
    reader = threading.Thread(
        target=lambda: results.append(shared.session.state())
    )
    reader.start()
    reader.join(2)
    # The state came from the last snapshot, without the lock and
    # without a change check.
    assert results == ["healthy"]
    assert shared.serving.probe.stamps == stamps and manager.loads == loads
    release.set()
    holder.join(5)
    assert shared.session.state() == "healthy"
    assert shared.serving.probe.stamps > stamps
