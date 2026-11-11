"""CLI and MCP equivalence: cli@v1 journeys 5 and 13, and the MCP steps
of ontology@v1 journeys 1, 4, and 5."""

from __future__ import annotations

import helpers_mcp as hm
import helpers_part1 as h1
import helpers_part2 as h2
import pytest


@pytest.fixture
def rules(cli, git, repo):
    """cli journey 5: journey 2 state, a second standard, and a skill."""
    h2.rule_repo(cli, git, repo, profiles=("p1", "p2"))
    h2.write_item(repo, hm.standard(
        "second-rule", profiles=["p1"], triggers=["review a change"],
        labels={"area": "review"}))
    h2.write_item(repo, hm.standard(
        "third-rule", profiles=["p2"], triggers=["change"],
        labels={"area": "review"}))
    h2.write_item(repo, hm.triage_ticket(
        "review-skill", triggers=["review"],
        applicability={"profiles": ["p1"]}))
    (repo / "src").mkdir()
    (repo / "src" / "main.txt").write_text("code\n", encoding="utf-8")
    git.commit_all(repo, "journey 5")
    return repo


@pytest.fixture
def server(cli, rules):
    with hm.serve(cli, rules) as started:
        yield started


# --- cli journey 5 ---------------------------------------------------------

@pytest.mark.req("PK-CLI-001", "PK-CLI-007", "PK-CLI-040", "PK-CLI-041",
                 "PK-PROD-005", "PK-MCP-059", "cli/J5")
def test_get_context_is_byte_identical_to_the_tool(cli, rules, server):
    result = cli("get", "context", "--task", "review a change",
                 "--profile", "p1", "--path", "src", "-o", "json",
                 cwd=rules)
    call = server.ok("get_context", task="review a change",
                     profiles=["p1"], paths=["src"])
    env = hm.assert_equivalent(result, call, "get context")
    assert result.returncode == 0
    assert hm.jcs(env["data"]).encode("utf-8") == hm.jcs(
        call.data).encode("utf-8")
    assert hm.names(call.data["items"]) == [
        "example-rule", "second-rule", "review-skill"]
    assert call.data["excluded"]["items"] == [
        {"ref": hm.ref("Standard", "third-rule"), "reason": "profile"}]
    h1.assert_schema(env["data"], hm.SLUG, "context-result.schema.json")


CONTEXT_OPTIONS = [
    ((), {}),
    (("--task", "review a change"), {"task": "review a change"}),
    (("--profile", "p2", "--profile", "p1"), {"profiles": ["p2", "p1"]}),
    (("--path", "context/standards", "--path", "src"),
     {"paths": ["context/standards", "src"]}),
    (("--kind", "Skill", "--kind", "Standard"),
     {"kinds": ["Skill", "Standard"]}),
    (("--level", "1", "--task", "review"), {"level": 1, "task": "review"}),
    (("--level", "0"), {"level": 0}),
    (("--excluded", "--task", "change", "--profile", "p1"),
     {"excluded": True, "task": "change", "profiles": ["p1"]}),
    (("--level", "2"), {"level": 2}),
    (("--kind", "Role"), {"kinds": ["Role"]}),
    (("--profile", "nope"), {"profiles": ["nope"]}),
    (("--path", "../x"), {"paths": ["../x"]}),
]


@pytest.mark.req("PK-CLI-001", "PK-CLI-007", "PK-CLI-040", "PK-CLI-041",
                 "PK-MCP-059", "PK-MCP-085", "cli/J5")
@pytest.mark.parametrize("options,arguments", CONTEXT_OPTIONS,
                         ids=[str(n) for n in range(len(CONTEXT_OPTIONS))])
def test_get_context_options_map_to_tool_arguments(
        cli, rules, server, options, arguments):
    result = cli("get", "context", *options, "-o", "json", cwd=rules)
    call = server.tool("get_context", **arguments)
    hm.assert_equivalent(result, call, "get context")


@pytest.mark.req("PK-CLI-001", "PK-CLI-040", "PK-CLI-051", "PK-MCP-059",
                 "PK-MCP-021", "PK-MCP-065", "cli/J5")
