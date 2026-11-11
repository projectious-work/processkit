"""repository-storage@v1 journeys 4, 5, 13: encoding, front matter, the
safe YAML subset, and deterministic serialization by `format`."""

from __future__ import annotations

import json
import os
import stat

import pytest

import helpers_part1 as h

RULE = "context/standards/example-rule.json"
DECISION = "context/decisions/example-decision.md"
SKILL_MD = "context/skills/example-skill/SKILL.md"


@pytest.fixture
def j1(cli, git, repo):
    return h.journey1(cli, git, repo)


def validate(cli, repo, *args):
    return cli("validate", *args, "-o", "json", cwd=repo)


def fmt(cli, repo, *args):
    return cli("format", *args, "-o", "json", cwd=repo)


def write_decision(repo, text: str, name: str = "example-decision"):
    return h.write_text(h.decision_path(repo, name), text)


def yaml_decision(front: str, body: str = "\nNotes.\n") -> str:
    return "---\n" + front + "---\n" + body


FRONT = """\
apiVersion: processkit.projectious.work/v1
kind: DecisionRecord
metadata:
  name: example-decision
  labels:
    area: delivery
spec:
  title: Example decision
  status: proposed
  date: 2026-11-08
  deciders:
    - Synthetic decider
  summary: A synthetic decision.
  triggers:
    - Testing front matter
  context: Synthetic context.
  decision: no
  consequences: Synthetic consequences.
"""


# --------------------------------------------------------- journey 13 --

@pytest.mark.req("PK-STORE-048", "PK-STORE-010",
                 "repository-storage/J13")
@pytest.mark.parametrize(
    ("name", "data", "code"),
    [
        ("latin", h.dump(h.standard("latin")).encode("utf-8")
         .replace(b"Standard latin", b"Standard \xe9\xff"),
         "storage.invalid-encoding"),
        ("bom", b"\xef\xbb\xbf" + h.dump(h.standard("bom")).encode(),
         "storage.invalid-encoding"),
        ("crlf", h.dump(h.standard("crlf")).replace("\n", "\r\n")
         .encode(), "storage.invalid-line-ending"),
        ("lone-cr", h.dump(h.standard("lone-cr")).replace(
            "Standard lone-cr", "Standard\rlone-cr").encode(),
         "storage.invalid-line-ending"),
    ],
)
def test_encoding_and_line_endings(cli, j1, name, data, code):
    path = j1 / "context" / "standards" / f"{name}.json"
    path.write_bytes(data)
    result = validate(cli, j1)
    h.assert_diag(result, code, file=h.rel(j1, path),
                  category="validation")
    h.assert_no_diag(result, code, file=RULE)
    names = h.served_names(cli("get", "Standard", "-o", "json", cwd=j1))
    assert "example-rule" in names


@pytest.mark.req("PK-STORE-049", "repository-storage/J13")
@pytest.mark.parametrize("nested", [False, True])
def test_repeated_json_key_is_rejected(cli, j1, nested):
    text = h.dump(h.standard("twice"))
    if nested:
        text = text.replace(
            '"name": "twice"', '"name": "twice",\n    "name": "twice"')
    else:
        text = text.replace(
            '{\n', '{\n  "kind": "Standard",\n', 1)
    assert text.count('"kind"') == 2 or text.count('"name"') == 2
    path = h.write_text(j1 / "context/standards/twice.json", text)
    result = validate(cli, j1)
    h.assert_diag(result, "storage.duplicate-key",
                  file=h.rel(j1, path), category="validation")
    names = h.served_names(cli("get", "Standard", "-o", "json", cwd=j1))
    assert "example-rule" in names


@pytest.mark.req("PK-STORE-048")
def test_markdown_with_a_carriage_return_is_rejected(cli, j1):
    write_decision(j1, yaml_decision(FRONT).replace("\n", "\r\n"))
    h.assert_diag(validate(cli, j1), "storage.invalid-line-ending",
                  file=DECISION)


# ---------------------------------------------------------- journey 5 --

@pytest.mark.req("PK-STORE-011", "PK-STORE-012", "PK-STORE-051",
                 "PK-STORE-052", "repository-storage/J5")
def test_yaml_front_matter_keeps_plain_scalars_as_strings(cli, j1):
    """`no` and `2026-11-08` are strings; the schema requires both."""
    write_decision(j1, yaml_decision(FRONT))
    h.assert_ok(validate(cli, j1))
    result = cli("get", "DecisionRecord", "example-decision", "-o",
                 "json", cwd=j1)
    spec = h.assert_ok(result)["data"]["spec"]
    assert spec["decision"] == "no"
    assert spec["date"] == "2026-11-08"


