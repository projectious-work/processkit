"""Paths and methods of the shared server (PK-ACC-052, PK-ACC-055;
security@v1 ``request_isolation``; baseline N-10; review F-15).

Only origin-form targets are routed, by exact match of the path
without decoding: ``/mcp/``, ``//mcp``, and ``/%6Dcp`` are unknown."""

from __future__ import annotations

import re
from dataclasses import dataclass

from processkit.server.settings import OIDC, ServerSettings

MCP_PATH = "/mcp"
HEALTH_PATH = "/healthz"
WELL_KNOWN = "/.well-known/oauth-protected-resource"
MCP = "mcp"
HEALTH = "health"
METADATA = "metadata"
UNKNOWN = "unknown"
METHOD = "method"
_URL = re.compile(r"(https://[^/?#]+)(/[^?#]*)?\Z")


@dataclass(frozen=True)
class Route:
    """``kind`` is the endpoint, ``UNKNOWN`` (404), or ``METHOD``
    (405 with the ``Allow`` value)."""

    kind: str
    allow: str = ""


def metadata_path(settings: ServerSettings) -> str | None:
    """The RFC 9728 path derived from ``auth.oidc.audience``; None
    while ``oidc`` is not in the chain."""
    if not settings.has(OIDC) or not settings.oidc_audience:
        return None
    found = _URL.match(settings.oidc_audience)
    if found is None:
        return None
    path = (found.group(2) or "").rstrip("/")
    return WELL_KNOWN + path


def metadata_url(settings: ServerSettings) -> str | None:
    """The absolute URL of the protected-resource metadata."""
    path = metadata_path(settings)
    if path is None:
        return None
    found = _URL.match(settings.oidc_audience or "")
    assert found is not None
    return found.group(1) + path


def metadata_document(settings: ServerSettings) -> dict[str, object]:
    """RFC 9728 metadata of the protected resource."""
    return {
        "resource": settings.oidc_audience,
        "authorization_servers": [settings.oidc_issuer],
        "bearer_methods_supported": ["header"],
    }


def route(method: str, target: str, settings: ServerSettings) -> Route:
    """Route a request line. The query is ignored for routing.
    ``OPTIONS`` is never allowed (PK-SEC-026)."""
    path = target.partition("?")[0] if target.startswith("/") else None
    table = {MCP_PATH: (MCP, "POST"), HEALTH_PATH: (HEALTH, "GET")}
    metadata = metadata_path(settings)
    if metadata is not None:
        table[metadata] = (METADATA, "GET")
    found = table.get(path) if path is not None else None
    if found is None:
        if method == "OPTIONS":
            return Route(METHOD, "GET, POST")
        return Route(UNKNOWN)
    kind, allowed = found
    if method != allowed:
        return Route(METHOD, allowed)
    return Route(kind)
