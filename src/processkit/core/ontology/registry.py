"""The published ontology registry and extension entries
(PK-MODEL-001, PK-MODEL-057)."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any


class Registry:
    """Read access to a registry document."""

    def __init__(self, document: Mapping[str, Any]) -> None:
        self.document = document
        self._concepts = {
            entry["name"].lower(): entry for entry in document["concepts"]
        }
        self._relations = {
            entry["name"]: entry for entry in document["relationTypes"]
        }

    def concept(self, name: str) -> Mapping[str, Any] | None:
        """Find a concept by name, without regard to case."""
        return self._concepts.get(name.lower())

    def is_instance(self, kind: str) -> bool:
        """Return whether ``kind`` names an instance concept exactly."""
        entry = self._concepts.get(kind.lower())
        return bool(
            entry and entry["name"] == kind and entry["side"] == "instance"
        )

    def relation_type(self, name: str) -> Mapping[str, Any] | None:
        return self._relations.get(name)

    def names(self) -> set[str]:
        """Lowercase names of every concept and relation type."""
        return set(self._concepts) | {n.lower() for n in self._relations}

    def extended(
        self,
        concepts: Iterable[Mapping[str, Any]],
        relation_types: Iterable[Mapping[str, Any]],
    ) -> Registry:
        """Return a registry with extension entries added, sorted."""
        merged = dict(self.document)
        merged["concepts"] = sorted(
            [*self.document["concepts"], *concepts], key=lambda e: e["name"]
        )
        merged["relationTypes"] = sorted(
            [*self.document["relationTypes"], *relation_types],
            key=lambda e: e["name"],
        )
        return Registry(merged)
