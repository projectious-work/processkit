"""ontology@v1 J1 and J9: the published registry through the CLI."""

from __future__ import annotations

import re

import pytest

import helpers_part1 as h

ONT = h.interfaces("ontology")
INV = ONT["inventory"]
BY_PARENT = INV["D"]["by_parent"]
D_NAMES = [n for names in BY_PARENT.values() for n in names]
PARENT_OF = {n: p for p, names in BY_PARENT.items() for n in names}
CLASS_OF = {
    **{n: "T" for n in INV["T"]["concepts"]},
    **{n: "P" for n in INV["P"]["concepts"]},
    **{n: "D" for n in D_NAMES},
    **{n: "C" for n in INV["C"]["concepts"]},
}
INSTANCE = (
    set(INV["P"]["instance"])
    | set(INV["D"]["instance"])
    | set(INV["C"]["instance"])
)
SIDE_OF = {
    n: ("instance" if n in INSTANCE else "definition") for n in CLASS_OF
}
BASE = "https://schemas.projectious.work/processkit/v1/"


@pytest.fixture
def gov(cli, git, repo):
    return h.governing(cli, git, repo)


@pytest.fixture
def registry(cli, gov):
    result = cli("api-resources", "-o", "json", cwd=gov)
    doc = h.assert_ok(result)
    assert doc["command"] == "api-resources"
    h.assert_schema(doc, "cli", "result-envelope.schema.json")
    return doc["data"]


@pytest.mark.req("PK-MODEL-005")
def test_inventory_fixture_is_the_frozen_one():
    """Guards the test data: the catalog lists 20 T, 22 P, 24 D, 24 C."""
    assert len(INV["T"]["concepts"]) == 20
    assert len(INV["P"]["concepts"]) == 22
    assert len(D_NAMES) == 24
    assert len(INV["C"]["concepts"]) == 24
    assert len(CLASS_OF) == 90
    sides = list(SIDE_OF.values())
    assert sides.count("definition") == 68
    assert sides.count("instance") == 22


@pytest.mark.req("PK-MODEL-055", "PK-MODEL-001", "ontology/J1")
def test_version_reports_ontology_version(cli, tmp_path):
    result = cli("version", "-o", "json", cwd=tmp_path)
    doc = h.assert_ok(result)
    assert doc["data"]["ontologyVersion"] == "1.0.0"


@pytest.mark.req("PK-MODEL-055", "PK-MODEL-057", "PK-MODEL-001",
                 "ontology/J1")
def test_registry_validates_and_carries_version(registry):
    h.assert_schema(registry, "ontology", "ontology-registry.schema.json")
    assert registry["ontologyVersion"] == "1.0.0"
    assert set(registry) == {"ontologyVersion", "concepts",
                             "relationTypes"}


@pytest.mark.req("PK-MODEL-005", "PK-MODEL-002", "PK-MODEL-055",
                 "PK-PROD-003", "ontology/J1")
def test_registry_lists_exactly_the_90_inventory_concepts(registry):
    concepts = registry["concepts"]
    names = [c["name"] for c in concepts]
    assert len(names) == 90
    assert names == sorted(names), "concepts are sorted by code point"
    assert set(names) == set(CLASS_OF)
    by_class = {k: 0 for k in "TPDC"}
    for concept in concepts:
        assert concept["class"] == CLASS_OF[concept["name"]], concept
        by_class[concept["class"]] += 1
        assert concept["side"] in ("definition", "instance")
        assert 1 <= len(concept["description"]) <= 600
    assert by_class == {"T": 20, "P": 22, "D": 24, "C": 24}


@pytest.mark.req("PK-MODEL-056", "PK-MODEL-002", "ontology/J1")
def test_every_concept_has_the_side_of_the_inventory(registry):
    sides = {c["name"]: c["side"] for c in registry["concepts"]}
    assert sides == SIDE_OF
    values = list(sides.values())
    assert values.count("definition") == 68
    assert values.count("instance") == 22
    by_name = {c["name"]: c for c in registry["concepts"]}
    for concept in registry["concepts"]:
        if concept["class"] == "T":
            assert concept["side"] == "definition"
        if concept["class"] == "D":
            parent = by_name[concept["parent"]]
            assert concept["side"] == parent["side"], concept["name"]


@pytest.mark.req("PK-MODEL-001", "PK-MODEL-056", "ontology/J1")
def test_parent_and_parts_are_present_exactly_where_required(registry):
    for concept in registry["concepts"]:
        name = concept["name"]
        if concept["class"] == "D":
            assert concept["parent"] == PARENT_OF[name], name
        else:
            assert "parent" not in concept, name
        if concept["class"] == "C":
            assert concept["parts"], name
        else:
            assert "parts" not in concept, name


@pytest.mark.req("PK-MODEL-054", "PK-MODEL-056", "PK-MODEL-001",
                 "ontology/J1")
def test_schema_form_follows_class_and_side(registry):
    for concept in registry["concepts"]:
        name = concept["name"]
        form = concept["schema"]["form"]
        uri = concept["schema"]["uri"]
        if concept["class"] == "T":
            assert form == "fragment", name
            assert uri == f"{BASE}fragments/{name}.schema.json"
        elif concept["side"] == "definition":
            assert form == "closed-schema", name
            assert uri == f"{BASE}concepts/{name}.schema.json"
        else:
            assert form == "vocabulary-fragment", name
            assert uri == f"{BASE}fragments/{name}.schema.json"


