"""The stdio server over pipes, in process: concurrency, timeout,
cancellation, lifecycle, and the end of input (PK-MCP-040, PK-MCP-041,
PK-MCP-043, PK-MCP-071, PK-MCP-081; WP3-11)."""

from __future__ import annotations

import json
import os
import threading
import time

import pytest

from fakes import repos
from fakes.context import Serving, services
from processkit.mcp.endpoint import McpEndpoint
from processkit.mcp.stdio import StdioServer

S = services()
B = "https://schemas.projectious.work/processkit/v1/mcp-context-serving/"
RPC_ERROR = S.schemas.validator(B + "rpc-error.schema.json")
INITIALIZE = {
    "protocolVersion": "2025-11-25",
    "capabilities": {},
    "clientInfo": {"name": "unit", "version": "0"},
}


def call(identifier, task: str) -> dict:
    return {
        "jsonrpc": "2.0",
        "id": identifier,
        "method": "tools/call",
        "params": {"name": "get_context", "arguments": {"task": task}},
    }


class Bench:
    """A stdio server whose ``tools/call`` blocks until the test
    releases the task named in its arguments."""

    def __init__(
        self, limit: int = 2, timeout: int = 30, max_bytes: int = 2097152
    ) -> None:
        self.served = Serving(repos.governed())
        self.gates: dict[str, threading.Event] = {}
        self.tokens: dict[str, object] = {}
        self.started = threading.Semaphore(0)
        session = self.served.session
        original = session.call

        def slow(ctx, name, arguments):
            task = (
                arguments.get("task", "") if isinstance(arguments, dict) else ""
            )
            if task.startswith("wait-"):
                self.tokens[task] = ctx.interrupt
                gate = self.gates.setdefault(task, threading.Event())
                self.started.release()
                gate.wait(10)
            return original(ctx, name, arguments)

        session.call = slow
        endpoint = McpEndpoint(
            session=session,
            release=S.release,
            data=S.data,
            catalog=self.served.base.catalog,
            limits=self.served.base.settings.limits,
            max_request_bytes=max_bytes,
        )
        self.served.backend.use_schemas(
            {
                name: endpoint.manifest.input_schema(name)
                for name in self.served.backend.tools
            }
        )
        self.signal: list[int] = []
        self.disarmed = threading.Event()
        in_read, self._in_write = os.pipe()
        self._out_read, out_write = os.pipe()
        self._stdin = os.fdopen(in_read, "rb")
        self._stdout = os.fdopen(out_write, "wb")
        self._input = os.fdopen(self._in_write, "wb")
        self._output = os.fdopen(self._out_read, "rb")
        self.server = StdioServer(
            endpoint,
            self._stdin,
            self._stdout,
            self.served.principal,
            max_request_bytes=max_bytes,
            max_concurrent=limit,
            timeout_seconds=timeout,
            disarm=self.disarmed.set,
            pending=lambda: self.signal[0] if self.signal else None,
        )
        self.code: list[int] = []
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()

    def _run(self) -> None:
        self.code.append(self.server.run())
        self._stdout.close()

    def gate(self, task: str) -> threading.Event:
        return self.gates.setdefault(task, threading.Event())

    def send(self, message: dict | bytes) -> None:
        raw = (
            message
            if isinstance(message, bytes)
            else json.dumps(message).encode()
        )
        self._input.write(raw + b"\n")
        self._input.flush()

    def read(self) -> dict | None:
        raw = self._output.readline()
        return json.loads(raw) if raw else None

    def wait_for(self, identifier) -> dict:
        while True:
            message = self.read()
            assert message is not None, "the server ended"
            if message.get("id") == identifier:
                return message

    def initialize(self) -> None:
        self.send(
            {
                "jsonrpc": "2.0",
                "id": "init",
                "method": "initialize",
                "params": INITIALIZE,
            }
        )
        assert "result" in self.wait_for("init")

    def running(self, task: str) -> None:
        self.gate(task)
        assert self.started.acquire(timeout=10)

    def finish(self) -> None:
        self._input.close()
        self.thread.join(15)
        assert not self.thread.is_alive()


def error_of(reply: dict) -> tuple[int, str]:
    RPC_ERROR.validate(reply)
    assert len(json.dumps(reply).encode()) <= 8192
    return reply["error"]["code"], reply["error"]["data"]["code"]


@pytest.mark.req("PK-MCP-040", "PK-MCP-081", "PK-SEC-020")
def test_a_request_over_the_limit_is_rejected_at_once() -> None:
    bench = Bench(limit=2)
    bench.initialize()
    bench.send(call(1, "wait-a"))
    bench.send(call(2, "wait-b"))
    bench.running("wait-a")
    bench.running("wait-b")
    bench.send(call(3, "wait-c"))
    reply = bench.wait_for(3)
    assert error_of(reply) == (-32000, "mcp-context-serving.concurrency-limit")
    assert reply["error"]["data"]["evidence"] == {
        "limit": "mcp.max-concurrent-requests",
        "maximum": 2,
    }
    bench.gate("wait-a").set()
    assert "result" in bench.wait_for(1)
    bench.send(call(4, "ok"))
    assert "result" in bench.wait_for(4)
    bench.gate("wait-b").set()
    assert "result" in bench.wait_for(2)
    bench.finish()
    assert bench.code == [0]


