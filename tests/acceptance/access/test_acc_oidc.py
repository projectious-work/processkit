"""access-control@v1 J2: the ``oidc`` authenticator rejects invalid
tokens (PK-TEST-006), acts as an OAuth protected resource, and reads the
user and groups from the configured claims."""

from __future__ import annotations

import re

import helpers_access as ha
import pytest

LIST = {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
        "params": {"name": "list", "arguments": {"kind": "Standard"}}}

# Journey J2, in its order: label, token options (None: no token).
INVALID = [
    ("no token", None),
    ("expired", {"exp": -120}),
    ("not yet valid", {"nbf": 120}),
    ("another audience", {"aud": "https://other.test/mcp"}),
    ("another issuer", {"iss": "https://other-issuer.test"}),
    ("invalid signature", {"tamper": True}),
    ("HS256", {"alg": "HS256"}),
    ("no sub claim", {"sub": None}),
    ("groups is a number", {"groups": 7}),
]


@pytest.fixture
def oidc_only(cli, fx, pki, issuer):
    doc = ha.base_config(pki, issuer, authenticators=("oidc",))
    with ha.serve(cli, fx.repo, doc) as found:
        yield found


def token_for(issuer, options):
    if options is None:
        return None
    options = dict(options)
    groups = options.pop("groups", [ha.ENG_GROUP])
    sub = options.pop("sub", "alice")
    return issuer.token(sub, groups, **options)


def challenge(reply) -> str:
    found = reply.all("WWW-Authenticate")
    assert len(found) == 1, reply.headers
    assert found[0].startswith("Bearer"), found
    match = re.search(r'resource_metadata="([^"]*)"', found[0])
    assert match and match.group(1) == ha.METADATA_URL, found
    return found[0]


def principal_of(server, mark) -> dict:
    """The principal in the decision records written after ``mark``."""
    records = server.wait_records(mark, "access.decision")
    found = {ha.hm.jcs(ha.access_record(r)["fields"]["principal"])
             for r in records}
    assert len(found) == 1, found
    return records[0]["fields"]["principal"]


@pytest.mark.req("PK-ACC-012", "PK-ACC-013", "PK-ACC-016", "PK-ACC-036",
                 "PK-ACC-055", "PK-TEST-006", "access-control/J2")
def test_every_invalid_token_gets_the_same_401(oidc_only, issuer, fx):
    bodies, tokens = [], []
    for label, options in INVALID:
        token = token_for(issuer, options)
        mark = oidc_only.mark()
        reply = ha.Mcp(oidc_only, token=token).post(LIST)
        ha.unauthenticated(reply)
        header = challenge(reply)
        if token is not None:
            tokens.append(token)
            assert 'error="invalid_token"' in header, (label, header)
        for doc in fx.docs.values():
            ha.absent(reply.text, doc["metadata"]["name"])
        ha.absent(reply.text, '"items"', '"count"')
        records = oidc_only.wait_records(mark, ha.UNAUTHENTICATED)
        assert len(records) == 1, (label, records)
        ha.log_record(records[0], "warning")
        assert records[0]["fields"]["reason"] in ha.REASONS, records
        assert not oidc_only.since(mark, "access.decision"), label
        bodies.append(reply.body)
    assert len(set(bodies)) == 1, bodies
    for token in tokens:
        ha.absent(oidc_only.stderr, token, token.split(".")[2])


@pytest.mark.req("PK-ACC-013", "PK-ACC-055", "access-control/J2")
def test_protected_resource_metadata(oidc_only, issuer):
    reply = ha.exchange(oidc_only, "GET", ha.METADATA_PATH)
    assert reply.status == 200, reply.text
    assert (reply.header("Content-Type") or "").startswith(
        "application/json")
    doc = reply.json()
    assert doc["resource"] == ha.AUDIENCE
    assert doc["authorization_servers"] == [issuer.url]
    assert doc["bearer_methods_supported"] == ["header"]
    ha.check_headers(reply)


@pytest.mark.req("PK-ACC-055")
def test_no_metadata_and_no_challenge_without_oidc(cli, fx, pki):
    doc = ha.base_config(pki, authenticators=("x509",))
    with ha.serve(cli, fx.repo, doc) as server:
        reply = ha.exchange(server, "GET", ha.METADATA_PATH)
        ha.rejection(reply, 404, ha.UNKNOWN_PATH)
        ha.unauthenticated(ha.Mcp(server).post(LIST))


