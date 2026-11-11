"""content-kinds@v1 journeys 8 and 9: skill files and Documents."""

from __future__ import annotations

import base64

import helpers_part2 as h
import pytest

SOURCE = (
    '\n[[document-sources]]\n'
    'pattern = "handbook/*.md"\n'
    'namespace = "root"\n'
    'labels = { area = "handbook" }\n'
    'triggers = ["Onboarding a new team member"]\n')

ONBOARDING = (
    "---\n"
    "summary: How a new colleague starts.\n"
    "---\n"
    "# Onboarding\n"
    "\n"
    "INTRO-MARKER welcome.\n"
    "\n"
    "## First day\n"
    "\n"
    "FIRST-MARKER get a laptop.\n"
    "\n"
    "## First day\n"
    "\n"
    "SECOND-MARKER meet the team.\n")

SECOND_SECTION = "## First day\n\nSECOND-MARKER meet the team.\n"


@pytest.fixture
def docs(cli, git, repo):
    """Journey 9 step 1, committed."""
    h.init_repo(cli, git, repo, commit=False)
    h.append_toml(repo / "processkit.toml", SOURCE)
    (repo / "handbook").mkdir()
    (repo / "handbook" / "onboarding.md").write_text(
        ONBOARDING, encoding="utf-8")
    (repo / "notes").mkdir()
    (repo / "notes" / "private.md").write_text(
        "# Private\n\nPRIVATE-MARKER do not serve.\n", encoding="utf-8")
    git.commit_all(repo, "documents")
    return repo


def fails(cli, repo, code: str) -> dict:
    result = cli("validate", "-o", "json", cwd=repo)
    env = h.envelope(result, command="validate", rc=1)
    found = h.diag(env, code)
    assert found["severity"] == "error"
    assert found["category"] == "validation"
    return env


def passes(cli, repo) -> dict:
    result = cli("validate", "-o", "json", cwd=repo)
    return h.envelope(result, command="validate", rc=0)


def get(cli, repo, *args: str) -> dict:
    result = cli("get", *args, "-o", "json", cwd=repo)
    return h.envelope(result, command="get item", rc=0)["data"]


# --- journey 9: Documents ---------------------------------------------------

@pytest.mark.req("PK-DOC-001", "PK-DOC-002", "PK-DOC-003", "PK-DOC-004",
                 "PK-DOC-005", "PK-CONT-013", "content-kinds/J9")
def test_document_level_0(cli, docs):
    passes(cli, docs)
    result = cli("get", "documents", "-o", "json", cwd=docs)
    env = h.envelope(result, command="get", rc=0)
    assert [e["ref"] for e in env["data"]["items"]] == [
        {"kind": "Document", "namespace": "root", "name": "onboarding"}]
    entry = env["data"]["items"][0]
    item = entry["item"]
    assert item["spec"] == {
        "title": "Onboarding",
        "summary": "How a new colleague starts.",
        "triggers": ["Onboarding a new team member"]}
    assert item["metadata"]["labels"] == {"area": "handbook"}
    assert item["disclosure"] == {"level": 0, "index": [
        {"id": "onboarding", "level": 1, "title": "Onboarding"},
        {"id": "first-day", "level": 2, "title": "First day"},
        {"id": "first-day-1", "level": 2, "title": "First day"}]}
    assert entry["status"]["source"]["path"] == "handbook/onboarding.md"
    assert entry["status"]["digest"] == h.sha(ONBOARDING.encode())
    for marker in ("INTRO-MARKER", "FIRST-MARKER", "SECOND-MARKER",
                   "PRIVATE-MARKER", "notes/private.md"):
        assert marker not in result.stdout


@pytest.mark.req("PK-DOC-002", "PK-CONT-013", "PK-CONT-016")
def test_document_level_1_equals_level_0(cli, docs):
    zero = get(cli, docs, "doc", "onboarding", "--level", "0")
    one = get(cli, docs, "doc", "onboarding", "--level", "1")
    assert zero["spec"] == one["spec"]
    assert zero["disclosure"]["index"] == one["disclosure"]["index"]
    assert zero["status"]["digest"] == h.sha(ONBOARDING.encode())
    assert "version" not in zero["spec"]


