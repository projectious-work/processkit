"""mcp-context-serving@v1 journeys 1, 5, and 8 (briefing): the level-0
connection briefing, its budget, its forms, and its stability."""

from __future__ import annotations

import helpers_mcp as hm
import helpers_part2 as h2
import pytest


@pytest.fixture
def gov(cli, git, repo):
    return hm.governed(cli, git, repo)


def bulk_skills(count: int = 200) -> list[dict]:
    """Synthetic skills, each with one label."""
    docs = []
    for number in range(count):
        doc = hm.triage_ticket(
            f"bulk-skill-{number:03d}",
            title=f"Bulk skill {number:03d}",
            summary=("Synthetic bulk skill that pads the level-0 index "
                     f"of the briefing, number {number:03d}."),
            triggers=[f"bulk situation {number:03d}"])
        doc["metadata"]["labels"] = {"tier": f"bulk-{number % 4}"}
        docs.append(doc)
    return docs


# --- full form -------------------------------------------------------------

@pytest.mark.req("PK-MCP-010", "PK-MCP-070", "PK-PROD-008", "PK-PROD-014",
                 "PK-STD-005", "PK-MCP-052", "PK-SEC-002",
                 "mcp-context-serving/J1")
def test_full_briefing_of_the_governed_project(cli, git, gov):
    text = hm.briefing(cli, gov)
    hm.check_briefing_text(text)
    items = hm.governed_items()
    assert hm.lines(text) == hm.full_lines(
        hm.head(git, gov), [hm.always_on()], items)
    # Order: rules, then the index, then the get_context instruction.
    rules = text.index("## Always-on rules")
    index = text.index("## Index")
    start = text.index("## Start of a task")
    assert rules < text.index(hm.RULE_1) < text.index(hm.RULE_2) < index
    assert index < start < text.index("Call get_context")
    assert "Pinned profiles" not in text
    assert len(text.encode("utf-8")) <= 16384
    # Level 0 only: no rule of a standard that is not always-on, no
    # section body, no state guidance.
    for marker in ("RELEASE-RULE", "SECTION-BODY", "GUIDANCE-TRIAGED",
                   "RULE-TEXT-doc-style"):
        assert marker not in text


@pytest.mark.req("PK-MCP-012", "PK-MCP-030",
                 "mcp-context-serving/J5")
def test_briefing_is_byte_identical_across_connections(cli, gov):
    first = hm.briefing(cli, gov)
    with hm.serve(cli, gov) as server:
        server.ok("get_context", task=hm.TASK)
        server.ok("list", kind="Skill")
        second = server.instructions
    third = hm.briefing(cli, gov, version=hm.PROTOCOLS[0])
    assert first.encode("utf-8") == second.encode("utf-8")
    assert first.encode("utf-8") == third.encode("utf-8")


@pytest.mark.req("PK-MCP-010", "PK-MCP-070", "PK-STD-005")
def test_briefing_without_content_uses_none_lines(cli, git, repo):
    h2.init_repo(cli, git, repo)
    text = hm.briefing(cli, repo)
    hm.check_briefing_text(text)
    assert hm.lines(text) == hm.full_lines(hm.head(git, repo), [], [])
    assert hm.lines(text).count("(none)") == 2


@pytest.mark.req("PK-MCP-010", "PK-MCP-070", "PK-STORE-041")
def test_briefing_revision_line_marks_uncommitted_content(cli, git, gov):
    path = gov / h2.rel_path(hm.release_rules())
    path.write_text(h2.canonical(hm.release_rules(version="1.2.1")),
                    encoding="utf-8")
    text = hm.briefing(cli, gov)
    assert hm.lines(text)[1] == (
        f"Revision: {hm.head(git, gov)} (uncommitted)")


@pytest.mark.req("PK-MCP-010", "PK-MCP-070", "PK-STORE-041")
def test_briefing_revision_is_none_before_the_first_commit(
        cli, git, tmp_path):
    fresh = tmp_path / "fresh"
    fresh.mkdir()
    git("init", "-q", "-b", "main", cwd=fresh)
    result = cli("init", "--governing", "--yes", cwd=fresh)
    assert result.returncode == 0, result.stderr
    text = hm.briefing(cli, fresh)
    assert hm.lines(text)[1] == "Revision: none (uncommitted)"


@pytest.mark.req("PK-STD-005", "PK-MCP-010", "PK-CONT-004",
                 "content-kinds/J6")
