"""The ``trusted-proxy`` authenticator and the removal of identity
headers (PK-ACC-015, PK-ACC-039).

A connection comes from a configured proxy only when its verified
client certificate chains to the proxy bundle and its only subject CN
is an allowed name. On every other connection both identity headers
are removed before any authenticator runs, whatever the chain is."""

from __future__ import annotations

from processkit.server.auth import principal as principals
from processkit.server.auth.chain import (
    INVALID_TOKEN,
    MISSING_USER,
    TOO_MANY_GROUPS,
    Accepted,
    Headers,
    Outcome,
    Rejected,
    RequestFacts,
)
from processkit.server.auth.principal import PeerFacts
from processkit.server.settings import PROXY, ServerSettings


def is_proxy(peer: PeerFacts | None, settings: ServerSettings) -> bool:
    """Whether the connection is one of a configured proxy."""
    if peer is None or not settings.has(PROXY) or not peer.in_proxy_bundle:
        return False
    names = peer.common_names
    return len(names) == 1 and names[0] in settings.proxy_names


def strip(
    headers: Headers, peer: PeerFacts | None, settings: ServerSettings
) -> RequestFacts:
    """The request facts with the identity headers removed unless the
    peer is a configured proxy. Header names compare without regard
    to case; every line of a repeated header goes."""
    if is_proxy(peer, settings):
        return RequestFacts(headers, peer, False)
    identity = {
        settings.proxy_user_header.lower(),
        settings.proxy_group_header.lower(),
    }
    kept = tuple(
        (name, value) for name, value in headers if name.lower() not in identity
    )
    return RequestFacts(kept, peer, len(kept) != len(headers))


def _text(value: str) -> str:
    """Header values arrive as ISO 8859-1; identities are UTF-8."""
    return value.encode("latin-1").decode("utf-8")


def authenticator(settings: ServerSettings):
    """The ``trusted-proxy`` authenticator over ``settings``."""

    def run(facts: RequestFacts, request_time: float) -> Outcome:
        if not is_proxy(facts.peer, settings):
            return None
        users = facts.values(settings.proxy_user_header)
        if len(users) != 1 or not users[0]:
            return Rejected(MISSING_USER)
        groups = facts.values(settings.proxy_group_header)
        try:
            made = principals.make(
                PROXY, _text(users[0]), [_text(group) for group in groups]
            )
        except principals.TooManyGroups:
            return Rejected(INVALID_TOKEN, TOO_MANY_GROUPS)
        except (principals.InvalidIdentifier, UnicodeError):
            return Rejected(INVALID_TOKEN)
        return Accepted(made)

    return run
