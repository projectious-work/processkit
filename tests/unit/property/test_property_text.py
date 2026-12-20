"""Property tests of the text parsers: decoder, JSON, YAML subset, TOML,
front matter, headings (VER-044; PK-STORE-048..051, PK-SEC-021/022).

Properties: the only exception is ``TextError``; a returned value can be
written back; the deterministic serialization round-trips; limits hold.
"""

from __future__ import annotations

import json

from hypothesis import given, settings
from hypothesis import strategies as st

from processkit.core.kernel.limits import Limits
from processkit.core.text import frontmatter, headings
from processkit.core.text.encoding import TextError, decode_text
from processkit.core.text.jsonio import dumps, parse_json
from processkit.core.text.tomlio import parse_toml
from processkit.core.text.yamlsubset import parse_yaml

LIMITS = Limits(1048576, 64, 10000, 262144)
TIGHT = Limits(4096, 6, 8, 64)

# Text biased to the characters the grammars care about.
GRAMMAR = st.text(
    alphabet=st.sampled_from(list("-:#[]{}\"' \n\t&*!|>%,?@`.0123456789abxe~")),
    max_size=200,
)
ANY_TEXT = st.one_of(GRAMMAR, st.text(max_size=200))

JSON_VALUE = st.recursive(
    st.none()
    | st.booleans()
    | st.integers(-(2**63), 2**63)
    | st.floats(allow_nan=False, allow_infinity=False)
    | st.text(
        alphabet=st.characters(blacklist_categories=("Cs",)), max_size=20
    ),
    lambda inner: (
        st.lists(inner, max_size=4)
        | st.dictionaries(
            st.text(
                alphabet=st.characters(blacklist_categories=("Cs",)), max_size=8
            ),
            inner,
            max_size=4,
        )
    ),
    max_leaves=15,
)


def only_text_error(call, *args) -> object:
    try:
        return call(*args)
    except TextError as error:
        assert error.code
        return None


@given(st.binary(max_size=300))
def test_decode_text_never_raises_other_than_text_error(data: bytes) -> None:
    text = only_text_error(decode_text, data)
    if text is not None:
        assert "\r" not in text and not text.startswith("\ufeff")
        assert text.encode("utf-8") == data


@given(ANY_TEXT)
def test_parse_json_total(text: str) -> None:
    value = only_text_error(parse_json, text, LIMITS)
    if value is not None or text.strip() == "null":
        # Whatever is accepted can be written back (PK-STORE-050).
        dumps(value).encode("utf-8")


@given(JSON_VALUE)
def test_json_dumps_round_trips(value: object) -> None:
    text = dumps(value)
    assert text.endswith("\n")
    assert parse_json(text, LIMITS) == value
    assert dumps(parse_json(text, LIMITS)) == text  # deterministic


@given(JSON_VALUE)
def test_json_accepts_standard_json_only_once(value: object) -> None:
    text = json.dumps(value)
    assert parse_json(text, LIMITS) == json.loads(text)


@given(st.integers(1, 200))
def test_json_depth_limit_holds(depth: int) -> None:
    text = "[" * depth + "]" * depth
    try:
        parse_json(text, LIMITS)
    except TextError as error:
        assert depth > LIMITS.nesting_depth
        assert error.code == "security.limit-exceeded"
    else:
        assert depth <= LIMITS.nesting_depth


@given(st.lists(st.integers(0, 9), min_size=0, max_size=40))
def test_json_collection_limit_holds(items: list[int]) -> None:
    text = json.dumps(items)
    try:
        parse_json(text, TIGHT)
    except TextError as error:
        assert error.code == "security.limit-exceeded"
        assert len(items) > TIGHT.collection_items
    else:
        assert len(items) <= TIGHT.collection_items


@given(ANY_TEXT)
def test_parse_yaml_total(text: str) -> None:
    value = only_text_error(parse_yaml, text, LIMITS)
    if value is not None:
        dumps(value).encode("utf-8")  # JSON-clean, finite, no surrogates


@given(ANY_TEXT)
def test_parse_yaml_respects_tight_limits(text: str) -> None:
    only_text_error(parse_yaml, text, TIGHT)


@given(
    st.dictionaries(
        st.from_regex(r"[a-z][a-z0-9_]{0,8}", fullmatch=True),
        st.one_of(
            st.integers(-1000, 1000),
            st.booleans(),
            st.from_regex(r"[a-z][a-z ]{0,10}[a-z]", fullmatch=True),
        ),
        max_size=6,
    )
)
def test_yaml_reads_flat_json_mapping_alike(mapping: dict) -> None:
    # JSON is the YAML flow style; both readers agree on plain data.
    text = json.dumps(mapping)
    assert parse_yaml(text + "\n", LIMITS) == parse_json(text, LIMITS)


@given(st.binary(max_size=300))
def test_parse_toml_total_and_bounded(data: bytes) -> None:
    only_text_error(parse_toml, data, 1024)
    if len(data) > 1024:
        try:
            parse_toml(data, 1024)
        except TextError as error:
            assert error.code == "security.limit-exceeded"
        else:
            raise AssertionError("oversize input accepted")


@given(ANY_TEXT)
def test_front_matter_split_and_parse_total(text: str) -> None:
    only_text_error(frontmatter.split, text)
    only_text_error(frontmatter.parse, text, LIMITS)
    for prefix in ("---\n", "---json\n"):
        only_text_error(frontmatter.parse, prefix + text, LIMITS)


@given(
    st.dictionaries(
        st.from_regex(r"[a-z]{1,8}", fullmatch=True),
        st.integers(-100, 100),
        max_size=4,
    ),
    st.text(alphabet=st.characters(blacklist_categories=("Cs",)), max_size=60),
)
def test_json_front_matter_round_trips(meta: dict, body: str) -> None:
    text = frontmatter.join_json(meta, body)
    value, parts = frontmatter.parse(text, LIMITS)
    assert value == meta
    assert parts.body == body


@settings(max_examples=40)
@given(ANY_TEXT)
def test_heading_index_total_and_consistent(text: str) -> None:
    found = headings.heading_index(text)
    lines = text.count("\n") + 1
    ids = [item.id for item in found]
    assert len(ids) == len(set(ids))
    for item in found:
        assert 1 <= item.level <= 6
        assert 0 <= item.start <= item.end <= lines
        headings.section_body(text, item)
