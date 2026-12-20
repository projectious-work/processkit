"""The entrance of the MCP server: what happens to a message before
the SDK sees it (PK-MCP-040, PK-MCP-066, PK-MCP-081, PK-SEC-004).

The SDK owns the protocol (lifecycle, version negotiation, method
dispatch, cancellation, JSON-RPC encoding). This module keeps the parts
that the frozen specifications fix and that the SDK does not give:

* the size limit and the bounded, input-free rejection of a message
  that cannot be parsed (``mcp-context-serving@v1`` ``limits``);
* the protocol revisions of ``interfaces.yaml`` (``protocol``): the SDK
  also negotiates older revisions and opens the stateless
  ``2026-07-28`` era for a request that carries its envelope, so an
  unsupported ``protocolVersion`` is answered with the newest supported
  revision and the envelope key is removed;
* the answer of a rejected message, as ``rpc-error.schema.json``."""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from typing import Any

from mcp_types import PROTOCOL_VERSION_META_KEY

from processkit.core.kernel.diagnostics import Diagnostic, DiagnosticCatalog
from processkit.core.kernel.limits import Limits
from processkit.mcp import jsonrpc
from processkit.mcp.framing import OVERSIZE
from processkit.mcp.jsonrpc import Message, Rejection, Reply

SERVED = frozenset(
    {
        "initialize",
        "ping",
        "tools/list",
        "tools/call",
        "resources/list",
        "resources/read",
        "resources/templates/list",
        "prompts/list",
        "prompts/get",
    }
)
INITIALIZE = "initialize"
CANCELLED = "notifications/cancelled"
INITIALIZED = "notifications/initialized"
MAX_ID_CHARS = 4096


def negotiate(requested: Any, supported: Sequence[str]) -> str:
    """The requested revision when supported, else the newest one."""
    return requested if requested in supported else supported[-1]


def unknown_tool_diagnostic(
    catalog: DiagnosticCatalog, name: Any = None
) -> Diagnostic:
    """``unknown-tool``; a name that is not a plain identifier is not
    echoed."""
    shown = "?"
    if isinstance(name, str) and name.isidentifier() and len(name) <= 64:
        shown = name
    return catalog.make(
        "mcp-context-serving.unknown-tool",
        evidence={"tool": shown},
        tool=shown,
    )


class Intake:
    """Parses and admits messages; ``receive`` is cheap and runs in the
    reader of the transport."""

    def __init__(
        self,
        *,
        release: Mapping[str, Any],
        catalog: DiagnosticCatalog,
        limits: Limits,
        max_request_bytes: int,
        declared: Callable[[str], bool] | None = None,
    ) -> None:
        self._declared = declared
        self._versions = list(release["mcpProtocolVersions"])
        self._catalog = catalog
        self._guard = jsonrpc.guard(limits, max_request_bytes)
        self._max = max_request_bytes

    @property
    def versions(self) -> list[str]:
        return list(self._versions)

    # -- diagnostics of the transport (invariant I-23) ----------------
    def invalid(self, argument: str, reason: str) -> Diagnostic:
        return self._catalog.make(
            "mcp-context-serving.invalid-argument",
            evidence={"argument": argument},
            argument=argument,
            reason=reason,
        )

    def too_large(self) -> Reply:
        made = self._catalog.make(
            "mcp-context-serving.request-too-large",
            evidence={"limit": "mcp.max-request-bytes", "maximum": self._max},
            limit="mcp.max-request-bytes",
            maximum=self._max,
        )
        return self.error(None, jsonrpc.INVALID_REQUEST, made)

    def error(self, identifier: Any, code: int, made: Diagnostic) -> Reply:
        return jsonrpc.error_reply(identifier, code, made)

    def internal(self, identifier: Any, error: BaseException) -> Reply:
        made = self._catalog.make(
            "cli.internal-error", kind=type(error).__name__
        )
        return self.error(identifier, jsonrpc.INTERNAL_ERROR, made)

    # -- the entrance -------------------------------------------------
    def receive(self, raw: object) -> Message | Reply | None:
        """A message for the SDK, a response to send now, or None."""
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
            if message.method in (CANCELLED, INITIALIZED):
                return message
            return None
        if isinstance(message.id, str) and len(message.id) > MAX_ID_CHARS:
            # An answer must stay within 8192 bytes (PK-MCP-081).
            return self.error(
                None,
                jsonrpc.INVALID_REQUEST,
                self.invalid("id", "it is longer than 4096 characters"),
            )
        refusal = self._refusal(message)
        if refusal is not None:
            return refusal
        return self._sanitize(message)

    def _refusal(self, message: Message) -> Reply | None:
        """A request that no handler of the SDK would answer as the
        specification fixes it."""
        method, params = message.method, message.params
        if method not in SERVED or (
            self._declared is not None and not self._declared(method)
        ):
            # A method without an operation declaration is never
            # dispatched (PK-ACC-045; PK1-P5 review F-03).
            return self.error(
                message.id,
                jsonrpc.METHOD_NOT_FOUND,
                self.invalid("method", "the server has no such method"),
            )
        if params is not None and not isinstance(params, dict):
            if method == "tools/call":
                return self.error(
                    message.id,
                    jsonrpc.INVALID_PARAMS,
                    unknown_tool_diagnostic(self._catalog, None),
                )
            return self.error(
                message.id,
                jsonrpc.INVALID_PARAMS,
                self.invalid("params", "it is not an object"),
            )
        if method == "tools/call":
            name = (params or {}).get("name")
            if not isinstance(name, str):
                return self.error(
                    message.id,
                    jsonrpc.INVALID_PARAMS,
                    unknown_tool_diagnostic(self._catalog, name),
                )
        return None

    def _sanitize(self, message: Message) -> Message:
        params = message.params
        if not isinstance(params, dict):
            return message
        changed = dict(params)
        meta = changed.get("_meta")
        if isinstance(meta, dict) and PROTOCOL_VERSION_META_KEY in meta:
            changed["_meta"] = {
                key: value
                for key, value in meta.items()
                if key != PROTOCOL_VERSION_META_KEY
            }
        if message.method == INITIALIZE:
            changed["protocolVersion"] = negotiate(
                changed.get("protocolVersion"), self._versions
            )
            # A client that leaves out what the SDK requires of the
            # handshake is still answered, as it always was.
            if not isinstance(changed.get("capabilities"), dict):
                changed["capabilities"] = {}
            if not isinstance(changed.get("clientInfo"), dict):
                changed["clientInfo"] = {"name": "unknown", "version": "0"}
        return Message(message.kind, message.method, changed, message.id)
