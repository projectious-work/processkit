"""content-kinds@v1 journeys 1, 2, 3, 4, 5: levels and attribution."""

from __future__ import annotations

import json

import helpers_part2 as h
import pytest

STD = "context/standards/git-branching.json"
MCP = "context/mcp-servers/issue-tracker.json"
SKILL = "context/skills/triage-ticket/skill.json"
PROC = "context/processes/ticket-handling.json"
DEC = "context/decisions/trunk-based.md"
BODY = "\nNOTES-MARKER The team discussed this at the offsite.\n"
MARKERS = ["RULE-MARKER", "SECTION-MARKER", "REFERENCE-MARKER",
           "CONTEXT-MARKER", "ALT-MARKER", "NOTES-MARKER",
           "Reproduce the problem"]

COMMON_SPEC = {"title", "summary", "triggers"}
ITEMS = {
    "Standard": ("git-branching", STD,
                 COMMON_SPEC | {"applicability", "version"}),
    "ProcessSpecification": ("ticket-handling", PROC,
                             COMMON_SPEC | {"applicability", "version"}),
    "Skill": ("triage-ticket", SKILL,
              COMMON_SPEC | {"applicability", "version"}),
    "MCPServer": ("issue-tracker", MCP, COMMON_SPEC),
    "DecisionRecord": ("trunk-based", DEC,
                       COMMON_SPEC | {"status", "date"}),
}
SHORT = {kind: short for kind, _, short in h.TYPE_NAMES}


@pytest.fixture
def full(cli, git, repo):
    """Journeys 1, 2, and 5 completed and committed."""
    h.catalog_repo(cli, git, repo)
    h.write_item(repo, h.ticket_process())
    h.write_item(repo, h.decision("trunk-based"), BODY)
    git.commit_all(repo, "full")
    return repo


def get(cli, repo, *args: str) -> dict:
    result = cli("get", *args, "-o", "json", cwd=repo)
    return h.envelope(result, command="get item", rc=0)["data"]


def authored(repo, rel: str) -> dict:
    if rel.endswith(".md"):
        text = (repo / rel).read_text(encoding="utf-8")
        return json.loads(text.split("---json\n", 1)[1].split(
            "\n---\n", 1)[0])
    return json.loads((repo / rel).read_text(encoding="utf-8"))


def check_level_0(item: dict, kind: str, name: str, spec_keys: set,
                  level: int = 0) -> None:
    """Exactly the level-0 members of content-kinds@v1 ``levels``."""
    assert set(item) - {"status"} == {"kind", "metadata", "spec",
                                      "disclosure"}
    assert item["kind"] == kind
    assert item["metadata"]["name"] == name
    assert set(item["metadata"]) <= {"name", "namespace", "labels"}
    assert set(item["spec"]) == spec_keys
    assert item["disclosure"]["level"] == level


# --- level 0 ---------------------------------------------------------------

@pytest.mark.req("PK-CONT-001", "PK-CONT-002", "PK-CONT-013",
                 "content-kinds/J1", "content-kinds/J3")
@pytest.mark.parametrize("kind", sorted(ITEMS))
def test_listing_is_level_0(cli, full, kind):
    name, rel, spec_keys = ITEMS[kind]
    result = cli("get", kind, "-o", "json", cwd=full)
    env = h.envelope(result, command="get", rc=0)
    h.check_schema(env["data"], "mcp-context-serving",
                   "list-result.schema.json")
    entries = [e for e in env["data"]["items"]
               if e["ref"]["name"] == name]
    assert len(entries) == 1
    check_level_0(entries[0]["item"], kind, name, spec_keys)
    assert entries[0]["item"]["disclosure"] == {"level": 0}
    source = authored(full, rel)
    for key in ("title", "summary", "triggers"):
        assert entries[0]["item"]["spec"][key] == source["spec"][key]
    assert entries[0]["item"]["metadata"]["labels"] == source[
        "metadata"]["labels"]
    for marker in MARKERS:
        assert marker not in result.stdout


