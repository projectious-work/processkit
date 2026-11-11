"""mcp-context-serving@v1 journey 3: level-by-level disclosure through
list and get, resources, prompts, and explain; and the MCP halves of
content-kinds@v1 journeys 2, 3, 5, 8, and 10."""

from __future__ import annotations

import base64
import json

import helpers_mcp as hm
import helpers_part1 as h1
import helpers_part2 as h2
import pytest

RULES_URI = "processkit://root/Standard/release-rules"


@pytest.fixture
def gov(cli, git, repo):
    return hm.governed(cli, git, repo)


@pytest.fixture
def server(cli, gov):
    with hm.serve(cli, gov) as started:
        yield started


def cli_get(cli, repo, *args: str):
    return cli("get", *args, "-o", "json", cwd=repo)


# --- list ------------------------------------------------------------------

@pytest.mark.req("PK-MCP-021", "PK-MCP-060", "PK-MCP-083", "PK-MCP-087",
                 "PK-CONT-001", "PK-CONT-002", "PK-MODEL-062",
                 "PK-CLI-001", "PK-CLI-040", "PK-CLI-051",
                 "mcp-context-serving/J3", "content-kinds/J3")
def test_list_returns_level_0_entries_and_equals_the_cli(
        cli, gov, server):
    call = server.ok("list", kind="Standard")
    data = call.data
    assert hm.names(data["items"]) == ["always-on", "doc-style",
                                       "release-rules"]
    assert data["nextCursor"] is None
    assert data["excluded"] == {"items": []}
    for item in data["items"]:
        assert "basis" not in item
        assert item["trust"] == "instruction"
        hm.check_entry(server, item, level=0)
        assert set(item["item"]["spec"]) == {
            "title", "summary", "triggers", "applicability", "version"}
    for marker in ("RULE-TEXT", "RELEASE-RULE", "ALWAYS-RULE",
                   "SECTION-BODY"):
        assert marker not in call.text
    hm.assert_equivalent(cli_get(cli, gov, "Standard", "-A"), call, "get")
    rooted = server.ok("list", kind="Standard", namespace="root")
    hm.assert_equivalent(cli_get(cli, gov, "Standard"), rooted, "get")


@pytest.mark.req("PK-MCP-021", "PK-MODEL-045", "PK-CLI-001",
                 "mcp-context-serving/J3")
def test_list_selector_filters_like_the_cli(cli, gov, server):
    call = server.ok("list", kind="ProcessSpecification",
                     selector="area=support")
    assert hm.names(call.data["items"]) == ["ticket-handling"]
    hm.assert_equivalent(
        cli_get(cli, gov, "ProcessSpecification", "-A", "-l",
                "area=support"), call, "get")
    none = server.ok("list", kind="ProcessSpecification",
                     selector="area=other")
    assert none.data["items"] == []
    hm.assert_equivalent(
        cli_get(cli, gov, "ProcessSpecification", "-A", "-l",
                "area=other"), none, "get")


@pytest.mark.req("PK-MCP-021", "PK-MCP-087", "PK-MCP-060")
@pytest.mark.parametrize("kind,expected,trust", [
    ("Standard", ["always-on", "doc-style", "release-rules"],
     "instruction"),
    ("ProcessSpecification", ["ticket-handling"], "instruction"),
    ("Skill", ["triage-ticket"], "instruction"),
    ("MCPServer", ["issue-tracker"], "reference"),
    ("DecisionRecord", [], None),
    ("Document", [], None),
])
def test_every_content_kind_is_listed(server, kind, expected, trust):
    data = server.ok("list", kind=kind).data
    assert hm.names(data["items"]) == expected
    for item in data["items"]:
        assert item["ref"]["kind"] == kind
        assert item["trust"] == trust
        hm.check_entry(server, item)


