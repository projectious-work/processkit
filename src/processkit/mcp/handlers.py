"""MCP methods mapped to the serving session (PK-MCP-003, PK-MCP-059).

The adapter adds nothing to a result: arguments go to the session as
given, and the operation's data and diagnostics come back unchanged."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any

from processkit.core.kernel.diagnostics import DiagnosticCatalog
from processkit.core.operations.resources import Refused
from processkit.core.ports import Interrupt, Principal
from processkit.core.serving.catalog import JSON_TYPE
from processkit.core.serving.session import RequestContext, ServingSession
from processkit.mcp import jsonrpc, results
from processkit.mcp.jsonrpc import Rejection
from processkit.mcp.manifest import Manifest
from processkit.mcp.protocol import unknown_tool


@dataclass(frozen=True)
class Call:
    """What the transport knows about one request. The principal comes
    from the transport, never from tool arguments (PW-AGENT-040)."""

    principal: Principal
    interrupt: Interrupt
    correlation_id: str
    # The one clock reading of a shared-server request (PK-ACC-043).
    request_time: float | None = None


class Handlers:
    """The methods beyond the lifecycle; each starts one request of
    the session, so each sees one snapshot and one access set."""

    def __init__(
        self,
        session: ServingSession,
        manifest: Manifest,
        catalog: DiagnosticCatalog,
        contract: str,
    ) -> None:
        self._session = session
        self._manifest = manifest
        self._catalog = catalog
        self._contract = contract

    def methods(self) -> Mapping[str, Callable[[Any, Call], Any]]:
        return {
            "tools/call": self.tools_call,
            "resources/list": self.resources_list,
            "resources/read": self.resources_read,
            "resources/templates/list": self.templates_list,
            "prompts/list": self.prompts_list,
            "prompts/get": self.prompts_get,
        }

    def _request(self, call: Call) -> RequestContext:
        return self._session.request(
            call.principal,
            call.correlation_id,
            call.interrupt,
            call.request_time,
        )

    @staticmethod
    def _refuse(refused: Refused) -> Rejection:
        made = refused.diagnostic
        usage = made.category == "usage"
        code = jsonrpc.INVALID_PARAMS if usage else jsonrpc.INTERNAL_ERROR
        return Rejection(code, made)

    def instructions(self, call: Call) -> str:
        return self._session.briefing(self._request(call))

    def tools_call(self, params: dict[str, Any], call: Call) -> Any:
        name = params.get("name")
        if not isinstance(name, str) or name not in self._manifest.names():
            raise unknown_tool(self._catalog, name)
        given = params["arguments"] if "arguments" in params else {}
        done = self._session.call(self._request(call), name, given)
        return results.tool_result(done, name, self._contract)

    def resources_list(self, params: dict[str, Any], call: Call) -> Any:
        try:
            rows, following = self._session.resources_list(
                self._request(call), params.get("cursor")
            )
        except Refused as refused:
            raise self._refuse(refused) from None
        out: dict[str, Any] = {"resources": rows}
        if following is not None:
            out["nextCursor"] = following
        return out

    def resources_read(self, params: dict[str, Any], call: Call) -> Any:
        uri = params.get("uri")
        try:
            text = self._session.resource_read(self._request(call), uri)
        except Refused as refused:
            raise self._refuse(refused) from None
        return {"contents": [{"uri": uri, "mimeType": JSON_TYPE, "text": text}]}

    def templates_list(self, params: dict[str, Any], call: Call) -> Any:
        return {"resourceTemplates": []}

    def prompts_list(self, params: dict[str, Any], call: Call) -> Any:
        try:
            rows, following = self._session.prompts_list(
                self._request(call), params.get("cursor")
            )
        except Refused as refused:
            raise self._refuse(refused) from None
        out: dict[str, Any] = {"prompts": rows}
        if following is not None:
            out["nextCursor"] = following
        return out

    def prompts_get(self, params: dict[str, Any], call: Call) -> Any:
        try:
            description, text = self._session.prompt_get(
                self._request(call), params.get("name")
            )
        except Refused as refused:
            raise self._refuse(refused) from None
        out: dict[str, Any] = {
            "messages": [
                {"role": "user", "content": {"type": "text", "text": text}}
            ]
        }
        if description:
            out["description"] = description
        return out
