"""mcp-context-serving@v1 journey 1: get_context selection, match bases,
ordering, excluded items, normalization, and argument errors."""

from __future__ import annotations

import re

import helpers_mcp as hm
import helpers_part1 as h1
import helpers_part2 as h2
import pytest

STANDARDS = "context/standards"


@pytest.fixture
def gov(cli, git, repo):
    return hm.governed(cli, git, repo)


@pytest.fixture
def server(cli, gov):
    with hm.serve(cli, gov) as started:
        yield started


def source(name: str) -> str:
    return f"{STANDARDS}/{name}.json"


# --- journey 1 -------------------------------------------------------------

@pytest.mark.req("PK-MCP-020", "PK-MCP-033", "PK-MCP-044", "PK-MCP-058",
                 "PK-MCP-059", "PK-MCP-060", "PK-MCP-082", "PK-MCP-083",
                 "PK-MCP-084", "PK-MCP-087", "PK-MCP-092", "PK-PROD-006",
                 "PK-CONT-004", "PK-MODEL-062", "PK-SEC-002",
                 "PK-STORE-041", "mcp-context-serving/J1")
def test_journey_1_get_context(cli, git, gov, server):
    call = server.ok("get_context", task=hm.TASK, profiles=["service"])
    data = call.data
    assert call.is_error is False
    assert call.diagnostics == []
    assert [(e["ref"], hm.basis(e)) for e in data["items"]] == [
        (hm.ref("Standard", "always-on"),
         [("always-on", None), ("profile", "*")]),
        (hm.ref("Standard", "release-rules"), [("profile", "service")]),
        (hm.ref("Skill", "triage-ticket"),
         [("profile", "*"), ("trigger", "ticket triage")]),
        (hm.ref("ProcessSpecification", "ticket-handling"),
         [("trigger", "new ticket")]),
    ]
    for item in data["items"]:
        assert item["trust"] == "instruction"
        hm.check_entry(server, item, level=0)
        h1.assert_schema(item["status"], "ontology", "status.schema.json",
                         "/$defs/listStatus")
        assert item["status"]["validation"]["outcome"] == "valid"
        assert item["status"]["uncommitted"] is False
    assert data["level"] == 0
    assert data["profileFilter"] == ["service"]
    assert data["excluded"] == {"items": [{
        "ref": hm.ref("Standard", "doc-style"), "reason": "profile"}]}
    assert "issue-tracker" not in call.text
    assert call.doc["revision"] == {"commit": hm.head(git, gov),
                                    "uncommitted": False}
    assert re.match(hm.DIGEST, data["cacheKey"])
    assert re.match(hm.DIGEST, call.doc["generation"])
    assert call.doc["tool"] == "get_context"


@pytest.mark.req("PK-CLI-001", "PK-CLI-007", "PK-CLI-040", "PK-CLI-041",
                 "PK-MCP-059", "PK-MCP-085", "PK-PROD-005",
                 "mcp-context-serving/J1")
def test_journey_1_cli_get_context_equals_the_tool(cli, gov, server):
    call = server.ok("get_context", task=hm.TASK, profiles=["service"])
    result = cli("get", "context", "--task", hm.TASK, "--profile",
                 "service", "-o", "json", cwd=gov)
    env = hm.assert_equivalent(result, call, "get context")
    assert result.returncode == 0
    assert env["data"]["cacheKey"] == call.data["cacheKey"]


@pytest.mark.req("PK-PROD-008", "PK-PROD-014", "PK-MCP-021", "PK-MCP-061",
                 "PK-MODEL-062", "mcp-context-serving/J1")
def test_journey_1_load_more_detail_one_level_at_a_time(cli, gov, server):
    skill = server.ok("get", kind="Skill", name="triage-ticket",
                      level=1).data
    body = h2.skill_md("triage-ticket").split("---\n", 2)[2]
    assert skill["disclosure"]["level"] == 1
    assert skill["disclosure"]["body"] == body
    process = server.ok("get", kind="ProcessSpecification",
                        name="ticket-handling", level=2,
                        section="triaged").data
    assert process["disclosure"]["level"] == 2
    section = process["disclosure"]["section"]
    assert section["id"] == "triaged"
    assert section["guidance"] == "GUIDANCE-TRIAGED reproduce the problem."
    assert [(t["from"], t["to"]) for t in section["transitions"]] == [
        ("triaged", "done")]
    states = hm.jcs(process)
    assert '"id":"new"' not in states and '"id":"done"' not in states
    for served in (skill, process):
        h1.assert_schema(served["status"], "ontology",
                         "status.schema.json")
        assert served["status"]["validation"] == {
            "outcome": "valid", "diagnostics": []}


