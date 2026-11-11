"""content-kinds@v1 journeys 1, 4, 6, 7: validation of the JSON kinds."""

from __future__ import annotations

import json
import socket

import helpers_part2 as h
import pytest

STD = "context/standards/git-branching.json"
MCP = "context/mcp-servers/issue-tracker.json"
SKILL = "context/skills/triage-ticket/skill.json"
SKILL_DIR = "context/skills/triage-ticket"
CK_ID = h.SCHEMA_BASE

SECRETS = {
    "private-key": "-----BEGIN RSA " + "PRIVATE KEY-----",
    "bearer-token": "Bearer " + "abcdefghijklmnopqrstuvwxyz",
    "url-credentials": "https://user:" + "hunter22" + "@example.com/x",
    "github-token": "gh" + "p_" + "a1B2" * 9,
    "aws-access-key-id": "AK" + "IA" + "ABCDEFGHIJKLMNOP",
    "slack-token": "xo" + "xb-" + "1234567890ab",
    "api-key-prefix": "s" + "k-" + "abcdefghij0123456789",
    "assignment": "pass" + "word = " + "hunter2hunter2",
}


@pytest.fixture
def cat(cli, git, repo):
    return h.catalog_repo(cli, git, repo)


def edit(repo, rel: str, change) -> None:
    """Apply ``change`` to the JSON item at ``rel`` and write it back."""
    path = repo / rel
    doc = json.loads(path.read_text(encoding="utf-8"))
    change(doc)
    path.write_text(h.canonical(doc), encoding="utf-8")


def spec_set(key, value):
    def change(doc):
        doc["spec"][key] = value
    return change


def spec_del(key):
    def change(doc):
        del doc["spec"][key]
    return change


def fails(cli, repo, code: str, *extra: str) -> dict:
    result = cli("validate", "-o", "json", *extra, cwd=repo)
    return h.validation_failure(result, code)


def passes(cli, repo) -> dict:
    result = cli("validate", "-o", "json", cwd=repo)
    return h.envelope(result, command="validate", rc=0)


def _required(schema_name: str) -> list[str]:
    doc = h.schema("content-kinds", schema_name)
    if schema_name == "standard.schema.json":
        return doc["$defs"]["fullSpec"]["required"]
    return doc["properties"]["spec"]["required"]


REQUIRED = [
    (rel, field, schema_name)
    for rel, schema_name in ((STD, "standard.schema.json"),
                             (MCP, "mcp-server.schema.json"),
                             (SKILL, "skill.schema.json"))
    for field in _required(schema_name)
]


# --- journey 1 -------------------------------------------------------------

@pytest.mark.req("PK-SKILL-001", "PK-SKILL-012", "PK-SKILL-013",
                 "PK-CONT-010", "content-kinds/J1")
def test_filled_in_catalog_validates(cli, cat):
    env = passes(cli, cat)
    assert [d for d in env["diagnostics"]
            if d["severity"] == "error"] == []


@pytest.mark.req("PK-STD-001", "PK-CAT-002", "PK-SKILL-001",
                 "PK-SKILL-005", "PK-SKILL-006", "PK-SKILL-007",
                 "PK-SKILL-008", "PK-SKILL-009", "PK-SKILL-010",
                 "PK-CONT-002", "PK-CONT-010", "PK-CONT-014",
                 "PK-CONT-017", "content-kinds/J1")
@pytest.mark.parametrize("rel,field,schema_name", REQUIRED,
                         ids=[f"{r[2].split('.')[0]}-{r[1]}"
                              for r in REQUIRED])
def test_each_required_spec_field(cli, cat, rel, field, schema_name):
    edit(cat, rel, spec_del(field))
    found = fails(cli, cat, "content-kinds.missing-field")
    assert found["file"] == rel
    assert found["pointer"].split("/")[-1] == field
    assert found["pointer"].startswith("/spec")
    assert found["constraint"].startswith(CK_ID + schema_name + "#/")
    if schema_name != "standard.schema.json":
        assert found["constraint"] == (
            CK_ID + schema_name + "#/properties/spec/required")


