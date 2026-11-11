"""What the rule groups of the validation engine share."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from processkit.core.kernel.diagnostics import DiagnosticCatalog
from processkit.core.kernel.schemas import SchemaStore
from processkit.core.ontology.kinds import KindTable
from processkit.core.ontology.registry import Registry
from processkit.core.repository.itemset import Item

CONTAINER = "Container"
DOCUMENT = "Document"
BINDING = "Binding"
ENVELOPE = ("apiVersion", "kind", "metadata", "spec")


class RuleBase:
    """Release tables and the one way to attach a diagnostic."""

    catalog: DiagnosticCatalog
    kinds: KindTable
    registry: Registry
    schemas: SchemaStore
    api_versions: tuple[str, ...]
    profiles: frozenset[str]
    secret_patterns: Sequence[str]
    extension_location: str

    def _add(
        self, item: Item, code: str, pointer: str, constraint: str, **facts: Any
    ) -> None:
        item.diagnostics.append(
            self.catalog.make(
                code,
                file=item.path,
                pointer=pointer,
                constraint=constraint,
                **facts,
            )
        )
