"""Principal, authenticator chain, proxy headers, and the x509
mapping (WP5-02; PK-ACC-012, -015, -035, -037, -039)."""

from __future__ import annotations

import itertools

import pytest

from fakes.context import services
from processkit.core.ports import Principal
from processkit.server.auth import chain, proxy, x509
from processkit.server.auth import principal as principals
from processkit.server.auth.chain import Accepted, Rejected, RequestFacts
from processkit.server.auth.principal import ANONYMOUS, PeerFacts
from processkit.server.settings import ServerSettings

S = services()
PRINCIPAL = S.schemas.validator(
    "https://schemas.projectious.work/processkit/v1/"
    "access-control/principal.schema.json"
)
NOW = 1794355200.0


def peer(*facts):
    """Peer facts of a certificate that is valid at ``NOW``, unless
    the validity bounds are given."""
    padded = [*facts, (), (), False, False][: max(4, len(facts))]
    padded[: len(facts)] = facts
    if len(padded) == 4:
        padded += [NOW - 10, NOW + 10]
    return PeerFacts(*padded)


SETTINGS = ServerSettings(
    authenticators=("trusted-proxy", "oidc"), proxy_names=("proxy-p",)
)
PROXY_PEER = peer(("proxy-p",), (), False, True)


@pytest.mark.req("PK-ACC-037")
def test_principals_are_normalized_and_bounded() -> None:
    made = principals.make("oidc", "alice", ["b", "a", "é", "b", "Z"])
    assert made == Principal("alice", ("Z", "a", "b", "é"), "oidc")
    PRINCIPAL.validate(made.to_json())
    PRINCIPAL.validate(ANONYMOUS.to_json())
    assert ANONYMOUS.to_json() == {
        "user": "system:anonymous",
        "groups": ["system:unauthenticated"],
        "authenticator": "anonymous",
    }
    assert principals.make("x509", "u" * 256, []).user == "u" * 256
    for user, groups in (
        ("", []),
        ("u" * 257, []),
        ("a\nb", []),
        ("a\x00", []),
        ("a\x7f", []),
        (5, []),
        (None, []),
        ("alice", [""]),
        ("alice", ["g" * 257]),
        ("alice", ["a\tb"]),
        ("alice", [7]),
        ("alice", ["\ud800"]),
    ):
        with pytest.raises(principals.InvalidIdentifier):
            principals.make("oidc", user, groups)
    assert principals.limit_identity(made) == ("oidc", "alice")


def _fixed(outcome):
    return lambda facts, time: outcome


ACCEPT = Accepted(Principal("alice", (), "oidc"))
OTHER = Accepted(Principal("ci-bot", ("ops",), "x509"))
REJECT = Rejected("expired")
REJECT_2 = Rejected("missing-user")
OUTCOMES = (ACCEPT, OTHER, REJECT, REJECT_2, None)


@pytest.mark.req("PK-ACC-012", "PK-ACC-035")
@pytest.mark.parametrize("anonymous", [False, True])
@pytest.mark.parametrize("length", [1, 2, 3])
def test_every_combination_of_accept_reject_abstain(
    length: int, anonymous: bool
) -> None:
    for outcomes in itertools.product(OUTCOMES, repeat=length):
        found = chain.authenticate(
            [_fixed(outcome) for outcome in outcomes],
            RequestFacts(),
            NOW,
            anonymous,
        )
        accepts = [o for o in outcomes if isinstance(o, Accepted)]
        rejects = [o for o in outcomes if isinstance(o, Rejected)]
        if accepts:
            # The first accept wins, also after a reject.
            assert found == accepts[0]
        elif rejects:
            # An invalid credential is never served as anonymous.
            assert found == rejects[0]
        elif anonymous:
            assert found == Accepted(ANONYMOUS)
        else:
            assert found == Rejected("no-credential")


