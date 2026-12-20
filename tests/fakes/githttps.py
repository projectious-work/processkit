"""A Git server over ``https`` on 127.0.0.1 for the ``fetch`` tests
(PK1-P8 FU-04; PK-TEST-008): the smart HTTP protocol of the installed
``git http-backend`` behind a TLS listener with a certificate of the
test authority. Nothing reaches a real network; the only credential is
a synthetic one that a test hands to Git, never to processkit.
"""

from __future__ import annotations

import base64
import http.server
import os
import shutil
import ssl
import subprocess
import tempfile
import threading
from pathlib import Path
from typing import Any

from fakes.identity import Authority, authority


class _Handler(http.server.BaseHTTPRequestHandler):
    server_version = "pk-git-https"

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        return

    def _serve(self) -> None:
        owner: GitHttpsServer = self.server.owner  # type: ignore[attr-defined]
        path, _, query = self.path.partition("?")
        header = self.headers.get("Authorization")
        owner.requests.append((self.command, path, query, header))
        if owner.credentials is not None:
            user, password = owner.credentials
            token = base64.b64encode(f"{user}:{password}".encode()).decode()
            if header != f"Basic {token}":
                self.send_response(401)
                self.send_header("WWW-Authenticate", 'Basic realm="pk-test"')
                self.send_header("Content-Length", "0")
                self.end_headers()
                return
        length = int(self.headers.get("Content-Length") or 0)
        body = self.rfile.read(length) if length else b""
        environment = {
            "PATH": os.environ.get("PATH", ""),
            "GIT_PROJECT_ROOT": str(owner.root),
            "GIT_HTTP_EXPORT_ALL": "1",
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_CONFIG_GLOBAL": os.devnull,
            "REQUEST_METHOD": self.command,
            "PATH_INFO": path,
            "QUERY_STRING": query,
            "CONTENT_TYPE": self.headers.get("Content-Type", ""),
            "CONTENT_LENGTH": str(len(body)),
            "REMOTE_ADDR": "127.0.0.1",
        }
        for name, variable in (
            ("Git-Protocol", "GIT_PROTOCOL"),
            ("Content-Encoding", "HTTP_CONTENT_ENCODING"),
        ):
            if self.headers.get(name):
                environment[variable] = self.headers[name]
        done = subprocess.run(  # noqa: S603
            [owner.git, "http-backend"],
            input=body,
            capture_output=True,
            env=environment,
            timeout=60,
            check=False,
        )
        head, _, payload = done.stdout.partition(b"\r\n\r\n")
        status = 200
        headers = []
        for line in head.decode("latin-1").split("\r\n"):
            name, _, value = line.partition(":")
            if name.lower() == "status":
                status = int(value.split()[0])
            elif name:
                headers.append((name, value.strip()))
        self.send_response(status)
        for name, value in headers:
            self.send_header(name, value)
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    do_GET = _serve  # noqa: N815
    do_POST = _serve  # noqa: N815


class GitHttpsServer:
    """Serves the bare repositories below ``root`` at
    ``https://127.0.0.1:<port>/<name>.git``. ``credentials`` makes
    every request need that user and password (HTTP Basic);
    ``requests`` records method, path, query, and the Authorization
    header of every request."""

    def __init__(
        self,
        root: Path,
        ca: Authority | None = None,
        credentials: tuple[str, str] | None = None,
    ) -> None:
        self.root = root
        self.ca = ca or authority()
        self.credentials = credentials
        self.requests: list[tuple[str, str, str, str | None]] = []
        self.git = shutil.which("git") or "git"
        self._directory = Path(tempfile.mkdtemp(prefix="pk-git-https-"))
        issued = self.ca.server("127.0.0.1", "localhost")
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        context.load_cert_chain(*issued.write(self._directory, "server"))
        self.ca_file = str(self._directory / "ca.pem")
        Path(self.ca_file).write_bytes(self.ca.pem)
        self._server = http.server.ThreadingHTTPServer(
            ("127.0.0.1", 0), _Handler
        )
        self._server.daemon_threads = True
        self._server.owner = self  # type: ignore[attr-defined]
        self._server.socket = context.wrap_socket(
            self._server.socket, server_side=True
        )
        self.port = self._server.server_address[1]
        self._thread = threading.Thread(
            target=lambda: self._server.serve_forever(0.05), daemon=True
        )
        self._thread.start()

    def url(self, name: str) -> str:
        return f"https://127.0.0.1:{self.port}/{name}.git"

    def publish(self, source: Path, name: str) -> str:
        """Clone ``source`` as the bare repository ``name`` and return
        its ``https`` URL."""
        target = self.root / f"{name}.git"
        subprocess.run(  # noqa: S603
            [self.git, "clone", "--quiet", "--bare", str(source), str(target)],
            check=True,
            capture_output=True,
        )
        return self.url(name)

    def close(self) -> None:
        self._server.shutdown()
        self._server.server_close()
        self._thread.join(5)
        shutil.rmtree(self._directory, ignore_errors=True)
