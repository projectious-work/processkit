"""Signature verification of bearer tokens with PyJWT and
``cryptography`` (PK-ACC-013, PK-ACC-036; baseline N-09; review F-16).

No signature, padding, or curve arithmetic is written here: PyJWT
parses the compact JWS and verifies it under an allow-list of exactly
one algorithm with a key object of ``cryptography``. This adapter
selects the key, checks that its type fits the algorithm, and turns
every failure into a typed rejection; no exception text of a library
leaves it. Time, issuer, and audience are checked by the caller."""

from __future__ import annotations

import json
from collections.abc import Mapping
from typing import Any

import jwt
from cryptography.hazmat.primitives.asymmetric import ec, rsa
from jwt import algorithms as jwt_algorithms

from processkit.core.ports import (
    TOKEN_ALGORITHM,
    TOKEN_MALFORMED,
    TOKEN_SIGNATURE,
    TOKEN_UNKNOWN_KEY,
    KeySet,
    TokenRejected,
)

RSA_ALGORITHMS = ("RS256", "RS384", "RS512", "PS256", "PS384", "PS512")
CURVES = {"ES256": ("P-256", "secp256r1"), "ES384": ("P-384", "secp384r1")}
ALGORITHMS = (*RSA_ALGORITHMS, *CURVES)
MAX_TOKEN_CHARS = 65536
MAX_KEYS = 64
MIN_RSA_BITS = 2048
_PRIVATE_MEMBERS = ("d", "p", "q", "dp", "dq", "qi", "k")
# The library checks the signature only; the caller checks the claims
# with the one request time (PK-ACC-043).
_OPTIONS = {
    "verify_signature": True,
    "verify_exp": False,
    "verify_nbf": False,
    "verify_iat": False,
    "verify_aud": False,
    "verify_iss": False,
    "verify_sub": False,
    "verify_jti": False,
    "require": [],
}


def _fits(jwk: Mapping[str, Any], algorithm: str) -> bool:
    """Whether a published key may verify ``algorithm``: a signing
    key of the right type and curve, never a symmetric or a private
    one."""
    if any(member in jwk for member in _PRIVATE_MEMBERS):
        return False
    if jwk.get("use", "sig") != "sig":
        return False
    operations = jwk.get("key_ops")
    if operations is not None and (
        not isinstance(operations, list) or "verify" not in operations
    ):
        return False
    if jwk.get("alg", algorithm) != algorithm:
        return False
    if algorithm in RSA_ALGORITHMS:
        return jwk.get("kty") == "RSA"
    return jwk.get("kty") == "EC" and jwk.get("crv") == CURVES[algorithm][0]


class PyJwtVerifier:
    """The ``TokenVerifier`` port."""

    def __init__(self) -> None:
        self._parsed: dict[str, Any] = {}

    def _public_key(self, jwk: Mapping[str, Any], algorithm: str) -> Any:
        """The key object of a JWK, or None when it is unusable."""
        try:
            marker = json.dumps(jwk, sort_keys=True) + "|" + algorithm
        except (TypeError, ValueError):
            return None
        if marker in self._parsed:
            return self._parsed[marker]
        key: Any = None
        try:
            if algorithm in RSA_ALGORITHMS:
                made = jwt_algorithms.RSAAlgorithm.from_jwk(dict(jwk))
                if (
                    isinstance(made, rsa.RSAPublicKey)
                    and made.key_size >= MIN_RSA_BITS
                ):
                    key = made
            else:
                made = jwt_algorithms.ECAlgorithm.from_jwk(dict(jwk))
                if (
                    isinstance(made, ec.EllipticCurvePublicKey)
                    and made.curve.name == CURVES[algorithm][1]
                ):
                    key = made
        except Exception:  # noqa: BLE001 - an unusable key is no key
            key = None
        if len(self._parsed) >= 4 * MAX_KEYS:
            self._parsed.clear()
        self._parsed[marker] = key
        return key

    def _select(self, keys: KeySet, kid: str | None, algorithm: str) -> Any:
        published = [
            jwk for jwk in keys.keys[:MAX_KEYS] if isinstance(jwk, Mapping)
        ]
        if kid is not None:
            named = [jwk for jwk in published if jwk.get("kid") == kid]
            if not named:
                raise TokenRejected(TOKEN_UNKNOWN_KEY)
            usable = [jwk for jwk in named if _fits(jwk, algorithm)]
            if len(usable) != 1:
                # A known key ID whose key does not fit the algorithm.
                raise TokenRejected(TOKEN_ALGORITHM)
        else:
            # Without a key ID only an unambiguous key is used.
            usable = [jwk for jwk in published if _fits(jwk, algorithm)]
            if len(usable) != 1:
                raise TokenRejected(TOKEN_MALFORMED)
        key = self._public_key(usable[0], algorithm)
        if key is None:
            raise TokenRejected(TOKEN_ALGORITHM)
        return key

    def verify(self, token: str, keys: KeySet) -> Mapping[str, Any]:
        if (
            not isinstance(token, str)
            or len(token) > MAX_TOKEN_CHARS
            or token.count(".") != 2
        ):
            raise TokenRejected(TOKEN_MALFORMED)
        try:
            header = jwt.get_unverified_header(token)
        except Exception:  # noqa: BLE001 - never library text
            raise TokenRejected(TOKEN_MALFORMED) from None
        algorithm = header.get("alg")
        if not isinstance(algorithm, str) or algorithm not in ALGORITHMS:
            # ``none``, every HMAC algorithm, and anything unlisted.
            raise TokenRejected(TOKEN_ALGORITHM)
        if "crit" in header:
            raise TokenRejected(TOKEN_MALFORMED)
        kid = header.get("kid")
        if kid is not None and not isinstance(kid, str):
            raise TokenRejected(TOKEN_MALFORMED)
        # ``jku``, ``x5u``, ``jwk``, and ``x5c`` are never read: the
        # key comes from the issuer's published set and nowhere else.
        key = self._select(keys, kid, algorithm)
        try:
            claims = jwt.decode(
                token, key=key, algorithms=[algorithm], options=_OPTIONS
            )
        except jwt.InvalidSignatureError:
            raise TokenRejected(TOKEN_SIGNATURE) from None
        except jwt.InvalidAlgorithmError:
            raise TokenRejected(TOKEN_ALGORITHM) from None
        except Exception:  # noqa: BLE001 - fail closed (plan 2.2)
            raise TokenRejected(TOKEN_MALFORMED) from None
        if not isinstance(claims, dict):
            raise TokenRejected(TOKEN_MALFORMED)
        return claims
