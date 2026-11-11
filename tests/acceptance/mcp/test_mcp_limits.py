"""mcp-context-serving@v1 journey 11 and security@v1 journey 3 step 3, as
far as the stdio server shows them: request size, malformed protocol
input, unknown tools, bounded error payloads, and limit configuration."""

from __future__ import annotations

import json

import helpers_mcp as hm
import helpers_part1 as h1
import helpers_part2 as h2
import pytest

SMALL = "[mcp]\nmax-request-bytes = 4096\n"


@pytest.fixture
def gov(cli, git, repo):
    return hm.governed(cli, git, repo)


def check_rejection(response: dict, rpc_code: int, code: str) -> dict:
    """A JSON-RPC error of rpc-error.schema.json (PK-MCP-081)."""
    h1.assert_schema(response, hm.SLUG, "rpc-error.schema.json")
    assert "result" not in response
    assert response["error"]["code"] == rpc_code
    found = response["error"]["data"]
    h1.assert_schema(found, "cli", "diagnostic.schema.json")
    assert found["code"] == code
    assert found["severity"] == "error"
    assert len(hm.jcs(response).encode("utf-8")) <= 8192
    assert len(hm.jcs(found).encode("utf-8")) <= 4096
    return found


def still_serving(server) -> None:
    data = server.ok("get_context").data
    assert hm.names(data["items"]) == ["always-on"]


def request_line(request_id, size: int) -> bytes:
    """One tools/call line of exactly ``size`` bytes with its LF."""
    message = {"jsonrpc": "2.0", "id": request_id, "method": "tools/call",
               "params": {"name": "get_context",
                          "arguments": {"task": ""}}}
    base = len(json.dumps(message, separators=(",", ":")).encode()) + 1
    assert size > base
    message["params"]["arguments"]["task"] = "t" * (size - base)
    line = json.dumps(message, separators=(",", ":")).encode() + b"\n"
    assert len(line) == size
    return line


# --- request size ----------------------------------------------------------

@pytest.mark.req("PK-MCP-040", "PK-MCP-071", "PK-MCP-081", "PK-SEC-004",
                 "PK-SEC-017", "mcp-context-serving/J11", "security/J3")
def test_request_over_the_configured_size_is_rejected(cli, gov, home):
    with hm.serve(cli, gov, env=hm.operator_env(home, SMALL)) as server:
        request_id = server.new_id()
        server.send_raw(request_line(request_id, 5000))
        response = server.read()
        assert response["id"] in (request_id, None)
        found = check_rejection(response, -32600, hm.TOO_LARGE)
        assert found["category"] == "usage"
        assert found["scope"] == "server"
        assert found["nextAction"] == "fix-invocation"
        assert "ttttttttttttttttt" not in hm.jcs(response)
        still_serving(server)
        # A request within the limit is executed.
        request_id = server.new_id()
        server.send_raw(request_line(request_id, 3000))
        assert "result" in server.wait_for(request_id)
        still_serving(server)


@pytest.mark.req("PK-MCP-040", "PK-MCP-071", "PK-MCP-081", "PK-SEC-004",
                 "security/J3")
def test_default_request_size_limit_is_2_mebibytes(cli, gov):
    with hm.serve(cli, gov) as server:
        # 1 MiB is read and executed (the task then fails its own
        # schema bound, as a tool result).
        request_id = server.new_id()
        server.send_raw(request_line(request_id, 1048576))
        response = server.wait_for(request_id)
        call = hm.check_call(hm.ToolCall("get_context", {}, response))
        assert hm.INVALID_ARGUMENT in call.codes
        request_id = server.new_id()
        server.send_raw(request_line(request_id, 2097152 + 4096))
        response = server.read()
        assert response["id"] in (request_id, None)
        check_rejection(response, -32600, hm.TOO_LARGE)
        still_serving(server)


@pytest.mark.req("PK-SEC-019", "PK-SEC-017", "PK-MCP-071")
def test_environment_variables_do_not_set_request_limits(cli, gov):
    env = {"PROCESSKIT_MCP_MAX_REQUEST_BYTES": "100",
           "PROCESSKIT_MAX_REQUEST_BYTES": "100"}
    with hm.serve(cli, gov, env=env) as server:
        request_id = server.new_id()
        server.send_raw(request_line(request_id, 5000))
        response = server.wait_for(request_id)
        assert "result" in response


# --- malformed protocol input ---------------------------------------------

@pytest.mark.req("PK-MCP-081", "PK-SEC-004", "PK-SEC-022", "PK-MCP-085")
@pytest.mark.parametrize("line", [
    b'{"jsonrpc": "2.0", "id": 1, "method": "tools/list"',
    b'{"jsonrpc": "2.0", "id": 1, "method": tools/list}',
    b"SECRET-LOOKING-INPUT-0123456789 not json at all",
    b'{"jsonrpc": "2.0", "id": 1, "method": "tools/list"}}',
    b"\xff\xfe\x00garbage",
])
def test_unparsable_message_gets_a_parse_error(cli, gov, line):
    with hm.serve(cli, gov) as server:
        server.send_raw(line + b"\n")
        response = server.read()
        assert response["id"] is None
        check_rejection(response, -32700, "security.malformed-input")
        assert "SECRET-LOOKING-INPUT" not in hm.jcs(response)
        still_serving(server)
        server.close()
        assert "SECRET-LOOKING-INPUT" not in server.stderr


