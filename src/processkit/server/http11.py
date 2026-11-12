"""One HTTP/1.1 connection of the shared server (security@v1
PK-SEC-004, PK-SEC-025; baseline N-11; review F-13, F-15).

Parsing and serialization are done by ``h11``; nothing here parses
HTTP by hand. This module feeds the parser, enforces the head size
and the absolute deadlines, refuses the request shapes that differ
between HTTP implementations (both length headers, repeated
``Content-Length``, a transfer coding other than ``chunked``, bare
line feeds, folded header lines), and lets the handler read the body
only when it asks. Pipelined requests are not served: a response to a
request that came with more bytes closes the connection."""

from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import dataclass
from enum import Enum
from typing import Protocol

import h11

from processkit.server.auth.principal import PeerFacts
from processkit.server.http.responses import REASONS, Response
from processkit.server.settings import ServerSettings
from processkit.server.tls import Closed, Deadline, TlsConnection

HEADER_TOO_LARGE = "security.header-too-large"


class BodyFailure(Enum):
    """Why a request body could not be read."""

    TOO_LARGE = "too-large"
    TIMEOUT = "timeout"
    MALFORMED = "malformed"


@dataclass(frozen=True)
class RequestHead:
    """The request line and the headers; names are in lower case.
    ``received`` is the monotonic time at the end of the head: the
    receipt of the request (baseline E-02)."""

    method: str
    target: str
    headers: tuple[tuple[str, str], ...]
    received: float = 0.0

    def values(self, name: str) -> list[str]:
        wanted = name.lower()
        return [value for key, value in self.headers if key == wanted]


ReadBody = Callable[[int, float], "bytes | BodyFailure"]


class Handler(Protocol):
    """What a connection needs from the request pipeline."""

    def handle(
        self, head: RequestHead, peer: PeerFacts | None, read_body: ReadBody
    ) -> Response | None:
        """The response, or None to close without one."""
        ...

    def transport_rejection(self, code: str) -> Response: ...

    def malformed(self) -> Response: ...

    def header_timeout(self) -> None: ...


@dataclass
class ConnectionState:
    """``busy`` is true from the first byte of a request until its
    response is written; the listener closes idle connections first
    when it stops."""

    busy: bool = True


def _strict(raw: bytes, request: h11.Request) -> bool:
    """Whether the head has the one form every HTTP implementation
    reads alike (review F-15)."""
    if not raw.endswith(b"\r\n\r\n") or b"\x00" in raw:
        return False
    bare = raw.replace(b"\r\n", b"")
    if b"\r" in bare or b"\n" in bare:
        return False
    lines = raw[:-4].split(b"\r\n")
    if not lines[0] or lines[0][:1] in (b" ", b"\t"):
        return False
    for line in lines[1:]:
        if not line or line[:1] in (b" ", b"\t"):
            return False
    # Counted on the raw lines: the parser merges repeated headers.
    lengths = codings = 0
    for line in lines[1:]:
        name, _, value = line.partition(b":")
        name = name.lower()
        value = value.strip(b" \t")
        if name == b"content-length":
            lengths += 1
            if not value.isdigit():
                return False
        elif name == b"transfer-encoding":
            codings += 1
            if value.lower() != b"chunked":
                return False
    if lengths > 1 or codings > 1 or (lengths and codings):
        return False
    return request.http_version in (b"1.1", b"1.0")


def serialize(
    connection: h11.Connection,
    response: Response,
    close: bool,
    head_only: bool = False,
) -> bytes:
    """The bytes of one response with its ``Content-Length``."""
    headers = [(name, value) for name, value in response.headers]
    headers.append(("Content-Length", str(len(response.body))))
    if close:
        headers.append(("Connection", "close"))
    data = connection.send(
        h11.Response(
            status_code=response.status,
            headers=headers,
            reason=REASONS.get(response.status, ""),
        )
    )
    if response.body and not head_only:
        data += connection.send(h11.Data(data=response.body))
    data += connection.send(h11.EndOfMessage())
    return data


def respond_only(
    connection: TlsConnection, response: Response, deadline: float
) -> None:
    """Answer a connection without reading a request (the connection
    over ``transport.max-connections``), then close it."""
    parser = h11.Connection(h11.SERVER)
    try:
        connection.send(serialize(parser, response, True), deadline)
    except (Closed, Deadline, h11.LocalProtocolError):
        pass
    connection.close(linger=True)