@pytest.mark.req("PK-MCP-040", "PK-MCP-081", "PK-MCP-071")
def test_a_timeout_cancels_and_the_thread_keeps_its_slot() -> None:
    bench = Bench(limit=1, timeout=1)
    bench.initialize()
    bench.send(call(1, "wait-a"))
    bench.running("wait-a")
    reply = bench.wait_for(1)
    assert error_of(reply) == (-32001, "mcp-context-serving.request-timeout")
    assert bench.tokens["wait-a"].requested() is not None
    # The abandoned work counts against the limit until it ends.
    bench.send(call(2, "ok"))
    assert error_of(bench.wait_for(2))[0] == -32000
    bench.gate("wait-a").set()
    deadline = time.monotonic() + 10
    while time.monotonic() < deadline:
        bench.send(call(3, "ok"))
        reply = bench.wait_for(3)
        if "result" in reply:
            break
        time.sleep(0.05)
    assert "result" in reply
    bench.finish()


@pytest.mark.req("PK-MCP-040")
def test_cancellation_stops_a_request_and_gives_it_no_answer() -> None:
    bench = Bench(limit=4)
    bench.initialize()
    bench.send(call(1, "wait-a"))
    bench.running("wait-a")
    bench.send(
        {
            "jsonrpc": "2.0",
            "method": "notifications/cancelled",
            "params": {"requestId": 1},
        }
    )
    deadline = time.monotonic() + 10
    while bench.tokens["wait-a"].requested() is None:
        assert time.monotonic() < deadline
        time.sleep(0.01)
    bench.gate("wait-a").set()
    bench.send(call(2, "ok"))
    assert bench.read()["id"] == 2  # nothing came for id 1
    bench.finish()


@pytest.mark.req("PK-MCP-066", "PK-MCP-085")
def test_lifecycle_and_duplicate_identifiers() -> None:
    bench = Bench(limit=4)
    bench.send({"jsonrpc": "2.0", "id": 1, "method": "ping"})
    assert bench.wait_for(1)["result"] == {}
    bench.send({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
    early = bench.wait_for(2)
    assert error_of(early) == (-32600, "mcp-context-serving.invalid-argument")
    bench.initialize()
    bench.send(
        {
            "jsonrpc": "2.0",
            "id": 3,
            "method": "initialize",
            "params": INITIALIZE,
        }
    )
    assert error_of(bench.wait_for(3))[0] == -32600
    bench.send(call(4, "wait-a"))
    bench.running("wait-a")
    bench.send(call(4, "wait-b"))
    again = bench.wait_for(4)
    assert error_of(again)[0] == -32600
    assert again["error"]["data"]["evidence"] == {"argument": "id"}
    bench.gate("wait-a").set()
    assert "result" in bench.wait_for(4)
    bench.send({"jsonrpc": "2.0", "id": 5, "method": "sampling/create"})
    assert bench.wait_for(5)["error"]["code"] == -32601
    bench.finish()


@pytest.mark.req("PK-MCP-040", "PK-MCP-081", "PK-MCP-071")
def test_the_end_of_input_waits_for_the_answers() -> None:
    bench = Bench(limit=4)
    bench.initialize()
    bench.send(call(1, "wait-a"))
    bench.send(call(2, "wait-b"))
    bench.running("wait-a")
    bench.running("wait-b")
    bench._input.close()
    time.sleep(0.2)
    assert bench.thread.is_alive()
    bench.gate("wait-a").set()
    bench.gate("wait-b").set()
    answered = {bench.read()["id"], bench.read()["id"]}
    assert answered == {1, 2}
    assert bench.read() is None
    bench.thread.join(10)
    assert bench.code == [0]


@pytest.mark.req("PK-MCP-040", "PK-MCP-081", "PK-SEC-004")
def test_a_request_over_the_size_is_rejected_and_the_server_goes_on() -> None:
    bench = Bench(limit=4, max_bytes=4096)
    bench.initialize()
    bench.send(
        b'{"jsonrpc":"2.0","id":1,"method":"ping","params":{"x":"%s"}}'
        % (b"x" * 5000)
    )
    reply = bench.read()
    assert error_of(reply) == (-32600, "mcp-context-serving.request-too-large")
    assert reply["id"] is None
    bench.send(b"{not json")
    assert error_of(bench.read())[0] == -32700
    bench.send({"jsonrpc": "2.0", "id": 2, "method": "ping"})
    assert bench.wait_for(2)["result"] == {}
    bench.finish()


@pytest.mark.req("PK-MCP-066")
def test_a_first_request_of_the_2026_era_does_not_open_that_era() -> None:
    bench = Bench(limit=4)
    key = "io.modelcontextprotocol/protocolVersion"
    bench.send(
        {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/list",
            "params": {"_meta": {key: "2026-07-28"}},
        }
    )
    early = bench.wait_for(1)
    assert error_of(early) == (-32600, "mcp-context-serving.invalid-argument")
    bench.initialize()
    bench.send({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
    assert "tools" in bench.wait_for(2)["result"]
    bench.send({"jsonrpc": "2.0", "id": 3, "method": "server/discover"})
    assert bench.wait_for(3)["error"]["code"] == -32601
    bench.finish()


@pytest.mark.req("PK-MCP-043")
def test_a_signal_ends_the_server_and_nothing_more_is_written() -> None:
    bench = Bench(limit=4)
    bench.initialize()
    assert bench.disarmed.is_set()
    bench.send(call(1, "wait-a"))
    bench.running("wait-a")
    bench.signal.append(15)
    bench.thread.join(10)
    assert not bench.thread.is_alive()
    assert bench.code == [0] and bench.server.interrupted
    bench.gate("wait-a").set()
    assert bench.read() is None  # no answer, no error line
    bench._input.close()  # the reader thread ends with its input
