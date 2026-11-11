"""The validate tool: mcp-context-serving@v1 journey 4 step 2, and the
MCP halves of content-kinds@v1 journey 2, cli@v1 journey 2, ontology@v1
journey 2, and security@v1 journey 3."""

from __future__ import annotations

import json

import helpers_mcp as hm
import helpers_part1 as h1
import helpers_part2 as h2
import pytest

SECRET = "Bearer " + "abcdefghijklmnopqrstuvwxyz"


@pytest.fixture
def cat(cli, git, repo):
    """content-kinds journey 1 state (Roles, Standard, Skill, server)."""
    return h2.catalog_repo(cli, git, repo)


@pytest.fixture
def server(cli, cat):
    with hm.serve(cli, cat) as started:
        yield started


def draft_standard(name: str = "draft-standard") -> dict:
    return hm.standard(name, profiles=["service"],
                       triggers=["DRAFT-MARKER drafting"],
                       labels={"area": "drafts"})


def cli_validate(cli, repo, kind: str, content: str):
    return cli("validate", kind, "-f", "-", "-o", "json", cwd=repo,
               stdin=content)


def both(cli, repo, server, kind: str, content: str):
    """The draft through the tool and through the CLI; they agree."""
    before = h2.snapshot(repo)
    call = server.tool("validate", kind=kind, content=content)
    result = cli_validate(cli, repo, kind, content)
    hm.assert_equivalent(result, call, "validate")
    assert h2.snapshot(repo) == before
    return call


# --- outcome ---------------------------------------------------------------

@pytest.mark.req("PK-MCP-022", "PK-MCP-064", "PK-MCP-003", "PK-PROD-022",
                 "PK-CONT-012", "PK-CONT-022", "PK-CLI-001", "PK-CLI-040",
                 "mcp-context-serving/J4", "cli/J2")
def test_valid_and_invalid_draft(cli, git, cat, server):
    before = h2.snapshot(cat)
    valid = both(cli, cat, server, "Standard",
                 h2.canonical(draft_standard()))
    assert valid.is_error is False
    assert valid.data == {"kind": "Standard", "outcome": "valid"}
    assert not [d for d in valid.diagnostics if d["severity"] == "error"]

    doc = draft_standard()
    del doc["spec"]["rules"]
    invalid = both(cli, cat, server, "Standard", h2.canonical(doc))
    assert invalid.is_error is True
    assert invalid.data == {"kind": "Standard", "outcome": "invalid"}
    missing = invalid.diag("content-kinds.missing-field")
    assert missing["pointer"] == "/spec/rules"
    for found in invalid.diagnostics:
        assert found["file"] == "-"
        assert found["category"] == "validation"
        assert "constraint" in found

    # Nothing was written: no file, no change, no stored draft.
    assert h2.snapshot(cat) == before
    assert h1.porcelain(git, cat) == []
    for path, content in h2.snapshot(cat).items():
        assert b"DRAFT-MARKER" not in content, path
    listed = server.ok("list", kind="Standard").data
    assert "draft-standard" not in hm.names(listed["items"])
    server.fail("get", hm.NOT_FOUND, kind="Standard",
                name="draft-standard")


@pytest.mark.req("PK-MCP-064", "PK-CONT-012", "PK-CONT-022",
                 "PK-MODEL-061", "PK-CLI-001", "content-kinds/J2")
def test_process_draft_from_the_worked_example(cli, cat, server):
    doc = h2.ticket_process()
    call = both(cli, cat, server, "ProcessSpecification",
                h2.canonical(doc))
    assert call.data == {"kind": "ProcessSpecification",
                         "outcome": "valid"}
    assert call.is_error is False
    doc["spec"]["stateMachine"]["transitions"][0]["roles"] = [
        "Role/tester"]
    call = both(cli, cat, server, "ProcessSpecification",
                h2.canonical(doc))
    assert call.data["outcome"] == "invalid"
    found = call.diag("ontology.unresolved-reference")
    assert "pointer" in found
    assert all(d["file"] == "-" for d in call.diagnostics)
    doc = h2.ticket_process()
    doc["spec"]["stateMachine"]["states"][3]["terminal"] = False
    call = both(cli, cat, server, "ProcessSpecification",
                h2.canonical(doc))
    call.diag("content-kinds.process-no-terminal-state")
    assert not (cat / "context/processes/ticket-handling.json").exists()