# --- selection and bases ---------------------------------------------------

@pytest.mark.req("PK-MCP-082", "PK-MCP-076", "PK-MCP-020", "PK-MCP-061")
def test_without_arguments_only_always_on_items_match(server):
    data = server.ok("get_context").data
    assert [(e["ref"]["name"], hm.basis(e)) for e in data["items"]] == [
        ("always-on", [("always-on", None)])]
    assert data["profileFilter"] is None
    assert data["level"] == 0
    assert data["excluded"] == {"items": []}


@pytest.mark.req("PK-MCP-082", "PK-MCP-083", "PK-MCP-084", "PK-MCP-087",
                 "PK-MCP-034")
def test_label_basis_and_trust_classes(server):
    data = server.ok("get_context", task="Support!").data
    assert [(e["ref"]["kind"], e["ref"]["name"], hm.basis(e), e["trust"])
            for e in data["items"]] == [
        ("Standard", "always-on", [("always-on", None)], "instruction"),
        ("ProcessSpecification", "ticket-handling",
         [("label", "area=support")], "instruction"),
        ("MCPServer", "issue-tracker", [("label", "area=support")],
         "reference"),
    ]
    for item in data["items"]:
        hm.check_entry(server, item)


@pytest.mark.req("PK-MCP-082", "PK-MCP-083", "PK-MCP-084")
def test_path_basis_names_the_source_path(server):
    data = server.ok("get_context", paths=[STANDARDS]).data
    assert [(e["ref"]["name"], hm.basis(e)) for e in data["items"]] == [
        ("always-on", [("always-on", None),
                       ("path", source("always-on"))]),
        ("doc-style", [("path", source("doc-style"))]),
        ("release-rules", [("path", source("release-rules"))]),
    ]
    exact = server.ok("get_context", paths=[source("doc-style")]).data
    assert hm.names(exact["items"]) == ["always-on", "doc-style"]
    assert hm.basis(hm.entry(exact, "always-on")) == [("always-on", None)]
    # A path matches whole segments only.
    partial = server.ok("get_context", paths=["context/stand"]).data
    assert hm.names(partial["items"]) == ["always-on"]
    skill = server.ok("get_context", paths=["context/skills"]).data
    assert hm.basis(hm.entry(skill, "triage-ticket")) == [
        ("path", "context/skills/triage-ticket/skill.json")]


@pytest.mark.req("PK-MCP-083", "PK-MCP-084", "PK-MCP-031")
def test_entries_are_ordered_by_tier_kind_namespace_name(server):
    data = server.ok(
        "get_context",
        task="release checklist for a new ticket triage by support",
        profiles=["documentation"], paths=["context/mcp-servers"]).data
    got = [(e["ref"]["kind"], e["ref"]["name"], hm.basis(e))
           for e in data["items"]]
    assert got == [
        ("Standard", "always-on", [("always-on", None), ("profile", "*")]),
        ("Standard", "doc-style",
         [("profile", "documentation"), ("trigger", "ticket")]),
        ("Skill", "triage-ticket",
         [("profile", "*"), ("trigger", "ticket triage")]),
        ("MCPServer", "issue-tracker",
         [("path", "context/mcp-servers/issue-tracker.json"),
          ("label", "area=support")]),
        ("ProcessSpecification", "ticket-handling",
         [("label", "area=support"), ("trigger", "new ticket")]),
    ]
    assert data["excluded"]["items"] == [{
        "ref": hm.ref("Standard", "release-rules"), "reason": "profile"}]
    for item in data["items"]:
        tiers = [hm.TIERS.index(b["type"]) for b in item["basis"]]
        assert tiers == sorted(tiers)


