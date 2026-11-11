"""Typed references ``<Kind>/<name>`` and ``<Kind>/<namespace>/<name>``
(PK-MODEL-021, PK-MODEL-071)."""

from __future__ import annotations

import re
from dataclasses import dataclass

NAME = r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*"
NAME_PATTERN = re.compile(NAME + r"\Z")
NAME_MAX = 80
_REF = re.compile(rf"([A-Z][A-Za-z0-9]*)/(?:({NAME})/)?({NAME})\Z")
ROOT = "root"


@dataclass(frozen=True)
class TypedRef:
    """A parsed typed reference; ``namespace`` is None when omitted."""

    kind: str
    namespace: str | None
    name: str

    def __str__(self) -> str:
        middle = f"{self.namespace}/" if self.namespace else ""
        return f"{self.kind}/{middle}{self.name}"


def parse_ref(text: str) -> TypedRef | None:
    """Parse a typed reference; file paths and links give None."""
    match = _REF.match(text) if isinstance(text, str) else None
    if not match:
        return None
    return TypedRef(match.group(1), match.group(2), match.group(3))


def is_name(text: object) -> bool:
    """Return whether ``text`` matches the name syntax of ontology@v1."""
    return (
        isinstance(text, str)
        and len(text) <= NAME_MAX
        and NAME_PATTERN.match(text) is not None
    )
