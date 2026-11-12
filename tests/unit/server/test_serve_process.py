"""The shared server as a real process over TLS (WP5-12, WP5-14):
journeys of access-control@v1 and security@v1 reproduced with
synthetic identity infrastructure, and the negative matrix of
PK-TEST-006 as the plan review extends it. Everything is local:
127.0.0.1, a test CA, an in-process issuer."""

from __future__ import annotations

import json
import ssl
import threading
import time

import pytest

from fakes import identity
from fakes.context import services
from fakes.httpclient import Client, request, rpc, wait_until
from fakes.identity import DAY, NOW, name
from fakes.server import Caller

S = services()
B = "https://schemas.projectious.work/processkit/v1/"
ACCESS_REJECTION = S.schemas.validator(
    B + "access-control/access-rejection.schema.json"
)
HTTP_REJECTION = S.schemas.validator(B + "security/http-rejection.schema.json")
RECORD = S.schemas.validator(B + "access-control/access-log-record.schema.json")
LOG = S.schemas.validator(B + "cli/log-record.schema.json")
RPC_ERROR = S.schemas.validator(B + "mcp-context-serving/rpc-error.schema.json")
SECURITY_HEADERS = {
    "cache-control": "no-store",
    "x-content-type-options": "nosniff",
    "strict-transport-security": "max-age=31536000",
}
ENG = {"kind": "Standard", "namespace": "engineering", "name": "eng-std"}
SECRET = {**ENG, "name": "eng-secret"}
FIN = {"kind": "Standard", "namespace": "finance", "name": "fin-std"}
METADATA = "https://pk.test/.well-known/oauth-protected-resource/mcp"
ALL = ["eng-secret", "eng-std", "fin-std"]


def secure(reply) -> None:
    for header, value in SECURITY_HEADERS.items():
        assert reply.headers[header] == value
    assert not [h for h in reply.headers if h.startswith("access-control")]
    assert "mcp-session-id" not in reply.headers
    assert "server" not in reply.headers


def no_response(caller: Caller) -> bool:
    """Whether a request gets no HTTP response at all."""
    try:
        return caller.call("ping") is None
    except (ssl.SSLError, OSError):
        return True


@pytest.fixture(scope="module")
def revoked(world):
    return world.ca.client("revoked-bot", "ops")


@pytest.fixture(scope="module")
def main(world, revoked):
    """The common server configuration plus a revocation list and one
    allowed origin."""
    root = world.repository()
    crl = world.material.write("crl.pem", world.ca.revocation_list(revoked))
    values = world.values(
        "oidc",
        "x509",
        auth__x509__revocation_list=crl,
        transport__allowed_origins=["https://ui.example"],
    )
    values = {key.replace("_", "-"): v for key, v in values.items()}
    return world.serve(root, values, "--log-level", "debug")


@pytest.mark.req(
    "PK-PROD-011",
    "PK-ACC-012",
    "PK-ACC-021",
    "PK-ACC-023",
    "PK-ACC-024",
    "PK-ACC-031",
    "PK-ACC-052",
    "PK-ACC-055",
    "PK-MCP-002",
    "PK-PROD-004",
)
def test_journey_1_two_principals_and_journey_10_step_9(world, main) -> None:
    client = Client(main.port)
    client.send(request("GET", "/healthz"))
    health = client.read()
    assert health.status == 200 and health.body == b'{"state":"healthy"}'
    secure(health)
    client.send(request("GET", "/unknown"))
    unknown = client.read()
    assert unknown.status == 404 and unknown.code == "access.unknown-path"
    ACCESS_REJECTION.validate(unknown.json)
    a, b = world.alice(main), world.ci_bot(main)
    assert a.names("list", kind="Standard") == ["eng-std"]
    assert a.names("get_context") == ["eng-std"]
    assert b.names("list", kind="Standard") == ALL
    assert b.names("get_context") == ALL
    briefing = a.briefing()
    assert "eng-std" in briefing and "secret" not in briefing
    assert "fin-std" not in briefing
    assert all(item in b.briefing() for item in ALL)
    got = a.tool("get", **ENG)
    assert got["data"]["status"]["references"] == [
        {
            "pointer": "/spec/references/0/ref",
            "ref": "Standard/finance/fin-std",
            "resolved": False,
        }
    ]
    assert b.tool("get", **ENG)["data"]["status"]["references"][0]["resolved"]
    for key in (SECRET, FIN):
        denied = a.tool("get", **key)
        assert denied["data"] is None
        assert [d["code"] for d in denied["diagnostics"]] == [
            "mcp-context-serving.item-not-found"
        ]
        assert b.tool("get", **key)["data"]["metadata"]["name"] == key["name"]
    revision = a.tool("list", kind="Standard")["revision"]
    assert revision == b.tool("list", kind="Standard")["revision"]
    assert len(revision["commit"]) == 40 and revision["uncommitted"] is False
    # Forbidden and missing differ only in the requested name.
    missing = a.tool("get", **{**ENG, "name": "nope-nope"})
    forbidden = a.tool("get", **SECRET)
    assert json.dumps(forbidden).replace("eng-secret", "X") == json.dumps(
        missing
    ).replace("nope-nope", "X")
    finance = a.tool("list", kind="Standard", namespace="finance")
    nowhere = a.tool("list", kind="Standard", namespace="nowhere")
    finance["data"].pop("cacheKey")
    nowhere["data"].pop("cacheKey")
    assert finance == nowhere


