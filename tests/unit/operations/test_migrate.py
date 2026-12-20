"""The migrate operation through fakes with a recording file system
(PK1-P7 WP7-08, WP7-09, WP7-10; plan 4.12)."""

from __future__ import annotations

import json

import pytest

from fakes import FakeConfirmer, FakeInterrupt
from fakes.context import make_context, services
from fakes.corpora import (
    NAMES,
    WITH_TREE,
    commit,
    golden_diagnostics,
    memory,
    shape,
    tree,
    working_tree,
)
from processkit.core.kernel.result import exit_code, outcome
from processkit.core.operations import migrate
from processkit.core.operations.migrate import MigrateRequest
from processkit.core.ports import CONFIRMED, DECLINED
from processkit.core.text.yamlsubset import parse_yaml

S = services()
B = "https://schemas.projectious.work/processkit/v1/"
DATA = S.schemas.validator(B + "v0-migration/migrate-result.schema.json")
PLAN = S.schemas.validator(B + "cli/plan.schema.json")
SKILL = "context/skills/process/release-notes/scripts/collect.sh"


def run(name_or_repo, dry_run="none", yes=False, answer=None, **kwargs):
    if isinstance(name_or_repo, str):
        fs, git = memory(name_or_repo)
    else:
        fs, git = name_or_repo
    ctx = make_context(fs, git)
    ctx.confirmer = kwargs.pop("confirmer", None) or FakeConfirmer(
        answer or "required"
    )
    if "interrupt" in kwargs:
        ctx.interrupt = kwargs.pop("interrupt")
    request = MigrateRequest(kwargs.pop("from_version", "v0"), dry_run, yes)
    done = migrate.run(ctx, request, **kwargs)
    DATA.validate(done.data)
    if done.plan is not None:
        PLAN.validate(done.plan)
    return done, fs, ctx


def codes(done) -> list[str]:
    return sorted(d.code for d in done.diagnostics)


def no_write(fs) -> bool:
    return not (fs.written or fs.removed or fs.removed_dirs or fs.made_dirs)


def code_of(done) -> int:
    return exit_code(done.diagnostics, done.signal)


@pytest.mark.req("PK-MIG-001", "PK-MIG-007", "PK-MIG-025", "PK-MIG-013")
@pytest.mark.parametrize("name", NAMES)
def test_every_corpus_yields_its_golden_tree_and_diagnostics(name: str) -> None:
    before = tree(name)
    done, fs, _ = run(name, yes=True)
    assert shape(done.diagnostics) == golden_diagnostics(name)
    if name in WITH_TREE:
        assert working_tree(fs) == tree(name, "expected")
        assert code_of(done) == 0 and done.changes
        changed = {c["path"]: c["action"] for c in done.changes}
        assert list(done.changes) == done.plan["changes"]
        assert list(changed) == sorted(changed)
        after = working_tree(fs)
        for path in set(before) | set(after):
            if path not in changed:
                assert before.get(path) == after.get(path), path
        assert not [
            d for d in fs.dirs if not fs.list_dir(d) and "context/" in d
        ]
    else:
        assert working_tree(fs) == before and no_write(fs)
        assert code_of(done) == 1 and done.changes == ()
        assert outcome(1, False) == "failed"
    assert not [
        p for p in fs.files if "tmp" in p or ".bak" in p or "backup" in p
    ]


@pytest.mark.req("PK-MIG-003", "PK-CLI-004", "PK-CLI-052")
@pytest.mark.parametrize("name", NAMES)
@pytest.mark.parametrize("mode", ["client", "server"])
def test_dry_runs_write_nothing(name: str, mode: str) -> None:
    done, fs, ctx = run(name, dry_run=mode)
    assert no_write(fs) and working_tree(fs) == tree(name)
    assert done.changes == () and ctx.confirmer.asked == 0
    assert shape(done.diagnostics) == golden_diagnostics(name)
    assert code_of(done) == (0 if name in WITH_TREE else 1)
    if name != "unsupported-release":
        assert ctx.confirmer.presented[0][1] is True
        assert ctx.confirmer.notes[0][1] is True
    else:
        assert done.plan is None and ctx.confirmer.presented == []
        assert done.data["items"] == [] and done.data["untouched"] == []
        assert done.data["source"] == {"v0Release": "v0.7.0"}