@pytest.mark.req("PK-MCP-021", "PK-CONT-019", "PK-MCP-085")
@pytest.mark.parametrize("kind", ["STANDARD", "Standards", "Nosuchkind"])
def test_kind_argument_is_case_sensitive(server, kind):
    for tool, extra in (("list", {}), ("get", {"name": "release-rules"}),
                        ("explain", {"name": "release-rules"})):
        found = server.fail(tool, "content-kinds.unknown-kind", kind=kind,
                            **extra)
        assert found["category"] == "usage"


@pytest.mark.req("PK-MCP-021", "PK-MCP-085", "PK-MODEL-045")
def test_list_argument_errors(server):
    server.fail("list", hm.INVALID_ARGUMENT)
    server.fail("list", hm.INVALID_ARGUMENT, kind="Standard", level=0)
    # A namespace that fails the name pattern holds nothing.
    empty = server.ok("list", kind="Standard", namespace="Not_A_Name")
    assert empty.data["items"] == []
    found = server.fail("list", "ontology.invalid-selector",
                        kind="Standard", selector="area==delivery")
    assert h1.selector_offset(found) == 5


# --- get -------------------------------------------------------------------

@pytest.mark.req("PK-MCP-061", "PK-MCP-021", "PK-PROD-008", "PK-CONT-013",
                 "PK-CONT-003", "PK-CONT-015", "PK-STD-002", "PK-CLI-001",
                 "PK-CLI-040", "mcp-context-serving/J3")
def test_get_levels_defaults_and_cli_equality(cli, gov, server):
    name = {"kind": "Standard", "name": "release-rules"}
    default = server.ok("get", **name)
    level_0 = server.ok("get", **name, level=0)
    level_1 = server.ok("get", **name, level=1)
    section = server.ok("get", **name, section="signing")
    explicit = server.ok("get", **name, level=2, section="signing")
    rooted = server.ok("get", **name, namespace="root", level=1)

    assert default.data == level_1.data == rooted.data
    assert section.data == explicit.data
    assert level_0.data["disclosure"] == {"level": 0}
    assert set(level_0.data["spec"]) == {
        "title", "summary", "triggers", "applicability", "version"}
    assert "RELEASE-RULE" not in level_0.text

    assert level_1.data["disclosure"] == {"level": 1, "index": [
        {"id": "tagging", "title": "Tagging"},
        {"id": "signing", "title": "Signing"}]}
    assert [(r["id"], r["level"], r["text"], r["section"])
            for r in level_1.data["spec"]["rules"]] == [
        ("RR-001", "MUST", "RELEASE-RULE tag every release.", "tagging")]
    assert "sections" not in level_1.data["spec"]
    assert "SECTION-BODY" not in level_1.text

    assert section.data["disclosure"] == {"level": 2, "section": {
        "id": "signing", "title": "Signing",
        "body": "SECTION-BODY-SIGNING how to sign."}}
    assert set(section.data["spec"]) == set(level_0.data["spec"])
    assert "SECTION-BODY-TAGGING" not in section.text
    assert "RELEASE-RULE" not in section.text

    for call in (level_0, level_1, section):
        status = call.data["status"]
        assert call.data["kind"] == "Standard"
        assert call.data["metadata"]["name"] == "release-rules"
        assert status["source"]["path"] == (
            "context/standards/release-rules.json")
        assert status["digest"] == h2.sha(
            (gov / "context/standards/release-rules.json").read_bytes())
        assert status["validation"]["outcome"] == "valid"
        assert status["provenance"]["origin"]["upstream"] is None
    assert level_1.data["spec"]["version"] == "1.2.0"

    hm.assert_equivalent(
        cli_get(cli, gov, "Standard", "release-rules"), default,
        "get item")
    hm.assert_equivalent(
        cli_get(cli, gov, "Standard", "release-rules", "--level", "0"),
        level_0, "get item")
    hm.assert_equivalent(
        cli_get(cli, gov, "Standard", "release-rules", "--level", "1"),
        level_1, "get item")
    hm.assert_equivalent(
        cli_get(cli, gov, "Standard", "release-rules", "--section",
                "signing"), section, "get item")


