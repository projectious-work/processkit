"""security@v1 journeys 6 and 9: hardening of the shared server's HTTP
transport (Origin, sessions, methods, credentials in URLs, response
headers, transport limits) and caller isolation."""

from __future__ import annotations

import http.client
import re
import threading
import time

import helpers_access as ha
import helpers_mcp as hm
import helpers_part1 as h1
import pytest

ORIGIN = "security.origin-rejected"
SESSION = "security.session-rejected"
METHOD = "security.method-not-allowed"
IN_URL = "security.credential-in-url"
TOO_LARGE = "security.header-too-large"
CONNECTIONS = "security.connection-limit"
HEADER_TIMEOUT = "security.header-timeout"
LIST = {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
        "params": {"name": "list", "arguments": {"kind": "Standard"}}}
NAMES = ("eng-std", "eng-secret", "fin-std")


def transport(pki, issuer, **keys) -> dict:
    doc = ha.base_config(pki, issuer, authenticators=("oidc",))
    doc["transport"] = keys
    return doc


@pytest.fixture
def ui(cli, fx, pki, issuer):
    """Journey 6: one allowed origin."""
    doc = transport(pki, issuer, **{
        "allowed-origins": ["https://ui.example"]})
    with ha.serve(cli, fx.repo, doc) as found:
        yield found


def olga(server, issuer, **kwargs) -> ha.Mcp:
    """Principal B of journey 6: a token in the group ``ops``."""
    return ha.oidc(server, issuer, "olga", "ops", **kwargs)


def rejected(server, mark: int, reply, status: int, code: str) -> None:
    """A transport rejection: body, headers, no content, one record."""
    ha.rejection(reply, status, code)
    ha.absent(reply.text, *NAMES)
    records = server.wait_records(mark, code)
    assert len(records) == 1, records
    ha.log_record(records[0], "warning")
    assert records[0]["fields"]["status"] == status, records[0]
    assert not server.since(mark, "access.decision")


@pytest.mark.req("PK-SEC-013", "PK-SEC-023", "PK-SEC-026", "security/J6")
@pytest.mark.parametrize("origin", [
    "https://attacker.example", "null", "http://ui.example",
    "https://ui.example:8443", "https://ui.example.attacker.example"])
@pytest.mark.parametrize("credentials", [True, False],
                         ids=["with-token", "without-token"])
def test_unlisted_origin_is_rejected_before_authentication(
        ui, issuer, origin, credentials):
    client = ha.alice(ui, issuer) if credentials else ha.Mcp(ui)
    mark = ui.mark()
    reply = client.post(LIST, headers=[("Origin", origin)])
    rejected(ui, mark, reply, 403, ORIGIN)


@pytest.mark.req("PK-SEC-023", "PK-SEC-026")
def test_origin_is_checked_before_the_body_is_read(ui, issuer):
    """The rejection arrives although the announced body never does."""
    token = issuer.token("alice", [ha.ENG_GROUP])
    sock = ha.raw_tls(ui)
    try:
        sock.sendall((
            "POST /mcp HTTP/1.1\r\nHost: pk.test\r\n"
            "Origin: https://attacker.example\r\n"
            f"Authorization: Bearer {token}\r\n"
            "Content-Type: application/json\r\n"
            "Content-Length: 100000\r\n\r\n").encode("ascii"))
        sock.settimeout(10)
        data = b""
        while b"\r\n\r\n" not in data:
            chunk = sock.recv(65536)
            assert chunk, "closed without a response"
            data += chunk
    finally:
        sock.close()
    assert re.match(rb"HTTP/1\.[01] 403 ", data), data[:200]
    health = ha.exchange(ui, "GET", "/healthz",
                         headers=[("Origin", "https://attacker.example")])
    ha.rejection(health, 403, ORIGIN)


@pytest.mark.req("PK-SEC-013", "PK-SEC-023", "PK-SEC-024", "PK-SEC-026",
                 "security/J6")
@pytest.mark.parametrize("origin", [
    None, "https://ui.example", "https://UI.example:443",
    "HTTPS://ui.EXAMPLE"])
def test_request_without_origin_or_with_a_listed_origin_is_served(
        ui, issuer, origin):
    headers = [] if origin is None else [("Origin", origin)]
    reply = ha.alice(ui, issuer).post(LIST, headers=headers)
    assert reply.status == 200, reply.text[:300]
    data = ha.decode_rpc(reply, 1)["result"]["structuredContent"]["data"]
    assert hm.names(data["items"]) == ["eng-std"]
    ha.check_headers(reply)
    assert reply.header("Mcp-Session-Id") is None