@pytest.mark.req("PK-CONT-001", "PK-CONT-013", "PK-CONT-019",
                 "content-kinds/J1")
@pytest.mark.parametrize("kind", sorted(ITEMS))
def test_single_item_at_level_0(cli, full, kind):
    name, _, spec_keys = ITEMS[kind]
    result = cli("get", kind, name, "--level", "0", "-o", "json",
                 cwd=full)
    data = h.envelope(result, command="get item", rc=0)["data"]
    check_level_0(data, kind, name, spec_keys)
    assert data["disclosure"] == {"level": 0}
    for marker in MARKERS:
        assert marker not in result.stdout
    short = get(cli, full, SHORT[kind], name, "--level", "0")
    assert short == data


@pytest.mark.req("PK-CONT-013")
def test_applicability_is_a_level_0_member_only_when_declared(cli, full):
    doc = h.mcp_server("issue-tracker")
    doc["spec"]["applicability"] = {"profiles": ["cli"]}
    h.write_item(full, doc)
    data = get(cli, full, "mcp", "issue-tracker", "--level", "0")
    assert set(data["spec"]) == COMMON_SPEC | {"applicability"}
    assert data["spec"]["applicability"] == {"profiles": ["cli"]}


# --- attribution (PK-CONT-003, PK-CONT-016) -------------------------------

@pytest.mark.req("PK-CONT-003", "PK-CONT-016", "content-kinds/J3")
@pytest.mark.parametrize("kind", sorted(ITEMS))
@pytest.mark.parametrize("level", ["0", "1"])
def test_every_served_item_is_attributed(cli, full, kind, level):
    name, rel, _ = ITEMS[kind]
    data = get(cli, full, kind, name, "--level", level)
    status = data["status"]
    h.check_schema(status, "ontology", "status.schema.json")
    assert data["kind"] == kind
    assert data["metadata"]["name"] == name
    assert status["source"]["path"] == rel
    assert status["digest"] == h.sha((full / rel).read_bytes())
    assert status["validation"] == {"outcome": "valid",
                                    "diagnostics": []}
    assert status["provenance"] is not None
    assert status["uncommitted"] is False
    if kind in ("Standard", "ProcessSpecification", "Skill"):
        assert data["spec"]["version"] == authored(
            full, rel)["spec"]["version"]
    elif level == "0":
        assert "version" not in data["spec"]


@pytest.mark.req("PK-CONT-003", "content-kinds/J3")
def test_list_entries_are_attributed(cli, full):
    result = cli("get", "standards", "-o", "json", cwd=full)
    env = h.envelope(result, command="get", rc=0)
    entry = env["data"]["items"][0]
    assert entry["ref"]["name"] == "git-branching"
    assert entry["status"]["source"]["path"] == STD
    assert entry["status"]["digest"] == h.sha((full / STD).read_bytes())
    assert entry["status"]["validation"] == {"outcome": "valid"}
    assert entry["item"]["spec"]["version"] == "0.1.0"


@pytest.mark.req("PK-CONT-003")
def test_uncommitted_content_is_marked(cli, full):
    doc = h.git_branching(owner="Changed and not committed")
    h.write_item(full, doc)
    data = get(cli, full, "standard", "git-branching")
    assert data["status"]["uncommitted"] is True
    assert data["status"]["digest"] == h.sha((full / STD).read_bytes())


# --- Standard (PK-STD-002) -------------------------------------------------

@pytest.mark.req("PK-CONT-001", "PK-CONT-013", "PK-STD-001",
                 "PK-STD-002", "content-kinds/J1", "content-kinds/J3")
