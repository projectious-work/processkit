"""Checks that run before authentication and before the body is read
(security@v1 PK-SEC-013, -014, -023, -024, -027)."""

from __future__ import annotations

import re
from collections.abc import Sequence

SESSION_HEADER = "mcp-session-id"
ORIGIN_HEADER = "origin"
ACCESS_TOKEN = "access_token"
_ORIGIN = re.compile(
    r"(https?)://([A-Za-z0-9.-]+)(?::([0-9]{1,5}))?\Z", re.IGNORECASE
)
_DEFAULT_PORT = {"http": "80", "https": "443"}
_ESCAPE = re.compile(r"%([0-9A-Fa-f]{2})")


def normalize_origin(value: str) -> tuple[str, str, str] | None:
    """(scheme, host, port) of a serialized origin, both in lower
    case and with the default port filled in; None when the value is
    no origin (``null``, a path, user information)."""
    found = _ORIGIN.match(value)
    if found is None:
        return None
    scheme = found.group(1).lower()
    port = found.group(3) or _DEFAULT_PORT[scheme]
    return (scheme, found.group(2).lower(), str(int(port)))


def origin_allowed(values: Sequence[str], allowed: Sequence[str]) -> bool:
    """A request without an ``Origin`` header passes; one with a
    listed origin passes; anything else fails (PK-SEC-023). Several
    ``Origin`` lines never pass."""
    if not values:
        return True
    if len(values) != 1:
        return False
    given = normalize_origin(values[0].strip())
    if given is None:
        return False
    return any(normalize_origin(entry) == given for entry in allowed)


def _decoded(name: str) -> str:
    return _ESCAPE.sub(
        lambda found: chr(int(found.group(1), 16)), name.replace("+", " ")
    )


def credential_in_url(target: str) -> bool:
    """Whether the request target has a query parameter named
    ``access_token`` (PK-SEC-027), also in percent-encoded form and
    without a value."""
    _, mark, query = target.partition("?")
    if not mark:
        return False
    query = query.partition("#")[0]
    for part in re.split("[&;]", query):
        name = part.partition("=")[0]
        if _decoded(name).strip() == ACCESS_TOKEN:
            return True
    return False


def has_session(names: Sequence[str]) -> bool:
    """Whether a header named ``Mcp-Session-Id`` is present in any
    letter case (PK-SEC-024)."""
    return any(name.lower() == SESSION_HEADER for name in names)
