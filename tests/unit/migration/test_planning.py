"""Targets, conflicts, leftovers, and the result data (PK1-P7 WP7-07,
WP7-08; PK-MIG-012, -019, -022, -027; readings E-06, N-02, N-03, N-14;
review findings 5 and 10)."""

from __future__ import annotations

import json

import pytest

from fakes.context import services
from processkit.core.migration import planner, report
from processkit.core.migration.mapping import Draft
from processkit.core.migration.model import (
    Analysis,
    Converted,
    FieldEntry,
    V0Source,
)
from processkit.core.migration.planner import Candidate
from processkit.core.migration.targets import Placer

S = services()
PLACER = Placer(S.kinds, "context")
B = "https://schemas.projectious.work/processkit/v1/"
RESULT = S.schemas.validator(B + "v0-migration/migrate-result.schema.json")


def candidate(path: str, targets: dict, kind="DecisionRecord", files=()):
    source = V0Source(kind, "ID", path, {}, "", path.rsplit("/", 1)[0], files)
    made = Candidate(Draft(source, kind, "n", {}, None))
    made.contents = dict(targets)
    return made


def conflict_files(candidates, tracked, existing=None):
    existing = set(tracked) if existing is None else existing
    planner.conflicts(candidates, tracked, lambda p: p in existing, S.catalog)
    return [
        c.sources[0]
        for c in candidates
        if any(a.code == "migration.target-conflict" for a in c.actions)
    ]


@pytest.mark.req("PK-MIG-012", "PK-STORE-049")
def test_target_paths_and_bytes() -> None:
    doc = {"kind": "X", "apiVersion": "v", "metadata": {"name": "a-b"}}
    got = PLACER.contents("DecisionRecord", "a-b", doc, "\nbody\n")
    text = json.dumps(doc, indent=2, sort_keys=True) + "\n"
    assert got == {
        "context/decisions/a-b.md": (
            "---json\n" + text + "---\n\nbody\n"
        ).encode()
    }
    assert PLACER.contents("DecisionRecord", "a-b", doc, "") == {
        "context/decisions/a-b.md": ("---json\n" + text + "---\n").encode()
    }
    got = PLACER.contents("ProcessSpecification", "a-b", doc, None)
    assert got == {"context/processes/a-b.json": text.encode()}
    files = (("SKILL.md", b"raw\r\n"), ("scripts/x.sh", b"\x00\xff"))
    got = PLACER.contents("Skill", "a-b", doc, None, files)
    assert got == {
        "context/skills/a-b/skill.json": text.encode(),
        "context/skills/a-b/SKILL.md": b"raw\r\n",
        "context/skills/a-b/scripts/x.sh": b"\x00\xff",
    }
    other = Placer(S.kinds, "governance/content")
    assert other.base("Skill", "a") == "governance/content/skills/a/skill.json"
    assert "context/decisions" in PLACER.locations()
    assert "context/skills" in PLACER.locations()


@pytest.mark.req("PK-MIG-012", "PK-STORE-013")
@pytest.mark.parametrize(
    "name", ["a/b", "..", "Upper", "x" * 81, "", None, 7, "a b", "-a", "a_b"]
)
def test_no_path_is_built_from_an_invalid_name(name) -> None:
    assert PLACER.base("DecisionRecord", name) is None
    assert (
        PLACER.contents("Skill", name, {}, None, (("SKILL.md", b""),)) is None
    )
    assert PLACER.skill_file(name, "SKILL.md") is None


@pytest.mark.parametrize(
    "relative",
    ["../x", "a/../../x", "/abs", "a//b", "./a", "", "skill.json", "a/./b"],
)
def test_a_skill_file_must_stay_inside_its_directory(relative: str) -> None:
    assert PLACER.skill_file("tool", relative) is None
    files = (("SKILL.md", b""), (relative, b""))
    assert PLACER.contents("Skill", "tool", {}, None, files) is None


@pytest.mark.req("PK-MIG-019")
def test_conflicts() -> None:
    d = "context/decisions/"
    # Two sources with one target: both.
    pair = [
        candidate(d + "DEC-a_b.md", {d + "dec-a-b.md": b"1"}),
        candidate(d + "DEC-a-B.md", {d + "dec-a-b.md": b"2"}),
        candidate(d + "DEC-c_d.md", {d + "dec-c-d.md": b"3"}),
    ]
    tracked = [c.sources[0] for c in pair]
    assert conflict_files(pair, tracked) == tracked[:2]
    assert pair[0].actions[0].pointer is None
    assert pair[0].actions[0].file == d + "DEC-a_b.md"
    # An existing foreign target.
    one = [candidate(d + "DEC-x_1.md", {d + "dec-x-1.md": b"1"})]
    assert conflict_files(one, [d + "DEC-x_1.md", d + "dec-x-1.md"]) == [
        d + "DEC-x_1.md"
    ]
    free = [candidate(d + "DEC-x_1.md", {d + "dec-x-1.md": b"1"})]
    assert conflict_files(free, [d + "DEC-x_1.md"]) == []
    # Existing but untracked target.
    one = [candidate(d + "DEC-y_1.md", {d + "dec-y-1.md": b"1"})]
    assert conflict_files(
        one, [d + "DEC-y_1.md"], {d + "DEC-y_1.md", d + "dec-y-1.md"}
    )
    # A target equal to its own source is no conflict (N-03).
    flat = [
        candidate(
            "context/skills/a/SKILL.md",
            {
                "context/skills/a/SKILL.md": b"same",
                "context/skills/a/skill.json": b"{}",
            },
            "Skill",
            (("SKILL.md", b"same"),),
        )
    ]
    assert conflict_files(flat, ["context/skills/a/SKILL.md"]) == []


