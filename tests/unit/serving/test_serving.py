"""Views, status, and listing (WP-13)."""

from __future__ import annotations

import pytest

from fakes import FakeGit, repos
from fakes.context import TOML, make_context, services
from fakes.validating import snapshot
from processkit.core.operations import get_item, list_items
from processkit.core.serving.views import UnknownSection, view

S = services()
B = "https://schemas.projectious.work/processkit/v1/"
LEVEL0 = {"title", "summary", "triggers", "applicability"}


def full_repo():
    rich = repos.standard(
        sections=[
            {"id": "details", "title": "Details", "body": "Body one."},
            {"id": "more", "title": "More", "body": "Body two."},
        ],
        decisions=["trunk-based"],
    )
    skill = repos.skill(
        "fixture-skill",
        agent={"modelClass": "deep"},
        parts=[{"path": "SKILL.md", "role": "normative"}],
    )
    files = {
        "context/decisions/trunk-based.md": repos.decision(
            alternatives=[{"title": "Git flow", "reason": "Too heavy."}]
        ),
        "context/skills/fixture-skill/scripts/mark.sh": "touch marker\n",
        "context/skills/fixture-skill/references/guide.md": "# Guide\n",
        "context/skills/fixture-skill/tools/run": "#!/bin/sh\necho hi\n",
        "context/skills/fixture-skill/assets/logo.png": b"\x89PNG\xff\x00",
    }
    return repos.repo(
        rich,
        repos.mcp_server(),
        skill,
        repos.worked_example(),
        repos.role("triager"),
        repos.role("developer"),
        repos.skill("triage-ticket"),
        repos.container("engineering"),
        files=files,
    )


def item(shot, kind, name):
    return shot.find(kind, "root", name)


@pytest.mark.req("PK-CONT-001", "PK-CONT-013", "PK-STD-002")
def test_standard_levels() -> None:
    shot = snapshot(full_repo())
    std = item(shot, "Standard", "git-branching")
    zero = view(std, 0)
    assert set(zero) == {"kind", "metadata", "spec", "disclosure"}
    assert set(zero["spec"]) == LEVEL0 | {"version"}
    assert zero["metadata"] == {
        "name": "git-branching",
        "namespace": "root",
        "labels": {"area": "replace-with-area"},
    }
    assert zero["disclosure"] == {"level": 0}
    one = view(std, 1)
    assert (
        "sections" not in one["spec"]
        and one["spec"]["rules"][0]["id"] == "EX-001"
    )
    assert one["spec"]["decisions"] == ["trunk-based"]
    assert one["disclosure"] == {
        "level": 1,
        "index": [
            {"id": "details", "title": "Details"},
            {"id": "more", "title": "More"},
        ],
    }
    assert "Body one." not in str(one) and "Body" not in str(zero)
    two = view(std, 2, "more")
    assert set(two["spec"]) == LEVEL0 | {"version"}
    assert two["disclosure"] == {
        "level": 2,
        "section": {"id": "more", "title": "More", "body": "Body two."},
    }
    with pytest.raises(UnknownSection):
        view(std, 2, "nonexistent")


@pytest.mark.req("PK-PROC-005")
def test_process_levels() -> None:
    proc = item(
        snapshot(full_repo()), "ProcessSpecification", "ticket-handling"
    )
    one = view(proc, 1)
    machine = one["spec"]["stateMachine"]
    assert machine["states"][1] == {
        "id": "triaged",
        "title": "Triaged",
        "terminal": False,
    }
    assert machine["transitions"][2]["gates"] == [
        {"id": "review-approved", "title": "Review approved"}
    ]
    assert "guidance" not in str(one)
    assert one["spec"]["instanceSystem"]["title"] == "Issue tracker"
    section = view(proc, 2, "triaged")["disclosure"]["section"]
    assert section["guidance"].startswith("Reproduce")
    assert [t["to"] for t in section["transitions"]] == ["in-progress"]
    gate = view(proc, 2, "in-progress")["disclosure"]["section"]["transitions"][
        0
    ]["gates"][0]
    assert gate["blocking"] is True and gate["waiver"]
    with pytest.raises(UnknownSection):
        view(proc, 2, "nonexistent")


