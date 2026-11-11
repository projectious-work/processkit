"""RFC 8785 JSON canonicalization for the value types processkit hashes.

Supports str, int, bool, None, list, tuple, and dict with string keys.
Floats are rejected: no hashed value of this release contains one.
"""

from __future__ import annotations

import json
from typing import Any


def canonical_bytes(value: Any) -> bytes:
    """Return the RFC 8785 serialization of ``value`` as UTF-8."""
    return _encode(value).encode("utf-8")


def _encode(value: Any) -> str:
    if value is None:
        return "null"
    if value is True:
        return "true"
    if value is False:
        return "false"
    if isinstance(value, int):
        return str(value)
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