@pytest.mark.req("PK-MCP-061", "PK-MCP-085", "PK-MCP-048", "PK-CLI-001",
                 "mcp-context-serving/J3", "mcp-context-serving/J10")
def test_get_level_and_section_combinations_that_fail(cli, gov, server):
    name = {"kind": "Standard", "name": "release-rules"}
    cases = [
        ({"level": 2}, ("--level", "2")),
        ({"level": 0, "section": "signing"},
         ("--level", "0", "--section", "signing")),
        ({"level": 1, "section": "signing"},
         ("--level", "1", "--section", "signing")),
        ({"level": 3}, ("--level", "3")),
    ]
    for arguments, options in cases:
        found = server.fail("get", hm.INVALID_ARGUMENT, **name,
                            **arguments)
        assert found["category"] == "usage"
        assert found["scope"] == "invocation"
        assert found["nextAction"] == "fix-invocation"
        h1.assert_schema(found, "cli", "diagnostic.schema.json")
        call = server.tool("get", **name, **arguments)
        result = cli_get(cli, gov, "Standard", "release-rules", *options)
        assert result.returncode == 2
        assert hm.INVALID_ARGUMENT in [
            d["code"] for d in hm.cli_env(result)["diagnostics"]]
        hm.assert_equivalent(result, call)
    # Journey 10 step 3: the same failure twice is identical.
    first = server.tool("get", **name, level=3)
    second = server.tool("get", **name, level=3)
    assert first.raw == second.raw


@pytest.mark.req("PK-MCP-021", "PK-MCP-085", "PK-CONT-015", "PK-CLI-001")
def test_get_missing_item_and_unknown_section(cli, gov, server):
    found = server.fail("get", hm.NOT_FOUND, kind="Standard",
                        name="no-such-standard")
    assert found["category"] == "usage"
    assert found["scope"] == "item"
    assert found["nextAction"] == "fix-invocation"
    missing = server.tool("get", kind="Standard", name="no-such-standard")
    result = cli_get(cli, gov, "Standard", "no-such-standard")
    hm.assert_equivalent(result, missing)
    assert result.returncode == 2
    server.fail("get", hm.NOT_FOUND, kind="Skill", name="release-rules")
    found = server.fail("get", "content-kinds.unknown-section",
                        kind="Standard", name="release-rules",
                        section="nonexistent")
    assert found["category"] == "usage"
    server.fail("get", "content-kinds.unknown-section", kind="MCPServer",
                name="issue-tracker", section="anything")
    server.fail("get", hm.INVALID_ARGUMENT, kind="Standard")
    server.fail("get", hm.INVALID_ARGUMENT, kind="Standard",
                name="release-rules", section="")
    server.fail("get", hm.INVALID_ARGUMENT, kind="Standard",
                name="release-rules", limit=1)


# --- resources -------------------------------------------------------------

@pytest.mark.req("PK-MCP-023", "PK-MCP-067", "PK-SEC-002",
                 "mcp-context-serving/J3")
def test_resource_content_equals_get_at_level_1(server):
    for item in hm.governed_items():
        kind, name = item["kind"], item["metadata"]["name"]
        uri = f"processkit://root/{kind}/{name}"
        content = server.read_resource(uri)
        data = server.ok("get", kind=kind, name=name, level=1).data
        assert content["text"] == hm.jcs(data)
        assert json.loads(content["text"])["kind"] == kind
    assert "SECTION-BODY" not in server.read_resource(RULES_URI)["text"]