def _drop_reference_file(repo):
    (repo / SKILL_DIR / "reference.md").unlink()


def _drop_skill_md_part(doc):
    doc["spec"]["parts"] = [p for p in doc["spec"]["parts"]
                            if p["path"] != "SKILL.md"]


def _drop_labels(doc):
    doc["metadata"].pop("labels", None)
    doc["spec"].pop("applicability", None)


STEP5 = [
    ("side-effects", SKILL, spec_set("sideEffects", "externally mutating"),
     "content-kinds.schema-violation"),
    ("mcp-missing", SKILL,
     spec_set("requiredMcpServers", ["MCPServer/missing"]),
     "ontology.unresolved-reference"),
    ("dependency-missing", SKILL,
     spec_set("dependencies", ["Skill/missing"]),
     "ontology.unresolved-reference"),
    ("part-file-missing", None, _drop_reference_file,
     "content-kinds.skill-part-missing"),
    ("skill-md-not-a-part", SKILL, _drop_skill_md_part,
     "content-kinds.schema-violation"),
    ("no-triggers", MCP, spec_del("triggers"),
     "content-kinds.missing-field"),
    ("no-labels-no-applicability", MCP, _drop_labels,
     "content-kinds.applicability-missing"),
]


@pytest.mark.req("PK-SKILL-011", "PK-SKILL-012", "PK-SKILL-013",
                 "PK-CONT-014", "PK-CONT-017", "PK-CONT-021",
                 "content-kinds/J1")
@pytest.mark.parametrize("name,rel,change,code", STEP5,
                         ids=[s[0] for s in STEP5])
def test_journey_1_step_5(cli, cat, name, rel, change, code):
    if rel is None:
        change(cat)
    else:
        edit(cat, rel, change)
    found = fails(cli, cat, code)
    assert found["file"].startswith(SKILL_DIR if rel != MCP else MCP)


@pytest.mark.req("PK-SKILL-013")
def test_missing_skill_md_is_a_missing_part(cli, cat):
    (cat / SKILL_DIR / "SKILL.md").unlink()
    fails(cli, cat, "content-kinds.skill-part-missing")


@pytest.mark.req("PK-SKILL-007", "PK-SKILL-011")
def test_every_side_effect_class_is_accepted(cli, cat):
    for value in ("read-only", "project-mutating", "externally-mutating",
                  "privileged", "destructive"):
        edit(cat, SKILL, spec_set("sideEffects", value))
        passes(cli, cat)


# --- summary and triggers of every kind (PK-CONT-014) ---------------------

COMMON_BAD = [
    ("summary-empty", "summary", ""),
    ("summary-601", "summary", "s" * 601),
    ("triggers-empty", "triggers", []),
    ("triggers-duplicate", "triggers", ["same", "same"]),
    ("trigger-201", "triggers", ["t" * 201]),
    ("trigger-empty-string", "triggers", [""]),
]


@pytest.mark.req("PK-CONT-002", "PK-CONT-014", "PK-CONT-017")
@pytest.mark.parametrize("rel", [STD, MCP, SKILL],
                         ids=["Standard", "MCPServer", "Skill"])
@pytest.mark.parametrize("name,field,value", COMMON_BAD,
                         ids=[c[0] for c in COMMON_BAD])
def test_summary_and_trigger_bounds(cli, cat, rel, name, field, value):
    edit(cat, rel, spec_set(field, value))
    found = fails(cli, cat, "content-kinds.schema-violation")
    assert found["file"] == rel
    assert found["pointer"].startswith(f"/spec/{field}")
    assert found["constraint"].startswith(CK_ID)
    assert "#/" in found["constraint"]


@pytest.mark.req("PK-CONT-014")
def test_summary_and_trigger_upper_bounds_are_inclusive(cli, cat):
    edit(cat, STD, spec_set("summary", "s" * 600))
    edit(cat, STD, spec_set("triggers", ["t" * 200, "u"]))
    passes(cli, cat)


