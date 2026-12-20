"""Responses of the shared server (PK-SEC-026, PK-ACC-055; baseline
N-11, N-12). Rejection bodies are constants per code: they never say
why authentication failed and never carry request content."""

from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import dataclass, replace
from typing import Any

JSON = "application/json"
INVALID_REQUEST = -32600
STATUS = {
    "security.origin-rejected": 403,
    "security.credential-in-url": 400,
    "security.session-rejected": 404,
    "security.method-not-allowed": 405,
    "security.header-too-large": 431,
    "security.connection-limit": 503,
    "access.unauthenticated": 401,
    "access.principal-limit": 429,
    "access.server-limit": 429,
    "access.unknown-path": 404,
}
REQUIRED_HEADERS = (
    ("Cache-Control", "no-store"),
    ("X-Content-Type-Options", "nosniff"),
    ("Strict-Transport-Security", "max-age=31536000"),
)
# The only response headers the server ever sends (review F-15): no
# ``Server``, no ``Access-Control-*``, no ``Mcp-Session-Id``.
ALLOWED_HEADERS = {
    "allow",
    "content-type",
    "retry-after",
    "www-authenticate",
}
REASONS = {
    200: "OK",
    202: "Accepted",
    400: "Bad Request",
    401: "Unauthorized",
    403: "Forbidden",
    404: "Not Found",
    405: "Method Not Allowed",
    413: "Content Too Large",
    415: "Unsupported Media Type",
    429: "Too Many Requests",
    431: "Request Header Fields Too Large",
    500: "Internal Server Error",
    503: "Service Unavailable",
}


@dataclass(frozen=True)
class Response:
    """One HTTP response. ``close`` ends the connection after it."""

    status: int
    headers: tuple[tuple[str, str], ...] = ()
    body: bytes = b""
    close: bool = False

    def header(self, name: str) -> str | None:
        wanted = name.lower()
        for key, value in self.headers:
            if key.lower() == wanted:
                return value
        return None


def encode(document: Any) -> bytes:
    return json.dumps(
        document, ensure_ascii=False, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")


def rejection_body(code: str, message: str) -> bytes:
    """The body of ``http-rejection.schema.json`` and
    ``access-rejection.schema.json`` for ``code``."""
    return encode(
        {
            "jsonrpc": "2.0",
            "id": None,
            "error": {
                "code": INVALID_REQUEST,
                "message": message[:200],
                "data": {"code": code},
            },
        }
    )


def rejection(
    code: str,
    message: str,
    headers: tuple[tuple[str, str], ...] = (),
    close: bool = False,
) -> Response:
    """The response of a rejection with the status of its code."""
    return Response(STATUS[code], headers, rejection_body(code, message), close)


def challenge(metadata_url: str | None, presented: bool) -> str | None:
    """The ``WWW-Authenticate`` value while ``oidc`` is in the chain:
    the metadata URL, and ``error="invalid_token"`` exactly when a
    token was presented."""
    if metadata_url is None:
        return None
    value = f'Bearer resource_metadata="{metadata_url}"'
    if presented:
        value += ', error="invalid_token"'
    return value


def health(state: str) -> Response:
    """``GET /healthz``: the state and nothing else (PK-ACC-033);
    200 for healthy and degraded, 503 for blocked."""
    status = 503 if state == "blocked" else 200
    return Response(status, (), encode({"state": state}))


def json_response(
    status: int,
    body: bytes,
    headers: tuple[tuple[str, str], ...] = (),
    close: bool = False,
) -> Response:
    return Response(status, headers, body, close)


def finish(response: Response) -> Response:
    """Every response passes here: the three security headers, the
    content type of a body, and no header outside the allow-list."""
    kept = [
        (name, value)
        for name, value in response.headers
        if name.lower() in ALLOWED_HEADERS and name.lower() != "content-type"
    ]
    if response.body:
        kept.insert(0, ("Content-Type", JSON))
    return replace(response, headers=(*REQUIRED_HEADERS, *kept))


def rpc_status(code: int | None, diagnostic: str | None) -> int:
    """The HTTP status of a JSON-RPC answer (mcp-context-serving@v1
    ``errors``; baseline N-12)."""
    if code is None:
        return 200
    if diagnostic == "mcp-context-serving.request-too-large":
        return 413
    return {-32700: 400, -32600: 400, -32603: 500, -32000: 503}.get(code, 200)


def messages(catalog_message: Mapping[str, str]) -> Mapping[str, str]:
    """The fixed sentence of every rejection code."""
    return {code: catalog_message[code] for code in STATUS}