@pytest.mark.req("PK-MIG-022", "PK-MIG-026", "PK-MIG-010")
def test_analysis_data_of_the_v2_corpus() -> None:
    done, _, _ = run("v0.28-v2", dry_run="client")
    data = done.data
    assert data["mode"] == "v0" and data["source"] == {"v0Release": "v0.28.8"}
    assert [
        (i["sourceKind"], i["targetKind"], i["status"]) for i in data["items"]
    ] == [
        ("Artifact", "ProcessSpecification", "convertible"),
        ("DecisionRecord", "DecisionRecord", "convertible"),
        ("Skill", "Skill", "convertible"),
        ("Skill", "Skill", "convertible"),
    ]
    assert data["untouched"] == [
        {"kind": "LogEntry", "count": 1},
        {"kind": "Note", "count": 1},
        {"kind": "WorkItem", "count": 1},
    ]
    skill = data["items"][2]
    assert skill["sourceId"] == "SKILL-decision-record"
    assert skill["targetName"] == "decision-record"
    assert skill["targetPaths"] == [
        "context/skills/decision-record/SKILL.md",
        "context/skills/decision-record/assets/decisionrecord.yaml",
        "context/skills/decision-record/skill.json",
    ]
    plan = {c["path"]: c["action"] for c in done.plan["changes"]}
    for item in data["items"]:
        assert all(plan[p] == "delete" for p in item["sourcePaths"])
        assert all(plan[p] == "create" for p in item["targetPaths"])
    assert len(plan) == 12 and done.plan["confirmationRequired"] is True
    assert not any(
        "/logs/" in p or "/notes/" in p or "/workitems/" in p for p in plan
    )
    assert not any("/templates/" in p for p in plan)


@pytest.mark.req("PK-MIG-026", "PK-MIG-007")
@pytest.mark.parametrize("name", NAMES[:5])
def test_every_member_of_every_source_has_a_field_entry(name: str) -> None:
    done, fs, ctx = run(name, dry_run="client")
    assert done.data["items"]
    for item in done.data["items"]:
        text = fs.files[f"/repo/{item['sourcePaths'][0]}"].decode()
        md = [p for p in item["sourcePaths"] if p.endswith(".md")]
        if item["sourceKind"] == "Skill":
            text = fs.files[
                "/repo/" + next(p for p in md if p.endswith("/SKILL.md"))
            ].decode()
        raw = text.split("\n---\n")[0][4:] + "\n"
        front = parse_yaml(raw, ctx.settings.limits)
        wanted = {"body"}
        for key, value in front.items():
            if key in ("metadata", "spec") and isinstance(value, dict):
                if key == "spec" and item["sourceKind"] == "Skill":
                    wanted.add("/spec")
                    continue
                for inner, deep in value.items():
                    if (
                        item["sourceKind"] == "Skill"
                        and key == "metadata"
                        and inner == "processkit"
                    ):
                        wanted |= {f"/metadata/processkit/{k}" for k in deep}
                    else:
                        wanted.add(f"/{key}/{inner}")
            else:
                wanted.add(f"/{key}")
        found = {f["source"] for f in item["fields"]}
        assert wanted <= found, (item["sourceId"], wanted - found)
        for entry in item["fields"]:
            assert entry["treatment"] in (
                "mapped",
                "annotated",
                "kept",
                "supplement",
            )
        keys = [
            (f["source"], f["target"] is not None, f["target"] or "")
            for f in item["fields"]
        ]
        assert keys == sorted(keys) and len(set(keys)) == len(keys)


@pytest.mark.req("PK-MIG-005", "PK-MIG-017")
def test_unknown_fields_are_reported_per_field() -> None:
    done, _, _ = run("unknown-fields", dry_run="client")
    records = [
        i for i in done.data["items"] if i["sourceKind"] == "DecisionRecord"
    ]
    key = "v0.processkit.projectious.work/spec/related"
    assert {
        "source": "/spec/related",
        "treatment": "annotated",
        "target": key,
    } in records[0]["fields"]
    assert [r["status"] for r in records] == ["convertible", "blocked"]
    action = next(d for d in done.diagnostics if d.is_error)
    assert action.pointer == "/spec/research_notes"
    assert "Measurement" not in json.dumps(action.to_json())
    paths = {c["path"] for c in done.plan["changes"]}
    assert records[0]["targetPaths"][0] in paths
    assert not set(records[1]["sourcePaths"]) & paths


@pytest.mark.req("PK-CLI-034", "PK-MIG-001")
def test_confirmation_is_always_required() -> None:
    done, fs, ctx = run("v0.24-nested")
    assert "cli.confirmation-required" in codes(done)
    assert code_of(done) == 4 and no_write(fs) and ctx.confirmer.asked == 1
    assert ctx.confirmer.events == ["note"] and ctx.confirmer.presented
    lines = ctx.confirmer.notes[0][0]
    assert lines[0] == "Migration from v0 (no provenance marker):"
    assert "  convert Skill SKILL-release-notes -> Skill/release-notes" in lines
    assert lines[-1] == "Untouched v0 items: LogEntry 1, Note 1, WorkItem 1"
    done, fs, _ = run("v0.24-nested", answer=DECLINED)
    assert "cli.confirmation-declined" in codes(done) and no_write(fs)
    done, fs, ctx = run("v0.24-nested", answer=CONFIRMED)
    assert code_of(done) == 0 and len(done.changes) == 12
    assert working_tree(fs) == tree("v0.24-nested", "expected")
    assert ctx.confirmer.presented[0][1] is False


