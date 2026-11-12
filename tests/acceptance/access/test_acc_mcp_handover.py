"""Requirements of mcp-context-serving@v1 handed over to PK1-P5: journey
6 (excluded items respect access), journey 8 steps 4 to 6 (pinning on
the shared server), journey 10 step 2 (``GET /healthz``), journey 11
(request limits on the HTTP transport), and the cursor of another
access set."""

from __future__ import annotations

import shutil

import helpers_access as ha
import helpers_inheritance as hi
import helpers_mcp as hm
import helpers_part1 as h1
import helpers_part2 as h2
import pytest

OTHERS = ["ProcessSpecification", "Skill", "MCPServer"]
DOC_STYLE = hm.ref("Standard", "doc-style")
EVERYTHING = ha.role("everything", ha.rule(["Standard", *OTHERS]))
GROUPS = {"mcp": {"group-profiles": [
    {"group": "release-eng", "profiles": ["service"]},
    {"group": "writers", "profiles": ["documentation"]}]}}

ACCESS = [
    EVERYTHING,
    ha.role("all-standards", ha.rule(["Standard"])),
    ha.role("two-standards", ha.rule(
        ["Standard"], names=["always-on", "release-rules"])),
    ha.role("no-release-rules",
            ha.rule(["Standard"], names=["always-on", "doc-style"]),
            ha.rule(OTHERS)),
    ha.grant("ann-all-standards", ha.user("ann"), "all-standards"),
    ha.grant("ben-two-standards", ha.user("ben"), "two-standards"),
    ha.grant("dee-no-release-rules", ha.user("dee"), "no-release-rules"),
    ha.grant("fred-everything", ha.user("fred"), "everything"),
    ha.grant("release-eng-everything", ha.group("release-eng"),
             "everything"),
    ha.grant("writers-everything", ha.group("writers"), "everything"),
]


def project(cli, git, repo, *, doc_style: bool = True):
    """The governed project of mcp-context-serving@v1 with access
    content; optionally without ``doc-style``."""
    h2.init_repo(cli, git, repo, profiles=hm.PROFILES, commit=False)
    items = [i for i in hm.governed_items()
             if doc_style or i["metadata"]["name"] != "doc-style"]
    hi.write(repo, *items, h2.role("triager"), *ACCESS)
    git.commit_all(repo, "governed project with access rules")
    return repo


@pytest.fixture
def gov(cli, git, repo):
    return project(cli, git, repo)


def pin_report(count: int, profiles, listed: bool = False) -> dict:
    return {"count": count, "reference": hm.pin_reference(profiles),
            "listed": listed}


# ------------------------------------------------------- journey 6 ----

@pytest.mark.req("PK-MCP-044", "PK-MCP-045", "PK-MCP-041", "PK-MCP-091",
                 "PK-ACC-023", "mcp-context-serving/J6")
def test_excluded_items_are_reported_only_to_callers_who_may_read_them(
        cli, git, gov, tmp_path, config, issuer):
    arguments = {"task": "ticket", "profiles": ["service"]}
    views = {}
    for name, path in (("full", gov), ("reduced", tmp_path / "reduced")):
        if name == "reduced":
            project(cli, git, git.init(path), doc_style=False)
        head = hm.head(git, path)
        with ha.serve(cli, path, config) as server:
            if name == "full":
                ann = ha.oidc(server, issuer, "ann")
                mine = ann.ok("get_context", **arguments).data
                assert {"ref": DOC_STYLE, "reason": "profile"} in \
                    mine["excluded"]["items"]
                assert ann.listed() == ["always-on", "doc-style",
                                        "release-rules"]
            ben = ha.oidc(server, issuer, "ben")
            context = ben.ok("get_context", **arguments)
            listed = ben.ok("list", kind="Standard")
            assert context.data["excluded"] == {"items": []}
            assert hm.names(listed.data["items"]) == [
                "always-on", "release-rules"]
            for call in (context, listed):
                ha.absent(call.raw, "doc-style", "Doc style")
            views[name] = hm.jcs({
                "context": ha.stripped(context.data),
                "list": ha.stripped(listed.data),
                "diagnostics": [context.diagnostics, listed.diagnostics],
                "briefing": ben.instructions,
            }).replace(head, "<HEAD>")
    assert views["full"] == views["reduced"]


# ------------------------------------------- journey 8, steps 4 to 6 ---

@pytest.mark.req("PK-MCP-051", "PK-MCP-054", "PK-MCP-045", "PK-MCP-072",
                 "PK-MCP-091", "PK-MCP-055", "mcp-context-serving/J8")
