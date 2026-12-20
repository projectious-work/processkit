"""A real ``processkit mcp serve --http`` process for the tests: a
Git repository on disk, an operator file with synthetic TLS material,
and clients for principals with a token or a client certificate."""

from __future__ import annotations

import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

from fakes import identity, repos
from fakes.gitrepo import git
from fakes.httpclient import Client, Reply, context, request, rpc

SRC = Path(__file__).resolve().parents[2] / "src"


def write_repository(root: Path, *docs: dict, toml: str | None = None) -> Path:
    """Write item documents into a Git repository and commit them."""
    root.mkdir(parents=True, exist_ok=True)
    if not (root / ".git").exists():
        git(root, "init", "-q", "-b", "main")
    (root / "processkit.toml").write_text(
        toml
        or repos.GOVERNED_TOML.replace(
            'profiles = ["service", "documentation"]\n', ""
        ),
        encoding="utf-8",
    )
    for doc in docs:
        path = root / repos.path_of(doc)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(repos.dumps(doc), encoding="utf-8")
        if doc["kind"] == "Skill":
            body = repos.template("skill.template.md").replace(
                "name: example-skill", f"name: {doc['metadata']['name']}"
            )
            (path.parent / "SKILL.md").write_text(body, encoding="utf-8")
    commit(root)
    return root


def commit(root: Path) -> None:
    git(root, "add", "-A")
    git(root, "commit", "-q", "--allow-empty", "-m", "content")


def toml_value(value: Any) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, int):
        return str(value)
    if isinstance(value, list):
        return "[" + ", ".join(toml_value(item) for item in value) + "]"
    return json.dumps(str(value))


def operator_file(path: Path, values: dict[str, Any], tail: str = "") -> Path:
    """An operator file from dotted keys."""
    tables: dict[str, dict[str, Any]] = {}
    for key, value in values.items():
        table, _, name = key.rpartition(".")
        tables.setdefault(table, {})[name] = value
    text = "schema-version = 1\n"
    for table in sorted(tables):
        text += f"\n[{table}]\n"
        for name, value in tables[table].items():
            text += f"{name} = {toml_value(value)}\n"
    path.write_text(text + tail, encoding="utf-8")
    return path


class Material:
    """TLS files of one server in a directory."""

    def __init__(self, directory: Path) -> None:
        directory.mkdir(parents=True, exist_ok=True)
        self.directory = directory
        self.certificate, self.key = identity.server_certificate().write(
            directory, "server"
        )
        self.bundle = str(directory / "ca.pem")
        Path(self.bundle).write_bytes(identity.authority().pem)

    def values(self, *authenticators: str, **more: Any) -> dict[str, Any]:
        """Operator values of the common server configuration."""
        made: dict[str, Any] = {
            "tls.certificate": self.certificate,
            "tls.private-key": self.key,
            "auth.authenticators": list(authenticators),
        }
        if "x509" in authenticators:
            made["auth.x509.ca-bundle"] = self.bundle
        if "trusted-proxy" in authenticators:
            made["auth.trusted-proxy.ca-bundle"] = self.bundle
        made.update(more)
        return made

    def write(self, name: str, data: bytes) -> str:
        path = self.directory / name
        path.write_bytes(data)
        return str(path)


def environment(extra: dict[str, str] | None = None) -> dict[str, str]:
    """A clean environment: no ``PROCESSKIT_`` variable, no proxy, no
    ambient credentials; ``SSL_CERT_FILE`` names the test CA."""
    keep = ("PATH", "HOME", "LANG", "LC_ALL", "TMPDIR")
    env = {name: os.environ[name] for name in keep if name in os.environ}
    for name, value in os.environ.items():
        if name.startswith("GIT_"):
            env[name] = value
    env["PYTHONPATH"] = str(SRC)
    env["PYTHONUNBUFFERED"] = "1"
    env.update(extra or {})
    return env


