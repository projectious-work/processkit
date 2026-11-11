"""SIGINT and SIGTERM as an ``Interrupt`` port (PK-CLI-029)."""

from __future__ import annotations

import signal
from types import FrameType


class SignalInterrupt:
    """Records a pending signal; the write pipeline polls it."""

    def __init__(self) -> None:
        self.pending: int | None = None
        self.raising = False
        self._previous: dict[int, object] = {}

    def _handle(self, number: int, frame: FrameType | None) -> None:
        self.pending = number
        if self.raising:
            raise KeyboardInterrupt

    def install(self) -> None:
        for number in (signal.SIGINT, signal.SIGTERM):
            try:
                self._previous[number] = signal.signal(number, self._handle)
            except (ValueError, OSError):
                continue

    def restore(self) -> None:
        for number, handler in self._previous.items():
            try:
                signal.signal(number, handler)  # type: ignore[arg-type]
            except (ValueError, OSError):
                continue
        self._previous.clear()

    def requested(self) -> int | None:
        return self.pending
