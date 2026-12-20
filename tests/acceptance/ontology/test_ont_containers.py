"""ontology@v1 J4: Containers as namespaces."""

from __future__ import annotations

import json

import pytest

import helpers_part1 as h

CONTAINERS = "context/ontology/containers"
API_STYLE = "context/standards/api-style.json"


@pytest.fixture
def org(cli, git, repo):
    """J4 step 1: company > engineering (Team) > payments (Project), a
    root Standard and one in `engineering`."""
    h.governing(cli, git, repo)
    h.write_item(repo, h.container("company"))
    h.write_item(repo, h.container(
        "engineering", parent="company", discriminator="Team"))
    h.write_item(repo, h.container(
        "payments", parent="engineering", discriminator="Project"))
    h.write_item(repo, h.standard("git-branching"))
    h.write_item(repo, h.standard("api-style", namespace="engineering"))
    git.commit_all(repo, "add containers and standards")
    return repo


def validate(cli, repo):
    return cli("validate", "-o", "json", cwd=repo)


def get_standards(cli, repo, *options):
    return cli("get", "Standard", *options, "-o", "json", cwd=repo)


@pytest.mark.req("PK-MODEL-011", "PK-MODEL-046", "PK-MODEL-064",
                 "PK-MODEL-065", "ontology/J4")
def test_container_tree_validates(cli, org):
    h.assert_ok(validate(cli, org))
    entries = h.list_entries(get_standards(cli, org, "-A"))
    namespaces = {e["ref"]["name"]: e["ref"]["namespace"]
                  for e in entries}
    assert namespaces == {"git-branching": "root",
                          "api-style": "engineering"}


@pytest.mark.req("PK-MODEL-011", "PK-MODEL-049", "ontology/J4")
def test_namespace_option_scopes_the_list(cli, org):
    assert h.list_names(get_standards(cli, org, "-n", "engineering")) \
        == ["api-style"]


@pytest.mark.req("PK-MODEL-011", "PK-MODEL-065", "ontology/J4")
def test_root_container_is_the_default_scope(cli, org):
    assert h.list_names(get_standards(cli, org, "-n", "root")) \
        == ["git-branching"]
    assert h.list_names(get_standards(cli, org)) == ["git-branching"]


@pytest.mark.req("PK-MODEL-049", "ontology/J4")
def test_namespace_does_not_change_content(cli, org):
    """J4 step 3: same spec in two namespaces is served identically."""
    twin = h.standard("shared-style")
    scoped = h.standard("api-style", namespace="engineering")
    twin["spec"] = h.clone(scoped["spec"])
    h.write_item(org, twin)
    h.assert_ok(validate(cli, org))

    root_item = h.assert_ok(cli(
        "get", "Standard", "shared-style", "-n", "root", "-o", "json",
        cwd=org))["data"]
    scoped_item = h.assert_ok(cli(
        "get", "Standard", "api-style", "-n", "engineering", "-o",
        "json", cwd=org))["data"]
    assert root_item["spec"] == scoped_item["spec"]
    assert root_item["kind"] == scoped_item["kind"] == "Standard"
    assert scoped_item["metadata"]["namespace"] == "engineering"
    assert root_item["metadata"]["name"] == "shared-style"
    assert scoped_item["metadata"]["name"] == "api-style"


@pytest.mark.req("PK-MODEL-047", "PK-MODEL-061", "ontology/J4")
def test_duplicate_container_name_fails(cli, org):
    # Locations are flat (interim reading N-03): the second file sits
    # directly in the location, so its stem differs from the name and a
    # storage.location-mismatch for it is expected beside the duplicate.
    h.write_json(
        org / CONTAINERS / "engineering-second.json",
        h.container("engineering"),
    )
    h.assert_diag(validate(cli, org), "ontology.duplicate-container")


@pytest.mark.req("PK-MODEL-011", "PK-MODEL-061", "ontology/J4")
def test_container_cycle_fails(cli, org):
    h.write_item(org, h.container("company", parent="payments"))
    h.assert_diag(validate(cli, org), "ontology.container-cycle")


@pytest.mark.req("PK-MODEL-011", "PK-MODEL-061", "ontology/J4")
def test_unknown_parent_fails(cli, org):
    path = h.write_item(org, h.container(
        "payments", parent="unknown-unit", discriminator="Project"))
    h.assert_diag(validate(cli, org), "ontology.unknown-parent",
                  file=h.rel(org, path))