class ServerProcess:
    """One shared-server process on a free port of 127.0.0.1."""

    def __init__(
        self,
        root: Path,
        config: Path | None,
        *arguments: str,
        env: dict[str, str] | None = None,
        port: int | None = None,
    ) -> None:
        self.root = root
        self.port = port or identity.free_port()
        self.log_path = root.parent / f"server-{self.port}.log"
        command = [
            sys.executable,
            "-m",
            "processkit",
            "mcp",
            "serve",
            "--http",
            "--listen",
            f"127.0.0.1:{self.port}",
        ]
        if config is not None:
            command += ["--config", str(config)]
        command += list(arguments)
        self.command = command
        self._log = open(self.log_path, "wb")  # noqa: SIM115
        self.process = subprocess.Popen(
            command,
            cwd=root,
            env=environment(env),
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=self._log,
        )
        self.stdout = b""

    # -- lifecycle ----------------------------------------------------
    def wait_ready(self, seconds: float = 20.0) -> ServerProcess:
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            if self.process.poll() is not None:
                raise AssertionError(
                    f"the server ended with {self.process.returncode}: "
                    + self.stderr()
                )
            try:
                client = Client(self.port, timeout=2)
                client.send(request("GET", "/healthz"))
                reply = client.read()
                client.close()
                if reply is not None:
                    return self
            except OSError:
                time.sleep(0.05)
        raise AssertionError("the server did not answer: " + self.stderr())

    def wait_exit(self, seconds: float = 30.0) -> int:
        """Wait for a server that refuses to start."""
        self.stdout, _ = self.process.communicate(timeout=seconds)
        self._log.close()
        return self.process.returncode

    def stop(self, number: int = signal.SIGTERM, seconds: float = 30.0) -> int:
        if self.process.poll() is None:
            self.process.send_signal(number)
        try:
            self.stdout, _ = self.process.communicate(timeout=seconds)
        except subprocess.TimeoutExpired:
            self.process.kill()
            self.stdout, _ = self.process.communicate()
        self._log.close()
        return self.process.returncode

    # -- output -------------------------------------------------------
    def stderr(self) -> str:
        if not self._log.closed:
            self._log.flush()
        return self.log_path.read_text("utf-8", "replace")

    def records(self, event: str | None = None) -> list[dict[str, Any]]:
        """The JSON log records written so far."""
        out = []
        for line in self.stderr().splitlines():
            if not line.startswith("{"):
                continue
            try:
                record = json.loads(line)
            except ValueError:
                continue
            if event is None or record.get("event") == event:
                out.append(record)
        return out

    def diagnostics(self) -> list[str]:
        """Codes of the text diagnostics on standard error."""
        return [
            line.split(": ")[1]
            for line in self.stderr().splitlines()
            if line.startswith(("error: ", "warning: "))
        ]

    def listening(self) -> bool:
        try:
            Client(self.port, timeout=1).close()
            return True
        except OSError:
            return False


class Caller:
    """An MCP client of one principal: a bearer token, a client
    certificate, extra headers, or nothing."""

    def __init__(
        self,
        port: int,
        *,
        token: str | None = None,
        certificate: identity.Issued | None = None,
        directory: Path | None = None,
        headers: dict[str, str] | None = None,
    ) -> None:
        self.port = port
        self.headers = dict(headers or {})
        if token is not None:
            self.headers["Authorization"] = f"Bearer {token}"
        self.tls = context(certificate, directory)
        self.serial = 0

    def connect(self) -> Client:
        return Client(self.port, self.tls)

    def post(
        self,
        body: bytes,
        headers: dict[str, str] | None = None,
        target: str = "/mcp",
    ) -> Reply | None:
        """One POST on a fresh connection."""
        client = self.connect()
        try:
            client.send(
                request(
                    "POST", target, body, {**self.headers, **(headers or {})}
                )
            )
            return client.read()
        finally:
            client.close()

    def call(self, method: str, params: Any = None) -> Reply | None:
        self.serial += 1
        return self.post(rpc(method, params, self.serial))

    def tool(self, name: str, /, **arguments: Any) -> dict[str, Any]:
        """The ``structuredContent`` of a tool call."""
        reply = self.call("tools/call", {"name": name, "arguments": arguments})
        assert reply is not None and reply.status == 200, reply
        return reply.json["result"]["structuredContent"]

    def names(self, name: str, /, **arguments: Any) -> list[str]:
        document = self.tool(name, **arguments)
        return [row["ref"]["name"] for row in document["data"]["items"]]

    def briefing(self) -> str:
        reply = self.call("initialize", {"protocolVersion": "2025-06-18"})
        assert reply is not None and reply.status == 200, reply
        return reply.json["result"]["instructions"]
