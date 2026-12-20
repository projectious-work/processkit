"""A small YAML 1.2 emitter whose parsed value equals the JSON value.

Block collections with JSON-quoted keys and strings; every scalar is a
JSON scalar, which YAML 1.2 reads with the same value.
"""

from __future__ import annotations

import json
from typing import Any


def _scalar(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False)


def _lines(value: Any, indent: int) -> list[str]:
    pad = " " * indent
    if isinstance(value, dict) and value:
        out: list[str] = []
        for key in sorted(value):
            item = value[key]
            head = f"{pad}{_scalar(str(key))}:"
            if isinstance(item, dict | list) and item:
                out.append(head)
                out += _lines(item, indent + 2)
            else:
                out.append(f"{head} {_inline(item)}")
        return out
    if isinstance(value, list) and value:
        out = []
        for item in value:
            if isinstance(item, dict | list) and item:
                block = _lines(item, indent + 2)
                out.append(f"{pad}- {block[0][indent + 2 :]}")
                out += block[1:]
            else:
                out.append(f"{pad}- {_inline(item)}")
        return out
    return [pad + _inline(value)]


def _inline(value: Any) -> str:
    if isinstance(value, dict):
        return "{}"
    if isinstance(value, list):
        return "[]"
    return _scalar(value)


def to_yaml(value: Any) -> str:
    """Serialize a JSON value as one YAML document."""
    return "\n".join(_lines(value, 0)) + "\n"
