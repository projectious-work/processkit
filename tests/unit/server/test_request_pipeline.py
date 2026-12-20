"""The request pipeline over fakes (WP5-12; invariant I-39; baseline
E-02, N-12, N-14; review F-02, F-14; PK-MCP-040, -071, -081;
PK-ACC-043)."""

from __future__ import annotations

import json

import pytest

from fakes import FakeClock, FakeTimer, ListLog
from fakes import access as fixture
from fakes.access import ALICE, CI_BOT, Shared
from fakes.context import services
from fakes.httpclient import rpc
from processkit.core.kernel.redaction import Redactor
from processkit.mcp.endpoint import McpEndpoint
from processkit.server.auth.chain import Accepted, Rejected
from processkit.server.auth.principal import PeerFacts
from processkit.server.events import ServerLog
from processkit.server.http11 import BodyFailure, RequestHead
from processkit.server.limits import Limiter
from processkit.server.pipeline import Pipeline
from processkit.server.serve import MESSAGE_CODES
from processkit.server.settings import ServerSettings

S = services()
LIST = rpc("tools/call", {"name": "list", "arguments": {"kind": "Standard"}})
PRINCIPALS = {"Bearer a": ALICE, "Bearer b": CI_BOT}


class Runner:
    """Runs the work in the caller's thread; ``late`` reports a
    time-out instead of the result."""

    def __init__(self) -> None:
        self.late = False
        self.runs = 0

    def run(self, work, deadline, done):
        self.runs += 1
        try:
            result = work()
        finally:
            done()
        return (False, None) if self.late else (True, result)


class Harness:
    def __init__(self, **values) -> None:
        self.settings = ServerSettings(
            authenticators=("oidc",),
            oidc_issuer="https://id.test",
            oidc_audience="https://pk.test/mcp",
            **values,
        )
        self.shared = Shared(fixture.common())
        self.clock = FakeClock()
        self.shared.session._clock = self.clock
        self.timer = FakeTimer(100.0)
        self.records = ListLog()
        self.runner = Runner()
        self.auth_calls: list[float] = []
        endpoint = McpEndpoint(
            session=self.shared.session,
            release=S.release,
            data=S.data,
            catalog=S.catalog,
            limits=self.shared.base.settings.limits,
            max_request_bytes=self.settings.max_request_bytes,
            lifecycle=False,
        )
        self.shared.serving.backend.use_schemas(
            {
                name: endpoint.manifest.input_schema(name)
                for name in self.shared.serving.backend.tools
            }
        )
        self.limiter = Limiter(
            self.timer,
            principal_rate=self.settings.principal_rate,
            principal_concurrent=self.settings.principal_concurrent,
            server_rate=self.settings.server_rate,
            server_concurrent=self.settings.max_concurrent,
        )
        self.pipeline = Pipeline(
            settings=self.settings,
            endpoint=endpoint,
            health=self.shared.session,
            authenticators=[self.authenticate],
            limiter=self.limiter,
            runner=self.runner,
            clock=self.clock,
            log=ServerLog(self.records, self.clock, Redactor(), "debug"),
            messages={c: S.catalog.make(c).message for c in MESSAGE_CODES},
            versions=S.release["mcpProtocolVersions"],
        )
        self.body_reads = 0

    def authenticate(self, facts, request_time):
        self.auth_calls.append(request_time)
        lines = facts.values("authorization")
        if not lines:
            return None
        found = PRINCIPALS.get(lines[0])
        return Accepted(found) if found else Rejected("bad-signature")

    def request(
        self,
        body=LIST,
        *,
        method="POST",
        target="/mcp",
        token="Bearer a",
        headers=(),
        peer=None,
        declared=None,
    ):
        given = [("host", "pk.test"), *headers]
        if token:
            given.append(("authorization", token))
        if method == "POST" and not any(k == "content-type" for k, _ in given):
            given.append(("content-type", "application/json"))
        if isinstance(body, bytes):
            length = len(body) if declared is None else declared
            given.append(("content-length", str(length)))
        head = RequestHead(method, target, tuple(given), self.timer.now)

        def read_body(limit, deadline):
            self.body_reads += 1
            self.limits_seen = (limit, deadline)
            if isinstance(body, bytes) and len(body) > limit:
                return BodyFailure.TOO_LARGE
            return body

        return self.pipeline.handle(head, peer, read_body)

    def events(self) -> list[str]:
        return [record["event"] for record in self.records.records]