@pytest.mark.req("PK-MIG-004", "PK-CLI-036", "PK-CLI-052")
def test_an_uncommitted_target_refuses() -> None:
    def dirty():
        fs, git = memory("v0.24-nested")
        fs.put(f"/repo/{SKILL}", "#!/bin/sh\nedited\n")
        git.unstaged.add(SKILL)
        git.untracked.add("notes.txt")
        fs.put("/repo/notes.txt", "mine")
        return fs, git

    done, fs, _ = run(dirty(), dry_run="client")
    found = [
        d for d in done.diagnostics if d.code == "storage.target-not-committed"
    ]
    assert [(d.file, d.severity) for d in found] == [(SKILL, "warning")]
    assert code_of(done) == 0 and no_write(fs)
    for mode, yes in (("server", False), ("none", True)):
        done, fs, _ = run(dirty(), dry_run=mode, yes=yes)
        found = [d for d in done.diagnostics if d.is_error]
        assert [(d.code, d.file, d.category) for d in found] == [
            ("storage.target-not-committed", SKILL, "refused")
        ]
        assert code_of(done) == 4 and outcome(4, False) == "refused"
        assert no_write(fs) and done.changes == ()
    fs, git = dirty()
    git.unstaged.clear()
    done, fs, _ = run((fs, git), yes=True)
    assert code_of(done) == 0 and fs.files["/repo/notes.txt"] == b"mine"
    assert (
        fs.files["/repo/context/skills/release-notes/scripts/collect.sh"]
        == b"#!/bin/sh\nedited\n"
    )


@pytest.mark.req("PK-MIG-021", "PK-MIG-020", "PK-MIG-006")
def test_a_manual_action_blocks_everything_but_the_plan() -> None:
    fs, git = memory("manual-actions")
    git.unstaged.add(
        "context/decisions/DEC-20260905_1300-CalmOtter-keep-changelog.md"
    )
    done, fs, ctx = run((fs, git), yes=True)
    assert code_of(done) == 1 and no_write(fs) and ctx.confirmer.asked == 0
    assert "storage.target-not-committed" not in codes(done)
    assert ctx.confirmer.presented[0][1] is False
    paths = {c["path"]: c["action"] for c in done.plan["changes"]}
    d = "context/decisions/"
    assert paths == {
        d + "DEC-20260905_1300-CalmOtter-keep-changelog.md": "delete",
        d + "dec-20260905-1300-calmotter-keep-changelog.md": "create",
        "context/skills/event-log/SKILL.md": "create",
        "context/skills/event-log/skill.json": "create",
        "context/skills/process/event-log/SKILL.md": "delete",
    }
    for made in done.diagnostics:
        assert made.severity == "error" and made.category == "validation"
        assert made.scope == "item" and made.fix and made.file
        assert made.next_action == "fix-content"
    status = {i["sourceId"]: i["status"] for i in done.data["items"]}
    assert status == {
        "DEC-20260901_0900-AmberWolf-review-every-change": "blocked",
        "DEC-20260903_1100-QuietFox-use-trunk": "blocked",
        "DEC-20260903_1100-QuietFox-use_trunk": "blocked",
        "DEC-20260905_1300-CalmOtter-keep-changelog": "convertible",
        "PROC-code-review": "blocked",
        "SKILL-code-review": "blocked",
        "SKILL-event-log": "convertible",
    }
    invalid = [
        d
        for d in done.diagnostics
        if d.code == "migration.converted-item-invalid"
    ]
    assert {d.constraint for d in invalid} == {"content-kinds.missing-field"}
    assert invalid[0].evidence == {
        "targetKind": "ProcessSpecification",
        "targetPath": "context/processes/code-review.json",
    }
    done, fs, _ = run((fs, git), dry_run="client")
    assert "storage.target-not-committed" in codes(done)
    assert code_of(done) == 1 and no_write(fs)