@pytest.mark.req("PK-STORE-052", "repository-storage/J5")
def test_yaml_subset_allows_block_flow_quoted_and_folded_forms(cli, j1):
    front = FRONT.replace(
        "  deciders:\n    - Synthetic decider\n",
        "  deciders: [Synthetic decider, 'Second: decider']\n",
    ).replace(
        "  context: Synthetic context.\n",
        "  # a comment\n  context: |\n    Literal context.\n"
        "    Second line.\n",
    ).replace(
        "  consequences: Synthetic consequences.\n",
        "  consequences: >\n    Folded\n    consequences.\n",
    ).replace(
        "  summary: A synthetic decision.\n",
        '  summary: "A \\"quoted\\" summary: yes"\n',
    )
    assert front != FRONT
    write_decision(j1, yaml_decision(front))
    h.assert_ok(validate(cli, j1))


@pytest.mark.req("PK-STORE-051", "PK-STORE-012",
                 "repository-storage/J4")
def test_json_front_matter_is_read(cli, j1):
    front = h.decision_front_matter("example-decision")
    write_decision(j1, "---json\n" + h.dump(front) + "---\n\nNotes.\n")
    h.assert_ok(validate(cli, j1))
    data = h.assert_ok(cli(
        "get", "DecisionRecord", "example-decision", "-o", "json",
        cwd=j1))["data"]
    assert data["spec"]["title"] == front["spec"]["title"]


@pytest.mark.req("PK-STORE-011", "PK-STORE-053",
                 "repository-storage/J5")
def test_prose_is_not_read_as_structure(cli, j1):
    front = FRONT.replace("  decision: no\n", "")
    assert front != FRONT
    body = "\n## Decision\n\ndecision: Use trunk-based development.\n"
    write_decision(j1, yaml_decision(front, body))
    result = validate(cli, j1)
    assert result.returncode == h.EXIT_VALIDATION, h.describe_run(result)
    found = [d for d in h.diagnostics(result)
             if d.get("file") == DECISION and d["severity"] == "error"]
    assert found, h.describe_run(result)
    assert any(d.get("pointer") == "/spec/decision" for d in found)


UNSAFE = {
    "anchor-and-alias": FRONT.replace(
        "  labels:\n    area: delivery\n",
        "  labels: &shared\n    area: delivery\n  annotations: *shared\n",
    ),
    "tag": FRONT.replace(
        "  summary: A synthetic decision.\n",
        "  summary: !!python/object/apply:os.system "
        "['touch PK_TAG_MARKER']\n",
    ),
    "local-tag": FRONT.replace(
        "  title: Example decision\n", "  title: !custom Example\n"),
    "merge-key": FRONT.replace(
        "  labels:\n    area: delivery\n",
        "  <<: {labels: {area: delivery}}\n",
    ),
    "explicit-key": FRONT.replace(
        "  title: Example decision\n",
        "  ? title\n  : Example decision\n",
    ),
    "yaml-directive": "%YAML 1.2\n" + FRONT,
    "second-document": FRONT.replace(
        "spec:\n", "...\nspec:\n"),
}


@pytest.mark.req("PK-STORE-012", "PK-STORE-052",
                 "repository-storage/J5")
@pytest.mark.parametrize("construct", sorted(UNSAFE))
def test_yaml_outside_the_safe_subset_is_rejected(cli, j1, construct):
    front = UNSAFE[construct]
    assert front != FRONT
    write_decision(j1, yaml_decision(front))
    result = validate(cli, j1)
    diag = h.assert_diag(result, "storage.unsafe-yaml", file=DECISION,
                         category="validation")
    assert len(json.dumps(diag).encode("utf-8")) <= 4096
    # nothing is expanded or executed
    assert not list(j1.rglob("PK_TAG_MARKER"))
    assert "PK_TAG_MARKER" not in json.dumps(diag)
    names = h.served_names(cli("get", "Standard", "-o", "json", cwd=j1))
    assert names == ["example-rule"]


@pytest.mark.req("PK-STORE-049", "PK-STORE-052",
                 "repository-storage/J5")
def test_repeated_yaml_key_is_rejected(cli, j1):
    front = FRONT.replace(
        "  title: Example decision\n",
        "  title: Example decision\n  title: Second title\n",
    )
    write_decision(j1, yaml_decision(front))
    h.assert_diag(validate(cli, j1), "storage.duplicate-key",
                  file=DECISION, category="validation")


