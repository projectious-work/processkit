"""Property tests of the lock reader and the v0 reader (VER-044;
PK-INH-040, PK-STORE-049, PK-MIG)."""

from __future__ import annotations

import json

from hypothesis import given
from hypothesis import strategies as st

from fakes.context import LIMITS, services
from processkit.core.inheritance import lockfile
from processkit.core.inheritance.lockfile import LockError
from processkit.core.migration import v0reader
from processkit.core.migration.v0reader import Unreadable, V0File

SCHEMAS = services().schemas
COMMIT = "4b825dc642cb6eb9a060e54bf8d69288fbee4904"
DIGEST = "sha256:" + "0f" * 32

TEXT = st.text(
    alphabet=st.sampled_from(list("-:#[]{}\"' \n.0abx~")), max_size=150
)


@given(st.binary(max_size=300))
def test_lock_parse_total(data: bytes) -> None:
    try:
        lock = lockfile.parse(data, LIMITS, SCHEMAS)
    except LockError as error:
        assert error.code
    else:
        # A lock that is accepted serializes and reads back unchanged.
        again = lockfile.parse(lockfile.serialize(lock), LIMITS, SCHEMAS)
        assert again == lock


JSONISH = st.recursive(
    st.none() | st.booleans() | st.integers() | st.text(max_size=10),
    lambda inner: (
        st.lists(inner, max_size=3)
        | st.dictionaries(
            st.sampled_from(
                ["apiVersion", "kind", "upstreams", "name", "source", "ref"]
            ),
            inner,
            max_size=5,
        )
    ),
    max_leaves=12,
)


@given(JSONISH)
def test_lock_parse_total_on_structured_values(value: object) -> None:
    try:
        lockfile.parse(json.dumps(value).encode(), LIMITS, SCHEMAS)
    except LockError:
        pass


@given(st.binary(max_size=3000))
def test_lock_oversize_is_rejected(data: bytes) -> None:
    small = LIMITS.__class__(64, 64, 10000, 262144)
    try:
        lockfile.parse(data, small, SCHEMAS)
    except LockError as error:
        if len(data) > 64:
            assert error.code == "security.limit-exceeded"
    else:
        assert len(data) <= 64


@given(st.binary(max_size=300))
def test_v0_read_total_on_bytes(data: bytes) -> None:
    result = v0reader.read("x.md", data, LIMITS)
    assert result is None or isinstance(result, V0File | Unreadable)
    assert (result is None) == (not v0reader.is_candidate(data))


@given(TEXT)
def test_v0_read_total_on_candidates(text: str) -> None:
    result = v0reader.read("x.md", ("---\n" + text).encode(), LIMITS)
    assert isinstance(result, V0File | Unreadable)


@given(TEXT)
def test_v0_inexact_floats_total(text: str) -> None:
    assert isinstance(v0reader.inexact_floats(text), frozenset)
