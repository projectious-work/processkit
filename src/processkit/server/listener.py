"""The listener of the shared server: accept, count, one thread per
connection (security@v1 PK-SEC-025; baseline N-15, N-30), and the
worker threads that run a request under its deadline.

Every accepted socket goes through the TLS handshake before a byte of
it is read as HTTP."""

from __future__ import annotations

import select
import socket
import ssl
import threading
import time
from collections.abc import Callable
from typing import Any, Protocol

from processkit.core.ports import CertificateReader
from processkit.server import http11, tls
from processkit.server.http.responses import Response
from processkit.server.listen import Address
from processkit.server.settings import ServerSettings

OVERFLOW_HANDSHAKES = 16
POLL_SECONDS = 0.2
BACKLOG = 128


class ConnectionHandler(http11.Handler, Protocol):
    def connection_limit(self) -> Response: ...

    def certificate_rejected(
        self, reason: str, cause: str | None = None
    ) -> None: ...


class ThreadRunner:
    """Runs the work of one request on its own thread and waits for
    it until a deadline. Work that outlives its deadline keeps
    running until it notices its cancel token; ``done`` is called when
    it ends, so that its slot is released only then."""

    def __init__(self, now: Callable[[], float] = time.monotonic) -> None:
        self._now = now
        self._lock = threading.Lock()
        self._threads: set[threading.Thread] = set()

    def run(
        self,
        work: Callable[[], Any],
        deadline: float,
        done: Callable[[], None],
    ) -> tuple[bool, Any]:
        """(finished, result). ``finished`` is false at the deadline."""
        box: list[Any] = []
        finished = threading.Event()

        def body() -> None:
            try:
                box.append(work())
            except BaseException as error:  # noqa: BLE001 - reported below
                box.append(error)
            finally:
                try:
                    done()
                finally:
                    finished.set()
                    with self._lock:
                        self._threads.discard(threading.current_thread())

        thread = threading.Thread(target=body, daemon=True)
        with self._lock:
            self._threads.add(thread)
        thread.start()
        if not finished.wait(max(0.0, deadline - self._now())):
            return False, None
        result = box[0] if box else None
        if isinstance(result, BaseException):
            raise result
        return True, result

    def join(self, seconds: float) -> bool:
        """Wait for the work in progress; False when some remains."""
        end = time.monotonic() + seconds
        with self._lock:
            threads = list(self._threads)
        for thread in threads:
            thread.join(max(0.0, end - time.monotonic()))
        return not any(thread.is_alive() for thread in threads)


