"""access-control@v1 J4: the ``trusted-proxy`` authenticator; spoofed
identity headers are ignored (PK-TEST-006)."""

from __future__ import annotations

import helpers_access as ha
import pytest

LIST = {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
        "params": {"name": "list", "arguments": {"kind": "Standard"}}}
AS_CI_BOT = [("X-Remote-User", "ci-bot"), ("X-Remote-Group", "ops")]


@pytest.fixture
def proxied(cli, fx, pki, issuer):
    doc = ha.base_config(pki, issuer,
                         authenticators=("trusted-proxy", "oidc"))
    with ha.serve(cli, fx.repo, doc) as found:
        yield found


def proxy(pki):
    return pki.client("proxy-p")


def principals(server, mark) -> list[dict]:
    records = server.wait_records(mark, "access.decision")
    return [ha.access_record(r)["fields"]["principal"] for r in records]


@pytest.mark.req("PK-ACC-012", "PK-ACC-015", "PK-ACC-039",
                 "access-control/J4")
def test_proxy_asserts_user_and_groups(proxied, pki):
    client = ha.Mcp(proxied, cert=proxy(pki), headers=AS_CI_BOT)
    mark = proxied.mark()
    assert client.listed() == ha.ALL_STANDARDS
    for principal in principals(proxied, mark):
        assert principal == {"user": "ci-bot", "groups": ["ops"],
                             "authenticator": "trusted-proxy"}


@pytest.mark.req("PK-ACC-015", "PK-ACC-035", "PK-ACC-039", "PK-TEST-006",
                 "access-control/J4")
def test_spoofed_headers_without_a_proxy_are_not_identity(proxied, pki):
    direct = ha.Mcp(proxied, headers=AS_CI_BOT)
    ha.unauthenticated(direct.post(LIST))
    other = ha.Mcp(proxied, cert=pki.client("other"), headers=AS_CI_BOT)
    ha.unauthenticated(other.post(LIST))
    lower = ha.Mcp(proxied, headers=[("x-remote-user", "ci-bot"),
                                     ("x-remote-group", "ops")])
    ha.unauthenticated(lower.post(LIST))


@pytest.mark.req("PK-ACC-012", "PK-ACC-015", "PK-ACC-035", "PK-ACC-039",
                 "PK-TEST-006", "access-control/J4")
def test_spoofed_headers_next_to_a_token_do_not_change_the_principal(
        proxied, issuer):
    client = ha.alice(proxied, issuer, headers=AS_CI_BOT)
    mark = proxied.mark()
    assert client.listed() == ["eng-std"]
    assert client.context() == ["eng-std"]
    assert not client.has("fin-std", "finance")
    for principal in principals(proxied, mark):
        assert principal == {"user": "alice", "groups": [ha.ENG_GROUP],
                             "authenticator": "oidc"}


@pytest.mark.req("PK-ACC-015", "PK-ACC-039", "access-control/J4")
@pytest.mark.parametrize("headers", [
    [("X-Remote-Group", "ops")],
    [("X-Remote-User", ""), ("X-Remote-Group", "ops")],
    [("X-Remote-User", "ci-bot"), ("X-Remote-User", "ci-bot"),
     ("X-Remote-Group", "ops")],
], ids=["absent", "empty", "repeated"])
def test_proxy_request_without_exactly_one_user_is_rejected(
        proxied, pki, headers):
    client = ha.Mcp(proxied, cert=proxy(pki), headers=headers)
    ha.unauthenticated(client.post(LIST))


@pytest.mark.req("PK-ACC-039", "PK-ACC-037")
def test_one_group_per_header_line_without_comma_splitting(proxied, pki):
    headers = [("X-Remote-User", "ci-bot"), ("X-Remote-Group", "ops"),
               ("X-Remote-Group", "zeta,alpha"), ("X-Remote-Group", "ops")]
    client = ha.Mcp(proxied, cert=proxy(pki), headers=headers)
    mark = proxied.mark()
    assert client.listed() == ha.ALL_STANDARDS
    for principal in principals(proxied, mark):
        assert principal == {"user": "ci-bot",
                             "groups": ["ops", "zeta,alpha"],
                             "authenticator": "trusted-proxy"}


@pytest.mark.req("PK-ACC-039", "PK-ACC-034")
def test_configured_header_names_and_allowed_names(cli, fx, pki, issuer):
    doc = ha.base_config(pki, issuer,
                         authenticators=("trusted-proxy", "oidc"))
    doc["auth"]["trusted-proxy"].update({
        "allowed-names": ["proxy-q", "proxy-p"],
        "user-header": "X-Auth-User", "group-header": "X-Auth-Group"})
    named = [("x-auth-user", "ci-bot"), ("X-AUTH-GROUP", "ops")]
    with ha.serve(cli, fx.repo, doc) as server:
        for name in ("proxy-p", "proxy-q"):
            client = ha.Mcp(server, cert=pki.client(name), headers=named)
            assert client.listed() == ha.ALL_STANDARDS
        default = ha.Mcp(server, cert=proxy(pki), headers=AS_CI_BOT)
        ha.unauthenticated(default.post(LIST))
        spoof = ha.Mcp(server, headers=named)
        ha.unauthenticated(spoof.post(LIST))
