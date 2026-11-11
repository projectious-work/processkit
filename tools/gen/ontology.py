"""Generate the ontology registry, concept schemas, and reference page.

One source (``ontology/source``) yields the registry document, one schema
per concept, and the reference documentation (ontology@v1 PK-MODEL-004).
The module is pure: it reads files and returns values.
"""

from __future__ import annotations

import copy
import json
import textwrap
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml
from jsonschema import Draft202012Validator
from jsonschema.exceptions import SchemaError
from referencing import Registry, Resource
from referencing.exceptions import Unresolvable
from referencing.jsonschema import DRAFT202012

BASE = "https://schemas.projectious.work/processkit/v1/"
DIALECT = "https://json-schema.org/draft/2020-12/schema"
API_VERSION = "processkit.projectious.work/v1"
METADATA = BASE + "resource-metadata.schema.json"
CLASSES = ("T", "P", "D", "C")
CLASS_NAMES = {
    "T": "foundational concept",
    "P": "primitive",
    "D": "discriminator",
    "C": "composition",
}

UNKNOWN_CLASS = "ontology.gen.unknown-class"
DUPLICATE_NAME = "ontology.gen.duplicate-name"
MISSING_PARENT = "ontology.gen.missing-parent"
CYCLE = "ontology.gen.cycle"
UNCONSUMED = "ontology.gen.unconsumed-foundational"
UNCOVERED = "ontology.gen.uncovered-discriminator"
UNRESOLVED_PART = "ontology.gen.unresolved-part"
INCOMPLETE = "ontology.gen.inventory-incomplete"
FAILURE_CODES = (
    UNKNOWN_CLASS,
    DUPLICATE_NAME,
    MISSING_PARENT,
    CYCLE,
    UNCONSUMED,
    UNCOVERED,
    UNRESOLVED_PART,
    INCOMPLETE,
)

RELATION_TYPE_KEYS = (
    "name",
    "discriminator",
    "direction",
    "subject",
    "target",
    "excluded",
    "cardinality",
    "inverse",
    "scope",
    "semanticsOwner",
)


@dataclass(frozen=True)
class Output:
    """Everything one generation run produces."""

    registry: dict
    schemas: dict[str, dict]
    reference_md: str
    failures: list[tuple[str, str]]


def load_inventory(spec_dir: Path) -> dict:
    """Return the concept inventory of ontology@v1 ``interfaces.yaml``.

    Members: ``total``; ``classes`` (class to names, in catalog order);
    ``sides`` (name to side); ``parents`` (discriminator to parent);
    ``sideRules`` (name to rule text); ``scaling`` (names that nothing
    may require).
    """
    path = spec_dir / "ontology" / "v1" / "interfaces.yaml"
    inventory = yaml.safe_load(path.read_text(encoding="utf-8"))["inventory"]
    parents = {
        name: parent
        for parent, names in inventory["D"]["by_parent"].items()
        for name in names
    }
    classes = {
        "T": list(inventory["T"]["concepts"]),
        "P": list(inventory["P"]["concepts"]),
        "D": list(parents),
        "C": list(inventory["C"]["concepts"]),
    }
    sides = dict.fromkeys(classes["T"], "definition")
    for cls in ("P", "C"):
        for side in ("definition", "instance"):
            sides.update(dict.fromkeys(inventory[cls][side], side))
    for name, parent in parents.items():
        sides[name] = sides[parent]
    return {
        "total": inventory["total"],
        "classes": classes,
        "sides": sides,
        "parents": parents,
        "sideRules": dict(inventory["P"].get("side_rules", {})),
        "scaling": list(inventory["scaling_framework_concepts"]["examples"]),
    }