@pytest.mark.req("PK-MCP-082", "PK-MCP-084", "PK-MCP-076")
def test_one_profile_basis_per_matching_profile(cli, git, gov):
    both = hm.standard("both-profiles",
                       profiles=["service", "documentation"],
                       triggers=["never matching words"],
                       labels={"area": "misc"})
    h2.write_item(gov, both)
    git.commit_all(gov, "both")
    with hm.serve(cli, gov) as server:
        data = server.ok("get_context",
                         profiles=["service", "documentation"]).data
        assert data["profileFilter"] == ["documentation", "service"]
        assert hm.basis(hm.entry(data, "both-profiles")) == [
            ("profile", "documentation"), ("profile", "service")]
        assert data["excluded"]["items"] == []
        one = server.ok("get_context", profiles=["service"]).data
        assert hm.basis(hm.entry(one, "both-profiles")) == [
            ("profile", "service")]


@pytest.mark.req("PK-MCP-082", "PK-MCP-034", "PK-MCP-078")
def test_words_use_casefold_and_split_on_punctuation(cli, git, gov):
    street = hm.standard("street-review", profiles=["*"],
                         triggers=["straße review"],
                         labels={"area": "misc"})
    h2.write_item(gov, street)
    git.commit_all(gov, "street")
    with hm.serve(cli, gov) as server:
        data = server.ok("get_context", task="STRASSE-Review, now").data
        assert hm.basis(hm.entry(data, "street-review")) == [
            ("trigger", "straße review")]
        data = server.ok("get_context",
                         task="RELEASE/checklist (final)").data
        assert hm.basis(hm.entry(data, "release-rules")) == [
            ("trigger", "release checklist")]
        # Every word of a trigger must occur; substrings do not count.
        data = server.ok("get_context", task="releases checklists").data
        assert hm.names(data["items"]) == ["always-on"]
        data = server.ok("get_context", task="release").data
        assert hm.names(data["items"]) == ["always-on"]


@pytest.mark.req("PK-MCP-082", "PK-MCP-061")
def test_kinds_restrict_the_selection(server):
    data = server.ok("get_context", task=hm.TASK, profiles=["service"],
                     kinds=["Skill", "ProcessSpecification"]).data
    assert [e["ref"]["kind"] for e in data["items"]] == [
        "Skill", "ProcessSpecification"]
    assert data["excluded"]["items"] == []
    for kind in hm.KIND_TOKENS:
        only = server.ok("get_context", task=hm.TASK, kinds=[kind]).data
        assert {e["ref"]["kind"] for e in only["items"]} <= {kind}


@pytest.mark.req("PK-MCP-061", "PK-MCP-060", "PK-MCP-020", "PK-CONT-013")
def test_level_1_entries_carry_the_level_1_item(server):
    data = server.ok("get_context", task=hm.TASK, profiles=["service"],
                     level=1).data
    assert data["level"] == 1
    assert hm.names(data["items"]) == [
        "always-on", "release-rules", "triage-ticket", "ticket-handling"]
    for item in data["items"]:
        hm.check_entry(server, item, level=1)
    rules = hm.entry(data, "release-rules")["item"]
    assert rules["spec"]["rules"][0]["text"].startswith("RELEASE-RULE")
    assert rules["disclosure"]["index"] == [
        {"id": "tagging", "title": "Tagging"},
        {"id": "signing", "title": "Signing"}]
    text = hm.jcs(data)
    assert "SECTION-BODY" not in text and "GUIDANCE-TRIAGED" not in text
    level_0 = server.ok("get_context", task=hm.TASK,
                        profiles=["service"]).data
    assert "RELEASE-RULE" not in hm.jcs(level_0)


# --- normalization (PK-MCP-078) --------------------------------------------

EQUAL_ARGUMENTS = [
    ({"task": hm.TASK, "profiles": ["service"]},
     {"task": "  Ticket NEW a triage!", "profiles": ["service", "service"],
      "level": 0, "excluded": False}),
    ({"task": hm.TASK}, {"task": "ticket, new; a TRIAGE (triage)",
                         "profiles": [], "kinds": [], "paths": []}),
    ({}, {"task": "", "level": 0}),
    ({}, {"task": " ... !!! "}),
    ({"profiles": ["documentation", "service"]},
     {"profiles": ["service", "documentation", "service"]}),
    ({"kinds": ["Standard", "Skill"]},
     {"kinds": ["Skill", "Standard", "Skill"]}),
    ({"kinds": list(hm.KIND_TOKENS)}, {"kinds": hm.KIND_TOKENS[::-1]}),
    ({"paths": ["context/standards", "context/skills"]},
     {"paths": ["./context/skills/", "context//standards",
                "context/./standards/", "context/skills"]}),
]