@pytest.mark.req("PK-ACC-035")
def test_the_chain_fails_closed() -> None:
    def broken(facts, time):
        raise RuntimeError("secret token text")

    assert chain.authenticate([broken], RequestFacts(), NOW, True) == Rejected(
        "invalid-token"
    )
    odd = chain.authenticate(
        [_fixed(Rejected("some library text"))], RequestFacts(), NOW, True
    )
    assert odd == Rejected("invalid-token")
    assert chain.authenticate(
        [_fixed("yes")], RequestFacts(), NOW, True
    ) == Rejected("invalid-token")
    assert chain.authenticate([], RequestFacts(), NOW, False) == Rejected(
        "no-credential"
    )
    stripped = RequestFacts(stripped=True)
    assert chain.authenticate([_fixed(None)], stripped, NOW, False) == Rejected(
        "untrusted-proxy-header"
    )
    assert chain.authenticate([_fixed(None)], stripped, NOW, True) == Accepted(
        ANONYMOUS
    )
    assert set(chain.REASONS) == {
        "no-credential",
        "invalid-token",
        "expired",
        "not-yet-valid",
        "wrong-audience",
        "wrong-issuer",
        "bad-signature",
        "rejected-algorithm",
        "missing-user",
        "untrusted-proxy-header",
    }


HEADERS = (
    ("x-remote-user", "ci-bot"),
    ("x-remote-group", "ops"),
    ("accept", "application/json"),
)


@pytest.mark.req("PK-ACC-015", "PK-ACC-039")
@pytest.mark.parametrize(
    "peer",
    [
        None,
        peer(("other",), (), True, False),
        peer(("other",), (), True, True),
        peer(("proxy-p", "other"), (), False, True),
        peer((), (), False, True),
        peer(("proxy-p",), (), True, False),
        peer(("Proxy-P",), (), False, True),
    ],
)
def test_identity_headers_are_removed_from_other_connections(peer) -> None:
    for headers in (
        HEADERS,
        (("X-REMOTE-USER", "ci-bot"), ("X-Remote-Group", "ops")),
        (
            ("x-remote-user", "a"),
            ("x-remote-user", "b"),
            ("x-remote-group", "g"),
            ("x-remote-group", ""),
        ),
    ):
        facts = proxy.strip(headers, peer, SETTINGS)
        assert facts.stripped is True
        assert [name for name, _ in facts.headers] == [
            name for name, _ in headers if "remote" not in name.lower()
        ]
        assert proxy.authenticator(SETTINGS)(facts, NOW) is None
    clean = proxy.strip((("accept", "x"),), peer, SETTINGS)
    assert clean.stripped is False and clean.headers == (("accept", "x"),)


@pytest.mark.req("PK-ACC-015")
def test_headers_are_removed_whatever_the_chain_is() -> None:
    """Also when ``trusted-proxy`` is not listed at all."""
    settings = ServerSettings(
        authenticators=("oidc",), proxy_names=("proxy-p",)
    )
    facts = proxy.strip(HEADERS, PROXY_PEER, settings)
    assert facts.stripped and facts.headers == (("accept", "application/json"),)


@pytest.mark.req("PK-ACC-039")
def test_a_configured_proxy_asserts_user_and_groups() -> None:
    run = proxy.authenticator(SETTINGS)

    def outcome(*headers):
        return run(proxy.strip(headers, PROXY_PEER, SETTINGS), NOW)

    assert outcome(*HEADERS) == Accepted(
        Principal("ci-bot", ("ops",), "trusted-proxy")
    )
    # One group per header line; a value is not split at commas.
    many = outcome(
        ("x-remote-user", "ci-bot"),
        ("x-remote-group", "ops, release"),
        ("x-remote-group", "admins"),
        ("x-remote-group", "admins"),
    )
    assert many == Accepted(
        Principal("ci-bot", ("admins", "ops, release"), "trusted-proxy")
    )
    assert outcome(("x-remote-user", "solo")) == Accepted(
        Principal("solo", (), "trusted-proxy")
    )
    for headers in (
        (),
        (("x-remote-group", "ops"),),
        (("x-remote-user", ""),),
        (("x-remote-user", "a"), ("x-remote-user", "a")),
    ):
        assert outcome(*headers) == Rejected("missing-user")
    assert outcome(("x-remote-user", "a"), ("x-remote-group", "")) == Rejected(
        "invalid-token"
    )
    assert outcome(("x-remote-user", "u" * 257)) == Rejected("invalid-token")
    utf8 = "zürich".encode().decode("latin-1")
    assert outcome(("x-remote-user", utf8)) == Accepted(
        Principal("zürich", (), "trusted-proxy")
    )
    assert outcome(("x-remote-user", "caf\xe9")) == Rejected("invalid-token")
    custom = ServerSettings(
        authenticators=("trusted-proxy",),
        proxy_names=("proxy-p",),
        proxy_user_header="X-User",
        proxy_group_header="X-Team",
    )
    facts = proxy.strip(
        (("x-user", "dora"), ("X-TEAM", "t"), ("x-remote-user", "ci-bot")),
        PROXY_PEER,
        custom,
    )
    assert proxy.authenticator(custom)(facts, NOW) == Accepted(
        Principal("dora", ("t",), "trusted-proxy")
    )
    other = proxy.strip(
        (("x-user", "dora"), ("x-remote-user", "ci-bot")), None, custom
    )
    assert other.headers == (("x-remote-user", "ci-bot"),)