def generate(
    source_dir: Path,
    spec_dir: Path,
    fixtures_dir: Path,
    ontology_version: str = "1.0.0",
) -> Output:
    """Build registry, schemas, and reference page; collect failures."""
    document = _read_json(source_dir / "concepts.json")
    relation_types = _relation_types(
        _read_json(source_dir / "relation-types.json")["relationTypes"]
    )
    inventory = load_inventory(spec_dir)
    failures: set[tuple[str, str]] = set()

    concepts = _index(document["concepts"], failures)
    _check_inventory(document["concepts"], concepts, inventory, failures)
    orphans = _check_parents(concepts, failures)
    declared = {concept["name"] for concept in document["concepts"]}
    _check_parts(concepts, declared, failures)
    _check_cycles(concepts, failures)

    frozen = _frozen_schemas(spec_dir)
    realized = {
        rel["discriminator"]: rel["name"]
        for rel in relation_types
        if "discriminator" in rel
    }
    builder = _SchemaBuilder(concepts, frozen, realized)
    schemas = {
        _relative(concept): builder.build(concept)
        for concept in concepts.values()
        if concept["name"] not in orphans
    }
    schemas = dict(sorted(schemas.items()))

    _check_consumption(concepts, schemas, failures)
    _check_discriminators(
        concepts, orphans, builder, schemas, frozen, fixtures_dir, failures
    )

    registry = {
        "ontologyVersion": ontology_version,
        "concepts": [_entry(concepts[name]) for name in sorted(concepts)],
        "relationTypes": relation_types,
    }
    return Output(
        registry=registry,
        schemas=schemas,
        reference_md=_reference(registry),
        failures=sorted(failures),
    )


def _read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _relation_types(source: list[dict]) -> list[dict]:
    """Keep the registry members of each relation type, sorted by name."""
    return sorted(
        (
            {key: item[key] for key in RELATION_TYPE_KEYS if key in item}
            for item in source
        ),
        key=lambda item: item["name"],
    )


def _index(
    source: list[dict], failures: set[tuple[str, str]]
) -> dict[str, dict]:
    """Return the usable concepts by name; report duplicates and classes."""
    concepts: dict[str, dict] = {}
    for concept in sorted(source, key=lambda item: item["name"]):
        name = concept["name"]
        if name in concepts:
            failures.add((DUPLICATE_NAME, name))
        elif concept.get("class") not in CLASSES:
            failures.add((UNKNOWN_CLASS, name))
        else:
            concepts[name] = concept
    return concepts


def _check_inventory(
    source: list[dict],
    concepts: dict[str, dict],
    inventory: dict,
    failures: set[tuple[str, str]],
) -> None:
    """Report inventory concepts that are missing, extra, or contradicted."""
    expected = {
        name: cls
        for cls, names in inventory["classes"].items()
        for name in names
    }
    declared = {concept["name"] for concept in source}
    for name in expected:
        if name not in declared:
            failures.add((INCOMPLETE, name))
    for name, concept in concepts.items():
        if expected.get(name) != concept["class"] or inventory["sides"].get(
            name
        ) != concept.get("side"):
            failures.add((INCOMPLETE, name))


def _check_parents(
    concepts: dict[str, dict], failures: set[tuple[str, str]]
) -> set[str]:
    """Report discriminators without a parent primitive; return them."""
    orphans = set()
    for name, concept in concepts.items():
        if concept["class"] != "D":
            continue
        parent = concepts.get(concept.get("parent", ""))
        if parent is None or parent["class"] != "P":
            failures.add((MISSING_PARENT, name))
            orphans.add(name)
    return orphans


def _check_parts(
    concepts: dict[str, dict],
    declared: set[str],
    failures: set[tuple[str, str]],
) -> None:
    """Report compositions whose parts are absent or name no concept."""
    for name, concept in concepts.items():
        if concept["class"] != "C":
            continue
        parts = concept.get("parts") or []
        if not parts or any(part not in declared for part in parts):
            failures.add((UNRESOLVED_PART, name))


def _dependencies(concept: dict) -> list[str]:
    found = []
    if concept["class"] == "D" and "parent" in concept:
        found.append(concept["parent"])
    if concept["class"] == "C":
        found.extend(concept.get("parts") or [])
    return found


