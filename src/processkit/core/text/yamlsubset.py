"""The safe YAML 1.2 subset for front matter (PK-STORE-052)."""

from __future__ import annotations

import json
import re
from typing import Any

import yaml

from processkit.core.kernel.limits import Limits
from processkit.core.text.encoding import TextError, limit_error

_NULL = {"", "~", "null", "Null", "NULL"}
_TRUE = {"true", "True", "TRUE"}
_FALSE = {"false", "False", "FALSE"}
_INT = re.compile(r"[-+]?[0-9]+\Z")
_OCT = re.compile(r"0o[0-7]+\Z")
_HEX = re.compile(r"0x[0-9a-fA-F]+\Z")
_FLOAT = re.compile(r"[-+]?(\.[0-9]+|[0-9]+(\.[0-9]*)?)([eE][-+]?[0-9]+)?\Z")
_INF = re.compile(r"[-+]?\.(inf|Inf|INF)\Z")
_NAN = {".nan", ".NaN", ".NAN"}
_MARKER = re.compile(r"(\.\.\.|---)([ \t].*)?\Z")


def _unsafe(construct: str, mark: Any = None) -> TextError:
    evidence: dict[str, Any] = {"construct": construct}
    if mark is not None:
        evidence["line"] = mark.line + 1
        evidence["column"] = mark.column + 1
    return TextError(
        "storage.unsafe-yaml", evidence=evidence, construct=construct
    )


def _scalar(event: Any) -> Any:
    """Type a scalar by the YAML 1.2 core schema."""
    text = event.value
    if event.style is not None:
        return text
    if text in _NULL:
        return None
    if text in _TRUE:
        return True
    if text in _FALSE:
        return False
    if _INT.match(text):
        return int(text)
    if _OCT.match(text):
        return int(text[2:], 8)
    if _HEX.match(text):
        return int(text[2:], 16)
    if _FLOAT.match(text):
        return float(text)
    if _INF.match(text):
        return float("-inf") if text.startswith("-") else float("inf")
    if text in _NAN:
        return float("nan")
    return text


def _check_tokens(text: str) -> None:
    for token in yaml.scan(text, Loader=yaml.SafeLoader):
        if isinstance(token, yaml.DirectiveToken):
            raise _unsafe("directive", token.start_mark)
        if isinstance(token, yaml.KeyToken):
            index = token.start_mark.index
            after = text[index + 1 : index + 2]
            if text[index : index + 1] == "?" and after in (
                "",
                " ",
                "\n",
                "\t",
            ):
                raise _unsafe("explicit key", token.start_mark)


def parse_yaml(text: str, limits: Limits) -> Any:
    """Parse one YAML document of the safe subset."""
    for number, line in enumerate(text.split("\n"), 1):
        if _MARKER.match(line):
            raise TextError(
                "storage.unsafe-yaml",
                evidence={
                    "construct": "more than one document",
                    "line": number,
                },
                construct="more than one document",
            )
    try:
        _check_tokens(text)
        value = _build(text, limits)
        json.dumps(value, ensure_ascii=False, allow_nan=False).encode("utf-8")
        return value
    except (yaml.YAMLError, ValueError, UnicodeEncodeError) as error:
        evidence: dict[str, Any] = {"format": "yaml"}
        mark = getattr(error, "problem_mark", None)
        if mark is not None:
            evidence["line"] = mark.line + 1
            evidence["column"] = mark.column + 1
        raise TextError(
            "security.malformed-input", evidence=evidence, format="YAML"
        ) from None


def _build(text: str, limits: Limits) -> Any:
    root: list[Any] = []
    # Each frame: [container, pending key or _NO_KEY, is mapping].
    stack: list[list[Any]] = []
    documents = 0

    def add(value: Any, mark: Any, scalar_key: bool) -> None:
        if not stack:
            root.append(value)
            return
        frame = stack[-1]
        container = frame[0]
        if frame[2]:
            if frame[1] is _NO_KEY:
                if not scalar_key or not isinstance(value, str):
                    raise _unsafe("non-string key", mark)
                if value == "<<":
                    raise _unsafe("merge key", mark)
                frame[1] = value
                return
            if frame[1] in container:
                raise TextError(
                    "storage.duplicate-key", evidence={"line": mark.line + 1}
                )
            container[frame[1]] = value
            frame[1] = _NO_KEY
        else:
            container.append(value)
        if len(container) > limits.collection_items:
            raise limit_error(
                "limits.collection-items",
                limits.collection_items,
                line=mark.line + 1,
            )

    for event in yaml.parse(text, Loader=yaml.SafeLoader):
        mark = event.start_mark
        if isinstance(event, yaml.DocumentStartEvent):
            documents += 1
            if documents > 1:
                raise _unsafe("more than one document", mark)
            if event.version or event.tags:
                raise _unsafe("directive", mark)
            continue
        if isinstance(event, yaml.AliasEvent):
            raise _unsafe("alias", mark)
        if getattr(event, "anchor", None) is not None:
            raise _unsafe("anchor", mark)
        if getattr(event, "tag", None) is not None:
            raise _unsafe("tag", mark)
        if isinstance(event, yaml.ScalarEvent):
            is_key = bool(stack) and stack[-1][2] and stack[-1][1] is _NO_KEY
            value = event.value if is_key else _scalar(event)
            if isinstance(value, str):
                if len(value.encode("utf-8")) > limits.string_bytes:
                    raise limit_error(
                        "limits.string-bytes",
                        limits.string_bytes,
                        line=mark.line + 1,
                    )
            add(value, mark, True)
        elif isinstance(
            event, yaml.MappingStartEvent | yaml.SequenceStartEvent
        ):
            is_map = isinstance(event, yaml.MappingStartEvent)
            container: Any = {} if is_map else []
            if stack and stack[-1][2] and stack[-1][1] is _NO_KEY:
                raise _unsafe("non-string key", mark)
            add(container, mark, False)
            stack.append([container, _NO_KEY, is_map])
            if len(stack) > limits.nesting_depth:
                raise limit_error(
                    "limits.nesting-depth",
                    limits.nesting_depth,
                    line=mark.line + 1,
                )
        elif isinstance(event, yaml.MappingEndEvent | yaml.SequenceEndEvent):
            stack.pop()
    return root[0] if root else None


_NO_KEY = object()
