"""Tests for the ontology generator (ontology@v1 registry and schemas)."""

from __future__ import annotations

import json
import shutil
from collections.abc import Callable, Iterator
from pathlib import Path

import pytest
import yaml
from jsonschema import Draft202012Validator
from referencing import Registry, Resource
from referencing.exceptions import Unresolvable

from tools.gen import ontology
from tools.gen.ontology import Output, generate, load_inventory

REPO = Path(__file__).resolve().parents[3]
SOURCE = REPO / "ontology" / "source"
SPEC = REPO / "docs" / "specs"
FIXTURES = REPO / "fixtures" / "discriminators"
BASE = "https://schemas.projectious.work/processkit/v1/"
SCALING = {"ART", "ValueStream", "ProgramIncrement", "WSJFEstimate"}
MIXING_KINDS = {"other-parent", "several", "foreign-field"}

pytestmark = pytest.mark.req(
    "PK-PROD-003",
    "PK-MODEL-001",
    "PK-MODEL-002",
    "PK-MODEL-005",
    "PK-MODEL-006",
    "PK-MODEL-051",
    "PK-MODEL-052",
    "PK-MODEL-053",
    "PK-MODEL-054",
    "PK-MODEL-055",
    "PK-MODEL-056",
    "PK-MODEL-058",
    "PK-MODEL-059",
    "PK-MODEL-060",
    "PK-MODEL-070",
)


@pytest.fixture(scope="module")
def out() -> Output:
    return generate(SOURCE, SPEC, FIXTURES)


@pytest.fixture(scope="module")
def inventory() -> dict:
    return load_inventory(SPEC)