def code_of(response) -> str | None:
    try:
        return json.loads(response.body)["error"]["data"]["code"]
    except (ValueError, KeyError):
        return None


@pytest.mark.req(
    "PK-SEC-023", "PK-SEC-024", "PK-SEC-027", "PK-ACC-055", "PK-MCP-071"
)
def test_the_fixed_order_of_the_checks() -> None:
    """Invariant I-39: requests that violate two checks at once get
    the earlier one; no body byte is read before the limits."""
    h = Harness(principal_rate=1, max_request_bytes=300)
    origin = ("origin", "https://evil.example")
    session = ("mcp-session-id", "abc")
    steps = [
        (
            dict(
                headers=(origin, session),
                target="/x?access_token=1",
                token=None,
            ),
            403,
            "security.origin-rejected",
        ),
        (
            dict(headers=(session,), target="/x?access_token=1", token=None),
            400,
            "security.credential-in-url",
        ),
        (
            dict(headers=(session,), target="/x", token=None),
            404,
            "security.session-rejected",
        ),
        (dict(target="/x", token=None), 404, "access.unknown-path"),
        (dict(method="GET", token=None), 405, "security.method-not-allowed"),
        (
            dict(method="OPTIONS", target="/x", token=None),
            405,
            "security.method-not-allowed",
        ),
        (dict(token=None, body=b"x" * 500), 401, "access.unauthenticated"),
        (
            dict(token="Bearer forged", body=b"x" * 500),
            401,
            "access.unauthenticated",
        ),
    ]
    for arguments, status, code in steps:
        response = h.request(**arguments)
        assert (response.status, code_of(response)) == (status, code)
        assert response.close is True
    assert h.body_reads == 0 and h.runner.runs == 0
    # Authentication ran only for the last two.
    assert len(h.auth_calls) == 2
    assert h.request().status == 200
    # Over the principal limit and too large at once: the limit.
    over = h.request(body=b"x" * 500)
    assert (over.status, code_of(over)) == (429, "access.principal-limit")
    assert over.header("Retry-After") == "60"
    b_large = h.request(token="Bearer b", body=b"x" * 500)
    assert (b_large.status, code_of(b_large)) == (
        413,
        "mcp-context-serving.request-too-large",
    )
    wrong_type = h.request(
        token="Bearer b", headers=(("content-type", "text/plain"),)
    )
    assert wrong_type.status == 415
    version = h.request(
        token="Bearer b", headers=(("mcp-protocol-version", "1"),)
    )
    assert version.status == 400
    assert h.body_reads == 1
    # None of the three was counted: B still has its one request.
    assert h.request(token="Bearer b").status == 200
    assert h.request(token="Bearer b").status == 429
    for response in (over, b_large, wrong_type, version):
        for name in ("Cache-Control", "X-Content-Type-Options"):
            assert response.header(name)
    assert h.events().count("access.principal-limit") == 2


@pytest.mark.req("PK-ACC-043", "PK-MCP-080")
def test_one_clock_reading_per_request() -> None:
    h = Harness()
    for arguments in (
        {},
        {"token": None},
        {"method": "GET", "target": "/healthz", "token": None},
        {"target": "/nope"},
        {"body": b"{"},
    ):
        before = h.clock.reads
        h.request(**arguments)
        assert h.clock.reads - before == 1, arguments
    # The reading reaches authentication and the access policy.
    h.clock.time = 1234.5
    h.request()
    assert h.auth_calls[-1] == 1234.5
    # Binding validity follows that reading: after ``until`` the
    # group grant of A is gone.
    h.clock.time = 4102444800.0 + 1  # past 2099-12-31T23:59:59Z
    late = h.request()
    names = json.loads(late.body)["result"]["structuredContent"]["data"][
        "items"
    ]
    assert names == []


