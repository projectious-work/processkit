"""HTTP/1.1 connections and transport limits over a real TLS socket
with a fake request handler (WP5-11; PK-SEC-004, -020, -022, -025;
baseline N-11, N-15, N-30; review F-13, F-15; security@v1 J9)."""

from __future__ import annotations

import json
import threading
import time
from pathlib import Path

import pytest

from fakes import identity
from fakes.httpclient import Client, request, wait_until
from processkit.adapters.x509_leaf import CryptographyCertificates
from processkit.server import listen, tls
from processkit.server.http import responses
from processkit.server.http11 import BodyFailure
from processkit.server.listener import Listener, ThreadRunner
from processkit.server.settings import ServerSettings

READER = CryptographyCertificates()
SECURITY = dict(responses.REQUIRED_HEADERS)


class Handler:
    """Stands in for the request pipeline."""

    def __init__(self, limit: int = 1000, timeout: float = 1.0) -> None:
        self.limit = limit
        self.timeout = timeout
        self.events: list[str] = []
        self.heads: list = []
        self.hold = threading.Event()
        self.hold.set()

    def handle(self, head, peer, read_body):
        self.heads.append(head)
        if head.target == "/drop":
            return None
        if head.target == "/reject":
            made = responses.rejection("access.unauthenticated", "No.")
            return responses.finish(made)
        if head.method == "GET":
            return responses.finish(responses.health("healthy"))
        body = read_body(self.limit, head.received + self.timeout)
        self.hold.wait(5)
        if isinstance(body, BodyFailure):
            status = {"too-large": 413, "timeout": 200, "malformed": 400}
            text = json.dumps({"failure": body.value}).encode()
            return responses.finish(
                responses.Response(status[body.value], (), text, True)
            )
        text = json.dumps({"size": len(body)}).encode()
        return responses.finish(responses.Response(200, (), text))

    def transport_rejection(self, code):
        self.events.append(code)
        return responses.finish(
            responses.rejection(code, "Rejected.", (), True)
        )

    def malformed(self):
        self.events.append("malformed")
        return responses.finish(responses.Response(400, (), b"", True))

    def header_timeout(self):
        self.events.append("header-timeout")

    def connection_limit(self):
        self.events.append("connection-limit")
        return responses.finish(
            responses.rejection(
                "security.connection-limit",
                "Busy.",
                (("Retry-After", "1"),),
                True,
            )
        )

    def certificate_rejected(self, reason, cause=None):
        self.events.append(f"certificate:{reason}")


class Server:
    def __init__(self, tmp_path: Path, handler: Handler, **values) -> None:
        cert, key = identity.server_certificate().write(tmp_path, "server")
        self.settings = ServerSettings(
            certificate=cert,
            private_key=key,
            authenticators=("oidc",),
            **values,
        )
        self.handler = handler
        self.listener = Listener(
            listen.Address("127.0.0.1", 0),
            tls.build_context(self.settings),
            self.settings,
            handler,
            READER,
            tls.Membership(),
        )
        self.listener.bind()
        self.port = self.listener.port
        self.stop = threading.Event()
        self.thread = threading.Thread(
            target=self.listener.serve, args=(self.stop.is_set,), daemon=True
        )
        self.thread.start()

    def close(self, grace: float = 2.0) -> bool:
        self.stop.set()
        done = self.listener.shutdown(grace)
        self.thread.join(5)
        return done and not self.thread.is_alive()


@pytest.fixture()
def start(tmp_path):
    made: list[Server] = []

    def run(handler: Handler | None = None, **values) -> Server:
        server = Server(tmp_path, handler or Handler(), **values)
        made.append(server)
        return server

    yield run
    for server in made:
        assert server.close()


def head_of(size: int) -> bytes:
    """A request head of exactly ``size`` bytes."""
    base = b"GET /healthz HTTP/1.1\r\nHost: pk.test\r\nX-Pad: "
    return base + b"a" * (size - len(base) - 4) + b"\r\n\r\n"


@pytest.mark.req("PK-SEC-025", "PK-SEC-026")
def test_keep_alive_and_the_three_headers(start) -> None:
    server = start()
    client = Client(server.port)
    for _ in range(3):
        client.send(request("GET", "/healthz"))
        reply = client.read()
        assert reply.status == 200 and reply.json == {"state": "healthy"}
        for name, value in SECURITY.items():
            assert reply.headers[name.lower()] == value
        assert reply.headers["content-type"] == "application/json"
        assert "server" not in reply.headers and "date" not in reply.headers
        assert "connection" not in reply.headers
    client.send(request("POST", "/mcp", b'{"a":1}'))
    assert client.read().json == {"size": 7}
    assert server.listener.open_connections == 1
    assert len(server.handler.heads) == 4
    head = server.handler.heads[-1]
    assert head.values("content-type") == ["application/json"]
    assert head.values("Host") == ["pk.test"]
    client.close()
    assert wait_until(lambda: server.listener.open_connections == 0)


