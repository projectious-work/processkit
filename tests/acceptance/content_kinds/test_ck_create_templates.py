"""content-kinds@v1 journey 1: items from the published templates."""

from __future__ import annotations

import json

import helpers_part2 as h
import pytest

JSON_KINDS = [
    ("Standard", "standard.template.json", "git-branching",
     "context/standards/git-branching.json"),
    ("MCPServer", "mcp-server.template.json", "issue-tracker",
     "context/mcp-servers/issue-tracker.json"),
    ("ProcessSpecification", "process-specification.template.json",
     "release-flow", "context/processes/release-flow.json"),
]


def _expected_json(template: str, name: str) -> bytes:
    doc = h.template(template)
    doc["metadata"]["name"] = name
    return h.canonical(doc).encode()


@pytest.fixture
def gov(cli, git, repo):
    return h.init_repo(cli, git, repo, profiles=("cli", "service"))


@pytest.mark.req("PK-CONT-020", "PK-STD-001", "PK-CAT-002", "PK-PROC-006",
                 "content-kinds/J1", "content-kinds/J2")
@pytest.mark.parametrize("kind,template,name,path", JSON_KINDS,
                         ids=[k[0] for k in JSON_KINDS])
def test_create_writes_the_template_with_the_name(cli, gov, kind,
                                                  template, name, path):
    before = h.snapshot(gov)
    result = cli("create", kind, name, "--yes", "-o", "json", cwd=gov)
    env = h.envelope(result, command="create", rc=0)
    after = h.snapshot(gov)
    assert sorted(set(after) - set(before)) == [path]
    assert after[path] == _expected_json(template, name)
    assert env["changes"] == [{
        "path": path, "action": "create", "digest_before": None,
        "digest_after": h.sha(after[path])}]
    assert env["plan"]["operation"] == "create"
    valid = cli("validate", "-o", "json", cwd=gov)
    h.envelope(valid, command="validate", rc=0)


@pytest.mark.req("PK-CONT-020", "PK-SKILL-001", "PK-SKILL-015",
                 "content-kinds/J1")
def test_create_skill_writes_both_files(cli, gov):
    before = h.snapshot(gov)
    result = cli("create", "Skill", "triage-ticket", "--yes", "-o",
                 "json", cwd=gov)
    env = h.envelope(result, command="create", rc=0)
    after = h.snapshot(gov)
    base = "context/skills/triage-ticket/"
    assert sorted(set(after) - set(before)) == [
        base + "SKILL.md", base + "skill.json"]
    assert [c["path"] for c in env["changes"]] == [
        base + "SKILL.md", base + "skill.json"]
    assert after[base + "skill.json"] == _expected_json(
        "skill.template.json", "triage-ticket")
    assert after[base + "SKILL.md"] == h.skill_md(
        "triage-ticket").encode()
    valid = cli("validate", "-o", "json", cwd=gov)
    h.envelope(valid, command="validate", rc=0)


@pytest.mark.req("PK-CONT-020", "PK-DEC-001", "content-kinds/J5")
def test_create_decision_record_keeps_the_markdown_template(cli, gov):
    result = cli("create", "DecisionRecord", "trunk-based", "--yes",
                 "-o", "json", cwd=gov)
    env = h.envelope(result, command="create", rc=0)
    path = "context/decisions/trunk-based.md"
    assert [c["path"] for c in env["changes"]] == [path]
    template = (h.EXAMPLES / "decision-record.template.md").read_text(
        encoding="utf-8")
    expected = template.replace("name: example-decision",
                                "name: trunk-based", 1)
    assert (gov / path).read_text(encoding="utf-8") == expected
    valid = cli("validate", "-o", "json", cwd=gov)
    h.envelope(valid, command="validate", rc=0)


@pytest.mark.req("PK-CONT-020", "PK-CONT-019", "content-kinds/J1")
@pytest.mark.parametrize("token", ["Standard", "standard", "standards",
                                   "std", "STD"])
def test_create_accepts_every_form_of_the_type(cli, gov, token):
    result = cli("create", token, "git-branching", "-o", "name", cwd=gov)
    assert result.returncode == 0, result.stderr
    assert result.stdout == "Standard/root/git-branching\n"
    assert (gov / "context/standards/git-branching.json").is_file()


@pytest.mark.req("PK-CONT-019", "PK-CONT-020", "content-kinds/J1")
@pytest.mark.parametrize("args,code", [
    (("nosuchkind", "x"), "content-kinds.unknown-kind"),
    (("Document", "x"), "content-kinds.no-template"),
    (("doc", "x"), "content-kinds.no-template"),
    (("Standard", "Bad_Name"), "content-kinds.invalid-name"),
    (("Standard", "9lives"), "content-kinds.invalid-name"),
    (("Standard", "double--dash"), "content-kinds.invalid-name"),
    (("Standard", "trailing-"), "content-kinds.invalid-name"),
    (("Skill", "UPPER"), "content-kinds.invalid-name"),
    (("Standard", "x" * 81), "content-kinds.invalid-name"),
], ids=lambda v: v if isinstance(v, str) else " ".join(v)[:30])
def test_create_usage_errors_write_nothing(cli, gov, args, code):
    before = h.snapshot(gov)
    result = cli("create", *args, "--yes", "-o", "json", cwd=gov)
    env = h.expect_error(result, code, 2)
    if env is not None:
        assert h.diag(env, code)["category"] == "usage"
        assert env.get("changes", []) == []
    assert h.snapshot(gov) == before


@pytest.mark.req("PK-CONT-020")
def test_create_copies_no_schema_or_template(cli, gov):
    for args in (("Standard", "a-rule"), ("Skill", "a-skill"),
                 ("MCPServer", "a-server")):
        assert cli("create", *args, "--yes", cwd=gov).returncode == 0
    files = [p for p in h.snapshot(gov)
             if "schema" in p or "template" in p]
    assert files == []


# --- the published templates and examples (spec self-consistency) ---------

@pytest.mark.req("PK-PROC-006", "PK-STD-001", "PK-CAT-002",
                 "PK-SKILL-001", "content-kinds/J2")
@pytest.mark.parametrize("example,schema", [
    ("standard.template.json", "standard.schema.json"),
    ("mcp-server.template.json", "mcp-server.schema.json"),
    ("skill.template.json", "skill.schema.json"),
    ("process-specification.template.json",
     "process-specification.schema.json"),
    ("process-specification.example.json",
     "process-specification.schema.json"),
])
def test_published_examples_validate_against_their_schemas(example,
                                                           schema):
    h.check_schema(h.template(example), "content-kinds", schema)
    text = (h.EXAMPLES / example).read_text(encoding="utf-8")
    assert json.loads(text)["apiVersion"] == h.API


@pytest.mark.req("PK-PROC-006", "PK-PROC-001", "content-kinds/J2")
def test_process_template_needs_no_role(cli, gov):
    result = cli("create", "ProcessSpecification", "example-process",
                 "--yes", cwd=gov)
    assert result.returncode == 0, result.stderr
    assert not (gov / "context" / "ontology" / "roles").exists()
    valid = cli("validate", "proc", "example-process", "-o", "json",
                cwd=gov)
    h.envelope(valid, command="validate", rc=0)
