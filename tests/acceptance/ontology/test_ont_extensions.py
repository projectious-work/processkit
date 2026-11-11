"""ontology@v1 J8: ontology extensions (local part).

J8 steps 6 and 7 need an inheriting repository and are deferred to
PK1-P4 (DEFERRED-part1.md).
"""

from __future__ import annotations

import pytest

import helpers_part1 as h

EXT = "context/ontology/extensions/incident-management.json"

ESCALATES = {
    "name": "escalates-to",
    "direction": "directed",
    "subject": ["*"],
    "target": ["*"],
    "cardinality": "many-to-many",
    "inverse": "escalated-from",
    "scope": False,
}


def base_extension() -> dict:
    """J8 step 1: the catalog example plus one relation type."""
    item = h.extension()
    item["spec"]["relationTypes"] = [h.clone(ESCALATES)]
    return item


@pytest.fixture
def gov(cli, git, repo):
    h.governing(cli, git, repo)
    h.write_item(repo, base_extension())
    git.commit_all(repo, "add extension")
    return repo


def validate(cli, repo):
    return cli("validate", "-o", "json", cwd=repo)


def rewrite(repo, change) -> None:
    item = base_extension()
    change(item)
    h.write_item(repo, item)


@pytest.mark.req("PK-MODEL-040", "PK-MODEL-072", "ontology/J8")
def test_fixture_matches_the_published_metaschema():
    h.assert_schema(base_extension(), "ontology",
                    "ontology-extension.schema.json")


@pytest.mark.req("PK-MODEL-040", "PK-MODEL-057", "PK-MODEL-072",
                 "ontology/J8")
def test_extension_concept_is_explained_with_its_namespace(cli, gov):
    h.assert_ok(validate(cli, gov))
    result = cli("explain", "Incident", "-o", "json", cwd=gov)
    entry = h.assert_ok(result)["data"]
    assert entry["name"] == "Incident"
    assert entry["class"] == "C"
    assert entry["side"] == "instance"
    assert entry["parts"] == ["WorkItem", "Service"]
    assert entry["namespace"] == "example.com"
    assert entry["namespaceOwner"] == "Platform team"
    assert entry["extension"] == "OntologyExtension/incident-management"
    h.assert_schema(entry, "ontology", "ontology-registry.schema.json",
                    "/$defs/concept")


@pytest.mark.req("PK-MODEL-057", "PK-MODEL-040", "ontology/J8")
def test_api_resources_adds_extension_entries(cli, gov):
    data = h.assert_ok(cli("api-resources", "-o", "json", cwd=gov))[
        "data"]
    h.assert_schema(data, "ontology", "ontology-registry.schema.json")
    names = [c["name"] for c in data["concepts"]]
    assert len(names) == 91
    assert names == sorted(names)
    assert "Incident" in names
    published = [c for c in data["concepts"] if "namespace" not in c]
    assert len(published) == 90

    relations = [t["name"] for t in data["relationTypes"]]
    assert relations == sorted(relations)
    assert len(relations) == 9
    added = next(t for t in data["relationTypes"]
                 if t["name"] == "escalates-to")
    assert added["namespace"] == "example.com"
    assert added["namespaceOwner"] == "Platform team"
    assert added["extension"] == "OntologyExtension/incident-management"
    for member, value in ESCALATES.items():
        assert added[member] == value


@pytest.mark.req("PK-MODEL-040", "PK-MODEL-061", "ontology/J8")
def test_missing_namespace_owner_fails(cli, gov):
    rewrite(gov, lambda item: item["spec"].pop("namespaceOwner"))
    h.assert_diag(validate(cli, gov),
                  "ontology.extension-missing-owner", file=EXT)