@pytest.mark.req("PK-DOC-002", "PK-DOC-005", "PK-CONT-015",
                 "content-kinds/J9")
def test_document_heading_section(cli, docs):
    result = cli("get", "document", "onboarding", "--section",
                 "first-day-1", "-o", "json", cwd=docs)
    data = h.envelope(result, command="get item", rc=0)["data"]
    assert data["disclosure"]["level"] == 2
    assert data["disclosure"]["section"] == {
        "id": "first-day-1", "level": 2, "title": "First day",
        "body": SECOND_SECTION}
    assert "FIRST-MARKER" not in result.stdout
    assert "INTRO-MARKER" not in result.stdout
    first = get(cli, docs, "doc", "onboarding", "--section", "first-day")
    assert first["disclosure"]["section"]["body"] == (
        "## First day\n\nFIRST-MARKER get a laptop.\n\n")
    whole = get(cli, docs, "doc", "onboarding", "--section",
                "onboarding")
    assert whole["disclosure"]["section"]["body"] == ONBOARDING.split(
        "---\n", 2)[2]
    result = cli("get", "doc", "onboarding", "--section", "second-day",
                 "-o", "json", cwd=docs)
    h.expect_error(result, "content-kinds.unknown-section", 2)


@pytest.mark.req("PK-DOC-001", "content-kinds/J9")
def test_unmatched_markdown_is_never_served(cli, docs):
    listed = cli("get", "documents", "-A", "-o", "name", cwd=docs)
    assert listed.returncode == 0
    assert listed.stdout == "Document/root/onboarding\n"
    result = cli("get", "document", "private", "-o", "json", cwd=docs)
    h.expect_error(result, "mcp-context-serving.item-not-found", 2)
    assert "PRIVATE-MARKER" not in result.stdout + result.stderr
    result = cli("validate", "-o", "json", cwd=docs)
    assert "notes/private.md" not in result.stdout + result.stderr


@pytest.mark.req("PK-DOC-004", "PK-CONT-014", "content-kinds/J9")
def test_document_without_summary_fails(cli, docs):
    (docs / "handbook" / "onboarding.md").write_text(
        ONBOARDING.split("---\n", 2)[2], encoding="utf-8")
    env = fails(cli, docs, "content-kinds.document-missing-field")
    found = h.diag(env, "content-kinds.document-missing-field")
    assert found["file"] == "handbook/onboarding.md"


@pytest.mark.req("PK-DOC-004")
def test_document_fields_fall_back_to_the_source(cli, docs):
    h.append_toml(docs / "processkit.toml",
                  'summary = "Company handbook page."\n')
    page = docs / "handbook" / "travel-policy.md"
    page.write_text("Plain text without any heading.\n", encoding="utf-8")
    named = docs / "handbook" / "some-file.md"
    named.write_text(
        "---\nname: expenses\ntitle: Expense rules\n"
        "triggers:\n  - Filing an expense\n---\n# Ignored heading\n",
        encoding="utf-8")
    passes(cli, docs)
    plain = get(cli, docs, "doc", "travel-policy", "--level", "0")
    assert plain["spec"] == {
        "title": "travel-policy",
        "summary": "Company handbook page.",
        "triggers": ["Onboarding a new team member"]}
    assert plain["disclosure"] == {"level": 0, "index": []}
    custom = get(cli, docs, "doc", "expenses", "--level", "0")
    assert custom["spec"] == {
        "title": "Expense rules",
        "summary": "Company handbook page.",
        "triggers": ["Filing an expense"]}
    assert custom["status"]["source"]["path"] == "handbook/some-file.md"


@pytest.mark.req("PK-DOC-003", "content-kinds/J9")
def test_overlapping_document_sources_fail(cli, docs):
    h.append_toml(docs / "processkit.toml", SOURCE.replace(
        "handbook/*.md", "handbook/**/*.md"))
    fails(cli, docs, "content-kinds.document-source-overlap")