@pytest.mark.req("PK-MODEL-048", "PK-MODEL-061", "ontology/J4")
def test_unknown_namespace_fails_and_item_is_not_served(cli, org):
    h.write_item(org, h.standard("api-style", namespace="nowhere"))
    h.assert_diag(validate(cli, org), "ontology.unknown-namespace",
                  file=API_STYLE)
    names = h.served_names(get_standards(cli, org, "-A"))
    assert "api-style" not in names
    assert "git-branching" in names


@pytest.mark.req("PK-MODEL-048", "PK-MODEL-061")
def test_draft_in_unknown_namespace_fails(cli, org):
    draft = json.dumps(h.standard("draft-style", namespace="nowhere"))
    result = cli("validate", "-f", "-", "-o", "json", cwd=org,
                 stdin=draft)
    h.assert_diag(result, "ontology.unknown-namespace", file="-")


@pytest.mark.req("PK-MODEL-065", "PK-MODEL-061", "ontology/J4")
def test_explicit_root_container(cli, org):
    path = h.write_item(org, h.container("root"))
    h.assert_ok(validate(cli, org))
    assert h.list_names(get_standards(cli, org, "-n", "root")) \
        == ["git-branching"]

    h.write_item(org, h.container("root", parent="company"))
    h.assert_diag(validate(cli, org), "ontology.root-parent",
                  file=h.rel(org, path))


@pytest.mark.req("PK-MODEL-065", "PK-MODEL-061", "ontology/J4")
def test_container_must_not_declare_a_namespace(cli, org):
    item = h.container("payments", parent="engineering",
                       discriminator="Project")
    item["metadata"]["namespace"] = "engineering"
    path = h.write_item(org, item)
    h.assert_diag(validate(cli, org), "ontology.namespace-not-allowed",
                  file=h.rel(org, path))


@pytest.mark.req("PK-MODEL-064", "PK-MODEL-061", "ontology/J4")
def test_discriminator_of_another_parent_fails(cli, org):
    path = h.write_item(org, h.container(
        "risky", discriminator="Risk"))
    h.assert_diag(validate(cli, org), "ontology.schema-violation",
                  file=h.rel(org, path), pointer="/spec/discriminator")


@pytest.mark.req("PK-MODEL-046", "PK-MODEL-064", "PK-MODEL-006")
@pytest.mark.parametrize(
    "discriminator",
    ["Portfolio", "ValueStream", "ART", "Team", "Project", "Scope"],
)
def test_every_container_discriminator_is_admitted(
    cli, org, discriminator
):
    h.write_item(org, h.container("unit", discriminator=discriminator))
    h.assert_ok(validate(cli, org))


@pytest.mark.req("PK-MODEL-046", "PK-MODEL-064", "PK-MODEL-061")
@pytest.mark.parametrize("field", ["title", "owner", "lifecycle"])
def test_container_requires_title_owner_and_lifecycle(cli, org, field):
    item = h.container("unit")
    del item["spec"][field]
    path = h.write_item(org, item)
    h.assert_diag(validate(cli, org), "ontology.missing-field",
                  file=h.rel(org, path), pointer=f"/spec/{field}")


@pytest.mark.req("PK-MODEL-064", "PK-MODEL-061")
def test_unknown_lifecycle_value_fails(cli, org):
    path = h.write_item(org, h.container("unit", lifecycle="archived"))
    h.assert_diag(validate(cli, org), "ontology.schema-violation",
                  file=h.rel(org, path), pointer="/spec/lifecycle")


@pytest.mark.req("PK-MODEL-064")
@pytest.mark.parametrize("lifecycle", ["proposed", "active", "retired"])
def test_lifecycle_does_not_change_selection_or_validation(
    cli, org, lifecycle
):
    h.write_item(org, h.container(
        "engineering", parent="company", discriminator="Team",
        lifecycle=lifecycle))
    h.assert_ok(validate(cli, org))
    assert h.list_names(get_standards(cli, org, "-n", "engineering")) \
        == ["api-style"]


@pytest.mark.req("PK-MODEL-015", "PK-MODEL-064")
def test_container_spec_is_closed(cli, org):
    path = h.write_item(org, h.container("unit", budget="unknown"))
    h.assert_diag(validate(cli, org), "ontology.unknown-field",
                  file=h.rel(org, path), pointer="/spec/budget")
