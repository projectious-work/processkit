"""Decision records and the audit path (WP5-08; PK-ACC-026, -053;
PK-OUT-003, -008; access-control@v1 journey 16; baseline N-16, N-24;
review F-19)."""

from __future__ import annotations

import io
import json

import pytest

from fakes import ListLog
from fakes import access as fixture
from fakes.access import ALICE, CI_BOT, Shared
from fakes.context import Serving, services
from processkit.adapters.log_sinks import AuditSink, LockedSink, StreamSink
from processkit.core.access import records
from processkit.core.kernel.redaction import Redactor
from processkit.core.ports import Principal

S = services()
B = "https://schemas.projectious.work/processkit/v1/"
RECORD = S.schemas.validator(B + "access-control/access-log-record.schema.json")
ENG = ("Standard", "engineering", "eng-std")
BINDING = "Binding/engineering-reads-standards"


@pytest.mark.req("PK-ACC-026", "PK-ACC-053")
def test_journey_16_decision_records() -> None:
    shared = Shared(fixture.common())
    shared.call(
        ALICE, "get", kind="Standard", namespace="engineering", name="eng-std"
    )
    first = shared.audit.decisions()
    assert ("get", *ENG, "allow", BINDING) in first
    # The reference of ``eng-std`` decides its existing target too
    # (baseline N-16).
    assert first == [
        ("get", *ENG, "allow", BINDING),
        ("get", "Standard", "finance", "fin-std", "deny", None),
    ]
    shared.audit.records.clear()
    shared.call(
        ALICE, "get", kind="Standard", namespace="engineering", name="nope"
    )
    assert shared.audit.decisions() == [
        ("get", "Standard", "engineering", "nope", "deny", None)
    ]
    shared.audit.records.clear()
    shared.call(ALICE, "list", kind="Standard")
    assert sorted(shared.audit.decisions()) == [
        ("list", "Standard", "engineering", "eng-secret", "deny", None),
        ("list", *ENG, "allow", BINDING),
        ("list", "Standard", "finance", "fin-std", "deny", None),
    ]
    for record in shared.audit.records:
        RECORD.validate(record)
        assert record["level"] == "info"
        assert record["event"] == "access.decision"
        assert record["correlationId"] == "c-1"
        assert record["fields"]["principal"] == {
            "user": "alice",
            "groups": ["engineering@example.com"],
            "authenticator": "oidc",
        }


@pytest.mark.req("PK-ACC-053")
def test_records_per_operation_once_per_request_also_on_a_cache_hit() -> None:
    shared = Shared(fixture.common())

    def decided(step: tuple, principal=ALICE) -> list[tuple]:
        shared.audit.records.clear()
        before = shared.audit.writes
        try:
            shared.run(principal, step)
        except Exception:  # noqa: BLE001 - a refusal still writes
            pass
        assert shared.audit.writes - before <= 1
        return sorted(shared.audit.decisions())

    listing = ("call", "list", {"kind": "Standard", "namespace": "engineering"})
    cold = decided(listing)
    assert [row[3] for row in cold] == ["eng-secret", "eng-std"]
    assert decided(listing) == cold  # answered from the cache
    context = decided(("call", "get_context", {"kinds": ["Standard"]}))
    assert {(row[0], row[3]) for row in context} == {
        ("get", "eng-secret"),
        ("get", "eng-std"),
        ("get", "fin-std"),
    }
    assert decided(("call", "get_context", {"kinds": ["Standard"]})) == context
    briefing = decided(("briefing",))
    assert {row[0] for row in briefing} == {"get", "list"}
    assert len(briefing) == 6
    resources = decided(("resources_list", None))
    assert {row[0] for row in resources} == {"list"}
    # Every served item is a candidate: Containers, Roles, Bindings.
    assert len(resources) == len(fixture.common_docs())
    assert decided(("prompts_list", None)) == []
    read = decided(("resource_read", "processkit://finance/Standard/fin-std"))
    assert read == [("get", "Standard", "finance", "fin-std", "deny", None)]
    # Nothing is decided for an unknown kind, a malformed name, a
    # draft, the health resource, or the release ontology.
    for step in (
        ("call", "get", {"kind": "Nope", "name": "x"}),
        ("call", "get", {"kind": "Standard", "name": "Not A Name"}),
        ("call", "list", {"kind": "Standard", "selector": "a=("}),
        ("call", "list", {"kind": "Standard", "limit": 0}),
        ("resource_read", "processkit:health"),
        ("resource_read", "not a uri"),
        ("call", "ontology", {}),
    ):
        assert decided(step) == [], step
    both = decided(
        (
            "call",
            "get",
            {"kind": "Standard", "namespace": "engineering", "name": "eng-std"},
        ),
        CI_BOT,
    )
    assert [(row[3], row[4], row[5]) for row in both] == [
        ("eng-std", "allow", "Binding/ops-reads-all"),
        ("fin-std", "allow", "Binding/ops-reads-all"),
    ]


