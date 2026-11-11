"""Tool arguments: the structural check of a call and the
normalization of ``get_context`` (PK-MCP-078; baseline E-01, N-05).

One rule set for both adapters. ``check`` covers what only an untyped
caller can get wrong (unknown argument, missing argument, JSON type).
Every other rule is applied where the CLI passes too: in
``normalize_context`` and in the operations, which report the more
specific code where a requirement gives one."""

from __future__ import annotations

import unicodedata
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

CONTEXT_KINDS = (
    "Standard",
    "ProcessSpecification",
    "Skill",
    "MCPServer",
    "DecisionRecord",
    "Document",
)
MAX_TASK = 4096
MAX_ENTRIES = 64
MAX_PATH = 1024
LEVELS = (0, 1)


class ArgumentError(Exception):
    """An argument breaks a rule: ``invalid-argument``."""

    def __init__(self, argument: str, reason: str) -> None:
        super().__init__(f"{argument}: {reason}")
        self.argument = argument
        self.reason = reason


_TYPES: dict[str, tuple[type, str]] = {
    "string": (str, "a string"),
    "boolean": (bool, "a boolean"),
    "integer": (int, "an integer"),
    "array": (list, "an array"),
}


def _is(value: Any, name: str) -> bool:
    kind = _TYPES[name][0]
    if name == "integer":
        return type(value) is int
    return isinstance(value, kind)


def check(tool: str, arguments: Any, schema: Mapping[str, Any]) -> None:
    """Check a call against the published input schema of ``tool`` as
    far as its form goes; raise ``ArgumentError`` for the first
    problem in the order of the schema."""
    if not isinstance(arguments, dict):
        raise ArgumentError("arguments", "it is not an object")
    properties = schema.get("properties", {})
    for name in arguments:
        if not isinstance(name, str) or name not in properties:
            raise ArgumentError(
                name if isinstance(name, str) and len(name) <= 64 else "?",
                f"it is not an argument of {tool}",
            )
    for name in schema.get("required", ()):
        if name not in arguments:
            raise ArgumentError(name, "it is required")
    for name, rule in properties.items():
        if name not in arguments:
            continue
        value = arguments[name]
        declared = rule.get("type")
        if declared is None and "enum" in rule:
            declared = "integer"
        if declared and not _is(value, declared):
            raise ArgumentError(name, f"it is not {_TYPES[declared][1]}")
        if declared == "array":
            if not all(isinstance(entry, str) for entry in value):
                raise ArgumentError(name, "an entry is not a string")


def words(text: str) -> frozenset[str]:
    """``matching.words``: NFC, casefold, maximal runs of letters and
    digits (Unicode categories L* and N*)."""
    folded = unicodedata.normalize("NFC", text).casefold()
    found: set[str] = set()
    run: list[str] = []
    for character in folded:
        if unicodedata.category(character)[0] in "LN":
            run.append(character)
        elif run:
            found.add("".join(run))
            run = []
    if run:
        found.add("".join(run))
    return frozenset(found)


def normalize_path(path: str) -> str:
    """One entry of ``paths`` (``normalization.paths``)."""
    if not path or len(path) > MAX_PATH:
        raise ArgumentError("paths", "an entry is empty or too long")
    if path.startswith("/") or "\\" in path or "\0" in path:
        raise ArgumentError("paths", "an entry is not a relative POSIX path")
    segments = [part for part in path.split("/") if part not in ("", ".")]
    if ".." in segments:
        raise ArgumentError("paths", "an entry has a .. segment")
    if not segments:
        raise ArgumentError("paths", "an entry names no path")
    return "/".join(segments)


@dataclass(frozen=True)
class ContextArguments:
    """The normalized arguments of ``get_context``."""

    task: tuple[str, ...] = ()
    profiles: tuple[str, ...] = ()
    paths: tuple[str, ...] = ()
    kinds: tuple[str, ...] = ()
    level: int = 0
    excluded: bool = False

    @property
    def requested_kinds(self) -> tuple[str, ...]:
        return self.kinds or CONTEXT_KINDS

    def document(self, pinned: Sequence[str]) -> dict[str, Any]:
        """The ``arguments`` member of the cache-key preimage: absent
        arguments are omitted, defaults are filled in, and the pinned
        set is always present (PK-MCP-056)."""
        out: dict[str, Any] = {}
        if self.task:
            out["task"] = list(self.task)
        if self.profiles:
            out["profiles"] = list(self.profiles)
        if self.paths:
            out["paths"] = list(self.paths)
        if self.kinds:
            out["kinds"] = list(self.kinds)
        out["level"] = self.level
        out["excluded"] = self.excluded
        out["pinnedProfiles"] = sorted(set(pinned))
        return out


def normalize_context(
    task: str | None = None,
    profiles: Sequence[str] | None = None,
    paths: Sequence[str] | None = None,
    kinds: Sequence[str] | None = None,
    level: int | None = None,
    excluded: bool | None = None,
) -> ContextArguments:
    """Normalize the arguments of ``get_context`` (PK-MCP-078); raise
    ``ArgumentError`` for a rule of the input schema, PK-MCP-061, or
    PK-MCP-082. Profile names are checked by the caller, which knows
    the known profiles."""
    if task is not None and len(task) > MAX_TASK:
        raise ArgumentError("task", f"it is longer than {MAX_TASK} characters")
    for name, entries in (("profiles", profiles), ("paths", paths)):
        if entries is not None and len(entries) > MAX_ENTRIES:
            raise ArgumentError(name, f"it has more than {MAX_ENTRIES} entries")
    for kind in kinds or ():
        if kind not in CONTEXT_KINDS:
            raise ArgumentError("kinds", "an entry is not a content kind")
    if level is None:
        level = 0
    if type(level) is not int or level not in LEVELS:
        raise ArgumentError("level", "it is not 0 or 1")
    chosen = set(kinds or ())
    return ContextArguments(
        task=tuple(sorted(words(task or ""))),
        profiles=tuple(sorted(set(profiles or ()))),
        paths=tuple(sorted({normalize_path(path) for path in paths or ()})),
        kinds=tuple(kind for kind in CONTEXT_KINDS if kind in chosen),
        level=level,
        excluded=bool(excluded),
    )
