"""The SDK server of processkit (ANI-064): ``mcp.server.lowlevel.Server``
with the handlers of ``handlers.py`` and one middleware that keeps the
behavior the frozen specifications fix and the SDK does not give.

The middleware does five things, in this order, for every request:

1. admits it under ``mcp.max-concurrent-requests`` (stdio; the shared
   server counts in its own pipeline) and answers an excess request at
   once with ``-32000``;
2. gives the ``arguments`` of a ``tools/call`` to the session as the
   client sent them;
3. bounds the call by ``mcp.request-timeout-seconds`` and answers a late
   request with ``-32001``;
4. puts the level-0 briefing into the ``initialize`` result, built for
   this principal and this generation;
5. turns every error that is not one of processkit's into the shape of
   ``rpc-error.schema.json``: one diagnostic, at most 8192 bytes."""

from __future__ import annotations

import dataclasses
from collections.abc import Awaitable, Callable, Mapping
from contextlib import asynccontextmanager
from typing import Any

import anyio
import mcp_types as types
from mcp.server.context import ServerRequestContext
from mcp.server.lowlevel import Server
from mcp.server.models import InitializationOptions
from mcp.shared.exceptions import MCPError
from pydantic import ValidationError

from processkit.core.kernel.diagnostics import DiagnosticCatalog
from processkit.mcp import admission as slots
from processkit.mcp import jsonrpc
from processkit.mcp.handlers import RAW, Binding, Handlers, rejection
from processkit.mcp.intake import Intake, unknown_tool_diagnostic

SERVER_NAME = "processkit"

CallNext = Callable[[Any], Awaitable[Any]]

# Per method: the member that the session validates, the type that the
# SDK requires, and the value that stands in for a bad one while the SDK
# checks the request (None: the member is left out).
CHECKED: dict[str, tuple[str, type, str | None]] = {
    "tools/call": ("arguments", dict, None),
    "resources/read": ("uri", str, ""),
    "prompts/get": ("name", str, ""),
    "resources/list": ("cursor", str, None),
    "prompts/list": ("cursor", str, None),
}
MISSING = object()


def capabilities() -> types.ServerCapabilities:
    """``interfaces.yaml`` ``protocol.capabilities``."""
    return types.ServerCapabilities(
        tools=types.ToolsCapability(list_changed=False),
        resources=types.ResourcesCapability(
            list_changed=False, subscribe=False
        ),
        prompts=types.PromptsCapability(list_changed=False),
    )