@pytest.mark.req("PK-MIG-015", "PK-MIG-021")
def test_a_supplement_resolves_the_manual_actions() -> None:
    fs, git = memory("manual-actions")
    d = "/repo/context/decisions/"

    def edit(path: str, old: str, new: str) -> None:
        text = fs.files[path].decode()
        assert old in text
        fs.put(path, text.replace(old, new))

    edit(
        "/repo/context/processes/PROC-code-review.md",
        "  definition_of_done: The change is approved or sent back.\n",
        "  definition_of_done: The change is approved or sent back.\n"
        "  v1:\n    spec:\n      status: active\n      owner: Leads\n"
        "      workItemType: review\n      stateMachine:\n"
        "        initial: done\n        states:\n          - id: done\n"
        "            title: Done\n            terminal: true\n"
        "        transitions: []\n",
    )
    edit(
        d + "DEC-20260901_0900-AmberWolf-review-every-change.md",
        "  v1:\n    triggers:\n",
        "  v1:\n    spec:\n     triggers:\n",
    )
    fs.remove(d + "DEC-20260902_1000-RustyGate-broken.md")
    fs.remove(
        "/repo/context/artifacts/ART-20260904_1200-ModelSpec-small-model.md"
    )
    edit(
        d + "DEC-20260903_1100-QuietFox-use_trunk.md",
        "  v1:\n    spec:\n",
        "  v1:\n    name: use-one-trunk\n    spec:\n",
    )
    edit("/repo/context/skills/process/code-review/SKILL.md", "/v3", "/v1")
    commit(fs, git)
    done, fs, _ = run((fs, git), yes=True)
    assert done.diagnostics == () and code_of(done) == 0
    process = json.loads(fs.files["/repo/context/processes/code-review.json"])
    assert set(process["spec"]) == {
        "owner",
        "stateMachine",
        "status",
        "summary",
        "title",
        "triggers",
        "version",
        "workItemType",
    }
    assert process["spec"]["owner"] == "Leads"
    assert "/repo/context/decisions/use-one-trunk.md" in fs.files
    assert not [p for p in fs.files if "/DEC-" in p or "/PROC-" in p]


@pytest.mark.req("PK-MIG-023", "PK-CLI-034")
def test_a_second_run_has_nothing_to_migrate() -> None:
    for name in WITH_TREE:
        done, fs, ctx = run(name, yes=True)
        git = ctx.git
        fs.written.clear(), fs.removed.clear()
        fs.removed_dirs.clear(), fs.made_dirs.clear()
        for committed in (False, True):
            if committed:
                commit(fs, git)
            again, fs, ctx = run((fs, git))
            assert "migration.nothing-to-migrate" in codes(again), name
            assert code_of(again) == 0 and no_write(fs)
            assert ctx.confirmer.asked == 0 and ctx.confirmer.presented == []
            assert again.data["items"] == [] and again.changes == ()
            assert again.plan["changes"] == []
            assert again.plan["confirmationRequired"] is False
            info = next(
                d for d in again.diagnostics if d.code.endswith("migrate")
            )
            assert info.severity == "info"
            leftovers = [
                d for d in golden_diagnostics(name) if "leftover" in d["code"]
            ]
            assert (
                shape(d for d in again.diagnostics if d.severity == "warning")[
                    : len(leftovers)
                ]
                == leftovers
            )


@pytest.mark.req("PK-MIG-023")
def test_a_repository_without_v0_content() -> None:
    fs, git = memory("v0.8-flat")
    for path in list(fs.files):
        if "/context/" in path:
            fs.remove(path)
    git.index = {}
    done, fs, _ = run((fs, git), yes=True)
    assert codes(done) == ["migration.nothing-to-migrate"]
    assert done.data["untouched"] == [] and no_write(fs)


@pytest.mark.req("PK-CLI-013", "PK-CLI-035", "PK-MIG-004")
def test_a_source_edited_at_the_prompt_makes_the_plan_stale() -> None:
    fs, git = memory("v0.24-nested")
    confirmer = FakeConfirmer(CONFIRMED)
    confirmer.on_confirm = lambda: fs.put(f"/repo/{SKILL}", "edited")
    done, fs, _ = run((fs, git), confirmer=confirmer)
    assert [(d.code, d.file) for d in done.diagnostics if d.is_error] == [
        ("cli.plan-stale", SKILL)
    ]
    assert code_of(done) == 4 and no_write(fs) and done.changes == ()
    # An untouched history file edited at the prompt does not matter.
    fs, git = memory("v0.24-nested")
    confirmer = FakeConfirmer(CONFIRMED)
    log = "/repo/context/logs/LOG-20260620_1035-MerryWren-decision-recorded.md"
    confirmer.on_confirm = lambda: fs.put(log, "edited")
    done, fs, _ = run((fs, git), confirmer=confirmer)
    assert code_of(done) == 0 and fs.files[log] == b"edited"


@pytest.mark.req("PK-MIG-013", "PK-CLI-029")
def test_failure_and_interrupt_between_writes_and_deletes() -> None:
    fs, git = memory("v0.24-nested")
    fs.fail_write["/repo/context/processes/release.json"] = OSError("disk")
    done, fs, _ = run((fs, git), yes=True)
    assert code_of(done) == 3 and fs.removed == []
    assert [c["action"] for c in done.changes] == ["create"]
    assert done.changes[0]["path"].startswith("context/decisions/dec-")
    for path, data in tree("v0.24-nested").items():
        assert fs.files[f"/repo/{path}"] == data
    done, fs, _ = run(
        "v0.24-nested", yes=True, interrupt=FakeInterrupt(2, after=7)
    )
    assert code_of(done) == 130 and fs.removed == []
    assert [c["action"] for c in done.changes] == ["create"] * 7
    assert sorted(c["path"] for c in done.changes) == sorted(
        p[len("/repo/") :] for p in fs.written
    )