@pytest.mark.req("PK-SEC-025")
def test_the_header_size_limit_is_exact(start) -> None:
    server = start(max_header_bytes=4096)
    client = Client(server.port)
    client.send(head_of(4096))
    assert client.read().status == 200
    client.send(head_of(4097))
    reply = client.read()
    assert reply.status == 431 and reply.code == "security.header-too-large"
    assert reply.headers["connection"] == "close"
    assert client.closed()
    # A head that never ends is refused once it passes the limit.
    endless = Client(server.port)
    endless.send(
        b"GET /healthz HTTP/1.1\r\nHost: pk.test\r\nX-Pad: " + b"a" * 5000
    )
    reply = endless.read()
    assert reply.status == 431 and endless.closed()
    assert server.handler.events == ["security.header-too-large"] * 2
    assert len(server.handler.heads) == 1


@pytest.mark.req("PK-SEC-025", "PK-SEC-026")
def test_journey_9_header_timeout_and_idle_timeout(start) -> None:
    server = start(header_timeout=1, idle_timeout=2)
    # Half a header block, then silence: closed without a response.
    half = Client(server.port)
    half.send(b"GET /healthz HTTP/1.1\r\nHost: pk")
    started = time.monotonic()
    assert half.read() is None
    assert 0.7 < time.monotonic() - started < 2.5
    assert server.handler.events == ["header-timeout"]
    # Bytes dripped within the timeout are served; the deadline is
    # absolute, so a drip that takes longer is cut off.
    drip = Client(server.port)
    for byte in request("GET", "/healthz"):
        drip.send(bytes([byte]))
    assert drip.read().status == 200
    served = time.monotonic()
    slow = Client(server.port)
    started = time.monotonic()
    try:
        for byte in head_of(400):
            slow.send(bytes([byte]))
            time.sleep(0.01)
            if time.monotonic() - started > 3:
                break
    except OSError:
        pass
    assert slow.read() is None
    assert server.handler.events == ["header-timeout"] * 2
    # A kept-alive connection without a next request closes at the
    # idle timeout, without a rejection record.
    assert drip.closed(5)
    assert 1.5 < time.monotonic() - served < 3.5
    assert server.handler.events == ["header-timeout"] * 2
    # A new connection that sends nothing ends at the header timeout.
    silent = Client(server.port)
    assert silent.closed(3)
    assert server.handler.events == ["header-timeout"] * 3


@pytest.mark.req("PK-SEC-025")
def test_journey_9_the_connection_over_the_limit(start) -> None:
    server = start(max_connections=2, header_timeout=3)
    first, second = Client(server.port), Client(server.port)
    assert wait_until(lambda: server.listener.open_connections == 2)
    third = Client(server.port)
    third.send(request("GET", "/healthz"))
    reply = third.read()
    assert reply.status == 503
    assert reply.code == "security.connection-limit"
    assert reply.headers["retry-after"] == "1"
    assert reply.headers["connection"] == "close"
    for name, value in SECURITY.items():
        assert reply.headers[name.lower()] == value
    assert third.closed()
    assert server.handler.events == ["connection-limit"]
    assert server.handler.heads == []
    # The two connections still work, and a slot frees on close.
    first.send(request("GET", "/healthz"))
    assert first.read().status == 200
    second.close()
    assert wait_until(lambda: server.listener.open_connections == 1)
    fourth = Client(server.port)
    fourth.send(request("GET", "/healthz"))
    assert fourth.read().status == 200


@pytest.mark.req("PK-SEC-004", "PK-MCP-040")
def test_bodies_at_and_over_the_limit(start) -> None:
    server = start(Handler(limit=100))
    client = Client(server.port)
    client.send(request(body=b"x" * 100))
    assert client.read().json == {"size": 100}
    client.send(request(body=b"x" * 101))
    reply = client.read()
    assert reply.status == 413 and reply.json == {"failure": "too-large"}
    assert client.closed()
    chunked = Client(server.port)
    head = request(headers={"Transfer-Encoding": "chunked"})
    chunked.send(
        head
        + b"32\r\n"
        + b"x" * 50
        + b"\r\n32\r\n"
        + b"y" * 50
        + b"\r\n0\r\n\r\n"
    )
    assert chunked.read().json == {"size": 100}
    chunked.send(
        head
        + b"32\r\n"
        + b"x" * 50
        + b"\r\n33\r\n"
        + b"y" * 51
        + b"\r\n0\r\n\r\n"
    )
    assert chunked.read().status == 413
    # A body over the limit within the bounds of the lingering close
    # (64 KiB, one second): the client reads the whole response
    # although the server never read the rest (review F-13).
    big = Client(server.port)
    big.send(request(body=b"x" * 40000))
    reply = big.read()
    assert reply is not None and reply.status == 413
    assert reply.json == {"failure": "too-large"}
    # Far beyond those bounds the connection may be reset instead;
    # the server survives either way.
    huge = Client(server.port)
    try:
        huge.send(request(body=b"x" * 3000000))
        reply = huge.read()
    except OSError:
        reply = None
    assert reply is None or reply.status == 413
    again = Client(server.port)
    again.send(request(body=b"{}"))
    assert again.read().json == {"size": 2}


