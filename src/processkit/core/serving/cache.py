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


MAX_VIEWS = 64
MAX_VIEW_ITEMS = 200_000


class ViewCache:
    """Validated snapshots as one access set sees them (PK-PROD-011;
    PK1-P5 verification round 1, V-02 and V-03): the items a principal
    may read, validated among themselves. The key is the served state
    and the access set, so principals with equal access share a view
    and nothing of another access set is reachable.

    Bounded (PK-ACC-033, PK-MCP-040; verification round 2, W-02): at
    most ``max_entries`` views and ``max_items`` items in all views
    together, of the current served state only. Beyond a bound the
    view used least recently is dropped; a view that alone exceeds
    the item bound is not kept. A dropped view is built again on the
    next request of its access set: never an error for the caller,
    and never the view of another access set."""

    def __init__(
        self, max_entries: int = MAX_VIEWS, max_items: int = MAX_VIEW_ITEMS
    ) -> None:
        self._max = max_entries
        self._max_items = max_items
        self._lock = threading.Lock()
        self._views: OrderedDict[tuple[Any, ...], Any] = OrderedDict()
        self._items = 0
        self.builds = 0

    def __len__(self) -> int:
        return len(self._views)

    @property
    def items(self) -> int:
        """Items of all kept views together."""
        return self._items

    def retain(self, serial: int) -> None:
        """Drop the views of every other served state."""
        with self._lock:
            for key in [key for key in self._views if key[0] != serial]:
                self._items -= len(self._views.pop(key).items)

    def get(self, key: tuple[Any, ...]) -> Any:
        with self._lock:
            found = self._views.get(key)
            if found is not None:
                self._views.move_to_end(key)
            return found

    def put(self, key: tuple[Any, ...], view: Any) -> None:
        size = len(view.items)
        with self._lock:
            self.builds += 1
            known = self._views.pop(key, None)
            if known is not None:
                self._items -= len(known.items)
            if size > self._max_items:
                return
            self._views[key] = view
            self._items += size
            while len(self._views) > self._max or self._items > self._max_items:
                _, dropped = self._views.popitem(last=False)
                self._items -= len(dropped.items)