@pytest.mark.req("PK-ACC-052", "PK-ACC-033", "PK-ACC-055")
def test_unauthenticated_endpoints() -> None:
    h = Harness()
    health = h.request(method="GET", target="/healthz?x=1", token=None)
    assert (health.status, health.body) == (200, b'{"state":"healthy"}')
    metadata = h.request(
        method="GET",
        target="/.well-known/oauth-protected-resource/mcp",
        token=None,
    )
    assert json.loads(metadata.body)["resource"] == "https://pk.test/mcp"
    assert h.auth_calls == [] and h.limiter.active == 0
    for token in (None, "Bearer forged"):
        denied = h.request(token=token)
        value = denied.header("WWW-Authenticate")
        assert value.startswith('Bearer resource_metadata="https://pk.test/')
        assert value.endswith('error="invalid_token"') is (token is not None)
    reasons = [
        record["fields"]["reason"]
        for record in h.records.records
        if record["event"] == "access.unauthenticated"
    ]
    assert reasons == ["no-credential", "bad-signature"]


@pytest.mark.req("PK-MCP-040", "PK-MCP-081", "PK-ACC-051")
def test_statuses_and_counters_on_every_exit_path() -> None:
    """Baseline N-12; review F-14: a request rejected with a 4xx
    before the endpoint runs leaves the windows."""
    h = Harness(principal_rate=3, max_request_bytes=200)

    def left() -> int:
        """Requests A may still send in this window."""
        count = 0
        while not hasattr(
            h.limiter.admit(("oidc", "alice"), count=False), "code"
        ):
            ticket = h.limiter.admit(("oidc", "alice"))
            h.limiter.release(ticket)
            count += 1
        return count

    cases = [
        (b"{", 400, True),
        (b"[]", 400, True),
        (b"[" + LIST + b"]", 400, True),
        (b'{"jsonrpc":"2.0","id":1}', 400, True),
        (BodyFailure.MALFORMED, 400, True),
        (BodyFailure.TOO_LARGE, 413, True),
        (rpc("nope"), 200, False),
        (rpc("tools/call", {"name": "nope"}), 200, False),
        (rpc("notifications/cancelled", {"requestId": 1}, None), 202, False),
        (b'{"jsonrpc":"2.0","id":1,"result":{}}', 202, False),
        (BodyFailure.TIMEOUT, 200, False),
        (LIST, 200, False),
    ]
    for body, status, refunded in cases:
        fresh = Harness(principal_rate=3, max_request_bytes=200)
        response = fresh.request(body=body)
        assert response.status == status, body
        assert fresh.limiter.active == 0, body
        h = fresh
        assert left() == (3 if refunded else 2), body
    timeout = Harness().request(body=BodyFailure.TIMEOUT)
    document = json.loads(timeout.body)
    assert document["id"] is None and document["error"]["code"] == -32001
    assert timeout.close is True


@pytest.mark.req("PK-MCP-040", "PK-MCP-041")
def test_a_request_past_its_deadline() -> None:
    h = Harness(request_timeout=7)
    h.request()
    assert h.limits_seen == (h.settings.max_request_bytes, 107.0)
    h.runner.late = True
    late = h.request()
    document = json.loads(late.body)
    assert late.status == 200 and document["error"]["code"] == -32001
    assert document["id"] == 1
    assert document["error"]["data"]["code"] == (
        "mcp-context-serving.request-timeout"
    )
    assert h.limiter.active == 0
    # The decisions made before the time-out were written (F-19).
    assert h.shared.audit.records


@pytest.mark.req("PK-MCP-040", "PK-MCP-071")
def test_the_server_concurrency_limit_is_503() -> None:
    h = Harness(max_concurrent=1)
    held = h.limiter.admit(("x509", "ci-bot"))
    busy = h.request()
    assert busy.status == 503 and busy.header("Retry-After") == "1"
    document = json.loads(busy.body)
    assert document["error"]["code"] == -32000
    assert code_of(busy) == "mcp-context-serving.concurrency-limit"
    h.limiter.release(held)
    assert h.request().status == 200