@pytest.mark.req("PK-SEC-025")
def test_a_rejection_with_an_unread_body_is_readable(start) -> None:
    """Review F-13: lingering close after a rejection that leaves the
    body unread."""
    server = start()
    for _ in range(5):
        client = Client(server.port)
        client.send(request("POST", "/reject", b"y" * 40000))
        reply = client.read()
        assert reply is not None and reply.status == 401
        assert reply.code == "access.unauthenticated"
        assert reply.headers["connection"] == "close"
        assert client.closed()
    client = Client(server.port)
    client.send(request("GET", "/drop"))
    assert client.read() is None


@pytest.mark.req("PK-SEC-004", "PK-SEC-022")
@pytest.mark.parametrize(
    "raw",
    [
        b"POST /mcp HTTP/1.1\r\nHost: a\r\nContent-Length: 3\r\n"
        b"Transfer-Encoding: chunked\r\n\r\n3\r\nabc\r\n0\r\n\r\n",
        b"POST /mcp HTTP/1.1\r\nHost: a\r\nContent-Length: 3\r\n"
        b"Content-Length: 3\r\n\r\nabc",
        b"POST /mcp HTTP/1.1\r\nHost: a\r\nContent-Length: 3\r\n"
        b"Content-Length: 4\r\n\r\nabcd",
        b"POST /mcp HTTP/1.1\r\nHost: a\r\nContent-Length: 3, 3\r\n\r\nabc",
        b"POST /mcp HTTP/1.1\r\nHost: a\r\nContent-Length: +3\r\n\r\nabc",
        b"POST /mcp HTTP/1.1\r\nHost: a\r\nTransfer-Encoding: gzip, chunked"
        b"\r\n\r\n0\r\n\r\n",
        b"POST /mcp HTTP/1.1\r\nHost: a\r\nTransfer-Encoding: chunked\r\n"
        b"Transfer-Encoding: chunked\r\n\r\n0\r\n\r\n",
        b"POST /mcp HTTP/1.1\r\nHost: a\r\nTransfer-Encoding: identity\r\n\r\n",
        b"GET /healthz HTTP/1.1\nHost: a\n\n",
        b"GET /healthz HTTP/1.1\r\nHost: a\r\nX-A: 1\n\r\n",
        b"GET /healthz HTTP/1.1\r\nHost: a\r\nX-A: 1\r\n folded\r\n\r\n",
        b"\r\nGET /healthz HTTP/1.1\r\nHost: a\r\n\r\n",
        b"GET /healthz HTTP/1.1\r\nHost: a\r\nHost: b\r\n\r\n",
        b"GET /healthz HTTP/1.1\r\n\r\n",
        b"GET /healthz\r\nHost: a\r\n\r\n",
        b"GET /healthz HTTP/2.0\r\nHost: a\r\n\r\n",
        b"NOT HTTP AT ALL\r\n\r\n",
        b"GET /hea lthz HTTP/1.1\r\nHost: a\r\n\r\n",
        b"GET /healthz HTTP/1.1\r\nHost: a\r\nX A: 1\r\n\r\n",
        b"GET /healthz HTTP/1.1\r\nHost: a\r\nX-A : 1\r\n\r\n",
        b"GET /healthz HTTP/1.1\r\nHost: a\r\nX-A: \x00\r\n\r\n",
        b"GET /h\xe9 HTTP/1.1\r\nHost: a\r\n\r\n",
    ],
)
def test_malformed_and_ambiguous_requests_are_refused(start, raw) -> None:
    server = start()
    client = Client(server.port)
    client.send(raw)
    reply = client.read()
    assert reply is not None and reply.status == 400
    assert reply.body == b""
    for name, value in SECURITY.items():
        assert reply.headers[name.lower()] == value
    assert client.closed()
    assert server.handler.events == ["malformed"]
    assert server.handler.heads == []
    # The server survives and keeps serving.
    again = Client(server.port)
    again.send(request("GET", "/healthz"))
    assert again.read().status == 200