@pytest.mark.req("PK-MODEL-057", "PK-MODEL-040")
def test_invalid_extension_adds_nothing_to_the_registry(cli, gov):
    rewrite(gov, lambda item: item["spec"].pop("namespaceOwner"))
    result = cli("explain", "Incident", "-o", "json", cwd=gov)
    h.assert_diag(result, "ontology.unknown-concept",
                  exit_code=h.EXIT_USAGE)
    data = h.envelope(cli("api-resources", "-o", "json", cwd=gov))[
        "data"]
    assert "Incident" not in [c["name"] for c in data["concepts"]]
    assert len(data["concepts"]) == 90


@pytest.mark.req("PK-MODEL-041", "PK-MODEL-073", "PK-MODEL-061",
                 "ontology/J8")
@pytest.mark.parametrize("name", ["CONTAINER", "Container", "Workitem"])
def test_extension_must_not_redefine_a_published_concept(
    cli, gov, name
):
    """J8 step 3. The journey writes the name `container`; the
    metaschema requires PascalCase, so case variants that satisfy it
    are used (comparison is without regard to ASCII case)."""
    def change(item):
        concept = h.clone(item["spec"]["concepts"][0])
        concept["name"] = name
        item["spec"]["concepts"].append(concept)

    rewrite(gov, change)
    h.assert_diag(validate(cli, gov),
                  "ontology.extension-redefines-concept", file=EXT)


@pytest.mark.req("PK-MODEL-073", "PK-MODEL-061")
def test_extension_must_not_redefine_a_published_relation_type(
    cli, gov
):
    def change(item):
        relation = h.clone(ESCALATES)
        relation["name"] = "dependency"
        item["spec"]["relationTypes"].append(relation)

    rewrite(gov, change)
    h.assert_diag(validate(cli, gov),
                  "ontology.extension-redefines-concept", file=EXT)


@pytest.mark.req("PK-MODEL-013", "PK-MODEL-040", "PK-MODEL-061",
                 "ontology/J8")
@pytest.mark.parametrize(
    "namespace",
    ["processkit.projectious.work", "v0.processkit.projectious.work"],
)
def test_reserved_extension_namespace_fails(cli, gov, namespace):
    rewrite(gov, lambda item: item["spec"].update(namespace=namespace))
    h.assert_diag(validate(cli, gov), "ontology.reserved-key", file=EXT)


@pytest.mark.req("PK-MODEL-073", "PK-MODEL-061", "ontology/J8")
def test_two_extensions_adding_the_same_name_fail(cli, gov):
    other = h.extension("other")
    other["spec"]["namespace"] = "example.org"
    h.write_item(gov, other)
    h.assert_diag(validate(cli, gov),
                  "ontology.extension-duplicate-name")


@pytest.mark.req("PK-MODEL-072", "PK-MODEL-065", "PK-MODEL-061")
def test_extension_must_not_declare_a_namespace(cli, gov):
    h.write_item(gov, h.container("engineering"))
    rewrite(gov, lambda item: item["metadata"].update(
        namespace="engineering"))
    h.assert_diag(validate(cli, gov), "ontology.namespace-not-allowed",
                  file=EXT)


@pytest.mark.req("PK-MODEL-040", "PK-MODEL-072", "PK-MODEL-061")
def test_extension_that_adds_nothing_fails_the_metaschema(cli, gov):
    def change(item):
        del item["spec"]["concepts"]
        del item["spec"]["relationTypes"]

    rewrite(gov, change)
    h.assert_diag(validate(cli, gov), "ontology.extension-invalid",
                  file=EXT)


@pytest.mark.req("PK-MODEL-040", "PK-MODEL-072", "PK-MODEL-061")
def test_discriminator_concept_requires_a_parent(cli, gov):
    def change(item):
        item["spec"]["concepts"].append({
            "name": "Squad", "class": "D", "side": "definition",
            "description": "A small delivery group.",
            "schema": {"type": "object"},
        })

    rewrite(gov, change)
    h.assert_diag(validate(cli, gov), "ontology.extension-invalid",
                  file=EXT)


