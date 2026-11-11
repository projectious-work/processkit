"""Maps JSON Schema failures to diagnostic codes (PK-MODEL-061,
PK-CONT-017; the table of plan WP-10)."""

from __future__ import annotations

import re
from collections.abc import Iterable
from typing import Any

from jsonschema import ValidationError

from processkit.core.kernel.diagnostics import Diagnostic, DiagnosticCatalog
from processkit.core.kernel.schemas import ID_BASE, SchemaStore, to_pointer

RESERVED_PREFIX = "processkit.projectious.work/"
EXTENSION = "OntologyExtension"
_ENVELOPE = ("apiVersion", "kind", "metadata", "spec")
_TYPED_REF = re.compile(r"\^(\[A-Z\]\[A-Za-z0-9\]\*|\(?[A-Z][A-Za-z|]*\)?)/")
_ONTOLOGY_SCHEMAS = (
    "resource-metadata.schema.json",
    "container.schema.json",
    "ontology-extension.schema.json",
    "ontology-registry.schema.json",
    "extensions/",
)
_ACCESS_SCHEMAS = ("role.schema.json", "binding.schema.json")
_GENERIC = {
    "ontology": "ontology.schema-violation",
    "content-kinds": "content-kinds.schema-violation",
    "access": "access.schema-violation",
}
_TYPES = {
    "string": str,
    "object": dict,
    "array": list,
    "boolean": bool,
    "integer": int,
    "number": (int, float),
}


def owner_of(schema_id: str) -> str:
    """Owning area of a packaged schema, by its ``$id``."""
    name = schema_id[len(ID_BASE) :]
    if name.startswith(_ONTOLOGY_SCHEMAS):
        return "ontology"
    if name.startswith(_ACCESS_SCHEMAS):
        return "access"
    return "content-kinds"


