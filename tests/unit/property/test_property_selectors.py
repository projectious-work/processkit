"""Property tests of the selector grammar (VER-044; PK-ONT selectors)."""

from __future__ import annotations

from hypothesis import example, given
from hypothesis import strategies as st

from processkit.core.ontology.selectors import (
    MAX_LENGTH,
    Selector,
    SelectorError,
    parse_selector,
)

GRAMMAR = st.lists(
    st.sampled_from(list("abz09=!(),/._- ") + [" in ", " notin ", "!=", "=="]),
    max_size=30,
).map("".join)
LABELS = st.dictionaries(
    st.from_regex(r"[a-z]{1,4}", fullmatch=True),
    st.from_regex(r"[a-z0-9]{1,4}", fullmatch=True),
    max_size=4,
)


@given(st.one_of(GRAMMAR, st.text(max_size=120)))
@example("")
@example("a in (")
def test_parse_selector_total(text: str) -> None:
    try:
        selector = parse_selector(text)
    except SelectorError as error:
        assert 0 <= error.offset <= max(len(text), MAX_LENGTH)
    else:
        assert isinstance(selector, Selector)


@given(GRAMMAR, LABELS)
def test_accepted_selector_matches_without_raising(
    text: str, labels: dict
) -> None:
    try:
        selector = parse_selector(text)
    except SelectorError:
        return
    assert isinstance(selector.matches(labels), bool)


@given(st.integers(MAX_LENGTH + 1, MAX_LENGTH + 500))
def test_oversize_selector_is_rejected(size: int) -> None:
    try:
        parse_selector("a" * size)
    except SelectorError:
        return
    raise AssertionError("oversize selector accepted")
