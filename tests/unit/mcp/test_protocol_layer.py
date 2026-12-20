"""Framing, JSON-RPC, lifecycle, and result rendering (WP3-09)."""

from __future__ import annotations

import io
import json

import pytest

from fakes.context import services
from processkit.core.kernel import jcs
from processkit.core.kernel.limits import Limits
from processkit.core.kernel.result import OperationResult
from processkit.mcp import jsonrpc, results
from processkit.mcp.framing import OVERSIZE, LineReader, LineWriter
from processkit.mcp.jsonrpc import Rejection
from processkit.mcp.manifest import Manifest
from processkit.mcp.protocol import Protocol

S = services()
B = "https://schemas.projectious.work/processkit/v1/mcp-context-serving/"
RPC_ERROR = S.schemas.validator(B + "rpc-error.schema.json")
TOOL_RESULT = S.schemas.validator(B + "tool-result.schema.json")
LIMITS = Limits(1048576, 64, 10000, 262144)
CONTRACT = "mcp.processkit.projectious.work/v1"


def line(**members) -> bytes:
    return json.dumps({"jsonrpc": "2.0", **members}).encode()


def protocol(max_bytes: int = 2097152, **methods) -> Protocol:
    return Protocol(
        release=S.release,
        manifest=Manifest(S.data),
        catalog=S.catalog,
        limits=LIMITS,
        max_request_bytes=max_bytes,
        methods=methods,
        instructions=lambda call: "# processkit briefing\n",
    )


def answer(made: Protocol, raw: bytes) -> dict | None:
    received = made.receive(raw)
    if received is None:
        return None
    if isinstance(received, bytes):
        return json.loads(received)
    return json.loads(made.execute(received, None))


def started(**methods) -> Protocol:
    made = protocol(**methods)
    assert "result" in answer(made, line(id=0, method="initialize", params={}))
    return made


# -- framing ----------------------------------------------------------


class Lazy(io.RawIOBase):
    """A stream of ``size`` bytes without a line end, then a line."""

    def __init__(self, size: int, tail: bytes) -> None:
        self.left = size
        self.tail = tail
        self.largest = 0

    def readable(self) -> bool:
        return True

    def readinto(self, buffer) -> int:
        count = len(buffer)
        self.largest = max(self.largest, count)
        if self.left:
            count = min(count, self.left)
            buffer[:count] = b"x" * count
            self.left -= count
            return count
        data, self.tail = self.tail[:count], self.tail[count:]
        buffer[: len(data)] = data
        return len(data)


@pytest.mark.req("PK-MCP-040", "PK-SEC-021", "PK-SEC-004")
def test_framing_limits_and_resynchronizes() -> None:
    limit = 32
    exact = b"x" * limit
    stream = io.BytesIO(
        exact + b"\n" + exact + b"y\n" + b"\n  \n" + b"next\r\n" + b"tail"
    )
    assert list(LineReader(stream, limit)) == [
        exact,
        OVERSIZE,
        b"next",
        b"tail",
    ]
    assert list(LineReader(io.BytesIO(b""), limit)) == []
    huge = Lazy(100 * 1024 * 1024, b"\n" + b'{"ok":1}\n')
    reader = LineReader(io.BufferedReader(huge, buffer_size=4096), limit)
    assert list(reader) == [OVERSIZE, b'{"ok":1}']
    assert huge.largest <= 65536
    out = io.BytesIO()
    writer = LineWriter(out)
    writer.write(b'{"a":1}')
    writer.write(b'{"b":2}')
    assert out.getvalue() == b'{"a":1}\n{"b":2}\n'


# -- JSON-RPC ---------------------------------------------------------


def rejected(raw: bytes) -> Rejection:
    with pytest.raises(Rejection) as caught:
        jsonrpc.parse(raw, S.catalog, jsonrpc.guard(LIMITS, 2097152))
    return caught.value


