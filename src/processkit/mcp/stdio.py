"""The stdio server: one SDK connection over the two binary streams
(PK-MCP-001, PK-MCP-043; baseline N-25).

processkit does not use the SDK's ``stdio_server`` transport, because
it reads a line without a bound, and the frozen limit
``mcp.max-request-bytes`` is read at most to the limit plus one byte.
Its own reader (``framing.LineReader``) and writer feed and drain the
same pair of streams that ``stdio_server`` would give to
``Server.run``.

The SDK ends a connection at once when its input ends and cancels the
requests in flight. processkit answers them first: the end of the
input is passed on when every admitted request has its answer, or at
the request timeout plus one second."""

from __future__ import annotations

import asyncio
import math
import threading
from collections.abc import Callable
from typing import BinaryIO

import anyio
import mcp_types as types
from mcp.server.lowlevel import Server
from mcp.server.models import InitializationOptions
from mcp.shared.message import SessionMessage

from processkit.core.ports import Principal
from processkit.mcp import jsonrpc
from processkit.mcp.endpoint import McpEndpoint
from processkit.mcp.framing import LineReader, LineWriter
from processkit.mcp.handlers import Binding
from processkit.mcp.intake import CANCELLED
from processkit.mcp.jsonrpc import NOTIFICATION, Message

TICK_SECONDS = 0.05


