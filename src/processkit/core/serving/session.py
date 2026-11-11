"""The serving session: the one entry for serving requests
(invariants I-14, I-18).

A request gets one snapshot, one access set, and one pinned set, held
in a frozen ``RequestContext``. The use cases are supplied by a
backend (``core/operations/serve.py``), because this package ranks
below the operations."""

from __future__ import annotations

import threading
from dataclasses import dataclass
from typing import Any, Protocol

from processkit.core.kernel.result import OperationResult
from processkit.core.ports import (
    AccessPolicy,
    AccessSet,
    Interrupt,
    PinPolicy,
    Principal,
)
from processkit.core.serving.cache import ResultCache
from processkit.core.serving.snapshot import Served, SnapshotManager


@dataclass(frozen=True)
class RequestContext:
    """Everything one request reads content through."""

    state: Served
    access: AccessSet
    pinned: tuple[str, ...]
    principal: Principal
    correlation_id: str
    interrupt: Interrupt


class Backend(Protocol):
    """The use cases a session offers."""

    def call(
        self, rc: RequestContext, cache: ResultCache, tool: str, arguments: Any
    ) -> OperationResult: ...

    def briefing(self, rc: RequestContext) -> str: ...

    def health(self, rc: RequestContext) -> dict[str, Any]: ...

    def resources_list(
        self, rc: RequestContext, cursor: Any
    ) -> tuple[list[dict[str, Any]], str | None]: ...

    def resource_read(self, rc: RequestContext, uri: Any) -> str: ...

    def prompts_list(
        self, rc: RequestContext, cursor: Any
    ) -> tuple[list[dict[str, Any]], str | None]: ...

    def prompt_get(
        self, rc: RequestContext, name: Any
    ) -> tuple[str | None, str]: ...


class ServingSession:
    """Shared by every request of one served instance. Mutable state:
    the snapshot reference (in the manager) and the cache, both behind
    locks."""

    def __init__(
        self,
        manager: SnapshotManager,
        access: AccessPolicy,
        pins: PinPolicy,
        backend: Backend,
        cache: ResultCache | None = None,
    ) -> None:
        self._manager = manager
        self._access = access
        self._pins = pins
        self._backend = backend
        self._lock = threading.Lock()
        self.cache = cache if cache is not None else ResultCache()

    def request(
        self, principal: Principal, correlation_id: str, interrupt: Interrupt
    ) -> RequestContext:
        """Start a request: check for changes, then authorize once."""
        state = self._manager.current()
        with self._lock:
            self.cache.retain(state.generation, state.source_digest)
        snapshot = state.snapshot
        items = snapshot.served() if snapshot is not None else ()
        access = self._access.access_set(principal, items)
        pinned = tuple(sorted(set(self._pins.pinned_profiles(principal))))
        return RequestContext(
            state, access, pinned, principal, correlation_id, interrupt
        )

    def call(
        self, rc: RequestContext, tool: str, arguments: Any
    ) -> OperationResult:
        return self._backend.call(rc, self.cache, tool, arguments)

    def briefing(self, rc: RequestContext) -> str:
        return self._backend.briefing(rc)

    def health(self, rc: RequestContext) -> dict[str, Any]:
        return self._backend.health(rc)

    def resources_list(
        self, rc: RequestContext, cursor: Any = None
    ) -> tuple[list[dict[str, Any]], str | None]:
        return self._backend.resources_list(rc, cursor)

    def resource_read(self, rc: RequestContext, uri: Any) -> str:
        return self._backend.resource_read(rc, uri)

    def prompts_list(
        self, rc: RequestContext, cursor: Any = None
    ) -> tuple[list[dict[str, Any]], str | None]:
        return self._backend.prompts_list(rc, cursor)

    def prompt_get(
        self, rc: RequestContext, name: Any
    ) -> tuple[str | None, str]:
        return self._backend.prompt_get(rc, name)
