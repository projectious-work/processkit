"""Items as loaded from the repository, and the validated snapshot."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

from processkit.core.config.project import DocumentSource
from processkit.core.kernel.diagnostics import Diagnostic
from processkit.core.ontology.kinds import KindTable
from processkit.core.ontology.references import ROOT, is_name
from processkit.core.ontology.registry import Registry

DRAFT_FILE = "-"


@dataclass
class Item:
    """One item file (or draft) with what validation learned about it."""

    path: str
    digest: str
    location_kind: str | None
    doc: dict[str, Any] | None = None
    body: str | None = None
    files: dict[str, bytes] = field(default_factory=dict)
    file_digests: dict[str, str] = field(default_factory=dict)
    diagnostics: list[Diagnostic] = field(default_factory=list)
    source: DocumentSource | None = None
    front: dict[str, Any] | None = None
    draft: bool = False
    unserved: bool = False
    uncommitted: bool = False
    stop: bool = False
    shape_ok: bool = True
    references: list[dict[str, Any]] = field(default_factory=list)

    @property
    def kind(self) -> str | None:
        value = self.doc.get("kind") if self.doc else None
        return value if isinstance(value, str) else None

    @property
    def metadata(self) -> Mapping[str, Any]:
        value = self.doc.get("metadata") if self.doc else None
        return value if isinstance(value, dict) else {}

    @property
    def spec(self) -> Mapping[str, Any]:
        value = self.doc.get("spec") if self.doc else None
        return value if isinstance(value, dict) else {}

    @property
    def name(self) -> str | None:
        value = self.metadata.get("name")
        return value if is_name(value) else None

    @property
    def namespace(self) -> str:
        value = self.metadata.get("namespace")
        return value if isinstance(value, str) and value else ROOT

    @property
    def labels(self) -> dict[str, str]:
        value = self.metadata.get("labels")
        if not isinstance(value, dict):
            return {}
        return {k: v for k, v in value.items() if isinstance(v, str)}

    @property
    def identified(self) -> bool:
        """Whether the item has a kind, a valid name, and a namespace."""
        return (
            self.kind is not None
            and self.name is not None
            and is_name(self.namespace)
        )

    @property
    def valid(self) -> bool:
        return not any(item.is_error for item in self.diagnostics)

    @property
    def key(self) -> tuple[str, str, str]:
        return (self.kind or "", self.namespace, self.name or "")

    def typed_name(self) -> str:
        return f"{self.kind}/{self.namespace}/{self.name}"


@dataclass
class Snapshot:
    """A validated repository state that operations serve from."""

    root: str
    items: list[Item]
    kinds: KindTable
    registry: Registry
    revision: Mapping[str, Any]
    generation: str
    diagnostics: list[Diagnostic] = field(default_factory=list)
    containers: frozenset[str] = frozenset({ROOT})

    def served(self) -> list[Item]:
        """Items that results may show (valid, or invalid but shown)."""
        return [
            item for item in self.items if item.identified and not item.unserved
        ]

    def find(self, kind: str, namespace: str, name: str) -> Item | None:
        for item in self.served():
            if item.key == (kind, namespace, name):
                return item
        return None

    def all_diagnostics(self) -> list[Diagnostic]:
        out = list(self.diagnostics)
        for item in self.items:
            out.extend(item.diagnostics)
        return out
