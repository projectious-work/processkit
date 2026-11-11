"""mcp-context-serving@v1 journeys 2 and 9: deterministic assembly, the
cache key, invalidation, and consistent generations."""

from __future__ import annotations

import re
import shutil
import time

import helpers_mcp as hm
import helpers_part1 as h1
import helpers_part2 as h2
import pytest

ARGS = {"task": hm.TASK, "profiles": ["service"], "level": 1}
SAME = {"task": "  Ticket NEW a triage!",
        "profiles": ["service", "service"], "level": 1}


@pytest.fixture
def gov(cli, git, repo):
    return hm.governed(cli, git, repo)


def edit_release_rules(repo, text: str) -> None:
    doc = hm.release_rules()
    doc["spec"]["rules"][0]["text"] = text
    h2.write_item(repo, doc)


def cache_events(server, key: str, tool: str = "get_context") -> list[str]:
    found = []
    for record in server.log_records():
        if record["event"] not in (hm.CACHE_HIT, hm.CACHE_MISS):
            continue
        h1.assert_schema(record, "cli", "log-record.schema.json")
        assert record["level"] == "info"
        if record["fields"]["cacheKey"] == key:
            assert record["fields"]["tool"] == tool
            found.append(record["event"])
    return found


# --- journey 2 -------------------------------------------------------------

@pytest.mark.req("PK-PROD-007", "PK-MCP-030", "PK-MCP-031", "PK-MCP-032",
                 "PK-MCP-033", "PK-MCP-078", "PK-MCP-086", "PK-MCP-079",
                 "mcp-context-serving/J2")
def test_repeated_calls_are_byte_identical_and_logged(cli, gov, home):
    with hm.serve(cli, gov, env=hm.debug_env(home)) as server:
        calls = [server.ok("get_context", **ARGS),
                 server.ok("get_context", **ARGS),
                 server.ok("get_context", **SAME)]
        key = calls[0].data["cacheKey"]
        assert re.match(hm.DIGEST, key)
        for call in calls[1:]:
            assert call.text.encode("utf-8") == calls[0].text.encode(
                "utf-8")
            assert call.raw == calls[0].raw
            assert call.data["cacheKey"] == key
            assert call.doc["revision"] == calls[0].doc["revision"]
            assert call.doc["generation"] == calls[0].doc["generation"]
        # The result carries no cache state.
        assert set(calls[0].doc) == {"apiVersion", "tool", "revision",
                                     "generation", "data", "diagnostics"}
        assert set(calls[0].data) == {"cacheKey", "level", "profileFilter",
                                      "items", "excluded"}
        other = server.ok("get_context", task=hm.TASK)
        server.close()
        assert cache_events(server, key) == [
            hm.CACHE_MISS, hm.CACHE_HIT, hm.CACHE_HIT]
        assert cache_events(server, other.data["cacheKey"]) == [
            hm.CACHE_MISS]


@pytest.mark.req("PK-MCP-086", "PK-MCP-050")
def test_list_results_are_cached_and_logged(cli, gov, home):
    with hm.serve(cli, gov, env=hm.debug_env(home)) as server:
        first = server.ok("list", kind="Standard")
        second = server.ok("list", kind="Standard")
        assert first.raw == second.raw
        server.close()
        assert cache_events(server, first.data["cacheKey"], "list") == [
            hm.CACHE_MISS, hm.CACHE_HIT]


@pytest.mark.req("PK-MCP-086", "PK-OUT-008")
def test_cache_events_are_not_logged_at_the_default_level(cli, gov):
    with hm.serve(cli, gov) as server:
        server.ok("get_context", **ARGS)
        server.ok("get_context", **ARGS)
        server.close()
        assert not [r for r in server.log_records()
                    if r["event"] in (hm.CACHE_HIT, hm.CACHE_MISS)]


@pytest.mark.req("PK-MCP-032", "PK-MCP-033", "PK-MCP-042", "PK-MCP-092",
                 "PK-PROD-006", "PK-MCP-030", "mcp-context-serving/J2",
                 "mcp-context-serving/J9")
