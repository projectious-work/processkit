"""Transformations, the mapping interpreter, the supplement, and the
annotations (PK1-P7 WP7-05, WP7-06; PK-MIG-005, -006, -014 to -017;
readings E-04, N-08, N-09, N-18, N-23, N-29 to N-31; finding 9)."""

from __future__ import annotations

import json

import pytest

from fakes.context import services
from processkit.core.migration import mapping, transforms
from processkit.core.migration.model import MAPPING_OF, V0Source
from processkit.core.migration.targets import Placer
from processkit.core.migration.transforms import SKIP, Env
from tools.gen import migration as table_rules

S = services()
TABLE = json.loads(S.data.read("v0-mapping.json"))
P = TABLE["annotationPrefix"]
B = "https://schemas.projectious.work/processkit/v1/"
SUPPLEMENT = S.schemas.validator(B + "v0-migration/v0-supplement.schema.json")
METADATA = S.schemas.validator(B + "resource-metadata.schema.json")
PLACER = Placer(S.kinds, "context")
V1 = "processkit.projectious.work/v1"


def labels_valid(value) -> bool:
    return METADATA.is_valid({"name": "x", "labels": value})


ENV = Env({"DEC-old": "renamed-record"}, labels_valid)


LIMITS = mapping.AnnotationLimits.from_schema(
    S.schemas.schema(B + "resource-metadata.schema.json")
)


def convert(
    kind: str, front: dict, body: str = "", files=(), env=ENV, inexact=()
):
    source = V0Source(
        kind,
        "ID",
        "context/x/src.md",
        front,
        body,
        "context/x",
        tuple(files),
        frozenset(inexact),
    )
    rules = dict(TABLE["mappings"][MAPPING_OF[kind]])
    rules["annotationPrefix"] = P
    return mapping.convert(
        source,
        rules,
        env,
        SUPPLEMENT.is_valid,
        S.catalog,
        PLACER.skill_file,
        LIMITS,
    )


def entries(draft) -> set:
    return {(e.source, e.treatment, e.target) for e in draft.entries}


# -- transforms ------------------------------------------------------------


@pytest.mark.req("PK-MIG-014", "PK-MIG-006")
@pytest.mark.parametrize(
    ("name", "value", "expected"),
    [
        ("copy", {"a": 1}, {"a": 1}),
        ("copy", None, None),
        ("copy-string", "x", "x"),
        ("copy-string", None, SKIP),
        ("copy-string", 3, SKIP),
        ("strip", " \t x y \r\n", "x y"),
        ("strip", ["x"], SKIP),
        ("labels", {"area": "delivery", "example.com/tier": ""}, None),
        ("labels", {"area": "has space"}, SKIP),
        ("labels", {"-bad": "x"}, SKIP),
        ("labels", {"area": 3}, SKIP),
        ("labels", ["area"], SKIP),
        ("date-prefix", "2026-04-10T09:00:00Z", "2026-04-10"),
        ("date-prefix", "2026-04-10t09:00:00.25+02:00", "2026-04-10"),
        ("date-prefix", "2026-04-10 09:00:00+00:00", SKIP),
        ("date-prefix", "2026-04-10", SKIP),
        ("date-prefix", 20260410, SKIP),
        ("nonempty-string-list", ["a", "b"], ["a", "b"]),
        ("nonempty-string-list", [], SKIP),
        ("nonempty-string-list", ["a", 1], SKIP),
        ("nonempty-string-list", "a", SKIP),
        ("consequences", "text", "text"),
        ("consequences", ["a", "b"], "- a\n- b"),
        ("consequences", None, SKIP),
        ("consequences", [], SKIP),
        ("consequences", ["a", 2], SKIP),
        (
            "alternatives",
            [{"option": "o", "rejected_because": "r"}],
            [{"title": "o", "reason": "r"}],
        ),
        ("alternatives", [], SKIP),
        ("alternatives", [{"option": "o"}], SKIP),
        ("alternatives", [{"option": "o", "rejected_because": 1}], SKIP),
        (
            "alternatives",
            [{"option": "o", "rejected_because": "r", "x": 1}],
            SKIP,
        ),
        ("alternatives", "none", SKIP),
        ("supersedes", "DEC-old", ["DecisionRecord/renamed-record"]),
        ("supersedes", "DEC-2026_Other", ["DecisionRecord/dec-2026-other"]),
        ("supersedes", None, SKIP),
        ("supersedes", [], SKIP),
        ("supersedes", ["DEC-old"], SKIP),
        ("first-heading", "intro\n# Title  \t\n# Second\n", "Title"),
        ("first-heading", "## Sub\n#NoSpace\n", SKIP),
        ("first-heading", "", SKIP),
        (
            "uses-to-dependencies",
            [{"skill": "a", "purpose": "p"}, {"skill": "b"}],
            ["Skill/a", "Skill/b"],
        ),
        ("uses-to-dependencies", [], []),
        ("uses-to-dependencies", [{"purpose": "p"}], SKIP),
        ("uses-to-dependencies", ["a"], SKIP),
        ("uses-to-dependencies", None, SKIP),
    ],
)
def test_transform(name: str, value, expected) -> None:
    got = transforms.BY_NAME[name](value, ENV)
    if name == "labels" and expected is None:
        expected = value
    assert got == expected if expected is not SKIP else got is SKIP


