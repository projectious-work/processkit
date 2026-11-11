"""Bounded JSON reader and the canonical writer (PK-STORE-049)."""

from __future__ import annotations

import json
import re
from typing import Any

from processkit.core.kernel.limits import Limits
from processkit.core.text.encoding import TextError, limit_error, line_column

_TOKEN = re.compile(r'"(?:[^"\\]++|\\.)*+"|[{}\[\],]', re.DOTALL)


def dumps(value: Any) -> str:
    """Deterministic serialization of repository-storage@v1."""
    return (
        json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    )


def _scan(text: str, limits: Limits) -> None:
    """Enforce depth, collection, and string limits before parsing."""
    counts: list[int] = []
    for match in _TOKEN.finditer(text):
        token = match.group()
        first = token[0]
        if first == '"':
            if len(token) - 2 > limits.string_bytes // 4 and (
                len(token[1:-1].encode("utf-8")) > limits.string_bytes
            ):
                line, column = line_column(text, match.start())
                raise limit_error(
                    "limits.string-bytes",
                    limits.string_bytes,
                    line=line,
                    column=column,
                )
        elif first in "{[":
            counts.append(1)
            if len(counts) > limits.nesting_depth:
                line, column = line_column(text, match.start())
                raise limit_error(
                    "limits.nesting-depth",
                    limits.nesting_depth,
                    line=line,
                    column=column,
                )
        elif first in "}]":
            if counts:
                counts.pop()
        elif counts:
            counts[-1] += 1
            if counts[-1] > limits.collection_items:
                line, column = line_column(text, match.start())
                raise limit_error(
                    "limits.collection-items",
                    limits.collection_items,
                    line=line,
                    column=column,
                )


def _pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for key, value in pairs:
        if key in out:
            raise TextError("storage.duplicate-key")
        out[key] = value
    return out


def _constant(name: str) -> Any:
    raise TextError("security.malformed-input", evidence={"format": "json"})


def parse_json(text: str, limits: Limits) -> Any:
    """Parse JSON under the parser limits; reject duplicate keys."""
    _scan(text, limits)
    try:
        return json.loads(
            text, object_pairs_hook=_pairs, parse_constant=_constant
        )
    except json.JSONDecodeError as error:
        raise TextError(
            "security.malformed-input",
            evidence={
                "format": "json",
                "line": error.lineno,
                "column": error.colno,
            },
            format="JSON",
        ) from None
    except RecursionError:
        raise limit_error(
            "limits.nesting-depth", limits.nesting_depth
        ) from None
