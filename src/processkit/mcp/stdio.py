"""The stdio server: reads requests line by line, runs them through
the scheduler, and ends with its input (PK-MCP-001, PK-MCP-043;
baseline N-25)."""

from __future__ import annotations

import threading
from collections.abc import Callable
from typing import BinaryIO

from processkit.core.ports import Principal, Timer
from processkit.mcp.endpoint import McpEndpoint
from processkit.mcp.framing import LineReader, LineWriter
from processkit.mcp.jsonrpc import NOTIFICATION, Message
from processkit.mcp.scheduler import CancelToken, Scheduler

TICK_SECONDS = 0.05
JOIN_SECONDS = 2.0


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
        timer: Timer,
        max_request_bytes: int,
        max_concurrent: int,
        timeout_seconds: int,
        disarm: Callable[[], None] | None = None,
    ) -> None:
        self._endpoint = endpoint
        self._reader = LineReader(stdin, max_request_bytes)
        self._writer = LineWriter(stdout)
        self._principal = principal
        self._timeout = timeout_seconds
        self._stop = threading.Event()
        self._disarm = disarm or (lambda: None)
        self._watchdog = threading.Thread(target=self._watch, daemon=True)
        self.interrupted = False
        self.scheduler = Scheduler(
            execute=self._execute,
            write=self._writer.write,
            error=endpoint.error,
            make=endpoint.make,
            timer=timer,
            max_concurrent=max_concurrent,
            timeout_seconds=timeout_seconds,
        )

    def _execute(self, message: Message, token: CancelToken) -> bytes:
        return self._endpoint.execute(message, self._principal, token)

    def _watch(self) -> None:
        while not self._stop.wait(TICK_SECONDS):
            self.scheduler.tick()

    def run(self) -> int:
        """Serve until end of input or a termination signal.

        At end of input the admitted requests are answered, each
        bounded by the request timeout, and the exit code is 0. A
        signal (``KeyboardInterrupt`` raised in this thread) abandons
        them; ``interrupted`` is then true and nothing further is
        written. Either way the shutdown is ordered: stop admitting,
        cancel, close the writer, end the watchdog, join the request
        threads with a bound."""
        self._watchdog.start()
        try:
            for raw in self._reader:
                received = self._endpoint.receive(raw)
                if received is None:
                    continue
                if isinstance(received, bytes):
                    self._writer.write(received)
                elif received.kind == NOTIFICATION:
                    params = received.params
                    if isinstance(params, dict):
                        self.scheduler.cancel(params.get("requestId"))
                else:
                    self.scheduler.submit(received)
            self.scheduler.wait(self._timeout + 1)
        except KeyboardInterrupt:
            self.interrupted = True
        finally:
            self._disarm()
            try:
                self.close()
            except KeyboardInterrupt:
                self.interrupted = True
                self.close()
        return 0

    def close(self) -> None:
        """The ordered shutdown; safe to call twice."""
        self.scheduler.stop()
        self._writer.close()
        self._stop.set()
        if self._watchdog.is_alive():
            self._watchdog.join(JOIN_SECONDS)
        self.scheduler.join(JOIN_SECONDS)
