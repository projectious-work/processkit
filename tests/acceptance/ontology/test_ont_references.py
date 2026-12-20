"""ontology@v1 J6 (local part) and J10: typed references and Bindings.

The inherited part of J6 (resolution through the lock, `origin`) needs
upstreams and is deferred to PK1-P4 (DEFERRED-part1.md).
"""

from __future__ import annotations

import pytest

import helpers_part1 as h

BINDINGS = "context/ontology/bindings"


@pytest.fixture
def gov(cli, git, repo):
    """Containers of J4 and Standards of J5."""
    h.governing(cli, git, repo)
    h.write_item(repo, h.container("company"))
    h.write_item(repo, h.container(
        "engineering", parent="company", discriminator="Team"))
    h.write_item(repo, h.container(
        "payments", parent="engineering", discriminator="Project"))
    h.write_item(repo, h.standard(
        "a", labels={"area": "delivery", "sensitivity": "internal"}))
    h.write_item(repo, h.standard(
        "b", labels={"area": "security",
                     "sensitivity": "confidential"}))
    h.write_item(repo, h.standard("c", labels={"area": "delivery"}))
    h.write_item(repo, h.standard("api-style", namespace="engineering"))
    git.commit_all(repo, "add fixtures")
    return repo


def validate(cli, repo):
    return cli("validate", "-o", "json", cwd=repo)


def referring(name, *refs):
    return h.standard(name, references=[
        {"title": f"Reference {i}", "ref": ref}
        for i, ref in enumerate(refs)
    ])


# ---------------------------------------------------------------- J6 ---

@pytest.mark.req("PK-MODEL-021", "PK-MODEL-071", "PK-MODEL-062",
                 "ontology/J6")
def test_typed_references_resolve_and_are_reported_in_order(cli, gov):
    refs = ["Standard/a", "Container/engineering",
            "Standard/engineering/api-style"]
    h.write_item(gov, referring("local-style", *refs))
    h.assert_ok(validate(cli, gov))
    result = cli("describe", "Standard", "local-style", "-o", "json",
                 cwd=gov)
    status = h.assert_ok(result)["data"]["item"]["status"]
    h.assert_schema(status, "ontology", "status.schema.json")
    assert status["references"] == [
        {"pointer": f"/spec/references/{i}/ref", "ref": ref,
         "resolved": True}
        for i, ref in enumerate(refs)
    ]


@pytest.mark.req("PK-MODEL-021", "PK-MODEL-061", "ontology/J6")
@pytest.mark.parametrize(
    "ref",
    ["standards/git-branching.json", "[a](standards/a.json)",
     "standard/a", "Standard/A", "Standard/root/a/extra", "a"],
)
def test_reference_that_is_not_a_typed_name_fails(cli, gov, ref):
    path = h.write_item(gov, referring("local-style", ref))
    h.assert_diag(validate(cli, gov), "ontology.invalid-reference",
                  file=h.rel(gov, path),
                  pointer="/spec/references/0/ref")


@pytest.mark.req("PK-MODEL-023", "PK-MODEL-061", "PK-MODEL-062",
                 "ontology/J6")
def test_unresolved_reference_fails_and_stays_visible(cli, gov):
    path = h.write_item(gov, referring(
        "local-style", "Standard/a", "Standard/does-not-exist"))
    diag = h.assert_diag(
        validate(cli, gov), "ontology.unresolved-reference",
        file=h.rel(gov, path), pointer="/spec/references/1/ref")
    assert diag["severity"] == "error"

    result = cli("get", "Standard", "local-style", "-o", "json", cwd=gov)
    status = h.envelope(result)["data"]["status"]
    assert status["validation"]["outcome"] == "invalid"
    by_ref = {r["ref"]: r for r in status["references"]}
    assert by_ref["Standard/does-not-exist"]["resolved"] is False
    assert by_ref["Standard/a"]["resolved"] is True


@pytest.mark.req("PK-MODEL-071", "PK-MODEL-021")
def test_short_reference_resolves_in_the_root_container_only(cli, gov):
    """`Standard/api-style` names the root Container; the item lives in
    `engineering`, so only the namespaced form resolves."""
    path = h.write_item(gov, referring("local-style",
                                       "Standard/api-style"))
    h.assert_diag(validate(cli, gov), "ontology.unresolved-reference",
                  file=h.rel(gov, path),
                  pointer="/spec/references/0/ref")
    h.write_item(gov, referring("local-style",
                                "Standard/engineering/api-style"))
    h.assert_ok(validate(cli, gov))