@pytest.mark.req("PK-SKILL-002", "PK-SKILL-003", "PK-SKILL-014", "PK-SKILL-016")
def test_skill_levels_and_files_as_content() -> None:
    skill = item(snapshot(full_repo()), "Skill", "fixture-skill")
    one = view(skill, 1)
    assert one["spec"]["agent"] == {"modelClass": "deep"}
    assert one["disclosure"]["body"].startswith("\n# Example skill")
    assert one["disclosure"]["index"] == [
        {"path": "assets/logo.png", "script": False},
        {"path": "references/guide.md", "script": False},
        {"path": "scripts/mark.sh", "script": True},
        {"path": "tools/run", "script": True},
    ]
    assert "touch marker" not in str(one)
    section = view(skill, 2, "scripts/mark.sh")["disclosure"]["section"]
    assert section == {
        "path": "scripts/mark.sh",
        "script": True,
        "encoding": "utf-8",
        "content": "touch marker\n",
    }
    logo = view(skill, 2, "assets/logo.png")["disclosure"]["section"]
    assert logo["encoding"] == "base64" and logo["content"] == "iVBOR/8A"
    for key in ("SKILL.md", "skill.json", "../../outside.txt"):
        with pytest.raises(UnknownSection):
            view(skill, 2, key)


@pytest.mark.req("PK-DEC-002", "PK-DEC-005", "PK-CAT-002")
def test_decision_and_server_levels() -> None:
    shot = snapshot(full_repo())
    record = item(shot, "DecisionRecord", "trunk-based")
    zero = view(record, 0)
    assert set(zero["spec"]) == {
        "title",
        "summary",
        "triggers",
        "status",
        "date",
    }
    one = view(record, 1)
    assert "context" not in one["spec"] and "alternatives" not in one["spec"]
    assert one["spec"]["decision"] and one["spec"]["consequences"]
    assert one["disclosure"]["index"] == [
        {"id": "context"},
        {"id": "alternatives"},
        {"id": "notes"},
    ]
    assert view(record, 2, "notes")["disclosure"]["section"] == {
        "id": "notes",
        "body": "Notes.\n",
    }
    assert view(record, 2, "context")["disclosure"]["section"]["body"]
    alternatives = view(record, 2, "alternatives")["disclosure"]["section"]
    assert alternatives["alternatives"][0]["title"] == "Git flow"
    server = item(shot, "MCPServer", "issue-tracker")
    assert set(view(server, 0)["spec"]) == {"title", "summary", "triggers"}
    assert view(server, 1)["spec"]["transport"]["type"] == "http"
    with pytest.raises(UnknownSection):
        view(server, 2, "anything")
    box = item(shot, "Container", "engineering")
    assert view(box, 0)["spec"] == {"title": "Engineering"}
    assert view(box, 1)["spec"]["owner"] == "Owner"


@pytest.mark.req("PK-DOC-002")
def test_document_levels() -> None:
    toml = TOML + (
        '\n[[document-sources]]\npattern = "handbook/*.md"\n'
        'namespace = "root"\n'
        'labels = { area = "handbook" }\ntriggers = ["T"]\nsummary = "S"\n'
    )
    page = (
        "# Onboarding\n\nIntro.\n\n## First day\n\nA.\n\n## First day\n\nB.\n"
    )
    fs = repos.repo(toml=toml, files={"handbook/onboarding.md": page})
    doc = item(snapshot(fs), "Document", "onboarding")
    zero = view(doc, 0)
    assert zero["spec"] == {
        "title": "Onboarding",
        "summary": "S",
        "triggers": ["T"],
    }
    assert [h["id"] for h in zero["disclosure"]["index"]] == [
        "onboarding",
        "first-day",
        "first-day-1",
    ]
    assert view(doc, 1) == dict(
        zero, disclosure=dict(zero["disclosure"], level=1)
    )
    section = view(doc, 2, "first-day-1")["disclosure"]["section"]
    assert section == {
        "id": "first-day-1",
        "level": 2,
        "title": "First day",
        "body": "## First day\n\nB.\n",
    }


def labelled() -> list[dict]:
    return [
        repos.standard(
            "a", labels={"area": "delivery", "sensitivity": "internal"}
        ),
        repos.standard("b", labels={"area": "security"}),
        repos.standard("c", labels={"area": "delivery"}),
        repos.container("team-a"),
        repos.standard("d", namespace="team-a"),
    ]


def listed(ctx, **kwargs):
    return list_items.run(ctx, list_items.ListRequest("standards", **kwargs))