@pytest.mark.req("PK-MIG-009", "PK-MIG-008")
def test_provenance_marker_cases() -> None:
    marker = "/repo/context/.processkit-provenance.toml"
    fs, git = memory("unsupported-release")
    del git.index["context/.processkit-provenance.toml"]
    done, _, _ = run((fs, git), dry_run="client")
    assert code_of(done) == 0 and done.data["source"] == {"v0Release": None}
    assert len(done.data["items"]) == 3
    fs, git = memory("unsupported-release")
    fs.put(marker, "[install\n")
    done, fs, _ = run((fs, git), yes=True)
    assert codes(done) == ["security.malformed-input"]
    assert code_of(done) == 1 and no_write(fs) and done.plan is None
    fs, git = memory("unsupported-release")
    fs.put(marker, '[install]\nprocesskit_version = "0.28.4"\n')
    done, fs, _ = run((fs, git), yes=True)
    assert codes(done) == ["migration.unsupported-v0-release"]
    assert done.data["source"] == {"v0Release": None}
    fs, git = memory("unsupported-release")
    data = fs.files.pop(marker)
    fs.put("/elsewhere.toml", data.replace(b"v0.7.0", b"v0.20.0"))
    fs.link(marker, "/elsewhere.toml")
    done, fs, _ = run((fs, git), yes=True)
    assert code_of(done) == 1 and no_write(fs)
    assert done.data["source"] == {"v0Release": None}


@pytest.mark.req("PK-MIG-008", "PK-STORE-013", "PK-SEC-001")
def test_v0_content_is_never_read_through_a_link() -> None:
    fs, git = memory("v0.24-nested")
    source = (
        "/repo/context/decisions/DEC-20260620_1030-MerryWren-squash-merge.md"
    )
    fs.put(
        "/outside/secret.md", fs.files.pop(source).replace(b"merge", b"SECRET")
    )
    fs.link(source, "/outside/secret.md")
    done, fs, _ = run((fs, git), dry_run="client")
    text = json.dumps(
        [done.data, done.plan, [d.to_json() for d in done.diagnostics]]
    )
    assert "SECRET" not in text
    assert [(d.code, d.file) for d in done.diagnostics if d.is_error] == [
        ("migration.unreadable-source", source[len("/repo/") :])
    ]
    fs, git = memory("v0.24-nested")
    moved = {p: d for p, d in fs.files.items() if "/context/skills/" in p}
    for path, data in moved.items():
        fs.remove(path)
        fs.put(path.replace("/repo/context/skills", "/outside/skills"), data)
    fs.dirs -= {d for d in fs.dirs if d.startswith("/repo/context/skills")}
    fs.link("/repo/context/skills", "/outside/skills")
    done, fs, _ = run((fs, git), dry_run="server")
    assert not [i for i in done.data["items"] if i["sourceKind"] == "Skill"]
    assert no_write(fs)
    assert "migration.unreadable-source" in codes(done)


@pytest.mark.req("PK-STORE-040")
def test_without_a_readable_index_nothing_is_read() -> None:
    fs, git = memory("v0.8-flat")
    git.fail_tracked = True
    done, fs, _ = run((fs, git), yes=True)
    assert codes(done) == ["storage.not-a-working-copy"]
    assert code_of(done) == 3 and no_write(fs) and done.data["items"] == []


def test_two_runs_are_byte_identical() -> None:
    for name in NAMES:
        one, _, _ = run(name, dry_run="server")
        two, _, _ = run(name, dry_run="server")
        first = json.dumps(
            [one.data, one.plan, [d.to_json() for d in one.diagnostics]],
            sort_keys=True,
        )
        second = json.dumps(
            [two.data, two.plan, [d.to_json() for d in two.diagnostics]],
            sort_keys=True,
        )
        assert first == second


# -- without --from ------------------------------------------------------


@pytest.mark.req("PK-MIG-024", "PK-MIG-023", "PK-COMPAT-003")
def test_content_api_mode_has_nothing_to_rewrite() -> None:
    fs, git = memory("v0.8-flat")
    done, fs, ctx = run((fs, git), from_version=None, yes=True)
    assert codes(done) == ["migration.nothing-to-migrate"]
    assert done.data == {
        "mode": "content-api",
        "source": {"v0Release": None},
        "items": [],
        "untouched": [],
    }
    assert code_of(done) == 0 and no_write(fs) and ctx.confirmer.asked == 0
    assert done.plan["changes"] == [] and done.changes == ()
    migrated, fs, ctx = run("v0.8-flat", yes=True)
    commit(fs, ctx.git)
    done, fs, _ = run((fs, ctx.git), from_version=None)
    assert codes(done) == ["migration.nothing-to-migrate"]