def test_standard_level_1(cli, full):
    result = cli("get", "standard", "git-branching", "--level", "1",
                 "-o", "json", cwd=full)
    data = h.envelope(result, command="get item", rc=0)["data"]
    source = authored(full, STD)
    assert set(source["spec"]) - {"sections"} <= set(data["spec"])
    assert "sections" not in data["spec"]
    assert [(r["id"], r["level"], r["text"])
            for r in data["spec"]["rules"]] == [
        (r["id"], r["level"], r["text"]) for r in source["spec"]["rules"]]
    assert data["disclosure"] == {
        "level": 1,
        "index": [{"id": "branches", "title": "Branches"},
                  {"id": "merging", "title": "Merging"}]}
    assert "SECTION-MARKER" not in result.stdout
    default = get(cli, full, "standard", "git-branching")
    assert default == data


@pytest.mark.req("PK-CONT-001", "PK-CONT-013", "PK-CONT-015",
                 "PK-STD-002", "content-kinds/J3")
@pytest.mark.parametrize("index", [0, 1])
def test_standard_section(cli, full, index):
    source = authored(full, STD)
    section = source["spec"]["sections"][index]
    result = cli("get", "Standard", "git-branching", "--section",
                 section["id"], "-o", "json", cwd=full)
    data = h.envelope(result, command="get item", rc=0)["data"]
    check_level_0(data, "Standard", "git-branching",
                  ITEMS["Standard"][2], level=2)
    assert data["disclosure"] == {"level": 2, "section": section}
    other = source["spec"]["sections"][1 - index]["body"]
    assert other not in result.stdout
    assert "RULE-MARKER" not in result.stdout
    assert data["status"]["source"]["path"] == STD


@pytest.mark.req("PK-CONT-015")
@pytest.mark.parametrize("args", [
    ("standard", "git-branching", "--section", "nonexistent"),
    ("standard", "git-branching", "--section", "GB-001"),
    ("mcp", "issue-tracker", "--section", "transport"),
    ("proc", "ticket-handling", "--section", "nonexistent"),
    ("sk", "triage-ticket", "--section", "SKILL.md"),
    ("sk", "triage-ticket", "--section", "skill.json"),
    ("sk", "triage-ticket", "--section", "missing.md"),
    ("dr", "trunk-based", "--section", "decision"),
], ids=lambda a: "-".join(a[:1] + a[3:]))
def test_unknown_section(cli, full, args):
    result = cli("get", *args, "-o", "json", cwd=full)
    env = h.expect_error(result, "content-kinds.unknown-section", 2)
    for marker in MARKERS:
        assert marker not in result.stdout
    if env is not None:
        found = h.diag(env, "content-kinds.unknown-section")
        assert found["category"] == "usage"


# --- MCPServer --------------------------------------------------------------

@pytest.mark.req("PK-CONT-013", "PK-CONT-016", "PK-CAT-002",
                 "content-kinds/J1", "content-kinds/J3")
def test_mcp_server_level_1_is_the_server_entry(cli, full):
    data = get(cli, full, "mcp", "issue-tracker", "--level", "1")
    source = authored(full, MCP)
    for key, value in source["spec"].items():
        assert data["spec"][key] == value, key
    assert data["disclosure"]["level"] == 1
    assert data["spec"]["version"] == "1.0.0"
    assert data["status"]["digest"] == h.sha((full / MCP).read_bytes())


# --- ProcessSpecification (PK-PROC-005) ------------------------------------

@pytest.mark.req("PK-PROC-005", "PK-CONT-001", "PK-CONT-013",
                 "content-kinds/J2")