@pytest.mark.req("PK-MODEL-062", "PK-CLI-051", "PK-CONT-003", "PK-SEC-002")
def test_list_entries_scope_and_order() -> None:
    ctx = make_context(repos.repo(*labelled()))
    done = listed(ctx, namespace="root")
    S.schemas.validator(
        B + "mcp-context-serving/list-result.schema.json"
    ).validate(done.data)
    assert done.names == (
        "Standard/root/a",
        "Standard/root/b",
        "Standard/root/c",
    )
    first = done.data["items"][0]
    assert first["uri"] == "processkit://root/Standard/a"
    assert first["trust"] == "instruction" and "status" not in first["item"]
    assert first["item"]["disclosure"] == {"level": 0}
    assert first["status"]["source"] == {"path": "context/standards/a.json"}
    assert first["status"]["provenance"]["origin"] == {
        "upstream": None,
        "source": None,
        "commit": "a" * 40,
        "path": "context/standards/a.json",
    }
    assert done.data["excluded"] == {"items": []}
    assert done.data["nextCursor"] is None
    everything = listed(ctx)
    assert everything.names[-1] == "Standard/team-a/d"
    scoped = listed(ctx, namespace="team-a", selector="")
    assert scoped.names == ("Standard/team-a/d",)
    picked = listed(ctx, namespace="root", selector="area=delivery,sensitivity")
    assert picked.names == ("Standard/root/a",)
    assert done.data == listed(ctx, namespace="root").data
    assert done.data["cacheKey"] != everything.data["cacheKey"]
    bad = listed(ctx, selector="area==delivery")
    assert [d.code for d in bad.diagnostics] == ["ontology.invalid-selector"]
    assert bad.diagnostics[0].evidence == {"offset": 5} and bad.data is None
    unknown = list_items.run(ctx, list_items.ListRequest("widgets"))
    assert [d.code for d in unknown.diagnostics] == [
        "content-kinds.unknown-kind"
    ]
    assert unknown.diagnostics[0].category == "usage"


@pytest.mark.req("PK-CLI-040")
def test_pages_cursors_and_limits() -> None:
    fs = repos.repo(*labelled())
    ctx = make_context(fs)
    seen = []
    cursor = None
    while True:
        done = listed(ctx, limit=2, cursor=cursor)
        seen += done.names
        cursor = done.data["nextCursor"]
        if cursor is None:
            break
    assert seen == list(listed(ctx).names) and len(seen) == 4
    first = listed(ctx, limit=2).data["nextCursor"]
    assert first == listed(ctx, limit=2).data["nextCursor"]
    assert listed(ctx, limit=3, cursor=first).names[0] == "Standard/root/c"
    for kwargs in ({"limit": 0}, {"limit": 201}):
        done = listed(ctx, **kwargs)
        assert [d.code for d in done.diagnostics] == [
            "mcp-context-serving.invalid-argument"
        ]
    foreign = listed(ctx, limit=2, cursor=first, namespace="root")
    assert [d.code for d in foreign.diagnostics] == [
        "mcp-context-serving.cursor-invalid"
    ]
    garbage = listed(ctx, cursor="not-a-cursor")
    assert [d.code for d in garbage.diagnostics] == [
        "mcp-context-serving.cursor-invalid"
    ]
    repos.put(fs, "context/standards/e.json", repos.standard("e"))
    stale = listed(make_context(fs), limit=2, cursor=first)
    assert [d.code for d in stale.diagnostics] == [
        "mcp-context-serving.cursor-stale"
    ]
    assert stale.diagnostics[0].next_action == "rerun"


@pytest.mark.req("PK-CONT-011", "PK-CONT-018", "PK-STORE-062")
def test_invalid_items_are_shown_as_invalid_and_uncommitted_is_marked() -> None:
    broken = repos.mcp_server(
        authentication={
            "mode": "oauth",
            "notes": "Bearer abcdefghijklmnopqrstuvwxyz",
        }
    )
    git = FakeGit()
    git.unstaged.add("context/standards/git-branching.json")
    ctx = make_context(repos.repo(repos.standard(), broken), git)
    done = list_items.run(ctx, list_items.ListRequest("mcp"))
    entry = done.data["items"][0]
    assert entry["item"] == {
        "kind": "MCPServer",
        "metadata": {"name": "issue-tracker", "namespace": "root"},
        "disclosure": {"level": 0},
    }
    assert entry["trust"] == "reference"
    assert entry["status"]["validation"] == {"outcome": "invalid"}
    assert done.revision == {"commit": "a" * 40, "uncommitted": True}
    got = get_item.get(ctx, get_item.GetRequest("mcp", "issue-tracker"))
    assert "spec" not in got.data
    made = got.data["status"]["validation"]["diagnostics"]
    assert [d["code"] for d in made] == [
        "content-kinds.secret-in-catalog-entry"
    ]
    assert "abcdefghij" not in str(got.data)
    ok = get_item.get(ctx, get_item.GetRequest("std", "git-branching"))
    assert ok.data["status"]["uncommitted"] is True
    assert ok.data["status"]["validation"] == {
        "outcome": "valid",
        "diagnostics": [],
    }
