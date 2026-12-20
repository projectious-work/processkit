"""Property tests of the stdio framing and the JSON-RPC decoder
(VER-044; PK-MCP-040, PK-SEC-021)."""

from __future__ import annotations

import io

from hypothesis import given
from hypothesis import strategies as st

from fakes.context import services
from processkit.core.kernel.limits import Limits
from processkit.mcp import jsonrpc
from processkit.mcp.framing import OVERSIZE, LineReader
from processkit.mcp.jsonrpc import Message, Rejection

S = services()
LIMITS = Limits(1048576, 64, 10000, 262144)
CODES = {
    jsonrpc.PARSE_ERROR,
    jsonrpc.INVALID_REQUEST,
}


@given(st.binary(max_size=400), st.integers(1, 64))
def test_line_reader_bounds_every_line(data: bytes, limit: int) -> None:
    stream = io.BytesIO(data)
    seen = list(LineReader(stream, limit))
    assert len(seen) <= data.count(b"\n") + 1
    for item in seen:
        if item is OVERSIZE:
            continue
        assert isinstance(item, bytes)
        assert len(item) <= limit
        assert item.strip()
        assert b"\n" not in item
    assert stream.read() == b""  # consumed to the end of input


@given(
    st.lists(
        st.binary(max_size=30).filter(
            lambda b: b"\n" not in b and b"\r" not in b
        ),
        max_size=8,
    )
)
def test_line_reader_round_trips_short_lines(lines: list[bytes]) -> None:
    data = b"".join(line + b"\n" for line in lines)
    assert list(LineReader(io.BytesIO(data), 64)) == [
        line for line in lines if line.strip()
    ]


@given(st.binary(max_size=300))
def test_jsonrpc_parse_total(raw: bytes) -> None:
    try:
        message = jsonrpc.parse(raw, S.catalog, LIMITS)
    except Rejection as error:
        assert error.code in CODES
        assert error.diagnostic.code
    else:
        assert isinstance(message, Message)
        assert message.kind in (
            jsonrpc.REQUEST,
            jsonrpc.NOTIFICATION,
            jsonrpc.RESPONSE,
        )
        if message.kind == jsonrpc.REQUEST:
            assert message.id is not None


JSON_ISH = st.recursive(
    st.none() | st.booleans() | st.integers() | st.text(max_size=8),
    lambda inner: (
        st.lists(inner, max_size=3)
        | st.dictionaries(
            st.sampled_from(
                ["jsonrpc", "id", "method", "params", "result", "error"]
            ),
            inner,
            max_size=5,
        )
    ),
    max_leaves=10,
)


@given(JSON_ISH)
def test_jsonrpc_parse_total_on_structured_values(value: object) -> None:
    import json

    raw = json.dumps(value).encode()
    try:
        jsonrpc.parse(raw, S.catalog, LIMITS)
    except Rejection:
        pass


@given(st.integers(1, 200))
def test_jsonrpc_depth_is_bounded(depth: int) -> None:
    raw = (
        b'{"jsonrpc":"2.0","method":"m","params":'
        + b"[" * depth
        + b"]" * depth
        + b"}"
    )
    try:
        jsonrpc.parse(raw, S.catalog, LIMITS)
    except Rejection as error:
        assert error.code in CODES or error.code == jsonrpc.INVALID_REQUEST
    else:
        assert depth <= LIMITS.nesting_depth