@pytest.mark.req("PK-STORE-051", "PK-STORE-012",
                 "repository-storage/J5")
@pytest.mark.parametrize(
    "text",
    [
        "---\n" + FRONT + "\nNotes without a closing delimiter.\n",
        "---json\n" + h.dump(h.decision_front_matter(
            "example-decision")) + "\nNo closing delimiter.\n",
        # the closing line must be exactly `---`
        "---\n" + FRONT + "--- \n\nNotes.\n",
        "---\n" + FRONT + "----\n\nNotes.\n",
    ],
)
def test_unclosed_front_matter(cli, j1, text):
    write_decision(j1, text)
    h.assert_diag(validate(cli, j1), "storage.front-matter-delimiter",
                  file=DECISION, category="validation")


@pytest.mark.req("PK-STORE-051", "repository-storage/J5")
@pytest.mark.parametrize(
    "text",
    [
        "---\n- one\n- two\n---\n\nNotes.\n",
        "---\njust a scalar\n---\n\nNotes.\n",
        "---json\n[1, 2]\n---\n\nNotes.\n",
        '---json\n"text"\n---\n\nNotes.\n',
    ],
)
def test_front_matter_must_be_one_object_or_mapping(cli, j1, text):
    write_decision(j1, text)
    h.assert_diag(validate(cli, j1), "storage.front-matter-delimiter",
                  file=DECISION, category="validation")


@pytest.mark.req("PK-STORE-054", "PK-STORE-046",
                 "repository-storage/J5")
def test_skill_md_front_matter_name_must_match(cli, j1):
    body = "\n# Example skill\n\nInstructions.\n"
    h.write_text(j1 / SKILL_MD, "---\nname: other-name\n---\n" + body)
    result = validate(cli, j1)
    h.assert_diag(result, "storage.location-mismatch",
                  category="validation")
    assert [d for d in h.diagnostics(result, "storage.location-mismatch")
            if d.get("file", "").startswith(
                "context/skills/example-skill")]

    h.write_text(
        j1 / SKILL_MD,
        "---\nname: example-skill\n"
        "description: Does a synthetic thing; use it in tests.\n"
        "x-unknown-field: kept and not interpreted\n"
        "kind: NotInterpreted\n---\n" + body,
    )
    result = validate(cli, j1)
    h.assert_ok(result)
    assert SKILL_MD not in h.files_named(result)


@pytest.mark.req("PK-STORE-054")
def test_skill_fields_come_from_skill_json_only(cli, j1):
    """Front matter of SKILL.md is not a source of structured fields."""
    h.write_text(
        j1 / SKILL_MD,
        "---\nname: example-skill\ntitle: Title from SKILL.md\n"
        "version: 9.9.9\n---\n\n# Body\n",
    )
    h.assert_ok(validate(cli, j1))
    data = h.assert_ok(cli(
        "get", "Skill", "example-skill", "-o", "json", cwd=j1))["data"]
    expected = json.loads(h.example("skill.template.json"))["spec"]
    assert data["spec"]["title"] == expected["title"]
    assert data["spec"]["version"] == expected["version"]


@pytest.mark.req("PK-STORE-054")
def test_skill_md_without_front_matter_is_valid(cli, j1):
    h.write_text(j1 / SKILL_MD, "# Example skill\n\nInstructions.\n")
    h.assert_ok(validate(cli, j1))


# ---------------------------------------------------------- journey 4 --

def messy_rule() -> tuple[str, str]:
    """Journey 4 step 1: the file as rewritten, and what `format` must
    produce from it."""
    item = h.standard("example-rule")
    item["spec"]["summary"] = "Résumé of the rules for src/ and docs/ é."
    item["x"] = "__NUMBER__"
    text = h.messy(item).replace('"__NUMBER__"', "1e2")
    assert "1e2" in text and "\\u00e9" not in text
    expected = h.dump(json.loads(text))
    assert '"x": 100.0' in expected
    return text.replace("\n", "\r\n"), expected


def messy_decision() -> tuple[str, str]:
    front = h.decision_front_matter("example-decision")
    body = "\nNotes with  two spaces, a tab\tand `---json` inside.\n"
    text = "---json\n" + h.messy(front) + "\n---\n" + body
    expected = "---json\n" + h.dump(front) + "---\n" + body
    return text, expected


@pytest.mark.req("PK-STORE-010", "PK-STORE-049", "PK-STORE-050",
                 "PK-STORE-057", "PK-STORE-020", "PK-STORE-058",
                 "PK-STORE-021", "repository-storage/J4")
