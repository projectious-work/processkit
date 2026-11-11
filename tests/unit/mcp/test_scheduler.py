"""Concurrency, timeout, and cancellation (WP3-11)."""

from __future__ import annotations

import inspect
import io
import json
import threading
import time

import pytest

from fakes import FakeTimer, repos
from fakes.context import Serving, services
from processkit.cli import table
from processkit.mcp import jsonrpc, serve
from processkit.mcp.endpoint import McpEndpoint
from processkit.mcp.jsonrpc import Message
from processkit.mcp.scheduler import Scheduler
from processkit.mcp.stdio import StdioServer

S = services()
B = "https://schemas.projectious.work/processkit/v1/mcp-context-serving/"
RPC_ERROR = S.schemas.validator(B + "rpc-error.schema.json")


class Bench:
    """A scheduler whose requests block until the test releases them."""

    def __init__(self, limit: int = 2, timeout: int = 30) -> None:
        self.timer = FakeTimer()
        self.gates: dict[object, threading.Event] = {}
        self.tokens: dict[object, object] = {}
        self.started = threading.Semaphore(0)
        self.written: list[dict] = []
        self.lock = threading.Lock()
        self.scheduler = Scheduler(
            execute=self.execute,
            write=self.write,
            error=lambda i, code, made: jsonrpc.encode(
                jsonrpc.error_response(i, code, made)
            ),
            make=S.catalog.make,
            timer=self.timer,
            max_concurrent=limit,
            timeout_seconds=timeout,
        )

    def execute(self, message: Message, token) -> bytes:
        self.tokens[message.id] = token
        gate = self.gates.setdefault(message.id, threading.Event())
        self.started.release()
        assert gate.wait(10)
        return jsonrpc.encode(
            jsonrpc.result_response(message.id, {"data": f"for-{message.id}"})
        )

    def write(self, raw: bytes) -> None:
        with self.lock:
            self.written.append(json.loads(raw))

    def submit(self, identifier, wait: bool = True) -> None:
        self.gates.setdefault(identifier, threading.Event())
        self.scheduler.submit(Message("request", "tools/call", {}, identifier))
        if wait:
            assert self.started.acquire(timeout=10)

    def release(self, identifier) -> None:
        self.gates[identifier].set()

    def settle(self, count: int) -> list[dict]:
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            with self.lock:
                if len(self.written) >= count:
                    return list(self.written)
            time.sleep(0.005)
        raise AssertionError(self.written)

    def idle(self) -> None:
        assert self.scheduler.wait(10)


def error_of(reply: dict) -> tuple[int, str]:
    RPC_ERROR.validate(reply)
    assert len(json.dumps(reply).encode()) <= 8192
    return reply["error"]["code"], reply["error"]["data"]["code"]


@pytest.mark.req("PK-MCP-040", "PK-MCP-081", "PK-SEC-020")
def test_a_request_over_the_limit_is_rejected_at_once() -> None:
    bench = Bench(limit=2)
    bench.submit(1)
    bench.submit(2)
    bench.submit(3, wait=False)
    (rejected,) = bench.settle(1)
    assert rejected["id"] == 3
    assert error_of(rejected) == (
        -32000,
        "mcp-context-serving.concurrency-limit",
    )
    assert rejected["error"]["data"]["evidence"] == {
        "limit": "mcp.max-concurrent-requests",
        "maximum": 2,
    }
    assert rejected["error"]["data"]["nextAction"] == "rerun"
    bench.release(1)
    assert bench.settle(2)[1] == {
        "jsonrpc": "2.0",
        "id": 1,
        "result": {"data": "for-1"},
    }
    bench.idle() if bench.scheduler.running == 0 else None
    bench.submit(3)
    bench.release(3)
    bench.release(2)
    replies = bench.settle(4)
    bench.idle()
    assert sorted(str(r["id"]) for r in replies) == ["1", "2", "3", "3"]
    assert bench.scheduler.running == 0


