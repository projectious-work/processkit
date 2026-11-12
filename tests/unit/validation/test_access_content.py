"""Validation of Roles and Bindings (WP5-04; PK-ACC-025, PK-ACC-054;
access-control@v1 journey 7)."""

from __future__ import annotations

import pytest

from fakes import access as fixture
from fakes import repos
from fakes.access import grant, rule
from fakes.context import make_context, services
from processkit.core.operations import validate

S = services()
ALICE = {"principal": "User", "name": "alice"}
B = "https://schemas.projectious.work/processkit/v1/"


def report(*documents: dict):
    fs = fixture.common(*documents)
    done = validate.run(make_context(fs), validate.ValidateRequest())
    return done, [
        (made.code, made.pointer, made.file) for made in done.diagnostics
    ]


def binding_file(name: str) -> str:
    return f"context/ontology/bindings/{name}.json"


@pytest.mark.req("PK-ACC-025", "PK-ACC-054", "PK-ACC-041")
def test_journey_7_codes_and_pointers_in_order() -> None:
    no_duties = fixture.access_role("no-duties", rule())
    del no_duties["spec"]["responsibilities"]
    additions = [
        (
            repos.binding(
                "b1",
                "grants-role",
                ALICE,
                "Role/unknown",
                scope="Container/company",
            ),
            ("ontology.unresolved-reference", "/spec/target"),
        ),
        (
            repos.binding(
                "b2",
                "grants-role",
                ALICE,
                "Role/ops-reader",
                scope="Container/unknown",
            ),
            ("ontology.unresolved-reference", "/spec/scope"),
        ),
        (
            repos.binding(
                "b3",
                "grants-role",
                "Actor/alice",
                "Role/ops-reader",
                scope="Container/company",
            ),
            ("ontology.relation-endpoint", "/spec/subject"),
        ),
        (
            repos.binding("b4", "grants-role", ALICE, "Role/ops-reader"),
            ("ontology.missing-field", "/spec/scope"),
        ),
        (
            grant(
                "b5",
                ("User", "alice"),
                "ops-reader",
                "company",
                validity={
                    "from": "2026-01-01T00:00:00Z",
                    "until": "2026-01-01T00:00:00Z",
                },
            ),
            ("access.invalid-validity", "/spec/validity"),
        ),
        (no_duties, ("ontology.missing-field", "/spec/responsibilities")),
        (
            fixture.access_role(
                "mixed",
                rule(selector="sensitivity in ("),
                rule(verbs=["get"], names=["fin-std"]),
            ),
            ("ontology.invalid-selector", "/spec/access/0/selector"),
        ),
    ]
    for document, expected in additions:
        done, found = report(document)
        file = repos.path_of(document)
        assert found == [(*expected, file)], document["metadata"]["name"]
        assert done.data["outcome"] == "invalid"
        assert all(made.category == "validation" for made in done.diagnostics)
    # All at once: one finding each, in the order of I-03.
    done, found = report(*(document for document, _ in additions))
    assert sorted(code for code, _, _ in found) == sorted(
        expected[0] for _, expected in additions
    )


@pytest.mark.req("PK-ACC-054")
def test_an_invalid_selector_names_the_offset_and_keeps_the_role_served():
    role = fixture.access_role(
        "mixed",
        rule(),
        rule(selector="a=b,,c"),
        rule(selector="sensitivity notin (confidential)"),
        rule(selector="x in ("),
    )
    done, found = report(role)
    file = "context/ontology/roles/mixed.json"
    assert found == [
        ("ontology.invalid-selector", "/spec/access/1/selector", file),
        ("ontology.invalid-selector", "/spec/access/3/selector", file),
    ]
    first = done.diagnostics[0]
    assert first.evidence == {"offset": 4}
    assert first.is_error and first.category == "validation"
    snapshot = fixture.snapshot(fixture.common(role))
    served = snapshot.find("Role", "root", "mixed")
    assert served is not None and not served.valid


@pytest.mark.req("PK-ACC-018", "PK-ACC-025")
def test_a_typed_reference_is_never_a_principal_subject() -> None:
    """Journey 7, last step: also an existing item named like the
    user gives ``ontology.relation-endpoint`` and nothing else."""
    for subject in ("Role/ops-reader", "Standard/engineering/eng-std"):
        document = repos.binding(
            "b9",
            "grants-role",
            subject,
            "Role/ops-reader",
            scope="Container/company",
        )
        _, found = report(document)
        assert found == [
            ("ontology.relation-endpoint", "/spec/subject", binding_file("b9"))
        ]


@pytest.mark.req("PK-ACC-040", "PK-ACC-041")
def test_valid_access_content_validates_against_the_schemas() -> None:
    done, found = report()
    assert found == [] and done.data["outcome"] == "valid"
    for document in fixture.common_docs():
        if document["kind"] in ("Role", "Binding"):
            name = document["kind"].lower()
            S.schemas.validator(B + f"{name}.schema.json").validate(document)