def test_process_level_1_is_the_outline(cli, full):
    result = cli("get", "proc", "ticket-handling", "--level", "1", "-o",
                 "json", cwd=full)
    data = h.envelope(result, command="get item", rc=0)["data"]
    source = authored(full, PROC)["spec"]
    spec = data["spec"]
    allowed = COMMON_SPEC | {
        "applicability", "version", "status", "owner", "workItemType",
        "instanceSystem", "shape", "decisions", "final", "overrides",
        "stateMachine"}
    assert set(source) <= set(spec) <= allowed
    for key in ("status", "owner", "workItemType", "instanceSystem"):
        assert spec[key] == source[key]
    outline = spec["stateMachine"]
    assert set(outline) == {"initial", "states", "transitions"}
    assert outline["initial"] == "new"
    assert [s["id"] for s in outline["states"]] == [
        "new", "triaged", "in-progress", "closed"]
    for state in outline["states"]:
        assert {"id", "title"} <= set(state) <= {"id", "title",
                                                 "terminal"}
    assert outline["states"][3]["terminal"] is True
    for served, given in zip(outline["transitions"],
                             source["stateMachine"]["transitions"],
                             strict=True):
        assert set(served) <= {"from", "to", "title", "roles", "gates"}
        assert (served["from"], served["to"], served["roles"]) == (
            given["from"], given["to"], given["roles"])
    gates = outline["transitions"][2]["gates"]
    assert gates == [{"id": "review-approved",
                      "title": "Review approved"}]
    assert data["disclosure"] == {"level": 1, "index": [
        {"id": "new", "title": "New"},
        {"id": "triaged", "title": "Triaged"},
        {"id": "in-progress", "title": "In progress"},
        {"id": "closed", "title": "Closed"}]}
    assert "Reproduce the problem" not in result.stdout
    assert "guidance" not in result.stdout


@pytest.mark.req("PK-PROC-005", "PK-CONT-015", "content-kinds/J2")
def test_process_state_section(cli, full):
    result = cli("get", "proc", "ticket-handling", "--section",
                 "triaged", "-o", "json", cwd=full)
    data = h.envelope(result, command="get item", rc=0)["data"]
    check_level_0(data, "ProcessSpecification", "ticket-handling",
                  ITEMS["ProcessSpecification"][2], level=2)
    assert set(data["disclosure"]) == {"level", "section"}
    section = data["disclosure"]["section"]
    machine = authored(full, PROC)["spec"]["stateMachine"]
    state = machine["states"][1]
    for key, value in state.items():
        assert section[key] == value, key
    assert set(section) - {"terminal"} == set(state) | {"transitions"}
    assert len(section["transitions"]) == 1
    for key, value in machine["transitions"][1].items():
        assert section["transitions"][0][key] == value, key
    assert "The ticket was reported" not in result.stdout
    assert "review-approved" not in result.stdout


# --- DecisionRecord (PK-DEC-005) -------------------------------------------

@pytest.mark.req("PK-DEC-005", "PK-CONT-013", "content-kinds/J5")
def test_decision_level_1(cli, full):
    result = cli("get", "dr", "trunk-based", "--level", "1", "-o",
                 "json", cwd=full)
    data = h.envelope(result, command="get item", rc=0)["data"]
    source = authored(full, DEC)["spec"]
    core = {"deciders", "decision", "consequences"}
    assert ITEMS["DecisionRecord"][2] | core <= set(data["spec"])
    assert set(data["spec"]) <= (ITEMS["DecisionRecord"][2] | core
                                 | {"supersedes"})
    for key in core | {"status", "date"}:
        assert data["spec"][key] == source[key]
    assert data["disclosure"] == {"level": 1, "index": [
        {"id": "context"}, {"id": "alternatives"}, {"id": "notes"}]}
    for marker in ("CONTEXT-MARKER", "ALT-MARKER", "NOTES-MARKER"):
        assert marker not in result.stdout


@pytest.mark.req("PK-DEC-005", "PK-CONT-015", "content-kinds/J5")
def test_decision_sections(cli, full):
    source = authored(full, DEC)["spec"]
    expected = {
        "context": {"id": "context", "body": source["context"]},
        "alternatives": {"id": "alternatives",
                         "alternatives": source["alternatives"]},
        "notes": {"id": "notes", "body": BODY},
    }
    markers = {"context": "CONTEXT-MARKER", "alternatives": "ALT-MARKER",
               "notes": "NOTES-MARKER"}
    for key, section in expected.items():
        result = cli("get", "dr", "trunk-based", "--section", key, "-o",
                     "json", cwd=full)
        data = h.envelope(result, command="get item", rc=0)["data"]
        check_level_0(data, "DecisionRecord", "trunk-based",
                      ITEMS["DecisionRecord"][2], level=2)
        assert data["disclosure"] == {"level": 2, "section": section}
        for other, marker in markers.items():
            assert (marker in result.stdout) == (other == key)


