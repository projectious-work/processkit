"""mcp-context-serving@v1 journey 7: bounded, deterministic pagination
of list and of resources/list."""

from __future__ import annotations

import re

import helpers_mcp as hm
import helpers_part2 as h2
import pytest

CURSOR = r"^[A-Za-z0-9_-]{1,512}$"


def synthetic(count: int = 250) -> list[dict]:
    return [hm.standard(f"std-{n:03d}", profiles=["*"],
                        triggers=[f"synthetic situation {n:03d}"],
                        labels={"area": "synthetic"})
            for n in range(count)]


@pytest.fixture
def big(cli, git, repo):
    """The governed project with 250 synthetic Standards."""
    return hm.governed(cli, git, repo, extra=synthetic())


ALL = sorted(["always-on", "doc-style", "release-rules"]
             + [f"std-{n:03d}" for n in range(250)])


def page_names(pages) -> list[str]:
    return [name for page in pages for name in hm.names(
        page.data["items"])]


@pytest.mark.req("PK-MCP-049", "PK-MCP-050", "PK-MCP-062", "PK-MCP-083",
                 "PK-MCP-063", "mcp-context-serving/J7")
def test_default_pages_hold_50_entries_and_are_repeatable(cli, big):
    with hm.serve(cli, big) as server:
        pages = hm.all_pages(server, kind="Standard")
        assert [len(p.data["items"]) for p in pages] == [50] * 5 + [3]
        assert page_names(pages) == ALL
        assert pages[-1].data["nextCursor"] is None
        cursors = [p.data["nextCursor"] for p in pages[:-1]]
        assert len(set(cursors)) == len(cursors)
        for cursor in cursors:
            assert re.match(CURSOR, cursor)
        # Step 2: byte-identical pages and cursors.
        again = hm.all_pages(server, kind="Standard")
        assert [p.raw for p in again] == [p.raw for p in pages]
        generations = {p.doc["generation"] for p in pages + again}
        assert len(generations) == 1
        # An explicit limit of 50 is the same input as the default.
        explicit = server.ok("list", kind="Standard", limit=50)
        assert explicit.raw == pages[0].raw
    with hm.serve(cli, big) as server:
        restarted = hm.all_pages(server, kind="Standard")
        assert [p.raw for p in restarted] == [p.raw for p in pages]


@pytest.mark.req("PK-MCP-050", "PK-MCP-063", "PK-MCP-062", "PK-CLI-001",
                 "PK-CLI-040", "mcp-context-serving/J7")
def test_limit_may_change_between_pages(cli, big):
    with hm.serve(cli, big) as server:
        seen: list[str] = []
        cursor = None
        number = 0
        while True:
            limit = 9 if number == 3 else 7
            arguments = {"kind": "Standard", "limit": limit}
            if cursor is not None:
                arguments["cursor"] = cursor
            page = server.ok("list", **arguments)
            got = hm.names(page.data["items"])
            assert 1 <= len(got) <= limit
            cursor = page.data["nextCursor"]
            seen += got
            number += 1
            if cursor is None:
                break
            assert number < 300
        assert seen == ALL
        # The CLI pages identically (cli@v1 mcp_mapping).
        first = server.ok("list", kind="Standard", limit=7)
        result = cli("get", "Standard", "-A", "--limit", "7", "-o", "json",
                     cwd=big)
        env = hm.assert_equivalent(result, first, "get")
        second = server.ok("list", kind="Standard", limit=7,
                           cursor=first.data["nextCursor"])
        result = cli("get", "Standard", "-A", "--limit", "7", "--cursor",
                     env["data"]["nextCursor"], "-o", "json", cwd=big)
        hm.assert_equivalent(result, second, "get")
        # The largest allowed limit.
        most = server.ok("list", kind="Standard", limit=200)
        assert hm.names(most.data["items"]) == ALL[:200]
        assert most.data["nextCursor"] is not None


@pytest.mark.req("PK-MCP-063", "PK-MCP-042", "PK-MCP-085",
                 "mcp-context-serving/J7")