def test_the_transform_set_is_the_closed_set_of_the_table() -> None:
    names = set(transforms.BY_NAME) | set(transforms.INTERPRETED)
    assert names == set(table_rules.TRANSFORMS)


@pytest.mark.req("PK-MIG-014")
def test_name_from_id() -> None:
    name = transforms.name_from_id
    assert (
        name("DEC-20260409_2102-GrandGlade-no-state-based-directory")
        == "dec-20260409-2102-grandglade-no-state-based-directory"
    )
    assert name("__A..b--C__") == "a-b-c"
    assert name("ÄB-ç") == "b"
    assert name("___") == "" and name(7) is SKIP and name(None) is SKIP
    assert len(name("x" * 81)) == 81


@pytest.mark.req("PK-MIG-014")
def test_decision_record_body() -> None:
    body = transforms.compose_body
    assert body(SKIP, "\nwhole\n") == "\nwhole\n"
    assert body(SKIP, "") == ""
    assert body("why", "\n\n text\n") == "## Rationale\n\nwhy\n\n text\n"
    assert body("why", "") == "## Rationale\n\nwhy\n"
    assert body("why", "\n\n") == "## Rationale\n\nwhy\n"
    assert transforms.rationale("  \n why \n") == "why"
    assert transforms.rationale("  \n") is SKIP
    assert transforms.rationale(None) is SKIP


# -- mapping ---------------------------------------------------------------

DECISION = {
    "apiVersion": V1,
    "kind": "DecisionRecord",
    "metadata": {
        "id": "DEC-A_b",
        "created": "2026-01-01",
        "labels": {"a": "b"},
    },
    "spec": {
        "title": "T",
        "state": "accepted",
        "decided_at": "2026-04-10T09:00:00Z",
        "deciders": ["x"],
        "context": "c",
        "decision": "d",
        "consequences": ["one"],
        "alternatives": [],
        "supersedes": "DEC-old",
        "superseded_by": None,
        "rationale": " because ",
        "related": ["x", 1],
        "v1": {"spec": {"triggers": ["t"]}},
    },
    "extra": 1.5,
}