@pytest.mark.req("PK-COMPAT-003", "PK-COMPAT-004", "PK-MIG-024")
def test_a_registered_rewriter_rewrites_explicitly_and_reports() -> None:
    """A synthetic older version: the rewrite runs only through the
    plan, and an unsupported apiVersion is never rewritten."""
    old = "processkit.projectious.work/v1"
    new = "processkit.projectious.work/v1next"
    foreign = "processkit.projectious.work/v0"
    _, fs, ctx = run("v0.8-flat", yes=True)
    commit(fs, ctx.git)
    role = "/repo/context/ontology/roles/developer.json"
    other = "/repo/context/ontology/roles/other.json"
    document = json.loads(fs.files[role])
    document["apiVersion"] = foreign
    document["metadata"]["name"] = "other"
    fs.put(other, json.dumps(document))
    commit(fs, ctx.git)
    before = dict(fs.files)

    def rewrite(doc: dict) -> dict:
        return {**doc, "apiVersion": new}

    kwargs = {"versions": (old, new), "rewriters": {old: rewrite}}
    done, fs, _ = run(
        (fs, ctx.git), from_version=None, dry_run="client", **kwargs
    )
    assert fs.files == before and len(done.plan["changes"]) == 6
    assert all(c["action"] == "replace" for c in done.plan["changes"])
    done, fs, _ = run((fs, ctx.git), from_version=None, **kwargs)
    assert "cli.confirmation-required" in codes(done) and fs.files == before
    done, fs, _ = run((fs, ctx.git), from_version=None, yes=True, **kwargs)
    assert code_of(done) == 0
    assert list(done.changes) == done.plan["changes"]
    assert json.loads(fs.files[role])["apiVersion"] == new
    assert json.loads(fs.files[other])["apiVersion"] == foreign
    record = fs.files[
        "/repo/context/decisions/dec-20260512-1400-calmotter-use-sqlite.md"
    ].decode()
    assert f'"apiVersion": "{new}"' in record
    assert record.endswith("\nThe measurements are in the storage note.\n")
    assert (
        fs.files["/repo/context/skills/event-log/SKILL.md"]
        == before["/repo/context/skills/event-log/SKILL.md"]
    )
    again, fs, _ = run((fs, ctx.git), from_version=None, yes=True, **kwargs)
    assert codes(again) == ["migration.nothing-to-migrate"]


# -- verification round 1 -------------------------------------------------

RECORD = "context/decisions/DEC-20260620_1030-MerryWren-squash-merge.md"


@pytest.mark.req("PK-MIG-013", "PK-CLI-012", "PK-CLI-013")
@pytest.mark.parametrize("path", [RECORD, SKILL])
def test_a_source_changed_between_its_read_and_the_plan_is_stale(
    path: str,
) -> None:
    """F-02: the plan binds the bytes the analysis read. The change is
    committed (Git reports nothing), so only the digest can tell."""
    fs, git = memory("v0.24-nested")
    original = fs.files[f"/repo/{path}"]
    changed = original.replace(b"merge", b"MERGE") + b"\n"
    seen: list[int] = []

    def edit_once(paths) -> None:
        if not seen:
            seen.append(1)
            fs.put(f"/repo/{path}", changed)

    git.on_status = edit_once
    done, fs, _ = run((fs, git), yes=True)
    assert seen == [1]
    assert [(d.code, d.file) for d in done.diagnostics if d.is_error] == [
        ("cli.plan-stale", path)
    ]
    assert code_of(done) == 4 and no_write(fs) and done.changes == ()
    assert fs.files[f"/repo/{path}"] == changed
    bound = {i["path"]: i["digest"] for i in done.plan["inputs"]}
    from processkit.core.kernel.digest import sha256_digest

    assert bound[path] == sha256_digest(original)
    deleted = next(c for c in done.plan["changes"] if c["path"] == path)
    assert deleted["digest_before"] == sha256_digest(original)


@pytest.mark.req("PK-MIG-013")
def test_a_flat_skill_file_changed_after_its_read_is_not_overwritten() -> None:
    fs, git = memory("v0.8-flat")
    path = "context/skills/event-log/SKILL.md"
    seen: list[int] = []

    def edit_once(paths) -> None:
        if not seen:
            seen.append(1)
            fs.put(f"/repo/{path}", fs.files[f"/repo/{path}"] + b"more\n")

    git.on_status = edit_once
    done, fs, _ = run((fs, git), yes=True)
    assert ("cli.plan-stale", path) in [
        (d.code, d.file) for d in done.diagnostics
    ]
    assert no_write(fs) and fs.files[f"/repo/{path}"].endswith(b"more\n")