@pytest.mark.req("PK-MCP-023", "PK-MCP-067", "PK-MCP-083")
def test_resources_list_orders_items_by_kind_namespace_name(server):
    uris = [r["uri"] for r in server.resources()]
    assert len(uris) == len(set(uris))
    content = [u for u in uris if u.startswith("processkit://")
               and u.split("/")[3] in hm.KIND_TOKENS]
    assert content == [
        "processkit://root/Standard/always-on",
        "processkit://root/Standard/doc-style",
        "processkit://root/Standard/release-rules",
        "processkit://root/ProcessSpecification/ticket-handling",
        "processkit://root/Skill/triage-ticket",
        "processkit://root/MCPServer/issue-tracker",
    ]
    for uri in content:
        server.read_resource(uri)


@pytest.mark.req("PK-MCP-067", "PK-MCP-085")
def test_reading_a_missing_resource_fails_with_item_not_found(server):
    for uri in ("processkit://root/Standard/no-such-standard",
                "processkit://root/Skill/release-rules"):
        response = server.request("resources/read", {"uri": uri})
        assert "error" in response and "result" not in response
        assert hm.NOT_FOUND in json.dumps(response)
        assert len(json.dumps(response).encode("utf-8")) <= 8192
    server.read_resource(RULES_URI)


# --- prompts (recommended) -------------------------------------------------

@pytest.mark.req("PK-MCP-023", "PK-MCP-068", "mcp-context-serving/J3")
def test_prompts_offer_skills_and_processes(server):
    if "prompts" not in server.init["capabilities"]:
        pytest.skip("the server offers no prompts (PK-MCP-068 applies "
                    "only where prompts are offered)")
    prompts = server.result("prompts/list")["prompts"]
    assert sorted(p["name"] for p in prompts) == [
        "ProcessSpecification/ticket-handling", "Skill/triage-ticket"]
    for prompt in prompts:
        kind, name = prompt["name"].split("/")
        item = server.ok("get", kind=kind, name=name, level=0).data
        assert not prompt.get("arguments")
        assert prompt["description"] == item["spec"]["summary"]
        got = server.result("prompts/get", {"name": prompt["name"]})
        assert len(got["messages"]) == 1
        message = got["messages"][0]
        assert message["role"] == "user"
        assert message["content"]["type"] == "text"
        assert message["content"]["text"] == server.read_resource(
            f"processkit://root/{kind}/{name}")["text"]
    response = server.request("prompts/get",
                              {"name": "Skill/no-such-skill"})
    assert "error" in response
    assert hm.NOT_FOUND in json.dumps(response)


# --- explain ---------------------------------------------------------------

@pytest.mark.req("PK-MCP-065", "PK-PROD-004", "PK-MODEL-062",
                 "PK-CLI-001", "PK-CLI-040", "mcp-context-serving/J3")
def test_explain_reports_applicability(cli, gov, server):
    call = server.ok("explain", kind="Standard", name="release-rules")
    assert call.data["applicability"] == {
        "alwaysOn": False, "profiles": ["service"],
        "labels": {"area": "delivery"}, "triggers": ["release checklist"],
        "withinPin": None}
    item = call.data["item"]
    level_0 = server.ok("get", kind="Standard", name="release-rules",
                        level=0).data
    assert item == level_0
    assert item["disclosure"] == {"level": 0}
    result = cli("describe", "Standard", "release-rules", "-o", "json",
                 cwd=gov)
    hm.assert_equivalent(result, call, "describe")

    always = server.ok("explain", kind="Standard", name="always-on").data
    assert always["applicability"]["alwaysOn"] is True
    assert always["applicability"]["profiles"] == ["*"]
    process = server.ok("explain", kind="ProcessSpecification",
                        name="ticket-handling", namespace="root").data
    assert process["applicability"] == {
        "alwaysOn": False, "profiles": None,
        "labels": {"area": "support"}, "triggers": ["new ticket"],
        "withinPin": None}
    found = server.fail("explain", hm.NOT_FOUND, kind="Standard",
                        name="no-such-standard")
    assert found["scope"] == "item"
    server.fail("explain", hm.INVALID_ARGUMENT, kind="Standard",
                name="release-rules", level=1)