@pytest.mark.req("PK-MIG-014", "PK-MIG-016", "PK-MIG-026")
def test_decision_record_document_and_entries() -> None:
    draft = convert("DecisionRecord", DECISION, "\nbody\n")
    assert draft.actions == [] and draft.name == "dec-a-b"
    assert draft.body == "## Rationale\n\nbecause\n\nbody\n"
    assert draft.document == {
        "apiVersion": V1,
        "kind": "DecisionRecord",
        "metadata": {
            "name": "dec-a-b",
            "labels": {"a": "b"},
            "annotations": {
                P + "apiVersion": f'"{V1}"',
                P + "metadata/id": '"DEC-A_b"',
                P + "metadata/created": '"2026-01-01"',
                P + "spec/alternatives": "[]",
                P + "spec/superseded_by": "null",
                P + "spec/related": '["x",1]',
                P + "extra": "1.5",
            },
        },
        "spec": {
            "title": "T",
            "summary": "T",
            "status": "accepted",
            "date": "2026-04-10",
            "deciders": ["x"],
            "context": "c",
            "decision": "d",
            "consequences": "- one",
            "supersedes": ["DecisionRecord/renamed-record"],
            "triggers": ["t"],
        },
    }
    got = entries(draft)
    assert ("/spec/title", "mapped", "/spec/title") in got
    assert ("/spec/title", "mapped", "/spec/summary") in got
    assert ("/spec/rationale", "mapped", "body") in got
    assert ("body", "mapped", "body") in got
    assert ("/spec/v1", "supplement", None) in got
    assert ("/spec/related", "annotated", P + "spec/related") in got
    assert ("/kind", "mapped", "/kind") in got
    assert not any(e[0] in ("/metadata", "/spec") for e in got)
    assert not any(e[0] == "/spec/title" and e[1] == "annotated" for e in got)
    # Every member has an entry (I-65).
    wanted = (
        {f"/{k}" for k in DECISION if k not in ("metadata", "spec")}
        | {f"/metadata/{k}" for k in DECISION["metadata"]}
        | {f"/spec/{k}" for k in DECISION["spec"]}
        | {"body"}
    )
    assert {e[0] for e in got} == wanted


@pytest.mark.req("PK-MIG-015", "PK-MIG-014")
def test_supplement_replaces_and_the_source_is_annotated() -> None:
    front = json.loads(json.dumps(DECISION))
    front["spec"]["v1"] = {
        "name": "chosen-name",
        "spec": {"status": "proposed", "summary": "S", "triggers": ["t"]},
    }
    draft = convert("DecisionRecord", front)
    assert draft.name == "chosen-name" and draft.actions == []
    spec = draft.document["spec"]
    assert spec["status"] == "proposed" and spec["summary"] == "S"
    assert spec["title"] == "T"
    notes = draft.document["metadata"]["annotations"]
    assert notes[P + "spec/state"] == '"accepted"'
    assert P + "spec/title" not in notes and P + "spec/v1" not in notes
    got = entries(draft)
    assert ("/spec/state", "annotated", P + "spec/state") in got
    assert ("/spec/title", "mapped", "/spec/summary") not in got
    assert not any(e[2] == "/spec/status" for e in got)


@pytest.mark.req("PK-MIG-015")
@pytest.mark.parametrize(
    "supplement",
    [
        {"triggers": ["t"]},
        {},
        {"spec": {}},
        {"name": "Bad Name"},
        {"spec": ["x"]},
        "text",
        None,
    ],
)
def test_invalid_supplement(supplement) -> None:
    front = json.loads(json.dumps(DECISION))
    front["spec"]["v1"] = supplement
    draft = convert("DecisionRecord", front)
    assert [(a.code, a.pointer, a.file) for a in draft.actions] == [
        ("migration.invalid-supplement", "/spec/v1", "context/x/src.md")
    ]
    assert "triggers" not in draft.document["spec"]
    assert ("/spec/v1", "supplement", None) in entries(draft)


def test_a_missing_supplement_is_no_action() -> None:
    front = json.loads(json.dumps(DECISION))
    del front["spec"]["v1"]
    draft = convert("DecisionRecord", front)
    assert draft.actions == [] and "triggers" not in draft.document["spec"]


@pytest.mark.req("PK-MIG-014")
def test_values_a_rule_does_not_apply_to_are_annotated() -> None:
    front = {
        "kind": "DecisionRecord",
        "metadata": "not a mapping",
        "spec": {
            "title": "T",
            "decided_at": "yesterday",
            "deciders": [],
            "consequences": None,
            "alternatives": [{"option": "o"}],
            "supersedes": [],
            "rationale": 3,
        },
    }
    draft = convert("DecisionRecord", front, "text\n")
    spec = draft.document["spec"]
    assert set(spec) == {"title", "summary"}
    assert draft.name is None and draft.body == "text\n"
    notes = draft.document["metadata"]["annotations"]
    assert notes == {
        P + "metadata": '"not a mapping"',
        P + "spec/decided_at": '"yesterday"',
        P + "spec/deciders": "[]",
        P + "spec/consequences": "null",
        P + "spec/alternatives": '[{"option":"o"}]',
        P + "spec/supersedes": "[]",
        P + "spec/rationale": "3",
    }