@pytest.mark.req("PK-ACC-015", "PK-ACC-035")
def test_journey_4_a_valid_token_wins_after_the_removal() -> None:
    """Step 4: spoofed headers plus a valid token give the token's
    principal, never the header's."""
    alice = Accepted(Principal("alice", ("engineering@example.com",), "oidc"))

    def oidc(facts, time):
        return alice if facts.values("authorization") else None

    authenticators = [proxy.authenticator(SETTINGS), oidc]
    spoofed = (*HEADERS, ("authorization", "Bearer x"))
    facts = proxy.strip(spoofed, None, SETTINGS)
    assert chain.authenticate(authenticators, facts, NOW, False) == alice
    facts = proxy.strip(HEADERS, None, SETTINGS)
    assert chain.authenticate(authenticators, facts, NOW, False) == Rejected(
        "untrusted-proxy-header"
    )
    facts = proxy.strip(HEADERS, peer(("other",), (), False, True), SETTINGS)
    assert chain.authenticate(authenticators, facts, NOW, False) == Rejected(
        "untrusted-proxy-header"
    )
    facts = proxy.strip(HEADERS, PROXY_PEER, SETTINGS)
    assert chain.authenticate(authenticators, facts, NOW, False) == Accepted(
        Principal("ci-bot", ("ops",), "trusted-proxy")
    )
    facts = proxy.strip((("accept", "x"),), PROXY_PEER, SETTINGS)
    assert chain.authenticate(authenticators, facts, NOW, False) == Rejected(
        "missing-user"
    )


@pytest.mark.req("PK-ACC-014", "PK-ACC-038")
def test_the_x509_mapping() -> None:
    run = x509.authenticator()

    def outcome(peer):
        return run(RequestFacts(peer=peer), NOW)

    assert outcome(None) is None
    assert outcome(peer(("proxy-p",), (), False, True)) is None
    assert outcome(
        peer(("ci-bot",), ("ops", "release", "ops"), True, False)
    ) == Accepted(Principal("ci-bot", ("ops", "release"), "x509"))
    assert outcome(peer(("a", "b"), (), True)) == Rejected("missing-user")
    assert outcome(peer((), ("ops",), True)) == Rejected("missing-user")
    assert outcome(peer(("u" * 300,), (), True)) == Rejected("invalid-token")
    expired = peer(("ci-bot",), (), True, False, NOW - 10, NOW - 1)
    assert outcome(expired) == Rejected("invalid-token")
    future = peer(("ci-bot",), (), True, False, NOW + 1, NOW + 10)
    assert outcome(future) == Rejected("invalid-token")


@pytest.mark.req("PK-ACC-014", "PK-ACC-046")
def test_dr_07_defaults_fail_closed() -> None:
    """Delta review DR-07: peer facts without validity bounds are
    valid at no time, and the allow-all policy serves only the local
    principal."""
    from processkit.adapters.access_local import LocalAccess

    bare = PeerFacts(("ci-bot",), ("ops",), True, False)
    assert not bare.not_before <= NOW <= bare.not_after
    assert x509.authenticator()(RequestFacts(peer=bare), NOW) == Rejected(
        "invalid-token"
    )
    policy = LocalAccess()
    assert policy.access_set(Principal("tester"), []).digest
    for authenticator in ("oidc", "x509", "trusted-proxy", "anonymous"):
        with pytest.raises(ValueError):
            policy.access_set(Principal("alice", (), authenticator), [])


