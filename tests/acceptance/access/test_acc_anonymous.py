"""access-control@v1 J5: anonymous access is off unless configured, and
an invalid credential is never served as anonymous (PK-TEST-006)."""

from __future__ import annotations

import helpers_access as ha
import pytest

LIST = {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
        "params": {"name": "list", "arguments": {"kind": "Standard"}}}
ANONYMOUS = {"user": "system:anonymous",
             "groups": ["system:unauthenticated"],
             "authenticator": "anonymous"}


@pytest.fixture
def open_server(cli, git, fx, config):
    """J5 step 2: anonymous access on, and a grant for ``eng-std``."""
    fx.add(ha.role("anonymous-reader",
                   ha.rule(["Standard"], names=["eng-std"])),
           ha.grant("anonymous-reads-one",
                    ha.group("system:unauthenticated"),
                    "anonymous-reader", "company"))
    git.commit_all(fx.repo, "anonymous grant")
    config["auth"]["anonymous"] = True
    with ha.serve(cli, fx.repo, config) as found:
        yield found


@pytest.mark.req("PK-ACC-012", "PK-ACC-035", "PK-TEST-006",
                 "access-control/J5")
@pytest.mark.parametrize("explicit", [False, True],
                         ids=["absent", "false"])
def test_anonymous_access_is_off_by_default(cli, fx, config, explicit):
    if explicit:
        config["auth"]["anonymous"] = False
    with ha.serve(cli, fx.repo, config) as server:
        mark = server.mark()
        ha.unauthenticated(ha.Mcp(server).post(LIST))
        assert not server.since(mark, "access.decision")


@pytest.mark.req("PK-ACC-012", "PK-ACC-020", "PK-ACC-021", "PK-ACC-035",
                 "PK-ACC-037", "PK-ACC-040", "access-control/J5")
def test_anonymous_principal_reads_only_what_its_group_is_granted(
        open_server):
    client = ha.Mcp(open_server)
    mark = open_server.mark()
    assert client.listed() == ["eng-std"]
    records = open_server.wait_records(mark, "access.decision", 3)
    for record in records:
        assert ha.access_record(record)["fields"]["principal"] == \
            ANONYMOUS
    assert client.has("eng-std", "engineering")
    assert not client.has("eng-secret", "engineering")
    assert not client.has("fin-std", "finance")


@pytest.mark.req("PK-ACC-012", "PK-ACC-035", "PK-TEST-006",
                 "access-control/J5")
def test_invalid_token_is_never_served_as_anonymous(open_server, issuer):
    expired = issuer.token("alice", [ha.ENG_GROUP], exp=-120)
    mark = open_server.mark()
    ha.unauthenticated(ha.Mcp(open_server, token=expired).post(LIST))
    assert not open_server.since(mark, "access.decision")


@pytest.mark.req("PK-ACC-012", "PK-ACC-035")
def test_authenticated_caller_is_not_anonymous(open_server, issuer):
    """A caller with a credential keeps its own groups: an anonymous
    principal belongs only to ``system:unauthenticated``, and nobody
    else belongs to it."""
    carol = ha.oidc(open_server, issuer, "carol")
    assert carol.listed() == []