def _check_cycles(
    concepts: dict[str, dict], failures: set[tuple[str, str]]
) -> None:
    """Report every concept that depends on itself through parent or parts."""
    edges = {
        name: [dep for dep in _dependencies(concept) if dep in concepts]
        for name, concept in concepts.items()
    }
    for name in concepts:
        seen: set[str] = set()
        stack = list(edges[name])
        while stack:
            current = stack.pop()
            if current == name:
                failures.add((CYCLE, name))
                break
            if current not in seen:
                seen.add(current)
                stack.extend(edges[current])


def _frozen_schemas(spec_dir: Path) -> dict[str, dict]:
    """Return every frozen schema under ``spec/*/v1/schemas`` by ``$id``."""
    found: dict[str, dict] = {}
    for path in sorted(spec_dir.glob("*/v1/schemas/*.json")):
        schema = _read_json(path)
        if isinstance(schema, dict) and "$id" in schema:
            found.setdefault(schema["$id"], schema)
    return found


def _is_instance(concept: dict) -> bool:
    return concept.get("side") == "instance"


def _folder(concept: dict) -> str:
    if concept["class"] == "T" or _is_instance(concept):
        return "fragments"
    return "concepts"


def _form(concept: dict) -> str:
    if concept["class"] == "T":
        return "fragment"
    return "vocabulary-fragment" if _is_instance(concept) else "closed-schema"


def _relative(concept: dict) -> str:
    return f"{_folder(concept)}/{concept['name']}.schema.json"


def _uri(concept: dict) -> str:
    return BASE + _relative(concept)


def _absolute(node: Any) -> Any:
    """Copy a source schema body, making relative ``$ref`` values absolute."""
    if isinstance(node, dict):
        return {
            key: BASE + value
            if key == "$ref"
            and isinstance(value, str)
            and value.startswith(("fragments/", "concepts/"))
            else _absolute(value)
            for key, value in node.items()
        }
    if isinstance(node, list):
        return [_absolute(value) for value in node]
    return copy.deepcopy(node)


class _SchemaBuilder:
    """Builds the schema document of one concept."""

    def __init__(
        self,
        concepts: dict[str, dict],
        frozen: dict[str, dict],
        realized: dict[str, str],
    ) -> None:
        self._concepts = concepts
        self._frozen = frozen
        self._realized = realized

    def build(self, concept: dict) -> dict:
        """Return the schema document for a concept with a known parent."""
        head = {"$schema": DIALECT, "$id": _uri(concept)}
        body = _absolute(concept.get("schema") or {})
        if concept["class"] == "D":
            return head | self._variant(concept, body)
        if "wraps" in body:
            return head | {"$ref": body["wraps"]}
        described = {
            "title": concept["name"],
            "description": body.pop("description", concept["description"]),
        }
        if concept["class"] == "T":
            return head | described | body
        closed = {"type": "object", "additionalProperties": False}
        if _is_instance(concept):
            return head | described | closed | body
        return (
            head
            | described
            | closed
            | {
                "required": ["apiVersion", "kind", "metadata", "spec"],
                "properties": {
                    "apiVersion": {"const": API_VERSION},
                    "kind": {"const": concept["name"]},
                    "metadata": {"$ref": METADATA},
                    "spec": closed | body,
                },
            }
        )

    def parent_ref(self, concept: dict) -> str:
        """Return the URI of the schema that a discriminator specializes."""
        parent = self._concepts[concept["parent"]]
        wraps = (parent.get("schema") or {}).get("wraps")
        return wraps if wraps else _uri(parent)

    def member(self, parent_body: dict) -> str | None:
        """Return the member through which the parent admits variants."""
        properties = parent_body.get("properties", {})
        if "discriminator" in properties:
            return "discriminator"
        if "relation" in properties:
            return "relation"
        return None

    def parent_body(self, concept: dict, schemas: dict[str, dict]) -> dict:
        """Return the parent's spec schema, or its vocabulary fragment."""
        parent = self._concepts[concept["parent"]]
        wraps = (parent.get("schema") or {}).get("wraps")
        if wraps:
            schema = self._frozen.get(wraps, {})
        else:
            schema = schemas.get(_relative(parent), {})
        if _is_instance(parent):
            return schema
        return schema.get("properties", {}).get("spec", {})

    def admitted(self, concept: dict, schemas: dict[str, dict]) -> bool:
        """Say whether the parent's schema admits the discriminator."""
        body = self.parent_body(concept, schemas)
        member = self.member(body)
        if member == "discriminator":
            enum = body["properties"]["discriminator"].get("enum", [])
            return concept["name"] in enum
        return member == "relation" and concept["name"] in self._realized

    def _variant(self, concept: dict, overlay: dict) -> dict:
        """Return the parent's schema narrowed to one discriminator."""
        name = concept["name"]
        if name in self._realized:
            member, value = "relation", self._realized[name]
        else:
            member, value = "discriminator", name
        narrowed = {
            "properties": {
                member: {"const": value},
                **overlay.get("properties", {}),
            },
            "required": [member, *overlay.get("required", [])],
        }
        if not _is_instance(concept):
            narrowed = {"properties": {"spec": narrowed}}
        return {
            "title": name,
            "description": concept["description"],
            "allOf": [{"$ref": self.parent_ref(concept)}, narrowed],
        }


