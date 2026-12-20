"""RFC 8785 JSON canonicalization (JCS).

Supports str, int, float, bool, None, list, tuple, and dict with string
keys. Numbers are written in the ECMAScript form RFC 8785 requires;
NaN and the infinities have no JSON form and are rejected.
"""

from __future__ import annotations

import json
import math
from typing import Any

_EXACT = 2**53


def canonical_bytes(value: Any) -> bytes:
    """Return the RFC 8785 serialization of ``value`` as UTF-8."""
    return _encode(value).encode("utf-8")


def number(value: float) -> str:
    """ECMAScript ``Number::toString`` of an IEEE 754 double."""
    if math.isnan(value) or math.isinf(value):
        raise ValueError("JCS has no form for NaN or infinity")
    if value == 0:
        return "0"
    sign = "-" if value < 0 else ""
    mantissa, _, exponent = repr(abs(value)).partition("e")
    whole, _, fraction = mantissa.partition(".")
    point = len(whole) + (int(exponent) if exponent else 0)
    digits = whole + fraction
    stripped = digits.lstrip("0")
    point -= len(digits) - len(stripped)
    digits = stripped.rstrip("0")
    count = len(digits)
    if count <= point <= 21:
        return sign + digits + "0" * (point - count)
    if 0 < point <= 21:
        return sign + digits[:point] + "." + digits[point:]
    if -6 < point <= 0:
        return sign + "0." + "0" * -point + digits
    power = point - 1
    tail = "." + digits[1:] if count > 1 else ""
    mark = "+" if power >= 0 else "-"
    return f"{sign}{digits[0]}{tail}e{mark}{abs(power)}"


def _encode(value: Any) -> str:
    if value is None:
        return "null"
    if value is True:
        return "true"
    if value is False:
        return "false"
    if isinstance(value, int):
        if -_EXACT <= value <= _EXACT:
            return str(value)
        try:
            return number(float(value))
        except OverflowError:
            raise ValueError("JCS number out of range") from None
    if isinstance(value, float):
        return number(value)
    if isinstance(value, str):
        return json.dumps(value, ensure_ascii=False)
    if isinstance(value, list | tuple):
        return "[" + ",".join(_encode(item) for item in value) + "]"
    if isinstance(value, dict):
        if not all(isinstance(key, str) for key in value):
            raise TypeError("JCS object keys must be strings")
        keys = sorted(value, key=lambda key: key.encode("utf-16-be"))
        members = (_encode(key) + ":" + _encode(value[key]) for key in keys)
        return "{" + ",".join(members) + "}"
    raise TypeError(f"JCS does not support {type(value).__name__}")