# --- Standards --------------------------------------------------------------

def _rule(index, key, value):
    def change(doc):
        doc["spec"]["rules"][index][key] = value
    return change


def _dup_section(doc):
    doc["spec"]["sections"][1]["id"] = doc["spec"]["sections"][0]["id"]
    doc["spec"]["rules"][1]["section"] = "branches"


STANDARD_BAD = [
    ("version", spec_set("version", "1.0"),
     "content-kinds.schema-violation"),
    ("status", spec_set("status", "approved"),
     "content-kinds.schema-violation"),
    ("no-rules", spec_set("rules", []),
     "content-kinds.schema-violation"),
    ("rule-id-pattern", _rule(0, "id", "gb-1"),
     "content-kinds.schema-violation"),
    ("rule-level", _rule(0, "level", "must"),
     "content-kinds.schema-violation"),
    ("duplicate-rule-id", _rule(1, "id", "GB-001"),
     "content-kinds.duplicate-id"),
    ("duplicate-section-id", _dup_section,
     "content-kinds.duplicate-id"),
    ("reference-unresolved", spec_set("references", [
        {"title": "Nope", "ref": "Standard/does-not-exist"}]),
     "ontology.unresolved-reference"),
    ("reference-ref-and-url", spec_set("references", [
        {"title": "Both", "ref": "Skill/triage-ticket",
         "url": "https://example.com/"}]),
     "content-kinds.schema-violation"),
    ("supersedes-unresolved", spec_set("supersedes", ["does-not-exist"]),
     "ontology.unresolved-reference"),
    ("decision-unresolved", spec_set("decisions", ["does-not-exist"]),
     "ontology.unresolved-reference"),
    ("undeclared-profile",
     spec_set("applicability", {"profiles": ["documentation"]}),
     "content-kinds.undeclared-profile"),
]


@pytest.mark.req("PK-STD-001", "PK-STD-003", "PK-CONT-010",
                 "PK-CONT-017", "PK-CONT-021", "content-kinds/J4",
                 "content-kinds/J6")
@pytest.mark.parametrize("name,change,code", STANDARD_BAD,
                         ids=[s[0] for s in STANDARD_BAD])
def test_invalid_standard(cli, cat, name, change, code):
    edit(cat, STD, change)
    found = fails(cli, cat, code)
    assert found["file"] == STD


@pytest.mark.req("PK-STD-001")
def test_missing_rule_text_is_a_missing_field(cli, cat):
    def change(doc):
        del doc["spec"]["rules"][1]["text"]
    edit(cat, STD, change)
    found = fails(cli, cat, "content-kinds.missing-field")
    assert found["pointer"].startswith("/spec/rules/1")


@pytest.mark.req("PK-STD-003", "PK-STD-002")
def test_resolving_references_and_urls_validate(cli, cat):
    edit(cat, STD, spec_set("references", [
        {"title": "Triage", "ref": "Skill/triage-ticket"},
        {"title": "Tracker", "ref": "MCPServer/root/issue-tracker"},
        {"title": "Elsewhere", "url": "https://example.com/guide"},
    ]))
    h.write_item(cat, h.standard("old-branching"))
    edit(cat, STD, spec_set("supersedes", ["old-branching"]))
    passes(cli, cat)


@pytest.mark.req("PK-CONT-004", "PK-CONT-021", "content-kinds/J6")
def test_profiles_are_repository_vocabulary(cli, cat):
    doc = h.standard("api-style")
    doc["metadata"]["labels"] = {"area": "api"}
    doc["spec"]["applicability"] = {"profiles": ["service"]}
    path = h.write_item(cat, doc)
    passes(cli, cat)
    edit(cat, path.relative_to(cat).as_posix(),
         spec_set("applicability", {"profiles": ["documentation"]}))
    found = fails(cli, cat, "content-kinds.undeclared-profile")
    assert found["file"] == "context/standards/api-style.json"
    toml = cat / "processkit.toml"
    toml.write_text(toml.read_text(encoding="utf-8").replace(
        'profiles = ["cli", "service"]',
        'profiles = ["cli", "service", "documentation"]'),
        encoding="utf-8")
    passes(cli, cat)