@pytest.mark.req("PK-MIG-014", "PK-MIG-016")
def test_process_and_artifact() -> None:
    process = {
        "apiVersion": V1,
        "kind": "Process",
        "metadata": {"id": "PROC-x", "version": "1.0.0", "labels": {"a": "?"}},
        "spec": {
            "name": "x",
            "description": " d \n",
            "triggers": ["e"],
            "steps": [{"name": "s"}],
            "parallel": False,
            "v1": {"spec": {"status": "active"}},
        },
    }
    draft = convert("Process", process, "\n# Title\ntext\n")
    assert draft.name == "x" and draft.body is None
    assert draft.target_kind == "ProcessSpecification"
    assert draft.document["spec"] == {
        "version": "1.0.0",
        "summary": "d",
        "triggers": ["e"],
        "title": "Title",
        "status": "active",
    }
    notes = draft.document["metadata"]["annotations"]
    assert notes[P + "body"] == "\n# Title\ntext\n"
    assert notes[P + "metadata/labels"] == '{"a":"?"}'
    assert notes[P + "spec/parallel"] == "false"
    assert "labels" not in draft.document["metadata"]
    got = entries(draft)
    assert ("body", "mapped", "/spec/title") in got
    assert ("body", "annotated", P + "body") in got
    assert ("/spec/name", "mapped", "/metadata/name") in got
    renamed = json.loads(json.dumps(process))
    renamed["spec"]["v1"]["name"] = "other"
    draft = convert("Process", renamed, "no heading\n")
    assert draft.name == "other" and "title" not in draft.document["spec"]
    notes = draft.document["metadata"]["annotations"]
    assert notes[P + "spec/name"] == '"x"'
    artifact = {
        "apiVersion": "processkit.projectious.work/v2",
        "kind": "Artifact",
        "metadata": {"id": "ART-2026_Rel"},
        "spec": {
            "name": "Release",
            "kind": "process-definition",
            "version": "1.0.0",
            "owner": None,
            "tags": ["a"],
        },
    }
    draft = convert("Artifact", artifact, "")
    assert draft.name == "art-2026-rel"
    assert draft.document["spec"] == {"title": "Release", "version": "1.0.0"}
    notes = draft.document["metadata"]["annotations"]
    assert notes[P + "spec/owner"] == "null" and notes[P + "body"] == ""
    assert P + "spec/kind" not in notes
    assert ("/spec/kind", "mapped", None) in entries(draft)


@pytest.mark.req("PK-MIG-016", "PK-MIG-015")
def test_skill() -> None:
    front = {
        "name": "tool",
        "description": " Does it. \n",
        "license": "MIT",
        "metadata": {
            "author": "x",
            "processkit": {
                "apiVersion": V1,
                "id": "SKILL-tool",
                "version": "1.0.0",
                "uses": [{"skill": "other", "purpose": "p"}],
                "layer": 2,
                "v1": {"spec": {"triggers": ["t"], "sideEffects": "read-only"}},
            },
        },
    }
    files = (("SKILL.md", b"raw"), ("scripts/run.sh", b"#!/bin/sh\n"))
    draft = convert("Skill", front, "\n# Tool\n", files)
    assert draft.actions == [] and draft.name == "tool" and draft.body is None
    assert draft.document == {
        "apiVersion": V1,
        "kind": "Skill",
        "metadata": {"name": "tool"},
        "spec": {
            "applicability": {"profiles": ["*"]},
            "inputs": [],
            "outputs": [],
            "safetyConstraints": [],
            "requiredMcpServers": [],
            "parts": [{"path": "SKILL.md", "role": "normative"}],
            "summary": "Does it.",
            "title": "Tool",
            "version": "1.0.0",
            "dependencies": ["Skill/other"],
            "triggers": ["t"],
            "sideEffects": "read-only",
        },
    }
    md = "context/skills/tool/SKILL.md"
    assert entries(draft) == {
        ("/name", "mapped", "/metadata/name"),
        ("/description", "mapped", "/spec/summary"),
        ("body", "mapped", "/spec/title"),
        ("/metadata/processkit/version", "mapped", "/spec/version"),
        ("/metadata/processkit/uses", "mapped", "/spec/dependencies"),
        ("/metadata/processkit/v1", "supplement", None),
        ("/license", "kept", md),
        ("/metadata/author", "kept", md),
        ("/metadata/processkit/apiVersion", "kept", md),
        ("/metadata/processkit/id", "kept", md),
        ("/metadata/processkit/layer", "kept", md),
        ("SKILL.md", "kept", md),
        ("scripts/run.sh", "kept", "context/skills/tool/scripts/run.sh"),
    }
    named = json.loads(json.dumps(front))
    named["metadata"]["processkit"]["v1"]["name"] = "other-name"
    draft = convert("Skill", named, "no heading", files)
    assert [a.code for a in draft.actions] == ["migration.invalid-supplement"]
    assert draft.actions[0].pointer == "/metadata/processkit/v1"
    assert ("body", "kept", md) in entries(draft)