@pytest.mark.req("PK-MCP-078", "PK-MCP-031", "PK-MCP-030", "PK-PROD-007",
                 "mcp-context-serving/J2")
@pytest.mark.parametrize("first,second", EQUAL_ARGUMENTS)
def test_equal_normalized_arguments_are_equal_inputs(
        server, first, second):
    one = server.ok("get_context", **first)
    two = server.ok("get_context", **second)
    assert one.data["cacheKey"] == two.data["cacheKey"]
    assert one.text.encode("utf-8") == two.text.encode("utf-8")
    assert one.raw == two.raw


@pytest.mark.req("PK-MCP-078", "PK-MCP-032", "PK-MCP-079")
def test_different_normalized_arguments_have_different_cache_keys(server):
    variants = [
        {}, {"task": hm.TASK}, {"task": "triage a ticket"},
        {"task": hm.TASK, "profiles": ["service"]},
        {"task": hm.TASK, "profiles": ["documentation"]},
        {"task": hm.TASK, "level": 1}, {"task": hm.TASK, "excluded": True},
        {"task": hm.TASK, "kinds": ["Standard"]},
        {"task": hm.TASK, "paths": ["context"]},
    ]
    keys = [server.ok("get_context", **v).data["cacheKey"]
            for v in variants]
    assert len(set(keys)) == len(keys)
    listed = server.ok("list", kind="Standard").data["cacheKey"]
    assert listed not in keys


# --- argument errors -------------------------------------------------------

INVALID = [
    {"kinds": ["Role"]},
    {"kinds": ["standard"]},
    {"level": 2},
    {"level": "1"},
    {"paths": ["../outside"]},
    {"paths": ["context/../../outside"]},
    {"paths": ["/etc"]},
    {"paths": ["context\\standards"]},
    {"paths": ["."]},
    {"paths": ["./"]},
    {"paths": [""]},
    {"paths": ["context/\u0000"]},
    {"profiles": "service"},
    {"task": 7},
    {"task": "x" * 4097},
    {"excluded": "yes"},
    {"unknown": 1},
    {"task": hm.TASK, "limit": 5},
]


@pytest.mark.req("PK-MCP-082", "PK-MCP-061", "PK-MCP-078", "PK-MCP-085",
                 "PK-MCP-048", "PK-MCP-058", "mcp-context-serving/J3")
@pytest.mark.parametrize("arguments", INVALID,
                         ids=[str(n) for n in range(len(INVALID))])
def test_invalid_get_context_arguments(server, arguments):
    found = server.fail("get_context", hm.INVALID_ARGUMENT, **arguments)
    assert found["category"] == "usage"
    assert found["scope"] == "invocation"
    assert found["nextAction"] == "fix-invocation"
    assert "argument" in found["evidence"]
    # The server keeps serving.
    assert hm.names(server.ok("get_context").data["items"]) == [
        "always-on"]


@pytest.mark.req("PK-MCP-075", "PK-MCP-090", "PK-MCP-085")
def test_unknown_profile_argument_fails(cli, gov, server):
    found = server.fail("get_context", hm.UNKNOWN_PROFILE,
                        task=hm.TASK, profiles=["service", "marketing"])
    assert found["category"] == "usage"
    assert found["scope"] == "invocation"
    assert found["nextAction"] == "fix-invocation"
    assert "profile" in found["evidence"]
    # A name that fails the profile pattern is not a known profile.
    found = server.fail("get_context", hm.UNKNOWN_PROFILE,
                        profiles=["Service"])
    assert "profile" in found["evidence"]
    result = cli("get", "context", "--task", hm.TASK, "--profile",
                 "service", "--profile", "marketing", "-o", "json",
                 cwd=gov)
    call = server.tool("get_context", task=hm.TASK,
                       profiles=["service", "marketing"])
    hm.assert_equivalent(result, call, "get context")
    assert result.returncode == 2