@pytest.mark.req("PK-MIG-019", "PK-STORE-055")
def test_a_target_that_collides_with_a_source_by_case_is_a_conflict() -> None:
    d = "context/decisions/"
    case = [candidate(d + "DEC-foo.md", {d + "dec-foo.md": b"1"})]
    assert conflict_files(case, [d + "DEC-foo.md"]) == [d + "DEC-foo.md"]
    nfd = "context/decisions/déc.md"
    nfc = "context/decisions/déc.md"
    form = [candidate(nfd, {nfc: b"1"})]
    assert conflict_files(form, [nfd]) == [nfd]
    other = [candidate(d + "DEC-a.md", {d + "dec-a.md": b"1"})]
    assert conflict_files(other, [d + "DEC-a.md", d + "Dec-A.md"]) == [
        d + "DEC-a.md"
    ]


@pytest.mark.req("PK-MIG-019")
def test_targets_below_a_file_and_skills_named_like_a_category() -> None:
    below = [
        candidate(
            "context/skills/cat/tool/SKILL.md",
            {"context/skills/tool/skill.json": b"{}"},
            "Skill",
            (("SKILL.md", b""),),
        )
    ]
    tracked = ["context/skills/cat/tool/SKILL.md", "context/skills/tool"]
    assert conflict_files(below, tracked) == tracked[:1]
    same = [
        candidate(
            "context/skills/process/process/SKILL.md",
            {
                "context/skills/process/skill.json": b"{}",
                "context/skills/process/SKILL.md": b"",
            },
            "Skill",
            (("SKILL.md", b""),),
        ),
        candidate(
            "context/skills/process/other/SKILL.md",
            {
                "context/skills/other/skill.json": b"{}",
                "context/skills/other/SKILL.md": b"",
            },
            "Skill",
            (("SKILL.md", b""),),
        ),
    ]
    tracked = [c.sources[0] for c in same]
    assert conflict_files(same, tracked) == []
    contents, deletes = planner.plan_content(same)
    assert deletes == sorted(tracked) and len(contents) == 4


@pytest.mark.req("PK-MIG-013")
def test_plan_content_skips_blocked_items_and_keeps_equal_paths() -> None:
    flat = candidate(
        "context/skills/a/SKILL.md",
        {
            "context/skills/a/SKILL.md": b"s",
            "context/skills/a/skill.json": b"{}",
        },
        "Skill",
        (("SKILL.md", b"s"),),
    )
    blocked = candidate("context/decisions/DEC-b.md", {"context/x.md": b""})
    blocked.actions.append(S.catalog.make("migration.target-conflict"))
    moved = candidate(
        "context/decisions/DEC-m.md", {"context/decisions/m.md": b"m"}
    )
    contents, deletes = planner.plan_content([flat, blocked, moved])
    assert sorted(contents) == [
        "context/decisions/m.md",
        "context/skills/a/SKILL.md",
        "context/skills/a/skill.json",
    ]
    assert deletes == ["context/decisions/DEC-m.md"]


@pytest.mark.req("PK-MIG-018", "PK-MIG-020")
def test_one_manual_action_per_validation_error() -> None:
    made = candidate(
        "context/processes/PROC-a.md", {"context/processes/a.json": b""}
    )
    found = [
        S.catalog.make(
            "content-kinds.missing-field",
            file="context/processes/a.json",
            pointer="/spec/owner",
            field="/spec/owner",
        ),
        S.catalog.make(
            "content-kinds.supersession-missing",
            file="context/processes/a.json",
        ),
    ]
    actions = planner.invalid_actions(made, found, S.catalog)
    assert len(actions) == 1
    action = actions[0]
    assert action.code == "migration.converted-item-invalid"
    assert (action.severity, action.category) == ("error", "validation")
    assert action.file == "context/processes/PROC-a.md"
    assert action.pointer == "/spec/owner"
    assert action.constraint == "content-kinds.missing-field"
    assert action.evidence == {
        "targetKind": "DecisionRecord",
        "targetPath": "context/processes/a.json",
    }
    assert action.fix and action.next_action == "fix-content"
    nameless = candidate("context/decisions/DEC-x.md", {})
    nameless.draft.name = None
    action = planner.unnamed(nameless, S.catalog)
    assert (action.pointer, action.constraint) == (
        "/metadata/name",
        "ontology.missing-field",
    )
    nameless.draft.name = "Bad Name"
    assert (
        planner.unnamed(nameless, S.catalog).constraint
        == "content-kinds.invalid-name"
    )


