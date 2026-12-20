"""Principals of the shared server (PK-ACC-037; baseline N-28) and
the facts a connection gives about its peer.

``make`` is the only place that creates a principal on the shared
server. A principal holds identifiers only: no token, no certificate,
no header value besides them."""

from __future__ import annotations

import unicodedata
from collections.abc import Iterable
from dataclasses import dataclass

from processkit.core.ports import Principal

MAX_IDENTIFIER = 256
# A resource bound, not a rule of the contract (verification round 3,
# X-02; interim reading in the PK1-P8 implementation log, section 12):
# a credential with more distinct groups is rejected, and the log
# record says why.
MAX_GROUPS = 1024
ANONYMOUS = Principal(
    "system:anonymous", ("system:unauthenticated",), "anonymous"
)


class InvalidIdentifier(ValueError):
    """A credential asserts a user or group outside the bounds of
    ``principal.schema.json``."""


class TooManyGroups(InvalidIdentifier):
    """A credential asserts more than ``MAX_GROUPS`` distinct
    groups."""


@dataclass(frozen=True)
class PeerFacts:
    """What the TLS layer learned about a verified client
    certificate. ``in_x509_bundle`` and ``in_proxy_bundle`` say which
    configured bundle the verified chain ends in (baseline N-06);
    the validity bounds are seconds since the epoch (review F-02)."""

    common_names: tuple[str, ...] = ()
    organizations: tuple[str, ...] = ()
    in_x509_bundle: bool = False
    in_proxy_bundle: bool = False
    # Without bounds from the TLS layer the certificate is valid at
    # no time (delta review DR-07).
    not_before: float = float("inf")
    not_after: float = float("-inf")


def _checked(value: object) -> str:
    if not isinstance(value, str) or not 1 <= len(value) <= MAX_IDENTIFIER:
        raise InvalidIdentifier("length")
    for character in value:
        category = unicodedata.category(character)
        # Control characters, surrogates, and unassigned code points.
        if category in ("Cc", "Cs", "Cn"):
            raise InvalidIdentifier("character")
    return value


def make(
    authenticator: str, user: object, groups: Iterable[object]
) -> Principal:
    """A principal with its groups deduplicated and sorted by code
    point; raise ``InvalidIdentifier`` for a value out of bounds, and
    ``TooManyGroups`` for more than ``MAX_GROUPS`` distinct groups."""
    members = {_checked(group) for group in groups}
    if len(members) > MAX_GROUPS:
        raise TooManyGroups("groups")
    return Principal(_checked(user), tuple(sorted(members)), authenticator)


def limit_identity(principal: Principal) -> tuple[str, str]:
    """What identifies a principal for the limits (PK-ACC-051)."""
    return (principal.authenticator, principal.user)