def _refs(node: Any) -> set[str]:
    """Return every ``$ref`` value inside a schema."""
    found: set[str] = set()
    if isinstance(node, dict):
        if isinstance(node.get("$ref"), str):
            found.add(node["$ref"])
        for value in node.values():
            found |= _refs(value)
    elif isinstance(node, list):
        for value in node:
            found |= _refs(value)
    return found


def _check_consumption(
    concepts: dict[str, dict],
    schemas: dict[str, dict],
    failures: set[tuple[str, str]],
) -> None:
    """Report T fragments that no definition-side P or C schema references."""
    consumed: set[str] = set()
    for concept in concepts.values():
        if concept["class"] in ("P", "C") and not _is_instance(concept):
            consumed |= _refs(schemas[_relative(concept)])
    for name, concept in concepts.items():
        if concept["class"] == "T" and _uri(concept) not in consumed:
            failures.add((UNCONSUMED, name))


def _check_discriminators(
    concepts: dict[str, dict],
    orphans: set[str],
    builder: _SchemaBuilder,
    schemas: dict[str, dict],
    frozen: dict[str, dict],
    fixtures_dir: Path,
    failures: set[tuple[str, str]],
) -> None:
    """Report discriminators that are not admitted or not proven."""
    resources = {**frozen, **{doc["$id"]: doc for doc in schemas.values()}}
    registry = Registry().with_resources(
        (uri, Resource.from_contents(doc, default_specification=DRAFT202012))
        for uri, doc in resources.items()
    )
    for name, concept in concepts.items():
        if concept["class"] != "D" or name in orphans:
            continue
        validator = Draft202012Validator(
            schemas[_relative(concept)], registry=registry
        )
        if not builder.admitted(concept, schemas) or not _proven(
            validator, fixtures_dir / name
        ):
            failures.add((UNCOVERED, name))


def _proven(validator: Draft202012Validator, folder: Path) -> bool:
    """Say whether positive fixtures pass and negative fixtures fail."""
    valid = sorted(folder.glob("valid-*.json"))
    invalid = sorted(folder.glob("invalid-*.json"))
    if not valid or not invalid:
        return False
    try:
        return all(
            validator.is_valid(_read_json(path)) for path in valid
        ) and not any(validator.is_valid(_read_json(path)) for path in invalid)
    except (ValueError, Unresolvable, SchemaError):
        return False


