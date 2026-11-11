"""access-control@v1 J7: invalid access content is reported and grants
nothing; an Actor item is no proof of identity."""

from __future__ import annotations

import helpers_access as ha
import helpers_part1 as h1
import pytest

SAME = "2031-01-01T00:00:00Z"


def subject_actor(name: str) -> dict:
    doc = ha.grant(name, ha.user("alice"), "ops-reader", "company")
    doc["spec"]["subject"] = "Actor/alice"
    return doc


def broken_role() -> dict:
    doc = ha.role("broken-role", ha.rule(["Standard"]))
    del doc["spec"]["responsibilities"]
    return doc


def partly_valid_role() -> dict:
    return ha.role(
        "partly-valid",
        ha.rule(["Standard"], selector="sensitivity in ("),
        ha.rule(["Standard"], ("get",), names=["fin-std"]))


# J7, in its order: the items to add, the item the diagnostic is about,
# the code, and the pointer (None: not fixed by the contract).
CASES = {
    "unknown-role": (
        [ha.grant("b-unknown-role", ha.user("alice"), "unknown",
                  "company")],
        "ontology.unresolved-reference", "/spec/target"),
    "unknown-scope": (
        [ha.grant("b-unknown-scope", ha.user("alice"), "ops-reader",
                  "unknown")],
        "ontology.unresolved-reference", "/spec/scope"),
    "actor-subject": (
        [subject_actor("b-actor-subject")],
        "ontology.relation-endpoint", "/spec/subject"),
    "no-scope": (
        [ha.grant("b-no-scope", ha.user("alice"), "ops-reader", None)],
        "ontology.missing-field", None),
    "empty-validity": (
        [ha.grant("b-empty-validity", ha.user("alice"), "ops-reader",
                  "company", start=SAME, until=SAME)],
        "access.invalid-validity", "/spec/validity"),
    "role-without-responsibilities": (
        [broken_role(),
         ha.grant("b-broken-role", ha.user("alice"), "broken-role",
                  "company")],
        "ontology.missing-field", None),
    "invalid-selector": (
        [partly_valid_role(),
         ha.grant("b-partly-valid", ha.user("alice"), "partly-valid",
                  "company")],
        "ontology.invalid-selector", "/spec/access/0/selector"),
}


@pytest.mark.req("PK-ACC-025", "PK-ACC-040", "PK-ACC-041", "PK-ACC-054",
                 "access-control/J7")
@pytest.mark.parametrize("case", list(CASES))
def test_validate_reports_invalid_access_content(cli, fx, case):
    items, code, pointer = CASES[case]
    h1.assert_ok(cli("validate", "-o", "json", cwd=fx.repo))
    fx.add(*items)
    result = cli("validate", "-o", "json", cwd=fx.repo)
    path = h1.rel(fx.repo, h1.item_path(fx.repo, items[0]))
    found = h1.assert_diag(result, code, exit_code=1, file=path,
                           pointer=pointer, category="validation")
    assert found["severity"] == "error"


@pytest.mark.req("PK-ACC-041", "PK-ACC-054")
def test_validity_that_ends_before_it_starts_is_invalid(cli, fx):
    doc = ha.grant("b-backwards", ha.user("alice"), "ops-reader",
                   "company", start="2031-01-01T00:00:00Z",
                   until="2001-01-01T00:00:00+01:00")
    fx.add(doc)
    result = cli("validate", "-o", "json", cwd=fx.repo)
    h1.assert_diag(result, "access.invalid-validity", exit_code=1,
                   file=h1.rel(fx.repo, h1.item_path(fx.repo, doc)),
                   pointer="/spec/validity")


@pytest.mark.req("PK-ACC-040", "PK-ACC-041", "PK-ACC-054")
def test_other_schema_violations_are_reported(cli, fx):
    """A violation of role.schema.json or binding.schema.json that no
    ontology code names is ``access.schema-violation``."""
    wildcard = ha.role("wildcard", ha.rule(["Standard"], ("get", "*")))
    fx.add(wildcard)
    result = cli("validate", "-o", "json", cwd=fx.repo)
    h1.assert_diag(result, "access.schema-violation", exit_code=1,
                   file=h1.rel(fx.repo, h1.item_path(fx.repo, wildcard)))


def invalid_bindings() -> list[dict]:
    items: list[dict] = []
    for case, (docs, _, _) in CASES.items():
        if case != "invalid-selector":
            items += docs
    return items


@pytest.mark.req("PK-ACC-020", "PK-ACC-025", "PK-ACC-041", "PK-ACC-054",
                 "PK-ACC-018", "access-control/J7")
def test_invalid_bindings_and_an_invalid_role_grant_nothing(
        cli, git, fx, config, issuer):
    """Every invalid Binding names ``alice`` and, were it honoured,
    would let her read every Standard."""
    fx.add(*invalid_bindings())
    actor = {"apiVersion": h1.API, "kind": "Actor",
             "metadata": {"name": "alice"}, "spec": {}}
    h1.write_json(fx.repo / "context/ontology/actors/alice.json", actor)
    fx.add(subject_actor("b-actor-item"))
    git.commit_all(fx.repo, "invalid access content")
    result = cli("validate", "-o", "json", cwd=fx.repo)
    assert result.returncode == 1, h1.describe_run(result)
    with ha.serve(cli, fx.repo, config) as server:
        a = ha.alice(server, issuer)
        assert a.listed() == ["eng-std"]
        assert a.context() == ["eng-std"]
        assert not a.has("fin-std", "finance")
        assert not a.has("eng-secret", "engineering")
        assert ha.ci_bot(server).listed() == ha.ALL_STANDARDS


@pytest.mark.req("PK-ACC-025", "PK-ACC-040", "PK-ACC-054",
                 "access-control/J7")
def test_invalid_selector_disables_only_its_own_rule(
        cli, git, fx, config, issuer):
    fx.add(*CASES["invalid-selector"][0])
    git.commit_all(fx.repo, "partly valid role")
    with ha.serve(cli, fx.repo, config) as server:
        a = ha.alice(server, issuer)
        assert a.listed() == ["eng-std"]
        assert a.has("fin-std", "finance")
        assert not a.has("eng-secret", "engineering")
