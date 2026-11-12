"""The closed set of transformations of the mapping table
(PK-MIG-014; PK1-P7 plan D-03, baseline N-09). Each is a pure
function of its argument; ``SKIP`` means the rule does not apply to
the type or shape of the value, and the v1 field stays unset."""

from __future__ import annotations

import re
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any


class _Skip:
    def __repr__(self) -> str:
        return "SKIP"


SKIP = _Skip()
WHITE = " \t\n\r"
_DATE_TIME = re.compile(
    r"[0-9]{4}-[0-9]{2}-[0-9]{2}[Tt][0-9]{2}:[0-9]{2}:[0-9]{2}"
    r"(\.[0-9]+)?([Zz]|[+-][0-9]{2}:[0-9]{2})\Z"
)
_OTHER = re.compile(r"[^a-z0-9]+")


@dataclass(frozen=True)
class Env:
    """What a transformation may read besides its argument: the v1
    names of the converted decision records by v0 id, and the check
    of the v1 label rule (owned by the shared schema)."""

    names: Mapping[str, str]
    labels_valid: Callable[[Any], bool]


def name_from_id(value: Any) -> Any:
    """``name_from_id`` of the specification."""
    if not isinstance(value, str):
        return SKIP
    lowered = "".join(
        chr(ord(char) + 32) if "A" <= char <= "Z" else char for char in value
    )
    return _OTHER.sub("-", lowered).strip("-")


def copy(value: Any, env: Env) -> Any:
    return value


def copy_string(value: Any, env: Env) -> Any:
    return value if isinstance(value, str) else SKIP


def strip(value: Any, env: Env) -> Any:
    return value.strip(WHITE) if isinstance(value, str) else SKIP


def labels(value: Any, env: Env) -> Any:
    return (
        value if isinstance(value, dict) and env.labels_valid(value) else SKIP
    )


def date_prefix(value: Any, env: Env) -> Any:
    if isinstance(value, str) and _DATE_TIME.match(value):
        return value[:10]
    return SKIP


def _strings(value: Any) -> bool:
    return (
        isinstance(value, list)
        and bool(value)
        and all(isinstance(item, str) for item in value)
    )


def nonempty_string_list(value: Any, env: Env) -> Any:
    return value if _strings(value) else SKIP


def consequences(value: Any, env: Env) -> Any:
    if isinstance(value, str):
        return value
    if _strings(value):
        return "\n".join(f"- {item}" for item in value)
    return SKIP


def alternatives(value: Any, env: Env) -> Any:
    if not isinstance(value, list) or not value:
        return SKIP
    out = []
    for entry in value:
        if not isinstance(entry, dict) or set(entry) != {
            "option",
            "rejected_because",
        }:
            return SKIP
        if not all(isinstance(item, str) for item in entry.values()):
            return SKIP
        out.append(
            {"title": entry["option"], "reason": entry["rejected_because"]}
        )
    return out


def supersedes(value: Any, env: Env) -> Any:
    if not isinstance(value, str):
        return SKIP
    name = env.names.get(value)
    if name is None:
        name = name_from_id(value)
    return [f"DecisionRecord/{name}"]


def first_heading(value: Any, env: Env) -> Any:
    if not isinstance(value, str):
        return SKIP
    for line in value.split("\n"):
        if line.startswith("# "):
            return line[2:].rstrip(WHITE)
    return SKIP


def uses_to_dependencies(value: Any, env: Env) -> Any:
    if not isinstance(value, list):
        return SKIP
    out = []
    for entry in value:
        if not isinstance(entry, dict) or not isinstance(
            entry.get("skill"), str
        ):
            return SKIP
        out.append(f"Skill/{entry['skill']}")
    return out


def rationale(value: Any) -> Any:
    """The rationale text of ``rationale-body``, or ``SKIP``."""
    if not isinstance(value, str) or not value.strip(WHITE):
        return SKIP
    return value.strip(WHITE)


def compose_body(reason: Any, body: str) -> str:
    """``rationale-body`` and ``body-append`` together: the v1 body of
    a decision record (reading N-29 for an empty v0 body)."""
    if reason is SKIP:
        return body
    lines = body.split("\n")
    while lines and lines[0] == "":
        lines.pop(0)
    rest = "\n".join(lines)
    start = f"## Rationale\n\n{reason}\n"
    return start + "\n" + rest if rest else start


# Transformations the interpreter calls by the name of a table row.
# ``const``, ``selects-mapping``, ``rationale-body``, ``body-append``,
# and ``name-from-id`` are interpreted by ``mapping`` itself.
BY_NAME: dict[str, Callable[[Any, Env], Any]] = {
    "copy": copy,
    "copy-string": copy_string,
    "strip": strip,
    "labels": labels,
    "date-prefix": date_prefix,
    "nonempty-string-list": nonempty_string_list,
    "consequences": consequences,
    "alternatives": alternatives,
    "supersedes": supersedes,
    "first-heading": first_heading,
    "uses-to-dependencies": uses_to_dependencies,
}
INTERPRETED = (
    "const",
    "selects-mapping",
    "rationale-body",
    "body-append",
    "name-from-id",
)