@pytest.mark.req(
    "PK-ACC-012",
    "PK-ACC-013",
    "PK-ACC-016",
    "PK-ACC-036",
    "PK-ACC-055",
    "PK-TEST-006",
)
def test_journey_2_oidc_rejects_invalid_tokens(world, main) -> None:
    from cryptography.hazmat.primitives.asymmetric import rsa

    foreign = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    now = int(time.time())
    hs256 = identity.jwt.encode(
        identity.claims(issuer=world.issuer.url, now=now),
        "s" * 64,
        algorithm="HS256",
        headers={"kid": "rsa-1"},
    )
    good = world.token()
    head, body, _ = good.split(".")
    cases = [
        (None, "no-credential"),
        (world.token(exp=now - 120), "expired"),
        (world.token(nbf=now + 120), "not-yet-valid"),
        (world.token(audience="https://other.test/mcp"), "wrong-audience"),
        (world.token(iss="https://other-issuer.test"), "wrong-issuer"),
        (world.token(key=foreign), "bad-signature"),
        (hs256, "rejected-algorithm"),
        (world.token(sub=None), "missing-user"),
        (world.token(groups=5), "invalid-token"),
        # The extended matrix of the plan review (F-08).
        (f"{head}.{body}.", "bad-signature"),
        (world.token(algorithm="ES256", kid="rsa-1"), "rejected-algorithm"),
        (world.token(kid="unknown-key-id"), "bad-signature"),
        (world.token(headers={"crit": ["exp"]}), "invalid-token"),
        (world.token(exp=str(now + 300)), "invalid-token"),
        (world.token(exp=True), "invalid-token"),
        (world.token(exp=None), "invalid-token"),
        (
            world.token(headers={"jku": "https://evil.test"}, key=foreign),
            "bad-signature",
        ),
        ("not-a-jwt", "invalid-token"),
    ]
    before = len(main.records("access.unauthenticated"))
    bodies = set()
    for token, _reason in cases:
        reply = Caller(main.port, token=token).call(
            "tools/call", {"name": "list", "arguments": {"kind": "Standard"}}
        )
        assert reply.status == 401, _reason
        ACCESS_REJECTION.validate(reply.json)
        assert reply.code == "access.unauthenticated"
        secure(reply)
        challenge = reply.headers["www-authenticate"]
        expected = f'Bearer resource_metadata="{METADATA}"'
        if token is not None:
            expected += ', error="invalid_token"'
        assert challenge == expected
        bodies.add(reply.body)
        for word in ("eng-std", "Standard", "expired", "signature", "items"):
            assert word.encode() not in reply.body
    assert len(bodies) == 1
    records = main.records("access.unauthenticated")[before:]
    assert [r["fields"]["reason"] for r in records] == [r for _, r in cases]
    for record in records:
        LOG.validate(record)
        assert record["level"] == "warning"
        assert record["fields"]["status"] == 401
    # Two Authorization headers reject (review F-16).
    twice = Client(main.port)
    twice.send(
        b"POST /mcp HTTP/1.1\r\nHost: pk.test\r\nContent-Type: "
        b"application/json\r\nContent-Length: 2\r\nAuthorization: Bearer "
        + good.encode()
        + b"\r\nAuthorization: Bearer "
        + good.encode()
        + b"\r\n\r\n{}"
    )
    assert twice.read().status == 401
    # The metadata endpoint needs no credential.
    client = Client(main.port)
    client.send(request("GET", "/.well-known/oauth-protected-resource/mcp"))
    metadata = client.read()
    assert metadata.status == 200 and metadata.json == {
        "resource": "https://pk.test/mcp",
        "authorization_servers": [world.issuer.url],
        "bearer_methods_supported": ["header"],
    }
    secure(metadata)
    # A string ``groups`` claim is one group; the scheme is
    # case-insensitive; every listed algorithm is accepted.
    one = Caller(main.port, token=world.token(groups="engineering@example.com"))
    assert one.names("list", kind="Standard") == ["eng-std"]
    lower = Caller(main.port, headers={"Authorization": f"bearer {good}"})
    assert lower.names("list", kind="Standard") == ["eng-std"]
    for algorithm in ("PS256", "RS512", "ES256", "ES384"):
        caller = Caller(main.port, token=world.token(algorithm=algorithm))
        assert caller.names("list", kind="Standard") == ["eng-std"]
    # The issuer saw discovery and key requests only, without any
    # caller token (PK-ACC-016).
    seen = world.issuer.requests
    assert {path for path, _ in seen} <= {
        "/.well-known/openid-configuration",
        "/keys",
    }
    assert not any("authorization" in {k.lower() for k in h} for _, h in seen)


