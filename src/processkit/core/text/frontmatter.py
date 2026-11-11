"""Front matter by the exact delimiter contract (PK-STORE-051)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from processkit.core.kernel.limits import Limits
from processkit.core.text.encoding import TextError
from processkit.core.text.jsonio import dumps, parse_json
from processkit.core.text.yamlsubset import parse_yaml

YAML = "yaml"
JSON = "json"


@dataclass(frozen=True)
class Split:
    """A Markdown file split at its front matter delimiters."""

    form: str | None
    raw: str
    body: str


def split(text: str) -> Split:
    """Split ``text``; no opening delimiter means the whole file is body."""
    first, newline, rest = text.partition("\n")
    if first == "---":
        form = YAML
    elif first == "---json":
        form = JSON
    else:
        return Split(None, "", text)
    if not newline:
        raise _delimiter("the opening delimiter has no closing delimiter")
    position = 0
    while True:
        end = rest.find("\n", position)
        line = rest[position:] if end < 0 else rest[position:end]
        if line == "---":
            body = "" if end < 0 else rest[end + 1 :]
            return Split(form, rest[:position], body)
        if end < 0:
            raise _delimiter("the opening delimiter has no closing delimiter")
        position = end + 1


def _delimiter(reason: str) -> TextError:
    return TextError("storage.front-matter-delimiter", reason=reason)


def parse(text: str, limits: Limits) -> tuple[dict[str, Any] | None, Split]:
    """Return the front matter mapping (None when absent) and the split."""
    parts = split(text)
    if parts.form is None:
        return None, parts
    if parts.form == JSON:
        value = parse_json(parts.raw, limits)
    else:
        value = parse_yaml(parts.raw, limits)
    if not isinstance(value, dict):
        raise _delimiter("the front matter is not one object or mapping")
    return value, parts


def join_json(meta: dict[str, Any], body: str) -> str:
    """Write JSON front matter in deterministic serialization."""
    return "---json\n" + dumps(meta) + "---\n" + body
