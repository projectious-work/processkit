"""ontology@v1 J5: the label-selector grammar through `get TYPE -l`."""

from __future__ import annotations

import pytest

import helpers_part1 as h

EXAMPLES = h.interfaces("ontology")["selectors"]["invalid_selector"][
    "examples"]


@pytest.fixture
def labelled(cli, git, repo):
    """J5 preconditions: Standards a, b, c and an annotation on a."""
    h.governing(cli, git, repo)
    h.write_item(repo, h.standard(
        "a",
        labels={"area": "delivery", "sensitivity": "internal"},
        annotations={"example.com/review-cycle": "yearly"},
    ))
    h.write_item(repo, h.standard(
        "b", labels={"area": "security",
                     "sensitivity": "confidential"}))
    h.write_item(repo, h.standard("c", labels={"area": "delivery"}))
    git.commit_all(repo, "add labelled standards")
    return repo


def select(cli, repo, selector):
    return cli("get", "Standard", "-l", selector, "-o", "json", cwd=repo)


MATCHING = [
    # J5 steps 1 to 8
    ("area=delivery", ["a", "c"]),
    ("area!=delivery", ["b"]),
    ("sensitivity in (internal,confidential)", ["a", "b"]),
    ("sensitivity notin (confidential)", ["a", "c"]),
    ("sensitivity", ["a", "b"]),
    ("!sensitivity", ["c"]),
    ("area=delivery,sensitivity", ["a"]),
    ("example.com/review-cycle=yearly", []),
    # J5 steps 11, 12, 15
    ("", ["a", "b", "c"]),
    ("   ", ["a", "b", "c"]),
    (" area = delivery , sensitivity  in ( internal , confidential ) ",
     ["a"]),
    ("! sensitivity", ["c"]),
    # further derivations of the grammar
    ("sensitivity!=confidential", ["a", "c"]),
    ("sensitivity notin (internal,confidential)", ["c"]),
    ("area in (delivery)", ["a", "c"]),
    ("area in(security)", ["b"]),
    ("area=delivery,!sensitivity", ["c"]),
    ("area=delivery,area=security", []),
    ("area=", []),
    ("area!=", ["a", "b", "c"]),
    ("missing", []),
    ("!missing", ["a", "b", "c"]),
    ("in", []),
    ("notin", []),
    ("example.com/review-cycle", []),
]


@pytest.mark.req("PK-MODEL-044", "PK-MODEL-045", "PK-MODEL-067",
                 "PK-MODEL-068", "PK-MODEL-012", "ontology/J5")
@pytest.mark.parametrize(("selector", "expected"), MATCHING)
def test_selector_matches(cli, labelled, selector, expected):
    assert h.list_names(select(cli, labelled, selector)) == expected


@pytest.mark.req("PK-MODEL-012", "ontology/J5")
def test_annotations_are_not_selectable(cli, labelled):
    """J5 step 8, with the annotation's own key and value."""
    assert h.list_names(
        select(cli, labelled, "example.com/review-cycle=yearly")) == []
    assert h.list_names(
        select(cli, labelled, "example.com/review-cycle!=yearly")
    ) == ["a", "b", "c"]


@pytest.mark.req("PK-MODEL-067", "ontology/J5")
def test_long_form_selector_option(cli, labelled):
    result = cli("get", "Standard", "--selector", "area=security", "-o",
                 "json", cwd=labelled)
    assert h.list_names(result) == ["b"]


REJECTED = [(e["selector"], e["offset"]) for e in EXAMPLES] + [
    ("area=delivery,", 14),          # ends too early: selector length
    ("area in", 7),
    ("area in (", 9),
    ("area in (a,", 11),
    ("area notin ()", 12),
    ("!", 1),
    (",area", 0),
    ("area='delivery'", 5),
    ("area=delivery sensitivity", 14),
    ("area\t=delivery", 4),          # whitespace other than U+0020
    ("area=delivery\n", 13),
    ("area = é", 7),
    ("area=a=b", 6),
    ("(a)", 0),
]


@pytest.mark.req("PK-MODEL-045", "PK-MODEL-067", "PK-MODEL-069",
                 "PK-MODEL-061", "ontology/J5")
@pytest.mark.parametrize(("selector", "offset"), REJECTED)
def test_invalid_selector_is_rejected_with_offset(
    cli, labelled, selector, offset
):
    result = select(cli, labelled, selector)
    assert result.returncode != 0, h.describe_run(result)
    found = h.diagnostics(result, "ontology.invalid-selector")
    assert len(found) == 1, h.describe_run(result)
    assert found[0]["severity"] == "error"
    assert h.selector_offset(found[0]) == offset
    assert h.envelope(result)["outcome"] == "failed"
    assert h.served_names(result) == []


@pytest.mark.req("PK-MODEL-069", "ontology/J5")
def test_journey_examples_have_the_catalogued_offsets():
    """J5 steps 9, 10, 13, 14 expect offsets 38, 5, 5, and 16."""
    assert dict((e["selector"], e["offset"]) for e in EXAMPLES) == {
        "area=delivery,sensitivity in (internal": 38,
        "area==delivery": 5,
        'area="delivery"': 5,
        "sensitivity in ()": 16,
    }


@pytest.mark.req("PK-MODEL-067", "PK-MODEL-045")
def test_selector_longer_than_4096_code_points_is_rejected(
    cli, labelled
):
    requirement = "area=delivery"
    selector = ",".join([requirement] * 293)       # 4101 code points
    assert len(selector) > 4096
    result = select(cli, labelled, selector)
    assert result.returncode != 0, h.describe_run(result)
    assert h.diagnostics(result, "ontology.invalid-selector")

    selector = ",".join([requirement] * 292)       # 4087 code points
    assert len(selector) <= 4096
    assert h.list_names(select(cli, labelled, selector)) == ["a", "c"]
