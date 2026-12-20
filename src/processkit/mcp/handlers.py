"""MCP methods mapped to the serving session (PK-MCP-003, PK-MCP-059).

The handlers are the ``on_*`` callbacks of the SDK server. The adapter
adds nothing to a result: arguments go to the session as given, and the
operation's data and diagnostics come back unchanged. The session is
synchronous, so every call runs on a worker thread of the SDK's
(``anyio``) thread pool, under its own cancel token: a cancelled or
timed-out request sets the token and the domain code stops."""

from __future__ import annotations

import asyncio
import contextvars
import threading
import uuid
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, TypeVar

import mcp_types as types
from mcp.server.context import ServerRequestContext
from mcp.shared.exceptions import MCPError

from processkit.core.kernel.diagnostics import DiagnosticCatalog
from processkit.core.operations.resources import Refused
from processkit.core.ports import Interrupt, Principal
from processkit.core.serving.catalog import JSON_TYPE
from processkit.core.serving.session import RequestContext, ServingSession
from processkit.mcp import admission, jsonrpc, results
from processkit.mcp.intake import unknown_tool_diagnostic
from processkit.mcp.interrupt import CancelToken
from processkit.mcp.manifest import Manifest

T = TypeVar("T")

# The members of a request that the session validates itself, exactly
# as the client sent them. The SDK checks their types before a handler
# runs and answers a bad one with a generic error; the session answers
# with the diagnostic of the operation (an unknown resource, a bad
# argument). The middleware (``sdk.Shaping``) stores the raw values.
RAW: contextvars.ContextVar[dict[str, Any]] = contextvars.ContextVar(
    "processkit_mcp_raw_members"
)


@dataclass(frozen=True)
class Binding:
    """What the transport knows about the connection or the request.
    The principal comes from the transport, never from tool arguments
    (PW-AGENT-040). The shared server also passes the one clock reading
    of the request (PK-ACC-043) and its correlation ID."""

    principal: Principal
    request_time: float | None = None
    correlation_id: str | None = None


@dataclass(frozen=True)
class Call:
    """What the session needs for one request."""

    principal: Principal
    interrupt: Interrupt
    correlation_id: str
    request_time: float | None = None


def refuse(refused: Refused) -> MCPError:
    made = refused.diagnostic
    usage = made.category == "usage"
    code = jsonrpc.INVALID_PARAMS if usage else jsonrpc.INTERNAL_ERROR
    return rejection(code, made)