@pytest.mark.req("PK-MIG-005", "PK-MIG-016", "PK-MIG-017")
@pytest.mark.parametrize(
    "literal",
    ["12345678901234567890", "9007199254740993", "0.12345678901234567891"],
)
def test_a_number_that_would_change_blocks_the_item(literal: str) -> None:
    """F-01: no run succeeds with an altered value."""
    fs, git = memory("v0.24-nested")
    text = fs.files[f"/repo/{RECORD}"].decode()
    fs.put(
        f"/repo/{RECORD}",
        text.replace("  v1:\n", f"  build_number: {literal}\n  v1:\n"),
    )
    done, fs, _ = run((fs, git), yes=True)
    errors = [d for d in done.diagnostics if d.is_error]
    assert [(d.code, d.file, d.pointer) for d in errors] == [
        ("migration.field-not-preservable", RECORD, "/spec/build_number")
    ]
    assert code_of(done) == 1 and no_write(fs)
    # Quoted as a string, the value is preserved exactly.
    fs.put(
        f"/repo/{RECORD}",
        text.replace("  v1:\n", f'  build_number: "{literal}"\n  v1:\n'),
    )
    done, fs, _ = run((fs, git), yes=True)
    assert code_of(done) == 0
    target = (
        "/repo/context/decisions/dec-20260620-1030-merrywren-squash-merge.md"
    )
    front = json.loads(fs.files[target].decode()[8:].split("\n---\n")[0])
    key = "v0.processkit.projectious.work/spec/build_number"
    assert front["metadata"]["annotations"][key] == f'"{literal}"'


@pytest.mark.req("PK-MIG-019", "PK-CLI-052")
def test_an_obstructed_target_is_a_manual_action_at_planning() -> None:
    """F-05: found before confirmation, also with --dry-run=server."""

    def blocked_by(arrange) -> None:
        for mode in ("server", "none"):
            fs, git = memory("v0.24-nested")
            arrange(fs, git)
            done, fs, _ = run((fs, git), dry_run=mode, yes=True)
            errors = [(d.code, d.file) for d in done.diagnostics if d.is_error]
            assert errors == [
                (
                    "migration.target-conflict",
                    "context/skills/process/release-notes/SKILL.md",
                )
            ], mode
            assert code_of(done) == 1 and no_write(fs)
            status = {i["sourceId"]: i["status"] for i in done.data["items"]}
            assert status["SKILL-release-notes"] == "blocked"
            assert status["SKILL-changelog"] == "convertible"

    # An untracked file where the skill directory has to be.
    blocked_by(
        lambda fs, git: fs.put("/repo/context/skills/release-notes", "x")
    )
    # A link there.
    blocked_by(
        lambda fs, git: fs.link("/repo/context/skills/release-notes", "/else")
    )
    # A nested repository at the target skill directory.
    blocked_by(
        lambda fs, git: fs.put(
            "/repo/context/skills/release-notes/.git", "gitdir: x"
        )
    )
    # An untracked file at a target path itself.
    blocked_by(
        lambda fs, git: fs.put(
            "/repo/context/skills/release-notes/skill.json", "{}"
        )
    )


@pytest.mark.req("PK-MIG-008", "PK-STORE-056")
def test_an_unmerged_index_entry_is_named() -> None:
    """F-06: the cause is reported, not 'no working copy'."""
    from processkit.core.ports import UnmergedIndex

    fs, git = memory("v0.24-nested")

    def unmerged(root, prefix):
        raise UnmergedIndex(RECORD)

    git.tracked = unmerged
    done, fs, _ = run((fs, git), yes=True)
    assert [(d.code, d.file) for d in done.diagnostics] == [
        ("storage.target-not-committed", RECORD)
    ]
    assert code_of(done) == 4 and no_write(fs) and done.plan is None


@pytest.mark.req("PK-MIG-009", "PK-STORE-013")
def test_a_marker_that_is_a_link_or_special_file_is_named() -> None:
    marker = "context/.processkit-provenance.toml"
    fs, git = memory("v0.28-v2")
    data = fs.files.pop(f"/repo/{marker}")
    fs.put("/elsewhere.toml", data)
    fs.link(f"/repo/{marker}", "/elsewhere.toml")
    done, fs, _ = run((fs, git), yes=True)
    assert [(d.code, d.file) for d in done.diagnostics] == [
        ("storage.symlink-escape", marker)
    ]
    assert "invalid" not in done.diagnostics[0].message.lower()
    assert code_of(done) != 0 and no_write(fs) and done.plan is None
    fs, git = memory("v0.28-v2")
    fs.remove(f"/repo/{marker}")
    fs.special(f"/repo/{marker}")
    done, fs, _ = run((fs, git), yes=True)
    assert codes(done) == ["storage.special-file"] and no_write(fs)


# -- PK1-P8 FU-10 (PK1-P7 verification round 2, R-02) -------------------

HISTORY = "context/logs/LOG-20260620_1030-MerryWren-note.md"
NOT_COMMITTED = "storage.target-not-committed"


