"""access-control@v1 J16: access decision records on the shared
server."""

from __future__ import annotations

import helpers_access as ha
import helpers_part1 as h1
import pytest

ALICE = {"user": "alice", "groups": [ha.ENG_GROUP],
         "authenticator": "oidc"}
READS = "Binding/engineering-reads-standards"


@pytest.fixture
def quiet(cli, fx, config):
    """The shared server started with ``--log-level error``."""
    with ha.serve(cli, fx.repo, config, "--log-level", "error") as found:
        yield found


def fields_of(records: list[dict]) -> list[dict]:
    return [r["fields"] for r in records]


@pytest.mark.req("PK-ACC-016", "PK-ACC-026", "PK-ACC-053",
                 "access-control/J16")
def test_get_writes_one_record_per_decided_item(quiet, issuer):
    token = issuer.token("alice", [ha.ENG_GROUP])
    a = ha.Mcp(quiet, token=token)
    mark = quiet.mark()
    assert a.has("eng-std", "engineering")
    quiet.wait_records(mark, "access.decision")
    found = ha.decisions(quiet.since(mark), verb="get", name="eng-std")
    assert fields_of(found) == [{
        "principal": ALICE, "verb": "get", "kind": "Standard",
        "namespace": "engineering", "name": "eng-std",
        "outcome": "allow", "binding": READS}]
    assert found[0]["level"] == "info"

    mark = quiet.mark()
    assert not a.has("nope", "engineering")
    quiet.wait_records(mark, "access.decision")
    found = ha.decisions(quiet.since(mark), name="nope")
    assert fields_of(found) == [{
        "principal": ALICE, "verb": "get", "kind": "Standard",
        "namespace": "engineering", "name": "nope", "outcome": "deny",
        "binding": None}]

    mark = quiet.mark()
    assert not a.has("eng-secret", "engineering")
    quiet.wait_records(mark, "access.decision")
    found = ha.decisions(quiet.since(mark), name="eng-secret")
    assert [f["outcome"] for f in fields_of(found)] == ["deny"]
    assert found[0]["fields"]["binding"] is None
    for text in (token, token.split(".")[2], token.split(".")[1]):
        ha.absent(quiet.stderr, text)


@pytest.mark.req("PK-ACC-026", "PK-ACC-053", "access-control/J16")
def test_list_writes_one_record_per_candidate_item(quiet, issuer):
    a = ha.alice(quiet, issuer)
    mark = quiet.mark()
    assert a.listed() == ["eng-std"]
    quiet.wait_records(mark, "access.decision", 3)
    found = ha.decisions(quiet.since(mark), verb="list", kind="Standard")
    by_name = {f["name"]: f for f in fields_of(found)}
    assert len(found) == 3 and sorted(by_name) == ha.ALL_STANDARDS
    assert by_name["eng-std"] == {
        "principal": ALICE, "verb": "list", "kind": "Standard",
        "namespace": "engineering", "name": "eng-std",
        "outcome": "allow", "binding": READS}
    for name, namespace in (("eng-secret", "engineering"),
                            ("fin-std", "finance")):
        assert by_name[name] == {
            "principal": ALICE, "verb": "list", "kind": "Standard",
            "namespace": namespace, "name": name, "outcome": "deny",
            "binding": None}
    correlation = {r["correlationId"] for r in found}
    assert len(correlation) == 1, correlation


@pytest.mark.req("PK-ACC-026", "PK-ACC-053")
def test_records_are_written_whatever_the_log_level(quiet, issuer):
    """Only decision records pass ``--log-level error``; a rejected
    request (a warning) is not logged."""
    mark = quiet.mark()
    ha.unauthenticated(ha.Mcp(quiet).post(
        {"jsonrpc": "2.0", "id": 1, "method": "tools/list"}))
    assert ha.alice(quiet, issuer).context() == ["eng-std"]
    records = quiet.wait_records(mark, "access.decision", 3)
    for record in records:
        ha.access_record(record)
        assert record["fields"]["verb"] == "get"
    levels = {r["level"] for r in quiet.since(mark)
              if not r["event"].startswith("access.")}
    assert levels <= {"error"}, levels
    assert not quiet.since(mark, ha.UNAUTHENTICATED)


@pytest.mark.req("PK-ACC-053", "PK-ACC-021")
def test_first_granting_binding_by_typed_reference_is_named(
        cli, git, fx, config, issuer):
    fx.add(ha.grant("zz-alice-too", ha.user("alice"), "standards-reader",
                    "company"),
           ha.grant("aa-alice-too", ha.user("alice"), "standards-reader",
                    "root"))
    git.commit_all(fx.repo, "more grants")
    with ha.serve(cli, fx.repo, config) as server:
        a = ha.alice(server, issuer)
        mark = server.mark()
        assert a.has("eng-std", "engineering")
        server.wait_records(mark, "access.decision")
        found = ha.decisions(server.since(mark), verb="get",
                             name="eng-std")
        assert [f["binding"] for f in fields_of(found)] == [
            "Binding/aa-alice-too"]


@pytest.mark.req("PK-ACC-026")
def test_decisions_are_not_repository_content(quiet, issuer, git, fx):
    before = h1.repo_files(fx.repo)
    a = ha.alice(quiet, issuer)
    assert a.listed() == ["eng-std"]
    assert a.context() == ["eng-std"]
    quiet.wait_records(0, "access.decision", 6)
    assert h1.repo_files(fx.repo) == before
    assert h1.porcelain(git, fx.repo) == []
