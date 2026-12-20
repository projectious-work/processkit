"""MCP conformance of ``processkit mcp serve --stdio`` (ANI-065).

Part 1 drives the server with the official Python SDK client: initialize,
list every tool, resource, and prompt, call every tool with valid and with
invalid input. Part 2 runs the server as a raw subprocess and checks that
every stdout line is a JSON-RPC 2.0 message.

The SDK's ``call_tool`` validates structured content against the tool's
``outputSchema``, which refers to a schema URL the client cannot resolve
offline; the test therefore sends ``tools/call`` through the session's
``send_request`` and checks the result against the shipped schemas itself.
"""

from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path
from typing import Any

import pytest
from mcp import ClientSession, StdioServerParameters, types
from mcp.client.stdio import stdio_client
from mcp_support import governed_repository

from fakes import repos
from fakes.context import services
from fakes.mcpclient import Client, environment

B = "https://schemas.projectious.work/processkit/v1/"
TOOL_RESULT = services().schemas.validator(
    B + "mcp-context-serving/tool-result.schema.json"
)
DRAFT = repos.dumps(repos.standard("conformance-draft"))

# One valid input per tool, derived from the governed fixture repository.
VALID: dict[str, dict[str, Any]] = {
    "get_context": {"task": "triage a new ticket", "profiles": ["service"]},
    "list": {"kind": "Skill"},
    "get": {"kind": "Skill", "name": "triage-ticket"},
    "explain": {"kind": "Skill", "name": "triage-ticket"},
    "validate": {"kind": "Standard", "content": DRAFT},
    "ontology": {"concept": "Skill"},
}
# Invalid inputs per tool: the server answers with a tool result whose
# isError is true and an ``mcp-context-serving.invalid-argument``
# diagnostic (PK-MCP-061, 062, 082), never with a crash or a protocol error.
INVALID: dict[str, dict[str, Any]] = {
    "get_context": {"task": "x", "level": 5},
    "list": {},
    "get": {"kind": "Skill", "name": "triage-ticket", "level": 2},
    "explain": {"kind": "Skill"},
    "validate": {"kind": "Skill"},
    "ontology": {"concept": ""},
}


@pytest.fixture()
def root(git_env: Path) -> Path:
    return governed_repository(git_env / "repo")


def parameters(root: Path) -> StdioServerParameters:
    return StdioServerParameters(
        command=sys.executable,
        args=["-m", "processkit", "mcp", "serve", "--stdio"],
        cwd=str(root),
        env=environment(),
    )


async def call(session: ClientSession, name: str, arguments: dict):
    request = types.CallToolRequest(
        params=types.CallToolRequestParams(name=name, arguments=arguments)
    )
    return await session.send_request(request, types.CallToolResult)


async def conformance(root: Path) -> None:
    async with stdio_client(parameters(root)) as (read, write):
        async with ClientSession(read, write) as session:
            init = await session.initialize()
            assert init.server_info.name == "processkit"
            caps = init.capabilities

            listed = (await session.list_tools()).tools
            names = [tool.name for tool in listed]
            assert names
            assert len(names) == len(set(names))
            missing = sorted(set(names) - set(VALID))
            assert not missing, (
                f"tools {missing} are listed but have no valid-input case "
                "in VALID and INVALID of test_sdk_conformance.py"
            )
            assert sorted(set(VALID) | set(INVALID)) == sorted(names), (
                "VALID/INVALID name a tool the server does not list"
            )

            if caps.resources:
                resources = (await session.list_resources()).resources
                assert resources
                for resource in resources:
                    read_result = await session.read_resource(resource.uri)
                    assert read_result.contents, resource.uri
                    json.loads(read_result.contents[0].text)
            if caps.prompts:
                prompts = (await session.list_prompts()).prompts
                assert prompts
                for prompt in prompts:
                    got = await session.get_prompt(prompt.name)
                    assert len(got.messages) == 1, prompt.name

            for name in names:
                ok = await call(session, name, VALID[name])
                assert ok.is_error is False, (name, ok.structured_content)
                document = ok.structured_content
                TOOL_RESULT.validate(document)
                assert document["tool"] == name
                assert json.loads(ok.content[0].text) == document

                bad = await call(session, name, INVALID[name])
                assert bad.is_error is True, (name, bad.structured_content)
                TOOL_RESULT.validate(bad.structured_content)
                codes = {
                    d["code"] for d in bad.structured_content["diagnostics"]
                }
                assert "mcp-context-serving.invalid-argument" in codes, (
                    name,
                    codes,
                )

            with pytest.raises(Exception, match="No tool is named"):
                await call(session, "no_such_tool", {})


def test_sdk_client_lists_and_calls_every_tool(root: Path) -> None:
    asyncio.run(asyncio.wait_for(conformance(root), 60))


def test_every_stdout_line_is_a_jsonrpc_message(root: Path) -> None:
    client = Client(root, "--stdio")
    try:
        client.initialize()
        client.request("tools/list")
        client.request("resources/list")
        client.request("prompts/list")
        for name, arguments in VALID.items():
            client.request("tools/call", {"name": name, "arguments": arguments})
        client.request("tools/call", {"name": "list", "arguments": {}})
        client.request("tools/call", {"name": "no_such_tool", "arguments": {}})
        client.send(b"{not json")  # a parse error is answered, not fatal
        client.read()
        code, _ = client.close()
    finally:
        client.kill()
    assert code == 0
    assert client.lines
    for line in client.lines:
        assert line.endswith(b"\n"), line
        message = json.loads(line)
        assert isinstance(message, dict), line
        assert message["jsonrpc"] == "2.0", line
        if "method" in message:
            assert isinstance(message["method"], str), line
        else:
            assert ("result" in message) != ("error" in message), line
            assert "id" in message, line
