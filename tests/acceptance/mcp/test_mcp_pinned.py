"""mcp-context-serving@v1 journey 8, steps 1 to 3: serve-time pinned
profiles on the stdio server."""

from __future__ import annotations

import helpers_mcp as hm
import pytest

DOC_STYLE = hm.ref("Standard", "doc-style")
REFERENCE = hm.pin_reference(["service"])


@pytest.fixture
def gov(cli, git, repo):
    return hm.governed(cli, git, repo)


@pytest.fixture
def pinned(cli, gov):
    with hm.serve(cli, gov, pin=["service"]) as started:
        yield started


def pin_report(count: int, listed: bool = False) -> dict:
    return {"count": count, "reference": REFERENCE, "listed": listed}


# --- start -----------------------------------------------------------------

@pytest.mark.req("PK-MCP-075", "PK-MCP-090", "PK-MCP-051",
                 "mcp-context-serving/J8")
@pytest.mark.parametrize("options", [
    ("--profile", "marketing"),
    ("--profile", "service", "--profile", "marketing"),
])
def test_unknown_pinned_profile_refuses_to_start(cli, gov, options):
    result = cli("mcp", "serve", "--stdio", *options, cwd=gov)
    assert result.returncode == 2, result.stderr
    assert hm.UNKNOWN_PROFILE in result.stderr
    assert result.stdout.strip() == ""


# --- get_context -----------------------------------------------------------

@pytest.mark.req("PK-MCP-051", "PK-MCP-052", "PK-MCP-072", "PK-MCP-074",
                 "PK-MCP-076", "PK-MCP-044", "mcp-context-serving/J8")
def test_pinned_get_context_stays_within_the_pin(pinned):
    data = pinned.ok("get_context", task=hm.TASK).data
    assert [(e["ref"]["name"], hm.basis(e)) for e in data["items"]] == [
        ("always-on", [("always-on", None), ("profile", "*")]),
        ("release-rules", [("profile", "service")]),
        ("triage-ticket", [("profile", "*"),
                           ("trigger", "ticket triage")]),
        ("ticket-handling", [("trigger", "new ticket")]),
    ]
    assert data["profileFilter"] == ["service"]
    assert data["excluded"] == {"items": [], "pinned": pin_report(1)}
    for item in data["items"]:
        hm.check_entry(pinned, item)

    ticket = pinned.ok("get_context", task="ticket").data
    assert hm.names(ticket["items"]) == [
        "always-on", "release-rules", "triage-ticket"]
    assert ticket["excluded"] == {"items": [], "pinned": pin_report(1)}
    assert "doc-style" not in hm.jcs(ticket)

    # Nothing would be returned without the pin: count 0.
    none = pinned.ok("get_context", task="unrelated words").data
    assert none["excluded"] == {"items": [], "pinned": pin_report(0)}


@pytest.mark.req("PK-MCP-072", "PK-MCP-073", "PK-MCP-044",
                 "mcp-context-serving/J8")
def test_pin_excluded_items_are_listed_only_on_request(pinned):
    data = pinned.ok("get_context", task="ticket", excluded=True).data
    assert hm.names(data["items"]) == [
        "always-on", "release-rules", "triage-ticket"]
    assert data["excluded"] == {
        "items": [{"ref": DOC_STYLE, "reason": "pinned-profile"}],
        "pinned": pin_report(1, listed=True)}
    explicit = pinned.ok("get_context", task="ticket",
                         excluded=False).data
    assert explicit["excluded"] == {"items": [], "pinned": pin_report(1)}


@pytest.mark.req("PK-MCP-053", "PK-MCP-076", "PK-MCP-085", "PK-MCP-058",
                 "mcp-context-serving/J8")
