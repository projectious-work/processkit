"""The authenticator chain (PK-ACC-012, PK-ACC-035; baseline N-07).

Each authenticator accepts, rejects with a reason, or abstains. The
first accept defines the principal. An invalid credential is never
served as anonymous. The reason of a rejection goes to the log only."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass

from processkit.core.ports import Principal
from processkit.server.auth.principal import ANONYMOUS, PeerFacts

NO_CREDENTIAL = "no-credential"
INVALID_TOKEN = "invalid-token"
EXPIRED = "expired"
NOT_YET_VALID = "not-yet-valid"
WRONG_AUDIENCE = "wrong-audience"
WRONG_ISSUER = "wrong-issuer"
BAD_SIGNATURE = "bad-signature"
REJECTED_ALGORITHM = "rejected-algorithm"
MISSING_USER = "missing-user"
UNTRUSTED_PROXY_HEADER = "untrusted-proxy-header"
# Not a reason of the contract: the cause beside the reason
# ``invalid-token`` when a credential exceeds the group bound
# (verification round 3, X-02).
TOO_MANY_GROUPS = "too-many-groups"
REASONS = (
    NO_CREDENTIAL,
    INVALID_TOKEN,
    EXPIRED,
    NOT_YET_VALID,
    WRONG_AUDIENCE,
    WRONG_ISSUER,
    BAD_SIGNATURE,
    REJECTED_ALGORITHM,
    MISSING_USER,
    UNTRUSTED_PROXY_HEADER,
)

Headers = tuple[tuple[str, str], ...]


@dataclass(frozen=True)
class RequestFacts:
    """What an authenticator may look at: the header lines after the
    removal of identity headers (names in lower case), the peer facts
    of the connection, and whether identity headers were removed."""

    headers: Headers = ()
    peer: PeerFacts | None = None
    stripped: bool = False

    def values(self, name: str) -> list[str]:
        wanted = name.lower()
        return [v for key, v in self.headers if key.lower() == wanted]


@dataclass(frozen=True)
class Accepted:
    principal: Principal


@dataclass(frozen=True)
class Rejected:
    """``reason`` is one of ``REASONS``; ``cause``, where known, tells
    the operator more and goes to the log record only."""

    reason: str
    cause: str | None = None


Outcome = Accepted | Rejected | None
Authenticator = Callable[[RequestFacts, float], Outcome]


def authenticate(
    authenticators: Sequence[Authenticator],
    facts: RequestFacts,
    request_time: float,
    anonymous: bool,
) -> Accepted | Rejected:
    """Run the chain in order. An authenticator that raises rejects
    (fail closed, invariant I-37)."""
    first: Rejected | None = None
    for authenticator in authenticators:
        try:
            outcome = authenticator(facts, request_time)
        except Exception:  # noqa: BLE001 - never an acceptance
            outcome = Rejected(INVALID_TOKEN)
        if isinstance(outcome, Accepted):
            return outcome
        if isinstance(outcome, Rejected):
            if outcome.reason not in REASONS:
                outcome = Rejected(INVALID_TOKEN)
            first = first or outcome
        elif outcome is not None:
            first = first or Rejected(INVALID_TOKEN)
    if first is not None:
        return first
    if anonymous:
        return Accepted(ANONYMOUS)
    # Removed identity headers were never a credential; the reason
    # tells the operator why the request had none.
    if facts.stripped:
        return Rejected(UNTRUSTED_PROXY_HEADER)
    return Rejected(NO_CREDENTIAL)