class Listener:
    """Accepts connections on one address."""

    def __init__(
        self,
        address: Address,
        context: ssl.SSLContext,
        settings: ServerSettings,
        handler: ConnectionHandler,
        reader: CertificateReader,
        membership: tls.Membership,
    ) -> None:
        self._address = address
        self._context = context
        self._settings = settings
        self._handler = handler
        self._reader = reader
        self._membership = membership
        self._socket: socket.socket | None = None
        self._lock = threading.Lock()
        self._open = 0
        self._overflow = 0
        self._stopping = threading.Event()
        self._connections: dict[tls.TlsConnection, http11.ConnectionState] = {}
        self._threads: set[threading.Thread] = set()
        self.port = address.port

    # -- observation --------------------------------------------------
    @property
    def open_connections(self) -> int:
        with self._lock:
            return self._open

    def bind(self) -> None:
        """Bind and listen; ``OSError`` when the address is not
        usable (``access.listen-failed``). A name that resolves to
        several addresses binds the first (baseline N-25)."""
        found = socket.getaddrinfo(
            self._address.host,
            self._address.port,
            type=socket.SOCK_STREAM,
            flags=socket.AI_PASSIVE,
        )
        family, kind, protocol, _, target = found[0]
        made = socket.socket(family, kind, protocol)
        try:
            made.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            made.bind(target)
            made.listen(BACKLOG)
        except OSError:
            made.close()
            raise
        self._socket = made
        self.port = made.getsockname()[1]

    def serve(self, stopping: Callable[[], bool]) -> None:
        """Accept until ``stopping`` is true. Runs in the caller's
        thread."""
        assert self._socket is not None
        listening = self._socket
        while not stopping() and not self._stopping.is_set():
            try:
                ready = select.select([listening], [], [], POLL_SECONDS)[0]
            except (OSError, ValueError):
                return
            if not ready:
                continue
            try:
                raw, _ = listening.accept()
            except OSError:
                continue
            self._dispatch(raw)

    def _dispatch(self, raw: socket.socket) -> None:
        with self._lock:
            if self._open < self._settings.max_connections:
                self._open += 1
                target = self._serve
            elif self._overflow < OVERFLOW_HANDSHAKES:
                self._overflow += 1
                target = self._reject
            else:
                target = None
        if target is None:
            # Too many connections are already being turned away:
            # this one is closed without a handshake (baseline N-15).
            self._handler.connection_limit()
            _close(raw)
            return
        thread = threading.Thread(target=target, args=(raw,), daemon=True)
        with self._lock:
            self._threads.add(thread)
        try:
            thread.start()
        except RuntimeError:
            with self._lock:
                self._threads.discard(thread)
                if target == self._serve:
                    self._open -= 1
                else:
                    self._overflow -= 1
            _close(raw)

    def _accept(self, raw: socket.socket, accepted: float):
        return tls.accept(
            raw,
            self._context,
            accepted + self._settings.header_timeout,
            self._reader,
            self._membership,
            self._handler.certificate_rejected,
        )

    def _serve(self, raw: socket.socket) -> None:
        accepted = time.monotonic()
        connection = None
        try:
            connection = self._accept(raw, accepted)
            if not isinstance(connection, tls.TlsConnection):
                connection = None
                return
            state = http11.ConnectionState()
            with self._lock:
                self._connections[connection] = state
            http11.serve(
                connection,
                self._handler,
                self._settings,
                self._stopping.is_set,
                accepted,
                state,
            )
        except Exception:  # noqa: BLE001 - one connection never ends the server
            pass
        finally:
            if connection is not None:
                connection.close()
            with self._lock:
                if connection is not None:
                    self._connections.pop(connection, None)
                self._open -= 1
                self._threads.discard(threading.current_thread())

    def _reject(self, raw: socket.socket) -> None:
        """The connection over the limit: handshake, 503, close."""
        accepted = time.monotonic()
        try:
            response = self._handler.connection_limit()
            connection = self._accept(raw, accepted)
            if isinstance(connection, tls.TlsConnection):
                http11.respond_only(
                    connection,
                    response,
                    accepted + self._settings.header_timeout,
                )
        except Exception:  # noqa: BLE001 - one connection never ends the server
            pass
        finally:
            with self._lock:
                self._overflow -= 1
                self._threads.discard(threading.current_thread())

    def shutdown(self, grace: float) -> bool:
        """Stop accepting, close idle connections, let requests in
        progress finish for at most ``grace`` seconds, then close what
        is left. Returns whether every connection thread ended."""
        self._stopping.set()
        if self._socket is not None:
            _close(self._socket)
            self._socket = None
        with self._lock:
            for connection, state in self._connections.items():
                if not state.busy:
                    connection.interrupt()
        self._join(grace)
        with self._lock:
            for connection in self._connections:
                connection.interrupt()
        return self._join(2.0)

    def _join(self, seconds: float) -> bool:
        end = time.monotonic() + seconds
        with self._lock:
            threads = list(self._threads)
        for thread in threads:
            if thread.ident is not None:
                thread.join(max(0.0, end - time.monotonic()))
        return not any(thread.is_alive() for thread in threads)


def _close(sock: socket.socket) -> None:
    try:
        sock.close()
    except OSError:
        pass
