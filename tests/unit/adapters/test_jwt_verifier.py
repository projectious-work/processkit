"""The token verifier over the real libraries (WP5-09; PK-ACC-013,
PK-ACC-036; baseline N-09; review F-08, F-16; PK-TEST-006)."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json

import jwt
import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec, rsa

from fakes import identity
from processkit.adapters.jwt_pyjwt import ALGORITHMS, PyJwtVerifier
from processkit.core.ports import KeySet, TokenRejected

KEYS = KeySet(tuple(identity.key_set()))
VERIFIER = PyJwtVerifier()
SPEC_ALGORITHMS = (
    "RS256",
    "RS384",
    "RS512",
    "PS256",
    "PS384",
    "PS512",
    "ES256",
    "ES384",
)


def b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def handmade(header: dict, payload: dict, signature: bytes = b"") -> str:
    """A compact JWS built by hand (test input only)."""
    return ".".join(
        (
            b64(json.dumps(header).encode()),
            b64(json.dumps(payload).encode()),
            b64(signature),
        )
    )


def reason(token: str, keys: KeySet = KEYS) -> str:
    with pytest.raises(TokenRejected) as caught:
        VERIFIER.verify(token, keys)
    assert caught.value.args == (caught.value.reason,)
    return caught.value.reason


@pytest.mark.req("PK-ACC-036")
@pytest.mark.parametrize("algorithm", SPEC_ALGORITHMS)
def test_each_listed_algorithm_verifies(algorithm: str) -> None:
    assert ALGORITHMS == SPEC_ALGORITHMS
    claims = identity.claims()
    verified = VERIFIER.verify(identity.token(claims, algorithm), KEYS)
    assert verified == claims
    # The verifier checks no time, issuer, or audience.
    stale = identity.claims(exp=1, nbf=2**40, iss="x", aud=["y"], sub=5)
    assert VERIFIER.verify(identity.token(stale, algorithm), KEYS) == stale


@pytest.mark.req("PK-ACC-036", "PK-TEST-006")
def test_none_hmac_and_unlisted_algorithms_are_rejected() -> None:
    claims = identity.claims()
    for algorithm in ("HS256", "HS384", "HS512"):
        token = jwt.encode(
            claims, "s" * 64, algorithm=algorithm, headers={"kid": "rsa-1"}
        )
        assert reason(token) == "rejected-algorithm"
    assert reason(handmade({"alg": "none"}, claims)) == "rejected-algorithm"
    assert reason(handmade({"alg": "None", "kid": "rsa-1"}, claims)) == (
        "rejected-algorithm"
    )
    for algorithm in ("ES512", "EdDSA", "ES256K", "RS1", "rs256", "", 5, None):
        token = handmade({"alg": algorithm, "kid": "rsa-1"}, claims, b"x" * 64)
        assert reason(token) == "rejected-algorithm", algorithm
    assert reason(handmade({"kid": "rsa-1"}, claims)) == "rejected-algorithm"
    big = ec.generate_private_key(ec.SECP521R1())
    token = jwt.encode(
        claims, big, algorithm="ES512", headers={"kid": "ec-256"}
    )
    assert reason(token) == "rejected-algorithm"


@pytest.mark.req("PK-ACC-036", "PK-TEST-006")
def test_algorithm_confusion_with_the_public_key_as_secret() -> None:
    """HS256 signed with the RSA public key (review F-08)."""
    public = identity.rsa_key().public_key()
    for encoding, form in (
        (
            serialization.Encoding.PEM,
            serialization.PublicFormat.SubjectPublicKeyInfo,
        ),
        (
            serialization.Encoding.DER,
            serialization.PublicFormat.SubjectPublicKeyInfo,
        ),
    ):
        secret = public.public_bytes(encoding, form)
        header = {"alg": "HS256", "typ": "JWT", "kid": "rsa-1"}
        claims = identity.claims()
        unsigned = handmade(header, claims).rsplit(".", 1)[0]
        signature = hmac.new(secret, unsigned.encode(), hashlib.sha256).digest()
        assert reason(unsigned + "." + b64(signature)) == "rejected-algorithm"


@pytest.mark.req("PK-ACC-036", "PK-TEST-006")
def test_the_key_type_must_fit_the_algorithm() -> None:
    claims = identity.claims()
    # An EC algorithm with the key ID of the RSA key, and the reverse.
    assert reason(identity.token(claims, "ES256", kid="rsa-1")) == (
        "rejected-algorithm"
    )
    assert reason(identity.token(claims, "RS256", kid="ec-256")) == (
        "rejected-algorithm"
    )
    # ES256 needs P-256, ES384 needs P-384.
    assert reason(identity.token(claims, "ES256", kid="ec-384")) == (
        "rejected-algorithm"
    )
    assert reason(identity.token(claims, "ES384", kid="ec-256")) == (
        "rejected-algorithm"
    )
    for change in (
        {"use": "enc"},
        {"alg": "RS512"},
        {"key_ops": ["encrypt"]},
        {"key_ops": "verify"},
        {"kty": "oct"},
    ):
        key = identity.public_jwk(identity.rsa_key(), "rsa-1", **change)
        assert reason(identity.token(claims), KeySet((key,))) == (
            "rejected-algorithm"
        ), change
    fine = identity.public_jwk(
        identity.rsa_key(), "rsa-1", use="sig", alg="RS256", key_ops=["verify"]
    )
    assert VERIFIER.verify(identity.token(claims), KeySet((fine,))) == claims
    # A symmetric key, a private key, and a short RSA key are never
    # used, whatever the key set says.
    oct_key = {"kty": "oct", "kid": "rsa-1", "k": b64(b"s" * 32)}
    assert reason(identity.token(claims), KeySet((oct_key,))) == (
        "rejected-algorithm"
    )
    private = json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(identity.rsa_key()))
    private["kid"] = "rsa-1"
    assert reason(identity.token(claims), KeySet((private,))) == (
        "rejected-algorithm"
    )
    short = rsa.generate_private_key(public_exponent=65537, key_size=1024)
    weak = KeySet((identity.public_jwk(short, "weak"),))
    token = identity.token(claims, key=short, kid="weak")
    assert reason(token, weak) == "rejected-algorithm"
    broken = {"kty": "RSA", "kid": "rsa-1", "n": "!!", "e": "AQAB"}
    assert reason(identity.token(claims), KeySet((broken,))) == (
        "rejected-algorithm"
    )


@pytest.mark.req("PK-ACC-013", "PK-TEST-006")
def test_bad_signatures() -> None:
    claims = identity.claims()
    token = identity.token(claims)
    head, body, signature = token.split(".")
    flipped = signature[:-4] + ("AAAA" if signature[-4:] != "AAAA" else "BBBB")
    assert reason(f"{head}.{body}.{flipped}") == "bad-signature"
    other = b64(json.dumps(identity.claims(sub="mallory")).encode())
    assert reason(f"{head}.{other}.{signature}") == "bad-signature"
    assert reason(f"{head}.{body}.") == "bad-signature"
    # A foreign key with a known key ID.
    foreign = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    assert reason(identity.token(claims, key=foreign)) == "bad-signature"
    stranger = ec.generate_private_key(ec.SECP256R1())
    assert reason(identity.token(claims, "ES256", key=stranger)) == (
        "bad-signature"
    )
    # A signature of one algorithm presented as another.
    pss = identity.token(claims, "PS256")
    relabelled = handmade(
        {"alg": "RS256", "typ": "JWT", "kid": "rsa-1"}, claims
    ).rsplit(".", 1)[0]
    assert reason(relabelled + "." + pss.split(".")[2]) == "bad-signature"


@pytest.mark.req("PK-ACC-036", "PK-TEST-006")
def test_key_selection() -> None:
    claims = identity.claims()
    assert reason(identity.token(claims, kid="rotated")) == "unknown-key"
    assert reason(identity.token(claims), KeySet()) == "unknown-key"
    # Without a key ID only an unambiguous key is used.
    only = KeySet((identity.public_jwk(identity.rsa_key(), None),))
    assert VERIFIER.verify(identity.token(claims, kid=None), only) == claims
    assert VERIFIER.verify(identity.token(claims, "ES256", kid=None), KEYS)
    two = KeySet(
        (
            identity.public_jwk(identity.rsa_key(), "a"),
            identity.public_jwk(identity.rsa_key(1), "b"),
        )
    )
    assert reason(identity.token(claims, kid=None), two) == "invalid-token"
    assert reason(identity.token(claims, kid=None), KeySet()) == "invalid-token"
    twice = KeySet((KEYS.keys[0], KEYS.keys[0]))
    assert reason(identity.token(claims), twice) == "rejected-algorithm"
    odd = KeySet(("not a key", KEYS.keys[0]))  # type: ignore[arg-type]
    assert VERIFIER.verify(identity.token(claims), odd) == claims


@pytest.mark.req("PK-ACC-036", "PK-TEST-006")
def test_header_parameters_that_name_a_key_are_never_used() -> None:
    """``jku``, ``x5u``, ``jwk``, ``x5c`` (review F-16): a token signed
    by a foreign key that brings its own key is not verified with it."""
    foreign = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    own = identity.public_jwk(foreign, "rsa-1")
    for headers in (
        {"jwk": own},
        {"jku": "https://evil.test/keys"},
        {"x5u": "https://evil.test/cert"},
        {"x5c": ["MIIB"]},
    ):
        token = identity.token(identity.claims(), key=foreign, headers=headers)
        assert reason(token) == "bad-signature", headers
        valid = identity.token(identity.claims(), headers=headers)
        assert VERIFIER.verify(valid, KEYS)["sub"] == "alice"
    for crit in (["exp"], ["b64"], [], "exp"):
        token = identity.token(identity.claims(), headers={"crit": crit})
        assert reason(token) == "invalid-token", crit


@pytest.mark.req("PK-ACC-013", "PK-SEC-004")
def test_malformed_and_oversized_tokens() -> None:
    claims = identity.claims()
    good = identity.token(claims)
    head, body, signature = good.split(".")
    for token in (
        "",
        "abc",
        "a.b",
        "a.b.c.d",
        f"{head}.{body}",
        f"!!.{body}.{signature}",
        f"{b64(b'[1]')}.{body}.{signature}",
        f"{b64(b'{')}.{body}.{signature}",
        "..",
        5,
        None,
        b"bytes",
    ):
        assert reason(token) == "invalid-token", token  # type: ignore[arg-type]
    array = jwt.api_jws.encode(
        b"[1,2]",
        identity.rsa_key(),
        algorithm="RS256",
        headers={"kid": "rsa-1"},
    )
    assert reason(array) == "invalid-token"
    kid_number = handmade({"alg": "RS256", "kid": 5}, claims, b"x")
    assert reason(kid_number) == "invalid-token"
    huge = identity.token(identity.claims(padding="x" * 1048576))
    assert len(huge) > 1048576
    assert reason(huge) == "invalid-token"
    # No text of a library or of the token is in the exception.
    for token in ("a.b.c", f"{head}.{body}.AAAA", huge):
        with pytest.raises(TokenRejected) as caught:
            VERIFIER.verify(token, KEYS)
        assert str(caught.value) in (
            "invalid-token",
            "bad-signature",
            "rejected-algorithm",
            "unknown-key",
        )
        assert caught.value.__cause__ is None
