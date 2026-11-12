"""The validation engine: per-file checks, then set rules (plan WP-10).

Order per file: kind, apiVersion, location, schema, envelope rules; then
duplicates, Containers, namespaces, references, relations, and the kind
rules that ``processkit.core.kinds`` registers.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

from processkit.core.kernel.diagnostics import DiagnosticCatalog
from processkit.core.kernel.schemas import ID_BASE, SchemaStore
from processkit.core.ontology.kinds import (
    DIRECTORY_LAYOUT,
    FILE_LAYOUT,
    KindInfo,
    KindTable,
)
from processkit.core.ontology.references import is_name
from processkit.core.ontology.registry import Registry
from processkit.core.repository.itemset import Item
from processkit.core.validation.base import CONTAINER, DOCUMENT, ENVELOPE
from processkit.core.validation.containers import ContainerRules
from processkit.core.validation.extensions import ExtensionRules
from processkit.core.validation.relations import RelationRules
from processkit.core.validation.schemas import (
    EXTENSION,
    RESERVED_PREFIX,
    SchemaMapper,
)

_UNSERVED = {
    "ontology.missing-field",
    "ontology.instance-kind",
    "storage.location-mismatch",
    "storage.unsupported-api-version",
    "ontology.unknown-namespace",
    "ontology.duplicate-name",
    "ontology.duplicate-container",
    "content-kinds.document-name-invalid",
    "content-kinds.document-name-collision",
}

KindRule = Callable[["RuleContext", Item], None]
_RULES: dict[str, list[KindRule]] = {}


def register(kind: str, rule: KindRule) -> None:
    """Register a cross-field rule for a kind (``*`` for content kinds)."""
    rules = _RULES.setdefault(kind, [])
    if rule not in rules:
        rules.append(rule)


@dataclass
class RuleContext:
    """What a kind rule may use."""

    catalog: DiagnosticCatalog
    kinds: KindTable
    profiles: frozenset[str]
    secret_patterns: Sequence[str]
    index: Mapping[tuple[str, str, str], Item]
    items: Sequence[Item]

    def report(
        self,
        item: Item,
        code: str,
        pointer: str,
        constraint: str,
        *,
        file: str | None = None,
        evidence: Mapping[str, Any] | None = None,
        severity: str | None = None,
        **facts: Any,
    ) -> None:
        item.diagnostics.append(
            self.catalog.make(
                code,
                file=file or item.path,
                pointer=pointer,
                constraint=constraint,
                evidence=evidence,
                severity=severity,
                **facts,
            )
        )

    def of_kind(self, kind: str) -> list[Item]:
        return [i for i in self.items if i.kind == kind and i.identified]


@dataclass
class Validated:
    """Result of validating an item set."""

    kinds: KindTable
    registry: Registry
    schemas: SchemaStore
    containers: frozenset[str]
    extension_concepts: list[dict[str, Any]] = field(default_factory=list)


class Engine(ExtensionRules, ContainerRules, RelationRules):
    """Validates a list of loaded items in place."""

    def __init__(
        self,
        catalog: DiagnosticCatalog,
        kinds: KindTable,
        registry: Registry,
        schemas: SchemaStore,
        api_versions: Sequence[str],
        profiles: Sequence[str] = (),
        secret_patterns: Sequence[str] = (),
        extension_location: str = "extensions",
    ) -> None:
        self.catalog = catalog
        self.kinds = kinds
        self.registry = registry
        self.schemas = schemas
        self.api_versions = tuple(api_versions)
        self.profiles = frozenset(profiles)
        self.secret_patterns = tuple(secret_patterns)
        self.extension_location = extension_location
        # (kind, declared apiVersion) -> schema id. An item is judged by
        # the schema of the content API version it declares, never by a
        # newer one (PK-COMPAT-003). The release has one version per
        # kind, so the table is empty and the kind's schema applies.
        self.version_schemas: dict[tuple[str, str], str] = {}

    # -- entry -------------------------------------------------------
    def validate(
        self,
        items: list[Item],
        *,
        phantoms: frozenset[tuple[str, str, str]] = frozenset(),
        namespaces: frozenset[str] = frozenset(),
    ) -> Validated:
        """Validate ``items`` and return the effective tables.

        On the shared server ``items`` are the items one principal
        may read, so that every rule that judges an item by another
        sees readable items only. Two facts of unreadable items stay,
        both existence only and never a field: ``phantoms`` are the
        identities of served items that are not in ``items``; a typed
        reference of a stored item to one of them resolves, as it does
        without access control (the recorded residual N-17). And
        ``namespaces`` are Containers that hold a readable item (N-32).
        A draft gets neither: its references resolve only to the
        items given."""
        for item in items:
            item.own_stop = self._own_defect(item)
        mapper = SchemaMapper(self.schemas, self.catalog)
        extensions = [i for i in items if i.doc and i.kind == EXTENSION]
        for item in extensions:
            self._check_file(item, mapper, self.kinds, self.registry)
        kinds, registry, schemas = self._apply_extensions(extensions)
        mapper = SchemaMapper(schemas, self.catalog)
        for item in items:
            if item.doc is not None and item.kind != EXTENSION:
                self._check_file(item, mapper, kinds, registry)
        live = [
            i
            for i in items
            if i.doc is not None and not i.stop and not i.shadow
        ]
        self._duplicates(items)
        elsewhere = frozenset(key[2] for key in phantoms if key[0] == CONTAINER)
        containers = self._containers(live, elsewhere)
        self._namespaces(live, kinds, containers | namespaces)
        index = {
            item.key: item
            for item in live
            if item.identified and not self._is_unserved(item)
        }
        self._references(live, kinds, index, containers, phantoms)
        self._bindings(live, kinds, registry)
        self._access_rules(live)
        context = RuleContext(
            self.catalog,
            kinds,
            self.profiles,
            self.secret_patterns,
            index,
            live,
        )
        for item in live:
            info = kinds.get(item.kind or "")
            if info is None or not item.shape_ok:
                continue
            rules = list(_RULES.get(item.kind, ()))
            if info.content_kind:
                rules = [*_RULES.get("*", ()), *rules]
            for rule in rules:
                rule(context, item)
        for item in items:
            if item.doc is None or item.shadow or self._is_unserved(item):
                item.unserved = True
        return Validated(kinds, registry, schemas, frozenset(containers))

    @staticmethod
    def _is_unserved(item: Item) -> bool:
        return (
            item.unserved
            or item.stop
            or not item.identified
            or any(d.code in _UNSERVED and d.is_error for d in item.diagnostics)
        )

    def _own_defect(self, item: Item) -> bool:
        """Whether the item's own file stops it: the conditions of
        ``_check_file`` that need the file and release data only.
        The kind table and the registry of the release are used, so
        the answer is the same whatever the other items are; an
        unknown kind is no defect of the file (an OntologyExtension
        may add it). On the shared server only this decides whether
        an item can have an access row (verification round 2, W-01)."""
        doc = item.doc
        if doc is None:
            return True
        if item.location_kind == DOCUMENT and not item.draft:
            return False
        kind = doc.get("kind")
        if not isinstance(kind, str) or self.registry.is_instance(kind):
            return True
        if kind == DOCUMENT and item.draft:
            return False
        if doc.get("apiVersion") not in self.api_versions:
            return True
        if item.draft:
            return False
        return self._location_problem(item, self.kinds.get(kind)) is not None

    # -- per file ----------------------------------------------------
    def _check_file(
        self,
        item: Item,
        mapper: SchemaMapper,
        kinds: KindTable,
        registry: Registry,
    ) -> None:
        doc = item.doc
        assert doc is not None
        if item.location_kind == DOCUMENT and not item.draft:
            self._check_document(item, mapper)
            return
        kind = doc.get("kind")
        if not isinstance(kind, str):
            for name in ENVELOPE:
                if name not in doc:
                    self._add(
                        item,
                        "ontology.missing-field",
                        f"/{name}",
                        "PK-MODEL-010",
                        field=f"/{name}",
                    )
            if "kind" in doc:
                self._add(
                    item,
                    "ontology.schema-violation",
                    "/kind",
                    "PK-MODEL-010",
                    reason="kind is not a string",
                )
            item.stop = True
            return
        if registry.is_instance(kind):
            self._add(
                item,
                "ontology.instance-kind",
                "/kind",
                "PK-MODEL-003",
                kind=kind,
            )
            item.stop = True
            return
        info = kinds.get(kind)
        if kind == DOCUMENT and item.draft:
            self._check_document_draft(item, mapper)
            return
        if "apiVersion" not in doc:
            self._add(
                item,
                "ontology.missing-field",
                "/apiVersion",
                "PK-MODEL-010",
                field="/apiVersion",
            )
            item.stop = True
            return
        if doc["apiVersion"] not in self.api_versions:
            self._add(
                item,
                "storage.unsupported-api-version",
                "/apiVersion",
                "PK-STORE-061",
                apiVersion=doc["apiVersion"],
            )
            item.stop = True
            return
        if not item.draft and not self._check_location(item, info):
            item.stop = True
            return
        if info is None or info.schema is None:
            self._add(
                item,
                "content-kinds.unknown-kind"
                if item.draft
                else "storage.location-mismatch",
                "/kind",
                "PK-CONT-019",
                kind=kind,
                reason=f"no kind {kind} is known",
                category="validation",
            )
            item.stop = True
            return
        schema = self.version_schemas.get(
            (kind, doc["apiVersion"]), info.schema
        )
        found = mapper.check(schema, doc, item.path, kind)
        item.shape_ok = not found
        item.diagnostics.extend(found)
        self._reserved_keys(item)

    def _check_location(self, item: Item, info: KindInfo | None) -> bool:
        problem = self._location_problem(item, info)
        if problem is not None:
            self._add(
                item,
                "storage.location-mismatch",
                problem[0],
                "PK-STORE-046",
                reason=problem[1],
            )
        return problem is None

    @staticmethod
    def _location_problem(
        item: Item, info: KindInfo | None
    ) -> tuple[str, str] | None:
        """Pointer and reason when the file is not where its kind and
        name put it."""
        kind = item.kind
        if kind != item.location_kind:
            return (
                "/kind",
                f"the location holds {item.location_kind}, not {kind}",
            )
        name = item.metadata.get("name")
        parts = item.path.split("/")
        layout = info.layout if info else FILE_LAYOUT
        stem = (
            parts[-2]
            if layout == DIRECTORY_LAYOUT
            else parts[-1].rsplit(".", 1)[0]
        )
        if isinstance(name, str) and name != stem:
            return (
                "/metadata/name",
                "the file name stem differs from metadata.name",
            )
        return None

    def _reserved_keys(self, item: Item) -> None:
        for member in ("labels", "annotations"):
            value = item.metadata.get(member)
            if not isinstance(value, dict):
                continue
            for key in value:
                if isinstance(key, str) and key.startswith(RESERVED_PREFIX):
                    pointer = f"/metadata/{member}/" + key.replace("/", "~1")
                    self._add(
                        item, "ontology.reserved-key", pointer, "PK-MODEL-013"
                    )

    def _check_document(self, item: Item, mapper: SchemaMapper) -> None:
        front = item.front or {}
        schema = ID_BASE + "document.schema.json"
        for made in mapper.check(schema, front, item.path, DOCUMENT):
            if made.pointer == "/name":
                made = self.catalog.make(
                    "content-kinds.document-name-invalid",
                    file=item.path,
                    pointer="/name",
                    constraint=made.constraint,
                    name=front.get("name"),
                )
            item.diagnostics.append(made)
        name = item.metadata.get("name")
        if not is_name(name) and not any(
            d.code == "content-kinds.document-name-invalid"
            for d in item.diagnostics
        ):
            self._add(
                item,
                "content-kinds.document-name-invalid",
                "/name",
                "PK-DOC-004",
                name=name,
            )
        item.shape_ok = not any(d.is_error for d in item.diagnostics)
        for member in ("summary", "triggers"):
            if member not in item.spec:
                self._add(
                    item,
                    "content-kinds.document-missing-field",
                    f"/{member}",
                    "PK-DOC-004",
                    field=member,
                )

    def _check_document_draft(self, item: Item, mapper: SchemaMapper) -> None:
        front = {k: v for k, v in (item.doc or {}).items() if k != "kind"}
        schema = ID_BASE + "document.schema.json"
        item.diagnostics.extend(
            mapper.check(schema, front, item.path, DOCUMENT)
        )
        item.stop = True


__all__ = ["Engine", "RuleContext", "Validated", "register"]