def rejection(code: int, made: Any, identifier: Any = None) -> MCPError:
    """One JSON-RPC error with exactly one diagnostic, bounded to 8192
    bytes (``rpc-error.schema.json``, PK-MCP-081)."""
    body = jsonrpc.error_response(identifier, code, made)["error"]
    return MCPError(body["code"], body["message"], body["data"])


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
        self._tools = [
            types.Tool.model_validate(entry)
            for entry in manifest.tools_list()["tools"]
        ]

    # -- the bridge to the synchronous session ------------------------
    async def offload(
        self, ctx: ServerRequestContext[Binding], work: Callable[[Call], T]
    ) -> T:
        """Run ``work`` on a worker thread for the request of ``ctx``.
        When the request ends early (timeout, cancellation by the
        client, shutdown), the token is set and the caller does not
        wait for the thread; the thread keeps its concurrency slot
        until it ends."""
        binding = ctx.lifespan_context
        token = CancelToken()
        call = Call(
            binding.principal,
            token,
            binding.correlation_id or uuid.uuid4().hex,
            binding.request_time,
        )
        release = admission.hold()
        loop = asyncio.get_running_loop()
        future: asyncio.Future[T] = loop.create_future()

        def settle(setter: Callable[[Any], None], value: Any) -> None:
            if not future.done():
                setter(value)

        def body() -> None:
            try:
                outcome: tuple[Callable[[Any], None], Any] = (
                    future.set_result,
                    work(call),
                )
            except BaseException as error:  # noqa: BLE001 - handed over
                outcome = (future.set_exception, error)
            finally:
                release()
            try:
                loop.call_soon_threadsafe(settle, *outcome)
            except RuntimeError:
                pass  # the loop is closed: the server has stopped

        # A thread of its own, a daemon: work that outlives its request
        # must not keep the process alive (a pool thread would).
        threading.Thread(
            target=contextvars.copy_context().run, args=(body,), daemon=True
        ).start()
        try:
            return await future
        except BaseException:
            token.cancel()
            raise

    def _request(self, call: Call) -> RequestContext:
        return self._session.request(
            call.principal,
            call.correlation_id,
            call.interrupt,
            call.request_time,
        )

    # -- initialize ---------------------------------------------------
    async def briefing(self, ctx: ServerRequestContext[Binding]) -> str:
        return await self.offload(
            ctx, lambda call: self._session.briefing(self._request(call))
        )

    # -- tools --------------------------------------------------------
    async def list_tools(
        self,
        ctx: ServerRequestContext[Binding],
        params: types.PaginatedRequestParams | None,
    ) -> types.ListToolsResult:
        return types.ListToolsResult(
            tools=[tool.model_copy(deep=True) for tool in self._tools]
        )

    async def call_tool(
        self,
        ctx: ServerRequestContext[Binding],
        params: types.CallToolRequestParams,
    ) -> types.CallToolResult:
        name = params.name
        if name not in self._manifest.names():
            raise unknown_tool(self._catalog, name)
        raw = RAW.get({})
        given = raw["arguments"] if "arguments" in raw else {}

        def work(call: Call) -> types.CallToolResult:
            done = self._session.call(self._request(call), name, given)
            shown = results.tool_result(done, name, self._contract)
            return types.CallToolResult(
                content=[
                    types.TextContent(
                        type="text", text=shown["content"][0]["text"]
                    )
                ],
                structured_content=shown["structuredContent"],
                is_error=shown["isError"],
            )

        return await self.offload(ctx, work)

    # -- resources ----------------------------------------------------
    async def list_resources(
        self,
        ctx: ServerRequestContext[Binding],
        params: types.PaginatedRequestParams | None,
    ) -> types.ListResourcesResult:
        cursor = RAW.get({}).get("cursor")

        def work(call: Call) -> types.ListResourcesResult:
            try:
                rows, following = self._session.resources_list(
                    self._request(call), cursor
                )
            except Refused as refused:
                raise refuse(refused) from None
            return types.ListResourcesResult(
                resources=[types.Resource.model_validate(r) for r in rows],
                next_cursor=following,
            )

        return await self.offload(ctx, work)

    async def read_resource(
        self,
        ctx: ServerRequestContext[Binding],
        params: types.ReadResourceRequestParams,
    ) -> types.ReadResourceResult:
        uri = RAW.get({}).get("uri")

        def work(call: Call) -> types.ReadResourceResult:
            try:
                text = self._session.resource_read(self._request(call), uri)
            except Refused as refused:
                raise refuse(refused) from None
            return types.ReadResourceResult(
                contents=[
                    types.TextResourceContents(
                        uri=str(uri), mime_type=JSON_TYPE, text=text
                    )
                ]
            )

        return await self.offload(ctx, work)

    async def list_resource_templates(
        self,
        ctx: ServerRequestContext[Binding],
        params: types.PaginatedRequestParams | None,
    ) -> types.ListResourceTemplatesResult:
        return types.ListResourceTemplatesResult(resource_templates=[])

    # -- prompts ------------------------------------------------------
    async def list_prompts(
        self,
        ctx: ServerRequestContext[Binding],
        params: types.PaginatedRequestParams | None,
    ) -> types.ListPromptsResult:
        cursor = RAW.get({}).get("cursor")

        def work(call: Call) -> types.ListPromptsResult:
            try:
                rows, following = self._session.prompts_list(
                    self._request(call), cursor
                )
            except Refused as refused:
                raise refuse(refused) from None
            return types.ListPromptsResult(
                prompts=[types.Prompt.model_validate(r) for r in rows],
                next_cursor=following,
            )

        return await self.offload(ctx, work)

    async def get_prompt(
        self,
        ctx: ServerRequestContext[Binding],
        params: types.GetPromptRequestParams,
    ) -> types.GetPromptResult:
        name = RAW.get({}).get("name")

        def work(call: Call) -> types.GetPromptResult:
            try:
                description, text = self._session.prompt_get(
                    self._request(call), name
                )
            except Refused as refused:
                raise refuse(refused) from None
            message = types.PromptMessage(
                role="user",
                content=types.TextContent(type="text", text=text),
            )
            if description:
                return types.GetPromptResult(
                    description=description, messages=[message]
                )
            return types.GetPromptResult(messages=[message])

        return await self.offload(ctx, work)


def unknown_tool(catalog: DiagnosticCatalog, name: Any = None) -> MCPError:
    """-32602 ``unknown-tool``."""
    return rejection(
        jsonrpc.INVALID_PARAMS, unknown_tool_diagnostic(catalog, name)
    )
