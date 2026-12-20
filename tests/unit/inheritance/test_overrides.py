"""The override engine and provenance values (PK-INH-012, -013, -016,
-050 to -053, -055; PK-STD-006, -007; PK-CONT-023; journeys 2, 3, 5,
10; baseline N-18; review F-09, F-11)."""

from __future__ import annotations

import copy

import pytest

from fakes.context import services
from fakes.inheritance import override, rule, standard
from processkit.core.inheritance import overrides, provenance
from processkit.core.kernel.schemas import ID_BASE

SCHEMA = ID_BASE + "inheritance/provenance.schema.json"
A = "a" * 40
B = "b" * 40


def upstream(**spec):
    base = dict(
        rules=[rule("SEC-001"), rule("SEC-002", final=True)], version="1.0.0"
    )
    base.update(spec)
    version = base.pop("version")
    return standard("secure-coding", version, **base)


def replace(**changes):
    doc = copy.deepcopy(upstream())
    doc["spec"]["overrides"] = {
        "upstream": "platform",
        "name": "secure-coding",
        "version": "1.0.0",
        "reason": "local need",
        "effect": "replace",
    }
    doc["spec"]["overrides"].update(changes.pop("overrides", {}))
    doc["spec"].update(changes)
    return doc


def amend(**more):
    return override("secure-coding", "platform", "1.0.0", **more)


def run(local, target=None, providers=("platform",), name="secure-coding"):
    target = upstream() if target is None else target
    return overrides.apply(
        "Standard", "root", name, local, target, set(providers)
    )


def codes(outcome) -> list[str]:
    return [finding.code for finding in outcome.findings]


@pytest.mark.req("PK-INH-050", "PK-INH-012")
def test_name_and_target_checks_come_first_and_in_order() -> None:
    wrong = replace(overrides={"name": "review-policy", "upstream": "nobody"})
    outcome = run(wrong)
    assert not outcome.applied
    assert codes(outcome) == ["inheritance.override-name-mismatch"]
    assert outcome.findings[0].pointer == "/spec/overrides/name"
    outcome = run(replace(overrides={"upstream": "company"}))
    assert codes(outcome) == ["inheritance.override-target-not-found"]
    assert outcome.findings[0].evidence == {"upstream": "company"}
    missing = overrides.apply(
        "Standard", "root", "secure-coding", replace(), None, {"platform"}
    )
    assert codes(missing) == ["inheritance.override-target-not-found"]
    qualified = replace(overrides={"name": "root/secure-coding"})
    assert run(qualified).applied
    # target-not-found comes before final-item
    final = upstream(final=True)
    outcome = run(replace(overrides={"upstream": "x"}), final)
    assert codes(outcome) == ["inheritance.override-target-not-found"]


@pytest.mark.req("PK-INH-013", "PK-INH-052")
def test_journey_3_final_rules_and_final_items() -> None:
    changed = replace(
        rules=[rule("SEC-001"), rule("SEC-002", "SHOULD", final=True)]
    )
    outcome = run(changed)
    assert codes(outcome) == ["inheritance.override-final-rule"]
    assert outcome.findings[0].evidence == {"rule": "SEC-002"}
    assert not outcome.applied
    # the member ``final`` removed: absent equals false, so it changed
    assert codes(run(replace(rules=[rule("SEC-001"), rule("SEC-002")]))) == [
        "inheritance.override-final-rule"
    ]
    # the final rule dropped
    assert codes(run(replace(rules=[rule("SEC-001")]))) == [
        "inheritance.override-final-rule"
    ]
    kept = replace(
        rules=[rule("SEC-001", "SHOULD"), rule("SEC-002", final=True)]
    )
    assert run(kept).applied and codes(run(kept)) == []
    named = amend(ruleLevels=[{"rule": "SEC-002", "level": "SHOULD"}])
    outcome = run(named)
    assert codes(outcome) == ["inheritance.override-final-rule"]
    assert outcome.findings[0].evidence == {"rule": "SEC-002"}
    for local in (replace(), amend(addRules=[rule("SEC-003")])):
        outcome = run(local, upstream(final=True))
        assert codes(outcome) == ["inheritance.override-final-item"]
        assert not outcome.applied
    # ``final: false`` written out equals an absent member
    explicit = replace(
        rules=[rule("SEC-001", final=False), rule("SEC-002", final=True)]
    )
    assert run(explicit).applied
    # one diagnostic per final rule, in id order
    both = upstream(
        rules=[rule("B-002", final=True), rule("A-001", final=True)]
    )
    outcome = run(replace(rules=[rule("X-001")]), both)
    assert [f.evidence["rule"] for f in outcome.findings] == ["A-001", "B-002"]