@pytest.mark.req("PK-MCP-090", "PK-MCP-075", "PK-CONT-021")
def test_profiles_are_read_from_processkit_toml(cli, git, gov):
    with hm.serve(cli, gov) as server:
        server.fail("get_context", hm.UNKNOWN_PROFILE,
                    profiles=["library"])
        toml = gov / "processkit.toml"
        toml.write_text(toml.read_text(encoding="utf-8").replace(
            '"documentation"]', '"documentation", "library"]'),
            encoding="utf-8")
        assert '"library"' in toml.read_text(encoding="utf-8")
        git.commit_all(gov, "declare library")
        data = server.ok("get_context", profiles=["library"]).data
        assert data["profileFilter"] == ["library"]
        assert hm.names(data["items"]) == ["always-on", "triage-ticket"]
        assert hm.basis(hm.entry(data, "triage-ticket")) == [
            ("profile", "*")]


# --- excluded items --------------------------------------------------------

@pytest.mark.req("PK-MCP-044", "PK-MCP-073", "PK-MCP-082",
                 "PK-CONT-004", "content-kinds/J6")
def test_excluded_reports_only_items_with_another_basis(server):
    # doc-style matches the task by its trigger and fails the filter.
    data = server.ok("get_context", task="ticket",
                     profiles=["service"]).data
    assert data["excluded"] == {"items": [{
        "ref": hm.ref("Standard", "doc-style"), "reason": "profile"}]}
    assert "doc-style" not in hm.names(data["items"])
    # Without another basis it is not selected and not reported.
    data = server.ok("get_context", task="unrelated words",
                     profiles=["service"]).data
    assert data["excluded"] == {"items": []}
    assert "doc-style" not in hm.jcs(data)
    # With its own profile it is returned with the basis.
    data = server.ok("get_context", task="ticket",
                     profiles=["documentation"]).data
    assert hm.basis(hm.entry(data, "doc-style")) == [
        ("profile", "documentation"), ("trigger", "ticket")]
    assert "pinned" not in data["excluded"]
    # Without a profile filter nothing is left out.
    data = server.ok("get_context", task="ticket").data
    assert hm.basis(hm.entry(data, "doc-style")) == [("trigger", "ticket")]
    assert data["excluded"] == {"items": []}


@pytest.mark.req("PK-MCP-044", "PK-MCP-083")
def test_excluded_items_are_ordered_like_entries(cli, git, gov):
    extra = [
        hm.standard("zzz-docs", profiles=["documentation"],
                    triggers=["ticket"], labels={"area": "docs"}),
        hm.triage_ticket("docs-skill",
                         applicability={"profiles": ["documentation"]},
                         triggers=["ticket"]),
        hm.standard("support-docs", profiles=["documentation"],
                    triggers=["never matching words"],
                    labels={"area": "ticket"}),
    ]
    hm.write_items(gov, extra)
    git.commit_all(gov, "more documentation items")
    with hm.serve(cli, gov) as server:
        data = server.ok("get_context", task="ticket",
                         profiles=["service"]).data
        # Tier label before tier trigger; then kind, then name.
        assert data["excluded"]["items"] == [
            {"ref": hm.ref("Standard", "support-docs"),
             "reason": "profile"},
            {"ref": hm.ref("Standard", "doc-style"), "reason": "profile"},
            {"ref": hm.ref("Standard", "zzz-docs"), "reason": "profile"},
            {"ref": hm.ref("Skill", "docs-skill"), "reason": "profile"},
        ]


@pytest.mark.req("PK-CONT-004", "PK-CLI-007", "PK-MCP-020",
                 "content-kinds/J6")
def test_content_kinds_journey_6_applicability(cli, git, repo):
    h2.catalog_repo(cli, git, repo)
    h2.write_item(repo, h2.git_branching(alwaysOn=True))
    h2.write_item(repo, hm.standard(
        "api-style", profiles=["service"],
        triggers=["designing an interface"], labels={"area": "api"}))
    git.commit_all(repo, "journey 6")
    with hm.serve(cli, repo) as server:
        for_cli = server.ok("get_context", profiles=["cli"])
        assert "api-style" not in hm.names(for_cli.data["items"])
        assert "git-branching" in hm.names(for_cli.data["items"])
        service = server.ok("get_context", profiles=["service"]).data
        assert hm.basis(hm.entry(service, "api-style")) == [
            ("profile", "service")]
        result = cli("get", "context", "--profile", "cli", "-o", "json",
                     cwd=repo)
        hm.assert_equivalent(result, for_cli, "get context")