@pytest.mark.req("PK-ACC-012", "PK-ACC-014", "PK-ACC-038", "PK-TEST-006")
def test_journey_3_x509_rejects_certificates(world, main, revoked) -> None:
    other = identity.other_authority()
    cases = [
        (other.client("ci-bot", "ops"), "untrusted"),
        (
            world.ca.client(
                "old", not_before=NOW - 9 * DAY, not_after=NOW - DAY
            ),
            "expired",
        ),
        (
            world.ca.client(
                "new", not_before=NOW + DAY, not_after=NOW + 9 * DAY
            ),
            "not-yet-valid",
        ),
        (world.ca.client("web", usages=(identity.SERVER,)), "usage"),
        (world.ca.client("bare", usages=None), "usage"),
        (revoked, "revoked"),
    ]
    before = len(main.records("access.certificate-rejected"))
    for issued, _reason in cases:
        assert no_response(world.with_certificate(main, issued)), _reason
    assert wait_until(
        lambda: (
            len(main.records("access.certificate-rejected"))
            == before + len(cases)
        )
    )
    records = main.records("access.certificate-rejected")[before:]
    assert [r["fields"] for r in records] == [{"reason": r} for _, r in cases]
    for record in records:
        LOG.validate(record)
        assert record["level"] == "warning"
    double = world.ca.issue(name(("CN", "a"), ("CN", "b"), ("O", "ops")))
    reply = world.with_certificate(main, double).call("ping")
    assert reply.status == 401 and reply.code == "access.unauthenticated"
    assert main.records("access.unauthenticated")[-1]["fields"]["reason"] == (
        "missing-user"
    )
    valid = world.ci_bot(main, "ops", "release")
    assert valid.names("list", kind="Standard") == ALL
    decision = main.records("access.decision")[-1]
    assert decision["fields"]["principal"] == {
        "user": "ci-bot",
        "groups": ["ops", "release"],
        "authenticator": "x509",
    }
    # A valid certificate with an invalid token: the first accepting
    # authenticator in chain order (oidc) rejects, x509 accepts.
    both = world.with_certificate(
        main,
        world.ca.client("ci-bot", "ops"),
        headers={"Authorization": "Bearer junk"},
    )
    assert both.names("list", kind="Standard") == ALL


