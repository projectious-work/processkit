"""Bounded JSON reader and the canonical writer (PK-STORE-049)."""

from __future__ import annotations

import json
import re
from typing import Any

from processkit.core.kernel.limits import Limits
from processkit.core.text.encoding import TextError, limit_error, line_column

_TOKEN = re.compile(
    r'"(?:[^"\\]++|\\.)*+"|[{}\[\],]|-?[0-9][0-9.eE+-]*+|NaN|-?Infinity',
    re.DOTALL,
)
_MAX_INTEGER_DIGITS = 4000


def dumps(value: Any) -> str:
    """Deterministic serialization of repository-storage@v1."""
    text = json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True)
    return text + "\n"


def _malformed(text: str | None = None, index: int = 0) -> TextError:
    evidence: dict[str, Any] = {"format": "json"}
    if text is not None:
        evidence["line"], evidence["column"] = line_column(text, index)
    return TextError(
        "security.malformed-input", evidence=evidence, format="JSON"
    )


def _check_number(text: str, index: int, token: str) -> None:
    """Reject numbers that JSON allows and processkit cannot keep.

    Non-finite literals, integers longer than the conversion bound, and
    numbers outside the IEEE 754 double range (PK-SEC-004, PK-STORE-049).
    """
    if token[-1] in "Ny":
        raise _malformed(text, index)
    if not any(char in token for char in ".eE"):
        if len(token) > _MAX_INTEGER_DIGITS:
            raise _malformed(text, index)
        return
    try:
        value = float(token)
    except (ValueError, OverflowError):
        return
    if value in (float("inf"), float("-inf")):
        raise _malformed(text, index)


def _scan(text: str, limits: Limits) -> None:
    """Enforce depth, collection, string, and number rules before parsing."""
    counts: list[int] = []

    def over(key: str, maximum: int, index: int) -> TextError:
        line, column = line_column(text, index)
        return limit_error(key, maximum, line=line, column=column)

    for match in _TOKEN.finditer(text):
        token = match.group()
        first = token[0]
        if first == '"':
            if len(token) - 2 > limits.string_bytes // 4 and (
                len(token[1:-1].encode("utf-8", "surrogatepass"))
                > limits.string_bytes
            ):
                raise over(
                    "limits.string-bytes", limits.string_bytes, match.start()
                )
        elif first in "{[":
            counts.append(1)
            if len(counts) > limits.nesting_depth:
                raise over(
                    "limits.nesting-depth", limits.nesting_depth, match.start()
                )
        elif first in "}]":
            if counts:
                counts.pop()
        elif first == ",":
            if counts:
                counts[-1] += 1
                if counts[-1] > limits.collection_items:
                    raise over(
                        "limits.collection-items",
                        limits.collection_items,
                        match.start(),
                    )
        else:
            _check_number(text, match.start(), token)


def _pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for key, value in pairs:
        if key in out:
            raise TextError("storage.duplicate-key")
        out[key] = value
    return out


def _constant(name: str) -> Any:
    raise _malformed()


def parse_json(text: str, limits: Limits) -> Any:
    """Parse JSON under the parser limits; reject duplicate keys.

    Every value that is returned can be written back: no non-finite
    number and no unpaired surrogate (PK-STORE-050).
    """
    _scan(text, limits)
    try:
        value = json.loads(
            text, object_pairs_hook=_pairs, parse_constant=_constant
        )
        if "\\u" in text:
            dumps(value).encode("utf-8")
        return value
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
    except (UnicodeEncodeError, ValueError):
        raise _malformed() from None
    except RecursionError:
        raise limit_error(
            "limits.nesting-depth", limits.nesting_depth
        ) from None