# --- content-kinds journeys over MCP ---------------------------------------

BODY = "\nNOTES-MARKER The team discussed this at the offsite.\n"


@pytest.fixture
def full(cli, git, repo):
    """content-kinds journeys 1, 2, and 5 completed, plus the linear
    process of journey 10 and the skill files of journey 8."""
    h2.catalog_repo(cli, git, repo)
    h2.write_item(repo, h2.ticket_process(decisions=["trunk-based"]))
    h2.write_item(repo, h2.decision("trunk-based"), BODY)
    h2.write_item(repo, h2.git_branching(decisions=["trunk-based"]))
    h2.write_item(repo, h2.role("release-manager"))
    h2.write_item(repo, release_checklist())
    base = repo / "context" / "skills" / "triage-ticket"
    for sub in ("scripts", "tools", "assets"):
        (base / sub).mkdir()
    marker = repo.parent / "skill-marker"
    script = f"#!/bin/sh\ntouch '{marker}'\n"
    (base / "scripts" / "mark.sh").write_text(script, encoding="utf-8")
    (base / "scripts" / "mark.sh").chmod(0o755)
    (base / "tools" / "run").write_text(script, encoding="utf-8")
    (base / "tools" / "run").chmod(0o755)
    (base / "assets" / "logo.png").write_bytes(LOGO)
    git.commit_all(repo, "full")
    return repo


LOGO = bytes([0x89, 0x50, 0x4E, 0x47, 0xFF, 0xFE, 0xFD])


def release_checklist() -> dict:
    doc = h2.process("release-checklist")
    doc["metadata"]["labels"] = {"area": "release"}
    manager = ["Role/release-manager"]
    doc["spec"].update({
        "title": "Release checklist", "version": "1.0.0",
        "status": "active", "owner": "Release managers",
        "summary": "The ordered steps of a release.",
        "triggers": ["Publishing a release"],
        "workItemType": "release", "shape": "linear",
        "stateMachine": {
            "initial": "draft",
            "states": [
                {"id": "draft", "title": "Draft",
                 "artifacts": [{"name": "notes", "direction": "produced"}],
                 "inputs": [{"class": "instruction",
                             "description": "The branching rules.",
                             "ref": "Standard/git-branching"}]},
                {"id": "review", "title": "Review",
                 "guidance": "GUIDANCE-MARKER check the notes.",
                 "inputs": [{"class": "working",
                             "description": "The release notes.",
                             "artifact": "notes"}]},
                {"id": "published", "title": "Published",
                 "terminal": True},
            ],
            "transitions": [
                {"from": "draft", "to": "review", "roles": manager},
                {"from": "review", "to": "published", "roles": manager,
                 "gates": [{
                     "id": "release-approved",
                     "title": "Release approved", "kind": "approval",
                     "validator": {"description": "The manager approves."},
                     "authority": manager,
                     "evidence": [{"description": "The reviewed notes.",
                                   "artifact": "notes"}],
                     "waiver": {"authority": manager}}]},
            ],
        },
    })
    return doc


READS = [
    ("Standard", "git-branching", {"level": 0}),
    ("Standard", "git-branching", {"level": 1}),
    ("Standard", "git-branching", {"section": "merging"}),
    ("MCPServer", "issue-tracker", {"level": 0}),
    ("MCPServer", "issue-tracker", {"level": 1}),
    ("Skill", "triage-ticket", {"level": 0}),
    ("Skill", "triage-ticket", {"level": 1}),
    ("Skill", "triage-ticket", {"section": "reference.md"}),
    ("Skill", "triage-ticket", {"section": "scripts/mark.sh"}),
    ("Skill", "triage-ticket", {"section": "tools/run"}),
    ("Skill", "triage-ticket", {"section": "assets/logo.png"}),
    ("Skill", "triage-ticket", {"section": "SKILL.md"}),
    ("Skill", "triage-ticket", {"section": "skill.json"}),
    ("ProcessSpecification", "ticket-handling", {"level": 1}),
    ("ProcessSpecification", "ticket-handling", {"section": "triaged"}),
    ("ProcessSpecification", "ticket-handling",
     {"section": "nonexistent"}),
    ("ProcessSpecification", "release-checklist", {"section": "review"}),
    ("DecisionRecord", "trunk-based", {"level": 0}),
    ("DecisionRecord", "trunk-based", {"level": 1}),
    ("DecisionRecord", "trunk-based", {"section": "context"}),
    ("DecisionRecord", "trunk-based", {"section": "alternatives"}),
    ("DecisionRecord", "trunk-based", {"section": "notes"}),
    ("DecisionRecord", "trunk-based", {"section": "decision"}),
]