def test_format_writes_deterministic_serialization(cli, git, j1):
    rule_text, rule_expected = messy_rule()
    decision_text, decision_expected = messy_decision()
    (j1 / RULE).write_bytes(rule_text.encode("utf-8"))
    (j1 / DECISION).write_bytes(decision_text.encode("utf-8"))
    git.commit_all(j1, "unformatted content")
    before = {p: h.file_digest(j1 / p) for p in (RULE, DECISION)}

    first = h.assert_ok(fmt(cli, j1, "--yes"))
    assert first["command"] == "format"
    h.assert_schema(first, "cli", "result-envelope.schema.json")
    assert (j1 / RULE).read_bytes() == rule_expected.encode("utf-8")
    assert (j1 / DECISION).read_bytes() == \
        decision_expected.encode("utf-8")
    after = {p: h.file_digest(j1 / p) for p in (RULE, DECISION)}

    expected_changes = [
        {"path": p, "action": "replace", "digest_before": before[p],
         "digest_after": after[p]}
        for p in sorted((RULE, DECISION))
    ]
    assert first["plan"]["changes"] == expected_changes
    assert first["changes"] == expected_changes
    for entry in first["changes"]:
        h.assert_schema(entry, "repository-storage",
                        "file-change.schema.json")
    assert h.porcelain(git, j1) == sorted((RULE, DECISION))

    second = h.assert_ok(fmt(cli, j1, "--yes"))
    assert second["plan"]["changes"] == []
    assert second["changes"] == []
    assert {p: h.file_digest(j1 / p) for p in (RULE, DECISION)} == after

    git.commit_all(j1, "formatted")
    clean = h.assert_ok(fmt(cli, j1))
    assert clean["plan"]["changes"] == []
    assert clean["changes"] == []
    assert h.porcelain(git, j1) == []
    assert h.temp_files(j1) == []


@pytest.mark.req("PK-STORE-050", "PK-STORE-010")
def test_format_keeps_yaml_front_matter_and_body_bytes(cli, git, j1):
    original = yaml_decision(
        FRONT.replace("  decision: no\n",
                      "  decision:    no   # odd spacing kept\n"),
        "\nBody  with trailing spaces  \n\n\n",
    )
    crlf = original.replace("\n", "\r\n")
    (j1 / DECISION).write_bytes(crlf.encode("utf-8"))
    git.commit_all(j1, "crlf decision")

    doc = h.assert_ok(fmt(cli, j1, "--yes"))
    assert [c["path"] for c in doc["changes"]] == [DECISION]
    # CR removed, everything else byte for byte, exactly one final LF
    assert (j1 / DECISION).read_bytes() == \
        (original.rstrip("\n") + "\n").encode("utf-8")


@pytest.mark.req("PK-STORE-050")
def test_format_ends_a_document_with_exactly_one_line_feed(
    cli, git, j1
):
    guide = j1 / "context" / "documents" / "guide.md"
    guide.write_bytes(b"# Guide\r\rSynthetic handbook page.")
    git.commit_all(j1, "guide without newline")
    doc = h.assert_ok(fmt(cli, j1, "--yes"))
    assert [c["path"] for c in doc["changes"]] == \
        ["context/documents/guide.md"]
    assert guide.read_bytes() == b"# Guide\n\nSynthetic handbook page.\n"


@pytest.mark.req("PK-STORE-050", "PK-STORE-057")
def test_format_skips_files_already_in_deterministic_form(cli, j1):
    doc = h.assert_ok(fmt(cli, j1, "--yes"))
    assert doc["plan"]["changes"] == []
    assert doc["changes"] == []


@pytest.mark.req("PK-STORE-050")
@pytest.mark.parametrize(
    ("data", "code"),
    [
        (h.dump(h.standard("broken")).replace(
            "{\n", '{\n  "kind": "Standard",\n', 1).encode(),
         "storage.duplicate-key"),
        (b"\xef\xbb\xbf{}\n", "storage.invalid-encoding"),
        (b'{"kind": "\xff"}\n', "storage.invalid-encoding"),
    ],
)
def test_format_reports_and_keeps_a_file_it_cannot_parse(
    cli, git, j1, data, code
):
    path = j1 / "context" / "standards" / "broken.json"
    path.write_bytes(data)
    git.commit_all(j1, "broken file")
    result = fmt(cli, j1, "--yes")
    found = [d for d in h.diagnostics(result, code)
             if d.get("file") == h.rel(j1, path)]
    assert found, h.describe_run(result)
    assert path.read_bytes() == data
    doc = h.envelope(result)
    assert h.rel(j1, path) not in [
        c["path"] for c in doc.get("changes", [])]