def test_each_input_change_gives_a_new_key_and_a_fresh_result(
        cli, git, gov):
    r1 = hm.head(git, gov)
    with hm.serve(cli, gov) as server:
        first = server.ok("get_context", **ARGS)
        assert first.doc["revision"] == {"commit": r1,
                                         "uncommitted": False}

        # (a) a committed edit of release-rules: revision R2.
        edit_release_rules(gov, "EDITED-RULE tag and sign every release.")
        git.commit_all(gov, "edit release-rules")
        r2 = hm.head(git, gov)
        assert r2 != r1
        second = server.ok("get_context", **ARGS)
        assert second.doc["revision"] == {"commit": r2,
                                          "uncommitted": False}
        assert second.data["cacheKey"] != first.data["cacheKey"]
        assert second.doc["generation"] != first.doc["generation"]
        assert "EDITED-RULE" in second.text
        assert "RELEASE-RULE" not in second.text
        before = hm.entry(first.data, "release-rules")["status"]
        after = hm.entry(second.data, "release-rules")["status"]
        assert after["digest"] != before["digest"]
        assert after["digest"] == h2.sha(
            (gov / h2.rel_path(hm.release_rules())).read_bytes())
        # Every entry belongs to the new generation.
        for item in second.data["items"]:
            origin = item["status"]["provenance"]["origin"]
            assert origin["commit"] == r2
            hm.check_entry(server, item, level=1)

        # (c) another level.
        level_0 = server.ok("get_context", **{**ARGS, "level": 0})
        assert level_0.data["cacheKey"] != second.data["cacheKey"]
        assert level_0.data["level"] == 0
        assert level_0.doc["generation"] == second.doc["generation"]
        assert "EDITED-RULE" not in level_0.text

        # Equal inputs again: the same key and bytes as before.
        again = server.ok("get_context", **SAME)
        assert again.raw == second.raw


@pytest.mark.req("PK-MCP-042", "PK-MCP-092", "PK-MCP-032",
                 "PK-STORE-041", "PK-STORE-062",
                 "mcp-context-serving/J9", "repository-storage/J9")
def test_uncommitted_edit_is_served_as_a_new_generation(cli, git, gov):
    commit = hm.head(git, gov)
    with hm.serve(cli, gov) as server:
        first = server.ok("get_context", **ARGS)
        assert first.doc["revision"]["uncommitted"] is False
        edit_release_rules(gov, "DIRTY-RULE not committed yet.")
        second = server.ok("get_context", **ARGS)
        h1.assert_schema(second.doc["revision"], "repository-storage",
                         "revision.schema.json")
        assert second.doc["revision"] == {"commit": commit,
                                          "uncommitted": True}
        assert second.doc["generation"] != first.doc["generation"]
        assert second.data["cacheKey"] != first.data["cacheKey"]
        assert "DIRTY-RULE" in second.text
        flags = {e["ref"]["name"]: e["status"]["uncommitted"]
                 for e in second.data["items"]}
        assert flags == {"always-on": False, "release-rules": True,
                         "triage-ticket": False, "ticket-handling": False}
        single = server.ok("get", kind="Standard", name="release-rules")
        assert single.data["status"]["uncommitted"] is True
        assert single.doc["revision"]["uncommitted"] is True
        result = cli("get", "context", "--task", hm.TASK, "--profile",
                     "service", "--level", "1", "-o", "json", cwd=gov)
        hm.assert_equivalent(result, second, "get context")

        # Restoring the bytes restores the generation and the result.
        h2.write_item(gov, hm.release_rules())
        third = server.ok("get_context", **ARGS)
        assert third.raw == first.raw


@pytest.mark.req("PK-MCP-092", "PK-MCP-042", "PK-MCP-032",
                 "mcp-context-serving/J9")
def test_generation_changes_with_configuration_and_new_items(
        cli, git, gov):
    with hm.serve(cli, gov) as server:
        seen = [server.ok("get_context", **ARGS)]
        hm.set_budget(gov, 32768)
        git.commit_all(gov, "budget")
        seen.append(server.ok("get_context", **ARGS))
        hm.write_items(gov, [
            hm.standard("added-one", profiles=["service"],
                        triggers=["never matching words"],
                        labels={"area": "misc"}),
            hm.standard("added-two", profiles=["service"],
                        triggers=["never matching words"],
                        labels={"area": "misc"})])
        git.commit_all(gov, "two items")
        seen.append(server.ok("get_context", **ARGS))
        # One commit that touches two items is served as one generation:
        # both are present, with the commit of that generation.
        data = seen[-1].data
        assert {"added-one", "added-two"} <= set(hm.names(data["items"]))
        commits = {e["status"]["provenance"]["origin"]["commit"]
                   for e in data["items"]}
        assert commits == {hm.head(git, gov)}
        assert seen[-1].doc["revision"]["commit"] == hm.head(git, gov)
        (gov / h2.rel_path(hm.standard(
            "added-two", profiles=["*"], triggers=["x"],
            labels={"a": "b"}))).unlink()
        git.commit_all(gov, "remove one")
        seen.append(server.ok("get_context", **ARGS))
        assert "added-two" not in seen[-1].text
        generations = [c.doc["generation"] for c in seen]
        assert len(set(generations)) == len(generations)
        keys = [c.data["cacheKey"] for c in seen]
        assert len(set(keys)) == len(keys)
        for call in seen:
            assert re.match(hm.DIGEST, call.doc["generation"])


