"""The cancel flag of one request: the ``Interrupt`` port that the
domain code polls (PK-MCP-040, PK-MCP-041)."""

from __future__ import annotations

import threading
from collections.abc import Callable

SIGTERM = 15


class CancelToken:
    """The ``Interrupt`` of one request. ``cancel`` is safe to call from
    any thread and more than once."""

    def __init__(self) -> None:
        self._event = threading.Event()
        self._lock = threading.Lock()
        self._callbacks: list[Callable[[], None]] = []

    def cancel(self) -> None:
        with self._lock:
            self._event.set()
            callbacks, self._callbacks = self._callbacks, []
        for callback in callbacks:
            callback()

    def requested(self) -> int | None:
        return SIGTERM if self._event.is_set() else None

    def on_cancel(self, callback: Callable[[], None]) -> None:
        """Run ``callback`` at the cancel, or now when it happened."""
        with self._lock:
            if not self._event.is_set():
                self._callbacks.append(callback)
                return
        callback()
