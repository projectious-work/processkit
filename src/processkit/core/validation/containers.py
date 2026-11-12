"""Duplicate names, the Container tree, and namespaces
(PK-MODEL-010, -011, -047, -048, -065; PK-DOC-004)."""

from __future__ import annotations

from processkit.core.ontology.kinds import KindTable
from processkit.core.ontology.references import ROOT
from processkit.core.repository.itemset import Item
from processkit.core.validation.base import CONTAINER, DOCUMENT, RuleBase


class ContainerRules(RuleBase):
    """Set rules over names, Containers, and namespaces."""

    def _duplicates(self, items: list[Item]) -> None:
        groups: dict[tuple[str, str], list[Item]] = {}
        documents: dict[tuple[str, str], list[Item]] = {}
        for item in items:
            if item.doc is None or item.draft or not item.kind or item.shadow:
                continue
            name = item.metadata.get("name")
            if not isinstance(name, str):
                continue
            if item.kind == DOCUMENT and item.location_kind == DOCUMENT:
                documents.setdefault((item.namespace, name), []).append(item)
            elif item.kind == item.location_kind:
                groups.setdefault((item.kind, name), []).append(item)
        for (kind, name), members in groups.items():
            if len(members) < 2:
                continue
            canonical = [m for m in members if not m.stop]
            extra = [m for m in members if m.stop] or members[1:]
            if not canonical:
                extra = members[1:]
            for item in extra:
                if kind == CONTAINER:
                    self._add(
                        item,
                        "ontology.duplicate-container",
                        "/metadata/name",
                        "PK-MODEL-047",
                        name=name,
                    )
                else:
                    self._add(
                        item,
                        "ontology.duplicate-name",
                        "/metadata/name",
                        "PK-MODEL-010",
                        kind=kind,
                        name=name,
                    )
        for (namespace, name), members in documents.items():
            if len(members) > 1:
                for item in members:
                    self._add(
                        item,
                        "content-kinds.document-name-collision",
                        "/name",
                        "PK-DOC-004",
                        name=name,
                        namespace=namespace,
                    )

    def _containers(
        self, live: list[Item], elsewhere: frozenset[str] = frozenset()
    ) -> set[str]:
        """The declared Containers. ``elsewhere`` are Containers that
        exist outside the items given: the ``parent`` of a stored
        Container may name one (existence only); its own parent is
        not known, so no cycle runs through it."""
        declared = {
            item.name: item
            for item in live
            if item.kind == CONTAINER and item.name and not item.draft
        }
        for item in live:
            if item.kind == CONTAINER and item.name and item.draft:
                declared[item.name] = item
        known = {ROOT, *declared}
        parents: dict[str, str] = {}
        for name, item in declared.items():
            parent = item.spec.get("parent")
            if not isinstance(parent, str):
                continue
            target = parent.removeprefix("Container/")
            if name == ROOT:
                self._add(
                    item, "ontology.root-parent", "/spec/parent", "PK-MODEL-065"
                )
            elif target not in known and not (
                target in elsewhere and not item.draft
            ):
                self._add(
                    item,
                    "ontology.unknown-parent",
                    "/spec/parent",
                    "PK-MODEL-011",
                    parent=parent,
                )
            elif target in known:
                parents[name] = target
        for name in parents:
            seen = {name}
            current = parents.get(name)
            while current is not None and current not in seen:
                seen.add(current)
                current = parents.get(current)
            if current == name:
                self._add(
                    declared[name],
                    "ontology.container-cycle",
                    "/spec/parent",
                    "PK-MODEL-011",
                    name=name,
                )
        return known

    def _namespaces(
        self, live: list[Item], kinds: KindTable, known: set[str]
    ) -> None:
        for item in live:
            info = kinds.get(item.kind or "")
            if info is None or not info.namespaced:
                continue
            if "namespace" in item.metadata and item.namespace not in known:
                self._add(
                    item,
                    "ontology.unknown-namespace",
                    "/metadata/namespace",
                    "PK-MODEL-048",
                    namespace=item.namespace,
                )
