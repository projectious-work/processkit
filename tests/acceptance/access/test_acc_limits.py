"""access-control@v1 J11: per-principal and per-server request limits.

The concurrency half of the journey needs "slow requests", for which the
contract defines no black-box trigger; see DEFERRED-p5.md.
"""

from __future__ import annotations

import helpers_access as ha
import helpers_part1 as h1
import pytest

LIMITS = {"limits": {"principal-requests-per-minute": 5,
                     "server-requests-per-minute": 8}}


def message(index: int) -> dict:
    return {"jsonrpc": "2.0", "id": index, "method": "tools/call",
            "params": {"name": "list",
                       "arguments": {"kind": "Standard"}}}


def served(reply, index: int) -> None:
    assert reply.status == 200, (index, reply.status, reply.text[:300])
    response = ha.decode_rpc(reply, index)
    assert "error" not in response, response


def limited(server, reply, code: str, mark: int) -> None:
    ha.rejection(reply, 429, code)
    retry = reply.all("Retry-After")
    assert len(retry) == 1 and retry[0].isdigit(), reply.headers
    assert 1 <= int(retry[0]) <= 60
    ha.absent(reply.text, "eng-std", "eng-secret", "fin-std")
    records = server.wait_records(mark, code)
    assert len(records) == 1, records
    ha.log_record(records[0], "warning")
    assert "principal" in records[0]["fields"], records[0]


@pytest.mark.req("PK-ACC-033", "PK-ACC-034", "PK-ACC-051",
                 "access-control/J11")
def test_principal_and_server_rate_limits(cli, fx, config, issuer):
    with ha.serve(cli, fx.repo, ha.merged(config, LIMITS)) as server:
        a, b = ha.alice(server, issuer), ha.ci_bot(server)
        # A: five requests are served, the 6th and 7th are rejected.
        for index in range(1, 6):
            served(a.post(message(index)), index)
        for index in (6, 7):
            mark = server.mark()
            limited(server, a.post(message(index)), ha.PRINCIPAL_LIMIT,
                    mark)
        assert ha.exchange(server, "GET", "/healthz").status == 200
        # B: the server has accepted 5, then 6 and 7.
        for index in (1, 2):
            served(b.post(message(index)), index)
        # A rejected request does not count: B's next one is the 8th.
        served(b.post(message(3)), 3)
        mark = server.mark()
        limited(server, b.post(message(4)), ha.SERVER_LIMIT, mark)
        # Unauthenticated endpoints are answered and never counted.
        for _ in range(12):
            assert ha.exchange(server, "GET", "/healthz").status == 200
            assert ha.exchange(server, "GET",
                               ha.METADATA_PATH).status == 200
        ha.unauthenticated(ha.Mcp(server).post(message(1)))
        token = issuer.token("alice", [ha.ENG_GROUP], exp=-120)
        ha.unauthenticated(ha.Mcp(server, token=token).post(message(1)))


@pytest.mark.req("PK-ACC-033", "PK-ACC-051")
def test_a_principal_is_its_authenticator_and_user(cli, fx, pki, config,
                                                   issuer):
    """Limits are per principal (authenticator and user identifier):
    one user's exhausted limit does not reject another user, another
    token of the same user shares it, and the same name asserted by
    another authenticator is another principal."""
    doc = ha.merged(config, {
        "limits": {"principal-requests-per-minute": 2}})
    with ha.serve(cli, fx.repo, doc) as server:
        a = ha.alice(server, issuer)
        for index in (1, 2):
            served(a.post(message(index)), index)
        ha.rejection(a.post(message(3)), 429, ha.PRINCIPAL_LIMIT)
        again = ha.oidc(server, issuer, "alice", "another-group")
        ha.rejection(again.post(message(1)), 429, ha.PRINCIPAL_LIMIT)
        served(ha.oidc(server, issuer, "bob").post(message(1)), 1)
        by_cert = ha.Mcp(server, cert=pki.client("alice"))
        served(by_cert.post(message(1)), 1)


@pytest.mark.req("PK-ACC-051", "PK-ACC-035")
def test_anonymous_requests_share_one_principal(cli, fx, config):
    doc = ha.merged(config, {
        "auth": {"anonymous": True},
        "limits": {"principal-requests-per-minute": 2}})
    with ha.serve(cli, fx.repo, doc) as server:
        for index in (1, 2):
            served(ha.Mcp(server).post(message(index)), index)
        ha.rejection(ha.Mcp(server).post(message(3)), 429,
                     ha.PRINCIPAL_LIMIT)


@pytest.mark.req("PK-ACC-034", "PK-SEC-019", "access-control/J11")
@pytest.mark.parametrize("key", ["principal-requests-per-minute",
                                 "principal-concurrent-requests",
                                 "server-requests-per-minute"])
def test_project_configuration_cannot_set_a_limit(cli, fx, config, key):
    """Interim reading: a limit key in ``processkit.toml`` fails with
    ``cli.config-forbidden-key`` (security@v1 PK-SEC-019); journey J11
    and interfaces.yaml name ``cli.config-unknown-key``."""
    h1.append_toml(fx.repo, f"\n[limits]\n{key} = 1\n")
    ha.refused(cli, fx.repo, config).has("cli.config-forbidden-key", 1)