@pytest.mark.req("PK-SEC-022", "PK-MCP-081", "PK-SEC-004")
def test_unparsable_and_invalid_messages() -> None:
    for raw in (b"{not json", b"\xff\xfe", b'{"a":1,"a":2}', b"[NaN]"):
        bad = rejected(raw)
        assert bad.code == -32700 and bad.id is None
        assert bad.diagnostic.code == "security.malformed-input"
    for raw in (
        b"[]",
        b"5",
        b'"text"',
        b'{"method":"ping","id":1}',
        line(id=1),
        line(id=1, method=5),
        line(id=None, method="ping"),
        line(id=1.5, method="ping"),
        line(id=True, method="ping"),
    ):
        bad = rejected(raw)
        assert bad.code == -32600, raw
        assert bad.diagnostic.code == "security.malformed-input"
    assert rejected(line(id=7)).id == 7
    deep = b"[" * 100 + b"]" * 100
    limit = rejected(line(id=1, method="ping", params=json.loads(deep)))
    assert limit.code == -32600 and limit.id is None
    assert limit.diagnostic.code == "security.limit-exceeded"
    assert limit.diagnostic.evidence["limit"] == "limits.nesting-depth"
    wide = line(id=1, method="ping", params=list(range(10001)))
    assert rejected(wide).diagnostic.evidence["limit"] == (
        "limits.collection-items"
    )
    parsed = jsonrpc.parse(
        line(id="a", method="tools/call", params={"x": "y" * 300000}),
        S.catalog,
        jsonrpc.guard(LIMITS, 2097152),
    )
    assert parsed.kind == "request" and parsed.id == "a"
    note = jsonrpc.parse(line(method="x"), S.catalog, LIMITS)
    assert note.kind == "notification" and note.id is None
    reply = jsonrpc.parse(line(id=1, result={}), S.catalog, LIMITS)
    assert reply.kind == "response"


@pytest.mark.req("PK-MCP-081", "PK-SEC-022", "PK-MCP-040")
def test_error_objects_are_bounded_and_echo_nothing() -> None:
    secret = "SECRET-" + "0123456789abcdef" * 4
    made = protocol(max_bytes=4096)
    big = line(id=1, method="tools/call", params={"x": secret * 200})
    too_large = json.loads(made.receive(big))
    RPC_ERROR.validate(too_large)
    assert too_large["id"] is None and too_large["error"]["code"] == -32600
    data = too_large["error"]["data"]
    assert data["code"] == "mcp-context-serving.request-too-large"
    assert data["evidence"] == {
        "limit": "mcp.max-request-bytes",
        "maximum": 4096,
    }
    assert json.loads(made.receive(OVERSIZE)) == too_large
    bad = json.loads(made.receive(b"{" + secret.encode()))
    RPC_ERROR.validate(bad)
    assert bad["error"]["code"] == -32700
    for response in (too_large, bad):
        text = json.dumps(response)
        assert len(text.encode()) <= 8192 and secret[:16] not in text
    fact = "f" * (1 << 20)
    long = S.catalog.make(
        "mcp-context-serving.invalid-argument",
        evidence={"argument": fact},
        argument=fact,
        reason=fact,
    )
    encoded = jsonrpc.encode(jsonrpc.error_response("i" * 9000, -32602, long))
    assert len(encoded) <= 8192
    RPC_ERROR.validate(json.loads(encoded))
    assert len(json.loads(encoded)["error"]["message"]) <= 200
    assert b"\n" not in jsonrpc.encode({"a": "x\ny "})


# -- lifecycle --------------------------------------------------------


@pytest.mark.req("PK-MCP-066")
@pytest.mark.parametrize(
    ("asked", "given"),
    [
        ("2025-06-18", "2025-06-18"),
        ("2025-11-25", "2025-11-25"),
        ("2024-11-05", "2025-11-25"),
        (None, "2025-11-25"),
    ],
)
def test_initialize_transcript(asked, given) -> None:
    made = protocol()
    params = {"capabilities": {}, "clientInfo": {"name": "t", "version": "0"}}
    if asked:
        params["protocolVersion"] = asked
    reply = answer(made, line(id=1, method="initialize", params=params))
    assert reply == {
        "jsonrpc": "2.0",
        "id": 1,
        "result": {
            "protocolVersion": given,
            "capabilities": {
                "tools": {"listChanged": False},
                "resources": {"listChanged": False, "subscribe": False},
                "prompts": {"listChanged": False},
            },
            "serverInfo": {
                "name": "processkit",
                "version": S.release["release"],
            },
            "instructions": "# processkit briefing\n",
        },
    }
    assert answer(made, line(method="notifications/initialized")) is None
    assert answer(made, line(id=2, method="ping")) == {
        "jsonrpc": "2.0",
        "id": 2,
        "result": {},
    }
    listed = answer(made, line(id="t", method="tools/list"))
    assert listed["id"] == "t"
    assert listed["result"] == json.loads(S.data.read("mcp-tools.json"))