@pytest.mark.req("PK-MCP-040", "PK-MCP-081")
def test_timeout_cancels_and_drops_the_late_result() -> None:
    bench = Bench(limit=1, timeout=30)
    bench.submit("slow")
    bench.timer.now = 29.9
    bench.scheduler.tick()
    assert bench.written == []
    bench.timer.now = 30.0
    bench.scheduler.tick()
    bench.scheduler.tick()
    (late,) = bench.settle(1)
    assert late["id"] == "slow"
    assert error_of(late) == (-32001, "mcp-context-serving.request-timeout")
    assert late["error"]["data"]["evidence"] == {
        "limit": "mcp.request-timeout-seconds",
        "maximum": 30,
    }
    assert bench.tokens["slow"].requested() is not None
    # The abandoned work still counts against the limit.
    bench.submit("next", wait=False)
    assert error_of(bench.settle(2)[1])[0] == -32000
    bench.release("slow")
    bench.idle()
    assert len(bench.written) == 2
    bench.submit("next")
    bench.release("next")
    assert bench.settle(3)[2]["result"] == {"data": "for-next"}


@pytest.mark.req("PK-MCP-040")
def test_cancellation_and_one_response_per_id() -> None:
    bench = Bench(limit=4)
    bench.submit(1)
    bench.submit("1")
    bench.submit(1, wait=False)
    (duplicate,) = bench.settle(1)
    assert duplicate["id"] == 1 and duplicate["error"]["code"] == -32600
    assert duplicate["error"]["data"]["evidence"] == {"argument": "id"}
    bench.scheduler.cancel(1)
    bench.scheduler.cancel("unknown")
    bench.scheduler.cancel(None)
    assert bench.tokens[1].requested() is not None
    assert bench.tokens["1"].requested() is None
    bench.release(1)
    bench.release("1")
    replies = bench.settle(2)
    bench.idle()
    assert replies[1] == {
        "jsonrpc": "2.0",
        "id": "1",
        "result": {"data": "for-1"},
    }
    assert len(bench.written) == 2
    bench.timer.now = 1000
    bench.scheduler.tick()
    assert len(bench.written) == 2