class SchemaMapper:
    """Validates one document and reports coded diagnostics."""

    def __init__(self, store: SchemaStore, catalog: DiagnosticCatalog) -> None:
        self.store = store
        self.catalog = catalog

    def check(
        self, schema_id: str, document: Any, file: str, kind: str | None = None
    ) -> list[Diagnostic]:
        """Return the diagnostics of ``document`` against ``schema_id``."""
        found: dict[tuple[str, str], Diagnostic] = {}
        validator = self.store.validator(schema_id)
        for error in validator.iter_errors(document):
            for leaf in self._leaves(schema_id, error):
                for made in self._map(schema_id, leaf, file, kind):
                    found.setdefault((made.pointer or "", made.code), made)
        specific = {
            pointer
            for (pointer, code) in found
            if code not in _GENERIC.values()
        }
        return [
            made
            for (pointer, code), made in found.items()
            if code not in _GENERIC.values() or pointer not in specific
        ]

    # -- combinators -------------------------------------------------
    def _leaves(
        self, schema_id: str, error: ValidationError
    ) -> Iterable[ValidationError]:
        if error.validator not in ("oneOf", "anyOf") or not error.context:
            yield error
            return
        base, _, node = self.store.walk(schema_id, error.absolute_schema_path)
        branches = [self.store.deref(base, branch)[1] for branch in node]
        if all(set(branch) <= {"required"} for branch in branches):
            yield error
            return
        grouped: dict[int, list[ValidationError]] = {}
        for sub in error.context:
            grouped.setdefault(sub.relative_schema_path[0], []).append(sub)
        chosen = self._choose(branches, grouped, error.instance)
        for sub in grouped.get(chosen, ()):
            yield from self._leaves(schema_id, sub)

    @staticmethod
    def _choose(branches, grouped, instance) -> int:
        candidates = sorted(grouped)
        if isinstance(instance, dict):
            for index in candidates:
                consts = {
                    key: value["const"]
                    for key, value in branches[index]
                    .get("properties", {})
                    .items()
                    if isinstance(value, dict) and "const" in value
                }
                if consts and all(
                    instance.get(k) == v for k, v in consts.items()
                ):
                    return index
        for index in candidates:
            wanted = _TYPES.get(branches[index].get("type"))
            if wanted and isinstance(instance, wanted):
                return index
        return min(candidates, key=lambda index: len(grouped[index]))

    def _sibling_declares(self, schema_id: str, path: list, name: str) -> bool:
        """Whether another branch at this position declares ``name``."""
        for index, part in enumerate(path):
            prefix = path[:index]
            if part in ("then", "else"):
                if prefix and prefix[-1] == "if":
                    prefix = prefix[:-1]
                others = [[*prefix, "else" if part == "then" else "then"]]
            elif part in ("oneOf", "anyOf") and index + 1 < len(path):
                base, _, node = self.store.walk(schema_id, [*prefix, part])
                others = [
                    [*prefix, part, i]
                    for i in range(len(node))
                    if i != path[index + 1]
                ]
            else:
                continue
            for other in others:
                try:
                    base, _, node = self.store.walk(schema_id, other)
                except (KeyError, IndexError, TypeError):
                    continue
                _, node = self.store.deref(base, node)
                if isinstance(node, dict) and name in node.get(
                    "properties", {}
                ):
                    return True
        return False

    # -- one error ---------------------------------------------------
    def _map(
        self,
        schema_id: str,
        error: ValidationError,
        file: str,
        kind: str | None,
    ) -> list[Diagnostic]:
        path = list(error.absolute_path)
        pointer = to_pointer(path)
        schema_path = list(error.absolute_schema_path)
        try:
            base, parts, _ = self.store.walk(schema_id, schema_path)
        except (KeyError, IndexError, TypeError):
            base, parts = schema_id, [str(p) for p in schema_path]
        constraint = base + "#" + to_pointer(parts)
        owner = owner_of(base)
        keyword = error.validator
        extension = kind == EXTENSION and path[:1] != ["metadata"]

        def make(code: str, where: str = pointer, **facts: Any) -> Diagnostic:
            facts.setdefault("reason", f"keyword {keyword}")
            return self.catalog.make(
                code, file=file, pointer=where, constraint=constraint, **facts
            )

        if keyword == "required" and isinstance(error.instance, dict):
            out = []
            for name in error.validator_value:
                if name in error.instance:
                    continue
                where = f"{pointer}/{name}"
                envelope = (not path and name in _ENVELOPE) or (
                    path == ["metadata"] and name == "name"
                )
                if envelope or (owner == "access" and not extension):
                    code = "ontology.missing-field"
                elif extension:
                    code = (
                        "ontology.extension-missing-owner"
                        if name == "namespaceOwner"
                        else "ontology.extension-invalid"
                    )
                elif owner == "content-kinds":
                    code = "content-kinds.missing-field"
                else:
                    code = "ontology.schema-violation"
                out.append(make(code, where, field=where))
            return out
        if keyword == "additionalProperties" and isinstance(
            error.instance, dict
        ):
            declared = set(error.schema.get("properties", {}))
            out = []
            for name in error.instance:
                if name in declared:
                    continue
                where = (
                    f"{pointer}/{name.replace('~', '~0').replace('/', '~1')}"
                )
                if not path and name == "status":
                    code = "ontology.authored-status"
                elif extension:
                    code = "ontology.extension-invalid"
                elif self._sibling_declares(schema_id, schema_path, name):
                    code = _GENERIC[owner]
                else:
                    code = "ontology.unknown-field"
                out.append(make(code, where, field=where))
            return out
        names = "propertyNames" in schema_path
        for member in ("labels", "annotations"):
            if path[:2] == ["metadata", member] and (len(path) > 2 or names):
                stem = member[:-1]
                suffix = "key" if names else "value"
                where = f"{pointer}/{error.instance}" if names else pointer
                return [make(f"ontology.{stem}-{suffix}", where)]
            if path == ["metadata", member] and keyword == "maxProperties":
                return [make(f"ontology.{member[:-1]}-count")]
        if names and path[-1:] == ["extensions"]:
            key = str(error.instance)
            code = (
                "ontology.reserved-key"
                if key.startswith(RESERVED_PREFIX)
                else "ontology.extension-field-not-namespaced"
            )
            return [make(code, f"{pointer}/{key.replace('/', '~1')}")]
        if keyword == "not":
            if path == ["metadata"]:
                return [
                    make(
                        "ontology.namespace-not-allowed",
                        "/metadata/namespace",
                        kind=kind,
                    )
                ]
            if kind == EXTENSION and path == ["spec", "namespace"]:
                return [make("ontology.reserved-key")]
            if error.validator_value == {"required": ["upstreams"]}:
                return [
                    make(
                        "content-kinds.upstreams-not-allowed", "/spec/upstreams"
                    )
                ]
        if extension:
            return [make("ontology.extension-invalid")]
        if keyword == "pattern" and isinstance(error.validator_value, str):
            if _TYPED_REF.match(error.validator_value):
                return [make("ontology.invalid-reference")]
            if error.validator_value == "^https://":
                return [make("content-kinds.transport-not-https")]
            if path[-2:] == ["transport", "package"]:
                return [make("content-kinds.package-not-coordinate")]
        return [make(_GENERIC[owner])]
