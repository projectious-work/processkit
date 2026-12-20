"""A raw TLS client for the shared-server tests: it writes exactly
the bytes a test gives and reads HTTP/1.1 responses with a small
reader of its own (test code only)."""

from __future__ import annotations

import json
import socket
import ssl
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from fakes import identity


@dataclass
class Reply:
    status: int
    headers: dict[str, str]
    body: bytes
    lines: list[tuple[str, str]] = field(default_factory=list)

    @property
    def json(self) -> Any:
        return json.loads(self.body)

    @property
    def code(self) -> str | None:
        """``error.data.code`` of a JSON-RPC error body."""
        try:
            return self.json["error"]["data"]["code"]
        except (ValueError, KeyError, TypeError):
            return None


def context(
    issued: identity.Issued | None = None,
    directory: Path | None = None,
    ca: identity.Authority | None = None,
) -> ssl.SSLContext:
    made = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    made.load_verify_locations(cadata=(ca or identity.authority()).pem.decode())
    if issued is not None:
        assert directory is not None
        cert, key = issued.write(directory, f"client-{issued.serial}")
        made.load_cert_chain(cert, key)
    return made


class Client:
    """One TLS connection to 127.0.0.1."""

    def __init__(
        self,
        port: int,
        tls: ssl.SSLContext | None = None,
        timeout: float = 10.0,
    ) -> None:
        raw = socket.create_connection(("127.0.0.1", port), timeout=timeout)
        self.sock = (tls or context()).wrap_socket(
            raw, server_hostname="127.0.0.1"
        )
        self.buffer = b""

    def send(self, data: bytes) -> None:
        self.sock.sendall(data)

    def _fill(self) -> bool:
        try:
            data = self.sock.recv(65536)
        except (ssl.SSLError, OSError):
            return False
        if not data:
            return False
        self.buffer += data
        return True

    def read(self) -> Reply | None:
        """The next response, or None when the server closed without
        one."""
        while b"\r\n\r\n" not in self.buffer:
            if not self._fill():
                return None
        head, _, rest = self.buffer.partition(b"\r\n\r\n")
        lines = head.decode("latin-1").split("\r\n")
        status = int(lines[0].split(" ")[1])
        pairs = [tuple(line.split(": ", 1)) for line in lines[1:]]
        headers = {name.lower(): value for name, value in pairs}
        length = int(headers.get("content-length", "0"))
        while len(rest) < length:
            if not self._fill():
                break
            rest = self.buffer.partition(b"\r\n\r\n")[2]
        self.buffer = rest[length:]
        if status == 100:
            return self.read()
        return Reply(status, headers, rest[:length], pairs)  # type: ignore[arg-type]

    def closed(self, within: float = 5.0) -> bool:
        """Whether the server closes the connection within a time,
        without sending anything further."""
        self.sock.settimeout(within)
        try:
            data = self.sock.recv(65536)
        except TimeoutError:
            return False
        except (ssl.SSLError, OSError):
            return True
        self.buffer += data
        return data == b""

    def close(self) -> None:
        try:
            self.sock.close()
        except OSError:
            pass


def request(
    method: str = "POST",
    target: str = "/mcp",
    body: bytes | None = None,
    headers: dict[str, str] | None = None,
    host: str = "pk.test",
) -> bytes:
    """The bytes of one request with ``Content-Length`` framing."""
    lines = [f"{method} {target} HTTP/1.1", f"Host: {host}"]
    given = dict(headers or {})
    if body is not None:
        given.setdefault("Content-Type", "application/json")
        given.setdefault("Content-Length", str(len(body)))
    lines += [f"{name}: {value}" for name, value in given.items()]
    return ("\r\n".join(lines) + "\r\n\r\n").encode("latin-1") + (body or b"")


def rpc(method: str, params: Any = None, identifier: Any = 1) -> bytes:
    message: dict[str, Any] = {"jsonrpc": "2.0", "method": method}
    if identifier is not None:
        message["id"] = identifier
    if params is not None:
        message["params"] = params
    return json.dumps(message).encode()


def wait_until(condition, seconds: float = 5.0) -> bool:
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        if condition():
            return True
        time.sleep(0.01)
    return bool(condition())