class Shaping:
    """The middleware of the server (see the module text)."""

    def __init__(
        self,
        *,
        handlers: Handlers,
        intake: Intake,
        catalog: DiagnosticCatalog,
        admission: slots.Admission | None = None,
        timeout_seconds: int | None = None,
    ) -> None:
        self._handlers = handlers
        self._intake = intake
        self._catalog = catalog
        self._admission = admission
        self._timeout = timeout_seconds

    async def __call__(
        self, ctx: ServerRequestContext[Binding], call_next: CallNext
    ) -> Any:
        if ctx.request_id is None:
            return await call_next(ctx)
        try:
            return await self._request(ctx, call_next)
        except MCPError as error:
            raise self._shaped(ctx, error) from None
        except ValidationError:
            raise self._invalid_params(ctx) from None
        except Exception as error:  # noqa: BLE001 - a defect outside a tool
            made = self._catalog.make(
                "cli.internal-error", kind=type(error).__name__
            )
            raise rejection(
                jsonrpc.INTERNAL_ERROR, made, ctx.request_id
            ) from None

    async def _request(
        self, ctx: ServerRequestContext[Binding], call_next: CallNext
    ) -> Any:
        slot = self._admit(ctx)
        try:
            ctx = self._prepare(ctx)
            result = await self._bounded(ctx, call_next)
            if ctx.method == "initialize":
                result = dict(result)
                result["instructions"] = await self._handlers.briefing(ctx)
            return result
        finally:
            if slot is not None:
                slot.close()

    def _admit(self, ctx: ServerRequestContext[Binding]) -> slots.Slot | None:
        if self._admission is None:
            return None
        try:
            return self._admission.enter()
        except slots.Full:
            raise rejection(
                jsonrpc.CONCURRENCY_LIMIT,
                self._limit(
                    "concurrency-limit",
                    "max-concurrent-requests",
                    self._admission.maximum,
                ),
                ctx.request_id,
            ) from None

    def _limit(self, code: str, key: str, maximum: int) -> Any:
        return self._catalog.make(
            f"mcp-context-serving.{code}",
            evidence={"limit": f"mcp.{key}", "maximum": maximum},
            limit=f"mcp.{key}",
            maximum=maximum,
        )

    def _prepare(
        self, ctx: ServerRequestContext[Binding]
    ) -> ServerRequestContext[Binding]:
        """Keep the members that the session validates as the client
        sent them (``handlers.RAW``) and hand the SDK a request that
        passes its own type check."""
        params = ctx.params
        raw: dict[str, Any] = {}
        RAW.set(raw)
        if ctx.method not in CHECKED or not isinstance(params, Mapping):
            return ctx
        key, kind, stand_in = CHECKED[ctx.method]
        value = params.get(key, MISSING)
        if value is not MISSING:
            raw[key] = value
        if isinstance(value, kind) or (value is MISSING and stand_in is None):
            return ctx
        kept = {k: v for k, v in params.items() if k != key}
        if stand_in is not None:
            kept[key] = stand_in
        return dataclasses.replace(ctx, params=kept)

    async def _bounded(
        self, ctx: ServerRequestContext[Binding], call_next: CallNext
    ) -> Any:
        if self._timeout is None:
            return await call_next(ctx)
        with anyio.move_on_after(self._timeout) as scope:
            return await call_next(ctx)
        assert scope.cancelled_caught
        raise rejection(
            jsonrpc.REQUEST_TIMEOUT,
            self._limit(
                "request-timeout",
                "request-timeout-seconds",
                self._timeout,
            ),
            ctx.request_id,
        )

    # -- errors of the SDK --------------------------------------------
    def _invalid_params(self, ctx: ServerRequestContext[Binding]) -> MCPError:
        if ctx.method == "tools/call":
            made = unknown_tool_diagnostic(self._catalog, None)
        else:
            made = self._intake.invalid("params", "they are not valid")
        return rejection(jsonrpc.INVALID_PARAMS, made, ctx.request_id)

    def _shaped(
        self, ctx: ServerRequestContext[Binding], error: MCPError
    ) -> MCPError:
        """An error of processkit already is one diagnostic; one of the
        SDK (its own ``data`` is a method name or an empty string) is
        replaced."""
        data = error.data
        if isinstance(data, dict) and isinstance(data.get("code"), str):
            return error
        if error.code == jsonrpc.METHOD_NOT_FOUND:
            made = self._intake.invalid(
                "method", "the server has no such method"
            )
            return rejection(jsonrpc.METHOD_NOT_FOUND, made, ctx.request_id)
        if error.code == jsonrpc.INVALID_PARAMS:
            return self._invalid_params(ctx)
        if error.code == jsonrpc.INVALID_REQUEST:
            made = self._intake.invalid("method", "the request is not valid")
            return rejection(jsonrpc.INVALID_REQUEST, made, ctx.request_id)
        made = self._catalog.make("cli.internal-error", kind="MCPError")
        return rejection(jsonrpc.INTERNAL_ERROR, made, ctx.request_id)


def build(
    *,
    handlers: Handlers,
    intake: Intake,
    catalog: DiagnosticCatalog,
    release: Mapping[str, Any],
    admission: slots.Admission | None = None,
    timeout_seconds: int | None = None,
    binding: Binding | None = None,
) -> tuple[Server[Binding], InitializationOptions]:
    """The SDK server and its initialization options. ``binding`` is the
    one principal of a stdio connection; the shared server passes the
    binding of each request to ``serve_connection`` instead."""

    @asynccontextmanager
    async def lifespan(_: Server[Binding]):  # type: ignore[no-untyped-def]
        yield binding

    server: Server[Binding] = Server(
        SERVER_NAME,
        version=str(release["release"]),
        lifespan=lifespan,
        on_list_tools=handlers.list_tools,
        on_call_tool=handlers.call_tool,
        on_list_resources=handlers.list_resources,
        on_read_resource=handlers.read_resource,
        on_list_resource_templates=handlers.list_resource_templates,
        on_list_prompts=handlers.list_prompts,
        on_get_prompt=handlers.get_prompt,
    )
    # The default middleware is a span exporter; processkit emits no
    # telemetry (PK-SEC-005).
    server.middleware[:] = [
        Shaping(
            handlers=handlers,
            intake=intake,
            catalog=catalog,
            admission=admission,
            timeout_seconds=timeout_seconds,
        )
    ]
    options = server.create_initialization_options()
    options.capabilities = capabilities()
    return server, options
