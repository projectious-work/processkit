"""Checks, routes, and responses of the shared server (WP5-05;
PK-ACC-052, -055; PK-SEC-013, -014, -023, -024, -026, -027)."""

from __future__ import annotations

import json

import pytest

from fakes.context import services
from processkit.server.http import checks, responses, routes
from processkit.server.settings import ServerSettings

S = services()
B = "https://schemas.projectious.work/processkit/v1/"
HTTP_REJECTION = S.schemas.validator(B + "security/http-rejection.schema.json")
ACCESS_REJECTION = S.schemas.validator(
    B + "access-control/access-rejection.schema.json"
)
HEALTH = S.schemas.validator(B + "access-control/health.schema.json")
OIDC = ServerSettings(
    authenticators=("oidc",),
    oidc_issuer="https://id.test",
    oidc_audience="https://pk.test/mcp",
)
PLAIN = ServerSettings(authenticators=("x509",))
ALLOWED = ("https://ui.example", "http://localhost:8080")


@pytest.mark.req("PK-SEC-013", "PK-SEC-023")
def test_origin_validation() -> None:
    assert checks.origin_allowed([], ALLOWED)
    assert checks.origin_allowed([], [])
    for value in (
        "https://ui.example",
        "https://UI.example:443",
        "HTTPS://ui.EXAMPLE",
        "http://localhost:8080",
        " https://ui.example ",
    ):
        assert checks.origin_allowed([value], ALLOWED), value
    for value in (
        "https://attacker.example",
        "null",
        "",
        "*",
        "http://ui.example",
        "https://ui.example:8443",
        "https://ui.example/",
        "https://ui.example/path",
        "https://user@ui.example",
        "https://ui.example.attacker.example",
        "http://localhost",
        "ui.example",
    ):
        assert not checks.origin_allowed([value], ALLOWED), value
        assert not checks.origin_allowed([value], []), value
    assert not checks.origin_allowed(
        ["https://ui.example", "https://ui.example"], ALLOWED
    )
    assert checks.normalize_origin("http://A.b:80") == ("http", "a.b", "80")


@pytest.mark.req("PK-SEC-027")
def test_credential_in_url() -> None:
    for target in (
        "/mcp?access_token=abc",
        "/mcp?access_token=",
        "/mcp?access_token",
        "/mcp?a=1&access_token=abc",
        "/mcp?a=1;access_token=abc",
        "/mcp?%61ccess_token=abc",
        "/mcp?access%5Ftoken=abc",
        "/healthz?access_token=abc",
        "/unknown?access_token=abc",
    ):
        assert checks.credential_in_url(target), target
    for target in (
        "/mcp",
        "/mcp?",
        "/mcp?access_token_x=1",
        "/mcp?xaccess_token=1",
        "/mcp?token=1",
        "/mcp?a=access_token",
        "/mcp/access_token=abc",
    ):
        assert not checks.credential_in_url(target), target


@pytest.mark.req("PK-SEC-014", "PK-SEC-024")
def test_session_header_in_any_case() -> None:
    assert checks.has_session(["accept", "mcp-session-id"])
    assert checks.has_session(["Mcp-Session-Id"])
    assert checks.has_session(["MCP-SESSION-ID"])
    assert not checks.has_session(["mcp-session", "x-mcp-session-id"])


@pytest.mark.req("PK-ACC-055", "PK-SEC-024", "PK-SEC-026")
def test_routes_and_methods() -> None:
    def route(method, target, settings=OIDC):
        found = routes.route(method, target, settings)
        return (found.kind, found.allow)

    assert route("POST", "/mcp") == ("mcp", "")
    assert route("POST", "/mcp?x=1") == ("mcp", "")
    assert route("GET", "/healthz") == ("health", "")
    assert route("GET", "/healthz?verbose=1") == ("health", "")
    metadata = "/.well-known/oauth-protected-resource/mcp"
    assert route("GET", metadata) == ("metadata", "")
    assert route("GET", metadata, PLAIN) == ("unknown", "")
    for method in ("GET", "PUT", "PATCH", "DELETE", "OPTIONS", "HEAD"):
        assert route(method, "/mcp") == ("method", "POST")
    for method in ("POST", "PUT", "HEAD", "OPTIONS", "DELETE"):
        assert route(method, "/healthz") == ("method", "GET")
        assert route(method, metadata) == ("method", "GET")
    for target in (
        "/",
        "/unknown",
        "/mcp/",
        "//mcp",
        "/%6Dcp",
        "/MCP",
        "/mcp/x",
        "/healthz/",
        "/.well-known/oauth-protected-resource",
        "/.well-known/oauth-protected-resource/mcp/",
        "https://pk.test/mcp",
        "http://pk.test/healthz",
        "*",
        "",
        "mcp",
    ):
        assert route("POST", target) == ("unknown", ""), target
        assert route("GET", target) == ("unknown", ""), target
        assert route("OPTIONS", target) == ("method", "GET, POST"), target


