"""The ``oidc`` authenticator: bearer extraction and claim checks
(PK-ACC-013, PK-ACC-036; baseline N-08, N-09; review F-16).

Signatures are verified behind the ``TokenVerifier`` port. The claim
checks here compare numbers and strings with the one request time and
the operator configuration; no cryptography is written here, and no
text of a token reaches a log record."""

from __future__ import annotations

import math
import re
from collections.abc import Mapping
from typing import Any

from processkit.core.ports import (
    TOKEN_ALGORITHM,
    TOKEN_SIGNATURE,
    TOKEN_UNKNOWN_KEY,
    IssuerKeys,
    TokenRejected,
    TokenVerifier,
)
from processkit.server.auth import principal as principals
from processkit.server.auth.chain import (
    BAD_SIGNATURE,
    EXPIRED,
    INVALID_TOKEN,
    MISSING_USER,
    NOT_YET_VALID,
    REJECTED_ALGORITHM,
    TOO_MANY_GROUPS,
    WRONG_AUDIENCE,
    WRONG_ISSUER,
    Accepted,
    Outcome,
    Rejected,
    RequestFacts,
)
from processkit.server.settings import OIDC, ServerSettings

SKEW_SECONDS = 60
AUTHORIZATION = "authorization"
# RFC 6750 ``b64token`` after the scheme, which compares without
# regard to case (RFC 9110).
_BEARER = re.compile(r"[Bb][Ee][Aa][Rr][Ee][Rr] +([A-Za-z0-9._~+/-]+=*)\Z")
_REASONS = {
    TOKEN_ALGORITHM: REJECTED_ALGORITHM,
    TOKEN_SIGNATURE: BAD_SIGNATURE,
    TOKEN_UNKNOWN_KEY: BAD_SIGNATURE,
}


def presented(facts: RequestFacts) -> bool:
    """Whether the request carries an ``Authorization`` header."""
    return bool(facts.values(AUTHORIZATION))


def _number(value: Any) -> float | None:
    """A JSON number that is no boolean and is finite, else None."""
    if isinstance(value, bool) or not isinstance(value, int | float):
        return None
    return float(value) if math.isfinite(value) else None


def check_claims(
    claims: Mapping[str, Any], settings: ServerSettings, request_time: float
) -> Outcome:
    """Issuer, audience, expiry, not-before, user, and groups of
    verified claims against the configuration and the request time."""
    issuer = claims.get("iss")
    if not isinstance(issuer, str):
        return Rejected(INVALID_TOKEN)
    if issuer != settings.oidc_issuer:
        return Rejected(WRONG_ISSUER)
    audience = claims.get("aud")
    if isinstance(audience, str):
        audiences = [audience]
    elif isinstance(audience, list) and all(
        isinstance(entry, str) for entry in audience
    ):
        audiences = audience
    else:
        return Rejected(INVALID_TOKEN)
    if settings.oidc_audience not in audiences:
        return Rejected(WRONG_AUDIENCE)
    expiry = _number(claims.get("exp"))
    if expiry is None:
        return Rejected(INVALID_TOKEN)
    if expiry + SKEW_SECONDS <= request_time:
        return Rejected(EXPIRED)
    if "nbf" in claims:
        not_before = _number(claims["nbf"])
        if not_before is None:
            return Rejected(INVALID_TOKEN)
        if not_before - SKEW_SECONDS > request_time:
            return Rejected(NOT_YET_VALID)
    user = claims.get(settings.oidc_user_claim)
    if not isinstance(user, str) or not user:
        return Rejected(MISSING_USER)
    groups = claims.get(settings.oidc_groups_claim, [])
    if isinstance(groups, str):
        groups = [groups]
    elif not isinstance(groups, list) or not all(
        isinstance(entry, str) for entry in groups
    ):
        return Rejected(INVALID_TOKEN)
    try:
        return Accepted(principals.make(OIDC, user, groups))
    except principals.TooManyGroups:
        return Rejected(INVALID_TOKEN, TOO_MANY_GROUPS)
    except principals.InvalidIdentifier:
        return Rejected(INVALID_TOKEN)


def authenticator(
    settings: ServerSettings, verifier: TokenVerifier, keys: IssuerKeys
):
    """The ``oidc`` authenticator over ``settings`` and the ports."""

    def run(facts: RequestFacts, request_time: float) -> Outcome:
        lines = facts.values(AUTHORIZATION)
        if not lines:
            return None
        if len(lines) != 1:
            return Rejected(INVALID_TOKEN)
        found = _BEARER.match(lines[0].strip(" \t"))
        if found is None:
            return Rejected(INVALID_TOKEN)
        token = found.group(1)
        try:
            try:
                claims = verifier.verify(token, keys.current())
            except TokenRejected as rejected:
                if rejected.reason != TOKEN_UNKNOWN_KEY:
                    raise
                # An unknown key ID: fetch the keys again (at most
                # once per 60 seconds) and try once more.
                claims = verifier.verify(token, keys.refresh())
        except TokenRejected as rejected:
            return Rejected(_REASONS.get(rejected.reason, INVALID_TOKEN))
        if not isinstance(claims, Mapping):
            return Rejected(INVALID_TOKEN)
        return check_claims(claims, settings, request_time)

    return run