@pytest.mark.req("PK-SEC-023")
def test_default_is_no_allowed_origin(server, issuer):
    client = ha.alice(server, issuer)
    reply = client.post(LIST, headers=[("Origin", "https://ui.example")])
    ha.rejection(reply, 403, ORIGIN)
    assert client.listed() == ["eng-std"]


@pytest.mark.req("PK-SEC-014", "PK-SEC-024", "PK-SEC-026", "security/J6")
@pytest.mark.parametrize("who", ["a", "nobody", "b"])
def test_session_identifier_is_rejected_and_never_identity(
        ui, issuer, who):
    client = {"a": ha.alice, "b": olga}.get(
        who, lambda server, _issuer: ha.Mcp(server))(ui, issuer)
    mark = ui.mark()
    reply = client.post(LIST, headers=[("Mcp-Session-Id", "abc")])
    rejected(ui, mark, reply, 404, SESSION)


@pytest.mark.req("PK-SEC-024", "PK-SEC-014")
def test_no_response_issues_a_session_identifier(ui, issuer):
    a = ha.alice(ui, issuer)
    replies = [
        a.post(a.message("initialize", {
            "protocolVersion": a.version, "capabilities": {},
            "clientInfo": {"name": "acceptance-client", "version": "0"}})),
        a.post(LIST),
        ha.Mcp(ui).post(LIST),
        ha.exchange(ui, "GET", "/healthz"),
    ]
    assert [r.status for r in replies] == [200, 200, 401, 200]
    for reply in replies:
        assert reply.header("Mcp-Session-Id") is None
        ha.check_headers(reply)


@pytest.mark.req("PK-SEC-024", "PK-SEC-026", "security/J6")
@pytest.mark.parametrize("method", ["GET", "OPTIONS", "PUT", "PATCH",
                                    "DELETE"])
@pytest.mark.parametrize("credentials", [True, False],
                         ids=["with-token", "without-token"])
def test_mcp_endpoint_accepts_post_only(ui, issuer, method, credentials):
    headers = []
    if credentials:
        token = issuer.token("alice", [ha.ENG_GROUP])
        headers.append(("Authorization", f"Bearer {token}"))
    mark = ui.mark()
    reply = ha.exchange(ui, method, "/mcp", headers=headers)
    rejected(ui, mark, reply, 405, METHOD)
    assert reply.all("Allow") == ["POST"]


@pytest.mark.req("PK-SEC-024", "PK-SEC-026", "PK-ACC-052")
@pytest.mark.parametrize("target", ["/healthz", ha.METADATA_PATH])
@pytest.mark.parametrize("method", ["POST", "PUT", "DELETE", "OPTIONS"])
def test_unauthenticated_endpoints_accept_get_only(ui, target, method):
    body = b"{}" if method in ("POST", "PUT") else None
    reply = ha.exchange(ui, method, target, body=body)
    ha.rejection(reply, 405, METHOD)
    assert reply.all("Allow") == ["GET"]


@pytest.mark.req("PK-SEC-027", "PK-SEC-026", "PK-ACC-016", "security/J6")
@pytest.mark.parametrize("also_header", [False, True],
                         ids=["url-only", "url-and-header"])
def test_bearer_credential_in_the_url_is_rejected(ui, issuer,
                                                  also_header):
    token = issuer.token("alice", [ha.ENG_GROUP])
    client = ha.Mcp(ui, token=token if also_header else None)
    mark = ui.mark()
    reply = client.post(LIST, target=f"/mcp?access_token={token}")
    rejected(ui, mark, reply, 400, IN_URL)
    ha.absent(ui.stderr, token, token.split(".")[2],
              token.split(".")[1], "access_token=")


@pytest.mark.req("PK-SEC-023", "PK-SEC-024", "PK-SEC-027", "PK-ACC-055")
def test_the_first_failing_check_decides(ui, issuer):
    """security@v1 check_order: Origin, credential in URL, session
    header, method, then authentication."""
    token = issuer.token("alice", [ha.ENG_GROUP])
    bad_origin = ("Origin", "https://attacker.example")
    session = ("Mcp-Session-Id", "abc")
    url = f"/mcp?access_token={token}"
    cases = [
        ("POST", url, [bad_origin, session], 403, ORIGIN),
        ("GET", url, [session], 400, IN_URL),
        ("GET", "/mcp", [session], 404, SESSION),
        ("GET", "/mcp", [], 405, METHOD),
        ("POST", "/mcp", [], 401, ha.UNAUTHENTICATED),
    ]
    for method, target, headers, status, code in cases:
        body = b"{}" if method == "POST" else None
        reply = ha.exchange(ui, method, target, headers=headers,
                            body=body)
        ha.rejection(reply, status, code)


