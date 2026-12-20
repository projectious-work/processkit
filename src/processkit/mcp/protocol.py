"""The MCP lifecycle, versions, and the method table (PK-MCP-066;
baseline E-02, N-14)."""

from __future__ import annotations

import threading
from collections.abc import Callable, Mapping
from typing import Any

from processkit.core.kernel.diagnostics import Diagnostic, DiagnosticCatalog
from processkit.core.kernel.limits import Limits
from processkit.mcp import jsonrpc
from processkit.mcp.framing import OVERSIZE
from processkit.mcp.jsonrpc import Message, Rejection
from processkit.mcp.manifest import Manifest

CAPABILITIES = {
    "tools": {"listChanged": False},
    "resources": {"listChanged": False, "subscribe": False},
    "prompts": {"listChanged": False},
}
SERVER_NAME = "processkit"
INITIALIZE = "initialize"
PING = "ping"
CANCELLED = "notifications/cancelled"
NEW = "new"
READY = "ready"

Method = Callable[[Any, Any], Any]


def negotiate(requested: Any, supported: list[str]) -> str:
    """The requested version when supported, else the newest one."""
    return requested if requested in supported else supported[-1]


class Protocol:
    """Parses, admits, and answers messages. ``receive`` is cheap and
    runs in the reader; ``execute`` runs the method and may be slow.

    ``methods`` maps a method name to ``(params, call) -> result``; a
    method raises ``Rejection`` to answer with a JSON-RPC error."""

    def __init__(
        self,
        *,
        release: Mapping[str, Any],
        manifest: Manifest,
        catalog: DiagnosticCatalog,
        limits: Limits,
        max_request_bytes: int,
        methods: Mapping[str, Method],
        instructions: Callable[[Any], str],
        lifecycle: bool = True,
        declared: Callable[[str], bool] | None = None,
    ) -> None:
        self._release = release
        self._manifest = manifest
        self._catalog = catalog
        self._guard = jsonrpc.guard(limits, max_request_bytes)
        self._max = max_request_bytes
        self._methods = dict(methods)
        self._instructions = instructions
        self._lifecycle = lifecycle
        self._declared = declared
        self._lock = threading.Lock()
        self.state = NEW if lifecycle else READY

    # -- diagnostics of the transport (invariant I-23) ----------------
    def invalid(self, argument: str, reason: str) -> Diagnostic:
        return self._catalog.make(
            "mcp-context-serving.invalid-argument",
            evidence={"argument": argument},
            argument=argument,
            reason=reason,
        )

    def too_large(self) -> bytes:
        made = self._catalog.make(
            "mcp-context-serving.request-too-large",
            evidence={"limit": "mcp.max-request-bytes", "maximum": self._max},
            limit="mcp.max-request-bytes",
            maximum=self._max,
        )
        return self.error(None, jsonrpc.INVALID_REQUEST, made)

    def error(self, identifier: Any, code: int, made: Diagnostic) -> bytes:
        return jsonrpc.error_reply(identifier, code, made)

    def internal(self, identifier: Any, error: BaseException) -> bytes:
        made = self._catalog.make(
            "cli.internal-error", kind=type(error).__name__
        )
        return self.error(identifier, jsonrpc.INTERNAL_ERROR, made)

    # -- phases -------------------------------------------------------
    def receive(self, raw: object) -> Message | bytes | None:
        """A message to execute, a response to send now, or None."""
        if raw is OVERSIZE:
            return self.too_large()
        assert isinstance(raw, bytes)
        if len(raw) > self._max:
            return self.too_large()
        try:
            message = jsonrpc.parse(raw, self._catalog, self._guard)
        except Rejection as rejected:
            return self.error(rejected.id, rejected.code, rejected.diagnostic)
        if message.kind == jsonrpc.RESPONSE:
            return None
        if message.kind == jsonrpc.NOTIFICATION:
            return message if message.method == CANCELLED else None
        refusal = self._admit(message)
        if refusal is not None:
            return self.error(message.id, jsonrpc.INVALID_REQUEST, refusal)
        return message

    def _admit(self, message: Message) -> Diagnostic | None:
        if not self._lifecycle or message.method == PING:
            return None
        with self._lock:
            if message.method == INITIALIZE:
                if self.state != NEW:
                    return self.invalid("method", "initialize was already sent")
                self.state = READY
                return None
            if self.state == NEW:
                return self.invalid("method", "initialize was not sent yet")
        return None

    def execute(self, message: Message, call: Any) -> bytes:
        """Run one admitted request and return its response."""
        try:
            result = self._run(message, call)
        except Rejection as rejected:
            return self.error(message.id, rejected.code, rejected.diagnostic)
        except Exception as error:  # noqa: BLE001 - a defect outside a tool
            return self.internal(message.id, error)
        return jsonrpc.encode(jsonrpc.result_response(message.id, result))

    def _run(self, message: Message, call: Any) -> Any:
        method, params = message.method, message.params
        if params is not None and not isinstance(params, dict):
            if method == "tools/call":
                raise self.unknown_tool()
            raise Rejection(
                jsonrpc.INVALID_PARAMS,
                self.invalid("params", "it is not an object"),
            )
        params = params or {}
        if self._declared is not None and not self._declared(method):
            # A method without an operation declaration is never
            # dispatched (PK-ACC-045; PK1-P5 review F-03).
            raise Rejection(
                jsonrpc.METHOD_NOT_FOUND,
                self.invalid("method", "the server has no such method"),
            )
        if method == INITIALIZE:
            versions = list(self._release["mcpProtocolVersions"])
            return {
                "protocolVersion": negotiate(
                    params.get("protocolVersion"), versions
                ),
                "capabilities": {k: dict(v) for k, v in CAPABILITIES.items()},
                "serverInfo": {
                    "name": SERVER_NAME,
                    "version": self._release["release"],
                },
                "instructions": self._instructions(call),
            }
        if method == PING:
            return {}
        if method == "tools/list":
            return self._manifest.tools_list()
        handler = self._methods.get(method)
        if handler is None:
            raise Rejection(
                jsonrpc.METHOD_NOT_FOUND,
                self.invalid("method", "the server has no such method"),
            )
        return handler(params, call)

    def unknown_tool(self, name: Any = None) -> Rejection:
        return unknown_tool(self._catalog, name)


def unknown_tool(catalog: DiagnosticCatalog, name: Any = None) -> Rejection:
    """-32602 ``unknown-tool``; a name that is not a plain identifier
    is not echoed."""
    shown = "?"
    if isinstance(name, str) and name.isidentifier() and len(name) <= 64:
        shown = name
    made = catalog.make(
        "mcp-context-serving.unknown-tool",
        evidence={"tool": shown},
        tool=shown,
    )
    return Rejection(jsonrpc.INVALID_PARAMS, made)
