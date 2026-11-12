"""Frozen data of a migration analysis (PK1-P7 plan section 4.13)."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from processkit.core.kernel.diagnostics import Diagnostic
from processkit.core.ports import TrackedFile

# v0 source types (``v0_sources.converted``) and the mapping each uses.
DECISION = "DecisionRecord"
PROCESS = "Process"
ARTIFACT = "Artifact"
SKILL = "Skill"
MAPPING_OF = {
    DECISION: "DecisionRecord",
    PROCESS: "ProcessSpecification_from_Process",
    ARTIFACT: "ProcessSpecification_from_Artifact",
    SKILL: "Skill",
}

MAPPED = "mapped"
ANNOTATED = "annotated"
KEPT = "kept"
SUPPLEMENT = "supplement"

CONVERTIBLE = "convertible"
BLOCKED = "blocked"

MODE_V0 = "v0"
MODE_CONTENT_API = "content-api"


@dataclass(frozen=True)
class V0File:
    """A tracked file with readable v0 front matter."""

    path: str
    front: Mapping[str, Any]
    body: str
    # Doubles whose YAML text holds more digits than a double keeps.
    inexact: frozenset[float] = frozenset()


@dataclass(frozen=True)
class Unreadable:
    """A candidate whose front matter cannot be read; ``code`` and
    ``evidence`` are those of the reader's text error."""

    path: str
    code: str
    evidence: Mapping[str, Any]


@dataclass(frozen=True)
class V0Source:
    """One recognized v0 source. ``kind`` is the v0 kind (``Skill``
    for a skill); ``path`` is its Markdown file; ``files`` are the
    files of a skill directory, ``SKILL.md`` included, as (relative
    path, bytes)."""

    kind: str
    id: str
    path: str
    front: Mapping[str, Any]
    body: str
    directory: str = ""
    files: tuple[tuple[str, bytes], ...] = ()
    inexact: frozenset[float] = frozenset()

    @property
    def paths(self) -> tuple[str, ...]:
        """Every v0 file of the source, sorted."""
        if self.kind != SKILL:
            return (self.path,)
        rest = {f"{self.directory}/{name}" for name, _ in self.files}
        return tuple(sorted({self.path, *rest}))


@dataclass(frozen=True)
class FieldEntry:
    """One entry of the per-run preservation report (PK-MIG-026)."""

    source: str
    treatment: str
    target: str | None

    def to_json(self) -> dict[str, Any]:
        return {
            "source": self.source,
            "treatment": self.treatment,
            "target": self.target,
        }


@dataclass(frozen=True)
class Converted:
    """A source after mapping, supplement, annotations, and placing.
    ``contents`` maps each target path to its bytes; ``actions`` are
    the manual actions that name the source."""

    source: V0Source
    target_kind: str
    target_name: str | None
    contents: Mapping[str, bytes]
    fields: tuple[FieldEntry, ...]
    actions: tuple[Diagnostic, ...] = ()

    @property
    def status(self) -> str:
        return BLOCKED if self.actions else CONVERTIBLE


@dataclass(frozen=True)
class Analysis:
    """What ``data`` of the envelope is built from."""

    mode: str
    v0_release: str | None
    items: tuple[Converted, ...] = ()
    untouched: tuple[tuple[str, int], ...] = ()
    diagnostics: tuple[Diagnostic, ...] = ()


__all__ = [
    "Analysis",
    "Converted",
    "FieldEntry",
    "TrackedFile",
    "Unreadable",
    "V0File",
    "V0Source",
]
