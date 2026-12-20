"""RFC 8785 numbers in the canonical writer (baseline N-20)."""

from __future__ import annotations

import struct

import pytest

from processkit.core.kernel import jcs

# RFC 8785 appendix B: IEEE 754 bits -> expected serialization.
VECTORS = {
    "0000000000000000": "0",
    "8000000000000000": "0",
    "0000000000000001": "5e-324",
    "8000000000000001": "-5e-324",
    "7fefffffffffffff": "1.7976931348623157e+308",
    "ffefffffffffffff": "-1.7976931348623157e+308",
    "4340000000000000": "9007199254740992",
    "c340000000000000": "-9007199254740992",
    "4430000000000000": "295147905179352830000",
    "44b52d02c7e14af5": "9.999999999999997e+22",
    "44b52d02c7e14af6": "1e+23",
    "44b52d02c7e14af7": "1.0000000000000001e+23",
    "444b1ae4d6e2ef4e": "999999999999999700000",
    "444b1ae4d6e2ef4f": "999999999999999900000",
    "444b1ae4d6e2ef50": "1e+21",
    "3eb0c6f7a0b5ed8c": "9.999999999999997e-7",
    "3eb0c6f7a0b5ed8d": "0.000001",
    "41b3de4355555553": "333333333.3333332",
    "41b3de4355555554": "333333333.33333325",
    "41b3de4355555555": "333333333.3333333",
    "41b3de4355555556": "333333333.3333334",
    "41b3de4355555557": "333333333.33333343",
    "becbf647612f3696": "-0.0000033333333333333333",
    "43143ff3c1cb0959": "1424953923781206.2",
}


@pytest.mark.parametrize("bits", sorted(VECTORS))
def test_rfc_8785_appendix_b(bits: str) -> None:
    value = struct.unpack(">d", bytes.fromhex(bits))[0]
    assert jcs.canonical_bytes(value).decode() == VECTORS[bits]


def test_integers_floats_and_the_limits_of_exactness() -> None:
    assert jcs.canonical_bytes([1.0, 1.5, -0.0, 100]) == b"[1,1.5,0,100]"
    assert jcs.canonical_bytes(2**53) == b"9007199254740992"
    # Beyond 2^53 a JSON number is an IEEE double (RFC 8785, 3.2.2.3).
    assert jcs.canonical_bytes(2**53 + 1) == b"9007199254740992"
    assert jcs.canonical_bytes(10**21) == b"1e+21"
    assert jcs.canonical_bytes(-(10**21)) == b"-1e+21"


@pytest.mark.parametrize("bad", [float("nan"), float("inf"), -float("inf")])
def test_nan_and_infinity_are_rejected(bad: float) -> None:
    with pytest.raises(ValueError):
        jcs.canonical_bytes({"x": bad})
    with pytest.raises(ValueError):
        jcs.canonical_bytes(10**400)
