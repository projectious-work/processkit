"""Text formats and bounded parsing (WP-04)."""

from __future__ import annotations

import json

import pytest

from processkit.core.kernel.limits import Limits
from processkit.core.text import frontmatter, headings
from processkit.core.text.encoding import TextError, decode_text
from processkit.core.text.jsonio import dumps, parse_json
from processkit.core.text.tomlio import parse_toml
from processkit.core.text.yamlsubset import parse_yaml

LIMITS = Limits(1048576, 64, 10000, 262144)


def code_of(call, *args) -> TextError:
    with pytest.raises(TextError) as caught:
        call(*args)
    return caught.value


@pytest.mark.req("PK-STORE-010", "PK-STORE-049")
def test_canonical_writer_rows() -> None:
    value = parse_json(
        '{"b": "é/", "a": 1e2, "c": [], "d": {}, "e": "\\u0001\\t"}', LIMITS
    )
    text = dumps(value)
    assert text == (
        '{\n  "a": 100.0,\n  "b": "é/",\n  "c": [],\n  "d": {},\n'
        '  "e": "\\u0001\\t"\n}\n'
    )
    assert (
        text
        == json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True)
        + "\n"
    )


@pytest.mark.req("PK-STORE-048")
def test_encoding_rules() -> None:
    assert decode_text("é\n".encode()) == "é\n"
    assert code_of(decode_text, b"\xff\xfe").code == "storage.invalid-encoding"
    assert (
        code_of(decode_text, b"\xef\xbb\xbf{}").code
        == "storage.invalid-encoding"
    )
    assert code_of(decode_text, b"a\r\nb").code == "storage.invalid-line-ending"
    assert code_of(decode_text, b"a\rb").code == "storage.invalid-line-ending"


@pytest.mark.req("PK-STORE-049", "PK-SEC-021", "PK-SEC-022")
def test_json_failures_give_one_bounded_error() -> None:
    assert (
        code_of(parse_json, '{"a": 1, "a": 2}', LIMITS).code
        == "storage.duplicate-key"
    )
    error = code_of(parse_json, '{"a": [1, 2', LIMITS)
    assert error.code == "security.malformed-input"
    assert error.evidence["format"] == "json" and error.evidence["line"] == 1
    assert (
        code_of(parse_json, "[NaN]", LIMITS).code == "security.malformed-input"
    )
    deep = "[" * 65 + "]" * 65
    error = code_of(parse_json, deep, LIMITS)
    assert error.code == "security.limit-exceeded"
    assert error.evidence == {
        "limit": "limits.nesting-depth",
        "maximum": 64,
        "line": 1,
        "column": 65,
    }
    assert parse_json("[" * 64 + "]" * 64, LIMITS)
    wide = "{" + ",".join(f'"k{i}": 0' for i in range(10001)) + "}"
    assert (
        code_of(parse_json, wide, LIMITS).evidence["limit"]
        == "limits.collection-items"
    )
    long = json.dumps("x" * 262145)
    assert (
        code_of(parse_json, long, LIMITS).evidence["limit"]
        == "limits.string-bytes"
    )
    assert parse_json(json.dumps("x" * 262144), LIMITS)
    assert (
        code_of(parse_json, "[" * (16 << 20), LIMITS).code
        == "security.limit-exceeded"
    )


@pytest.mark.req("PK-STORE-052")
def test_yaml_core_schema_typing() -> None:
    value = parse_yaml(
        "a: no\nb: 2026-11-08\nc: 12\nd: 1.5\ne: true\nf: ~\ng: 'x'\n"
        "h: [1, two]\ni: {k: v}\nj: |\n  text\nk: on\nl: 0o17\n# note\n",
        LIMITS,
    )
    assert value == {
        "a": "no",
        "b": "2026-11-08",
        "c": 12,
        "d": 1.5,
        "e": True,
        "f": None,
        "g": "x",
        "h": [1, "two"],
        "i": {"k": "v"},
        "j": "text\n",
        "k": "on",
        "l": 15,
    }