def test_pinning_applies_after_access_rules_and_grants_nothing(
        cli, git, gov, config, issuer):
    """Step 4: D may read everything except ``release-rules``."""
    with ha.serve(cli, gov, config, "--profile", "service") as server:
        dee = ha.oidc(server, issuer, "dee")
        fred = ha.oidc(server, issuer, "fred")
        pinned = pin_report(1, ["service"])
        theirs = fred.ok("list", kind="Standard").data
        assert hm.names(theirs["items"]) == ["always-on", "release-rules"]
        assert theirs["excluded"] == {"items": [], "pinned": pinned}

        mine = dee.ok("list", kind="Standard")
        assert hm.names(mine.data["items"]) == ["always-on"]
        assert mine.data["excluded"] == {"items": [], "pinned": pinned}
        ha.absent(mine.raw, "release-rules")
        shown = dee.ok("list", kind="Standard", excluded=True)
        assert shown.data["excluded"] == {
            "items": [{"ref": DOC_STYLE, "reason": "pinned-profile"}],
            "pinned": pin_report(1, ["service"], listed=True)}
        ha.absent(shown.raw, "release-rules")
        assert not dee.has("release-rules", "root")
        context = dee.ok("get_context", task="release checklist")
        ha.absent(context.raw, "release-rules")
        text = dee.instructions
        assert "Pinned profiles: service" in hm.lines(text)
        assert f"Revision: {hm.head(git, gov)}" in hm.lines(text)
        ha.absent(text, "release-rules", "doc-style")


@pytest.mark.req("PK-MCP-057", "PK-MCP-077", "PK-MCP-054",
                 "mcp-context-serving/J8")
def test_group_default_pinned_profiles(cli, gov, config, issuer):
    """Step 5: C is in ``release-eng``, E in both listed groups, D in
    none."""
    with ha.serve(cli, gov, ha.merged(config, GROUPS)) as server:
        carl = ha.oidc(server, issuer, "carl", "release-eng")
        mine = carl.ok("get_context", task="ticket").data
        assert mine["profileFilter"] == ["service"]
        assert set(hm.names(mine["items"])) == {
            "always-on", "release-rules", "triage-ticket"}
        assert mine["excluded"] == {
            "items": [], "pinned": pin_report(1, ["service"])}
        assert "Pinned profiles: service" in hm.lines(carl.instructions)

        eve = ha.oidc(server, issuer, "eve", "writers", "release-eng")
        both = eve.ok("get_context", task="ticket").data
        assert both["profileFilter"] == ["documentation", "service"]
        assert set(hm.names(both["items"])) == {
            "always-on", "doc-style", "release-rules", "triage-ticket"}
        assert both["excluded"] == {"items": [], "pinned": pin_report(
            0, ["documentation", "service"])}
        assert "Pinned profiles: documentation, service" in hm.lines(
            eve.instructions)

        dee = ha.oidc(server, issuer, "dee")
        free = dee.ok("get_context", task="ticket").data
        assert free["profileFilter"] is None
        assert free["excluded"] == {"items": []}
        assert hm.names(free["items"]) == ["always-on", "doc-style"]
        assert not [line for line in hm.lines(dee.instructions)
                    if line.startswith("Pinned profiles:")]


@pytest.mark.req("PK-MCP-051", "PK-MCP-077", "mcp-context-serving/J8")
def test_profile_option_replaces_group_profiles(cli, gov, config, issuer):
    """Step 6."""
    with ha.serve(cli, gov, ha.merged(config, GROUPS), "--profile",
                  "documentation") as server:
        carl = ha.oidc(server, issuer, "carl", "release-eng")
        mine = carl.ok("get_context", task="ticket").data
        assert mine["profileFilter"] == ["documentation"]
        assert set(hm.names(mine["items"])) == {
            "always-on", "doc-style", "triage-ticket"}
        assert mine["excluded"]["pinned"] == pin_report(
            0, ["documentation"])
        assert carl.listed() == ["always-on", "doc-style"]


@pytest.mark.req("PK-MCP-075", "PK-MCP-077", "PK-MCP-051")
def test_unknown_profiles_refuse_the_start(cli, gov, config):
    ha.refused(cli, gov, config, "--profile", "marketing").has(
        hm.UNKNOWN_PROFILE, 2)
    unknown = ha.merged(config, {"mcp": {"group-profiles": [
        {"group": "writers", "profiles": ["marketing"]}]}})
    ha.refused(cli, gov, unknown).has("cli.config-invalid-value", 1)


# ---------------------------------------------- journey 10, step 2 -----