@pytest.mark.req("PK-DEC-005", "PK-CONT-015")
def test_decision_without_notes_and_alternatives(cli, full):
    doc = h.decision("plain-decision", status="proposed")
    del doc["spec"]["alternatives"]
    h.write_item(full, doc, "")
    data = get(cli, full, "dr", "plain-decision", "--level", "1")
    assert data["disclosure"] == {"level": 1,
                                  "index": [{"id": "context"}]}
    for key in ("alternatives", "notes"):
        result = cli("get", "dr", "plain-decision", "--section", key,
                     "-o", "json", cwd=full)
        h.expect_error(result, "content-kinds.unknown-section", 2)


# --- invalid items (PK-CONT-011, PK-CONT-018) -----------------------------

@pytest.fixture
def broken(cli, git, full):
    """Journey 4 step 5: issue-tracker carries a bearer token."""
    doc = h.mcp_server("issue-tracker")
    doc["spec"]["authentication"]["notes"] = (
        "Bearer " + "abcdefghijklmnopqrstuvwxyz")
    h.write_item(full, doc)
    git.commit_all(full, "broken")
    return full


@pytest.mark.req("PK-CONT-011", "PK-CONT-018", "PK-CAT-003",
                 "content-kinds/J4")
def test_invalid_item_in_a_listing(cli, broken):
    result = cli("get", "mcpservers", "-o", "json", cwd=broken)
    env = json.loads(result.stdout)
    h.check_schema(env, "cli", "result-envelope.schema.json")
    entries = [e for e in env["data"]["items"]
               if e["ref"]["name"] == "issue-tracker"]
    assert len(entries) == 1
    entry = entries[0]
    assert entry["ref"] == {"kind": "MCPServer", "namespace": "root",
                            "name": "issue-tracker"}
    assert "spec" not in entry["item"]
    assert entry["item"]["kind"] == "MCPServer"
    assert entry["item"]["metadata"]["name"] == "issue-tracker"
    assert set(entry["item"].get("disclosure", {})) <= {"level"}
    assert entry["status"]["validation"]["outcome"] == "invalid"
    assert entry["status"]["source"]["path"] == MCP
    assert entry["status"]["digest"] == h.sha((broken / MCP).read_bytes())
    assert "abcdefghijklmnopqrstuvwxyz" not in (
        result.stdout + result.stderr)


@pytest.mark.req("PK-CONT-011", "PK-CONT-018", "content-kinds/J4")
def test_invalid_item_read_alone(cli, broken):
    result = cli("get", "mcp", "issue-tracker", "-o", "json", cwd=broken)
    env = json.loads(result.stdout)
    h.check_schema(env, "cli", "result-envelope.schema.json")
    data = env["data"]
    assert data["kind"] == "MCPServer"
    assert data["metadata"]["name"] == "issue-tracker"
    assert "spec" not in data
    assert set(data.get("disclosure", {})) <= {"level"}
    validation = data["status"]["validation"]
    assert validation["outcome"] == "invalid"
    assert "content-kinds.secret-in-catalog-entry" in [
        d["code"] for d in validation["diagnostics"]]
    assert "abcdefghijklmnopqrstuvwxyz" not in (
        result.stdout + result.stderr)


@pytest.mark.req("PK-CONT-011", "content-kinds/J4")
def test_valid_items_stay_available_beside_an_invalid_one(cli, broken):
    data = get(cli, broken, "standard", "git-branching")
    assert data["status"]["validation"]["outcome"] == "valid"
    assert data["spec"]["rules"]
    result = cli("get", "skills", "-o", "name", cwd=broken)
    assert result.stdout == "Skill/root/triage-ticket\n"