@pytest.mark.req("PK-STORE-052", "PK-STORE-049")
@pytest.mark.parametrize(
    ("text", "code"),
    [
        ("a: &x 1\nb: *x\n", "storage.unsafe-yaml"),
        ("a: !!python/object:os.system x\n", "storage.unsafe-yaml"),
        ("base: {a: 1}\nb:\n  <<: {c: 1}\n", "storage.unsafe-yaml"),
        ("? a\n: 1\n", "storage.unsafe-yaml"),
        ("%YAML 1.2\n---\na: 1\n", "storage.unsafe-yaml"),
        ("a: 1\n...\n---\nb: 2\n", "storage.unsafe-yaml"),
        ("a: 1\na: 2\n", "storage.duplicate-key"),
        ("a: [1, 2\n", "security.malformed-input"),
        ("[a]: 1\n", "storage.unsafe-yaml"),
    ],
)
def test_yaml_forbidden_constructs(text: str, code: str) -> None:
    assert code_of(parse_yaml, text, LIMITS).code == code


@pytest.mark.req("PK-SEC-021", "PK-STORE-052")
def test_yaml_limits() -> None:
    deep = "a: " + "[" * 65 + "]" * 65 + "\n"
    assert (
        code_of(parse_yaml, deep, LIMITS).evidence["limit"]
        == "limits.nesting-depth"
    )


@pytest.mark.req("PK-STORE-051", "PK-STORE-053")
def test_front_matter_delimiters() -> None:
    meta, parts = frontmatter.parse("---\na: 1\n---\n\n# Body\n", LIMITS)
    assert (
        meta == {"a": 1} and parts.body == "\n# Body\n" and parts.form == "yaml"
    )
    meta, parts = frontmatter.parse('---json\n{"a": 1}\n---\nBody', LIMITS)
    assert meta == {"a": 1} and parts.body == "Body" and parts.form == "json"
    meta, parts = frontmatter.parse("# Title\n---\n", LIMITS)
    assert meta is None and parts.body == "# Title\n---\n"
    meta, parts = frontmatter.parse("--- \na: 1\n---\n", LIMITS)
    assert meta is None
    for text in (
        "---\na: 1\n",
        "---",
        "---\n- a\n---\n",
        "---json\n[1]\n---\n",
    ):
        error = code_of(frontmatter.parse, text, LIMITS)
        assert error.code == "storage.front-matter-delimiter"
    error = code_of(frontmatter.parse, "---json\n{\n---\n", LIMITS)
    assert error.code == "security.malformed-input"
    assert frontmatter.join_json({"b": 1, "a": 2}, "x\n") == (
        '---json\n{\n  "a": 2,\n  "b": 1\n}\n---\nx\n'
    )


@pytest.mark.req("PK-SEC-021")
def test_toml_reader() -> None:
    assert parse_toml(b"schema-version = 1\n", 100) == {"schema-version": 1}
    error = code_of(parse_toml, b"[limits\nfile-bytes = 1", 100)
    assert error.code == "security.malformed-input"
    assert error.evidence["format"] == "toml" and "line" in error.evidence
    assert (
        code_of(parse_toml, b"x" * 101, 100).code == "security.limit-exceeded"
    )
    assert code_of(parse_toml, b"\xff", 100).code == "security.malformed-input"


@pytest.mark.req("PK-DOC-005")
def test_heading_index_ids_and_sections() -> None:
    text = (
        "# Onboarding\n\nIntro.\n\n## First day\n\nA.\n\n## First day\n\nB.\n"
    )
    index = headings.heading_index(text)
    assert [h.entry() for h in index] == [
        {"id": "onboarding", "level": 1, "title": "Onboarding"},
        {"id": "first-day", "level": 2, "title": "First day"},
        {"id": "first-day-1", "level": 2, "title": "First day"},
    ]
    assert headings.section_body(text, index[1]) == "## First day\n\nA.\n\n"
    assert headings.section_body(text, index[2]) == "## First day\n\nB.\n"
    assert headings.section_body(text, index[0]) == text


@pytest.mark.req("PK-DOC-005")
def test_headings_skip_code_and_html_and_read_setext() -> None:
    text = (
        "Title *here*\n=====\n\n```\n# not one\n```\n\n    # indented\n\n"
        "<div>\n# html\n</div>\n\n<!--\n# comment\n-->\n\n"
        "Sub `code`\n---\n\n### Third ###\n\n#hashtag\n\n"
        "####### seven\n\n# !!!\n"
    )
    index = headings.heading_index(text)
    assert [(h.level, h.title, h.id) for h in index] == [
        (1, "Title here", "title-here"),
        (2, "Sub code", "sub-code"),
        (3, "Third", "third"),
        (1, "!!!", "section"),
    ]