def test_caller_profiles_narrow_and_never_widen(pinned):
    call = pinned.tool("get_context", profiles=["documentation"])
    assert call.is_error is False
    warning = call.diag(hm.OUTSIDE_PIN)
    assert warning["severity"] == "warning"
    assert warning["category"] == "usage"
    assert warning["scope"] == "invocation"
    assert "profiles" in warning["evidence"]
    data = call.data
    assert data["profileFilter"] == []
    assert [(e["ref"]["name"], hm.basis(e)) for e in data["items"]] == [
        ("always-on", [("always-on", None)])]
    assert not [b for e in data["items"] for b in e["basis"]
                if b["type"] == "profile"]
    assert "doc-style" not in hm.names(data["items"])

    both = pinned.tool("get_context", task="ticket",
                       profiles=["service", "documentation"])
    assert both.is_error is False
    assert both.diag(hm.OUTSIDE_PIN)["severity"] == "warning"
    assert both.data["profileFilter"] == ["service"]
    assert hm.names(both.data["items"]) == [
        "always-on", "release-rules", "triage-ticket"]

    inside = pinned.ok("get_context", task="ticket", profiles=["service"])
    assert inside.diagnostics == []
    assert inside.data["profileFilter"] == ["service"]
    pinned.fail("get_context", hm.UNKNOWN_PROFILE, profiles=["marketing"])


# --- list ------------------------------------------------------------------

@pytest.mark.req("PK-MCP-052", "PK-MCP-072", "PK-MCP-073", "PK-MCP-050",
                 "mcp-context-serving/J8")
def test_pinned_list_and_paged_exclusions(pinned):
    data = pinned.ok("list", kind="Standard").data
    assert hm.names(data["items"]) == ["always-on", "release-rules"]
    assert data["excluded"] == {"items": [], "pinned": pin_report(1)}
    assert data["nextCursor"] is None

    first = pinned.ok("list", kind="Standard", excluded=True,
                      limit=2).data
    assert hm.names(first["items"]) == ["always-on"]
    assert first["excluded"] == {
        "items": [{"ref": DOC_STYLE, "reason": "pinned-profile"}],
        "pinned": pin_report(1, listed=True)}
    assert first["nextCursor"] is not None
    second = pinned.ok("list", kind="Standard", excluded=True, limit=2,
                       cursor=first["nextCursor"]).data
    assert hm.names(second["items"]) == ["release-rules"]
    assert second["excluded"] == {
        "items": [], "pinned": pin_report(1, listed=True)}
    assert second["nextCursor"] is None

    whole = pinned.ok("list", kind="Standard", excluded=True).data
    assert hm.names(whole["items"]) == ["always-on", "release-rules"]
    assert whole["excluded"]["items"] == [
        {"ref": DOC_STYLE, "reason": "pinned-profile"}]

    # Kinds without an item outside the pin report count 0.
    skills = pinned.ok("list", kind="Skill").data
    assert hm.names(skills["items"]) == ["triage-ticket"]
    assert skills["excluded"] == {"items": [], "pinned": pin_report(0)}
    processes = pinned.ok("list", kind="ProcessSpecification").data
    assert hm.names(processes["items"]) == ["ticket-handling"]


@pytest.mark.req("PK-MCP-052", "PK-MCP-067", "PK-MCP-065", "PK-MCP-074",
                 "mcp-context-serving/J8")
def test_pinned_resources_and_explain(pinned):
    uris = [r["uri"] for r in pinned.resources()]
    assert "processkit://root/Standard/release-rules" in uris
    assert "processkit://root/Standard/always-on" in uris
    assert "processkit://root/ProcessSpecification/ticket-handling" in uris
    assert "processkit://root/Standard/doc-style" not in uris
    inside = pinned.ok("explain", kind="Standard", name="release-rules")
    assert inside.data["applicability"]["withinPin"] is True
    outside = pinned.ok("explain", kind="Standard", name="doc-style")
    assert outside.data["applicability"]["withinPin"] is False
    assert outside.data["applicability"]["profiles"] == ["documentation"]
    for name, kind in (("always-on", "Standard"),
                       ("ticket-handling", "ProcessSpecification"),
                       ("issue-tracker", "MCPServer")):
        data = pinned.ok("explain", kind=kind, name=name).data
        assert data["applicability"]["withinPin"] is True