@pytest.mark.req("PK-ACC-013", "PK-ACC-036", "PK-ACC-037",
                 "access-control/J2")
def test_string_groups_claim_is_one_group(oidc_only, issuer):
    client = ha.Mcp(oidc_only,
                    token=issuer.token("alice", ha.ENG_GROUP))
    mark = oidc_only.mark()
    assert client.listed() == ["eng-std"]
    assert principal_of(oidc_only, mark) == {
        "user": "alice", "groups": [ha.ENG_GROUP],
        "authenticator": "oidc"}


@pytest.mark.req("PK-ACC-036", "PK-ACC-043")
@pytest.mark.parametrize("options", [
    {"exp": -30}, {"nbf": 30},
    {"aud": ["https://other.test/mcp", ha.AUDIENCE]},
    {"alg": "PS256"}, {"alg": "ES256"},
], ids=["expired-within-skew", "nbf-within-skew", "audience-array",
        "ps256", "es256"])
def test_tokens_within_the_contract_are_accepted(oidc_only, issuer,
                                                 options):
    """60 seconds of clock skew for expiry and not-before; ``aud`` may
    be an array that contains the audience; listed algorithms."""
    token = issuer.token("alice", [ha.ENG_GROUP], **options)
    assert ha.Mcp(oidc_only, token=token).listed() == ["eng-std"]


@pytest.mark.req("PK-ACC-013", "PK-ACC-036", "PK-TEST-006")
@pytest.mark.parametrize("options", [
    {"alg": "none"}, {"sub": ""}, {"groups": [1, 2]},
    {"groups": {"a": 1}}, {"extra": {"sub": 5}},
    {"aud": ["https://other.test/mcp"]},
], ids=["alg-none", "empty-sub", "groups-of-numbers", "groups-object",
        "numeric-sub", "audience-array-without-it"])
def test_other_invalid_tokens_are_rejected(oidc_only, issuer, options):
    token = token_for(issuer, options)
    ha.unauthenticated(ha.Mcp(oidc_only, token=token).post(LIST))


@pytest.mark.req("PK-ACC-036", "PK-ACC-037", "PK-ACC-034")
def test_configured_claims_and_sorted_unique_groups(cli, fx, pki,
                                                    issuer):
    doc = ha.base_config(pki, issuer, authenticators=("oidc",))
    doc["auth"]["oidc"].update(
        {"user-claim": "email", "groups-claim": "roles"})
    with ha.serve(cli, fx.repo, doc) as server:
        token = issuer.token("ignored-sub", ["ignored-group"], extra={
            "email": "alice@example.com",
            "roles": ["zeta", ha.ENG_GROUP, "Alpha", "zeta"]})
        mark = server.mark()
        assert ha.Mcp(server, token=token).listed() == ["eng-std"]
        assert principal_of(server, mark) == {
            "user": "alice@example.com",
            "groups": sorted({"zeta", ha.ENG_GROUP, "Alpha"}),
            "authenticator": "oidc"}
        missing = issuer.token("alice", [ha.ENG_GROUP])
        ha.unauthenticated(ha.Mcp(server, token=missing).post(LIST))


@pytest.mark.req("PK-ACC-012", "PK-ACC-035")
def test_chain_order_and_first_accepting_authenticator(cli, fx, pki,
                                                       issuer):
    """The first authenticator that accepts defines the principal; a
    rejection by one authenticator does not stop a later one."""
    cert = pki.client("ci-bot", "ops")
    good = issuer.token("alice", [ha.ENG_GROUP])
    expired = issuer.token("alice", [ha.ENG_GROUP], exp=-120)
    with ha.serve(cli, fx.repo, ha.base_config(pki, issuer)) as server:
        both = ha.Mcp(server, token=good, cert=cert)
        assert both.listed() == ["eng-std"]
        fallback = ha.Mcp(server, token=expired, cert=cert)
        assert fallback.listed() == ha.ALL_STANDARDS
    swapped = ha.base_config(pki, issuer, authenticators=("x509", "oidc"))
    with ha.serve(cli, fx.repo, swapped) as server:
        both = ha.Mcp(server, token=good, cert=cert)
        assert both.listed() == ha.ALL_STANDARDS
        assert ha.Mcp(server, token=good).listed() == ["eng-std"]