@pytest.mark.req("PK-MCP-066", "PK-MCP-085")
def test_lifecycle_and_unknown_methods() -> None:
    made = protocol()
    assert answer(made, line(id=1, method="ping"))["result"] == {}
    early = answer(made, line(id=2, method="tools/list"))
    assert early["error"]["code"] == -32600 and early["id"] == 2
    assert early["error"]["data"]["code"] == (
        "mcp-context-serving.invalid-argument"
    )
    assert answer(made, line(method="notifications/unknown")) is None
    assert answer(made, line(id=9, result={})) is None
    assert "result" in answer(made, line(id=3, method="initialize"))
    again = answer(made, line(id=4, method="initialize", params={}))
    assert again["error"]["code"] == -32600
    unknown = answer(made, line(id=5, method="sampling/createMessage"))
    assert unknown["error"]["code"] == -32601
    assert unknown["error"]["data"]["evidence"] == {"argument": "method"}
    params = answer(made, line(id=6, method="resources/read", params=[1]))
    assert params["error"]["code"] == -32602
    tool = answer(made, line(id=7, method="tools/call", params=[1]))
    assert tool["error"]["code"] == -32602
    assert tool["error"]["data"]["code"] == "mcp-context-serving.unknown-tool"
    RPC_ERROR.validate(tool)
    RPC_ERROR.validate(early)


def test_defects_and_rejections_of_methods() -> None:
    def broken(params, call):
        raise RuntimeError("secret detail")

    def refused(params, call):
        raise made.unknown_tool("write_file")

    made = started(**{"resources/list": broken, "tools/call": refused})
    defect = answer(made, line(id=1, method="resources/list"))
    assert defect["error"]["code"] == -32603
    assert defect["error"]["data"]["code"] == "cli.internal-error"
    assert "secret detail" not in json.dumps(defect)
    tool = answer(made, line(id=2, method="tools/call", params={}))
    RPC_ERROR.validate(tool)
    assert tool["error"]["data"]["evidence"] == {"tool": "write_file"}
    odd = made.unknown_tool("x" * 500 + "\n").diagnostic
    assert odd.evidence == {"tool": "?"}
    assert answer(made, line(id=3, method="ping"))["result"] == {}


# -- tool results -----------------------------------------------------


@pytest.mark.req("PK-MCP-058")
def test_tool_result_rendering() -> None:
    error = S.catalog.make(
        "mcp-context-serving.item-not-found",
        kind="Standard",
        namespace="root",
        name="x",
    )
    warning = S.catalog.make(
        "mcp-context-serving.profiles-outside-pin",
        evidence={"profiles": ["documentation"]},
        profiles="documentation",
    )
    revision = {"commit": "a" * 40, "uncommitted": False}
    generation = "sha256:" + "0" * 64
    cases = [
        (OperationResult("get", diagnostics=(error,)), True),
        (
            OperationResult(
                "get context",
                data={"n": 1.5, "t": "é"},
                diagnostics=(warning,),
                revision=revision,
                generation=generation,
            ),
            False,
        ),
        (OperationResult("get", data={"a": []}, revision=revision), False),
    ]
    for result, failed in cases:
        made = results.tool_result(result, "get", CONTRACT)
        assert made["isError"] is failed
        assert set(made) == {"content", "structuredContent", "isError"}
        TOOL_RESULT.validate(made["structuredContent"])
        (item,) = made["content"]
        assert item["type"] == "text"
        assert item["text"].encode() == jcs.canonical_bytes(
            made["structuredContent"]
        )
        assert json.loads(item["text"]) == made["structuredContent"]
