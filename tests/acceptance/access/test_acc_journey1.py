"""access-control@v1 J1 (release journey 6): two principals receive
different, correctly filtered context."""

from __future__ import annotations

import helpers_access as ha
import helpers_mcp as hm
import pytest

MISSING = "never-existed"
FIN_REF = {"pointer": "/spec/references/0/ref",
           "ref": "Standard/finance/fin-std"}


@pytest.mark.req("PK-ACC-031", "PK-ACC-052", "PK-ACC-033", "PK-MCP-088",
                 "access-control/J1")
def test_server_starts_healthy_and_reports_one_revision(
        server, issuer, fx, git):
    reply = ha.exchange(server, "GET", "/healthz")
    assert reply.status == 200
    assert reply.json() == {"state": "healthy"}
    assert (reply.header("Content-Type") or "").startswith(
        "application/json")
    head = hm.head(git, fx.repo)
    a, b = ha.alice(server, issuer), ha.ci_bot(server)
    for client in (a, b):
        for call in (client.ok("list", kind="Standard"),
                     client.ok("get_context")):
            assert call.doc["revision"] == {"commit": head,
                                            "uncommitted": False}
    assert server.stdout == ""


@pytest.mark.req("PK-PROD-011", "PK-ACC-012", "PK-ACC-013", "PK-ACC-021",
                 "PK-ACC-023", "PK-ACC-036", "PK-ACC-045", "PK-TEST-006",
                 "access-control/J1")
def test_oidc_principal_receives_only_granted_items(server, issuer, fx,
                                                    git):
    a = ha.alice(server, issuer)
    listed = a.ok("list", kind="Standard")
    assert hm.names(listed.data["items"]) == ["eng-std"]
    assert len(listed.data["items"]) == 1
    assert listed.data["nextCursor"] is None
    for entry in listed.data["items"]:
        hm.check_entry(a, entry)
    assert a.has("eng-std", "engineering")
    ha.not_found_twin(a.get("eng-secret", "engineering"),
                      a.get(MISSING, "engineering"), "eng-secret", MISSING)
    ha.not_found_twin(a.get("fin-std", "finance"),
                      a.get(MISSING, "finance"), "fin-std", MISSING)
    assert a.context() == ["eng-std"]
    text = a.instructions
    hm.check_briefing_text(text)
    only = fx.standards("eng-std")
    assert hm.lines(text) == hm.full_lines(hm.head(git, fx.repo), only,
                                           only)


@pytest.mark.req("PK-ACC-024", "PK-TEST-006", "access-control/J1")
def test_reference_to_a_forbidden_item_is_unresolved(server, issuer, fx):
    a = ha.alice(server, issuer)
    got = a.ok("get", kind="Standard", name="eng-std",
               namespace="engineering")
    assert got.data["status"]["references"] == [
        {**FIN_REF, "resolved": False}]
    hidden = [m for m in ha.markers(fx["fin-std"]) if m != "fin-std"]
    ha.absent(got.raw, *hidden)
    explained = a.ok("explain", kind="Standard", name="eng-std",
                     namespace="engineering")
    assert explained.data["item"]["status"]["references"] == [
        {**FIN_REF, "resolved": False}]
    ha.absent(explained.raw, *hidden)


@pytest.mark.req("PK-PROD-011", "PK-ACC-012", "PK-ACC-014", "PK-ACC-021",
                 "PK-ACC-038", "PK-ACC-045", "access-control/J1")
def test_x509_principal_receives_everything_granted(server, fx, git):
    b = ha.ci_bot(server)
    assert b.listed() == ha.ALL_STANDARDS
    assert b.ok("list", kind="Standard").data["nextCursor"] is None
    for name, namespace in (("eng-std", "engineering"),
                            ("eng-secret", "engineering"),
                            ("fin-std", "finance")):
        assert b.has(name, namespace)
    got = b.ok("get", kind="Standard", name="eng-std",
               namespace="engineering")
    assert got.data["status"]["references"] == [
        {**FIN_REF, "resolved": True}]
    assert b.context() == ha.ALL_STANDARDS
    every = fx.standards(*ha.ALL_STANDARDS)
    assert hm.lines(b.instructions) == hm.full_lines(
        hm.head(git, fx.repo), every, every)


@pytest.mark.req("PK-PROD-011", "PK-ACC-023", "PK-ACC-031",
                 "access-control/J1")
def test_results_differ_only_by_the_filtered_items(server, issuer):
    a, b = ha.alice(server, issuer), ha.ci_bot(server)
    for tool, arguments in (("list", {"kind": "Standard"}),
                            ("get_context", {})):
        mine = a.ok(tool, **arguments)
        theirs = b.ok(tool, **arguments)
        assert mine.doc["revision"] == theirs.doc["revision"]
        shared = [e for e in theirs.data["items"]
                  if e["ref"]["name"] == "eng-std"]
        assert mine.data["items"] == shared
        assert mine.data["excluded"] == theirs.data["excluded"]
        assert mine.diagnostics == theirs.diagnostics == []
        assert mine.data["cacheKey"] != theirs.data["cacheKey"]


@pytest.mark.req("PK-MCP-012", "PK-ACC-044", "PK-MCP-080", "PK-MCP-030",
                 "PK-MCP-032")
def test_equal_access_sets_give_equal_briefings_and_cache_keys(
        server, issuer):
    """Two users whose only grant is the same group have the same access
    set: the access-set digest, and so the cache key, is equal
    (interfaces.yaml access_set.effect)."""
    a = ha.alice(server, issuer)
    again = ha.alice(server, issuer)
    assert a.instructions == again.instructions
    bob = ha.oidc(server, issuer, "bob", ha.ENG_GROUP)
    for tool, arguments in (("list", {"kind": "Standard"}),
                            ("get_context", {"task": "eng std topic"})):
        first = a.ok(tool, **arguments)
        assert first.raw == again.ok(tool, **arguments).raw
        assert first.raw == bob.ok(tool, **arguments).raw
