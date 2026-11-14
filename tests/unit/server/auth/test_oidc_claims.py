"""Bearer extraction and claim checks of the ``oidc`` authenticator
(WP5-09; PK-ACC-013, PK-ACC-036; baseline N-08; review F-16), with a
fake verifier and a settable request time."""

from __future__ import annotations

import pytest

from processkit.core.ports import KeySet, Principal, TokenRejected
from processkit.server.auth import oidc
from processkit.server.auth.chain import Accepted, Rejected, RequestFacts
from processkit.server.settings import ServerSettings

NOW = 1794355200.0
SETTINGS = ServerSettings(
    authenticators=("oidc",),
    oidc_issuer="https://id.test",
    oidc_audience="https://pk.test/mcp",
)
ALICE = Accepted(Principal("alice", ("engineering@example.com",), "oidc"))


def claims(**changes):
    made = {
        "iss": "https://id.test",
        "aud": "https://pk.test/mcp",
        "exp": NOW + 300,
        "sub": "alice",
        "groups": ["engineering@example.com"],
    }
    for key, value in changes.items():
        if value is ...:
            made.pop(key, None)
        else:
            made[key] = value
    return made


class Verifier:
    """Maps a token string to claims or to a rejection."""

    def __init__(self, table) -> None:
        self.table = table
        self.seen: list[tuple[str, KeySet]] = []

    def verify(self, token, keys):
        self.seen.append((token, keys))
        found = self.table[token]
        if callable(found):
            found = found(keys)
        if isinstance(found, str):
            raise TokenRejected(found)
        return found


class Keys:
    def __init__(self) -> None:
        self.first = KeySet(({"kid": "a"},))
        self.second = KeySet(({"kid": "a"}, {"kid": "b"}))
        self.refreshes = 0

    def load(self):
        return self.first

    def current(self):
        return self.first

    def refresh(self):
        self.refreshes += 1
        return self.second


def run(header, table, time=NOW, settings=SETTINGS, keys=None):
    lines = header if isinstance(header, tuple) else (header,)
    facts = RequestFacts(
        tuple(("authorization", line) for line in lines if line is not None)
    )
    verifier = Verifier(table)
    made = oidc.authenticator(settings, verifier, keys or Keys())
    return made(facts, time), verifier


def check(changed, time=NOW, settings=SETTINGS):
    return run("Bearer t0ken", {"t0ken": changed}, time, settings)[0]


@pytest.mark.req("PK-ACC-036", "PK-SEC-027")
def test_bearer_extraction() -> None:
    outcome, verifier = run(None, {})
    assert outcome is None and verifier.seen == []
    assert oidc.presented(RequestFacts()) is False
    for header in (
        "Bearer t0ken",
        "bearer t0ken",
        "BEARER   t0ken",
        " Bearer t0ken ",
    ):
        outcome, verifier = run(header, {"t0ken": claims()})
        assert outcome == ALICE, header
        assert verifier.seen[0][0] == "t0ken"
    for header in (
        "Basic dXNlcjpwYXNz",
        "Bearer",
        "Bearer ",
        "Bearer a b",
        "Bearer a,b",
        "Bearert0ken",
        "t0ken",
        "Bearer t0ken\x00",
        "",
    ):
        outcome, verifier = run(header, {"t0ken": claims()})
        assert outcome == Rejected("invalid-token"), header
        assert verifier.seen == []
        assert oidc.presented(RequestFacts((("authorization", header),)))
    # Several Authorization headers reject (review F-16).
    outcome, verifier = run(
        ("Bearer t0ken", "Bearer t0ken"), {"t0ken": claims()}
    )
    assert outcome == Rejected("invalid-token") and verifier.seen == []


@pytest.mark.req("PK-ACC-013", "PK-ACC-036")
def test_expiry_and_not_before_allow_60_seconds_of_skew() -> None:
    expired = claims(exp=NOW - 300)
    assert check(expired, NOW - 300 + 59) == ALICE
    assert check(expired, NOW - 300 + 59.999) == ALICE
    assert check(expired, NOW - 300 + 60) == Rejected("expired")
    assert check(expired, NOW - 300 + 61) == Rejected("expired")
    early = claims(nbf=NOW + 300)
    assert check(early, NOW + 300 - 61) == Rejected("not-yet-valid")
    assert check(early, NOW + 300 - 60) == ALICE
    assert check(early, NOW + 300 - 59) == ALICE
    assert check(claims(exp=NOW + 0.5, nbf=NOW - 0.5)) == ALICE


