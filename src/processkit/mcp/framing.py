"""Line framing of the stdio transport: one message per line, read
under ``mcp.max-request-bytes`` (PK-MCP-040, PK-SEC-021)."""

from __future__ import annotations

import threading
from collections.abc import Iterator
from typing import BinaryIO

OVERSIZE = object()
_DISCARD = 65536


class LineReader:
    """Yields message bytes, or ``OVERSIZE`` for a line over the limit.
    At most ``limit`` + 1 bytes of a line are held; the rest of an
    oversized line is discarded up to its end."""

    def __init__(self, stream: BinaryIO, limit: int) -> None:
        self._stream = stream
        self._limit = limit

    def __iter__(self) -> Iterator[object]:
        while True:
            chunk = self._stream.readline(self._limit + 1)
            if not chunk:
                return
            if chunk.endswith(b"\n"):
                line = chunk[:-1]
            elif len(chunk) > self._limit:
                while True:
                    rest = self._stream.readline(_DISCARD)
                    if not rest or rest.endswith(b"\n"):
                        break
                yield OVERSIZE
                continue
            else:
                line = chunk  # end of input without a line end
            if line.endswith(b"\r"):
                line = line[:-1]
            if line.strip():
                yield line


class LineWriter:
    """Writes one message per line, flushed, one writer at a time."""

    def __init__(self, stream: BinaryIO) -> None:
        self._stream = stream
        self._lock = threading.Lock()
        self.closed = False

    def write(self, message: bytes) -> None:
        with self._lock:
            if self.closed:
                return
            try:
                self._stream.write(message + b"\n")
                self._stream.flush()
            except (OSError, ValueError):
                self.closed = True

    def close(self) -> None:
        """Write nothing further. A write in progress ends first, so no
        thread holds the stream when the process exits."""
        with self._lock:
            if not self.closed:
                try:
                    self._stream.flush()
                except (OSError, ValueError):
                    pass
            self.closed = True