@pytest.mark.req("PK-DOC-004", "content-kinds/J9")
def test_document_name_collision_is_reported_for_both(cli, docs):
    (docs / "handbook" / "archive").mkdir()
    (docs / "handbook" / "archive" / "onboarding.md").write_text(
        ONBOARDING, encoding="utf-8")
    h.append_toml(docs / "processkit.toml", SOURCE.replace(
        "handbook/*.md", "handbook/archive/*.md"))
    env = fails(cli, docs, "content-kinds.document-name-collision")
    files = {d.get("file") for d in env["diagnostics"]
             if d["code"] == "content-kinds.document-name-collision"}
    assert files == {"handbook/onboarding.md",
                     "handbook/archive/onboarding.md"}


@pytest.mark.req("PK-DOC-004")
def test_invalid_document_name(cli, docs):
    (docs / "handbook" / "Bad_Name.md").write_text(
        ONBOARDING, encoding="utf-8")
    env = fails(cli, docs, "content-kinds.document-name-invalid")
    found = h.diag(env, "content-kinds.document-name-invalid")
    assert found["file"] == "handbook/Bad_Name.md"


@pytest.mark.req("PK-DOC-003")
def test_document_source_pattern_syntax(cli, docs):
    for name in ("a.md", "ab.md", "abc.md"):
        (docs / "handbook" / name).write_text(ONBOARDING,
                                              encoding="utf-8")
    deep = docs / "wiki" / "x" / "y"
    deep.mkdir(parents=True)
    (deep / "deep.md").write_text(ONBOARDING, encoding="utf-8")
    (docs / "wiki" / "top.md").write_text(ONBOARDING, encoding="utf-8")
    (docs / "wiki" / "Other.MD").write_text(ONBOARDING, encoding="utf-8")
    toml = docs / "processkit.toml"
    toml.write_text(toml.read_text(encoding="utf-8").replace(
        "handbook/*.md", "handbook/a?.md"), encoding="utf-8")
    h.append_toml(toml, SOURCE.replace("handbook/*.md", "wiki/**/*.md"))
    passes(cli, docs)
    listed = cli("get", "documents", "-o", "name", cwd=docs)
    assert listed.stdout.splitlines() == [
        "Document/root/ab", "Document/root/deep", "Document/root/top"]


@pytest.mark.req("PK-DOC-001", "PK-DOC-003")
@pytest.mark.parametrize("table", [
    ('[[document-sources]]\nnamespace = "root"\n'
     'labels = { area = "x" }\n'),
    ('[[document-sources]]\npattern = "docs/*.md"\n'
     'labels = { area = "x" }\n'),
    '[[document-sources]]\npattern = "docs/*.md"\nnamespace = "root"\n',
    ('[[document-sources]]\npattern = "docs/*.md"\nnamespace = "root"\n'
     'labels = {}\n'),
    ('[[document-sources]]\npattern = "docs/*.txt"\nnamespace = "root"\n'
     'labels = { area = "x" }\n'),
    ('[[document-sources]]\npattern = "../docs/*.md"\n'
     'namespace = "root"\nlabels = { area = "x" }\n'),
], ids=["no-pattern", "no-namespace", "no-labels", "empty-labels",
        "not-md", "dot-dot"])
def test_document_source_must_be_complete(cli, docs, table):
    h.append_toml(docs / "processkit.toml", "\n" + table)
    result = cli("validate", "-o", "json", cwd=docs)
    env = h.envelope(result, command="validate", rc=1)
    assert any(d["severity"] == "error" and d["scope"] == "configuration"
               for d in env["diagnostics"])


HEADINGS = (
    "# Hello, World!\n"
    "\n"
    "Setext two\n"
    "----------\n"
    "\n"
    "text\n"
    "\n"
    "### `code` and *emphasis*\n"
    "\n"
    "```\n"
    "# not a heading\n"
    "```\n"
    "\n"
    "## ???\n"
    "\n"
    "## snake_case and kebab-case ##\n"
    "\n"
    "Top again\n"
    "=========\n"
    "\n"
    "tail\n")