# --- the pin is a normalized argument --------------------------------------

@pytest.mark.req("PK-MCP-056", "PK-MCP-032", "PK-MCP-078", "PK-MCP-055",
                 "mcp-context-serving/J8")
def test_pin_enters_the_cache_key(cli, gov, pinned):
    arguments = [
        ("get_context", {"task": hm.TASK}),
        ("get_context", {"task": "ticket", "profiles": ["service"]}),
        ("list", {"kind": "Standard"}),
        ("list", {"kind": "Skill"}),
    ]
    with_pin = [pinned.ok(tool, **args) for tool, args in arguments]
    with hm.serve(cli, gov) as plain:
        without = [plain.ok(tool, **args) for tool, args in arguments]
    for one, two in zip(with_pin, without):
        assert one.data["cacheKey"] != two.data["cacheKey"]
        assert one.doc["generation"] == two.doc["generation"]
        assert "pinned" not in two.data["excluded"]
    # The same pin gives the same bytes on another instance, in any
    # option order.
    with hm.serve(cli, gov, pin=["service"]) as other:
        again = [other.ok(tool, **args) for tool, args in arguments]
    assert [c.raw for c in again] == [c.raw for c in with_pin]


@pytest.mark.req("PK-MCP-051", "PK-MCP-052", "PK-MCP-072", "PK-MCP-056")
def test_two_pinned_profiles(cli, gov):
    reference = hm.pin_reference(["documentation", "service"])
    with hm.serve(cli, gov, pin=["service", "documentation"]) as server:
        first = server.ok("list", kind="Standard")
        assert hm.names(first.data["items"]) == [
            "always-on", "doc-style", "release-rules"]
        assert first.data["excluded"] == {"items": [], "pinned": {
            "count": 0, "reference": reference, "listed": False}}
        context = server.ok("get_context", task="ticket").data
        assert context["profileFilter"] == ["documentation", "service"]
        assert hm.basis(hm.entry(context, "doc-style")) == [
            ("profile", "documentation"), ("trigger", "ticket")]
        narrowed = server.ok("get_context", task="ticket",
                             profiles=["service"])
        assert narrowed.diagnostics == []
        assert narrowed.data["profileFilter"] == ["service"]
        assert narrowed.data["excluded"]["items"] == [
            {"ref": DOC_STYLE, "reason": "profile"}]
    with hm.serve(cli, gov, pin=["documentation", "service"]) as server:
        assert server.ok("list", kind="Standard").raw == first.raw


@pytest.mark.req("PK-MCP-072", "PK-MCP-044")
def test_unpinned_results_carry_no_pinned_report(cli, gov):
    with hm.serve(cli, gov) as server:
        data = server.ok("get_context", task="ticket", profiles=["service"],
                         excluded=True).data
        assert data["excluded"] == {"items": [
            {"ref": DOC_STYLE, "reason": "profile"}]}
        listed = server.ok("list", kind="Standard", excluded=True).data
        assert listed["excluded"] == {"items": []}
        assert hm.names(listed["items"]) == [
            "always-on", "doc-style", "release-rules"]


@pytest.mark.req("PK-MCP-077", "PK-MCP-051")
def test_stdio_server_ignores_group_profiles(cli, gov, home):
    env = hm.operator_env(
        home,
        '[[mcp.group-profiles]]\ngroup = "release-eng"\n'
        'profiles = ["service"]\n')
    with hm.serve(cli, gov, env=env) as server:
        assert "Pinned profiles" not in server.instructions
        data = server.ok("list", kind="Standard").data
        assert hm.names(data["items"]) == [
            "always-on", "doc-style", "release-rules"]
        assert "pinned" not in data["excluded"]
        explained = server.ok("explain", kind="Standard",
                              name="doc-style").data
        assert explained["applicability"]["withinPin"] is None
