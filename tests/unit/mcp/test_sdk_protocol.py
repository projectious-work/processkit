"""The protocol revisions of the server and the SDK exchange behind
them (PK-MCP-066, PK-SEC-014, ANI-064)."""

from __future__ import annotations

import json

import pytest

from fakes import repos
from fakes.context import Serving, services
from processkit.mcp.endpoint import McpEndpoint

S = services()
SUPPORTED = ["2025-06-18", "2025-11-25"]
CLIENT = {"name": "unit", "version": "0"}


def endpoint(**options) -> tuple[McpEndpoint, Serving]:
    served = Serving(repos.governed(), **options)
    made = McpEndpoint(
        session=served.session,
        release=S.release,
        data=S.data,
        catalog=served.base.catalog,
        limits=served.base.settings.limits,
        max_request_bytes=2097152,
        lifecycle=False,
    )
    return made, served


def ask(made: McpEndpoint, served: Serving, method: str, params=None) -> dict:
    message = {"jsonrpc": "2.0", "id": 1, "method": method}
    if params is not None:
        message["params"] = params
    reply = made.handle(json.dumps(message).encode(), served.principal)
    return json.loads(reply)


def test_the_release_lists_the_revisions_that_the_tests_negotiate() -> None:
    assert S.release["mcpProtocolVersions"] == SUPPORTED


@pytest.mark.req("PK-MCP-066", "PK-SEC-013", "PK-SEC-014")
@pytest.mark.parametrize("version", SUPPORTED)
def test_each_supported_revision_is_negotiated(version: str) -> None:
    made, served = endpoint()
    reply = ask(
        made,
        served,
        "initialize",
        {
            "protocolVersion": version,
            "capabilities": {},
            "clientInfo": CLIENT,
        },
    )
    result = reply["result"]
    assert result["protocolVersion"] == version
    assert result["serverInfo"] == {
        "name": "processkit",
        "version": S.release["release"],
    }
    assert result["capabilities"] == {
        "tools": {"listChanged": False},
        "resources": {"listChanged": False, "subscribe": False},
        "prompts": {"listChanged": False},
    }
    assert result["instructions"] == served.session.briefing(served.request())
    # The exchange that follows runs at the negotiated revision: the
    # tool contract of the revision (output schemas, structured
    # content) is served unchanged.
    reply = made.execute(
        made.receive(
            json.dumps(
                {
                    "jsonrpc": "2.0",
                    "id": 2,
                    "method": "tools/call",
                    "params": {
                        "name": "ontology",
                        "arguments": {},
                    },
                }
            ).encode()
        ),
        served.principal,
        protocol_version=version,
    )
    result = json.loads(reply)["result"]
    assert result["structuredContent"]["tool"] == "ontology"
    listed = ask(made, served, "tools/list")["result"]
    assert listed == json.loads(S.data.read("mcp-tools.json"))


@pytest.mark.req("PK-MCP-066")
@pytest.mark.parametrize(
    "asked",
    ["2024-11-05", "2025-03-26", "2026-07-28", "2099-01-01", "x", None, 7],
)
def test_any_other_revision_is_answered_with_the_newest(asked) -> None:
    made, served = endpoint()
    params = {"capabilities": {}, "clientInfo": CLIENT}
    if asked is not None:
        params["protocolVersion"] = asked
    reply = ask(made, served, "initialize", params)
    assert reply["result"]["protocolVersion"] == SUPPORTED[-1]


@pytest.mark.req("PK-MCP-066")
def test_the_stateless_era_of_the_sdk_is_not_offered() -> None:
    made, served = endpoint()
    key = "io.modelcontextprotocol/protocolVersion"
    meta = {key: "2026-07-28", "other": "kept"}
    reply = ask(made, served, "tools/list", {"_meta": meta})
    assert reply["result"] == json.loads(S.data.read("mcp-tools.json"))
    reply = ask(made, served, "server/discover", {"_meta": meta})
    assert reply["error"]["code"] == -32601