@pytest.mark.req("PK-MIG-027")
def test_leftovers() -> None:
    tracked = [
        "context/skills/INDEX.md",
        "context/skills/_lib/processkit/__init__.py",
        "context/decisions/INDEX.md",
        "context/decisions/dec-new.md",
        "context/decisions/DEC-blocked.md",
        "context/decisions/valid-v1.md",
        "context/skills/v1/skill.json",
        "context/processes/PROC-deleted.md",
        "context/logs/LOG-1.md",
        "context/templates/processkit/v0.28.8/context/skills/a/SKILL.md",
        "docs/skills/x.md",
        "context/ontology/roles/dev.json",
        "context/extensions/acme/x.json",
    ]
    found = planner.leftovers(
        tracked,
        PLACER.locations(),
        ["context/decisions/dec-new.md", "context/processes/PROC-deleted.md"],
        ["context/decisions/DEC-blocked.md"],
        [
            "context/decisions/valid-v1.md",
            "context/skills/v1/skill.json",
            "context/ontology/roles/dev.json",
        ],
        S.catalog,
    )
    assert [(d.code, d.severity, d.file, d.pointer) for d in found] == [
        (
            "migration.leftover-in-content-location",
            "warning",
            path,
            None,
        )
        for path in (
            "context/decisions/INDEX.md",
            "context/skills/INDEX.md",
            "context/skills/_lib/processkit/__init__.py",
        )
    ]


@pytest.mark.req("PK-MIG-022", "PK-MIG-026")
def test_result_data_has_the_schema_shape_and_order() -> None:
    def item(path: str, files=(), blocked=False):
        source = V0Source(
            "Skill" if files else "DecisionRecord",
            "ID-" + path,
            path,
            {},
            "",
            path.rsplit("/", 1)[0],
            files,
        )
        fields = (
            FieldEntry("body", "mapped", "body"),
            FieldEntry("/spec/title", "mapped", "/spec/title"),
            FieldEntry("/spec/title", "mapped", "/spec/summary"),
            FieldEntry("/spec/v1", "supplement", None),
            FieldEntry("/spec/v1", "supplement", None),
            FieldEntry("/a", "annotated", "v0.processkit.projectious.work/a"),
        )
        actions = (
            (S.catalog.make("migration.target-conflict"),) if blocked else ()
        )
        contents = {} if blocked else {"context/z.md": b"", "context/a.md": b""}
        name = None if blocked else "n"
        return Converted(
            source, "DecisionRecord", name, contents, fields, actions
        )

    analysis = Analysis(
        "v0",
        "v0.28.8",
        (
            item(
                "context/skills/b/SKILL.md", (("SKILL.md", b""), ("a.txt", b""))
            ),
            item("context/decisions/DEC-2.md", blocked=True),
            item("context/decisions/DEC-1.md"),
        ),
        (("WorkItem", 2), ("LogEntry", 5)),
    )
    data = report.data(analysis)
    RESULT.validate(data)
    assert data["mode"] == "v0" and data["source"] == {"v0Release": "v0.28.8"}
    assert [i["sourcePaths"][0] for i in data["items"]] == [
        "context/decisions/DEC-1.md",
        "context/decisions/DEC-2.md",
        "context/skills/b/SKILL.md",
    ]
    assert data["items"][2]["sourcePaths"] == [
        "context/skills/b/SKILL.md",
        "context/skills/b/a.txt",
    ]
    assert data["items"][0]["targetPaths"] == ["context/a.md", "context/z.md"]
    blocked = data["items"][1]
    assert blocked["status"] == "blocked" and blocked["targetName"] is None
    assert blocked["targetPaths"] == []
    assert [(f["source"], f["target"]) for f in data["items"][0]["fields"]] == [
        ("/a", "v0.processkit.projectious.work/a"),
        ("/spec/title", "/spec/summary"),
        ("/spec/title", "/spec/title"),
        ("/spec/v1", None),
        ("body", "body"),
    ]
    assert data["untouched"] == [
        {"kind": "LogEntry", "count": 5},
        {"kind": "WorkItem", "count": 2},
    ]
    empty = report.data(Analysis("content-api", None))
    RESULT.validate(empty)
    assert empty == {
        "mode": "content-api",
        "source": {"v0Release": None},
        "items": [],
        "untouched": [],
    }
    odd = report.data(Analysis("v0", "0.28.4"))
    assert odd["source"]["v0Release"] is None