@pytest.mark.req(
    "PK-SEC-013",
    "PK-SEC-014",
    "PK-SEC-023",
    "PK-SEC-024",
    "PK-SEC-026",
    "PK-SEC-027",
)
def test_security_journey_6_origin_session_methods_url(world, main) -> None:
    a = world.alice(main)
    token = a.headers["Authorization"]
    body = rpc(
        "tools/call", {"name": "list", "arguments": {"kind": "Standard"}}
    )

    def send(headers=None, method="POST", target="/mcp", auth=True):
        given = dict(headers or {})
        if auth:
            given["Authorization"] = token
        client = Client(main.port)
        client.send(
            request(method, target, body if method == "POST" else None, given)
        )
        reply = client.read()
        secure(reply)
        return reply

    for origin in ("https://attacker.example", "null"):
        reply = send({"Origin": origin})
        assert reply.status == 403 and reply.code == "security.origin-rejected"
        HTTP_REJECTION.validate(reply.json)
        # Rejected before authentication: also without a credential.
        assert send({"Origin": origin}, auth=False).status == 403
    for headers in ({}, {"Origin": "https://UI.example:443"}):
        reply = send(headers)
        assert reply.status == 200 and "result" in reply.json
    b = world.ci_bot(main)
    for reply in (
        send({"Mcp-Session-Id": "abc"}),
        send({"Mcp-Session-Id": "abc"}, auth=False),
        send({"MCP-SESSION-ID": "abc"}),
        b.post(body, {"Mcp-Session-Id": "abc"}),
    ):
        assert reply.status == 404 and reply.code == "security.session-rejected"
        HTTP_REJECTION.validate(reply.json)
    for method in ("GET", "OPTIONS", "PUT", "DELETE", "PATCH"):
        reply = send(method=method)
        assert reply.status == 405, method
        assert reply.code == "security.method-not-allowed"
        assert reply.headers["allow"] == "POST"
    assert send(method="POST", target="/healthz").headers["allow"] == "GET"
    secret = token.split(" ")[1]
    reply = send(target=f"/mcp?access_token={secret}", auth=False)
    assert reply.status == 400 and reply.code == "security.credential-in-url"
    assert secret not in main.stderr()
    # The order of the checks: the earlier check decides.
    both = send(
        {"Origin": "null", "Mcp-Session-Id": "x"}, target="/mcp?access_token=x"
    )
    assert both.code == "security.origin-rejected"
    assert send(
        {"Mcp-Session-Id": "x"}, target="/nope?access_token=x"
    ).code == ("security.credential-in-url")
    assert send({"Mcp-Session-Id": "x"}, target="/nope").code == (
        "security.session-rejected"
    )
    assert send(target="/nope", auth=False).code == "access.unknown-path"
    assert send(method="GET", auth=False).code == "security.method-not-allowed"
    for code in (
        "security.origin-rejected",
        "security.session-rejected",
        "security.method-not-allowed",
        "security.credential-in-url",
    ):
        record = main.records(code)[-1]
        LOG.validate(record)
        assert record["level"] == "warning"
        assert record["fields"]["status"] in (400, 403, 404, 405)
    origin_record = main.records("security.origin-rejected")[0]
    assert origin_record["fields"]["origin"] == "https://attacker.example"


@pytest.mark.req("PK-SEC-014", "PK-MCP-040", "PK-MCP-081", "PK-ACC-045")
def test_stateless_protocol_over_http(world, main) -> None:
    """Baseline N-11 to N-13; review F-03."""
    a = world.alice(main)
    # No initialize is needed, and it returns the briefing.
    assert a.call("ping").json["result"] == {}
    assert a.call("tools/list").status == 200
    # A notification has no effect and no body.
    for method in ("notifications/cancelled", "notifications/initialized"):
        reply = a.post(rpc(method, {"requestId": 1}, None))
        assert reply.status == 202 and reply.body == b""
        secure(reply)
    for body, code in (
        (b"[" + rpc("ping") + b"]", -32600),
        (b"[]", -32600),
        (b"{", -32700),
        (b"", -32700),
        (b'{"jsonrpc":"2.0","id":1}', -32600),
    ):
        reply = a.post(body)
        assert reply.status == 400, body
        RPC_ERROR.validate(reply.json)
        assert reply.json["error"]["code"] == code
    for method in ("completion/complete", "logging/setLevel", "nope"):
        reply = a.call(method, {})
        assert reply.status == 200 and reply.json["error"]["code"] == -32601
    unknown = a.call("tools/call", {"name": "nope"})
    assert unknown.status == 200 and unknown.json["error"]["code"] == -32602
    assert unknown.json["error"]["data"]["code"] == (
        "mcp-context-serving.unknown-tool"
    )
    wrong = a.post(rpc("ping"), {"Content-Type": "text/plain"})
    assert wrong.status == 415
    RPC_ERROR.validate(wrong.json)
    assert (
        a.post(
            rpc("ping"), {"Content-Type": "application/json; charset=utf-8"}
        ).status
        == 200
    )
    version = a.post(rpc("ping"), {"MCP-Protocol-Version": "1999-01-01"})
    assert version.status == 400
    for value in ("2025-06-18", "2025-11-25"):
        assert (
            a.post(rpc("ping"), {"MCP-Protocol-Version": value}).status == 200
        )
    listed = a.call("resources/list").json["result"]["resources"]
    assert [row["uri"] for row in listed] == [
        "processkit:health",
        "processkit://engineering/Standard/eng-std",
    ]
    read = a.call("resources/read", {"uri": "processkit:health"})
    assert json.loads(read.json["result"]["contents"][0]["text"])["state"] == (
        "healthy"
    )
    forbidden = a.call(
        "resources/read", {"uri": "processkit://finance/Standard/fin-std"}
    )
    missing = a.call(
        "resources/read", {"uri": "processkit://finance/Standard/nope-nope"}
    )
    assert json.dumps(forbidden.json["error"]).replace("fin-std", "X") == (
        json.dumps(missing.json["error"]).replace("nope-nope", "X")
    )
    # Discovery responses carry no credential value (PK-SEC-015).
    token = a.headers["Authorization"].split(" ")[1]
    for method in (
        "initialize",
        "tools/list",
        "resources/list",
        "prompts/list",
    ):
        text = a.call(method, {}).body.decode()
        assert token not in text and "PRIVATE KEY" not in text