def conflicted(name: str, path: str, with_entries: bool = True):
    """A corpus whose index holds an unmerged entry at ``path``."""
    from processkit.core.ports import TrackedFile, UnmergedIndex

    fs, git = memory(name)
    if path not in git.index:
        fs.put(f"/repo/{path}", "<<<<<<< ours\n=======\n>>>>>>> theirs\n")
        git.index[path] = "100644"
    git.unstaged.add(path)
    entries = tuple(
        TrackedFile(item, mode) for item, mode in sorted(git.index.items())
    )

    def unmerged(root, prefix):
        raise UnmergedIndex(path, entries if with_entries else None)

    git.tracked = unmerged
    return fs, git


def unchanged_but_text(made, code: str, path: str, severity: str) -> None:
    """Only ``message`` and ``fix`` differ from the plain diagnostic."""
    plain = S.catalog.make(code, file=path, path=path, severity=severity)
    drop = ("message", "fix")
    left = {k: v for k, v in made.to_json().items() if k not in drop}
    right = {k: v for k, v in plain.to_json().items() if k not in drop}
    assert left == right
    assert set(made.to_json()) == set(plain.to_json())


@pytest.mark.req("PK-CLI-036", "PK-CLI-052", "PK-MIG-004")
def test_fu10_a_client_dry_run_warns_about_an_unmerged_history_file() -> None:
    plain, _, _ = run("v0.24-nested", dry_run="client")
    done, fs, _ = run(conflicted("v0.24-nested", HISTORY), dry_run="client")
    added = [d for d in done.diagnostics if d not in plain.diagnostics]
    assert [(d.code, d.severity, d.file) for d in added] == [
        (NOT_COMMITTED, "warning", HISTORY)
    ]
    unchanged_but_text(added[0], NOT_COMMITTED, HISTORY, "warning")
    # The analysis is the one of the same tree without the conflict.
    assert done.data == plain.data and done.plan == plain.plan
    assert code_of(done) == code_of(plain) == 0 and no_write(fs)
    # The history file is no plan target, and the text does not say so.
    assert HISTORY not in {c["path"] for c in done.plan["changes"]}
    assert "target" not in added[0].message.lower()
    assert "conflict" in added[0].message.lower()


@pytest.mark.req("PK-CLI-036", "PK-CLI-052")
def test_fu10_an_unmerged_source_is_reported_once() -> None:
    """The conflicted file is also a delete target: the committed-target
    check of the pipeline finds it too; one diagnostic names it."""
    done, fs, _ = run(conflicted("v0.24-nested", RECORD), dry_run="client")
    named = [d for d in done.diagnostics if d.file == RECORD]
    assert [(d.code, d.severity) for d in named] == [(NOT_COMMITTED, "warning")]
    assert not [d for d in done.diagnostics if d.is_error] and no_write(fs)


@pytest.mark.req("PK-CLI-036", "PK-MIG-008", "PK-STORE-056")
@pytest.mark.parametrize("mode", ["none", "server"])
def test_fu10_outside_a_client_dry_run_the_refusal_stays(mode: str) -> None:
    for path in (HISTORY, RECORD):
        repo = conflicted("v0.24-nested", path)
        done, fs, _ = run(repo, dry_run=mode, yes=True)
        assert [(d.code, d.severity, d.file) for d in done.diagnostics] == [
            (NOT_COMMITTED, "error", path)
        ]
        unchanged_but_text(done.diagnostics[0], NOT_COMMITTED, path, "error")
        assert code_of(done) == 4 and no_write(fs) and done.plan is None
        assert "target" not in done.diagnostics[0].message.lower()


@pytest.mark.req("PK-MIG-008")
def test_fu10_an_index_that_cannot_be_listed_is_refused_in_every_mode() -> None:
    repo = conflicted("v0.24-nested", HISTORY, with_entries=False)
    done, fs, _ = run(repo, dry_run="client")
    assert [(d.code, d.severity) for d in done.diagnostics] == [
        (NOT_COMMITTED, "error")
    ]
    assert code_of(done) == 4 and no_write(fs) and done.plan is None


@pytest.mark.req("PK-MIG-009", "PK-STORE-013")
def test_fu10_a_marker_replaced_by_a_directory_is_named_as_such() -> None:
    marker = "context/.processkit-provenance.toml"
    fs, git = memory("v0.28-v2")
    fs.remove(f"/repo/{marker}")
    fs.mkdir(f"/repo/{marker}")
    done, fs, _ = run((fs, git), yes=True)
    assert [(d.code, d.file) for d in done.diagnostics] == [
        ("storage.special-file", marker)
    ]
    made = done.diagnostics[0]
    unchanged_but_text(made, "storage.special-file", marker, "error")
    assert "or directory" not in made.message
    assert "tracked" in made.message and no_write(fs)


def test_messages_have_no_doubled_full_stop() -> None:
    for name in NAMES:
        done, _, _ = run(name, dry_run="client")
        for made in done.diagnostics:
            assert ".." not in made.message, made.message
            assert "?" not in made.message, made.message