class StdioServer:
    """One MCP session over two binary streams. Standard output carries
    protocol messages only (invariant I-22)."""

    def __init__(
        self,
        endpoint: McpEndpoint,
        stdin: BinaryIO,
        stdout: BinaryIO,
        principal: Principal,
        *,
        max_request_bytes: int,
        max_concurrent: int,
        timeout_seconds: int,
        disarm: Callable[[], None] | None = None,
        pending: Callable[[], int | None] | None = None,
    ) -> None:
        self._endpoint = endpoint
        self._reader = LineReader(stdin, max_request_bytes)
        self._writer = LineWriter(stdout)
        self._timeout = timeout_seconds
        self._disarm = disarm or (lambda: None)
        self._pending = pending
        self._server: Server[Binding]
        self._options: InitializationOptions
        self._server, self._options = endpoint.connection(
            principal,
            max_concurrent=max_concurrent,
            timeout_seconds=timeout_seconds,
        )
        self.interrupted = False
        # Touched by the event loop only.
        self._state = "new" if endpoint.lifecycle else "ready"
        self._outstanding: set[str] = set()
        self._ended = False
        self._loop: asyncio.AbstractEventLoop | None = None

    # -- the connection -----------------------------------------------
    def run(self) -> int:
        """Serve until end of input or a termination signal.

        At end of input the admitted requests are answered, each
        bounded by the request timeout, and the exit code is 0. A
        signal abandons them; ``interrupted`` is then true and nothing
        further is written. The signal handler of the CLI raises
        ``KeyboardInterrupt`` until it is disarmed; inside an event
        loop that exception would end a task group in the middle of
        its work, so the server disarms it at once and watches the
        pending signal itself (a signal that arrives before that
        raises here, outside the loop). Either way the shutdown is
        ordered: stop writing, then end the loop; work still running
        is on daemon threads."""
        try:
            self._disarm()
            anyio.run(self._serve)
        except KeyboardInterrupt:
            self.interrupted = True
        finally:
            try:
                self.close()
            except KeyboardInterrupt:
                self.interrupted = True
                self.close()
        return 0

    def close(self) -> None:
        """Write nothing further; safe to call twice."""
        self._writer.close()

    async def _serve(self) -> None:
        self._loop = asyncio.get_running_loop()
        self._read_send, read_recv = anyio.create_memory_object_stream[
            SessionMessage | Exception
        ](math.inf)
        write_send, write_recv = anyio.create_memory_object_stream[
            SessionMessage
        ](math.inf)
        self._write_send = write_send
        threading.Thread(
            target=self._read, name="mcp-stdin", daemon=True
        ).start()
        with anyio.CancelScope() as scope:
            async with anyio.create_task_group() as tasks:
                tasks.start_soon(self._write, write_recv)
                if self._pending is not None:
                    tasks.start_soon(self._watch, scope)
                await self._server.run(read_recv, write_send, self._options)
                tasks.cancel_scope.cancel()

    async def _watch(self, scope: anyio.CancelScope) -> None:
        """End the connection when SIGTERM or SIGINT is pending."""
        assert self._pending is not None
        while self._pending() is None:
            await anyio.sleep(TICK_SECONDS)
        self.interrupted = True
        self._writer.close()  # no further line, whatever the SDK says
        scope.cancel()

    # -- output -------------------------------------------------------
    async def _write(
        self, answers: anyio.abc.ObjectReceiveStream[SessionMessage]
    ) -> None:
        async with answers:
            async for answer in answers:
                message = answer.message
                if isinstance(
                    message, types.JSONRPCResponse | types.JSONRPCError
                ):
                    self._outstanding.discard(str(message.id))
                    self._maybe_end()
                line = message.model_dump_json(
                    by_alias=True, exclude_unset=True
                ).encode()
                await anyio.to_thread.run_sync(self._writer.write, line)

    def _answer(self, response: dict) -> None:
        """An answer of the server itself, in order with the others."""
        message = types.jsonrpc_message_adapter.validate_python(response)
        try:
            self._write_send.send_nowait(SessionMessage(message))
        except (anyio.ClosedResourceError, anyio.BrokenResourceError):
            pass

    # -- input --------------------------------------------------------
    def _read(self) -> None:
        """The reader thread: frames, parses, and bounds each line; an
        answer to a rejected line is written at once, a message for the
        SDK goes to the event loop."""
        loop = self._loop
        assert loop is not None
        try:
            for raw in self._reader:
                received = self._endpoint.receive(raw)
                if received is None:
                    continue
                if isinstance(received, bytes):
                    self._writer.write(received)
                    continue
                loop.call_soon_threadsafe(self._deliver, received)
            loop.call_soon_threadsafe(self._end_of_input)
        except RuntimeError:
            pass  # the loop is closed: the server has stopped

    def _deliver(self, message: Message) -> None:
        """Hand one message to the SDK (event loop)."""
        if message.kind == NOTIFICATION:
            params = message.params
            if message.method == CANCELLED and isinstance(params, dict):
                self._outstanding.discard(str(params.get("requestId")))
                self._maybe_end()
            self._push(
                types.JSONRPCNotification(
                    jsonrpc="2.0", method=message.method, params=message.params
                )
            )
            return
        refusal = self._admit(message)
        if refusal is not None:
            self._answer(jsonrpc.error_response(message.id, *refusal))
            return
        self._outstanding.add(str(message.id))
        self._push(
            types.JSONRPCRequest(
                jsonrpc="2.0",
                id=message.id,
                method=message.method,
                params=message.params,
            )
        )

    def _admit(self, message: Message):
        """The lifecycle and the identifiers of the connection."""
        invalid = self._endpoint.invalid
        if str(message.id) in self._outstanding:
            return (
                jsonrpc.INVALID_REQUEST,
                invalid("id", "a request with this id is still running"),
            )
        if not self._endpoint.lifecycle or message.method == "ping":
            return None
        if message.method == "initialize":
            if self._state != "new":
                return (
                    jsonrpc.INVALID_REQUEST,
                    invalid("method", "initialize was already sent"),
                )
            self._state = "ready"
            return None
        if self._state == "new":
            return (
                jsonrpc.INVALID_REQUEST,
                invalid("method", "initialize was not sent yet"),
            )
        return None

    def _push(self, message: types.JSONRPCMessage) -> None:
        try:
            self._read_send.send_nowait(SessionMessage(message))
        except (anyio.ClosedResourceError, anyio.BrokenResourceError):
            pass

    def _end_of_input(self) -> None:
        self._ended = True
        assert self._loop is not None
        self._loop.call_later(self._timeout + 1, self._read_send.close)
        self._maybe_end()

    def _maybe_end(self) -> None:
        if self._ended and not self._outstanding:
            self._read_send.close()
