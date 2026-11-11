"""A raw-line MCP client over the real stdio server process."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

from fakes import repos

REPO = Path(__file__).resolve().parents[2]


def write_repo(root: Path, memory=None) -> None:
    """Write an in-memory repository (default: the governed project)."""
    memory = memory or repos.governed()
    for path, data in memory.files.items():
        target = root / path.removeprefix("/repo/")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)


def environment(extra: dict[str, str] | None = None) -> dict[str, str]:
    env = {
        key: value
        for key, value in os.environ.items()
        if not key.startswith("PROCESSKIT_")
    }
    env["PYTHONPATH"] = str(REPO / "src")
    env.update(extra or {})
    return env


def cli(*argv: str, cwd: Path, stdin: str = "", env=None):
    """Run the real CLI process; returns the completed process."""
    return subprocess.run(
        [sys.executable, "-m", "processkit", *argv],
        cwd=cwd,
        input=stdin,
        capture_output=True,
        text=True,
        env=environment(env),
        timeout=60,
    )


class Client:
    """Speaks JSON-RPC lines with ``processkit mcp serve --stdio``."""

    def __init__(self, cwd: Path, *argv: str, env=None) -> None:
        self.process = subprocess.Popen(
            [sys.executable, "-m", "processkit", "mcp", "serve", *argv],
            cwd=cwd,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            env=environment(env),
        )
        self.serial = 0
        self.lines: list[bytes] = []

    def send(self, raw: bytes) -> None:
        assert self.process.stdin is not None
        self.process.stdin.write(raw + b"\n")
        self.process.stdin.flush()

    def read(self) -> dict[str, Any]:
        assert self.process.stdout is not None
        line = self.process.stdout.readline()
        assert line, "the server closed its output"
        self.lines.append(line)
        return json.loads(line)

    def notify(self, method: str, params: Any = None) -> None:
        message: dict[str, Any] = {"jsonrpc": "2.0", "method": method}
        if params is not None:
            message["params"] = params
        self.send(json.dumps(message).encode())

    def post(self, method: str, params: Any = None) -> int:
        self.serial += 1
        message: dict[str, Any] = {
            "jsonrpc": "2.0",
            "id": self.serial,
            "method": method,
        }
        if params is not None:
            message["params"] = params
        self.send(json.dumps(message).encode())
        return self.serial

    def request(self, method: str, params: Any = None) -> dict[str, Any]:
        sent = self.post(method, params)
        reply = self.read()
        assert reply["id"] == sent, reply
        return reply

    def initialize(self, version: str = "2025-11-25") -> dict[str, Any]:
        reply = self.request(
            "initialize",
            {
                "protocolVersion": version,
                "capabilities": {},
                "clientInfo": {"name": "test", "version": "0"},
            },
        )
        self.notify("notifications/initialized")
        return reply["result"]

    def tool(self, tool: str, /, **arguments: Any) -> dict[str, Any]:
        reply = self.request(
            "tools/call", {"name": tool, "arguments": arguments}
        )
        return reply["result"]

    def close(self) -> tuple[int, str]:
        """End the input; return the exit code and standard error."""
        assert self.process.stdin is not None
        self.process.stdin.close()
        code = self.process.wait(30)
        assert self.process.stdout and self.process.stderr
        rest = self.process.stdout.read()
        self.lines += rest.splitlines(keepends=True)
        err = self.process.stderr.read().decode()
        self.process.stdout.close()
        self.process.stderr.close()
        return code, err

    def kill(self) -> None:
        if self.process.poll() is None:
            self.process.kill()
            self.process.wait(10)
        for stream in (
            self.process.stdin,
            self.process.stdout,
            self.process.stderr,
        ):
            if stream and not stream.closed:
                stream.close()
