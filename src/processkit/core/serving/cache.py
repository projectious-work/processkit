"""The in-memory result cache (PK-MCP-032; invariant I-17; baseline
N-18). Disposable: nothing is written under ``.processkit/``."""

from __future__ import annotations

import threading
from collections import OrderedDict
from typing import Any

from processkit.core.kernel import jcs

MAX_ENTRIES = 256
MAX_BYTES = 64 * 1024 * 1024


class ResultCache:
    """Complete operation results by (cache key, source digest).
    Entries of another generation are dropped; cache state never
    reaches a result."""

    def __init__(
        self,
        max_entries: int = MAX_ENTRIES,
        max_bytes: int = MAX_BYTES,
        enabled: bool = True,
    ) -> None:
        self._max_entries = max_entries
        self._max_bytes = max_bytes
        self._enabled = enabled
        self._lock = threading.Lock()
        self._entries: OrderedDict[tuple[str, str], tuple[Any, int]] = (
            OrderedDict()
        )
        self._bytes = 0
        self._state: tuple[str | None, str] | None = None

    def __len__(self) -> int:
        return len(self._entries)

    @property
    def size(self) -> int:
        return self._bytes

    def retain(self, generation: str | None, source: str) -> None:
        """Keep the entries only while generation and source digest
        are both unchanged."""
        with self._lock:
            if self._state != (generation, source):
                self._entries.clear()
                self._bytes = 0
                self._state = (generation, source)

    def get(self, key: str, source: str) -> Any:
        with self._lock:
            found = self._entries.get((key, source))
            if found is None:
                return None
            self._entries.move_to_end((key, source))
            return found[0]

    def put(self, key: str, source: str, value: Any) -> None:
        if not self._enabled:
            return
        size = len(jcs.canonical_bytes(value.data)) if value.data else 0
        if size > self._max_bytes:
            return
        with self._lock:
            if self._state is not None and self._state[1] != source:
                return
            old = self._entries.pop((key, source), None)
            if old is not None:
                self._bytes -= old[1]
            self._entries[(key, source)] = (value, size)
            self._bytes += size
            while (
                len(self._entries) > self._max_entries
                or self._bytes > self._max_bytes
            ):
                _, (_, dropped) = self._entries.popitem(last=False)
                self._bytes -= dropped
