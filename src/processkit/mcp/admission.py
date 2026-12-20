"""Concurrency of the stdio server (PK-MCP-040, PK-MCP-071).

A request is admitted while fewer than ``maximum`` requests run; the
next one is rejected at once, not queued. Work that outlives its
request (a timed-out call whose thread is still running) keeps its slot
until the thread ends (invariant I-20)."""

from __future__ import annotations

import contextvars
import threading
from collections.abc import Callable

_CURRENT: contextvars.ContextVar[Slot | None] = contextvars.ContextVar(
    "processkit_mcp_slot", default=None
)


class Full(Exception):
    """The concurrency limit is reached."""


class Slot:
    """One admitted request: held by the request and by every worker
    thread that it started; released when the last holder lets go."""

    def __init__(self, admission: Admission) -> None:
        self._admission = admission
        self._holders = 1

    def hold(self) -> Callable[[], None]:
        """Take one more hold; the returned function gives it back."""
        with self._admission._lock:
            self._holders += 1
        return self._release

    def _release(self) -> None:
        with self._admission._lock:
            self._holders -= 1
            if self._holders == 0:
                self._admission._running -= 1

    def close(self) -> None:
        self._release()


class Admission:
    def __init__(self, maximum: int) -> None:
        self._maximum = max(1, maximum)
        self._lock = threading.Lock()
        self._running = 0

    @property
    def maximum(self) -> int:
        return self._maximum

    @property
    def running(self) -> int:
        with self._lock:
            return self._running

    def enter(self) -> Slot:
        """Admit one request, or raise ``Full``. The slot is current
        for the calling task until it is left."""
        with self._lock:
            if self._running >= self._maximum:
                raise Full
            self._running += 1
        slot = Slot(self)
        _CURRENT.set(slot)
        return slot


def hold() -> Callable[[], None]:
    """A hold on the slot of the current request; a no-op without one."""
    slot = _CURRENT.get()
    return slot.hold() if slot is not None else _nothing


def _nothing() -> None:
    return None