@pytest.mark.req("PK-STORE-050")
def test_format_leaves_configuration_and_extra_skill_files_alone(
    cli, git, j1
):
    extra = j1 / "context" / "skills" / "example-skill" / "data.json"
    extra.write_text(h.messy({"b": 1, "a": [1, 2]}), "utf-8")
    git.commit_all(j1, "extra files")
    before = h.repo_files(j1)
    doc = h.assert_ok(fmt(cli, j1, "--yes"))
    paths = [c["path"] for c in doc["changes"]]
    assert h.rel(j1, extra) not in paths
    assert "processkit.toml" not in paths
    after = h.repo_files(j1)
    assert after[h.rel(j1, extra)] == before[h.rel(j1, extra)]
    assert after["processkit.toml"] == before["processkit.toml"]


@pytest.mark.req("PK-STORE-050", "PK-STORE-047")
@pytest.mark.parametrize("selection", ["path", "type-and-name"])
def test_format_can_be_limited_to_named_items(
    cli, git, j1, selection
):
    first = h.write_text(j1 / "context/standards/first.json",
                         h.messy(h.standard("first")))
    second = h.write_text(j1 / "context/standards/second.json",
                          h.messy(h.standard("second")))
    git.commit_all(j1, "two unformatted standards")
    untouched = second.read_bytes()
    args = (("-f", h.rel(j1, first)) if selection == "path"
            else ("Standard", "first"))
    doc = h.assert_ok(fmt(cli, j1, *args, "--yes"))
    assert [c["path"] for c in doc["changes"]] == [h.rel(j1, first)]
    assert first.read_text("utf-8") == h.dump(h.standard("first"))
    assert second.read_bytes() == untouched


@pytest.mark.req("PK-STORE-058")
def test_format_keeps_the_permission_bits_of_a_replaced_file(
    cli, git, j1
):
    path = j1 / RULE
    path.write_text(h.messy(h.standard("example-rule")), "utf-8")
    git.commit_all(j1, "unformatted rule")
    os.chmod(path, 0o640)
    assert h.porcelain(git, j1) == []
    h.assert_ok(fmt(cli, j1, "--yes"))
    assert path.read_text("utf-8") == h.dump(h.standard("example-rule"))
    assert stat.S_IMODE(path.stat().st_mode) == 0o640
    assert h.temp_files(j1) == []


@pytest.mark.req("PK-STORE-049", "PK-STORE-010")
def test_serialization_rules_for_strings_and_numbers(cli, git, j1):
    """Escapes and numbers of serialization_written_by_processkit."""
    item = h.standard("example-rule")
    item["zz"] = "__VALUES__"
    values = (
        '{"tab": "a\\tb", "quote": "\\"", "slash": "a\\/b", '
        '"unit": "\\u001f", "astral": "\\ud83d\\ude00", '
        '"backslash": "\\\\", "int": 10, "neg": -0.5, "big": 1E+2, '
        '"frac": 2.50, "empty": {}, "none": [], "null": null, '
        '"yes": true}'
    )
    text = h.messy(item).replace('"__VALUES__"', values)
    (j1 / RULE).write_text(text, "utf-8")
    git.commit_all(j1, "odd values")
    h.assert_ok(fmt(cli, j1, "--yes"))
    written = (j1 / RULE).read_text("utf-8")
    assert written == h.dump(json.loads(text))
    for fragment in ('"slash": "a/b"', '"unit": "\\u001f"',
                     '"astral": "\U0001F600"', '"big": 100.0',
                     '"frac": 2.5', '"empty": {}', '"none": []',
                     '"tab": "a\\tb"', '"int": 10'):
        assert fragment in written, fragment


@pytest.mark.req("PK-STORE-048", "PK-STORE-010")
@pytest.mark.parametrize(
    ("change", "code"),
    [
        (lambda data: b"\xef\xbb\xbf" + data,
         "storage.invalid-encoding"),
        (lambda data: data + b"# caf\xe9\n", "storage.invalid-encoding"),
        (lambda data: data.replace(b"\n", b"\r\n"),
         "storage.invalid-line-ending"),
    ],
    ids=["bom", "invalid-utf8", "crlf"],
)
def test_text_rules_apply_to_project_configuration(
    cli, j1, change, code
):
    path = j1 / "processkit.toml"
    path.write_bytes(change(path.read_bytes()))
    result = validate(cli, j1)
    h.assert_diag(result, code, category="validation")