def test_read_commands_equal_their_tools(cli, rules, server):
    def run(*args: str):
        return cli(*args, "-o", "json", cwd=rules)

    hm.assert_equivalent(
        run("get", "standard", "example-rule", "--level", "1"),
        server.ok("get", kind="Standard", name="example-rule",
                  namespace="root", level=1), "get item")
    first = server.ok("list", kind="Standard", namespace="root", limit=1)
    env = hm.assert_equivalent(
        run("get", "standards", "--limit", "1"), first, "get")
    cursor = env["data"]["nextCursor"]
    assert cursor is not None
    hm.assert_equivalent(
        run("get", "standards", "--limit", "1", "--cursor", cursor),
        server.ok("list", kind="Standard", namespace="root", limit=1,
                  cursor=cursor), "get")
    hm.assert_equivalent(
        run("get", "standards", "-l", "area=review"),
        server.ok("list", kind="Standard", namespace="root",
                  selector="area=review"), "get")
    hm.assert_equivalent(
        run("get", "standards", "--excluded"),
        server.ok("list", kind="Standard", namespace="root",
                  excluded=True), "get")
    hm.assert_equivalent(
        run("describe", "standard", "example-rule"),
        server.ok("explain", kind="Standard", name="example-rule",
                  namespace="root"), "describe")
    hm.assert_equivalent(
        run("get", "skill", "review-skill", "--section", "nope"),
        server.tool("get", kind="Skill", name="review-skill",
                    namespace="root", section="nope"), "get item")
    hm.assert_equivalent(
        run("describe", "standard", "missing-rule"),
        server.tool("explain", kind="Standard", name="missing-rule",
                    namespace="root"), "describe")


# --- ontology journey 1, steps 4 and 5 -------------------------------------

@pytest.mark.req("PK-MODEL-057", "PK-PROD-003", "PK-PROD-004",
                 "PK-CLI-001", "PK-CLI-040", "PK-MCP-059", "ontology/J1",
                 "cli/J5")
def test_ontology_tool_returns_the_registry(cli, rules, server):
    registry = server.ok("ontology")
    h1.assert_schema(registry.data, "ontology",
                     "ontology-registry.schema.json")
    assert registry.data["ontologyVersion"] == "1.0.0"
    assert len(registry.data["concepts"]) == 90
    hm.assert_equivalent(
        cli("api-resources", "-o", "json", cwd=rules), registry,
        "api-resources")
    for cli_name, concept in (("Container", "Container"),
                              ("WorkItem", "WorkItem"),
                              ("policy", "Policy"),
                              ("std", "Standard")):
        call = server.ok("ontology", concept=concept)
        assert call.data["name"] == concept
        assert call.data in registry.data["concepts"]
        hm.assert_equivalent(
            cli("explain", cli_name, "-o", "json", cwd=rules), call,
            "explain")
    container = server.ok("ontology", concept="Container").data
    assert container["side"] == "definition"


@pytest.mark.req("PK-MODEL-057", "PK-MCP-085", "PK-CLI-001",
                 "ontology/J1")
def test_unknown_concept_fails_in_cli_and_mcp(cli, rules, server):
    found = server.fail("ontology", "ontology.unknown-concept",
                        concept="NoSuchConcept")
    assert found["severity"] == "error"
    call = server.tool("ontology", concept="NoSuchConcept")
    result = cli("explain", "NoSuchConcept", "-o", "json", cwd=rules)
    hm.assert_equivalent(result, call, "explain")
    assert result.returncode != 0
    server.fail("ontology", hm.INVALID_ARGUMENT, concept="")
    server.fail("ontology", hm.INVALID_ARGUMENT, concept=7)
    server.fail("ontology", hm.INVALID_ARGUMENT, kind="Standard")


# --- ontology journey 4 and cli journey 13: namespaces ---------------------

@pytest.fixture
def spaces(cli, git, repo):
    """ontology journey 4 step 1."""
    h1.governing(cli, git, repo)
    for doc in (h1.container("company"),
                h1.container("engineering", parent="company",
                             discriminator="Team"),
                h1.container("payments", parent="engineering",
                             discriminator="Project"),
                h1.standard("git-branching"),
                h1.standard("api-style", namespace="engineering")):
        h1.write_item(repo, doc)
    git.commit_all(repo, "containers")
    return repo


@pytest.mark.req("PK-MODEL-011", "PK-MODEL-046", "PK-CLI-051",
                 "PK-CLI-040", "PK-CLI-001", "PK-MCP-021", "PK-MCP-083",
                 "PK-MCP-067", "PK-MCP-060", "ontology/J4", "cli/J13")