@pytest.mark.req("PK-MCP-041", "PK-SEC-014")
def test_concurrent_principals_never_share_results(world, main) -> None:
    """sec/J6 step 6, mcp/J11 step 2; review F-03: a cancellation
    with another caller's request id has no effect."""
    a, b = world.alice(main), world.ci_bot(main)
    failures: list[str] = []
    stop = threading.Event()

    def run(caller: Caller, expected: list[str], diagnostic: str) -> None:
        for _ in range(12):
            if stop.is_set():
                return
            body = rpc(
                "tools/call",
                {"name": "list", "arguments": {"kind": "Standard"}},
                7,
            )
            reply = caller.post(body)
            names = [
                row["ref"]["name"]
                for row in reply.json["result"]["structuredContent"]["data"][
                    "items"
                ]
            ]
            if names != expected or reply.json["id"] != 7:
                failures.append(f"{expected}: {names}")
            denied = caller.post(
                rpc(
                    "tools/call",
                    {
                        "name": "get",
                        "arguments": {"kind": "Standard", "name": diagnostic},
                    },
                    7,
                )
            )
            if diagnostic not in denied.body.decode():
                failures.append("diagnostic")
            other = "of-b" if diagnostic == "of-a" else "of-a"
            if other in denied.body.decode():
                failures.append("foreign diagnostic")
            caller.post(rpc("notifications/cancelled", {"requestId": 7}, None))

    threads = [
        threading.Thread(target=run, args=(a, ["eng-std"], "of-a")),
        threading.Thread(target=run, args=(b, ALL, "of-b")),
        threading.Thread(target=run, args=(a, ["eng-std"], "of-a")),
        threading.Thread(target=run, args=(b, ALL, "of-b")),
    ]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(60)
    stop.set()
    assert failures == []


@pytest.mark.req(
    "PK-ACC-016", "PK-SEC-015", "PK-SEC-027", "PK-ACC-010", "PK-SEC-005"
)
def test_journey_12_credentials_stay_private(world, main) -> None:
    """A debug-level run of everything above: no token, certificate,
    or key bytes in any output; nothing stored in the working copy."""
    token = world.token()
    assert Caller(main.port, token=token).names("list", kind="Standard")
    output = main.stderr()
    assert token not in output
    for part in token.split("."):
        assert part not in output
    for marker in ("eyJ", "BEGIN", "PRIVATE", "Authorization", "authorization"):
        assert marker not in output, marker
    der = world.ca.client("ci-bot").der.hex()
    assert der[:40] not in output
    assert "access_token" not in output
    # No header and no body is logged at debug level (review F-23).
    assert "tools/call" not in output and "Bearer" not in output
    files = {
        path.relative_to(main.root).as_posix()
        for path in main.root.rglob("*")
        if path.is_file() and ".git/" not in path.as_posix()
    }
    assert not [f for f in files if f.startswith(".processkit")]
    assert "processkit.toml" in files
    argv = " ".join(main.command)
    assert token not in argv and "PRIVATE" not in argv


@pytest.mark.req("PK-ACC-031", "PK-MCP-002")
def test_zz_sigterm_ends_the_server_cleanly(world, main) -> None:
    """Baseline N-30: exit code 0, nothing on standard output, no
    listener afterwards."""
    a = world.alice(main)
    idle = a.connect()
    idle.send(request("GET", "/healthz"))
    assert idle.read().status == 200
    started = time.monotonic()
    code = main.stop()
    assert code == 0 and main.stdout == b""
    assert time.monotonic() - started < 10
    assert not main.listening()
    events = [record["event"] for record in main.records()]
    assert events.count("access.server-started") == 1
    assert events[-1] == "access.server-stopped"
    assert "Traceback" not in main.stderr()
    for record in main.records():
        LOG.validate(record)
