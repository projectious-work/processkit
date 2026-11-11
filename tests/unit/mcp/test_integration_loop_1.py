"""Findings returned by integration loop 1 of PK1-P3 (IL3-02, -06,
-07, -08) and the cooperative cancel of PK-MCP-040."""

from __future__ import annotations

import json

import pytest

from fakes import FakeInterrupt, repos
from fakes.context import Serving, make_context
from processkit.core.operations import get_item, validate
from processkit.core.operations import ontology as ontology_operation
from processkit.core.repository.itemset import Item

INVALID = "mcp-context-serving.invalid-argument"
WORK_ITEM = repos.dumps(
    {
        "apiVersion": "processkit.projectious.work/v1",
        "kind": "WorkItem",
        "metadata": {"name": "ticket-42", "labels": {"area": "support"}},
        "spec": {"title": "A ticket"},
    }
)


def shown(done) -> tuple:
    return done.data, [d.to_json() for d in done.diagnostics]


@pytest.mark.req("PK-MCP-085", "PK-CLI-001")
def test_il3_02_empty_concept_and_section_are_invalid_arguments() -> None:
    served = Serving(repos.governed())
    concept = served.call("ontology", concept="")
    section = served.call("get", kind="Standard", name="always-on", section="")
    long = served.call(
        "get", kind="Standard", name="always-on", section="s" * 1025
    )
    for done, argument in (
        (concept, "concept"),
        (section, "section"),
        (long, "section"),
    ):
        (made,) = done.diagnostics
        assert done.data is None and made.code == INVALID
        assert made.evidence == {"argument": argument}
        assert made.category == "usage" and made.scope == "invocation"
        assert made.next_action == "fix-invocation"
    ctx = make_context(repos.governed())
    assert shown(ontology_operation.explain(ctx, "")) == shown(concept)
    cli = get_item.get(
        ctx, get_item.GetRequest("standard", "always-on", section="")
    )
    assert shown(cli) == shown(section)
    # Well-formed values keep the codes of the owning specifications.
    unknown = served.call("ontology", concept="Nope")
    assert [d.code for d in unknown.diagnostics] == ["ontology.unknown-concept"]
    missing = served.call(
        "get", kind="Standard", name="always-on", section="nope"
    )
    assert [d.code for d in missing.diagnostics] == [
        "content-kinds.unknown-section"
    ]


def with_invalid_skill(fs) -> None:
    """What a link that leaves the repository does to a loaded Skill."""
    fs.link("/repo/context/skills/triage-ticket/notes.md", "/outside.txt")
    fs.put("/outside.txt", "OUTSIDE-CONTENT-0123456789")


@pytest.mark.req("PK-CONT-015", "PK-STORE-013", "PK-MCP-058")
def test_il3_07_a_section_of_an_invalid_item_is_an_error() -> None:
    fs = repos.governed()
    with_invalid_skill(fs)
    served = Serving(fs)
    item = served.request().state.snapshot.find(
        "Skill", "root", "triage-ticket"
    )
    assert isinstance(item, Item) and not item.valid
    for key in ("notes.md", "no-such-file", "SKILL.md"):
        done = served.call(
            "get", kind="Skill", name="triage-ticket", section=key
        )
        assert done.data is None, key
        assert [d.code for d in done.diagnostics] == [
            "content-kinds.unknown-section"
        ]
        assert done.diagnostics[0].severity == "error"
        cli = get_item.get(
            make_context(fs),
            get_item.GetRequest("skill", "triage-ticket", section=key),
        )
        assert shown(cli) == shown(done)
    # Levels 0 and 1 still report the item as invalid, without content.
    plain = served.call("get", kind="Skill", name="triage-ticket")
    assert plain.diagnostics == ()
    assert plain.data["status"]["validation"]["outcome"] == "invalid"
    everything = json.dumps([plain.data, shown(done)])
    assert "OUTSIDE-CONTENT" not in everything