# --- unknown tool ----------------------------------------------------------

@pytest.mark.req("PK-MCP-081", "PK-MCP-024", "PK-MCP-003", "PK-MCP-085",
                 "mcp-context-serving/J11")
@pytest.mark.parametrize("name", ["write_file", "Get_Context", "lists",
                                  "create", "x" * 100000])
def test_unknown_tool_is_a_json_rpc_error(cli, gov, name):
    with hm.serve(cli, gov) as server:
        call = server.call(name, kind="Standard", content="{}")
        assert call.response["id"] is not None
        found = check_rejection(call.response, -32602, hm.UNKNOWN_TOOL)
        assert found["category"] == "usage"
        assert found["scope"] == "invocation"
        still_serving(server)


# --- isolation of pipelined requests --------------------------------------

@pytest.mark.req("PK-MCP-041", "PK-MCP-040", "mcp-context-serving/J11")
def test_pipelined_requests_do_not_share_context(cli, gov):
    plan = []
    for number in range(24):
        kind = number % 4
        if kind == 0:
            arguments = {"kind": "Standard", "name": "release-rules"}
        elif kind == 1:
            arguments = {"kind": "Standard", "name": "doc-style"}
        elif kind == 2:
            arguments = {"kind": "Standard", "name": f"missing-{number}"}
        else:
            arguments = {"kind": "Skill", "name": "triage-ticket",
                         "level": 3}
        plan.append((f"pipe-{number}", arguments))
    with hm.serve(cli, gov) as server:
        data = b"".join(
            json.dumps({"jsonrpc": "2.0", "id": request_id,
                        "method": "tools/call",
                        "params": {"name": "get", "arguments": arguments}},
                       separators=(",", ":")).encode() + b"\n"
            for request_id, arguments in plan)
        server.send_raw(data)
        responses = {}
        while len(responses) < len(plan):
            message = server.read()
            assert message["id"] not in responses
            responses[message["id"]] = message
        assert set(responses) == {request_id for request_id, _ in plan}
        for request_id, arguments in plan:
            call = hm.check_call(
                hm.ToolCall("get", arguments, responses[request_id]))
            if arguments["name"].startswith("missing"):
                assert call.codes == [hm.NOT_FOUND]
            elif arguments.get("level") == 3:
                assert call.codes == [hm.INVALID_ARGUMENT]
            else:
                assert call.diagnostics == []
                assert call.data["metadata"]["name"] == arguments["name"]
        texts = {hm.jcs(responses[i]["result"]) for i, a in plan
                 if a["name"] == "release-rules"}
        assert len(texts) == 1


# --- limit configuration ---------------------------------------------------

@pytest.mark.req("PK-MCP-071", "PK-SEC-017", "PK-SEC-019",
                 "mcp-context-serving/J11")
def test_project_configuration_cannot_set_a_request_limit(cli, git, gov):
    h2.append_toml(gov / "processkit.toml",
                   "\n[mcp]\nmax-request-bytes = 1\n")
    git.commit_all(gov, "project limit")
    result = cli("config", "view", "-o", "json", cwd=gov)
    h2.expect_error(result, "cli.config-forbidden-key", 1)
    served = cli("mcp", "serve", "--stdio", cwd=gov)
    assert served.returncode == 1, served.stderr
    assert "cli.config-forbidden-key" in served.stderr
    assert served.stdout.strip() == ""


OUT_OF_RANGE = [
    ("max-request-bytes", 0), ("max-request-bytes", 33554433),
    ("max-concurrent-requests", 0), ("max-concurrent-requests", 1025),
    ("request-timeout-seconds", 0), ("request-timeout-seconds", 301),
    ("list-max-items", 0), ("list-max-items", 1001),
    ("max-request-bytes", -1),
]


@pytest.mark.req("PK-MCP-071", "PK-SEC-020", "PK-MCP-040",
                 "mcp-context-serving/J11")
@pytest.mark.parametrize("key,value", OUT_OF_RANGE)
def test_operator_limit_out_of_range_is_never_clamped(
        cli, gov, home, key, value):
    path = h1.operator_config(home, f"[mcp]\n{key} = {value}\n")
    result = cli("config", "view", "--config", str(path), "-o", "json",
                 cwd=gov)
    h2.expect_error(result, "cli.config-invalid-value", 1)
    served = cli("mcp", "serve", "--stdio", "--config", str(path),
                 cwd=gov)
    assert served.returncode == 1, served.stderr
    assert "cli.config-invalid-value" in served.stderr
    assert served.stdout.strip() == ""


@pytest.mark.req("PK-MCP-071", "PK-SEC-020")
def test_operator_limits_at_their_ceilings_are_accepted(cli, gov, home):
    body = ("[mcp]\nmax-request-bytes = 33554432\n"
            "max-concurrent-requests = 1024\n"
            "request-timeout-seconds = 300\nlist-max-items = 1000\n")
    path = h1.operator_config(home, body)
    result = cli("config", "view", "--config", str(path), "-o", "json",
                 cwd=gov)
    h2.envelope(result, command="config view", rc=0)
    with hm.serve(cli, gov, env={"PROCESSKIT_CONFIG": str(path)}) as server:
        page = server.ok("list", kind="Standard", limit=1000)
        assert len(page.data["items"]) == 3
        server.fail("list", hm.INVALID_ARGUMENT, kind="Standard",
                    limit=1001)