def drafts() -> list[tuple[str, str]]:
    skill = h2.triage_skill()
    skill["metadata"]["name"] = "draft-skill"
    decision = h2.decision("draft-decision")
    return [
        ("Standard", h2.canonical(draft_standard())),
        ("Standard", hm.jcs(draft_standard())),
        ("MCPServer", h2.canonical(h2.mcp_server("draft-server"))),
        ("Skill", h2.canonical(skill)),
        ("DecisionRecord", h2.decision_text(decision, "\nNotes.\n")),
        ("DecisionRecord",
         h1.decision_yaml("draft-decision")),
    ]


@pytest.mark.req("PK-MCP-064", "PK-CONT-012", "PK-CLI-001", "PK-CLI-040")
@pytest.mark.parametrize("number", range(6))
def test_draft_form_of_each_kind_is_valid(cli, cat, server, number):
    kind, content = drafts()[number]
    call = both(cli, cat, server, kind, content)
    assert call.data == {"kind": kind, "outcome": "valid"}, (
        call.diagnostics)
    assert call.is_error is False


@pytest.mark.req("PK-CAT-003", "PK-CONT-018", "PK-MCP-064", "PK-SEC-015")
def test_secret_in_a_draft_is_reported_without_its_value(
        cli, cat, server):
    doc = h2.mcp_server("draft-server")
    doc["spec"]["authentication"]["notes"] = SECRET
    call = both(cli, cat, server, "MCPServer", h2.canonical(doc))
    found = call.diag("content-kinds.secret-in-catalog-entry")
    assert found["pointer"] == "/spec/authentication/notes"
    assert found["evidence"]["pattern"] == "bearer-token"
    assert call.data["outcome"] == "invalid"
    assert SECRET not in call.raw
    assert "abcdefghijklmnopqrstuvwxyz" not in call.raw
    server.close()
    assert "abcdefghijklmnopqrstuvwxyz" not in server.stderr


# --- kinds -----------------------------------------------------------------

@pytest.mark.req("PK-MODEL-003", "PK-MODEL-061", "PK-PROD-003",
                 "PK-PROD-020", "PK-STORE-046", "ontology/J2",
                 "repository-storage/J11")
def test_instance_concepts_are_not_content(cli, git, cat, server):
    item = {"apiVersion": h2.API, "kind": "WorkItem",
            "metadata": {"name": "ticket-42",
                         "labels": {"area": "support"}},
            "spec": {"title": "A ticket"}}
    call = both(cli, cat, server, "WorkItem", h2.canonical(item))
    assert call.is_error is True
    assert call.diag("ontology.instance-kind")["severity"] == "error"
    # Step 3: the same item as a file is not served.
    path = cat / "context" / "processes" / "ticket-42.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(h2.canonical(item), encoding="utf-8")
    git.commit_all(cat, "instance file")
    listed = server.tool("list", kind="WorkItem")
    assert listed.data is None or listed.data["items"] == []
    assert "ticket-42" not in hm.names(
        server.tool("list", kind="ProcessSpecification").data["items"])
    context = server.tool("get_context", task="support ticket", level=1)
    assert "ticket-42" not in hm.names(context.data["items"])


@pytest.mark.req("PK-CONT-019", "PK-MCP-085", "PK-MCP-064")
def test_validate_argument_errors(server):
    content = h2.canonical(draft_standard())
    found = server.fail("validate", "content-kinds.unknown-kind",
                        kind="Nosuchkind", content=content)
    assert found["category"] == "usage"
    server.fail("validate", "content-kinds.unknown-kind", kind="STANDARD",
                content=content)
    server.fail("validate", hm.INVALID_ARGUMENT, kind="Standard")
    server.fail("validate", hm.INVALID_ARGUMENT, content=content)
    server.fail("validate", hm.INVALID_ARGUMENT, kind="Standard",
                content=json.loads(content))
    server.fail("validate", hm.INVALID_ARGUMENT, kind="Standard",
                content=content, write=True)
    server.fail("validate", hm.INVALID_ARGUMENT, kind="Standard",
                content=content, path="context/standards/x.json")


# --- oversized and malformed drafts (security@v1 journey 3 step 2) --------

def deep(levels: int) -> str:
    return "[" * levels + "]" * levels