def test_always_on_standard_contributes_its_rules(cli, git, repo):
    """content-kinds journey 6, steps 1 and 2."""
    h2.catalog_repo(cli, git, repo)
    before = hm.briefing(cli, repo)
    assert "RULE-MARKER-1" not in before
    doc = h2.git_branching(alwaysOn=True)
    h2.write_item(repo, doc)
    api = hm.standard("api-style", profiles=["service"],
                      triggers=["designing an interface"],
                      labels={"area": "api"})
    h2.write_item(repo, api)
    git.commit_all(repo, "always-on")
    text = hm.briefing(cli, repo)
    got = hm.lines(text)
    title = doc["spec"]["title"]
    version = doc["spec"]["version"]
    start = got.index("## Always-on rules")
    assert got[start + 1:start + 4] == [
        f"### {title} (Standard/root/git-branching {version})",
        "- GB-001 MUST: RULE-MARKER-1 branch from main.",
        "- GB-002 SHOULD: RULE-MARKER-2 keep branches short-lived.",
    ]
    assert got[start + 4] == "## Index"
    # The other standard is indexed, and its rule stays out.
    assert hm.index_line(api) in got
    assert "RULE-TEXT-api-style" not in text
    assert "SECTION-MARKER" not in text


@pytest.mark.req("PK-MCP-010", "PK-MCP-070")
def test_always_on_standards_are_ordered_by_name(cli, git, gov):
    second = hm.standard(
        "aaa-first", profiles=["*"], triggers=["never matching words"],
        labels={"area": "governance"}, alwaysOn=True)
    h2.write_item(gov, second)
    git.commit_all(gov, "second always-on")
    text = hm.briefing(cli, gov)
    assert hm.lines(text) == hm.full_lines(
        hm.head(git, gov), [hm.always_on(), second],
        hm.governed_items() + [second])
    assert text.index("RULE-TEXT-aaa-first") < text.index(hm.RULE_1)


# --- budget: summarized and fallback forms (journey 5) --------------------

@pytest.mark.req("PK-MCP-011", "PK-MCP-012", "PK-MCP-069", "PK-MCP-070",
                 "PK-MCP-010", "mcp-context-serving/J5")
def test_index_over_budget_is_summarized_and_stable(cli, git, gov):
    bulk = bulk_skills()
    hm.write_items(gov, bulk)
    hm.set_budget(gov, 8192)
    git.commit_all(gov, "bulk")
    items = hm.governed_items() + bulk
    revision = hm.head(git, gov)
    full = "\n".join(hm.full_lines(revision, [hm.always_on()], items))
    assert len(full.encode("utf-8")) > 8192, "fixture: full form too small"
    texts = [hm.briefing(cli, gov) for _ in range(3)]
    assert texts[0] == texts[1] == texts[2]
    text = texts[0]
    hm.check_briefing_text(text)
    assert len(text.encode("utf-8")) <= 8192
    expected = hm.summarized_lines(revision, [hm.always_on()], items)
    assert hm.lines(text) == expected
    assert "- Skill: 201 items" in expected
    assert "  - tier=bulk-0: 50" in expected
    assert hm.RULE_1 in text and "Call get_context" in text
    assert "bulk-skill-000" not in text

    # Step 2: a budget above the full form size gives the full form.
    hm.set_budget(gov, 1048576)
    git.commit_all(gov, "budget")
    text = hm.briefing(cli, gov)
    hm.check_briefing_text(text)
    assert hm.lines(text) == hm.full_lines(
        hm.head(git, gov), [hm.always_on()], items)


@pytest.mark.req("PK-MCP-011", "PK-MCP-069")
def test_default_budget_is_16384_bytes(cli, git, gov):
    bulk = bulk_skills()
    hm.write_items(gov, bulk)
    git.commit_all(gov, "bulk")
    items = hm.governed_items() + bulk
    full = "\n".join(hm.full_lines(
        hm.head(git, gov), [hm.always_on()], items))
    assert len(full.encode("utf-8")) > 16384, "fixture: full form too small"
    text = hm.briefing(cli, gov)
    assert len(text.encode("utf-8")) <= 16384
    assert hm.lines(text) == hm.summarized_lines(
        hm.head(git, gov), [hm.always_on()], items)


@pytest.mark.req("PK-MCP-070", "PK-MCP-011", "PK-MCP-069",
                 "mcp-context-serving/J5")