@pytest.mark.req("PK-MCP-041")
def test_interleaved_requests_never_see_each_others_data() -> None:
    bench = Bench(limit=16)
    for index in range(12):
        bench.submit(index)
    for index in reversed(range(12)):
        bench.release(index)
    replies = bench.settle(12)
    bench.idle()
    assert {r["id"]: r["result"]["data"] for r in replies} == {
        index: f"for-{index}" for index in range(12)
    }
    served = Serving(repos.governed(), hidden=())
    endpoint = McpEndpoint(
        session=served.session,
        release=S.release,
        data=S.data,
        catalog=served.base.catalog,
        limits=served.base.settings.limits,
        max_request_bytes=2097152,
        lifecycle=False,
    )
    out: dict[int, dict] = {}

    def work(index: int) -> None:
        name = "always-on" if index % 2 else f"missing-{index}"
        line = json.dumps(
            {
                "jsonrpc": "2.0",
                "id": index,
                "method": "tools/call",
                "params": {
                    "name": "get",
                    "arguments": {"kind": "Standard", "name": name},
                },
            }
        ).encode()
        out[index] = json.loads(endpoint.handle(line, served.principal))

    threads = [threading.Thread(target=work, args=(i,)) for i in range(16)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(20)
    for index, reply in out.items():
        document = reply["result"]["structuredContent"]
        text = json.dumps(document)
        if index % 2:
            assert document["diagnostics"] == [] and "missing-" not in text
        else:
            (only,) = document["diagnostics"]
            assert f"missing-{index}" in only["message"]
            assert text.count("missing-") == 1
    assert len(out) == 16


@pytest.mark.req("PK-MCP-071", "PK-SEC-017", "PK-SEC-019", "PK-SEC-020")
def test_limits_come_from_operator_configuration_only() -> None:
    served = Serving(repos.governed())
    assert serve.limit(served.base, serve.REQUEST_BYTES) == 2097152
    assert serve.limit(served.base, serve.CONCURRENT) == 64
    assert serve.limit(served.base, serve.TIMEOUT) == 30
    tuned = Serving(
        repos.governed(),
        operator={
            "mcp.max-request-bytes": 4096,
            "mcp.max-concurrent-requests": 2,
            "mcp.request-timeout-seconds": 1,
        },
    )
    assert serve.limit(tuned.base, serve.REQUEST_BYTES) == 4096
    assert serve.limit(tuned.base, serve.CONCURRENT) == 2
    assert serve.limit(tuned.base, serve.TIMEOUT) == 1
    command = table.BY_PATH["mcp serve"]
    assert set(command.options) == {"stdio", "http", "listen", "profile"}
    assert table.ENVIRONMENT == (
        "PROCESSKIT_ROOT",
        "PROCESSKIT_CONFIG",
        "PROCESSKIT_LOG_LEVEL",
    )
    source = inspect.getsource(serve)
    assert "os.environ" not in source and "getenv" not in source
    # No value disables a bound.
    bench = Bench(limit=0, timeout=0)
    bench.submit(1)
    bench.release(1)
    assert bench.settle(1)[0]["result"]


def stdio(served: Serving, lines: list[bytes], **limits) -> list[dict]:
    endpoint = McpEndpoint(
        session=served.session,
        release=S.release,
        data=S.data,
        catalog=served.base.catalog,
        limits=served.base.settings.limits,
        max_request_bytes=limits.get("max_request_bytes", 2097152),
    )
    out = io.BytesIO()
    server = StdioServer(
        endpoint,
        io.BytesIO(b"".join(line + b"\n" for line in lines)),
        out,
        served.principal,
        timer=FakeTimer(),
        max_request_bytes=limits.get("max_request_bytes", 2097152),
        max_concurrent=limits.get("max_concurrent", 64),
        timeout_seconds=30,
    )
    assert server.run() == 0
    return [json.loads(line) for line in out.getvalue().splitlines()]


@pytest.mark.req("PK-MCP-040", "PK-MCP-081", "PK-SEC-022")
def test_the_server_answers_after_every_rejection() -> None:
    served = Serving(repos.governed())
    ping = b'{"jsonrpc":"2.0","id":%d,"method":"ping"}'
    lines = [
        b'{"jsonrpc":"2.0","id":0,"method":"initialize","params":{}}',
        b'{"jsonrpc":"2.0","method":"notifications/initialized"}',
        b"x" * 5000,
        ping % 1,
        b"{not json",
        ping % 2,
        b'{"jsonrpc":"2.0","id":3,"method":"tools/call","params":'
        b'{"name":"nope"}}',
        ping % 4,
        b'{"jsonrpc":"2.0","method":"notifications/cancelled","params":'
        b'{"requestId":77}}',
        b'{"jsonrpc":"2.0","method":"notifications/cancelled"}',
        b"[]",
        ping % 5,
    ]
    replies = stdio(served, lines, max_request_bytes=4096)
    by_id: dict = {}
    for reply in replies:
        by_id.setdefault(reply["id"], []).append(reply)
    assert sorted(k for k in by_id if k is not None) == [0, 1, 2, 3, 4, 5]
    assert all(by_id[n][0]["result"] == {} for n in (1, 2, 4, 5))
    refused = [error_of(reply) for reply in by_id[None]]
    assert sorted(refused) == [
        (-32700, "security.malformed-input"),
        (-32600, "mcp-context-serving.request-too-large"),
        (-32600, "security.malformed-input"),
    ]
    assert error_of(by_id[3][0]) == (
        -32602,
        "mcp-context-serving.unknown-tool",
    )
    assert "xxxxxxxxxxxxxxxx" not in json.dumps(replies)