@pytest.mark.req("PK-MODEL-003", "PK-MODEL-061", "PK-MCP-059")
def test_il3_08_validate_with_an_instance_concept_kind() -> None:
    fs = repos.governed()
    served = Serving(fs)
    before = dict(fs.files)
    untyped = validate.run(
        make_context(fs), validate.ValidateRequest(draft=WORK_ITEM.encode())
    )
    assert untyped.data == {"kind": "WorkItem", "outcome": "invalid"}
    (made,) = untyped.diagnostics
    assert made.code == "ontology.instance-kind"
    assert made.category == "validation"
    assert made.file == "-" and made.pointer == "/kind"
    tool = served.call("validate", kind="WorkItem", content=WORK_ITEM)
    assert shown(tool) == shown(untyped)
    typed = validate.run(
        make_context(fs),
        validate.ValidateRequest("WorkItem", draft=WORK_ITEM.encode()),
    )
    assert shown(typed) == shown(untyped)
    for concept in ("Event", "LogEntry", "Outcome", "Risk", "TeamMember"):
        draft = WORK_ITEM.replace("WorkItem", concept)
        done = served.call("validate", kind=concept, content=draft)
        assert done.data == {"kind": concept, "outcome": "invalid"}
        assert "ontology.instance-kind" in [d.code for d in done.diagnostics]
    # A draft without a kind takes the instance concept of the call.
    bare = served.call(
        "validate",
        kind="WorkItem",
        content=repos.dumps({"metadata": {"name": "x"}, "spec": {}}),
    )
    assert "ontology.instance-kind" in [d.code for d in bare.diagnostics]
    # A kind that is neither a kind nor a concept stays unknown.
    unknown = served.call("validate", kind="Widget", content=WORK_ITEM)
    assert unknown.data is None
    assert [d.code for d in unknown.diagnostics] == [
        "content-kinds.unknown-kind"
    ]
    assert fs.files == before and fs.written == []


@pytest.mark.req("PK-MCP-062", "PK-MCP-067")
def test_il3_06_resource_pages_hold_at_most_the_page_size() -> None:
    extra = [repos.standard(f"rule-{i:03d}", labels={}) for i in range(120)]
    served = Serving(repos.governed(*extra))
    session = served.session
    pages, cursor = [], None
    while True:
        rows, cursor = session.resources_list(served.request(), cursor)
        pages.append([row["uri"] for row in rows])
        if cursor is None:
            break
    assert [len(page) for page in pages] == [50, 50, 28]
    seen = [uri for page in pages for uri in page]
    assert seen[0] == "processkit:health" and len(set(seen)) == 128
    items = seen[1:]
    standards = [uri for uri in items if "/Standard/" in uri]
    assert standards == sorted(standards) and items[:123] == standards
    again, _ = session.resources_list(served.request())
    assert [row["uri"] for row in again] == pages[0]
    small = Serving(repos.governed(*extra), operator={"mcp.list-max-items": 7})
    first, following = small.session.resources_list(small.request())
    assert len(first) == 7 and following
    assert session.resource_read(served.request(), "processkit:health")


@pytest.mark.req("PK-MCP-040")
def test_a_cancelled_request_stops_at_the_next_boundary() -> None:
    served = Serving(repos.governed())
    live = served.session.request(served.principal, "c", FakeInterrupt())
    cancelled = served.session.request(
        served.principal, "c", FakeInterrupt(signal=15)
    )
    for tool, given in (
        ("get_context", {"task": "ticket"}),
        ("list", {"kind": "Standard"}),
        ("get", {"kind": "Standard", "name": "always-on"}),
        ("validate", {"kind": "Standard", "content": "{}"}),
        ("ontology", {}),
    ):
        done = served.session.call(cancelled, tool, dict(given))
        assert done.data is None, tool
        assert [d.code for d in done.diagnostics] == ["cli.interrupted"]
        assert served.session.call(live, tool, dict(given)).data is not None
    # Nothing of a cancelled request reaches the cache.
    assert len(served.session.cache) == 2
    assert [e for e, _ in served.events()].count(
        "mcp-context-serving.cache-miss"
    ) == 2