# -- preservation ----------------------------------------------------------


def record(**spec) -> dict:
    return {"kind": "DecisionRecord", "metadata": {"id": "DEC-p"}, "spec": spec}


@pytest.mark.req("PK-MIG-016", "PK-MIG-017")
def test_annotation_values_are_rfc_8785() -> None:
    draft = convert(
        "DecisionRecord",
        record(
            text='a "q" \\ \n é   😀',
            number=10**20,
            big=2**53,
            power=10**19,
            huge=10**21,
            small=0.000001,
            negative=-0.0,
            flag=True,
            nothing=None,
            nested={"b": [1, {"z": 1, "a": 2}], "a": "x", "é": 1, "😀": 2},
        ),
    )
    notes = draft.document["metadata"]["annotations"]
    assert notes[P + "spec/text"] == '"a \\"q\\" \\\\ \\n é   😀"'
    assert notes[P + "spec/number"] == "100000000000000000000"
    assert notes[P + "spec/big"] == "9007199254740992"
    assert notes[P + "spec/power"] == "10000000000000000000"
    assert notes[P + "spec/huge"] == "1e+21"
    assert draft.actions == []
    assert notes[P + "spec/small"] == "0.000001"
    assert notes[P + "spec/negative"] == "0"
    assert (
        notes[P + "spec/flag"] == "true" and notes[P + "spec/nothing"] == "null"
    )
    assert (
        notes[P + "spec/nested"]
        == '{"a":"x","b":[1,{"a":2,"z":1}],"é":1,"😀":2}'
    )


