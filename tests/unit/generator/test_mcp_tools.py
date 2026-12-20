"""The tool manifest, the diagnostic catalog, and the new ports
(WP3-01)."""

from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest

from fakes import FakeAccess, repos, validating
from fakes.context import services
from processkit.adapters.access_local import LocalAccess
from processkit.core.ports import Principal
from tools import generate
from tools.gen import mcp_tools

REPO = Path(__file__).resolve().parents[3]
S = services()
B = "https://schemas.projectious.work/processkit/v1/"
MCP = B + "mcp-context-serving/"
ANNOTATIONS = {
    "readOnlyHint": True,
    "destructiveHint": False,
    "idempotentHint": True,
    "openWorldHint": False,
}


def packaged() -> dict:
    return json.loads(S.data.read("mcp-tools.json"))


@pytest.mark.req("PK-MCP-024", "PK-MCP-066", "PW-AGENT-023")
def test_the_manifest_is_the_six_tools_with_the_frozen_schemas() -> None:
    tools = packaged()["tools"]
    assert [tool["name"] for tool in tools] == list(mcp_tools.NAMES)
    inputs = S.schemas.schema(MCP + "tool-inputs.schema.json")["$defs"]
    output = S.schemas.schema(MCP + "tool-result.schema.json")
    for tool in tools:
        assert set(tool) == {
            "name",
            "description",
            "inputSchema",
            "outputSchema",
            "annotations",
        }
        assert tool["inputSchema"] == inputs[tool["name"]]
        assert tool["inputSchema"]["type"] == "object"
        assert tool["outputSchema"] == output
        assert tool["annotations"] == ANNOTATIONS
        assert len(tool["description"]) > 40


@pytest.mark.req("PK-ARCH-013")
def test_generator_rejects_duplicates_unknown_names_and_drift() -> None:
    source = json.loads(
        (REPO / "ontology/source/mcp-tools.json").read_text("utf-8")
    )
    frozen = generate.packaged_schemas(REPO)
    data, problems = mcp_tools.manifest(source, frozen)
    assert not problems and data == packaged()
    twice = copy.deepcopy(source)
    twice["tools"].append(dict(twice["tools"][0]))
    assert mcp_tools.manifest(twice, frozen)[1]
    unknown = copy.deepcopy(source)
    unknown["tools"][0]["name"] = "write_file"
    assert mcp_tools.manifest(unknown, frozen)[1]
    edited = copy.deepcopy(source)
    edited["tools"][0]["description"] += " Edited."
    assert mcp_tools.manifest(edited, frozen)[0] != packaged()
    pages = mcp_tools.render(data, S.release, S.keys.data)
    for name, text in pages.items():
        assert (REPO / "docs/reference" / name).read_text("utf-8") == text


@pytest.mark.req("PK-MCP-048")
def test_every_catalog_code_has_a_next_action() -> None:
    codes = json.loads(S.data.read("diagnostics.json"))["codes"]
    assert not [code for code, e in codes.items() if not e.get("nextAction")]
    owned = {
        "invalid-argument": ("usage", "invocation", "error"),
        "unknown-profile": ("usage", "invocation", "error"),
        "profiles-outside-pin": ("usage", "invocation", "warning"),
        "item-not-found": ("usage", "item", "error"),
        "cursor-invalid": ("usage", "invocation", "error"),
        "cursor-stale": ("usage", "invocation", "error"),
        "request-too-large": ("usage", "server", "error"),
        "concurrency-limit": ("environment", "server", "error"),
        "request-timeout": ("environment", "server", "error"),
        "unknown-tool": ("usage", "invocation", "error"),
    }
    for name, (category, scope, severity) in owned.items():
        entry = codes[f"mcp-context-serving.{name}"]
        assert entry["category"] == category, name
        assert entry["scope"] == scope and entry["severity"] == severity
    assert codes["mcp-context-serving.cursor-stale"]["nextAction"] == "rerun"
    validator = S.schemas.validator(B + "cli/diagnostic.schema.json")
    made = S.catalog.make(
        "mcp-context-serving.unknown-profile",
        evidence={"profile": "marketing"},
        profile="marketing",
    )
    validator.validate(made.to_json())
    assert made.evidence == {"profile": "marketing"} and made.next_action


@pytest.mark.req("PK-ACC-046", "PK-MCP-080")
def test_principal_and_access_sets() -> None:
    principal = Principal("tester", ("b", "a"))
    S.schemas.validator(B + "access-control/principal.schema.json").validate(
        principal.to_json()
    )
    assert principal.to_json()["groups"] == ["a", "b"]
    snapshot = validating.snapshot(repos.governed())
    local = LocalAccess().access_set(principal, snapshot.served())
    assert local.may("get", "Standard", "root", "doc-style")
    # The set holds exactly the items given (verification round 1).
    assert local.may("list", "Skill", "root", "triage-ticket")
    assert not local.may("list", "Skill", "root", "missing")
    assert not local.may("write", "Standard", "root", "doc-style")
    policy = FakeAccess(hidden=[("Standard", "root", "doc-style")])
    hiding = policy.access_set(principal, snapshot.served())
    assert not hiding.may("get", "Standard", "root", "doc-style")
    assert hiding.may("get", "Standard", "root", "always-on")
    assert hiding.digest != local.digest and policy.calls == 1
    again = FakeAccess().access_set(principal, snapshot.served())
    assert again.digest == local.digest
