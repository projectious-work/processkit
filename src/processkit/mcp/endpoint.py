"""The MCP endpoint: the SDK server over one serving session (plan
section 4.8). The stdio server runs it as a connection
(``stdio.py``); the shared server of PK1-P5 calls ``execute`` once per
HTTP request, which is the stateless form of the Streamable HTTP
transport (PK-SEC-024): one request, one SDK exchange, no session."""

from __future__ import annotations

import asyncio
import concurrent.futures
import math
import threading
import uuid
from collections.abc import Mapping
from typing import Any

import anyio
import mcp_types as types
from mcp.server.connection import Connection
from mcp.server.lowlevel import Server
from mcp.server.models import InitializationOptions
from mcp.server.runner import serve_connection
from mcp.shared.jsonrpc_dispatcher import JSONRPCDispatcher
from mcp.shared.message import SessionMessage

from processkit.core.access import declarations
from processkit.core.kernel.diagnostics import Diagnostic, DiagnosticCatalog
from processkit.core.kernel.limits import Limits
from processkit.core.ports import Interrupt, Principal, ReleaseData
from processkit.core.serving.session import ServingSession
from processkit.mcp import admission as slots
from processkit.mcp import sdk
from processkit.mcp.handlers import Binding, Handlers
from processkit.mcp.intake import Intake
from processkit.mcp.interrupt import CancelToken
from processkit.mcp.jsonrpc import Message, Reply
from processkit.mcp.manifest import Manifest


class _LoopThread:
    """One event loop on a daemon thread for the stateless exchanges of
    the shared server, whose own threads are synchronous."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._loop: asyncio.AbstractEventLoop | None = None

    def loop(self) -> asyncio.AbstractEventLoop:
        with self._lock:
            if self._loop is None:
                loop = asyncio.new_event_loop()
                started = threading.Event()

                def run() -> None:
                    asyncio.set_event_loop(loop)
                    loop.call_soon(started.set)
                    loop.run_forever()

                threading.Thread(
                    target=run, name="mcp-sdk-loop", daemon=True
                ).start()
                started.wait()
                self._loop = loop
            return self._loop


# One loop for the process: the shared server has one endpoint, and the
# tests make many.
_LOOP = _LoopThread()


class McpEndpoint:
    """Wires the manifest, the intake, and the handlers to one serving
    session, and the SDK server over them."""

    def __init__(
        self,
        *,
        session: ServingSession,
        release: Mapping[str, Any],
        data: ReleaseData,
        catalog: DiagnosticCatalog,
        limits: Limits,
        max_request_bytes: int,
        lifecycle: bool = True,
    ) -> None:
        self.manifest = Manifest(data)
        self.lifecycle = lifecycle
        self._catalog = catalog
        self._release = release
        self._handlers = Handlers(
            session, self.manifest, catalog, release["mcpToolContractVersion"]
        )
        self.intake = Intake(
            release=release,
            catalog=catalog,
            limits=limits,
            max_request_bytes=max_request_bytes,
            declared=declarations.method_declared,
        )
        # The server of the stateless exchange; its principal and its
        # request time are the binding of each call.
        self._stateless: tuple[Server[Binding], InitializationOptions] = (
            sdk.build(
                handlers=self._handlers,
                intake=self.intake,
                catalog=catalog,
                release=release,
            )
        )

    # -- diagnostics and the entrance ---------------------------------
    def make(self, code: str, **facts: Any) -> Diagnostic:
        """Transport diagnostics come from the catalog (invariant I-23)."""
        return self._catalog.make(code, **facts)

    def invalid(self, argument: str, reason: str) -> Diagnostic:
        return self.intake.invalid(argument, reason)

    def error(self, identifier: Any, code: int, made: Diagnostic) -> Reply:
        return self.intake.error(identifier, code, made)

    def internal(self, identifier: Any, error: BaseException) -> Reply:
        return self.intake.internal(identifier, error)

    def receive(self, raw: object) -> Message | Reply | None:
        """Parse and admit: a message for the SDK, a response, or None."""
        return self.intake.receive(raw)

    # -- the stdio connection -----------------------------------------
    def connection(
        self,
        principal: Principal,
        *,
        max_concurrent: int,
        timeout_seconds: int,
    ) -> tuple[Server[Binding], InitializationOptions]:
        """The SDK server of one stdio connection."""
        return sdk.build(
            handlers=self._handlers,
            intake=self.intake,
            catalog=self._catalog,
            release=self._release,
            admission=slots.Admission(max_concurrent),
            timeout_seconds=timeout_seconds,
            binding=Binding(principal),
        )

    # -- the stateless exchange of the shared server ------------------
    def execute(
        self,
        message: Message,
        principal: Principal,
        interrupt: CancelToken | Interrupt | None = None,
        request_time: float | None = None,
        correlation_id: str | None = None,
        protocol_version: str | None = None,
    ) -> Reply:
        """Run one admitted request for ``principal``. The shared
        server passes the request time and the correlation ID of the
        HTTP request; each call has its own SDK exchange and its own
        cancel token, so no state is shared through a client-chosen
        id."""
        binding = Binding(
            principal, request_time, correlation_id or uuid.uuid4().hex
        )
        versions = self.intake.versions
        version = (
            protocol_version if protocol_version in versions else versions[-1]
        )
        pending = asyncio.run_coroutine_threadsafe(
            self._exchange(message, binding, version), _LOOP.loop()
        )
        if isinstance(interrupt, CancelToken):
            interrupt.on_cancel(pending.cancel)
        try:
            return pending.result()
        except concurrent.futures.CancelledError:
            return self.internal(message.id, asyncio.CancelledError())
        except Exception as error:  # noqa: BLE001 - a defect outside a tool
            return self.internal(message.id, error)

    async def _exchange(
        self, message: Message, binding: Binding, version: str
    ) -> Reply:
        server, options = self._stateless
        read_send, read_recv = anyio.create_memory_object_stream[
            SessionMessage | Exception
        ](math.inf)
        write_send, write_recv = anyio.create_memory_object_stream[
            SessionMessage
        ](math.inf)
        dispatcher: JSONRPCDispatcher[Any] = JSONRPCDispatcher(
            read_recv, write_send, inline_methods=frozenset({"initialize"})
        )
        connection = Connection.from_envelope(version, None, None)
        request = types.JSONRPCRequest(
            jsonrpc="2.0",
            id=message.id,
            method=message.method,
            params=message.params,
        )
        async with anyio.create_task_group() as tasks:
            tasks.start_soon(
                lambda: serve_connection(
                    server,
                    dispatcher,
                    connection=connection,
                    lifespan_state=binding,
                    init_options=options,
                )
            )
            try:
                await read_send.send(SessionMessage(request))
                answer = await write_recv.receive()
            finally:
                # The end of the input ends the exchange.
                read_send.close()
        return reply_of(answer.message)

    def handle(self, raw: object, principal: Principal) -> bytes | None:
        """One message in, at most one message out."""
        received = self.receive(raw)
        if received is None or isinstance(received, bytes):
            return received
        if received.id is None:
            return None
        return self.execute(received, principal)


def reply_of(message: Any) -> Reply:
    """The encoded answer, with its JSON-RPC code and its diagnostic
    code, so that the shared server can choose the HTTP status without
    parsing its own output (baseline N-12)."""
    raw = message.model_dump_json(by_alias=True, exclude_unset=True)
    made = Reply(raw.encode())
    if isinstance(message, types.JSONRPCError):
        made.rpc_code = message.error.code
        found = message.error.data
        if isinstance(found, dict) and isinstance(found.get("code"), str):
            made.diagnostic = found["code"]
    return made
