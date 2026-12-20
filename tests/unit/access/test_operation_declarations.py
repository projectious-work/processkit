"""The operation registry (WP5-08; PK-ACC-022, PK-ACC-045, component
part; review F-03: a method without a declaration fails closed)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
import yaml

from fakes import repos
from fakes.context import Serving, services
from processkit.cli import table
from processkit.core.access import declarations
from processkit.core.ports import Principal
from processkit.mcp.endpoint import McpEndpoint
from processkit.mcp.manifest import NAMES

S = services()
SPEC = Path(__file__).resolve().parents[3] / "docs" / "specs"
DECLARED = yaml.safe_load(
    (SPEC / "access-control/v1/interfaces.yaml").read_text("utf-8")
)["authorization"]["operation_declarations"]


def _verb(entry: dict) -> str | None:
    verb = str(entry["verb"]).split()[0]
    return {"none": None, "as": None, "same": "same"}.get(verb, verb)


@pytest.mark.req("PK-ACC-022", "PK-ACC-045")
def test_the_registry_equals_the_operation_declarations() -> None:
    mcp = {entry["operation"]: _verb(entry) for entry in DECLARED["mcp"]}
    ours = {d.operation: d.verb for d in declarations.MCP_OPERATIONS}
    assert ours == mcp
    cli: dict[str, str | None] = {}
    for entry in DECLARED["cli"]:
        for command in entry.get("commands", [entry.get("command")]):
            cli[command] = _verb(entry)
    assert {d.operation: d.verb for d in declarations.CLI_COMMANDS} == cli
    assert declarations.command("auth can-i").verb == "impersonate"


@pytest.mark.req("PK-ACC-022")
def test_every_tool_and_command_has_a_declaration() -> None:
    assert set(declarations.METHODS["tools/call"]) == set(NAMES)
    for tool in NAMES:
        assert declarations.tool_verb(tool) in ("get", "list", None)
    assert declarations.tool_verb("list") == "list"
    assert declarations.tool_verb("get_context") == "get"
    declared = {d.operation for d in declarations.CLI_COMMANDS}
    for command in table.COMMANDS:
        if command.path == "get":
            assert {"get TYPE", "get TYPE NAME"} <= declared
        else:
            assert command.path in declared, command.path
    for names in declarations.METHODS.values():
        for name in names:
            declarations.operation(name)
    with pytest.raises(KeyError):
        declarations.operation("delete")


def endpoint() -> tuple[McpEndpoint, Serving]:
    served = Serving(repos.governed())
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


@pytest.mark.req("PK-ACC-045", "PK-SEC-014")
def test_the_dispatch_table_is_declared_and_the_rest_fails_closed() -> None:
    made, served = endpoint()
    table_of_the_endpoint = {
        "initialize",
        "ping",
        "tools/list",
        *made.protocol._methods,
    }
    assert table_of_the_endpoint == set(declarations.METHODS)

    def ask(method: str, params=None):
        message = {"jsonrpc": "2.0", "id": 1, "method": method}
        if params is not None:
            message["params"] = params
        reply = made.handle(json.dumps(message).encode(), Principal("tester"))
        return json.loads(reply), reply

    for method in (
        "completion/complete",
        "logging/setLevel",
        "resources/subscribe",
        "resources/unsubscribe",
        "sampling/createMessage",
        "roots/list",
        "tools/cancel",
        "notifications/cancelled",
        "x",
    ):
        document, reply = ask(method, {})
        assert document["error"]["code"] == -32601, method
        assert reply.rpc_code == -32601
    # A handler that is wired without a declaration is not dispatched.
    made.protocol._methods["secret/dump"] = lambda params, call: {"all": 1}
    document, _ = ask("secret/dump", {})
    assert document["error"]["code"] == -32601
    document, _ = ask("ping")
    assert document["result"] == {}
    # Notifications have no effect and no answer (review F-03).
    for method in ("notifications/cancelled", "notifications/initialized"):
        raw = json.dumps({"jsonrpc": "2.0", "method": method, "params": {}})
        assert made.handle(raw.encode(), Principal("tester")) is None


@pytest.mark.req("PK-SEC-014", "PK-MCP-040")
def test_error_answers_carry_their_codes_for_the_http_status() -> None:
    made, _ = endpoint()
    principal = Principal("tester")
    cases = [
        (b"{", -32700, "security.malformed-input"),
        (b"[]", -32600, "security.malformed-input"),
        (
            b'[{"jsonrpc":"2.0","id":1,"method":"ping"}]',
            -32600,
            "security.malformed-input",
        ),
        (b'{"jsonrpc":"1.0","id":1,"method":"ping"}', -32600, None),
        (b"x" * 3000000, -32600, "mcp-context-serving.request-too-large"),
        (
            b'{"jsonrpc":"2.0","id":1,"method":"tools/call",'
            b'"params":{"name":"nope"}}',
            -32602,
            "mcp-context-serving.unknown-tool",
        ),
    ]
    for raw, code, diagnostic in cases:
        reply = made.handle(raw, principal)
        assert reply.rpc_code == code, raw[:40]
        if diagnostic:
            assert reply.diagnostic == diagnostic
        assert json.loads(reply)["error"]["code"] == code
    fine = made.handle(b'{"jsonrpc":"2.0","id":1,"method":"ping"}', principal)
    assert getattr(fine, "rpc_code", None) is None
