"""Access limits of the shared server (PK-ACC-033, PK-ACC-051;
baseline N-14; review F-14): sliding 60-second windows per principal
and for the server, and concurrency per principal and for the server
(``mcp.max-concurrent-requests``).

Every limit is checked before anything is recorded, so a rejected
request counts nowhere. All state is in memory behind one lock and is
bounded by the request rate: entries of idle principals are dropped."""

from __future__ import annotations

import math
import threading
from collections import deque
from dataclasses import dataclass

from processkit.core.ports import Timer

WINDOW_SECONDS = 60.0
PRINCIPAL_LIMIT = "access.principal-limit"
SERVER_LIMIT = "access.server-limit"
CONCURRENCY_LIMIT = "mcp-context-serving.concurrency-limit"
Identity = tuple[str, str]


@dataclass(frozen=True)
class Over:
    """A limit is reached: the code and the ``Retry-After`` seconds."""

    code: str
    retry_after: int


@dataclass
class Ticket:
    """One admitted request; ``release`` and ``refund`` use it once."""

    identity: Identity
    time: float
    released: bool = False
    refunded: bool = False


class Limiter:
    """Admission of authenticated ``/mcp`` requests."""

    def __init__(
        self,
        timer: Timer,
        *,
        principal_rate: int,
        principal_concurrent: int,
        server_rate: int,
        server_concurrent: int,
        window: float = WINDOW_SECONDS,
    ) -> None:
        self._timer = timer
        self._principal_rate = max(1, principal_rate)
        self._principal_concurrent = max(1, principal_concurrent)
        self._server_rate = max(1, server_rate)
        self._server_concurrent = max(1, server_concurrent)
        self._window = window
        self._lock = threading.Lock()
        self._times: dict[Identity, deque[float]] = {}
        self._running: dict[Identity, int] = {}
        self._server: deque[float] = deque()
        self._active = 0
        self._swept = timer.monotonic()

    # -- observation (tests, health of the limiter) -------------------
    @property
    def principals(self) -> int:
        with self._lock:
            return len(self._times)

    @property
    def active(self) -> int:
        with self._lock:
            return self._active

    def _prune(self, times: deque[float], now: float) -> None:
        while times and times[0] + self._window <= now:
            times.popleft()

    def _sweep(self, now: float) -> None:
        if now - self._swept < self._window:
            return
        self._swept = now
        for identity in list(self._times):
            times = self._times[identity]
            self._prune(times, now)
            if not times and not self._running.get(identity):
                del self._times[identity]

    def _retry(self, times: deque[float], limit: int, now: float) -> int:
        oldest = times[len(times) - limit]
        return max(1, math.ceil(oldest + self._window - now))

    def admit(self, identity: Identity, count: bool = True) -> Ticket | Over:
        """Check the per-principal rate, the per-principal
        concurrency, the server rate, and the server concurrency, in
        this order; record the request only when all pass and
        ``count`` is true."""
        now = self._timer.monotonic()
        with self._lock:
            self._sweep(now)
            times = self._times.get(identity)
            if times is None:
                times = deque()
            self._prune(times, now)
            self._prune(self._server, now)
            if len(times) >= self._principal_rate:
                return Over(
                    PRINCIPAL_LIMIT,
                    self._retry(times, self._principal_rate, now),
                )
            if self._running.get(identity, 0) >= self._principal_concurrent:
                return Over(PRINCIPAL_LIMIT, 1)
            if len(self._server) >= self._server_rate:
                return Over(
                    SERVER_LIMIT,
                    self._retry(self._server, self._server_rate, now),
                )
            if self._active >= self._server_concurrent:
                return Over(CONCURRENCY_LIMIT, 1)
            ticket = Ticket(identity, now)
            if not count:
                ticket.released = ticket.refunded = True
                return ticket
            self._times[identity] = times
            times.append(now)
            self._server.append(now)
            self._running[identity] = self._running.get(identity, 0) + 1
            self._active += 1
            return ticket

    def release(self, ticket: Ticket) -> None:
        """The request is no longer in progress; safe to call twice."""
        with self._lock:
            if ticket.released:
                return
            ticket.released = True
            left = self._running.get(ticket.identity, 0) - 1
            if left > 0:
                self._running[ticket.identity] = left
            else:
                self._running.pop(ticket.identity, None)
            self._active = max(0, self._active - 1)

    def refund(self, ticket: Ticket) -> None:
        """Take a request out of the windows: it was rejected with an
        HTTP 4xx before the endpoint ran (review F-14)."""
        with self._lock:
            if ticket.refunded:
                return
            ticket.refunded = True
            for times in (self._times.get(ticket.identity), self._server):
                if times is None:
                    continue
                try:
                    times.remove(ticket.time)
                except ValueError:
                    pass
