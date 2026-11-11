"""mcp-context-serving@v1 journey 10: the health resource and the
diagnostics contract on the stdio server."""

from __future__ import annotations

import json
import shutil

import helpers_mcp as hm
import helpers_part1 as h1
import helpers_part2 as h2
import pytest

CHECKS = [("working-copy", "blocked"), ("project-configuration", "blocked"),
          ("lock", "blocked"), ("upstreams-fetched", "blocked"),
          ("content", "degraded")]


@pytest.fixture
def gov(cli, git, repo):
    return hm.governed(cli, git, repo)


def outcomes(report: dict) -> list[str]:
    assert [(c["id"], c["effect"]) for c in report["checks"]] == CHECKS
    for check in report["checks"]:
        if check["outcome"] == "failed":
            assert "code" in check, check
    return [c["outcome"] for c in report["checks"]]


def broken_standard() -> dict:
    doc = hm.standard("broken-standard", profiles=["*"],
                      triggers=["never matching words"],
                      labels={"area": "misc"})
    doc["spec"]["references"] = [{
        "title": "A missing standard",
        "ref": "Standard/does-not-exist"}]
    return doc


@pytest.mark.req("PK-MCP-046", "PK-MCP-088", "PK-MCP-089", "PK-MCP-043",
                 "mcp-context-serving/J10")
def test_healthy_report_lists_the_five_checks_in_order(cli, gov):
    with hm.serve(cli, gov) as server:
        content = server.read_resource("processkit:health")
        report = json.loads(content["text"])
        h1.assert_schema(report, hm.SLUG, "health-report.schema.json")
        assert report["state"] == "healthy"
        assert outcomes(report) == ["passed"] * 5
        assert set(report) == {"state", "checks"}
        # No item names, counts, or rules.
        for item in hm.governed_items():
            assert item["metadata"]["name"] not in content["text"]
        assert "ALWAYS-RULE" not in content["text"]
        assert server.health() == report


@pytest.mark.req("PK-MCP-046", "PK-MCP-089", "PK-MCP-047", "PK-MCP-042",
                 "PK-CONT-011", "mcp-context-serving/J10")
def test_invalid_item_degrades_health_until_it_is_fixed(cli, git, gov):
    with hm.serve(cli, gov) as server:
        assert server.health()["state"] == "healthy"
        h2.write_item(gov, broken_standard())
        git.commit_all(gov, "invalid standard")
        content = server.read_resource("processkit:health")
        report = json.loads(content["text"])
        h1.assert_schema(report, hm.SLUG, "health-report.schema.json")
        assert report["state"] == "degraded"
        assert outcomes(report) == ["passed"] * 4 + ["failed"]
        assert report["checks"][4]["code"] == (
            "ontology.unresolved-reference")
        assert "broken-standard" not in content["text"]
        assert "does-not-exist" not in content["text"]
        # A degraded server still serves; the item is reported invalid.
        listed = server.tool("list", kind="Standard").data
        broken = hm.entry(listed, "broken-standard")
        assert broken["status"]["validation"]["outcome"] == "invalid"
        assert broken["trust"] == "reference"
        (gov / "context/standards/broken-standard.json").unlink()
        git.commit_all(gov, "remove it")
        assert server.health()["state"] == "healthy"
    # Variant (d) at start: the same report from a fresh server.
    h2.write_item(gov, broken_standard())
    git.commit_all(gov, "invalid standard again")
    with hm.serve(cli, gov) as server:
        again = server.health()
        assert again == report


@pytest.mark.req("PK-MCP-046", "PK-MCP-047", "PK-MCP-089",
                 "mcp-context-serving/J10")
def test_removed_working_copy_blocks_and_later_checks_are_unavailable(
        cli, gov):
    with hm.serve(cli, gov) as server:
        assert server.health()["state"] == "healthy"
        shutil.rmtree(gov)
        report = server.health()
        assert report["state"] == "blocked"
        assert outcomes(report) == ["failed"] + ["unavailable"] * 4


@pytest.mark.req("PK-MCP-046", "PK-MCP-047", "PK-MCP-089")
def test_invalid_project_configuration_blocks(cli, git, gov):
    with hm.serve(cli, gov) as server:
        toml = gov / "processkit.toml"
        original = toml.read_text(encoding="utf-8")
        h2.add_top_level(toml, "no-such-key = 1")
        report = server.health()
        assert report["state"] == "blocked"
        assert outcomes(report) == [
            "passed", "failed", "unavailable", "unavailable",
            "unavailable"]
        assert report["checks"][1]["code"] == "cli.config-unknown-key"
        toml.write_text(original, encoding="utf-8")
        assert server.health()["state"] == "healthy"


@pytest.mark.req("PK-MCP-048", "PK-MCP-085", "PK-MCP-040",
                 "mcp-context-serving/J10")
def test_diagnostics_have_code_severity_scope_evidence_next_action(
        cli, gov):
    with hm.serve(cli, gov) as server:
        first = server.tool("get", kind="Standard", name="release-rules",
                            level=3)
        second = server.tool("get", kind="Standard", name="release-rules",
                             level=3)
        assert first.raw == second.raw
        assert first.is_error is True
        assert len(first.diagnostics) == 1
        found = first.diagnostics[0]
        h1.assert_schema(found, "cli", "diagnostic.schema.json")
        assert found["code"] == hm.INVALID_ARGUMENT
        assert found["severity"] == "error"
        assert found["category"] == "usage"
        assert found["scope"] == "invocation"
        assert found["nextAction"] == "fix-invocation"
        assert "argument" in found["evidence"]
        assert found["message"].strip()
        # Diagnostics stay bounded whatever the argument size.
        huge = server.tool("get", kind="Standard", name="release-rules",
                           section="s" * 200000)
        assert huge.is_error is True
        for diagnostic in huge.diagnostics:
            assert len(hm.jcs(diagnostic).encode("utf-8")) <= 4096