@pytest.mark.req("PK-MIG-017")
def test_pointer_escaping_and_the_limits() -> None:
    draft = convert("DecisionRecord", record(**{"a/b~c": 1}))
    assert draft.document["metadata"]["annotations"][P + "spec/a~1b~0c"] == "1"
    fits = "x" * 4094
    draft = convert("DecisionRecord", record(fits=fits, long=fits + "y"))
    assert [(a.code, a.pointer) for a in draft.actions] == [
        ("migration.field-not-preservable", "/spec/long")
    ]
    assert draft.actions[0].file == "context/x/src.md" and draft.actions[0].fix
    assert "xxxx" not in draft.actions[0].message
    notes = draft.document["metadata"]["annotations"]
    assert len(notes[P + "spec/fits"]) == 4096 and P + "spec/long" not in notes
    room = 317 - len(P + "spec/")
    draft = convert(
        "DecisionRecord", record(**{"k" * room: 1, "k" * (room + 1): 2})
    )
    assert [a.pointer for a in draft.actions] == ["/spec/" + "k" * (room + 1)]
    # The key length counts the escaped pointer.
    draft = convert("DecisionRecord", record(**{"/" * (room // 2 + 1): 1}))
    assert len(draft.actions) == 1
    many = {f"f{n:02d}": n for n in range(63)}
    assert convert("DecisionRecord", record(**many)).actions == []
    many["one-more"] = 1
    draft = convert("DecisionRecord", record(**many))
    assert [a.code for a in draft.actions] == [
        "migration.field-not-preservable"
    ]
    assert len(draft.document["metadata"]["annotations"]) == 64


@pytest.mark.req("PK-MIG-017")
def test_a_root_member_named_body_collides_with_the_body() -> None:
    front = {
        "kind": "Process",
        "body": "member",
        "metadata": {"id": "PROC-b"},
        "spec": {"name": "b"},
    }
    draft = convert("Process", front, "text\n")
    assert [(a.code, a.pointer) for a in draft.actions] == [
        ("migration.field-not-preservable", None)
    ]
    assert draft.document["metadata"]["annotations"][P + "body"] == '"member"'


def test_every_row_of_the_table_is_exercised() -> None:
    """Coverage check over the table: every mapped row of every mapping
    produces its entry for a source that has the member."""
    decision = json.loads(json.dumps(DECISION))
    decision["spec"]["alternatives"] = [
        {"option": "o", "rejected_because": "r"}
    ]
    samples = {
        "DecisionRecord": (decision, "b"),
        "Process": (
            {
                "kind": "Process",
                "metadata": {"version": "1.0.0", "labels": {"a": "b"}},
                "spec": {"name": "n", "description": "d", "triggers": ["t"]},
            },
            "# T\n",
        ),
        "Artifact": (
            {
                "kind": "Artifact",
                "metadata": {"labels": {"a": "b"}},
                "spec": {
                    "name": "N",
                    "kind": "process-definition",
                    "version": "1.0.0",
                    "owner": "o",
                },
            },
            "",
        ),
        "Skill": (
            {
                "name": "n",
                "description": "d",
                "metadata": {"processkit": {"version": "1.0.0", "uses": []}},
            },
            "# T\n",
        ),
    }
    for kind, (front, body) in samples.items():
        got = entries(convert(kind, front, body))
        for row in TABLE["mappings"][MAPPING_OF[kind]]["rows"]:
            if row["treatment"] == "mapped":
                wanted = (row["source"], "mapped", row["target"])
                assert wanted in got, (kind, row)


@pytest.mark.req("PK-MIG-005", "PK-MIG-016", "PK-MIG-017")
@pytest.mark.parametrize(
    "value",
    [
        12345678901234567890,
        9007199254740993,
        2**60,
        -(2**53) - 1,
        10**400,
        {"deep": [1, {"n": 2**53 + 1}]},
        [0.1],
    ],
)
def test_a_number_the_annotation_cannot_hold_unchanged_blocks(value) -> None:
    """Verification round 1, F-01: never a silently altered value."""
    draft = convert("DecisionRecord", record(count=value), inexact=(0.1,))
    assert [(a.code, a.pointer, a.file) for a in draft.actions] == [
        ("migration.field-not-preservable", "/spec/count", "context/x/src.md")
    ]
    notes = draft.document["metadata"]["annotations"]
    assert P + "spec/count" not in notes
    assert "12345678901234567" not in draft.actions[0].message
    assert mapping.exact(0.1, frozenset()) and mapping.exact(
        "9" * 40, frozenset()
    )
    assert mapping.exact(True, frozenset()) and mapping.exact(None, frozenset())


def test_the_annotation_limits_come_from_the_metadata_schema() -> None:
    assert (LIMITS.count, LIMITS.key, LIMITS.value) == (64, 317, 4096)
    small = mapping.AnnotationLimits(1, 40, 5)
    source = V0Source(
        "DecisionRecord",
        "ID",
        "p.md",
        record(a="x", b="toolong", c=1),
        "",
    )
    rules = dict(TABLE["mappings"]["DecisionRecord"])
    rules["annotationPrefix"] = P
    draft = mapping.convert(
        source,
        rules,
        ENV,
        SUPPLEMENT.is_valid,
        S.catalog,
        PLACER.skill_file,
        small,
    )
    assert sorted(a.pointer for a in draft.actions) == [
        "/metadata/id",
        "/spec/b",
        "/spec/c",
    ]
    import inspect

    text = inspect.getsource(mapping)
    assert "4096" not in text and "317" not in text