def test_namespaces_in_list_get_and_resources(cli, spaces):
    with hm.serve(cli, spaces) as server:
        scoped = server.ok("list", kind="Standard",
                           namespace="engineering")
        assert [e["ref"] for e in scoped.data["items"]] == [
            hm.ref("Standard", "api-style", "engineering")]
        hm.assert_equivalent(
            cli("get", "Standard", "-n", "engineering", "-o", "json",
                cwd=spaces), scoped, "get")
        everything = server.ok("list", kind="Standard")
        assert [e["ref"] for e in everything.data["items"]] == [
            hm.ref("Standard", "api-style", "engineering"),
            hm.ref("Standard", "git-branching", "root")]
        hm.assert_equivalent(
            cli("get", "standards", "-A", "-o", "json", cwd=spaces),
            everything, "get")
        rooted = server.ok("list", kind="Standard", namespace="root")
        assert hm.names(rooted.data["items"]) == ["git-branching"]
        hm.assert_equivalent(
            cli("get", "Standard", "-o", "json", cwd=spaces), rooted,
            "get")
        for item in everything.data["items"]:
            hm.check_entry(server, item)
        api = hm.entry(everything.data, "api-style")
        assert api["uri"] == "processkit://engineering/Standard/api-style"
        content = server.read_resource(api["uri"])
        single = server.ok("get", kind="Standard", name="api-style",
                           namespace="engineering", level=1)
        assert content["text"] == hm.jcs(single.data)
        hm.assert_equivalent(
            cli("get", "Standard", "api-style", "-n", "engineering",
                "-o", "json", cwd=spaces), single, "get item")
        uris = [r["uri"] for r in server.resources()]
        standards = [u for u in uris if "/Standard/" in u]
        assert standards == [
            "processkit://engineering/Standard/api-style",
            "processkit://root/Standard/git-branching"]
        # Without a namespace, get reads the root Container.
        missing = server.tool("get", kind="Standard", name="api-style")
        assert missing.codes == [hm.NOT_FOUND]
        hm.assert_equivalent(
            cli("get", "Standard", "api-style", "-o", "json", cwd=spaces),
            missing, "get item")
        containers = server.ok("list", kind="Container").data
        assert {"company", "engineering", "payments"} <= set(
            hm.names(containers["items"]))
        assert all(e["trust"] == "reference"
                   for e in containers["items"])


@pytest.mark.req("PK-MODEL-047", "PK-MODEL-061", "PK-CONT-011",
                 "ontology/J4")
def test_item_in_an_unknown_namespace_is_not_listed(cli, git, spaces):
    h1.write_item(spaces, h1.standard("api-style", namespace="nowhere"))
    git.commit_all(spaces, "unknown namespace")
    with hm.serve(cli, spaces) as server:
        listed = server.tool("list", kind="Standard")
        assert hm.names(listed.data["items"]) == ["git-branching"]
        result = cli("get", "Standard", "-A", "-o", "json", cwd=spaces)
        hm.assert_equivalent(result, listed, "get")


# --- ontology journey 5: label selectors -----------------------------------

@pytest.fixture
def labelled(cli, git, repo):
    h1.governing(cli, git, repo)
    for doc in (
            h1.standard("a", labels={"area": "delivery",
                                     "sensitivity": "internal"},
                        annotations={"example.com/review-cycle":
                                     "yearly"}),
            h1.standard("b", labels={"area": "security",
                                     "sensitivity": "confidential"}),
            h1.standard("c", labels={"area": "delivery"})):
        h1.write_item(repo, doc)
    git.commit_all(repo, "labelled standards")
    return repo


SELECTORS = [
    ("area=delivery", ["a", "c"]),
    ("area!=delivery", ["b"]),
    ("sensitivity in (internal,confidential)", ["a", "b"]),
    ("sensitivity notin (confidential)", ["a", "c"]),
    ("sensitivity", ["a", "b"]),
    ("!sensitivity", ["c"]),
    ("area=delivery,sensitivity", ["a"]),
    ("example.com/review-cycle=yearly", []),
    ("area=delivery,sensitivity in (internal", 38),
    ("area==delivery", 5),
    ("", ["a", "b", "c"]),
    ("   ", ["a", "b", "c"]),
    (" area = delivery , sensitivity  in ( internal , confidential ) ",
     ["a"]),
    ('area="delivery"', 5),
    ("sensitivity in ()", 16),
    ("! sensitivity", ["c"]),
]


@pytest.mark.req("PK-MODEL-012", "PK-MODEL-044", "PK-MODEL-045",
                 "PK-MODEL-067", "PK-MODEL-068", "PK-MODEL-069",
                 "PK-MCP-021", "PK-CLI-001", "ontology/J5")
@pytest.mark.parametrize("selector,expected", SELECTORS,
                         ids=[str(n + 1) for n in range(len(SELECTORS))])
def test_selectors_match_the_cli(cli, labelled, selector, expected):
    with hm.serve(cli, labelled) as server:
        call = server.tool("list", kind="Standard", selector=selector)
        result = cli("get", "Standard", "-A", "-l", selector, "-o", "json",
                     cwd=labelled)
        hm.assert_equivalent(result, call, "get")
        if isinstance(expected, list):
            assert call.is_error is False
            assert hm.names(call.data["items"]) == expected
            assert call.data["nextCursor"] is None
        else:
            assert call.is_error is True
            found = call.diag("ontology.invalid-selector")
            assert h1.selector_offset(found) == expected
            assert call.data is None
            cli_found = [d for d in hm.cli_env(result)["diagnostics"]
                         if d["code"] == "ontology.invalid-selector"][0]
            assert h1.selector_offset(cli_found) == expected
