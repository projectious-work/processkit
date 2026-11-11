"""Concurrency, timeout, and cancellation of requests (PK-MCP-040,
PK-MCP-041; baseline N-15).

Every admitted request runs on its own thread. A request that arrives
while the limit is reached is rejected at once. At the deadline the
request is answered with a timeout and its cancel flag is set; the
abandoned work counts against the limit until it ends, and its late
result is dropped. No value disables a bound (invariant I-20)."""

from __future__ import annotations

import threading
import time
from collections.abc import Callable
from typing import Any

from processkit.core.kernel.diagnostics import Diagnostic
from processkit.core.ports import Timer
from processkit.mcp import jsonrpc
from processkit.mcp.jsonrpc import Message

SIGTERM = 15


class CancelToken:
    """The ``Interrupt`` of one request."""

    def __init__(self) -> None:
        self._event = threading.Event()

    def cancel(self) -> None:
        self._event.set()

    def requested(self) -> int | None:
        return SIGTERM if self._event.is_set() else None


class _Entry:
    def __init__(self, identifier: Any, deadline: float) -> None:
        self.id = identifier
        self.key = (type(identifier).__name__, identifier)
        self.deadline = deadline
        self.token = CancelToken()
        self.answered = False


Execute = Callable[[Message, CancelToken], bytes]
Reject = Callable[[Any, int, Diagnostic], bytes]


class Scheduler:
    """Admits, runs, times out, and cancels requests; writes at most
    one response per request."""

    def __init__(
        self,
        *,
        execute: Execute,
        write: Callable[[bytes], None],
        error: Reject,
        make: Callable[..., Diagnostic],
        timer: Timer,
        max_concurrent: int,
        timeout_seconds: int,
    ) -> None:
        self._execute = execute
        self._write = write
        self._error = error
        self._make = make
        self._timer = timer
        self._max = max(1, max_concurrent)
        self._timeout = max(1, timeout_seconds)
        self._lock = threading.Lock()
        self._entries: list[_Entry] = []
        self._idle = threading.Event()
        self._idle.set()
        self._workers: list[threading.Thread] = []
        self._stopped = False

    @property
    def running(self) -> int:
        with self._lock:
            return len(self._entries)

    def submit(self, message: Message) -> None:
        """Start a request, or reject it at once."""
        entry = _Entry(message.id, self._timer.monotonic() + self._timeout)
        refusal: tuple[int, Diagnostic] | None = None
        with self._lock:
            if self._stopped:
                return
            if any(
                e.key == entry.key and not e.answered for e in self._entries
            ):
                refusal = (
                    jsonrpc.INVALID_REQUEST,
                    self._make(
                        "mcp-context-serving.invalid-argument",
                        evidence={"argument": "id"},
                        argument="id",
                        reason="a request with this id is still running",
                    ),
                )
            elif len(self._entries) >= self._max:
                refusal = (
                    jsonrpc.CONCURRENCY_LIMIT,
                    self._limit("concurrency-limit", "max-concurrent-requests"),
                )
            else:
                self._entries.append(entry)
                self._idle.clear()
        if refusal is not None:
            self._write(self._error(message.id, *refusal))
            return
        worker = threading.Thread(
            target=self._work, args=(entry, message), daemon=True
        )
        with self._lock:
            self._workers = [w for w in self._workers if w.is_alive()]
            self._workers.append(worker)
        worker.start()

    def _limit(self, code: str, key: str) -> Diagnostic:
        maximum = self._max if "concurrent" in key else self._timeout
        return self._make(
            f"mcp-context-serving.{code}",
            evidence={"limit": f"mcp.{key}", "maximum": maximum},
            limit=f"mcp.{key}",
            maximum=maximum,
        )

    def _work(self, entry: _Entry, message: Message) -> None:
        response: bytes | None = None
        try:
            response = self._execute(message, entry.token)
        finally:
            try:
                with self._lock:
                    send = not entry.answered and response is not None
                    entry.answered = True
                if send:
                    # Written before the scheduler counts as idle, so a
                    # shutdown that waits for idle loses no response.
                    self._write(response)
            finally:
                with self._lock:
                    self._entries.remove(entry)
                    if not self._entries:
                        self._idle.set()

    def cancel(self, identifier: Any) -> None:
        """``notifications/cancelled``: stop the request; it gets no
        response."""
        key = (type(identifier).__name__, identifier)
        with self._lock:
            for entry in self._entries:
                if entry.key == key and not entry.answered:
                    entry.answered = True
                    entry.token.cancel()

    def tick(self) -> None:
        """Answer every request past its deadline with a timeout."""
        now = self._timer.monotonic()
        late = []
        with self._lock:
            for entry in self._entries:
                if not entry.answered and now >= entry.deadline:
                    entry.answered = True
                    entry.token.cancel()
                    late.append(entry)
        for entry in late:
            made = self._limit("request-timeout", "request-timeout-seconds")
            self._write(self._error(entry.id, jsonrpc.REQUEST_TIMEOUT, made))

    def wait(self, seconds: float) -> bool:
        """Wait until no request runs and every response is written;
        False when time ran out."""
        return self._idle.wait(seconds)

    def stop(self) -> None:
        """Admit nothing further, cancel every running request, and
        answer none of them."""
        with self._lock:
            self._stopped = True
            for entry in self._entries:
                entry.answered = True
                entry.token.cancel()

    def join(self, seconds: float) -> bool:
        """Wait at most ``seconds`` for the request threads to end;
        False when abandoned work is still running."""
        # Wall-clock time: the injected timer is for request deadlines.
        end = time.monotonic() + seconds
        with self._lock:
            # A signal can interrupt ``submit`` before a thread started;
            # such a thread cannot be joined and does no work.
            workers = [w for w in self._workers if w.ident is not None]
        for worker in workers:
            worker.join(max(0.0, end - time.monotonic()))
        return not any(worker.is_alive() for worker in workers)