@pytest.mark.req("PK-INH-051", "PK-STD-006", "PK-CONT-023")
def test_journey_10_amend_effects() -> None:
    target = standard(
        "api-design",
        "2.0.0",
        rules=[rule("API-001"), rule("API-002", "SHOULD")],
    )
    before = copy.deepcopy(target)
    local = override(
        "api-design",
        "platform",
        "2.0.0",
        addRules=[rule("API-003", "MAY")],
        ruleLevels=[{"rule": "API-001", "level": "SHOULD"}],
    )
    kept = copy.deepcopy(local)
    outcome = overrides.apply(
        "Standard", "root", "api-design", local, target, {"platform"}
    )
    assert outcome.applied and outcome.effect == "amend"
    assert not outcome.stale and outcome.findings == ()
    served = outcome.document
    assert [(r["id"], r["level"]) for r in served["spec"]["rules"]] == [
        ("API-001", "SHOULD"),
        ("API-002", "SHOULD"),
        ("API-003", "MAY"),
    ]
    rest = {k: v for k, v in served["spec"].items() if k != "rules"}
    assert rest == {k: v for k, v in target["spec"].items() if k != "rules"}
    assert served["metadata"] == target["metadata"]
    assert "overrides" not in served["spec"]
    assert target == before and local == kept  # inputs are not changed
    unknown = override(
        "api-design",
        "platform",
        "2.0.0",
        ruleLevels=[{"rule": "API-009", "level": "MUST"}],
    )
    outcome = overrides.apply(
        "Standard", "root", "api-design", unknown, target, {"platform"}
    )
    assert codes(outcome) == ["content-kinds.override-unknown-rule"]
    duplicate = override(
        "api-design", "platform", "2.0.0", addRules=[rule("API-001")]
    )
    outcome = overrides.apply(
        "Standard", "root", "api-design", duplicate, target, {"platform"}
    )
    assert codes(outcome) == ["content-kinds.override-duplicate-rule"]
    assert not outcome.applied


@pytest.mark.req("PK-INH-016", "PK-INH-053")
def test_a_stale_override_is_reported_and_still_applies() -> None:
    newer = upstream(version="1.1.0")
    outcome = run(amend(addRules=[rule("SEC-003")]), newer)
    assert outcome.applied and outcome.stale
    assert codes(outcome) == ["inheritance.override-stale"]
    assert outcome.findings[0].evidence == {
        "overrideVersion": "1.0.0",
        "upstreamVersion": "1.1.0",
    }
    assert outcome.document["spec"]["version"] == "1.1.0"
    assert len(outcome.document["spec"]["rules"]) == 3
    assert run(replace(), newer).stale


@pytest.mark.req("PK-INH-050", "PK-INH-051")
def test_which_kinds_have_overrides_and_which_effects() -> None:
    assert overrides.EFFECTS["Standard"] == ("replace", "amend")
    for kind in ("ProcessSpecification", "Skill", "MCPServer"):
        assert overrides.EFFECTS[kind] == ("replace",)
        doc = {"spec": {"overrides": amend()["spec"]["overrides"]}}
        assert overrides.declared(kind, doc) is None  # amend not allowed
        assert overrides.has_overrides(kind, doc)
    for kind in ("Container", "Role", "Binding", "DecisionRecord", "Document"):
        assert not overrides.has_overrides(kind, replace())
        assert overrides.declared(kind, replace()) is None
    broken = replace()
    del broken["spec"]["overrides"]["reason"]
    assert overrides.declared("Standard", broken) is None
    assert overrides.has_overrides("Standard", broken)
    assert overrides.declared("Standard", replace()) is not None
    assert overrides.declared("Standard", {"spec": []}) is None


# -- provenance ------------------------------------------------------


def valid(value) -> None:
    errors = list(services().schemas.validator(SCHEMA).iter_errors(value))
    assert not errors, errors


