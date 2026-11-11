"""The validation engine: per-file checks, then set rules (plan WP-10).

Order per file: kind, apiVersion, location, schema, envelope rules; then
duplicates, Containers, namespaces, references, relations, and the kind
rules that ``processkit.core.kinds`` registers.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

from jsonschema import Draft202012Validator
from jsonschema.exceptions import SchemaError

from processkit.core.kernel.diagnostics import DiagnosticCatalog
from processkit.core.kernel.schemas import ID_BASE, SchemaStore, parse_date_time
from processkit.core.ontology.kinds import (
    DIRECTORY_LAYOUT,
    FILE_LAYOUT,
    JSON,
    KindInfo,
    KindTable,
)
from processkit.core.ontology.references import ROOT, is_name
from processkit.core.ontology.registry import Registry
from processkit.core.repository.itemset import Item
from processkit.core.validation.refs import find_references, target_key
from processkit.core.validation.schemas import (
    EXTENSION,
    RESERVED_PREFIX,
    SchemaMapper,
)

CONTAINER = "Container"
DOCUMENT = "Document"
BINDING = "Binding"
_ENVELOPE = ("apiVersion", "kind", "metadata", "spec")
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


class Engine:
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

    def _add(
        self, item: Item, code: str, pointer: str, constraint: str, **facts
    ):
        item.diagnostics.append(
            self.catalog.make(
                code,
                file=item.path,
                pointer=pointer,
                constraint=constraint,
                **facts,
            )
        )

    # -- entry -------------------------------------------------------
    def validate(self, items: list[Item]) -> Validated:
        """Validate ``items`` and return the effective tables."""
        mapper = SchemaMapper(self.schemas, self.catalog)
        extensions = [i for i in items if i.doc and i.kind == EXTENSION]
        for item in extensions:
            self._check_file(item, mapper, self.kinds, self.registry)
        kinds, registry, schemas = self._apply_extensions(extensions)
        mapper = SchemaMapper(schemas, self.catalog)
        for item in items:
            if item.doc is not None and item.kind != EXTENSION:
                self._check_file(item, mapper, kinds, registry)
        live = [i for i in items if i.doc is not None and not i.stop]
        self._duplicates(items)
        containers = self._containers(live)
        self._namespaces(live, kinds, containers)
        index = {
            item.key: item
            for item in live
            if item.identified and not self._is_unserved(item)
        }
        self._references(live, kinds, index, containers)
        self._bindings(live, kinds, registry)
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
            if item.doc is None or self._is_unserved(item):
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
            for name in _ENVELOPE:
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
        found = mapper.check(info.schema, doc, item.path, kind)
        item.shape_ok = not found
        item.diagnostics.extend(found)
        self._reserved_keys(item)

    def _check_location(self, item: Item, info: KindInfo | None) -> bool:
        kind = item.kind
        if kind != item.location_kind:
            self._add(
                item,
                "storage.location-mismatch",
                "/kind",
                "PK-STORE-046",
                reason=f"the location holds {item.location_kind}, not {kind}",
            )
            return False
        name = item.metadata.get("name")
        parts = item.path.split("/")
        layout = info.layout if info else FILE_LAYOUT
        stem = (
            parts[-2]
            if layout == DIRECTORY_LAYOUT
            else parts[-1].rsplit(".", 1)[0]
        )
        if isinstance(name, str) and name != stem:
            self._add(
                item,
                "storage.location-mismatch",
                "/metadata/name",
                "PK-STORE-046",
                reason="the file name stem differs from metadata.name",
            )
            return False
        return True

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

    # -- extensions --------------------------------------------------
    def _apply_extensions(
        self, extensions: list[Item]
    ) -> tuple[KindTable, Registry, SchemaStore]:
        published = self.registry.names() | {
            info.kind.lower() for info in self.kinds.kinds
        }
        seen: dict[str, list[tuple[Item, str]]] = {}
        tokens: dict[str, list[tuple[Item, str, str]]] = {}
        for item in extensions:
            if item.stop:
                continue
            spec = item.spec
            groups = (
                ("concepts", "name"),
                ("relationTypes", "name"),
                ("contentKinds", "kind"),
            )
            for member, key in groups:
                entries = spec.get(member)
                for index, entry in enumerate(
                    entries if isinstance(entries, list) else ()
                ):
                    name = entry.get(key) if isinstance(entry, dict) else None
                    if not isinstance(name, str):
                        continue
                    pointer = f"/spec/{member}/{index}/{key}"
                    if name.lower() in published:
                        self._add(
                            item,
                            "ontology.extension-redefines-concept",
                            pointer,
                            "PK-MODEL-073",
                            name=name,
                        )
                    seen.setdefault(name.lower(), []).append((item, pointer))
                    if member != "contentKinds":
                        continue
                    self._check_kind_schema(item, index, entry)
                    for part in ("kind", "plural", "shortName"):
                        value = entry.get(part)
                        if isinstance(value, str):
                            where = f"/spec/{member}/{index}/{part}"
                            tokens.setdefault(value.lower(), []).append(
                                (item, where, name)
                            )
        for name, places in seen.items():
            if len(places) > 1:
                for item, pointer in places:
                    self._add(
                        item,
                        "ontology.extension-duplicate-name",
                        pointer,
                        "PK-MODEL-073",
                        name=name,
                    )
        taken = self.kinds.tokens()
        for token, places in tokens.items():
            for item, pointer, _kind in places:
                if pointer.endswith("/kind") and token in published:
                    continue
                if token in taken or len(places) > 1:
                    self._add(
                        item,
                        "ontology.extension-type-name-taken",
                        pointer,
                        "PK-MODEL-076",
                        name=token,
                    )
        concepts: list[dict[str, Any]] = []
        relations: list[dict[str, Any]] = []
        added: list[KindInfo] = []
        schemas: list[dict[str, Any]] = []
        for item in extensions:
            if item.stop or not item.valid or not item.name:
                continue
            spec = item.spec
            origin = {
                "namespace": spec["namespace"],
                "namespaceOwner": spec["namespaceOwner"],
                "extension": f"{EXTENSION}/{item.name}",
            }
            for entry in spec.get("concepts", ()):
                concepts.append(self._concept_entry(entry, origin))
            for entry in spec.get("relationTypes", ()):
                relations.append({**entry, **origin})
            for entry in spec.get("contentKinds", ()):
                identifier = f"{ID_BASE}extensions/{entry['kind']}.schema.json"
                schemas.append(_envelope_schema(identifier, entry))
                added.append(
                    KindInfo(
                        kind=entry["kind"],
                        plural=entry["plural"],
                        short=entry["shortName"],
                        concept=entry["concept"],
                        location=f"{self.extension_location}/{entry['kind']}",
                        layout=FILE_LAYOUT,
                        format=JSON,
                        schema=identifier,
                        schema_owner="ontology",
                        templates=(),
                        trust="reference",
                        namespaced=True,
                        content_kind=False,
                        extension=item.name,
                    )
                )
        return (
            self.kinds.extended(added),
            self.registry.extended(concepts, relations),
            self.schemas.extended(schemas),
        )

    def _check_kind_schema(self, item: Item, index: int, entry: Any) -> None:
        schema = entry.get("schema") if isinstance(entry, dict) else None
        if not isinstance(schema, dict):
            return
        problem = None
        try:
            Draft202012Validator.check_schema(schema)
        except SchemaError:
            problem = "the kind schema is not a valid JSON Schema"
        if problem is None and _has_remote_ref(schema):
            problem = "the kind schema refers outside its own document"
        if problem:
            self._add(
                item,
                "ontology.extension-invalid",
                f"/spec/contentKinds/{index}/schema",
                "PK-MODEL-040",
                reason=problem,
            )

    @staticmethod
    def _concept_entry(
        entry: Mapping[str, Any], origin: Mapping[str, str]
    ) -> dict:
        if entry["class"] == "T":
            form, folder = "fragment", "fragments"
        elif entry["side"] == "instance":
            form, folder = "vocabulary-fragment", "fragments"
        else:
            form, folder = "closed-schema", "concepts"
        uri = (
            f"{ID_BASE}extensions/{origin['namespace']}/{folder}/"
            f"{entry['name']}.schema.json"
        )
        out = {k: v for k, v in entry.items() if k != "schema"}
        out.update(origin)
        out["relations"] = []
        out["schema"] = {"form": form, "uri": uri}
        return out

    # -- set rules ---------------------------------------------------
    def _duplicates(self, items: list[Item]) -> None:
        groups: dict[tuple[str, str], list[Item]] = {}
        documents: dict[tuple[str, str], list[Item]] = {}
        for item in items:
            if item.doc is None or item.draft or not item.kind:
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

    def _containers(self, live: list[Item]) -> set[str]:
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
            elif target not in known:
                self._add(
                    item,
                    "ontology.unknown-parent",
                    "/spec/parent",
                    "PK-MODEL-011",
                    parent=parent,
                )
            else:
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

    def _references(self, live, kinds: KindTable, index, containers) -> None:
        unscoped = {i.kind for i in kinds.kinds if not i.namespaced}
        for item in live:
            if not item.kind:
                continue
            for pointer, text, ref, severity in find_references(
                item.kind, item.spec
            ):
                resolved = False
                if ref is not None and kinds.get(ref.kind) is not None:
                    key = target_key(ref, unscoped)
                    resolved = key in index or (
                        ref.kind == CONTAINER and ref.name in containers
                    )
                item.references.append(
                    {"pointer": pointer, "ref": text, "resolved": resolved}
                )
                if ref is None or resolved or severity is None:
                    continue
                self._add_severity(item, pointer, text, severity)

    def _add_severity(self, item: Item, pointer: str, text: str, severity: str):
        item.diagnostics.append(
            self.catalog.make(
                "ontology.unresolved-reference",
                file=item.path,
                pointer=pointer,
                constraint="PK-MODEL-023",
                severity=severity,
                ref=text,
            )
        )

    def _bindings(self, live: list[Item], kinds: KindTable, registry: Registry):
        by_subject: dict[tuple[str, str], list[tuple[Item, str]]] = {}
        by_target: dict[tuple[str, str], list[tuple[Item, str]]] = {}
        for item in live:
            if item.kind != BINDING:
                continue
            spec = item.spec
            relation = spec.get("relation")
            if not isinstance(relation, str):
                continue
            kind_type = registry.relation_type(relation)
            if kind_type is None:
                self._add(
                    item,
                    "ontology.unknown-relation-type",
                    "/spec/relation",
                    "PK-MODEL-070",
                    relation=relation,
                )
                continue
            excluded = set(kind_type.get("excluded", ()))
            ends: dict[str, str | None] = {}
            for side in ("subject", "target"):
                value = spec.get(side)
                allowed = kind_type[side]
                reason = None
                if isinstance(value, dict):
                    ends[side] = None
                    if "principal" not in allowed:
                        reason = f"the {side} must be a typed reference"
                elif isinstance(value, str):
                    kind = value.split("/", 1)[0]
                    ends[side] = kind
                    if "principal" in allowed and len(allowed) == 1:
                        reason = f"the {side} must be a principal"
                    elif kind in excluded:
                        reason = f"{kind} is excluded as {side}"
                    elif "*" in allowed:
                        if kinds.get(kind) is None:
                            reason = f"{kind} is not a kind"
                    elif kind not in allowed:
                        reason = f"{kind} is not allowed as {side}"
                if reason:
                    self._add(
                        item,
                        "ontology.relation-endpoint",
                        f"/spec/{side}",
                        "PK-MODEL-070",
                        relation=relation,
                        reason=reason,
                    )
            if (
                relation == "hierarchy"
                and ends.get("subject")
                and ends.get("target")
                and ends["subject"] != ends["target"]
            ):
                self._add(
                    item,
                    "ontology.relation-endpoint",
                    "/spec/target",
                    "PK-MODEL-070",
                    relation=relation,
                    reason="subject and target must have the same kind",
                )
            if "scope" in spec and not kind_type["scope"]:
                self._add(
                    item,
                    "ontology.relation-endpoint",
                    "/spec/scope",
                    "PK-MODEL-070",
                    relation=relation,
                    reason="the relation type allows no scope",
                )
            validity = spec.get("validity")
            if isinstance(validity, dict):
                start = parse_date_time(str(validity.get("from", "")))
                end = parse_date_time(str(validity.get("until", "")))
                if start and end and start >= end:
                    self._add(
                        item,
                        "access.invalid-validity",
                        "/spec/validity",
                        "PK-MODEL-020",
                        reason="from is not earlier than until",
                    )
            subject, target = spec.get("subject"), spec.get("target")
            if isinstance(subject, str) and isinstance(target, str):
                cardinality = kind_type["cardinality"]
                if cardinality in ("many-to-one", "one-to-one"):
                    by_subject.setdefault((relation, subject), []).append(
                        (item, target)
                    )
                if cardinality in ("one-to-many", "one-to-one"):
                    by_target.setdefault((relation, target), []).append(
                        (item, subject)
                    )
        for groups, pointer in (
            (by_subject, "/spec/target"),
            (by_target, "/spec/subject"),
        ):
            for (relation, end), members in groups.items():
                if len({other for _, other in members}) > 1:
                    for item, _ in members:
                        self._add(
                            item,
                            "ontology.relation-cardinality",
                            pointer,
                            "PK-MODEL-070",
                            relation=relation,
                            subject=end,
                        )


def _has_remote_ref(node: Any) -> bool:
    if isinstance(node, dict):
        ref = node.get("$ref")
        if isinstance(ref, str) and not ref.startswith("#"):
            return True
        return any(_has_remote_ref(value) for value in node.values())
    if isinstance(node, list):
        return any(_has_remote_ref(value) for value in node)
    return False


def _envelope_schema(
    identifier: str, entry: Mapping[str, Any]
) -> dict[str, Any]:
    """Envelope of ontology@v1 around an extension kind's spec schema."""
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "$id": identifier,
        "type": "object",
        "additionalProperties": False,
        "required": list(_ENVELOPE),
        "properties": {
            "apiVersion": {"const": "processkit.projectious.work/v1"},
            "kind": {"const": entry["kind"]},
            "metadata": {"$ref": ID_BASE + "resource-metadata.schema.json"},
            "spec": entry["schema"],
        },
    }


__all__ = ["Engine", "RuleContext", "Validated", "register"]