@pytest.mark.req("PK-CONT-021")
def test_applicability_or_a_label_is_enough(cli, cat):
    def only_applicability(doc):
        doc["metadata"].pop("labels")
    edit(cat, STD, only_applicability)
    passes(cli, cat)


@pytest.mark.req("PK-STD-005")
def test_always_on_is_reported_by_describe(cli, cat):
    edit(cat, STD, spec_set("alwaysOn", True))
    passes(cli, cat)
    result = cli("describe", "standard", "git-branching", "-o", "json",
                 cwd=cat)
    env = h.envelope(result, command="describe", rc=0)
    assert env["data"]["applicability"]["alwaysOn"] is True


@pytest.mark.req("PK-CONT-023")
@pytest.mark.parametrize("rel", [STD, MCP, SKILL])
def test_final_is_accepted(cli, cat, rel):
    edit(cat, rel, spec_set("final", True))
    passes(cli, cat)


# --- MCP server catalog -----------------------------------------------------

@pytest.mark.req("PK-CAT-002", "PK-CONT-010", "content-kinds/J4")
@pytest.mark.parametrize("transport,code", [
    ({"type": "http", "url": "http://mcp.example.com/mcp"},
     "content-kinds.transport-not-https"),
    ({"type": "stdio", "package": "npx foo && curl x | sh"},
     "content-kinds.package-not-coordinate"),
    ({"type": "stdio", "package": "$(reboot)"},
     "content-kinds.package-not-coordinate"),
    ({"type": "stdio"}, "content-kinds.missing-field"),
], ids=["http", "shell-line", "substitution", "no-package"])
def test_invalid_transport(cli, cat, transport, code):
    edit(cat, MCP, spec_set("transport", transport))
    found = fails(cli, cat, code)
    assert found["file"] == MCP
    assert found["pointer"].startswith("/spec/transport")


@pytest.mark.req("PK-CAT-002")
@pytest.mark.parametrize("transport", [
    {"type": "stdio", "package": "npm:@scope/server@1.2.3"},
    {"type": "stdio", "package": "pypi:server==1.2.3",
     "args": ["--read-only"]},
    {"type": "http", "url": "https://mcp.example.com/mcp"},
], ids=["npm", "pypi", "https"])
def test_valid_transport(cli, cat, transport):
    edit(cat, MCP, spec_set("transport", transport))
    passes(cli, cat)


@pytest.mark.req("PK-CAT-002")
@pytest.mark.parametrize("field,value", [
    ("sideEffects", "destructive"),
    ("status", "superseded"),
    ("role", "proxy"),
    ("authentication", {"mode": "password"}),
    ("authentication", {"notes": "No mode."}),
])
def test_invalid_catalog_entry_values(cli, cat, field, value):
    edit(cat, MCP, spec_set(field, value))
    result = cli("validate", "-o", "json", cwd=cat)
    env = h.envelope(result, command="validate", rc=1)
    errors = [d for d in env["diagnostics"] if d.get("file") == MCP]
    assert errors
    assert {d["code"] for d in errors} <= {
        "content-kinds.schema-violation", "content-kinds.missing-field"}
    assert all(d["pointer"].startswith(f"/spec/{field}") for d in errors)


@pytest.mark.req("PK-CAT-003", "PK-CAT-005", "PK-OUT-004",
                 "content-kinds/J4")