@pytest.mark.req("PK-INH-055", "PK-INH-015")
def test_journey_1_step_8_values() -> None:
    path = "context/standards/api-design.json"
    in_platform = provenance.local(A, path)
    in_project = provenance.reframe(in_platform, "platform", "/srv/p", A)
    record = amend()["spec"]["overrides"]
    declared_at = provenance.location(None, None, None, path)
    made = provenance.overridden(in_project, declared_at, record, False)
    valid(made)
    valid(provenance.local(None, path))
    assert made["origin"] == {
        "upstream": "platform",
        "source": "/srv/p",
        "commit": A,
        "path": path,
    }
    assert made["overrides"] == [
        {
            "declaredAt": declared_at,
            "upstream": "platform",
            "name": "secure-coding",
            "version": "1.0.0",
            "reason": "local need",
            "effect": "amend",
            "stale": False,
        }
    ]
    assert in_project["overrides"] == []  # the input is not changed
    in_company = provenance.local(B, "context/standards/secure-coding.json")
    two = provenance.reframe(
        provenance.reframe(in_company, "company", "/srv/c", B),
        "platform",
        "/srv/p",
        A,
    )
    assert two["origin"]["upstream"] == "platform/company"
    assert (two["origin"]["source"], two["origin"]["commit"]) == ("/srv/c", B)
    valid(two)


@pytest.mark.req("PK-INH-055")
def test_overrides_are_listed_in_the_order_applied() -> None:
    base = provenance.local(B, "x.json")
    in_platform = provenance.reframe(base, "company", "/srv/c", B)
    first = provenance.overridden(
        in_platform,
        provenance.location(None, None, A, "x.json"),
        {**replace()["spec"]["overrides"], "upstream": "company"},
        False,
    )
    in_project = provenance.reframe(first, "platform", "/srv/p", A)
    second = provenance.overridden(
        in_project,
        provenance.location(None, None, None, "x.json"),
        amend()["spec"]["overrides"],
        True,
    )
    valid(second)
    assert [r["effect"] for r in second["overrides"]] == ["replace", "amend"]
    assert second["overrides"][0]["declaredAt"]["upstream"] == "platform"
    assert second["overrides"][0]["declaredAt"]["commit"] == A
    assert second["overrides"][0]["upstream"] == "company"  # as written
    assert second["overrides"][1]["stale"] is True
    assert second["origin"]["upstream"] == "platform/company"


@pytest.mark.req("PK-INH-061", "PK-INH-062")
def test_restricted_marks() -> None:
    """Journey 8 steps 6 and 7; baseline N-18."""
    own = provenance.restrict(provenance.local(B, "x.json"))
    assert provenance.served(own)["restricted"] is False
    valid(provenance.served(own))
    down = provenance.reframe(own, "company", "/srv/c", B)
    assert down["restricted"] and down["restrictedBy"] == "company"
    valid(provenance.served(down))
    further = provenance.reframe(down, "platform", "/srv/p", A)
    assert further["restrictedBy"] == "platform/company"
    # a second mark nearer to the serving repository does not replace it
    again = provenance.restrict(down)
    assert (
        provenance.reframe(again, "platform", "/srv/p", A)["restrictedBy"]
        == "platform/company"
    )
    kept = provenance.overridden(
        down,
        provenance.location(None, None, None, "x.json"),
        replace()["spec"]["overrides"],
        False,
    )
    assert kept["restricted"] and kept["restrictedBy"] == "company"


@pytest.mark.req("PK-INH-047", "PK-INH-057")
def test_identity_of_candidates_and_the_summary_key() -> None:
    """E-03 with F-09: compared in the providing upstream's frame."""
    in_company = provenance.local(B, "x.json")
    via_platform = provenance.reframe(in_company, "company", "/srv/c", B)
    via_security = provenance.reframe(in_company, "company", "/srv/c", B)
    assert provenance.same(via_platform, via_security)
    other_commit = provenance.reframe(in_company, "company", "/srv/c", A)
    assert not provenance.same(via_platform, other_commit)
    other_name = provenance.reframe(in_company, "corp", "/srv/c", B)
    assert not provenance.same(via_platform, other_name)
    assert provenance.summary_key(via_platform) == provenance.summary_key(
        other_commit
    )
    moved = provenance.reframe(in_company, "company", "/srv/other", B)
    assert provenance.summary_key(via_platform) != provenance.summary_key(moved)