@pytest.mark.req("PK-ACC-046", "PK-ACC-001")
def test_no_record_for_the_local_principal() -> None:
    served = Serving(fixture.common())
    served.call("list", kind="Standard")
    served.call("get", kind="Standard", namespace="engineering", name="eng-std")
    assert not [
        record
        for record in served.log.records
        if record["event"].startswith("access.")
    ]
    assert served.request().decisions is None


@pytest.mark.req("PK-ACC-026")
def test_a_failing_audit_log_fails_the_request() -> None:
    """Baseline N-24: fail closed, no content."""
    shared = Shared(fixture.common())
    shared.audit.fail = True
    for step in (
        ("call", "list", {"kind": "Standard"}),
        (
            "call",
            "get",
            {"kind": "Standard", "namespace": "engineering", "name": "eng-std"},
        ),
        ("briefing",),
        ("resources_list", None),
        ("resource_read", "processkit://engineering/Standard/eng-std"),
    ):
        with pytest.raises(OSError):
            shared.run(ALICE, step)
    shared.audit.fail = False
    assert shared.call(ALICE, "list", kind="Standard").data["items"]


@pytest.mark.req("PK-ACC-053", "PK-OUT-008")
def test_the_audit_sink_ignores_the_level_and_raises_on_failure() -> None:
    stream = io.StringIO()
    audit = AuditSink(LockedSink(StreamSink(stream)))
    made = records.decision(
        time="2026-11-11T00:00:00.000000Z",
        correlation_id="c-9",
        redactor=Redactor(),
        principal=ALICE,
        verb="get",
        kind="Standard",
        namespace="engineering",
        name="eng-std",
        outcome="allow",
        binding=BINDING,
    )
    audit.write([made, made])
    lines = stream.getvalue().splitlines()
    assert len(lines) == 2
    RECORD.validate(json.loads(lines[0]))
    audit.write([])

    class Broken:
        def emit(self, record) -> None:
            raise ValueError("no space")

    with pytest.raises(OSError):
        AuditSink(Broken()).write([made])
    closed = LockedSink(ListLog())
    closed.close()
    with pytest.raises(OSError):
        AuditSink(closed).write([made])
    plain = ListLog()
    AuditSink(plain).write([made])
    assert plain.records == [made]


@pytest.mark.req("PK-ACC-027", "PK-ACC-042", "PK-ACC-053")
def test_record_shapes_validate() -> None:
    """Review F-06 (N-33)."""
    invoking = Principal("tester", (), "local")
    common = {
        "time": "2026-11-11T00:00:00.000000Z",
        "correlation_id": "c-1",
        "redactor": Redactor(),
    }
    attempt = records.impersonation(
        **common,
        principal=invoking,
        outcome="deny",
        user="alice",
        groups=["b", "a", "b"],
    )
    RECORD.validate(attempt)
    assert attempt["fields"] == {
        "principal": {"user": "tester", "groups": [], "authenticator": "local"},
        "verb": "impersonate",
        "outcome": "deny",
        "impersonated": {"user": "alice", "groups": ["a", "b"]},
    }
    decided = records.decision(
        **common,
        principal=Principal("alice", ("a", "b"), "local"),
        verb="list",
        kind="Standard",
        namespace="engineering",
        name=None,
        outcome="deny",
        binding="Binding/ignored",
        impersonator=invoking,
    )
    RECORD.validate(decided)
    assert decided["fields"]["binding"] is None
    assert decided["fields"]["name"] is None
    assert decided["fields"]["impersonator"]["user"] == "tester"


@pytest.mark.req("PK-ACC-016")
def test_no_record_contains_bearer_material() -> None:
    secret = "eyJhbGciOiJSUzI1NiJ9.c2VjcmV0.c2lnbmF0dXJl"
    made = records.decision(
        time="2026-11-11T00:00:00.000000Z",
        correlation_id="c-1",
        redactor=Redactor(),
        principal=Principal(f"Bearer {secret}", (), "oidc"),
        verb="get",
        kind="Standard",
        namespace="root",
        name="x",
        outcome="deny",
        binding=None,
    )
    assert secret not in json.dumps(made)


@pytest.mark.req("PK-ACC-053")
def test_the_batch_equals_one_record_per_row() -> None:
    """The records of a request are built in one pass; each equals
    the record built alone."""
    shared = Shared(fixture.common())
    rc = shared.request(CI_BOT)
    shared.session.resources_list(rc)
    batch = list(shared.audit.records)
    assert len(batch) > 5
    for record in batch:
        fields = record["fields"]
        alone = records.decision(
            time=record["time"],
            correlation_id=record["correlationId"],
            redactor=Redactor(),
            principal=CI_BOT,
            verb=fields["verb"],
            kind=fields["kind"],
            namespace=fields["namespace"],
            name=fields["name"],
            outcome=fields["outcome"],
            binding=fields["binding"],
            operation="resources/list",
        )
        assert record == alone
        RECORD.validate(record)
    assert {r["fields"]["outcome"] for r in batch} == {"allow", "deny"}