def test_cursor_of_an_earlier_generation_is_stale(cli, git, big):
    with hm.serve(cli, big) as server:
        first = server.ok("list", kind="Standard", limit=7)
        cursor = first.data["nextCursor"]
        h2.write_item(big, hm.standard(
            "std-aaa", profiles=["*"], triggers=["late addition"],
            labels={"area": "synthetic"}))
        git.commit_all(big, "one more")
        found = server.fail("list", hm.CURSOR_STALE, kind="Standard",
                            limit=7, cursor=cursor)
        assert found["category"] == "usage"
        assert found["scope"] == "invocation"
        assert found["nextAction"] == "rerun"
        # Restarting from the first page serves the new generation only.
        pages = hm.all_pages(server, kind="Standard", limit=100)
        assert page_names(pages) == sorted(ALL + ["std-aaa"])
        assert len({p.doc["generation"] for p in pages}) == 1
        assert pages[0].doc["generation"] != first.doc["generation"]
        assert pages[0].doc["revision"]["commit"] == hm.head(git, big)


@pytest.mark.req("PK-MCP-062", "PK-MCP-063", "PK-MCP-049", "PK-MCP-085",
                 "mcp-context-serving/J7")
def test_limit_and_cursor_errors(cli, big):
    with hm.serve(cli, big) as server:
        cursor = server.ok("list", kind="Standard").data["nextCursor"]
        for limit in (0, 201, -1, 1000000):
            found = server.fail("list", hm.INVALID_ARGUMENT,
                                kind="Standard", limit=limit)
            assert found["category"] == "usage"
            assert found["nextAction"] == "fix-invocation"
        server.fail("list", hm.INVALID_ARGUMENT, kind="Standard",
                    limit="7")
        for arguments in (
                {"kind": "Skill", "cursor": cursor},
                {"kind": "Standard", "cursor": "abc"},
                {"kind": "Standard", "cursor": cursor,
                 "selector": "area=synthetic"},
                {"kind": "Standard", "cursor": cursor,
                 "namespace": "root"},
                {"kind": "Standard", "cursor": cursor, "excluded": True}):
            found = server.fail("list", hm.CURSOR_INVALID, **arguments)
            assert found["category"] == "usage"
            assert found["scope"] == "invocation"
            assert found["nextAction"] == "fix-invocation"
        # The cursor still works with its own arguments.
        page = server.ok("list", kind="Standard", cursor=cursor)
        assert hm.names(page.data["items"]) == ALL[50:100]


@pytest.mark.req("PK-MCP-062", "PK-MCP-071", "PK-MCP-049", "PK-SEC-019")
def test_operator_maximum_lowers_the_default_limit(cli, big, home):
    env = hm.operator_env(home, "[mcp]\nlist-max-items = 10\n")
    with hm.serve(cli, big, env=env) as server:
        page = server.ok("list", kind="Standard")
        assert hm.names(page.data["items"]) == ALL[:10]
        assert len(hm.names(server.ok(
            "list", kind="Standard", limit=10).data["items"])) == 10
        server.fail("list", hm.INVALID_ARGUMENT, kind="Standard", limit=11)
        server.fail("list", hm.INVALID_ARGUMENT, kind="Standard", limit=50)
        assert page_names(hm.all_pages(server, kind="Standard")) == ALL


@pytest.mark.req("PK-MCP-050", "PK-MCP-021", "PK-MODEL-045")
def test_selector_pages_cover_exactly_the_matching_items(cli, big):
    with hm.serve(cli, big) as server:
        pages = hm.all_pages(server, kind="Standard",
                             selector="area=synthetic", limit=60)
        assert page_names(pages) == [f"std-{n:03d}" for n in range(250)]
        assert [len(p.data["items"]) for p in pages] == [60] * 4 + [10]


@pytest.mark.req("PK-MCP-067", "PK-MCP-063", "PK-MCP-023",
                 "mcp-context-serving/J7")
def test_resources_list_pages_like_list(cli, big):
    with hm.serve(cli, big) as server:
        first = server.result("resources/list")
        assert len(first["resources"]) == 50
        assert first.get("nextCursor")
        again = server.result("resources/list")
        assert hm.jcs(again) == hm.jcs(first)
        uris = [r["uri"] for r in server.resources()]
        assert len(uris) == len(set(uris))
        standards = [u for u in uris
                     if u.startswith("processkit://root/Standard/")]
        assert standards == [f"processkit://root/Standard/{name}"
                             for name in ALL]
        tail = [u for u in uris if u.startswith("processkit://")
                and u.split("/")[3] in hm.KIND_TOKENS[1:]]
        assert tail == [
            "processkit://root/ProcessSpecification/ticket-handling",
            "processkit://root/Skill/triage-ticket",
            "processkit://root/MCPServer/issue-tracker"]
        assert uris.index(standards[-1]) < uris.index(tail[0])