@pytest.mark.req("PK-ACC-013", "PK-ACC-036")
@pytest.mark.parametrize(
    ("changed", "reason"),
    [
        ({"aud": "https://other.test/mcp"}, "wrong-audience"),
        ({"aud": ["https://a.test", "https://b.test"]}, "wrong-audience"),
        ({"aud": []}, "wrong-audience"),
        ({"aud": "https://pk.test/mcp/"}, "wrong-audience"),
        ({"aud": ...}, "invalid-token"),
        ({"aud": 5}, "invalid-token"),
        ({"aud": ["https://pk.test/mcp", 5]}, "invalid-token"),
        ({"aud": {"https://pk.test/mcp": True}}, "invalid-token"),
        ({"iss": "https://evil.test"}, "wrong-issuer"),
        ({"iss": "https://id.test/"}, "wrong-issuer"),
        ({"iss": ...}, "invalid-token"),
        ({"iss": ["https://id.test"]}, "invalid-token"),
        ({"exp": ...}, "invalid-token"),
        ({"exp": str(NOW + 300)}, "invalid-token"),
        ({"exp": True}, "invalid-token"),
        ({"exp": None}, "invalid-token"),
        ({"exp": float("inf")}, "invalid-token"),
        ({"exp": float("nan")}, "invalid-token"),
        ({"nbf": "0"}, "invalid-token"),
        ({"nbf": False}, "invalid-token"),
        ({"sub": ...}, "missing-user"),
        ({"sub": ""}, "missing-user"),
        ({"sub": 7}, "missing-user"),
        ({"sub": ["alice"]}, "missing-user"),
        ({"sub": "a\nb"}, "invalid-token"),
        ({"sub": "u" * 257}, "invalid-token"),
        ({"groups": 5}, "invalid-token"),
        ({"groups": {"a": 1}}, "invalid-token"),
        ({"groups": ["a", 5]}, "invalid-token"),
        ({"groups": None}, "invalid-token"),
        ({"groups": [""]}, "invalid-token"),
        ({"groups": True}, "invalid-token"),
    ],
)
def test_claim_rejections(changed, reason: str) -> None:
    assert check(claims(**changed)) == Rejected(reason)


@pytest.mark.req("PK-ACC-036")
def test_accepted_claims() -> None:
    assert check(claims(aud=["https://x.test", "https://pk.test/mcp"])) == ALICE
    assert check(claims(groups=...)) == Accepted(Principal("alice", (), "oidc"))
    assert check(claims(groups="engineering@example.com")) == ALICE
    assert check(claims(groups=["b", "a", "b"])) == Accepted(
        Principal("alice", ("a", "b"), "oidc")
    )
    assert check(claims(exp=int(NOW) + 10)) == ALICE
    custom = ServerSettings(
        authenticators=("oidc",),
        oidc_issuer="https://id.test",
        oidc_audience="https://pk.test/mcp",
        oidc_user_claim="email",
        oidc_groups_claim="roles",
    )
    token = claims(email="alice@example.com", roles=["admin"])
    assert check(token, settings=custom) == Accepted(
        Principal("alice@example.com", ("admin",), "oidc")
    )
    assert check(claims(), settings=custom) == Rejected("missing-user")
    # The order of the checks: issuer, audience, expiry, not-before.
    wrong = claims(iss="https://evil.test", aud="x", exp=0, sub=...)
    assert check(wrong) == Rejected("wrong-issuer")
    assert check(claims(aud="x", exp=0, sub=...)) == Rejected("wrong-audience")
    assert check(claims(exp=0, sub=...)) == Rejected("expired")
    assert check("not-a-mapping-result") == Rejected("invalid-token")
    assert check(lambda keys: ["a", "list"]) == Rejected("invalid-token")


@pytest.mark.req("PK-ACC-013", "PK-ACC-036")
def test_verifier_reasons_and_the_refresh_on_an_unknown_key() -> None:
    for reason, logged in (
        ("invalid-token", "invalid-token"),
        ("rejected-algorithm", "rejected-algorithm"),
        ("bad-signature", "bad-signature"),
        ("something else", "invalid-token"),
    ):
        keys = Keys()
        outcome, _ = run("Bearer t0ken", {"t0ken": reason}, keys=keys)
        assert outcome == Rejected(logged)
        assert keys.refreshes == 0
    # Unknown key ID: refresh once, then verify with the new keys.
    keys = Keys()

    def rotated(given):
        return claims() if len(given.keys) == 2 else "unknown-key"

    outcome, verifier = run("Bearer t0ken", {"t0ken": rotated}, keys=keys)
    assert outcome == ALICE and keys.refreshes == 1
    assert [given for _, given in verifier.seen] == [keys.first, keys.second]
    keys = Keys()
    outcome, verifier = run("Bearer t0ken", {"t0ken": "unknown-key"}, keys=keys)
    assert outcome == Rejected("bad-signature")
    assert keys.refreshes == 1 and len(verifier.seen) == 2


@pytest.mark.req("PK-ACC-036")
def test_x_02_the_group_bound_is_a_named_cause() -> None:
    """Verification round 3, X-02: the groups claim is bounded at
    ``MAX_GROUPS`` distinct groups, a resource bound that the contract
    does not state (interim reading). A token above it is rejected with
    the contract's reason ``invalid-token`` and the cause
    ``too-many-groups`` for the log record."""
    from processkit.server.auth.principal import MAX_GROUPS

    assert MAX_GROUPS == 1024
    at = [f"g{n:04d}" for n in range(MAX_GROUPS)]
    found = check(claims(groups=at))
    assert isinstance(found, Accepted) and len(found.principal.groups) == 1024
    # Duplicates count once.
    assert isinstance(check(claims(groups=at + at[:10])), Accepted)
    over = check(claims(groups=[*at, "one-more"]))
    assert over == Rejected("invalid-token", "too-many-groups")
    # Every other invalid groups claim keeps the reason without a cause.
    assert check(claims(groups=[""])) == Rejected("invalid-token")