@pytest.mark.req("PK-DOC-005", "PK-DOC-002")
def test_heading_index_rules(cli, docs):
    (docs / "handbook" / "headings.md").write_text(
        "---\nsummary: Heading cases.\n---\n" + HEADINGS,
        encoding="utf-8")
    passes(cli, docs)
    data = get(cli, docs, "doc", "headings", "--level", "0")
    assert data["spec"]["title"] == "Hello, World!"
    assert data["disclosure"]["index"] == [
        {"id": "hello-world", "level": 1, "title": "Hello, World!"},
        {"id": "setext-two", "level": 2, "title": "Setext two"},
        {"id": "code-and-emphasis", "level": 3,
         "title": "code and emphasis"},
        {"id": "section", "level": 2, "title": "???"},
        {"id": "snake_case-and-kebab-case", "level": 2,
         "title": "snake_case and kebab-case"},
        {"id": "top-again", "level": 1, "title": "Top again"}]
    section = get(cli, docs, "doc", "headings", "--section",
                  "setext-two")["disclosure"]["section"]
    assert section["body"] == HEADINGS[
        HEADINGS.index("Setext two"):HEADINGS.index("## ???")]
    section = get(cli, docs, "doc", "headings", "--section",
                  "snake_case-and-kebab-case")["disclosure"]["section"]
    assert section["body"] == HEADINGS[
        HEADINGS.index("## snake_case"):HEADINGS.index("Top again")]


# --- journey 8: skills are content ------------------------------------------

LOGO = bytes([0x89, 0x50, 0x4E, 0x47, 0xFF, 0xFE, 0xFD])
SKILL_MD = (
    "---\n"
    "name: fixture-skill\n"
    "description: An existing skill in the Agent Skills format.\n"
    "---\n"
    "\n"
    "# Fixture skill\n"
    "\n"
    "BODY-MARKER follow these steps.\n")
SKILL_BODY = SKILL_MD.split("---\n", 2)[2]
GUIDE = "# Guide\n\nGUIDE-MARKER details.\n"


@pytest.fixture
def skilled(cli, git, docs, tmp_path):
    """Journey 8 preconditions, committed."""
    toml = docs / "processkit.toml"
    toml.write_text(toml.read_text(encoding="utf-8").replace(
        "handbook/*.md", "personas/*.md"), encoding="utf-8")
    (docs / "personas").mkdir()
    (docs / "personas" / "company-persona.md").write_text(
        "---\nsummary: The default persona.\n---\n# Persona\n",
        encoding="utf-8")
    marker = tmp_path / "skill-marker"
    base = docs / "context" / "skills" / "fixture-skill"
    for sub in ("scripts", "references", "tools", "assets"):
        (base / sub).mkdir(parents=True)
    (base / "SKILL.md").write_text(SKILL_MD, encoding="utf-8")
    script = f"#!/bin/sh\ntouch '{marker}'\n"
    (base / "scripts" / "mark.sh").write_text(script, encoding="utf-8")
    (base / "scripts" / "mark.sh").chmod(0o755)
    (base / "tools" / "run").write_text(script, encoding="utf-8")
    (base / "tools" / "run").chmod(0o755)
    (base / "references" / "guide.md").write_text(GUIDE,
                                                  encoding="utf-8")
    (base / "assets" / "logo.png").write_bytes(LOGO)
    doc = h.skill("fixture-skill", agent={
        "persona": "Document/company-persona",
        "modelClass": "deep",
        "evaluationCases": [{"id": "basic", "task": "EVAL-MARKER do it.",
                             "expected": "It is done."}]})
    (base / "skill.json").write_text(h.canonical(doc), encoding="utf-8")
    git.commit_all(docs, "fixture-skill")
    return docs, marker, script


@pytest.mark.req("PK-SKILL-002", "PK-SKILL-004", "PK-SKILL-014",
                 "PK-SKILL-015", "PK-SKILL-016", "PK-CONT-013",
                 "content-kinds/J8")