@pytest.mark.req("PK-SEC-026")
def test_every_response_carries_the_security_headers(ui, issuer):
    a = ha.alice(ui, issuer)
    replies = [
        a.post(LIST),
        a.post(a.message("tools/call", {"name": "no_such_tool",
                                        "arguments": {}})),
        ha.Mcp(ui).post(LIST),
        ha.exchange(ui, "GET", "/healthz"),
        ha.exchange(ui, "GET", ha.METADATA_PATH),
        ha.exchange(ui, "GET", "/unknown"),
        ha.exchange(ui, "OPTIONS", "/mcp", headers=[
            ("Origin", "https://ui.example"),
            ("Access-Control-Request-Method", "POST")]),
    ]
    assert [r.status for r in replies] == [200, 200, 401, 200, 200, 404,
                                           405]
    for reply in replies:
        ha.check_headers(reply)
        # never_sent: server version details
        assert not re.search(r"\d", reply.header("Server") or ""), \
            reply.header("Server")


@pytest.mark.req("PK-SEC-023", "PK-SEC-020", "security/J6")
@pytest.mark.parametrize("value", [
    "*", "null", "https://ui.example/", "https://ui.example/app",
    "https://user@ui.example", "https://ui.example?x=1", "ui.example",
    "ftp://ui.example"])
def test_invalid_allowed_origin_is_refused_at_start(cli, fx, pki, issuer,
                                                    value):
    doc = transport(pki, issuer, **{
        "allowed-origins": ["https://ui.example", value]})
    ha.refused(cli, fx.repo, doc).has("cli.config-invalid-value", 1)


@pytest.mark.req("PK-SEC-014", "PK-MCP-041", "security/J6",
                 "mcp-context-serving/J11")
def test_concurrent_principals_never_share_results_or_diagnostics(
        ui, issuer, fx):
    """Journey 6 step 6 and mcp-context-serving journey 11 step 2."""
    def calls(client, missing: str) -> list[str]:
        return [
            client.call("list", kind="Standard").raw,
            client.call("get_context", task="eng std topic").raw,
            client.call("get", kind="Standard", name=missing,
                        namespace="engineering").raw,
            client.call("list", kind="Standard",
                        selector=f"area in ({missing}").raw,
        ]

    makers = {"a": ha.alice, "b": olga}
    baseline = {who: calls(make(ui, issuer), f"missing-for-{who}")
                for who, make in makers.items()}
    results: dict[str, list[list[str]]] = {"a": [], "b": []}
    failures: list[BaseException] = []

    def work(who: str) -> None:
        try:
            for _ in range(12):
                client = makers[who](ui, issuer)
                results[who].append(calls(client, f"missing-for-{who}"))
        except BaseException as exc:  # noqa: BLE001 (reported below)
            failures.append(exc)

    threads = [threading.Thread(target=work, args=(who,))
               for who in ("a", "b", "a", "b")]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(120)
    assert not failures, failures
    hidden = (ha.markers(fx["eng-secret"]) + ha.markers(fx["fin-std"]))
    for who in ("a", "b"):
        assert len(results[who]) == 24
        other = "b" if who == "a" else "a"
        for found in results[who]:
            assert found == baseline[who]
            for text in found:
                ha.absent(text, f"missing-for-{other}")
                if who == "a":
                    ha.absent(text, *hidden)


# ------------------------------------------- security journey 9 -------

@pytest.mark.req("PK-SEC-025", "PK-SEC-026", "security/J9")
def test_request_headers_over_the_limit_get_431(cli, fx, pki, issuer):
    doc = transport(pki, issuer, **{"max-header-bytes": 4096})
    with ha.serve(cli, fx.repo, doc) as server:
        a = ha.alice(server, issuer)
        assert a.listed() == ["eng-std"]
        mark = server.mark()
        reply = a.post(LIST, headers=[("X-Padding", "p" * 5000)])
        rejected(server, mark, reply, 431, TOO_LARGE)
        assert a.listed() == ["eng-std"]


def read_response(sock) -> ha.Reply:
    """Exactly one response with a Content-Length from a raw socket."""
    data = b""
    while b"\r\n\r\n" not in data:
        chunk = sock.recv(65536)
        assert chunk, data
        data += chunk
    head, _, body = data.partition(b"\r\n\r\n")
    match = re.search(rb"(?i)content-length:\s*(\d+)", head)
    assert match, head
    while len(body) < int(match.group(1)):
        chunk = sock.recv(65536)
        assert chunk, data
        body += chunk
    return ha.parse_raw(head + b"\r\n\r\n" + body)


