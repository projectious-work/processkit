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

from processkit.core.access.records import Recorder
from processkit.core.kernel.redaction import Redactor
from processkit.core.kernel.result import OperationResult
from processkit.core.ports import (
    AccessPolicy,
    AccessSet,
    AuditLog,
    Clock,
    Interrupt,
    PinPolicy,
    Principal,
)
from processkit.core.serving import health
from processkit.core.serving.cache import ResultCache, ViewCache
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
    # The decisions of the request; None for the ``local`` principal,
    # for which no record is written (PK-ACC-046).
    decisions: Recorder | None = None
    # Views of the served state per access set (non-local only).
    views: ViewCache | None = None

    @property
    def local(self) -> bool:
        """Whether the request acts for the ``local`` principal."""
        return self.principal.authenticator == LOCAL


LOCAL = "local"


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
        *,
        audit: AuditLog | None = None,
        clock: Clock | None = None,
        redactor: Redactor | None = None,
    ) -> None:
        self._manager = manager
        self._access = access
        self._pins = pins
        self._backend = backend
        self._audit = audit
        self._clock = clock
        self._redactor = redactor or Redactor()
        self._lock = threading.Lock()
        self.cache = cache if cache is not None else ResultCache()
        self.views = ViewCache()

    def request(
        self,
        principal: Principal,
        correlation_id: str,
        interrupt: Interrupt,
        request_time: float | None = None,
    ) -> RequestContext:
        """Start a request: check for changes, then authorize once.
        ``request_time`` is the one clock reading of the request; it
        reaches the access policy and nothing else (PK-ACC-043)."""
        state = self._manager.current()
        with self._lock:
            self.cache.retain(state.generation, state.source_digest)
        self.views.retain(state.serial)
        snapshot = state.snapshot
        local = principal.authenticator == LOCAL
        if snapshot is None:
            items: Any = ()
        elif local:
            items = snapshot.served()
        else:
            # Rules decide over every identified item, served or not:
            # whether an item is served to a principal is judged
            # among the items it may read (verification round 1,
            # V-02), not by findings that depend on other items.
            items = state.candidates
        declared = snapshot.upstreams if snapshot is not None else ()
        access = self._access.access_set(
            principal, items, request_time, declared
        )
        pinned = tuple(sorted(set(self._pins.pinned_profiles(principal))))
        decisions = None
        if principal.authenticator != LOCAL and self._audit is not None:
            decisions = Recorder(principal, access)
        return RequestContext(
            state,
            access,
            pinned,
            principal,
            correlation_id,
            interrupt,
            decisions,
            None if local else self.views,
        )

    def state(self) -> str:
        """The health state of the current generation, read without a
        principal (``GET /healthz``, PK-MCP-088)."""
        return health.report(self._manager.current_shared().loaded)["state"]

    def flush(self, rc: RequestContext, operation: str | None = None) -> None:
        """Hand the decisions of the request to the audit log, in one
        call, before its response is released. A failure raises: the
        request then fails closed (baseline N-24). Decisions made
        before a time-out or a cancellation are written as well."""
        if rc.decisions is None or self._audit is None:
            return
        time = self._clock.now_utc() if self._clock else ""
        records = rc.decisions.records(
            time=time,
            correlation_id=rc.correlation_id,
            redactor=self._redactor,
            operation=operation,
        )
        if records:
            self._audit.write(records)

    def call(
        self, rc: RequestContext, tool: str, arguments: Any
    ) -> OperationResult:
        cache = self.cache
        if getattr(rc.access, "hidden", None):
            # The access set reads only some files of an identity. Its
            # digest is that of the rows (frozen formula) and does not
            # tell it from a set that reads all of them, so its
            # results are neither taken from the cache nor stored.
            cache = ResultCache(enabled=False)
        try:
            return self._backend.call(rc, cache, tool, arguments)
        finally:
            self.flush(rc, tool)

    def briefing(self, rc: RequestContext) -> str:
        try:
            return self._backend.briefing(rc)
        finally:
            self.flush(rc, "briefing")

    def health(self, rc: RequestContext) -> dict[str, Any]:
        return self._backend.health(rc)

    def resources_list(
        self, rc: RequestContext, cursor: Any = None
    ) -> tuple[list[dict[str, Any]], str | None]:
        try:
            return self._backend.resources_list(rc, cursor)
        finally:
            self.flush(rc, "resources/list")

    def resource_read(self, rc: RequestContext, uri: Any) -> str:
        try:
            return self._backend.resource_read(rc, uri)
        finally:
            self.flush(rc, "resources/read")

    def prompts_list(
        self, rc: RequestContext, cursor: Any = None
    ) -> tuple[list[dict[str, Any]], str | None]:
        try:
            return self._backend.prompts_list(rc, cursor)
        finally:
            self.flush(rc, "prompts/list")

    def prompt_get(
        self, rc: RequestContext, name: Any
    ) -> tuple[str | None, str]:
        try:
            return self._backend.prompt_get(rc, name)
        finally:
            self.flush(rc, "prompts/get")