def options(arguments: dict) -> list[str]:
    out = []
    for key, value in arguments.items():
        out += [f"--{key}", str(value)]
    return out


@pytest.mark.req("PK-MCP-021", "PK-CLI-001", "PK-CLI-040", "PK-CONT-001",
                 "PK-CONT-003", "PK-CONT-013", "PK-CONT-015",
                 "PK-CONT-016", "PK-PROC-005", "PK-SKILL-002",
                 "PK-DEC-005", "content-kinds/J2", "content-kinds/J3",
                 "content-kinds/J5", "content-kinds/J8",
                 "content-kinds/J10")
def test_every_level_of_every_kind_equals_the_cli(cli, full):
    with hm.serve(cli, full) as server:
        for kind, name, arguments in READS:
            call = server.tool("get", kind=kind, name=name, **arguments)
            result = cli_get(cli, full, kind, name, *options(arguments))
            hm.assert_equivalent(result, call, "get item")
            if call.data is not None:
                assert call.data["kind"] == kind
                assert call.data["metadata"]["name"] == name
                status = call.data["status"]
                assert status["validation"]["outcome"] == "valid"
                assert status["source"]["path"].startswith("context/")
                assert "origin" in status["provenance"]


@pytest.mark.req("PK-PROC-005", "PK-CONT-015", "PK-PROC-009",
                 "PK-PROC-012", "content-kinds/J2", "content-kinds/J10")
def test_process_levels_over_mcp(cli, full):
    with hm.serve(cli, full) as server:
        level_1 = server.ok("get", kind="ProcessSpecification",
                            name="ticket-handling", level=1)
        machine = level_1.data["spec"]["stateMachine"]
        for state in machine["states"]:
            assert set(state) <= {"id", "title", "terminal"}
        for transition in machine["transitions"]:
            for gate in transition.get("gates", []):
                assert set(gate) == {"id", "title"}
        assert "Reproduce the problem" not in level_1.text
        triaged = server.ok("get", kind="ProcessSpecification",
                            name="ticket-handling", section="triaged")
        section = triaged.data["disclosure"]["section"]
        assert section["guidance"].startswith("Reproduce the problem")
        assert [t["to"] for t in section["transitions"]] == ["in-progress"]
        assert "review-approved" not in triaged.text
        server.fail("get", "content-kinds.unknown-section",
                    kind="ProcessSpecification", name="ticket-handling",
                    section="nonexistent")
        review = server.ok("get", kind="ProcessSpecification",
                           name="release-checklist", section="review")
        section = review.data["disclosure"]["section"]
        assert section["id"] == "review"
        gate = section["transitions"][0]["gates"][0]
        assert gate["kind"] == "approval"
        assert gate["validator"] == {
            "description": "The manager approves."}
        assert gate["authority"] == ["Role/release-manager"]
        assert gate["waiver"] == {"authority": ["Role/release-manager"]}
        assert gate["evidence"] == [{
            "description": "The reviewed notes.", "artifact": "notes"}]
        assert gate["blocking"] is True


