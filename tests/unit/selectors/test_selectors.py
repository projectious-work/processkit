"""Label selectors and typed references (WP-07)."""

from __future__ import annotations

import pytest

from processkit.core.ontology.references import TypedRef, is_name, parse_ref
from processkit.core.ontology.selectors import SelectorError, parse_selector

ITEMS = {
    "a": {"area": "delivery", "sensitivity": "internal"},
    "b": {"area": "security", "sensitivity": "confidential"},
    "c": {"area": "delivery"},
}


def matched(selector: str) -> list[str]:
    parsed = parse_selector(selector)
    return [name for name, labels in ITEMS.items() if parsed.matches(labels)]


@pytest.mark.req("PK-MODEL-044", "PK-MODEL-067", "PK-MODEL-068")
@pytest.mark.parametrize(
    ("selector", "names"),
    [
        ("area=delivery", ["a", "c"]),
        ("area!=delivery", ["b"]),
        ("sensitivity in (internal,confidential)", ["a", "b"]),
        ("sensitivity notin (confidential)", ["a", "c"]),
        ("sensitivity", ["a", "b"]),
        ("!sensitivity", ["c"]),
        ("area=delivery,sensitivity", ["a"]),
        ("example.com/review-cycle=yearly", []),
        ("", ["a", "b", "c"]),
        ("   ", ["a", "b", "c"]),
        (
            " area = delivery , sensitivity  in ( internal , confidential ) ",
            ["a"],
        ),
        ("! sensitivity", ["c"]),
        ("sensitivity!=", ["a", "b", "c"]),
        ("in", []),
        ("area in(delivery)", ["a", "c"]),
    ],
)
def test_journey_j5_matches(selector: str, names: list[str]) -> None:
    assert matched(selector) == names


@pytest.mark.req("PK-MODEL-045", "PK-MODEL-069")
@pytest.mark.parametrize(
    ("selector", "offset"),
    [
        ("area=delivery,sensitivity in (internal", 38),
        ("area==delivery", 5),
        ('area="delivery"', 5),
        ("sensitivity in ()", 16),
        ("a\tb", 1),
        ("a,", 2),
        ("a b", 2),
        ("a in", 4),
        ("\U0001f600", 0),
        ("a=b,\U0001f600", 4),
        ("x" * 64 + "=1", 0),
        ("a=" + "v" * 64, 2),
        ("a," + "k" * 318, 2),
        ("a" * 4097, 4096),
        ("-a", 0),
    ],
)
def test_invalid_selectors_report_the_offset(
    selector: str, offset: int
) -> None:
    with pytest.raises(SelectorError) as caught:
        parse_selector(selector)
    assert caught.value.offset == offset


@pytest.mark.req("PK-MODEL-067")
def test_in_is_a_key_name_outside_the_set_position() -> None:
    assert parse_selector("in=x").matches({"in": "x"})
    assert parse_selector("in in (a)").matches({"in": "a"})
    assert parse_selector("notin").matches({"notin": ""})


@pytest.mark.req("PK-MODEL-021")
def test_typed_references() -> None:
    assert parse_ref("Standard/git-branching") == TypedRef(
        "Standard", None, "git-branching"
    )
    assert parse_ref("Standard/engineering/api-style") == TypedRef(
        "Standard", "engineering", "api-style"
    )
    assert str(parse_ref("Role/a/b")) == "Role/a/b"
    for bad in (
        "standards/git-branching.json",
        "[x](standards/x.json)",
        "standard/x",
        "Standard/X",
        "Standard/a/b/c",
        "Standard/",
    ):
        assert parse_ref(bad) is None
    assert is_name("a-b1") and not is_name("Bad_Name") and not is_name("a" * 81)