@pytest.mark.req("PK-SEC-025", "PK-SEC-026", "security/J9")
def test_incomplete_headers_close_the_connection_without_a_response(
        cli, fx, pki, issuer):
    doc = transport(pki, issuer, **{"header-timeout-seconds": 2})
    with ha.serve(cli, fx.repo, doc) as server:
        mark = server.mark()
        sock = ha.raw_tls(server)
        try:
            sock.sendall(b"POST /mcp HTTP/1.1\r\nHost: pk.test\r\n"
                         b"Content-Type: applic")
            data, closed = ha.read_until_close(sock, 10)
        finally:
            sock.close()
        assert closed, "the connection stayed open"
        assert data == b"", data[:200]
        records = server.wait_records(mark, HEADER_TIMEOUT)
        assert len(records) == 1, records
        ha.log_record(records[0], "warning")
        assert ha.exchange(server, "GET", "/healthz").status == 200


@pytest.mark.req("PK-SEC-025", "PK-SEC-026", "security/J9")
def test_connection_over_the_limit_gets_503_and_is_closed(
        cli, fx, pki, issuer):
    doc = transport(pki, issuer, **{"max-connections": 2,
                                    "header-timeout-seconds": 60})
    with ha.serve(cli, fx.repo, doc) as server:
        token = issuer.token("alice", [ha.ENG_GROUP])
        idle = [ha.raw_tls(server), ha.raw_tls(server)]
        try:
            mark = server.mark()
            sock = ha.raw_tls(server)
            body = hm.jcs(LIST).encode()
            sock.sendall((
                "POST /mcp HTTP/1.1\r\nHost: pk.test\r\n"
                f"Authorization: Bearer {token}\r\n"
                "Content-Type: application/json\r\n"
                "Accept: application/json, text/event-stream\r\n"
                f"MCP-Protocol-Version: {hm.PROTOCOLS[-1]}\r\n"
                f"Content-Length: {len(body)}\r\n\r\n").encode() + body)
            data, closed = ha.read_until_close(sock, 10)
            sock.close()
            assert closed, "the connection stayed open"
            reply = ha.parse_raw(data)
            rejected(server, mark, reply, 503, CONNECTIONS)
            assert reply.all("Retry-After") == ["1"]
        finally:
            for sock in idle:
                sock.close()
        for _ in range(50):
            try:
                if ha.exchange(server, "GET", "/healthz").status == 200:
                    break
            except (OSError, http.client.HTTPException):
                pass
            time.sleep(0.1)
        assert ha.alice(server, issuer).listed() == ["eng-std"]


@pytest.mark.req("PK-SEC-025", "PK-SEC-026", "security/J9")
def test_idle_connection_is_closed_without_a_rejection_record(
        cli, fx, pki, issuer):
    """Journey 9 step 4, with the journey's values."""
    doc = transport(pki, issuer, **{"header-timeout-seconds": 2,
                                    "idle-timeout-seconds": 5})
    with ha.serve(cli, fx.repo, doc) as server:
        sock = ha.raw_tls(server)
        try:
            sock.sendall(b"GET /healthz HTTP/1.1\r\nHost: pk.test\r\n\r\n")
            sock.settimeout(10)
            first = read_response(sock)
            assert first.status == 200
            mark = server.mark()
            data, closed = ha.read_until_close(sock, 9)
        finally:
            sock.close()
        assert closed, "the idle connection stayed open"
        assert data == b"", data[:200]
        time.sleep(0.5)
        assert not [r for r in server.since(mark)
                    if r["event"].startswith("security.")]


@pytest.mark.req("PK-SEC-020", "PK-SEC-025", "security/J9")
@pytest.mark.parametrize("key,value", [
    ("max-connections", 5000), ("max-connections", 0),
    ("max-header-bytes", 65537), ("header-timeout-seconds", 61),
    ("idle-timeout-seconds", 601), ("idle-timeout-seconds", 0)])
def test_transport_limit_outside_its_range_is_refused(
        cli, fx, pki, issuer, key, value):
    doc = transport(pki, issuer, **{key: value})
    ha.refused(cli, fx.repo, doc).has("cli.config-invalid-value", 1)


@pytest.mark.req("PK-SEC-019", "PK-SEC-017")
def test_project_configuration_cannot_set_a_transport_key(cli, fx,
                                                          config):
    h1.append_toml(fx.repo, "\n[transport]\nmax-connections = 9\n")
    ha.refused(cli, fx.repo, config).has("cli.config-forbidden-key", 1)