@pytest.mark.req("PK-SEC-004")
def test_expect_continue_and_a_truncated_body(start) -> None:
    server = start(Handler(limit=100))
    client = Client(server.port)
    client.send(
        request(
            headers={
                "Expect": "100-continue",
                "Content-Length": "5",
                "Content-Type": "application/json",
            }
        )
    )
    client.sock.settimeout(5)
    interim = client.sock.recv(4096)
    assert interim.startswith(b"HTTP/1.1 100 ")
    client.send(b"12345")
    assert client.read().json == {"size": 5}
    cut = Client(server.port)
    cut.send(
        request(
            headers={"Content-Length": "50", "Content-Type": "application/json"}
        )
        + b"short"
    )
    cut.sock.shutdown(1)
    # The body can never be completed: a 400 or a plain close.
    reply = cut.read()
    assert reply is None or reply.json == {"failure": "malformed"}
    assert len(server.handler.heads) == 2
    again = Client(server.port)
    again.send(request(body=b"{}"))
    assert again.read().json == {"size": 2}


@pytest.mark.req("PK-MCP-040", "PK-SEC-025")
def test_a_slow_body_ends_at_the_deadline(start) -> None:
    """Baseline E-02: the body is read under the request deadline."""
    server = start(Handler(limit=1000, timeout=0.6))
    client = Client(server.port)
    client.send(
        request(
            headers={
                "Content-Length": "500",
                "Content-Type": "application/json",
            }
        )
    )
    started = time.monotonic()
    for _ in range(4):
        client.send(b"x" * 10)
        time.sleep(0.1)
    reply = client.read()
    assert reply.status == 200 and reply.json == {"failure": "timeout"}
    assert 0.4 < time.monotonic() - started < 2.5
    assert client.closed()


@pytest.mark.req("PK-SEC-025")
def test_pipelined_requests_are_not_served(start) -> None:
    server = start()
    client = Client(server.port)
    client.send(request("GET", "/healthz") * 3)
    reply = client.read()
    assert reply.status == 200 and reply.headers["connection"] == "close"
    assert client.read() is None
    assert len(server.handler.heads) == 1


@pytest.mark.req("PK-SEC-026")
def test_head_and_http_1_0(start) -> None:
    server = start()
    client = Client(server.port)
    client.send(request("HEAD", "/healthz"))
    client.sock.settimeout(5)
    data = b""
    while b"\r\n\r\n" not in data:
        data += client.sock.recv(4096)
    assert data.startswith(b"HTTP/1.1 ") and data.endswith(b"\r\n\r\n")
    old = Client(server.port)
    old.send(b"GET /healthz HTTP/1.0\r\n\r\n")
    reply = old.read()
    assert reply.status == 200 and old.closed()


@pytest.mark.req("PK-MCP-041")
def test_shutdown_lets_a_request_finish_and_closes_the_rest(
    start, tmp_path
) -> None:
    """Baseline N-30."""
    handler = Handler()
    server = Server(tmp_path, handler)
    idle = Client(server.port)
    idle.send(request("GET", "/healthz"))
    assert idle.read().status == 200
    busy = Client(server.port)
    handler.hold.clear()
    busy.send(request(body=b"{}"))
    assert wait_until(lambda: len(handler.heads) == 2)
    result: list[bool] = []
    closer = threading.Thread(target=lambda: result.append(server.close(5)))
    closer.start()
    assert idle.closed(3)
    time.sleep(0.2)
    handler.hold.set()
    reply = busy.read()
    assert reply.status == 200 and reply.headers["connection"] == "close"
    closer.join(10)
    assert result == [True]
    with pytest.raises(OSError):
        Client(server.port, timeout=1)


@pytest.mark.req("PK-MCP-040")
def test_the_thread_runner() -> None:
    runner = ThreadRunner()
    done: list[str] = []
    assert runner.run(
        lambda: 7, time.monotonic() + 2, lambda: done.append("a")
    ) == (
        True,
        7,
    )
    release = threading.Event()

    def slow():
        release.wait(5)
        return "late"

    started = time.monotonic()
    assert runner.run(
        slow, time.monotonic() + 0.2, lambda: done.append("b")
    ) == (
        False,
        None,
    )
    assert time.monotonic() - started < 1
    assert done == ["a"] and not runner.join(0.1)
    release.set()
    assert runner.join(2) and done == ["a", "b"]

    def broken():
        raise RuntimeError("boom")

    with pytest.raises(RuntimeError):
        runner.run(broken, time.monotonic() + 2, lambda: done.append("c"))
    assert done == ["a", "b", "c"]