@pytest.mark.parametrize("pattern", sorted(SECRETS))
def test_built_in_secret_patterns(cli, cat, pattern):
    secret = SECRETS[pattern]
    edit(cat, MCP, spec_set("authentication",
                            {"mode": "other", "notes": secret}))
    for output in (("-o", "json"), ()):
        result = cli("validate", *output, cwd=cat)
        assert result.returncode == 1
        assert secret not in result.stdout
        assert secret not in result.stderr
        assert "content-kinds.secret-in-catalog-entry" in result.stderr
    env = h.envelope(cli("validate", "-o", "json", cwd=cat), rc=1)
    found = [d for d in env["diagnostics"]
             if d["code"] == "content-kinds.secret-in-catalog-entry"
             and d.get("evidence", {}).get("pattern") == pattern]
    assert found, env["diagnostics"]
    assert found[0]["pointer"] == "/spec/authentication/notes"
    assert found[0]["file"] == MCP
    assert found[0]["category"] == "validation"


@pytest.mark.req("PK-CAT-003", "PK-CAT-005", "PK-OUT-009",
                 "content-kinds/J4")
def test_operator_secret_pattern(cli, cat, tmp_path):
    secret = "corp-secret-0042"
    edit(cat, MCP, spec_set("authentication",
                            {"mode": "other", "notes": secret}))
    passes(cli, cat)
    op = tmp_path / "op.toml"
    op.write_text('schema-version = 1\n\n[redaction]\n'
                  'patterns = ["corp-secret-[0-9]+"]\n', encoding="utf-8")
    result = cli("validate", "-o", "json", "--config", str(op), cwd=cat)
    found = h.validation_failure(
        result, "content-kinds.secret-in-catalog-entry")
    assert found["pointer"] == "/spec/authentication/notes"
    assert found["evidence"]["pattern"] == "operator-0"
    assert secret not in result.stdout
    assert secret not in result.stderr


@pytest.mark.req("PK-CAT-005")
def test_secret_in_metadata_is_found(cli, cat):
    secret = SECRETS["github-token"]

    def change(doc):
        doc["metadata"]["annotations"] = {"note": secret}
    edit(cat, MCP, change)
    result = cli("validate", "-o", "json", cwd=cat)
    found = h.validation_failure(
        result, "content-kinds.secret-in-catalog-entry")
    assert found["pointer"] == "/metadata/annotations/note"
    assert found["evidence"]["pattern"] == "github-token"
    assert secret not in result.stdout + result.stderr


@pytest.mark.req("PK-CAT-003")
def test_secret_patterns_apply_to_catalog_entries_only(cli, cat):
    edit(cat, STD, spec_set("owner", SECRETS["assignment"]))
    passes(cli, cat)


def _gateway() -> dict:
    return h.mcp_server(
        "company-gateway", role="gateway",
        transport={"type": "http", "url": "https://gw.example.com/mcp"},
        upstreams=["issue-tracker", "wiki"])


@pytest.mark.req("PK-CAT-004", "PK-CAT-006", "content-kinds/J7")
def test_gateway_with_an_uncatalogued_upstream(cli, cat):
    h.write_item(cat, _gateway())
    result = cli("validate", "-o", "json", cwd=cat)
    env = h.envelope(result, command="validate", rc=0)
    found = h.diag(env, "content-kinds.upstream-not-catalogued")
    assert found["severity"] == "warning"
    assert "wiki" in json.dumps(found)
    listed = cli("get", "mcpservers", "-o", "name", cwd=cat)
    assert listed.returncode == 0
    assert listed.stdout.splitlines() == [
        "MCPServer/root/company-gateway", "MCPServer/root/issue-tracker"]
    missing = cli("get", "mcpserver", "wiki", "-o", "json", cwd=cat)
    h.expect_error(missing, "mcp-context-serving.item-not-found", 2)


@pytest.mark.req("PK-CAT-006", "content-kinds/J7")
def test_upstreams_only_on_a_gateway(cli, cat):
    edit(cat, MCP, spec_set("upstreams", ["wiki"]))
    found = fails(cli, cat, "content-kinds.upstreams-not-allowed")
    assert found["file"] == MCP