@pytest.mark.req("PK-STD-002", "PK-CONT-016", "PK-DEC-002", "PK-DEC-005",
                 "content-kinds/J3", "content-kinds/J5")
def test_standard_and_decision_levels_over_mcp(cli, full):
    with hm.serve(cli, full) as server:
        listed = server.ok("list", kind="Standard")
        assert "RULE-MARKER" not in listed.text
        assert "SECTION-MARKER" not in listed.text
        standard = server.ok("get", kind="Standard", name="git-branching",
                             level=1)
        assert [(r["id"], r["level"]) for r in standard.data["spec"][
            "rules"]] == [("GB-001", "MUST"), ("GB-002", "SHOULD")]
        assert standard.data["disclosure"]["index"] == [
            {"id": "branches", "title": "Branches"},
            {"id": "merging", "title": "Merging"}]
        assert "SECTION-MARKER" not in standard.text
        assert standard.data["spec"]["decisions"] == ["trunk-based"]
        references = standard.data["status"]["references"]
        assert [r for r in references if r["resolved"]
                and r["ref"].endswith("trunk-based")]
        one = server.ok("get", kind="Standard", name="git-branching",
                        section="branches")
        assert one.data["disclosure"]["section"]["id"] == "branches"
        assert "SECTION-MARKER-2" not in one.text
        tracker = server.ok("get", kind="MCPServer", name="issue-tracker",
                            level=1)
        assert tracker.data["status"]["digest"] == h2.sha(
            (full / "context/mcp-servers/issue-tracker.json").read_bytes())
        decision = server.ok("get", kind="DecisionRecord",
                             name="trunk-based", level=1)
        assert "decision" in decision.data["spec"]
        assert "consequences" in decision.data["spec"]
        for marker in ("CONTEXT-MARKER", "ALT-MARKER", "NOTES-MARKER"):
            assert marker not in decision.text
        notes = server.ok("get", kind="DecisionRecord",
                          name="trunk-based", section="notes")
        assert notes.data["disclosure"]["section"] == {
            "id": "notes", "body": BODY}
        context = server.ok("get", kind="DecisionRecord",
                            name="trunk-based", section="context")
        assert "ALT-MARKER" not in context.text
        assert "NOTES-MARKER" not in context.text


@pytest.mark.req("PK-SKILL-002", "PK-SKILL-003", "PK-SKILL-014",
                 "PK-SEC-003", "content-kinds/J8")
def test_skill_files_are_served_as_labelled_content(cli, full):
    marker = full.parent / "skill-marker"
    script = f"#!/bin/sh\ntouch '{marker}'\n"
    with hm.serve(cli, full) as server:
        level_1 = server.ok("get", kind="Skill", name="triage-ticket",
                            level=1)
        assert level_1.data["disclosure"]["index"] == [
            {"path": "assets/logo.png", "script": False},
            {"path": "reference.md", "script": False},
            {"path": "scripts/mark.sh", "script": True},
            {"path": "tools/run", "script": True}]
        assert "REFERENCE-MARKER" not in level_1.text
        assert "touch" not in level_1.text
        expected = {
            "reference.md": (False, "utf-8",
                             "# Reference\n\nREFERENCE-MARKER details.\n"),
            "scripts/mark.sh": (True, "utf-8", script),
            "tools/run": (True, "utf-8", script),
            "assets/logo.png": (False, "base64",
                                base64.b64encode(LOGO).decode()),
        }
        for path, (is_script, encoding, content) in expected.items():
            call = server.ok("get", kind="Skill", name="triage-ticket",
                             section=path)
            assert call.data["disclosure"] == {"level": 2, "section": {
                "path": path, "script": is_script, "encoding": encoding,
                "content": content}}
        server.fail("get", "content-kinds.unknown-section", kind="Skill",
                    name="triage-ticket", section="SKILL.md")
        server.ok("get_context", task="ticket triage", level=1)
        server.read_resource("processkit://root/Skill/triage-ticket")
    assert not marker.exists()