@pytest.mark.req("PK-ACC-055", "PK-ACC-013")
def test_protected_resource_metadata() -> None:
    def paths(audience):
        settings = ServerSettings(
            authenticators=("oidc",),
            oidc_issuer="https://id.test",
            oidc_audience=audience,
        )
        return routes.metadata_path(settings), routes.metadata_url(settings)

    base = "/.well-known/oauth-protected-resource"
    assert paths("https://pk.test/mcp") == (
        base + "/mcp",
        "https://pk.test" + base + "/mcp",
    )
    assert paths("https://pk.test") == (base, "https://pk.test" + base)
    assert paths("https://pk.test/") == (base, "https://pk.test" + base)
    assert paths("https://pk.test:8443/a/b") == (
        base + "/a/b",
        "https://pk.test:8443" + base + "/a/b",
    )
    assert routes.metadata_path(PLAIN) is None
    assert routes.metadata_url(PLAIN) is None
    assert routes.metadata_document(OIDC) == {
        "resource": "https://pk.test/mcp",
        "authorization_servers": ["https://id.test"],
        "bearer_methods_supported": ["header"],
    }
    url = routes.metadata_url(OIDC)
    assert responses.challenge(url, False) == (
        f'Bearer resource_metadata="{url}"'
    )
    assert responses.challenge(url, True) == (
        f'Bearer resource_metadata="{url}", error="invalid_token"'
    )
    assert responses.challenge(None, True) is None


@pytest.mark.req("PK-SEC-026", "PK-ACC-051", "PK-ACC-055")
def test_rejection_bodies_are_constant_and_valid() -> None:
    statuses = {
        "security.origin-rejected": 403,
        "security.session-rejected": 404,
        "security.method-not-allowed": 405,
        "security.credential-in-url": 400,
        "security.header-too-large": 431,
        "security.connection-limit": 503,
        "access.unauthenticated": 401,
        "access.principal-limit": 429,
        "access.server-limit": 429,
        "access.unknown-path": 404,
    }
    assert responses.STATUS == statuses
    for code, status in statuses.items():
        message = S.catalog.make(code).message
        first = responses.rejection(code, message)
        again = responses.rejection(code, message, (("Retry-After", "7"),))
        assert first.status == status
        assert first.body == again.body
        document = json.loads(first.body)
        validator = (
            HTTP_REJECTION if code.startswith("security.") else ACCESS_REJECTION
        )
        validator.validate(document)
        assert document["error"]["data"] == {"code": code}
        assert "{" not in message and "?" not in message
    long = responses.rejection("access.unknown-path", "x" * 500)
    ACCESS_REJECTION.validate(json.loads(long.body))


@pytest.mark.req("PK-ACC-033", "PK-ACC-052", "PK-MCP-088")
def test_health_body_and_status() -> None:
    for state, status in (
        ("healthy", 200),
        ("degraded", 200),
        ("blocked", 503),
    ):
        made = responses.health(state)
        assert made.status == status
        assert made.body == b'{"state":"' + state.encode() + b'"}'
        HEALTH.validate(json.loads(made.body))


@pytest.mark.req("PK-SEC-026")
def test_finish_sets_the_three_headers_and_drops_the_rest() -> None:
    raw = responses.Response(
        200,
        (
            ("Server", "processkit/1.0"),
            ("Access-Control-Allow-Origin", "*"),
            ("Access-Control-Allow-Methods", "POST"),
            ("Mcp-Session-Id", "abc"),
            ("Set-Cookie", "a=b"),
            ("Content-Type", "text/html"),
            ("Allow", "POST"),
            ("Retry-After", "1"),
            ("WWW-Authenticate", "Bearer"),
            ("X-Powered-By", "x"),
        ),
        b"{}",
    )
    done = responses.finish(raw)
    assert dict(done.headers) == {
        "Cache-Control": "no-store",
        "X-Content-Type-Options": "nosniff",
        "Strict-Transport-Security": "max-age=31536000",
        "Content-Type": "application/json",
        "Allow": "POST",
        "Retry-After": "1",
        "WWW-Authenticate": "Bearer",
    }
    empty = responses.finish(responses.Response(202))
    assert dict(empty.headers) == dict(responses.REQUIRED_HEADERS)
    assert empty.header("cache-control") == "no-store"


@pytest.mark.req("PK-MCP-040", "PK-MCP-081")
def test_http_status_of_rpc_answers() -> None:
    status = responses.rpc_status
    assert status(None, None) == 200
    assert status(-32700, "security.malformed-input") == 400
    assert status(-32600, "security.malformed-input") == 400
    assert status(-32600, "mcp-context-serving.request-too-large") == 413
    assert status(-32601, "mcp-context-serving.invalid-argument") == 200
    assert status(-32602, "mcp-context-serving.unknown-tool") == 200
    assert status(-32603, "cli.internal-error") == 500
    assert status(-32000, "mcp-context-serving.concurrency-limit") == 503
    assert status(-32001, "mcp-context-serving.request-timeout") == 200
