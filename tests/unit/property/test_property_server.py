"""Property tests of the shared server's request-head reader and of the
JWT verifier (VER-044; PK-SEC-004, PK-SEC-020, PK-SEC-025)."""

from __future__ import annotations

import time

from hypothesis import given
from hypothesis import strategies as st

from processkit.adapters.jwt_pyjwt import MAX_TOKEN_CHARS, PyJwtVerifier
from processkit.core.ports import KeySet, TokenRejected
from processkit.server.http.responses import Response
from processkit.server.http11 import ConnectionState, RequestHead, _Session
from processkit.server.settings import ServerSettings
from processkit.server.tls import Closed


class Feed:
    """A connection that yields the given chunks, then closes."""

    def __init__(self, chunks: list[bytes]) -> None:
        self.chunks = list(chunks)

    def recv(self, deadline: float) -> bytes:
        if not self.chunks:
            raise Closed
        return self.chunks.pop(0)


class Handler:
    def transport_rejection(self, code: str) -> str:
        return "rejection"

    def malformed(self) -> str:
        return "malformed"

    def header_timeout(self) -> None:
        pass


def read_head(chunks: list[bytes], max_header: int = 512):
    settings = ServerSettings(max_header_bytes=max_header)
    session = _Session(
        Feed(chunks),
        Handler(),
        settings,
        lambda: False,
        ConnectionState(),
        time.monotonic,
    )
    return session.read_head(True, time.monotonic() + 5)


TOKENS = st.sampled_from(
    [
        b"GET",
        b"POST",
        b" ",
        b"/",
        b"/x",
        b"HTTP/1.1",
        b"\r\n",
        b"\n",
        b"\r",
        b"Host: a",
        b": ",
        b"Content-Length: ",
        b"5",
        b"-1",
        b"Transfer-Encoding: chunked",
        b"Transfer-Encoding: gzip",
        b"\x00",
        b"\t",
        b"\xff",
        b"a" * 40,
    ]
)
REQUESTS = st.lists(TOKENS, max_size=30).map(b"".join)


@given(st.one_of(REQUESTS, st.binary(max_size=300)), st.integers(1, 40))
def test_read_head_total_and_bounded(raw: bytes, cut: int) -> None:
    chunks = [raw[i : i + cut] for i in range(0, len(raw), cut)]
    result = read_head(chunks)
    assert result is None or isinstance(result, RequestHead | str | Response)
    if isinstance(result, RequestHead):
        assert result.method.isascii() and result.target.isascii()
        assert len(raw) >= len(result.method) + len(result.target)
        assert b"\r\n\r\n" in raw


@given(st.integers(513, 4000))
def test_oversize_head_is_rejected(size: int) -> None:
    raw = b"GET / HTTP/1.1\r\nX: " + b"a" * size + b"\r\n\r\n"
    assert read_head([raw]) in ("rejection", "malformed")


JWTISH = st.one_of(
    st.text(max_size=200),
    st.lists(
        st.text(alphabet="ABCabc0123-_=", max_size=40), min_size=3, max_size=3
    ).map(".".join),
)
KEYS = KeySet(
    (
        {"kty": "RSA", "kid": "k", "n": "AQAB", "e": "AQAB"},
        {"kty": "EC", "crv": "P-256", "x": "AA", "y": "AA"},
    )
)


@given(JWTISH)
def test_verify_only_rejects(token: str) -> None:
    try:
        PyJwtVerifier().verify(token, KEYS)
    except TokenRejected as error:
        assert error.reason
    else:
        raise AssertionError("an unsigned random token verified")


@given(st.integers(MAX_TOKEN_CHARS + 1, MAX_TOKEN_CHARS + 50))
def test_verify_rejects_oversize_token(size: int) -> None:
    token = "a" * (size - 2) + ".."
    try:
        PyJwtVerifier().verify(token, KEYS)
    except TokenRejected:
        return
    raise AssertionError("oversize token accepted")


def _b64(value: object) -> str:
    import base64
    import json

    raw = json.dumps(value).encode()
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")


HEADERS = st.fixed_dictionaries(
    {"alg": st.sampled_from(["none", "HS256", "RS256", "ES256", "PS512", 5])},
    optional={
        "kid": st.one_of(st.just("k"), st.text(max_size=5), st.integers()),
        "crit": st.lists(st.text(max_size=4), max_size=2),
        "jwk": st.just({"kty": "RSA"}),
    },
)


@given(HEADERS, st.dictionaries(st.text(max_size=5), st.integers(), max_size=3))
def test_verify_forged_headers_are_rejected(header: dict, claims: dict) -> None:
    token = f"{_b64(header)}.{_b64(claims)}.AAAA"
    try:
        PyJwtVerifier().verify(token, KEYS)
    except TokenRejected:
        return
    raise AssertionError("a forged token verified")