# ------------------------------------------------ J8 step 8: kinds ---

def with_kinds(repo, *kinds) -> None:
    rewrite(repo, lambda item: item["spec"].update(
        contentKinds=list(kinds)))


def runbook_item(name: str) -> dict:
    return {
        "apiVersion": h.API,
        "kind": "Runbook",
        "metadata": {"name": name, "labels": {"area": "operations"}},
        "spec": {
            "title": "Restart the service",
            "summary": "How to restart the synthetic service.",
            "triggers": ["The synthetic service is down"],
        },
    }


@pytest.mark.req("PK-MODEL-076", "PK-MODEL-040", "ontology/J8")
def test_extension_kind_is_addressable_by_its_type_names(cli, gov):
    with_kinds(gov, h.runbook_kind())
    h.write_json(
        gov / "context" / "extensions" / "Runbook" / "restart.json",
        runbook_item("restart"),
    )
    h.assert_ok(validate(cli, gov))
    for type_name in ("rb", "runbooks", "Runbook", "RB"):
        result = cli("get", type_name, "-o", "json", cwd=gov)
        entries = h.list_entries(result)
        assert [(e["ref"]["kind"], e["ref"]["name"])
                for e in entries] == [("Runbook", "restart")], type_name


@pytest.mark.req("PK-MODEL-076", "PK-MODEL-061", "ontology/J8")
@pytest.mark.parametrize("member", ["shortName", "plural"])
def test_extension_kind_requires_plural_and_short_name(
    cli, gov, member
):
    with_kinds(gov, h.runbook_kind(**{member: None}))
    h.assert_diag(validate(cli, gov), "ontology.extension-invalid",
                  file=EXT)


@pytest.mark.req("PK-MODEL-076", "PK-MODEL-061")
@pytest.mark.parametrize("value", ["Rb", "run-books", "1rb", ""])
def test_extension_type_names_are_lowercase_alphanumeric(
    cli, gov, value
):
    with_kinds(gov, h.runbook_kind(shortName=value))
    h.assert_diag(validate(cli, gov), "ontology.extension-invalid",
                  file=EXT)


@pytest.mark.req("PK-MODEL-076", "PK-MODEL-061", "ontology/J8")
@pytest.mark.parametrize(
    "overrides",
    [
        {"shortName": "standard"},     # kind name Standard, any case
        {"plural": "context"},         # reserved word
        {"shortName": "context"},
        {"shortName": "std"},          # short name of Standard
        {"plural": "skills"},          # plural of Skill
        {"shortName": "containers"},   # plural of Container
    ],
)
def test_extension_type_name_collides_with_a_release_kind(
    cli, gov, overrides
):
    with_kinds(gov, h.runbook_kind(**overrides))
    h.assert_diag(validate(cli, gov),
                  "ontology.extension-type-name-taken")


@pytest.mark.req("PK-MODEL-076", "PK-MODEL-061", "ontology/J8")
def test_extension_type_name_collides_with_another_extension_kind(
    cli, gov
):
    with_kinds(gov, h.runbook_kind(shortName="playbooks"))
    other = h.extension("other")
    other["spec"]["namespace"] = "example.org"
    del other["spec"]["concepts"]
    other["spec"]["contentKinds"] = [h.runbook_kind(
        kind="Playbook", plural="playbooks", shortName="pb")]
    h.write_item(gov, other)
    h.assert_diag(validate(cli, gov),
                  "ontology.extension-type-name-taken")


@pytest.mark.req("PK-MODEL-076", "PK-MODEL-073", "PK-MODEL-061")
def test_extension_kind_named_like_a_published_name_is_a_redefinition(
    cli, gov
):
    with_kinds(gov, h.runbook_kind(
        kind="Container", plural="boxes", shortName="bx"))
    h.assert_diag(validate(cli, gov),
                  "ontology.extension-redefines-concept", file=EXT)