def test_rules_over_budget_give_the_fallback_form(cli, git, gov):
    rules = [{"id": f"AO-{n:03d}", "level": "MUST",
              "text": f"LONG-RULE-{n} " + "x" * 880} for n in range(1, 7)]
    assert sum(len(r["text"]) for r in rules) >= 5000
    h2.write_item(gov, hm.always_on(rules=rules))
    hm.set_budget(gov, 4096)
    git.commit_all(gov, "long rules")
    with hm.serve(cli, gov) as server:
        text = server.instructions
        # The server still serves.
        assert hm.names(server.ok("get_context").data["items"]) == [
            "always-on"]
        server.close()
        hm.check_briefing_text(text)
        assert len(text.encode("utf-8")) <= 4096
        assert hm.lines(text) == hm.fallback_lines(hm.head(git, gov))
        assert "LONG-RULE" not in text
        records = [r for r in server.log_records()
                   if r["event"] == hm.OVER_BUDGET]
        assert records, server.stderr[-800:]
        assert all(r["level"] == "warning" for r in records)
        for record in records:
            h2.check_schema(record, "cli", "log-record.schema.json")


@pytest.mark.req("PK-MCP-069", "mcp-context-serving/J5")
@pytest.mark.parametrize("value", [1000, 4095, 1048577])
def test_budget_out_of_range_is_invalid_configuration(
        cli, git, gov, value):
    hm.set_budget(gov, value)
    git.commit_all(gov, "budget")
    result = cli("config", "view", "-o", "json", cwd=gov)
    h2.expect_error(result, "cli.config-invalid-value", 1)


@pytest.mark.req("PK-MCP-069")
@pytest.mark.parametrize("value", [4096, 1048576])
def test_budget_range_bounds_are_accepted(cli, git, gov, value):
    hm.set_budget(gov, value)
    git.commit_all(gov, "budget")
    result = cli("config", "view", "-o", "json", cwd=gov)
    h2.envelope(result, command="config view", rc=0)
    text = hm.briefing(cli, gov)
    assert len(text.encode("utf-8")) <= value


# --- pinned profiles in the briefing (journey 8) ---------------------------

@pytest.mark.req("PK-MCP-051", "PK-MCP-052", "PK-MCP-055", "PK-MCP-074",
                 "PK-MCP-070", "mcp-context-serving/J8")
def test_pinned_briefing_names_the_pin_and_indexes_within_it(
        cli, git, gov):
    first = hm.briefing(cli, gov, pin=["service"])
    second = hm.briefing(cli, gov, pin=["service"])
    assert first.encode("utf-8") == second.encode("utf-8")
    hm.check_briefing_text(first)
    within = [d for d in hm.governed_items()
              if d["metadata"]["name"] != "doc-style"]
    assert hm.lines(first) == hm.full_lines(
        hm.head(git, gov), [hm.always_on()], within, pinned=["service"])
    assert hm.lines(first)[1:3] == [
        f"Revision: {hm.head(git, gov)}", "Pinned profiles: service"]
    assert "doc-style" not in first
    assert first != hm.briefing(cli, gov)


@pytest.mark.req("PK-MCP-051", "PK-MCP-055", "PK-MCP-070")
def test_pinned_profiles_line_is_sorted(cli, git, gov):
    text = hm.briefing(cli, gov, pin=["service", "documentation"])
    assert hm.lines(text) == hm.full_lines(
        hm.head(git, gov), [hm.always_on()], hm.governed_items(),
        pinned=["documentation", "service"])
    assert hm.lines(text)[2] == "Pinned profiles: documentation, service"
    swapped = hm.briefing(cli, gov, pin=["documentation", "service"])
    assert swapped == text


@pytest.mark.req("PK-MCP-052", "PK-MCP-074", "PK-MCP-010", "PK-STD-005")
def test_always_on_rules_follow_the_pinned_set(cli, git, gov):
    scoped = hm.standard(
        "scoped-always", profiles=["*"], triggers=["never matching words"],
        labels={"area": "governance"}, alwaysOn=True,
        rules=[{"id": "SA-001", "level": "MUST",
                "text": "SCOPED-RULE-ALL applies everywhere."},
               {"id": "SA-002", "level": "MUST",
                "text": "SCOPED-RULE-DOCS applies to documentation.",
                "profiles": ["documentation"]}])
    docs_only = hm.standard(
        "docs-always", profiles=["documentation"],
        triggers=["never matching words"], labels={"area": "docs"},
        alwaysOn=True)
    hm.write_items(gov, [scoped, docs_only])
    git.commit_all(gov, "scoped always-on")
    service = hm.briefing(cli, gov, pin=["service"])
    assert "SCOPED-RULE-ALL" in service
    assert "SCOPED-RULE-DOCS" not in service
    assert "docs-always" not in service
    documentation = hm.briefing(cli, gov, pin=["documentation"])
    assert "SCOPED-RULE-ALL" in documentation
    assert "SCOPED-RULE-DOCS" in documentation
    assert "RULE-TEXT-docs-always" in documentation
    assert "release-rules" not in documentation