def _entry(concept: dict) -> dict:
    """Return the registry entry of one concept."""
    entry = {
        "name": concept["name"],
        "class": concept["class"],
        "side": concept.get("side"),
    }
    if "sideRule" in concept:
        entry["sideRule"] = concept["sideRule"]
    entry["description"] = concept.get("description")
    if concept["class"] == "D" and "parent" in concept:
        entry["parent"] = concept["parent"]
    if concept["class"] == "C":
        entry["parts"] = list(concept.get("parts") or [])
    relations = {
        (relation["type"], relation["as"])
        for relation in concept.get("relations", [])
    }
    entry["relations"] = [
        {"type": kind, "as": role} for kind, role in sorted(relations)
    ]
    entry["schema"] = {"form": _form(concept), "uri": _uri(concept)}
    return entry


def _paragraph(text: str) -> str:
    return textwrap.fill(text, width=80, break_long_words=False)


def _table(header: list[str], rows: list[list[str]]) -> str:
    lines = [header, ["---"] * len(header), *rows]
    return "\n".join("| " + " | ".join(line) + " |" for line in lines)


def _reference(registry: dict) -> str:
    """Return the generated reference page, ``docs/reference/ontology.md``."""
    concepts = sorted(
        registry["concepts"],
        key=lambda entry: (CLASSES.index(entry["class"]), entry["name"]),
    )
    concept_rows = [
        [
            entry["name"],
            entry["class"],
            entry["side"] or "",
            entry.get("parent") or ", ".join(entry.get("parts", [])) or "-",
            entry["schema"]["form"],
            entry["description"] or "",
        ]
        for entry in concepts
    ]
    relation_rows = [
        [
            rel["name"],
            rel.get("discriminator", "-"),
            rel["direction"],
            ", ".join(rel["subject"]),
            ", ".join(rel["target"]),
            ", ".join(rel.get("excluded", [])) or "-",
            rel["cardinality"],
            rel["inverse"],
            "yes" if rel["scope"] else "no",
        ]
        for rel in registry["relationTypes"]
    ]
    counts = ", ".join(
        f"{sum(1 for entry in concepts if entry['class'] == cls)} "
        f"{cls} ({CLASS_NAMES[cls]})"
        for cls in CLASSES
    )
    blocks = [
        "# Ontology reference",
        "<!-- Generated from ontology/source. Do not edit by hand. -->",
        _paragraph(
            f"This page lists the processkit ontology, version "
            f"{registry['ontologyVersion']}. It is generated from the same "
            f"source as the registry `ontology-registry.json` and the "
            f"concept schemas."
        ),
        "## Concepts",
        _paragraph(
            f"The ontology has {len(concepts)} concepts: {counts}. "
            f"processkit stores, validates, and serves concepts on the "
            f"definition side. Concepts on the instance side are vocabulary "
            f"that definitions may name; processkit does not store them."
        ),
        _paragraph(
            "Schema forms: `closed-schema` is a closed schema of a stored "
            "item, published under "
            f"`{BASE}concepts/`. `fragment` and `vocabulary-fragment` are "
            f"reusable sub-schemas, published under `{BASE}fragments/`. "
            'The column "Parent or parts" shows the parent primitive of a '
            "discriminator and the parts of a composition."
        ),
        _table(
            [
                "Concept",
                "Class",
                "Side",
                "Parent or parts",
                "Schema form",
                "Description",
            ],
            concept_rows,
        ),
        "## Relation types",
        _paragraph(
            "A relation is stored as a Binding that names its relation type "
            "in `spec.relation`. The endpoint `*` is any item on the "
            "definition side; `principal` is a user or a group."
        ),
        _table(
            [
                "Relation type",
                "Discriminator",
                "Direction",
                "Subject",
                "Target",
                "Excluded",
                "Cardinality",
                "Inverse",
                "Scope",
            ],
            relation_rows,
        ),
    ]
    return "\n\n".join(blocks) + "\n"