@pytest.mark.req("PK-ACC-014", "PK-ACC-038", "PK-ACC-043")
def test_an_expired_connection_certificate_closes_without_a_response() -> None:
    """Review F-02: validity is checked per request, on keep-alive
    connections and on proxy connections alike."""
    h = Harness()
    now = h.clock.time
    valid = PeerFacts(("ci-bot",), ("ops",), True, False, now - 10, now + 10)
    assert h.request(peer=valid).status == 200
    h.clock.time = now + 11
    assert h.request(peer=valid) is None
    assert h.request(peer=valid, method="GET", target="/healthz") is None
    proxy = PeerFacts(("proxy-p",), (), False, True, now + 100, now + 200)
    assert h.request(peer=proxy) is None
    reasons = [
        record["fields"]["reason"]
        for record in h.records.records
        if record["event"] == "access.certificate-rejected"
    ]
    assert reasons == ["expired", "expired", "not-yet-valid"]
    assert h.body_reads == 1 and len(h.auth_calls) == 1


@pytest.mark.req("PK-ACC-026", "PK-MCP-041")
def test_defects_fail_closed() -> None:
    h = Harness()
    h.shared.audit.fail = True
    failed = h.request()
    assert failed.status == 500
    assert json.loads(failed.body)["error"]["code"] == -32603
    assert b"eng-std" not in failed.body
    assert h.limiter.active == 0

    def broken(facts, time):
        raise RuntimeError("secret")

    h.pipeline._authenticators = (broken,)
    assert h.request().status == 401
    h.pipeline._health = None
    crashed = h.request(method="GET", target="/healthz", token=None)
    assert crashed.status == 500 and b"secret" not in crashed.body
    assert "secret" not in json.dumps(h.records.records)


@pytest.mark.req("PK-ACC-016", "PK-SEC-027")
def test_no_record_holds_a_header_or_a_body() -> None:
    h = Harness()
    h.request(token="Bearer s3cr3t-token-value", body=rpc("ping"))
    h.request(headers=(("origin", "https://evil.example/" + "a" * 600),))
    h.request(target="/mcp?access_token=s3cr3t-token-value")
    text = json.dumps(h.records.records)
    assert "s3cr3t" not in text and "ping" not in text
    origin = [
        record["fields"]["origin"]
        for record in h.records.records
        if record["event"] == "security.origin-rejected"
    ]
    assert len(origin[0]) == 256


@pytest.mark.req("PK-MCP-088", "PK-MCP-089", "PK-ACC-052")
def test_healthz_reads_the_state_on_every_request() -> None:
    """``GET /healthz`` has no time-based memo: a change is reported
    by the next request, also at the same instant (integration
    finding on DR-08)."""
    from fakes import repos

    h = Harness()

    def health() -> bytes:
        return h.request(method="GET", target="/healthz", token=None).body

    assert health() == b'{"state":"healthy"}'
    broken = fixture.standard(
        "broken-ref",
        "engineering",
        "internal",
        references=[{"ref": "Standard/engineering/nope", "title": "X"}],
    )
    repos.add(h.shared.fs, broken)
    h.shared.serving.git.commit = "b" * 40
    assert health() == b'{"state":"degraded"}'
    listed = h.request(body=rpc("resources/read", {"uri": "processkit:health"}))
    text = json.loads(listed.body)["result"]["contents"][0]["text"]
    assert json.loads(text)["state"] == "degraded"
    assert h.auth_calls and h.limiter.active == 0


@pytest.mark.req("PK-ACC-036", "PK-ACC-055")
def test_x_02_the_cause_of_a_rejection_is_logged_only() -> None:
    """Verification round 3, X-02: a credential above the group bound
    gets the response of every rejection; the record has the reason
    ``invalid-token`` and the cause ``too-many-groups``."""
    h = Harness()
    plain = h.request(token="Bearer forged")
    h.pipeline._authenticators = (
        lambda facts, time: Rejected("invalid-token", "too-many-groups"),
    )
    bounded = h.request()
    assert (bounded.status, bounded.body) == (plain.status, plain.body)
    assert bounded.header("WWW-Authenticate") == plain.header(
        "WWW-Authenticate"
    )
    fields = [
        record["fields"]
        for record in h.records.records
        if record["event"] == "access.unauthenticated"
    ]
    assert fields == [
        {"status": 401, "reason": "bad-signature"},
        {"status": 401, "reason": "invalid-token", "cause": "too-many-groups"},
    ]