@pytest.fixture(scope="module")
def interfaces() -> dict:
    path = SPEC / "ontology" / "v1" / "interfaces.yaml"
    return yaml.safe_load(path.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def entries(out: Output) -> dict[str, dict]:
    return {entry["name"]: entry for entry in out.registry["concepts"]}


@pytest.fixture(scope="module")
def registry(out: Output) -> Registry:
    documents = [
        json.loads(path.read_text(encoding="utf-8"))
        for path in sorted(SPEC.glob("*/v1/schemas/*.json"))
    ]
    documents.extend(out.schemas.values())
    return Registry().with_resources(
        (doc["$id"], Resource.from_contents(doc)) for doc in documents
    )


def read_concepts(source: Path = SOURCE) -> dict:
    return json.loads((source / "concepts.json").read_text(encoding="utf-8"))


def mutated(
    tmp_path: Path,
    change: Callable[[list[dict]], None] | None = None,
    relation_change: Callable[[list[dict]], None] | None = None,
    fixture_change: Callable[[Path], None] | None = None,
) -> Output:
    """Generate from a copy of the source after applying the changes."""
    source = tmp_path / "source"
    shutil.copytree(SOURCE, source)
    fixtures = FIXTURES
    if change is not None:
        document = read_concepts(source)
        change(document["concepts"])
        (source / "concepts.json").write_text(
            json.dumps(document), encoding="utf-8"
        )
    if relation_change is not None:
        path = source / "relation-types.json"
        document = json.loads(path.read_text(encoding="utf-8"))
        relation_change(document["relationTypes"])
        path.write_text(json.dumps(document), encoding="utf-8")
    if fixture_change is not None:
        fixtures = tmp_path / "fixtures"
        shutil.copytree(FIXTURES, fixtures)
        fixture_change(fixtures)
    return generate(source, SPEC, fixtures)


def concept(concepts: list[dict], name: str) -> dict:
    return next(item for item in concepts if item["name"] == name)


def walk(node: object) -> Iterator[dict]:
    """Yield every object of a JSON value, depth first."""
    if isinstance(node, dict):
        yield node
        for value in node.values():
            yield from walk(value)
    elif isinstance(node, list):
        for value in node:
            yield from walk(value)


CONDITIONAL = {"dependentSchemas", "if", "then", "else", "not"}


def unconditional(node: object) -> Iterator[dict]:
    """Yield the objects of a schema that apply to every instance."""
    if isinstance(node, dict):
        yield node
        for key, value in node.items():
            if key not in CONDITIONAL:
                yield from unconditional(value)
    elif isinstance(node, list):
        for value in node:
            yield from unconditional(value)


def refs(schema: dict) -> set[str]:
    return {
        node["$ref"]
        for node in walk(schema)
        if isinstance(node.get("$ref"), str)
    }


# --- the published output ------------------------------------------------


def test_real_source_generates_without_failures(out: Output) -> None:
    assert out.failures == []


def test_registry_validates_against_frozen_schema(out: Output) -> None:
    path = SPEC / "ontology" / "v1" / "schemas"
    schema = json.loads(
        (path / "ontology-registry.schema.json").read_text(encoding="utf-8")
    )
    errors = list(Draft202012Validator(schema).iter_errors(out.registry))
    assert errors == []
    assert out.registry["ontologyVersion"] == "1.0.0"
    assert list(out.registry) == [
        "ontologyVersion",
        "concepts",
        "relationTypes",
    ]


def test_ontology_version_is_passed_through() -> None:
    result = generate(SOURCE, SPEC, FIXTURES, ontology_version="1.2.3")
    assert result.registry["ontologyVersion"] == "1.2.3"


def test_registry_counts_and_order(out: Output) -> None:
    concepts = out.registry["concepts"]
    names = [entry["name"] for entry in concepts]
    assert len(concepts) == 90
    assert names == sorted(names)
    assert len(set(names)) == 90
    by_class = {
        cls: sum(1 for entry in concepts if entry["class"] == cls)
        for cls in "TPDC"
    }
    assert by_class == {"T": 20, "P": 22, "D": 24, "C": 24}
    sides = [entry["side"] for entry in concepts]
    assert sides.count("definition") == 68
    assert sides.count("instance") == 22
    relation_names = [rel["name"] for rel in out.registry["relationTypes"]]
    assert relation_names == sorted(relation_names)


def test_inventory_shape(inventory: dict) -> None:
    classes = inventory["classes"]
    assert {cls: len(names) for cls, names in classes.items()} == {
        "T": 20,
        "P": 22,
        "D": 24,
        "C": 24,
    }
    assert len(inventory["sides"]) == 90
    assert inventory["sides"]["WorkItem"] == "instance"
    assert inventory["sides"]["Risk"] == "instance"
    assert inventory["sides"]["Team"] == "definition"
    assert inventory["parents"]["Team"] == "Container"
    assert len(inventory["parents"]) == 24
    assert set(inventory["sideRules"]) == {"Artifact", "Actor"}
    assert set(inventory["scaling"]) == SCALING


def test_names_classes_and_sides_equal_inventory(
    entries: dict[str, dict], inventory: dict
) -> None:
    expected = {
        name: cls
        for cls, names in inventory["classes"].items()
        for name in names
    }
    assert {name: e["class"] for name, e in entries.items()} == expected
    assert {name: e["side"] for name, e in entries.items()} == (
        inventory["sides"]
    )
    for entry in entries.values():
        if entry["class"] == "T":
            assert entry["side"] == "definition"
        if entry["class"] == "D":
            assert entry["side"] == entries[entry["parent"]]["side"]


def test_side_rules_come_from_inventory(
    entries: dict[str, dict], inventory: dict
) -> None:
    with_rule = {
        name: entry["sideRule"]
        for name, entry in entries.items()
        if "sideRule" in entry
    }
    assert with_rule == inventory["sideRules"]


def test_schema_form_and_uri_per_class_and_side(
    out: Output, entries: dict[str, dict]
) -> None:
    for name, entry in entries.items():
        if entry["class"] == "T":
            form, folder = "fragment", "fragments"
        elif entry["side"] == "instance":
            form, folder = "vocabulary-fragment", "fragments"
        else:
            form, folder = "closed-schema", "concepts"
        relative = f"{folder}/{name}.schema.json"
        assert entry["schema"] == {"form": form, "uri": BASE + relative}
        assert out.schemas[relative]["$id"] == BASE + relative
    assert len(out.schemas) == 90
    assert entries["Container"]["schema"]["form"] == "closed-schema"
    assert entries["WorkItem"]["schema"]["form"] == "vocabulary-fragment"


def test_parents_parts_and_descriptions(
    entries: dict[str, dict], inventory: dict
) -> None:
    for name, entry in entries.items():
        assert 1 <= len(entry["description"]) <= 600
        assert ("parent" in entry) == (entry["class"] == "D")
        assert ("parts" in entry) == (entry["class"] == "C")
        if entry["class"] == "D":
            assert entry["parent"] == inventory["parents"][name]
            assert entries[entry["parent"]]["class"] == "P"
        if entry["class"] == "C":
            assert entry["parts"]
            assert set(entry["parts"]) <= set(entries)
            assert name not in entry["parts"]


def test_relation_types_equal_interfaces(out: Output, interfaces: dict) -> None:
    expected = [
        {key: value for key, value in item.items() if key != "constraint"}
        for item in interfaces["relations"]["types"]
    ]
    expected.sort(key=lambda item: item["name"])
    assert out.registry["relationTypes"] == expected
    assert len(expected) == 8


def test_concept_relations_name_known_types(
    out: Output, entries: dict[str, dict]
) -> None:
    known = {rel["name"] for rel in out.registry["relationTypes"]}
    for entry in entries.values():
        assert {rel["type"] for rel in entry["relations"]} <= known
    assert {"type": "hierarchy", "as": "subject"} in entries["Team"][
        "relations"
    ]


def test_source_is_marked_as_agent_proposal() -> None:
    assert read_concepts()["basis"] == (
        "agent-proposal (N-08): descriptions and schemas without a frozen "
        "source await owner sign-off"
    )


# --- schemas -------------------------------------------------------------


def test_every_schema_is_a_valid_2020_12_schema(out: Output) -> None:
    for relative, schema in out.schemas.items():
        assert schema["$schema"] == (
            "https://json-schema.org/draft/2020-12/schema"
        ), relative
        assert schema["$id"] == BASE + relative
        Draft202012Validator.check_schema(schema)


def test_every_ref_resolves_offline(out: Output, registry: Registry) -> None:
    unresolved = []
    for relative, schema in out.schemas.items():
        resolver = registry.resolver(base_uri=schema["$id"])
        for ref in sorted(refs(schema)):
            try:
                resolver.lookup(ref)
            except Unresolvable:
                unresolved.append((relative, ref))
    assert unresolved == []


def test_definition_schemas_are_closed_envelopes(
    out: Output, entries: dict[str, dict]
) -> None:
    wrapped = 0
    for name, entry in entries.items():
        if entry["schema"]["form"] != "closed-schema":
            continue
        schema = out.schemas[f"concepts/{name}.schema.json"]
        if entry["class"] == "D":
            assert schema["allOf"][0]["$ref"].startswith(BASE)
            continue
        if "$ref" in schema:
            wrapped += 1
            assert set(schema) == {"$schema", "$id", "$ref"}
            continue
        assert schema["type"] == "object"
        assert schema["additionalProperties"] is False
        assert set(schema["required"]) == {
            "apiVersion",
            "kind",
            "metadata",
            "spec",
        }
        properties = schema["properties"]
        assert properties["apiVersion"] == {
            "const": "processkit.projectious.work/v1"
        }
        assert properties["kind"] == {"const": name}
        assert properties["metadata"] == {
            "$ref": BASE + "resource-metadata.schema.json"
        }
        assert properties["spec"]["type"] == "object"
        assert properties["spec"]["additionalProperties"] is False
    assert wrapped == 6


def test_frozen_schemas_are_wrapped(out: Output) -> None:
    expected = {
        "Container": "container",
        "Role": "role",
        "Binding": "binding",
        "Skill": "skill",
        "ProcessSpecification": "process-specification",
        "DecisionRecord": "decision-record",
    }
    for name, stem in expected.items():
        schema = out.schemas[f"concepts/{name}.schema.json"]
        assert schema["$ref"] == f"{BASE}{stem}.schema.json"


def test_instance_concepts_have_no_envelope(
    out: Output, entries: dict[str, dict]
) -> None:
    for name, entry in entries.items():
        if entry["side"] != "instance":
            continue
        assert f"concepts/{name}.schema.json" not in out.schemas
        schema = out.schemas[f"fragments/{name}.schema.json"]
        text = json.dumps(schema)
        assert "apiVersion" not in text
        assert "resource-metadata" not in text


def test_every_foundational_fragment_is_consumed(
    out: Output, entries: dict[str, dict]
) -> None:
    consumed: set[str] = set()
    for name, entry in entries.items():
        if entry["class"] in "PC" and entry["side"] == "definition":
            consumed |= refs(out.schemas[f"concepts/{name}.schema.json"])
    for name, entry in entries.items():
        if entry["class"] == "T":
            assert entry["schema"]["uri"] in consumed, name


def test_parents_admit_their_discriminators(
    out: Output, inventory: dict
) -> None:
    by_parent: dict[str, set[str]] = {}
    for name, parent in inventory["parents"].items():
        by_parent.setdefault(parent, set()).add(name)
    location = out.schemas["concepts/Location.schema.json"]
    capability = out.schemas["concepts/Capability.schema.json"]
    proposition = out.schemas["fragments/Proposition.schema.json"]
    for parent, spec in (
        ("Location", location["properties"]["spec"]),
        ("Capability", capability["properties"]["spec"]),
        ("Proposition", proposition),
    ):
        admitted = set(spec["properties"]["discriminator"]["enum"])
        assert admitted == by_parent[parent]
    realized = {
        rel["discriminator"]
        for rel in out.registry["relationTypes"]
        if "discriminator" in rel
    }
    assert realized == by_parent["Binding"]


def test_scaling_concepts_are_never_required(
    out: Output, entries: dict[str, dict]
) -> None:
    for relative, schema in out.schemas.items():
        own = relative.split("/")[1].removesuffix(".schema.json")
        if own in SCALING:
            continue
        for node in unconditional(schema):
            required = node.get("required")
            if isinstance(required, list):
                assert not SCALING & set(required), relative
            assert node.get("const") not in SCALING, relative
            enum = node.get("enum")
            if isinstance(enum, list):
                assert not set(enum) <= SCALING, relative
    for name, entry in entries.items():
        if entry["side"] == "definition" and name not in SCALING:
            assert not SCALING & set(entry.get("parts", [])), name
            assert entry.get("parent") not in SCALING


# --- fixtures ------------------------------------------------------------


def discriminator_schema(out: Output, entry: dict) -> dict:
    folder = "concepts" if entry["side"] == "definition" else "fragments"
    return out.schemas[f"{folder}/{entry['name']}.schema.json"]


def fixture_paths(name: str, prefix: str) -> list[Path]:
    return sorted((FIXTURES / name).glob(f"{prefix}-*.json"))


def test_fixture_directories_match_the_discriminators(
    inventory: dict,
) -> None:
    found = {path.name for path in FIXTURES.iterdir() if path.is_dir()}
    assert found == set(inventory["classes"]["D"])


def test_fixture_files_are_canonical_json() -> None:
    for path in sorted(FIXTURES.glob("*/*.json")):
        text = path.read_text(encoding="utf-8")
        value = json.loads(text)
        canonical = json.dumps(
            value, ensure_ascii=False, indent=2, sort_keys=True
        )
        assert text == canonical + "\n", path


def test_positive_fixtures_pass_and_negative_fixtures_fail(
    out: Output, entries: dict[str, dict], registry: Registry
) -> None:
    for name, entry in entries.items():
        if entry["class"] != "D":
            continue
        validator = Draft202012Validator(
            discriminator_schema(out, entry), registry=registry
        )
        valid = fixture_paths(name, "valid")
        invalid = fixture_paths(name, "invalid")
        assert valid and valid[0].name == "valid-1.json", name
        assert invalid and invalid[0].name == "invalid-1.json", name
        for path in valid:
            item = json.loads(path.read_text(encoding="utf-8"))
            assert list(validator.iter_errors(item)) == [], path
        for path in invalid:
            item = json.loads(path.read_text(encoding="utf-8"))
            assert not validator.is_valid(item), path


def mixing_kind(
    item: dict, entry: dict, out: Output, source: dict[str, dict]
) -> str | None:
    """Classify the invalid mixing that a negative fixture shows."""
    body = item.get("spec", item)
    by_relation = {
        rel["name"]: rel["discriminator"]
        for rel in out.registry["relationTypes"]
        if "discriminator" in rel
    }
    named: list[str] = []
    for member in ("discriminator", "relation"):
        value = body.get(member, [])
        for one in value if isinstance(value, list) else [value]:
            named.append(by_relation.get(one, one))
    parents = {
        name: concept["parent"]
        for name, concept in source.items()
        if concept["class"] == "D"
    }
    if any(parents.get(one) != entry["parent"] for one in named):
        return "other-parent"
    if len(named) > 1:
        return "several"
    own = set(source[entry["name"]].get("schema", {}).get("required", []))
    for name, parent in parents.items():
        if parent != entry["parent"] or name == entry["name"]:
            continue
        theirs = set(source[name].get("schema", {}).get("required", []))
        if (theirs - own) & set(body):
            return "foreign-field"
    return None


def test_negative_fixtures_show_all_kinds_of_invalid_mixing(
    out: Output, entries: dict[str, dict]
) -> None:
    source = {item["name"]: item for item in read_concepts()["concepts"]}
    seen: set[str] = set()
    for name, entry in entries.items():
        if entry["class"] != "D":
            continue
        for path in fixture_paths(name, "invalid"):
            item = json.loads(path.read_text(encoding="utf-8"))
            kind = mixing_kind(item, entry, out, source)
            assert kind in MIXING_KINDS, path
            seen.add(kind)
    assert seen == MIXING_KINDS


# --- reference documentation and determinism ------------------------------


def test_reference_lists_every_concept_and_relation_type(
    out: Output, entries: dict[str, dict]
) -> None:
    lines = out.reference_md.splitlines()
    assert out.reference_md.endswith("\n")
    assert not out.reference_md.endswith("\n\n")
    rows = [line for line in lines if line.startswith("| ")]
    for name in entries:
        assert any(row.startswith(f"| {name} |") for row in rows), name
    for rel in out.registry["relationTypes"]:
        assert any(row.startswith(f"| {rel['name']} |") for row in rows)
    for line in lines:
        if not line.startswith("|"):
            assert len(line) <= 80, line


def test_generation_is_deterministic(out: Output) -> None:
    again = generate(SOURCE, SPEC, FIXTURES)
    assert again == out
    assert json.dumps(again.registry) == json.dumps(out.registry)
    assert json.dumps(again.schemas) == json.dumps(out.schemas)


def test_generation_does_not_depend_on_source_order(
    tmp_path: Path, out: Output
) -> None:
    def reverse(concepts: list[dict]) -> None:
        concepts.reverse()

    def reverse_relations(relation_types: list[dict]) -> None:
        relation_types.reverse()

    result = mutated(tmp_path, reverse, reverse_relations)
    assert result == out


def test_generate_writes_nothing(tmp_path: Path) -> None:
    source = tmp_path / "source"
    fixtures = tmp_path / "fixtures"
    shutil.copytree(SOURCE, source)
    shutil.copytree(FIXTURES, fixtures)
    before = sorted(str(path) for path in tmp_path.rglob("*"))
    generate(source, SPEC, fixtures)
    assert sorted(str(path) for path in tmp_path.rglob("*")) == before


# --- generation failures -------------------------------------------------


def test_unknown_class_fails(tmp_path: Path) -> None:
    def change(concepts: list[dict]) -> None:
        concept(concepts, "Team")["class"] = "X"

    result = mutated(tmp_path, change)
    assert ("ontology.gen.unknown-class", "Team") in result.failures


def test_duplicate_name_fails(tmp_path: Path) -> None:
    def change(concepts: list[dict]) -> None:
        concepts.append(dict(concept(concepts, "Policy")))

    result = mutated(tmp_path, change)
    assert ("ontology.gen.duplicate-name", "Policy") in result.failures
    assert result.failures.count(("ontology.gen.duplicate-name", "Policy")) == 1


def test_missing_parent_fails(tmp_path: Path) -> None:
    def change(concepts: list[dict]) -> None:
        concept(concepts, "Team")["parent"] = "Nowhere"
        del concept(concepts, "Site")["parent"]

    result = mutated(tmp_path, change)
    assert ("ontology.gen.missing-parent", "Team") in result.failures
    assert ("ontology.gen.missing-parent", "Site") in result.failures


def test_dependency_cycle_fails(tmp_path: Path) -> None:
    def change(concepts: list[dict]) -> None:
        concept(concepts, "ScopePlan")["parts"] = ["Roadmap"]

    result = mutated(tmp_path, change)
    assert ("ontology.gen.cycle", "Roadmap") in result.failures
    assert ("ontology.gen.cycle", "ScopePlan") in result.failures
    cycles = [name for code, name in result.failures if code.endswith("cycle")]
    assert cycles == ["Roadmap", "ScopePlan"]


def test_unconsumed_foundational_fails(tmp_path: Path) -> None:
    def change(concepts: list[dict]) -> None:
        for item in concepts:
            properties = item.get("schema", {}).get("properties", {})
            for key in list(properties):
                if "fragments/Cardinality." in json.dumps(properties[key]):
                    del properties[key]

    result = mutated(tmp_path, change)
    assert result.failures == [
        ("ontology.gen.unconsumed-foundational", "Cardinality")
    ]


def test_parent_not_admitting_a_discriminator_fails(tmp_path: Path) -> None:
    def change(concepts: list[dict]) -> None:
        properties = concept(concepts, "Location")["schema"]["properties"]
        properties["discriminator"]["enum"].remove("Timezone")

    result = mutated(tmp_path, change)
    assert ("ontology.gen.uncovered-discriminator", "Timezone") in (
        result.failures
    )


def test_binding_discriminator_without_relation_type_fails(
    tmp_path: Path,
) -> None:
    def change(relation_types: list[dict]) -> None:
        for item in relation_types:
            if item["name"] == "dependency":
                del item["discriminator"]

    result = mutated(tmp_path, relation_change=change)
    assert result.failures == [
        ("ontology.gen.uncovered-discriminator", "Dependency")
    ]


@pytest.mark.parametrize("prefix", ["valid", "invalid"])
def test_missing_fixture_fails(tmp_path: Path, prefix: str) -> None:
    def change(fixtures: Path) -> None:
        for path in (fixtures / "Team").glob(f"{prefix}-*.json"):
            path.unlink()

    result = mutated(tmp_path, fixture_change=change)
    assert result.failures == [("ontology.gen.uncovered-discriminator", "Team")]


def test_missing_fixture_directory_fails(tmp_path: Path) -> None:
    def change(fixtures: Path) -> None:
        shutil.rmtree(fixtures / "Risk")

    result = mutated(tmp_path, fixture_change=change)
    assert result.failures == [("ontology.gen.uncovered-discriminator", "Risk")]


def test_failing_positive_fixture_fails(tmp_path: Path) -> None:
    def change(fixtures: Path) -> None:
        shutil.copy(
            fixtures / "Coordinate" / "invalid-1.json",
            fixtures / "Coordinate" / "valid-2.json",
        )

    result = mutated(tmp_path, fixture_change=change)
    assert result.failures == [
        ("ontology.gen.uncovered-discriminator", "Coordinate")
    ]


def test_passing_negative_fixture_fails(tmp_path: Path) -> None:
    def change(fixtures: Path) -> None:
        shutil.copy(
            fixtures / "Belief" / "valid-1.json",
            fixtures / "Belief" / "invalid-2.json",
        )

    result = mutated(tmp_path, fixture_change=change)
    assert result.failures == [
        ("ontology.gen.uncovered-discriminator", "Belief")
    ]


def test_unresolved_part_fails(tmp_path: Path) -> None:
    def change(concepts: list[dict]) -> None:
        concept(concepts, "Roadmap")["parts"].append("Nope")
        concept(concepts, "Service")["parts"] = []

    result = mutated(tmp_path, change)
    assert ("ontology.gen.unresolved-part", "Roadmap") in result.failures
    assert ("ontology.gen.unresolved-part", "Service") in result.failures


def test_missing_inventory_concept_fails(tmp_path: Path) -> None:
    def change(concepts: list[dict]) -> None:
        concepts.remove(concept(concepts, "Command"))

    result = mutated(tmp_path, change)
    assert result.failures == [("ontology.gen.inventory-incomplete", "Command")]
    assert len(result.registry["concepts"]) == 89


def test_side_contradicting_the_inventory_fails(tmp_path: Path) -> None:
    def change(concepts: list[dict]) -> None:
        concept(concepts, "Policy")["side"] = "instance"

    result = mutated(tmp_path, change)
    assert ("ontology.gen.inventory-incomplete", "Policy") in result.failures


def test_class_contradicting_the_inventory_fails(tmp_path: Path) -> None:
    def change(concepts: list[dict]) -> None:
        item = concept(concepts, "Resource")
        item["class"] = "C"
        item["parts"] = ["Policy"]

    result = mutated(tmp_path, change)
    assert ("ontology.gen.inventory-incomplete", "Resource") in (
        result.failures
    )


def test_failures_are_sorted_and_collected_together(tmp_path: Path) -> None:
    def change(concepts: list[dict]) -> None:
        concept(concepts, "Team")["class"] = "X"
        concept(concepts, "Roadmap")["parts"].append("Nope")
        concepts.remove(concept(concepts, "Note"))

    result = mutated(tmp_path, change)
    assert result.failures == sorted(result.failures)
    codes = {code for code, _ in result.failures}
    assert {
        "ontology.gen.unknown-class",
        "ontology.gen.unresolved-part",
        "ontology.gen.inventory-incomplete",
    } <= codes


def test_failure_codes_are_those_of_the_interface_catalog(
    interfaces: dict,
) -> None:
    listed = {
        item["code"] for item in interfaces["generation"]["failure_conditions"]
    }
    assert set(ontology.FAILURE_CODES) == listed - {"ontology.gen.drift"}