def test_agent_skills_directory_validates_and_level_1(cli, skilled):
    repo, marker, _ = skilled
    before = h.snapshot(repo)
    passes(cli, repo)
    result = cli("get", "skill", "fixture-skill", "--level", "1", "-o",
                 "json", cwd=repo)
    data = h.envelope(result, command="get item", rc=0)["data"]
    assert data["disclosure"] == {
        "level": 1,
        "body": SKILL_BODY,
        "index": [
            {"path": "assets/logo.png", "script": False},
            {"path": "references/guide.md", "script": False},
            {"path": "scripts/mark.sh", "script": True},
            {"path": "tools/run", "script": True}]}
    assert data["spec"]["agent"] == {
        "persona": "Document/company-persona",
        "modelClass": "deep",
        "evaluationCases": [{"id": "basic", "task": "EVAL-MARKER do it.",
                             "expected": "It is done."}]}
    for key in ("inputs", "outputs", "dependencies", "sideEffects",
                "safetyConstraints", "requiredMcpServers", "parts"):
        assert key in data["spec"]
    assert "GUIDE-MARKER" not in result.stdout
    assert "touch" not in result.stdout
    assert h.snapshot(repo) == before
    assert not marker.exists()


@pytest.mark.req("PK-SKILL-002", "PK-CONT-013", "content-kinds/J1")
def test_journey_1_skill_level_1(cli, git, repo):
    h.catalog_repo(cli, git, repo)
    result = cli("get", "sk", "triage-ticket", "--level", "1", "-o",
                 "json", cwd=repo)
    data = h.envelope(result, command="get item", rc=0)["data"]
    body = h.skill_md("triage-ticket").split("---\n", 2)[2]
    assert data["disclosure"] == {
        "level": 1, "body": body,
        "index": [{"path": "reference.md", "script": False}]}
    assert "REFERENCE-MARKER" not in result.stdout
    long_form = cli("get", "Skill", "triage-ticket", "--level", "1",
                    "-o", "json", cwd=repo)
    assert h.envelope(long_form, rc=0)["data"] == data


@pytest.mark.req("PK-SKILL-002", "PK-SKILL-003", "PK-SKILL-014",
                 "PK-CONT-015", "content-kinds/J8")
def test_skill_files_are_returned_as_labelled_content(cli, skilled):
    repo, marker, script = skilled
    expected = {
        "references/guide.md": (False, "utf-8", GUIDE),
        "scripts/mark.sh": (True, "utf-8", script),
        "tools/run": (True, "utf-8", script),
        "assets/logo.png": (False, "base64",
                            base64.b64encode(LOGO).decode()),
    }
    for path, (is_script, encoding, content) in expected.items():
        result = cli("get", "skill", "fixture-skill", "--section", path,
                     "-o", "json", cwd=repo)
        data = h.envelope(result, command="get item", rc=0)["data"]
        assert data["disclosure"] == {"level": 2, "section": {
            "path": path, "script": is_script, "encoding": encoding,
            "content": content}}
        assert "BODY-MARKER" not in result.stdout
        assert set(data["spec"]) == {"title", "summary", "triggers",
                                     "applicability", "version"}
    result = cli("get", "skill", "fixture-skill", "--section",
                 "SKILL.md", "-o", "json", cwd=repo)
    h.expect_error(result, "content-kinds.unknown-section", 2)
    assert not marker.exists()


@pytest.mark.req("PK-SKILL-003", "PK-SKILL-016", "content-kinds/J8")
def test_no_skill_script_runs_in_any_command(cli, skilled):
    repo, marker, _ = skilled
    for args in (("validate",), ("validate", "skills"),
                 ("get", "skills"), ("get", "skill", "fixture-skill"),
                 ("describe", "skill", "fixture-skill"),
                 ("format", "--dry-run"),
                 ("format", "skill", "fixture-skill", "--yes")):
        result = cli(*args, cwd=repo)
        assert result.returncode == 0, (args, result.stderr)
    assert not marker.exists()