def padded(size: int) -> str:
    """A Standard draft of more than ``size`` bytes; no string value is
    over ``limits.string-bytes``."""
    doc = draft_standard()
    chunk = ("PADDING-BODY-0123456789abcdef " * 7000)[:200000]
    doc["spec"]["sections"] = [
        {"id": f"pad-{n}", "title": "Pad", "body": chunk}
        for n in range(size // 200000 + 1)]
    text = h2.canonical(doc)
    assert size < len(text.encode("utf-8")) < 2050000
    return text


LIMITED = [
    ("oversized", lambda: padded(1572864), "limits.file-bytes", 1048576),
    ("too-deep", lambda: deep(65), "limits.nesting-depth", 64),
    ("too-wide", lambda: json.dumps(
        {f"k{n}": n for n in range(10001)}), "limits.collection-items",
     10000),
    ("too-long", lambda: json.dumps({"k": "s" * 262145}),
     "limits.string-bytes", 262144),
]


@pytest.mark.req("PK-SEC-004", "PK-SEC-021", "PK-SEC-022", "PK-MCP-022",
                 "PK-MCP-085", "PK-CLI-001", "security/J3")
@pytest.mark.parametrize("case", range(len(LIMITED)),
                         ids=[c[0] for c in LIMITED])
def test_draft_over_a_parser_limit(cli, cat, server, case):
    _, build, limit, maximum = LIMITED[case]
    content = build()
    call = both(cli, cat, server, "Standard", content)
    assert call.is_error is True
    assert call.codes == ["security.limit-exceeded"]
    found = call.diagnostics[0]
    assert found["category"] == "validation"
    assert found["file"] == "-"
    assert found["evidence"]["limit"] == limit
    assert found["evidence"]["maximum"] == maximum
    assert len(hm.jcs(found).encode("utf-8")) <= 4096
    assert "PADDING-BODY-0123" not in call.raw
    assert "ssssssssssssssss" not in call.raw
    # The server keeps serving.
    server.ok("list", kind="Standard")


MALFORMED = [
    ("truncated-json", "Standard",
     lambda: h2.canonical(draft_standard())[:200],
     "security.malformed-input"),
    ("not-json", "Standard", lambda: "TRUNCATED-MARKER-0123456789 {",
     "security.malformed-input"),
    ("unterminated-front-matter", "DecisionRecord",
     lambda: "---\n" + h1.decision_yaml("draft-decision").split(
         "---\n")[1], "storage.front-matter-delimiter"),
    ("yaml-anchor", "DecisionRecord",
     lambda: h1.decision_yaml("draft-decision").replace(
         "name: draft-decision", "name: &anchor draft-decision"),
     "storage.unsafe-yaml"),
    ("yaml-tag", "DecisionRecord",
     lambda: h1.decision_yaml("draft-decision").replace(
         "name: draft-decision", "name: !!python/name:os.system x"),
     "storage.unsafe-yaml"),
]


@pytest.mark.req("PK-SEC-004", "PK-SEC-021", "PK-SEC-022", "PK-SEC-003",
                 "PK-MCP-085", "PK-CLI-001", "security/J3")
@pytest.mark.parametrize("case", range(len(MALFORMED)),
                         ids=[c[0] for c in MALFORMED])
def test_malformed_draft(cli, cat, server, case):
    _, kind, build, code = MALFORMED[case]
    call = both(cli, cat, server, kind, build())
    assert call.is_error is True
    assert call.codes == [code]
    found = call.diagnostics[0]
    assert found["file"] == "-"
    assert len(hm.jcs(found).encode("utf-8")) <= 4096
    if code == "security.malformed-input":
        assert found["category"] == "validation"
        assert found["evidence"]["format"] == "json"
    assert "TRUNCATED-MARKER" not in call.raw
    server.ok("list", kind="Standard")


@pytest.mark.req("PK-SEC-022", "PK-SEC-004", "security/J3")
def test_limit_diagnostic_size_does_not_grow_with_the_draft(server):
    sizes = []
    for size in (1100000, 1900000):
        call = server.tool("validate", kind="Standard",
                           content=padded(size))
        assert call.codes == ["security.limit-exceeded"]
        sizes.append(len(hm.jcs(call.diagnostics[0]).encode("utf-8")))
    assert sizes[0] == sizes[1]