class _Session:
    def __init__(
        self,
        connection: TlsConnection,
        handler: Handler,
        settings: ServerSettings,
        stopping: Callable[[], bool],
        state: ConnectionState,
        now: Callable[[], float],
    ) -> None:
        self.connection = connection
        self.handler = handler
        self.settings = settings
        self.stopping = stopping
        self.state = state
        self.now = now
        self.parser = h11.Connection(
            h11.SERVER, max_incomplete_event_size=settings.max_header_bytes
        )

    # -- head ---------------------------------------------------------
    def read_head(
        self, began: bool, deadline: float
    ) -> RequestHead | Response | None:
        """The next request head; a rejection to send before closing;
        or None to close without a response. ``began`` says whether
        the header timeout already runs (a new connection); otherwise
        ``deadline`` is the idle deadline until the first byte."""
        parser = self.parser
        raw = bytearray()
        while True:
            try:
                event = parser.next_event()
            except h11.RemoteProtocolError as error:
                self.state.busy = True
                if error.error_status_hint == 431:
                    return self.handler.transport_rejection(HEADER_TOO_LARGE)
                return self.handler.malformed()
            if event is h11.NEED_DATA:
                if self.stopping() and not raw:
                    return None
                try:
                    data = self.connection.recv(deadline)
                except Deadline:
                    if began:
                        self.handler.header_timeout()
                    return None
                except Closed:
                    return None
                if not data:
                    return None
                if not began:
                    # The first byte of a request on a kept-alive
                    # connection starts the header timeout.
                    began = True
                    self.state.busy = True
                    deadline = self.now() + self.settings.header_timeout
                raw += data
                parser.receive_data(data)
                continue
            if isinstance(event, h11.Request):
                break
            return None
        self.state.busy = True
        size = len(raw) - len(parser.trailing_data[0])
        if size > self.settings.max_header_bytes:
            return self.handler.transport_rejection(HEADER_TOO_LARGE)
        if not _strict(bytes(raw[:size]), event):
            return self.handler.malformed()
        try:
            headers = tuple(
                (name.decode("ascii"), value.decode("latin-1"))
                for name, value in event.headers
            )
            method = event.method.decode("ascii")
            target = event.target.decode("ascii")
        except UnicodeDecodeError:
            return self.handler.malformed()
        return RequestHead(method, target, headers, self.now())

    # -- body ---------------------------------------------------------
    def read_body(self, limit: int, deadline: float) -> bytes | BodyFailure:
        """The whole body, read only now; at most ``limit`` bytes are
        kept and nothing is read after ``deadline``."""
        parser = self.parser
        try:
            if parser.they_are_waiting_for_100_continue:
                self.connection.send(
                    parser.send(
                        h11.InformationalResponse(status_code=100, headers=[])
                    ),
                    deadline,
                )
            parts: list[bytes] = []
            total = 0
            while True:
                event = parser.next_event()
                if event is h11.NEED_DATA:
                    parser.receive_data(self.connection.recv(deadline))
                elif isinstance(event, h11.Data):
                    total += len(event.data)
                    if total > limit:
                        return BodyFailure.TOO_LARGE
                    parts.append(bytes(event.data))
                elif isinstance(event, h11.EndOfMessage):
                    return b"".join(parts)
                else:
                    return BodyFailure.MALFORMED
        except Deadline:
            return BodyFailure.TIMEOUT
        except (Closed, h11.RemoteProtocolError, h11.LocalProtocolError):
            return BodyFailure.MALFORMED

    def _finish_request(self) -> bool:
        """Whether the request message is complete without more
        input (a request without a body, or one that was read)."""
        parser = self.parser
        if parser.their_state is h11.DONE:
            return True
        if parser.their_state is not h11.SEND_BODY:
            return False
        try:
            return isinstance(parser.next_event(), h11.EndOfMessage)
        except h11.RemoteProtocolError:
            return False

    # -- response -----------------------------------------------------
    def write(self, response: Response, head_only: bool) -> bool:
        """Write the response; return whether the connection stays
        open for another request."""
        parser = self.parser
        complete = self._finish_request()
        close = (
            response.close
            or not complete
            or bool(parser.trailing_data[0])
            or self.stopping()
        )
        deadline = self.now() + self.settings.idle_timeout
        try:
            data = serialize(parser, response, close, head_only)
            self.connection.send(data, deadline)
        except (Closed, Deadline, h11.LocalProtocolError):
            self.connection.close()
            return False
        if close or parser.our_state is not h11.DONE:
            # Unread request bytes may remain: close the write side
            # first and drain, so that the response is not lost.
            self.connection.close(linger=True)
            return False
        try:
            parser.start_next_cycle()
        except h11.LocalProtocolError:
            self.connection.close(linger=True)
            return False
        return True

    def run(self, accepted: float) -> None:
        began = True
        deadline = accepted + self.settings.header_timeout
        while True:
            head = self.read_head(began, deadline)
            if head is None:
                self.connection.close()
                return
            if isinstance(head, Response):
                self.write(head, False)
                self.connection.close(linger=True)
                return
            response = self.handler.handle(
                head, self.connection.peer, self.read_body
            )
            if response is None:
                self.connection.close()
                return
            if not self.write(response, head.method == "HEAD"):
                return
            self.state.busy = False
            began = False
            deadline = self.now() + self.settings.idle_timeout


def serve(
    connection: TlsConnection,
    handler: Handler,
    settings: ServerSettings,
    stopping: Callable[[], bool],
    accepted: float,
    state: ConnectionState | None = None,
    now: Callable[[], float] = time.monotonic,
) -> None:
    """Serve one connection until it closes. ``accepted`` is the
    monotonic time the connection arrived: the header timeout of its
    first request runs from there."""
    session = _Session(
        connection, handler, settings, stopping, state or ConnectionState(), now
    )
    try:
        session.run(accepted)
    finally:
        connection.close()