@pytest.mark.req("PK-MODEL-070", "PK-MODEL-020", "PK-MODEL-055",
                 "ontology/J1")
def test_registry_ships_the_eight_relation_types(registry):
    expected = {t["name"]: t for t in ONT["relations"]["types"]}
    assert len(expected) == 8
    found = registry["relationTypes"]
    names = [t["name"] for t in found]
    assert names == sorted(names)
    assert set(names) == set(expected)
    members = ("discriminator", "direction", "subject", "target",
               "excluded", "cardinality", "inverse", "scope",
               "semanticsOwner")
    for entry in found:
        want = expected[entry["name"]]
        for member in members:
            if member in want:
                assert entry[member] == want[member], (
                    entry["name"], member)
        for member in ("direction", "subject", "target", "cardinality",
                       "inverse", "scope"):
            assert member in entry, (entry["name"], member)


@pytest.mark.req("PK-MODEL-057", "PK-MODEL-054", "PK-PROD-003",
                 "ontology/J1")
def test_explain_container_and_workitem(cli, gov, registry):
    by_name = {c["name"]: c for c in registry["concepts"]}
    result = cli("explain", "Container", "-o", "json", cwd=gov)
    doc = h.assert_ok(result)
    assert doc["command"] == "explain"
    container = doc["data"]
    assert container["name"] == "Container"
    assert container["side"] == "definition"
    assert container["schema"]["form"] == "closed-schema"
    assert container == by_name["Container"]
    h.assert_schema(container, "ontology",
                    "ontology-registry.schema.json", "/$defs/concept")

    result = cli("explain", "WorkItem", "-o", "json", cwd=gov)
    work_item = h.assert_ok(result)["data"]
    assert work_item["name"] == "WorkItem"
    assert work_item["side"] == "instance"
    assert work_item["schema"]["form"] == "vocabulary-fragment"
    assert work_item == by_name["WorkItem"]


@pytest.mark.req("PK-MODEL-057", "ontology/J1")
@pytest.mark.parametrize(
    ("operand", "concept"),
    [
        ("container", "Container"),
        ("CONTAINER", "Container"),
        ("workitem", "WorkItem"),
        ("wsjfestimate", "WSJFEstimate"),
        ("statemachine", "StateMachine"),
        # a kind's plural and short name (cli@v1 type_names)
        ("containers", "Container"),
        ("ctr", "Container"),
        ("CTR", "Container"),
    ],
)
def test_explain_resolves_type_without_regard_to_case(
    cli, gov, operand, concept
):
    result = cli("explain", operand, "-o", "json", cwd=gov)
    assert h.assert_ok(result)["data"]["name"] == concept


@pytest.mark.req("PK-MODEL-057", "PK-MODEL-061", "ontology/J1")
def test_explain_unknown_concept_fails(cli, gov):
    result = cli("explain", "NoSuchConcept", "-o", "json", cwd=gov)
    h.assert_diag(result, "ontology.unknown-concept",
                  exit_code=h.EXIT_USAGE)
    doc = h.envelope(result)
    assert doc["outcome"] == "failed"
    assert not doc["data"]


@pytest.mark.req("PK-MODEL-006", "ontology/J9")
def test_scaling_framework_concepts_are_published(registry):
    names = {c["name"] for c in registry["concepts"]}
    assert {"ART", "ValueStream", "ProgramIncrement",
            "WSJFEstimate"} <= names


@pytest.mark.req("PK-PROD-003", "PK-MODEL-002", "ontology/J1")
@pytest.mark.parametrize("name", ["WorkItem", "Event", "LogEntry"])
def test_instance_concepts_remain_vocabulary(registry, name):
    entry = next(c for c in registry["concepts"] if c["name"] == name)
    assert entry["side"] == "instance"
    assert entry["schema"]["form"] == "vocabulary-fragment"


@pytest.mark.req("PK-MODEL-006", "ontology/J9")
def test_templates_of_every_kind_need_no_scaling_concept(
    cli, git, gov
):
    """J9 step 1: one item of every content kind from its template."""
    for kind, name in [
        ("Standard", "one-standard"),
        ("ProcessSpecification", "one-process"),
        ("Skill", "one-skill"),
        ("MCPServer", "one-server"),
        ("DecisionRecord", "one-decision"),
    ]:
        result = cli("create", kind, name, "-o", "json", cwd=gov)
        h.assert_ok(result)
    h.assert_ok(cli("validate", "-o", "json", cwd=gov))
    for path, data in h.repo_files(gov).items():
        if not path.startswith("context/"):
            continue
        text = data.decode("utf-8")
        for word in ("ART", "ValueStream", "ProgramIncrement",
                     "WSJFEstimate"):
            assert not re.search(rf"\b{word}\b", text), (path, word)


@pytest.mark.req("PK-MODEL-006", "PK-MODEL-046", "ontology/J9")
def test_scaling_framework_concepts_are_usable(cli, gov):
    """J9 step 2: an ART Container and WSJFEstimate as vocabulary."""
    h.write_item(gov, h.container("release-train", discriminator="ART"))
    process = h.process_spec("prioritization")
    process["spec"]["stateMachine"]["states"][0]["description"] = (
        "Each feature carries a WSJFEstimate before it is ranked."
    )
    h.write_item(gov, process)
    h.assert_ok(cli("validate", "-o", "json", cwd=gov))