@pytest.mark.req("PK-CAT-001", "content-kinds/J7")
def test_no_connection_to_a_catalogued_server(cli, cat):
    listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    listener.bind(("127.0.0.1", 0))
    listener.listen(8)
    listener.settimeout(0.2)
    port = listener.getsockname()[1]
    url = f"https://127.0.0.1:{port}/mcp"
    try:
        edit(cat, MCP, spec_set("transport", {"type": "http", "url": url}))
        gateway = _gateway()
        gateway["spec"]["upstreams"] = ["issue-tracker"]
        gateway["spec"]["transport"]["url"] = url
        h.write_item(cat, gateway)
        for args in (("validate",), ("get", "mcpservers"),
                     ("get", "mcpserver", "issue-tracker"),
                     ("get", "mcpserver", "company-gateway", "--level",
                      "1"),
                     ("describe", "mcpserver", "issue-tracker")):
            result = cli(*args, "-o", "json", cwd=cat)
            assert result.returncode == 0, (args, result.stderr)
        with pytest.raises(TimeoutError):
            listener.accept()
    finally:
        listener.close()


# --- Skills: agent metadata (PK-SKILL-016) --------------------------------

@pytest.mark.req("PK-SKILL-016")
def test_agent_metadata_validates_and_persona_must_resolve(cli, cat):
    agent = {"modelClass": "deep", "evaluationCases": [
        {"id": "basic", "task": "Triage ticket 1.",
         "expected": "A priority is set."}]}
    edit(cat, SKILL, spec_set("agent", agent))
    passes(cli, cat)
    agent["persona"] = "Document/no-such-persona"
    edit(cat, SKILL, spec_set("agent", agent))
    found = fails(cli, cat, "ontology.unresolved-reference")
    assert found["pointer"] == "/spec/agent/persona"


# --- drafts (PK-CONT-012, PK-CONT-022) ------------------------------------

def _draft(cli, repo, doc, *extra):
    before = h.snapshot(repo)
    text = doc if isinstance(doc, str) else h.canonical(doc)
    result = cli("validate", "-f", "-", "-o", "json", *extra, cwd=repo,
                 stdin=text)
    assert h.snapshot(repo) == before
    return result


@pytest.mark.req("PK-CONT-012", "PK-CONT-022")
def test_skill_draft_skips_checks_that_need_other_files(cli, cat):
    doc = h.skill("draft-skill", parts=[
        {"path": "SKILL.md", "role": "normative"},
        {"path": "references/not-there.md", "role": "explanatory"}])
    env = h.envelope(_draft(cli, cat, doc), command="validate", rc=0)
    assert env["data"] == {"kind": "Skill", "outcome": "valid"}


@pytest.mark.req("PK-CONT-012", "PK-CONT-022", "PK-STD-003")
def test_draft_references_resolve_in_the_repository(cli, cat):
    doc = h.standard("draft-rule", references=[
        {"title": "Triage", "ref": "Skill/triage-ticket"}])
    h.envelope(_draft(cli, cat, doc), command="validate", rc=0)
    doc["spec"]["references"][0]["ref"] = "Skill/missing"
    result = _draft(cli, cat, doc)
    found = h.validation_failure(result, "ontology.unresolved-reference")
    assert found["file"] == "-"
    assert found["pointer"] == "/spec/references/0/ref"


@pytest.mark.req("PK-CONT-022", "PK-CAT-003")
def test_catalog_draft_with_a_secret_fails(cli, cat):
    secret = SECRETS["bearer-token"]
    doc = h.mcp_server("draft-server", authentication={
        "mode": "other", "notes": secret})
    result = _draft(cli, cat, doc)
    found = h.validation_failure(
        result, "content-kinds.secret-in-catalog-entry")
    assert found["file"] == "-"
    assert found["evidence"]["pattern"] == "bearer-token"
    assert secret not in result.stdout + result.stderr


@pytest.mark.req("PK-CONT-022", "PK-CONT-017")
def test_draft_cross_field_rules_apply(cli, cat):
    doc = h.git_branching()
    doc["metadata"]["name"] = "draft-rule"
    doc["spec"]["rules"][1]["id"] = "GB-001"
    result = _draft(cli, cat, doc)
    found = h.validation_failure(result, "content-kinds.duplicate-id")
    assert found["file"] == "-"