@pytest.mark.req("PK-ACC-015", "PK-ACC-039", "PK-ACC-035")
@pytest.mark.parametrize(
    "order", [("x509", "trusted-proxy"), ("trusted-proxy", "x509")]
)
def test_v_08_one_ca_in_both_bundles_follows_the_chain(order) -> None:
    """Verification round 1, V-08 (open owner decision): with one CA
    in both bundles the chain of PK-ACC-035 decides. The first
    authenticator that accepts defines the principal, so a proxy
    certificate whose identity headers are missing or invalid is
    accepted by ``x509`` as its own subject."""
    settings = ServerSettings(authenticators=order, proxy_names=("proxy-p",))
    both = peer(("proxy-p",), ("ops",), True, True)
    by_name = {
        "x509": x509.authenticator(),
        "trusted-proxy": proxy.authenticator(settings),
    }
    authenticators = [by_name[name] for name in order]
    own = Accepted(Principal("proxy-p", ("ops",), "x509"))

    def outcome(*headers, anonymous=False):
        facts = proxy.strip(headers, both, settings)
        return chain.authenticate(authenticators, facts, NOW, anonymous)

    asserted = Accepted(Principal("ci-bot", ("ops",), "trusted-proxy"))
    assert outcome(*HEADERS) == (own if order[0] == "x509" else asserted)
    invalid = [
        (),
        (("x-remote-user", ""),),
        (("x-remote-user", "a"), ("x-remote-user", "b")),
        (("x-remote-user", "u" * 257),),
        (("x-remote-user", "caf\xe9"),),
        (("x-remote-user", "a"), ("x-remote-group", "")),
    ]
    for headers in invalid:
        for anonymous in (False, True):
            assert outcome(*headers, anonymous=anonymous) == own, headers
    # Without ``x509`` in the chain the rejection of the proxy
    # authenticator stands, also with anonymous access on.
    alone = [by_name["trusted-proxy"]]
    for headers in invalid:
        facts = proxy.strip(headers, both, settings)
        found = chain.authenticate(alone, facts, NOW, True)
        assert isinstance(found, Rejected), headers
        assert found.reason in ("missing-user", "invalid-token")
    # Another certificate of the same CA is an ordinary x509 client.
    other = peer(("other",), ("ops",), True, True)
    facts = proxy.strip(HEADERS, other, settings)
    assert facts.stripped is True
    assert chain.authenticate(authenticators, facts, NOW, False) == Accepted(
        Principal("other", ("ops",), "x509")
    )


@pytest.mark.req("PK-ACC-012", "PK-ACC-037")
def test_v_09_names_with_the_prefix_system_are_ordinary_names() -> None:
    """Verification round 1, V-09 (open owner decision):
    access-control@v1 reserves no prefix, so an authenticator may
    assert a user or group that starts with ``system:``; the
    principal keeps its own authenticator."""
    made = principals.make("oidc", "system:anonymous", [])
    assert made == Principal("system:anonymous", (), "oidc")
    assert made != ANONYMOUS
    grouped = principals.make("oidc", "alice", ["system:unauthenticated"])
    assert grouped.groups == ("system:unauthenticated",)
    cert = peer(("system:anonymous",), ("system:masters",), True, False)
    assert x509.authenticator()(RequestFacts(peer=cert), NOW) == Accepted(
        Principal("system:anonymous", ("system:masters",), "x509")
    )
    run = proxy.authenticator(SETTINGS)
    headers = (
        ("x-remote-user", "system:anonymous"),
        ("x-remote-group", "system:unauthenticated"),
    )
    facts = proxy.strip(headers, PROXY_PEER, SETTINGS)
    assert run(facts, NOW) == Accepted(
        Principal(
            "system:anonymous", ("system:unauthenticated",), "trusted-proxy"
        )
    )


@pytest.mark.req("PK-ACC-014", "PK-ACC-039", "PK-ACC-037")
def test_x_02_the_group_bound_names_its_cause_for_x509_and_proxy() -> None:
    """Verification round 3, X-02: x509 subject O values and proxy
    group header lines share the bound of the principal."""
    limit = principals.MAX_GROUPS
    groups = tuple(f"g{n:04d}" for n in range(limit + 1))
    run = x509.authenticator()
    assert run(RequestFacts(peer=peer(("ci-bot",), groups, True)), NOW) == (
        Rejected("invalid-token", chain.TOO_MANY_GROUPS)
    )
    fits = run(RequestFacts(peer=peer(("ci-bot",), groups[:limit], True)), NOW)
    assert isinstance(fits, Accepted)
    headers = (
        ("x-remote-user", "ci-bot"),
        *(("x-remote-group", group) for group in groups),
    )
    by_proxy = proxy.authenticator(SETTINGS)(
        proxy.strip(headers, PROXY_PEER, SETTINGS), NOW
    )
    assert by_proxy == Rejected("invalid-token", "too-many-groups")
    # The chain keeps the cause of a known reason.
    assert chain.authenticate(
        [_fixed(by_proxy)], RequestFacts(), NOW, False
    ) == Rejected("invalid-token", "too-many-groups")