@pytest.mark.req("PK-MODEL-071")
def test_container_reference_has_no_namespace(cli, gov):
    h.write_item(gov, referring("local-style", "Container/payments",
                                "Container/root"))
    h.assert_ok(validate(cli, gov))


# --------------------------------------------------------------- J10 ---

def add_binding(repo, *args, **kwargs):
    return h.write_item(repo, h.binding(*args, **kwargs))


@pytest.mark.req("PK-MODEL-020", "PK-MODEL-070", "ontology/J10")
def test_dependency_binding_is_valid(cli, gov):
    add_binding(gov, "a-needs-b", "dependency", "Standard/a",
                "Standard/b")
    h.assert_ok(validate(cli, gov))


@pytest.mark.req("PK-MODEL-070", "PK-MODEL-061", "ontology/J10")
def test_unknown_relation_type_fails(cli, gov):
    path = add_binding(gov, "a-needs-b", "depends-on", "Standard/a",
                       "Standard/b")
    h.assert_diag(validate(cli, gov), "ontology.unknown-relation-type",
                  file=h.rel(gov, path), pointer="/spec/relation")


@pytest.mark.req("PK-MODEL-070", "PK-MODEL-061", "ontology/J10")
def test_hierarchy_binding_between_containers_fails(cli, gov):
    path = add_binding(gov, "payments-in-company", "hierarchy",
                       "Container/payments", "Container/company")
    h.assert_diag(validate(cli, gov), "ontology.relation-endpoint",
                  file=h.rel(gov, path))


@pytest.mark.req("PK-MODEL-070", "PK-MODEL-061", "ontology/J10")
def test_many_to_one_cardinality_is_enforced(cli, gov):
    add_binding(gov, "a-owned-by-company", "ownership-link",
                "Standard/a", "Container/company")
    h.assert_ok(validate(cli, gov))
    add_binding(gov, "a-owned-by-engineering", "ownership-link",
                "Standard/a", "Container/engineering")
    h.assert_diag(validate(cli, gov), "ontology.relation-cardinality")


@pytest.mark.req("PK-MODEL-070", "PK-MODEL-020")
def test_many_to_many_relation_allows_several_targets(cli, gov):
    add_binding(gov, "a-needs-b", "dependency", "Standard/a",
                "Standard/b")
    add_binding(gov, "a-needs-c", "dependency", "Standard/a",
                "Standard/c")
    result = validate(cli, gov)
    h.assert_ok(result)
    h.assert_no_diag(result, "ontology.relation-cardinality")


@pytest.mark.req("PK-MODEL-070", "PK-MODEL-061", "ontology/J10")
def test_scope_on_a_relation_type_without_scope_fails(cli, gov):
    path = add_binding(gov, "a-related-b", "related-to", "Standard/a",
                       "Standard/b", scope="Container/engineering")
    h.assert_diag(validate(cli, gov), "ontology.relation-endpoint",
                  file=h.rel(gov, path))


@pytest.mark.req("PK-MODEL-070", "PK-MODEL-020")
@pytest.mark.parametrize(
    ("relation", "subject", "target"),
    [
        # position: subject [Role], target [Container]
        ("position", "Standard/a", "Container/company"),
        # ownership-link: target [Role, Container]
        ("ownership-link", "Standard/a", "Standard/b"),
    ],
)
def test_endpoint_kind_not_allowed_by_the_relation_type(
    cli, gov, relation, subject, target
):
    path = add_binding(gov, "bad-endpoint", relation, subject, target)
    h.assert_diag(validate(cli, gov), "ontology.relation-endpoint",
                  file=h.rel(gov, path))


@pytest.mark.req("PK-MODEL-070", "PK-MODEL-020")
@pytest.mark.parametrize(
    "relation",
    ["provenance-link", "correlation", "dependency", "related-to",
     "hierarchy"],
)
def test_relation_types_between_definition_items_are_valid(
    cli, gov, relation
):
    add_binding(gov, "a-to-b", relation, "Standard/a", "Standard/b")
    h.assert_ok(validate(cli, gov))


@pytest.mark.req("PK-MODEL-023", "PK-MODEL-070")
def test_binding_endpoint_must_resolve(cli, gov):
    path = add_binding(gov, "a-needs-nothing", "dependency",
                       "Standard/a", "Standard/does-not-exist")
    h.assert_diag(validate(cli, gov), "ontology.unresolved-reference",
                  file=h.rel(gov, path), pointer="/spec/target")