@pytest.mark.req("PK-MCP-092", "PK-MCP-033")
def test_every_tool_result_carries_generation_and_revision(
        cli, git, gov):
    with hm.serve(cli, gov) as server:
        calls = [
            server.ok("get_context", **ARGS),
            server.ok("list", kind="Skill"),
            server.ok("get", kind="Skill", name="triage-ticket"),
            server.ok("explain", kind="Skill", name="triage-ticket"),
            server.ok("validate", kind="Standard",
                      content=hm.jcs(hm.doc_style())),
            server.ok("ontology"),
            server.tool("get", kind="Skill", name="missing"),
            server.tool("get_context", level=5),
        ]
        generations = {c.doc["generation"] for c in calls}
        assert len(generations) == 1
        assert re.match(hm.DIGEST, generations.pop())
        for call in calls:
            assert call.doc["revision"] == {"commit": hm.head(git, gov),
                                            "uncommitted": False}


# --- restart, history, and time -------------------------------------------

@pytest.mark.req("PK-MCP-030", "PK-MCP-031", "PK-PROD-007", "PK-MCP-092",
                 "PK-CLI-007", "PK-CLI-041", "mcp-context-serving/J2")
def test_restart_and_cli_return_the_same_bytes(cli, gov):
    with hm.serve(cli, gov) as server:
        first = server.ok("get_context", **ARGS)
        listed = server.ok("list", kind="Standard")
    with hm.serve(cli, gov) as server:
        assert server.ok("list", kind="Standard").raw == listed.raw
        second = server.ok("get_context", **SAME)
    assert second.raw == first.raw
    assert second.doc["generation"] == first.doc["generation"]
    result = cli("get", "context", "--task", hm.TASK, "--profile",
                 "service", "--level", "1", "-o", "json", cwd=gov)
    env = hm.assert_equivalent(result, first, "get context")
    assert hm.jcs(env["data"]).encode("utf-8") == hm.jcs(
        first.data).encode("utf-8")


@pytest.mark.req("PK-MCP-030", "PK-MCP-080", "PK-MCP-031",
                 "mcp-context-serving/J2")
def test_time_and_earlier_requests_do_not_change_a_result(cli, gov):
    with hm.serve(cli, gov) as server:
        first = server.ok("get_context", **ARGS)
        server.ok("get_context", task="support", level=1)
        server.ok("list", kind="Standard", limit=1)
        server.tool("get_context", kinds=["Role"])
        server.ok("get", kind="Standard", name="doc-style", level=1)
        server.ok("validate", kind="Standard",
                  content=hm.jcs(hm.doc_style()))
        time.sleep(2.1)
        second = server.ok("get_context", **ARGS)
    assert second.raw == first.raw


@pytest.mark.req("PK-MCP-092", "PK-MCP-042", "PK-STORE-003",
                 "mcp-context-serving/J9", "repository-storage/J3")
def test_removing_the_local_cache_keeps_generation_and_bytes(cli, gov):
    with hm.serve(cli, gov) as server:
        first = server.ok("get_context", **ARGS)
        shutil.rmtree(gov / ".processkit", ignore_errors=True)
        second = server.ok("get_context", **ARGS)
        assert second.raw == first.raw
    shutil.rmtree(gov / ".processkit", ignore_errors=True)
    with hm.serve(cli, gov) as server:
        assert server.ok("get_context", **ARGS).raw == first.raw


@pytest.mark.req("PK-MCP-042", "PK-MCP-092", "PK-MCP-041",
                 "mcp-context-serving/J9")
def test_results_in_a_loop_never_mix_generations(cli, git, gov):
    """A client loop over commits that touch two items at once."""
    expected = {}
    with hm.serve(cli, gov) as server:
        for step in range(4):
            marker = f"STEP-{step}-MARKER"
            edit_release_rules(gov, f"{marker} rule text.")
            h2.write_item(gov, hm.always_on(rules=[
                {"id": "AO-001", "level": "MUST",
                 "text": f"{marker} always-on text."}]))
            git.commit_all(gov, f"step {step}")
            commit = hm.head(git, gov)
            for _ in range(3):
                call = server.ok("get_context", **ARGS)
                assert call.doc["revision"]["commit"] == commit
                assert call.text.count(marker) == 2
                others = [f"STEP-{n}-MARKER" for n in range(4)
                          if n != step]
                assert not [m for m in others if m in call.text]
                expected.setdefault(commit, call.doc["generation"])
                assert call.doc["generation"] == expected[commit]
    assert len(set(expected.values())) == 4
