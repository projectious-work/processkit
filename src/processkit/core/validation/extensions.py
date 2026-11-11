"""OntologyExtension rules and the effective tables
(PK-MODEL-040, -041, -072, -073, -076)."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from jsonschema import Draft202012Validator
from jsonschema.exceptions import SchemaError

from processkit.core.kernel.schemas import ID_BASE, SchemaStore
from processkit.core.ontology.kinds import (
    FILE_LAYOUT,
    JSON,
    KindInfo,
    KindTable,
)
from processkit.core.ontology.registry import Registry
from processkit.core.repository.itemset import Item
from processkit.core.validation.base import ENVELOPE, RuleBase
from processkit.core.validation.schemas import EXTENSION


class ExtensionRules(RuleBase):
    """Checks extensions and adds their concepts, relations, and kinds."""

    def _apply_extensions(
        self, extensions: list[Item]
    ) -> tuple[KindTable, Registry, SchemaStore]:
        published = self.registry.names() | {
            info.kind.lower() for info in self.kinds.kinds
        }
        seen: dict[str, list[tuple[Item, str]]] = {}
        tokens: dict[str, list[tuple[Item, str, str]]] = {}
        inherited = {
            item.spec.get("namespace")
            for item in extensions
            if not item.stop and _inherited(item)
        }
        for item in extensions:
            if item.stop:
                continue
            spec = item.spec
            if not _inherited(item) and spec.get("namespace") in inherited:
                # PK-MODEL-074: a namespace of an inherited extension.
                self._add(
                    item,
                    "ontology.extension-namespace-taken",
                    "/spec/namespace",
                    "PK-MODEL-074",
                    namespace=spec.get("namespace"),
                )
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


def _inherited(item: Item) -> bool:
    """Whether the item comes from an upstream (also when a local
    override replaces it)."""
    origin = (item.provenance or {}).get("origin") or {}
    return item.upstream is not None or origin.get("upstream") is not None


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
        "required": list(ENVELOPE),
        "properties": {
            "apiVersion": {"const": "processkit.projectious.work/v1"},
            "kind": {"const": entry["kind"]},
            "metadata": {"$ref": ID_BASE + "resource-metadata.schema.json"},
            "spec": entry["schema"],
        },
    }