def health_of(server, issuer) -> tuple[int, dict, dict]:
    reply = ha.exchange(server, "GET", "/healthz")
    body = reply.json()
    h1.assert_schema(body, ha.SLUG, "health.schema.json")
    assert set(body) == {"state"}
    report = ha.oidc(server, issuer, "anyone").health()
    return reply.status, body, report


@pytest.mark.req("PK-MCP-046", "PK-MCP-088", "PK-MCP-089", "PK-ACC-052",
                 "PK-ACC-033", "mcp-context-serving/J10")
def test_healthz_reports_healthy_and_degraded_with_200(
        cli, git, gov, config, issuer):
    with ha.serve(cli, gov, config) as server:
        status, body, report = health_of(server, issuer)
        assert (status, body) == (200, {"state": "healthy"})
        assert report["state"] == "healthy"
        broken = hm.standard("broken-standard", profiles=["*"],
                             triggers=["never matching words"],
                             labels={"area": "misc"})
        broken["spec"]["references"] = [
            {"title": "A missing standard",
             "ref": "Standard/does-not-exist"}]
        hi.write(gov, broken)
        git.commit_all(gov, "an invalid standard")
        status, body, report = health_of(server, issuer)
        assert (status, body) == (200, {"state": "degraded"})
        assert report["state"] == "degraded"


@pytest.mark.req("PK-MCP-046", "PK-MCP-047", "PK-MCP-088", "PK-ACC-052",
                 "mcp-context-serving/J10")
def test_healthz_reports_blocked_with_503(cli, git, tmp_path, config,
                                          issuer):
    """Variant (b): one locked upstream is not fetched."""
    world = hi.world(cli, git, tmp_path / "world")
    shutil.rmtree(world.payments / hi.CACHE)
    with ha.serve(cli, world.payments, config) as server:
        status, body, report = health_of(server, issuer)
        assert (status, body) == (503, {"state": "blocked"})
        assert report["state"] == "blocked"
        ha.check_headers(ha.exchange(server, "GET", "/healthz"))


# ------------------------------------------------------ journey 11 -----

@pytest.mark.req("PK-MCP-040", "PK-MCP-071", "PK-MCP-081",
                 "mcp-context-serving/J11")
def test_request_limits_on_the_http_transport(cli, gov, config, issuer):
    doc = ha.merged(config, {"mcp": {"max-request-bytes": 4096}})
    with ha.serve(cli, gov, doc) as server:
        ann = ha.oidc(server, issuer, "ann")
        big = ann.message("tools/call", {"name": "list", "arguments": {
            "kind": "Standard", "selector": "x" * 5000}})
        reply = ann.post(big)
        assert reply.status == 413, (reply.status, reply.text[:300])
        assert len(reply.body) <= 8192
        error = reply.json()
        h1.assert_schema(error, hm.SLUG, "rpc-error.schema.json")
        assert error["error"]["code"] == -32600
        assert error["error"]["data"]["code"] == hm.TOO_LARGE
        ha.check_headers(reply)

        # Authentication comes before the request limits.
        ha.unauthenticated(ha.Mcp(server).post(big))

        unknown = ann.request("tools/call", {"name": "no_such_tool",
                                             "arguments": {}})
        h1.assert_schema(unknown, hm.SLUG, "rpc-error.schema.json")
        assert unknown["error"]["code"] == -32602
        assert unknown["error"]["data"]["code"] == hm.UNKNOWN_TOOL
        assert len(hm.jcs(unknown).encode()) <= 8192
        assert ann.listed() == ["always-on", "doc-style", "release-rules"]


# ------------------------------------------------ cursors (PK-MCP-063) -

@pytest.mark.req("PK-MCP-063", "PK-ACC-023", "PK-ACC-044")
def test_cursor_of_another_access_set_is_invalid(cli, gov, config,
                                                 issuer):
    with ha.serve(cli, gov, config) as server:
        ann = ha.oidc(server, issuer, "ann")
        ben = ha.oidc(server, issuer, "ben")
        first = ann.ok("list", kind="Standard", limit=1)
        assert hm.names(first.data["items"]) == ["always-on"]
        cursor = first.data["nextCursor"]
        assert cursor is not None
        second = ann.ok("list", kind="Standard", limit=1, cursor=cursor)
        assert hm.names(second.data["items"]) == ["doc-style"]
        refused = ben.tool("list", kind="Standard", limit=1,
                           cursor=cursor)
        assert refused.is_error and refused.data is None
        assert refused.codes == [hm.CURSOR_INVALID]
        ha.absent(refused.raw, "doc-style")
        ben.fail("list", hm.CURSOR_INVALID, kind="Standard", limit=1,
                 cursor="AAAA")
