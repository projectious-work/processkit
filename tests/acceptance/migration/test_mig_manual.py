"""v0-migration@v1 journey 6: unsupported or ambiguous values become
blocking manual actions; a v1 supplement resolves them (PK-MIG-006,
PK-MIG-011, PK-MIG-015, PK-MIG-018 to PK-MIG-021)."""

from __future__ import annotations

import os

import helpers_migration as m
import helpers_part1 as h1
import helpers_part2 as h2
import pytest

DECISIONS = "context/decisions"
PROC = f"context/processes/{m.PROC_ID}.md"
PROC_TARGET = f"context/processes/{m.PROC_NAME}.json"
BAD_SUPPLEMENT = f"{DECISIONS}/DEC-20260601_0000-Supplement.md"
BROKEN = f"{DECISIONS}/DEC-20260602_0000-Broken.md"
# Both ids give the name dec-same-name. Neither source path equals
# the target path after case folding (interim reading E-06), so the
# shared target is the only reason for the conflict.
SAME_A = f"{DECISIONS}/DEC-Same_Name.md"
SAME_B = f"{DECISIONS}/DEC-Same.Name.md"
GOOD = f"{DECISIONS}/DEC-20260603_0000-Good.md"
GOOD_TARGET = f"{DECISIONS}/dec-20260603-0000-good.md"
SKILL_V3 = "context/skills/processkit/event-log/SKILL.md"
SKILL_OK = "context/skills/processkit/index-management/SKILL.md"
V3 = "processkit.projectious.work/v3"
BROKEN_TEXT = "---\nkind: DecisionRecord\nmetadata: [unclosed\n---\n"
REQUIRED = ("status", "owner", "workItemType", "stateMachine")


def _files() -> dict[str, str]:
    return {
        PROC: m.process_text(supplement=None, meta=m.LABELS_LINE),
        BAD_SUPPLEMENT: m.simple_dec(
            "DEC-20260601_0000-Supplement",
            supplement={"spec": {"triggers": ["Reading it"]},
                        "unknownMember": 1}),
        BROKEN: BROKEN_TEXT,
        SAME_A: m.simple_dec("DEC-Same_Name", api=m.V0_V1),
        SAME_B: m.simple_dec("DEC-Same.Name", api=m.V0_V1),
        GOOD: m.simple_dec("DEC-20260603_0000-Good", api=m.V0_V1),
        SKILL_V3: m.skill_text(m.SKILL_EVENT, V3),
        SKILL_OK: m.skill_text(m.SKILL_INDEX, m.V0_V1),
        "context/logs/LOG-20260409_2102-QuietLake.md": m.history_text(
            "LogEntry", "LOG-20260409_2102-QuietLake", m.V0_V1),
    }


@pytest.fixture
def manual(cli, git, repo):
    """Journey 6 state."""
    return m.minimal(cli, git, repo, _files(), release="v0.24.0")


def _expected_errors() -> list[tuple]:
    return sorted(
        [(m.ITEM_INVALID, PROC)] * len(REQUIRED) + [
            (m.INVALID_SUPPLEMENT, BAD_SUPPLEMENT),
            (m.UNREADABLE_SOURCE, BROKEN),
            (m.TARGET_CONFLICT, SAME_A),
            (m.TARGET_CONFLICT, SAME_B),
            (m.UNSUPPORTED_SOURCE, SKILL_V3),
        ])


@pytest.mark.req("PK-MIG-006", "PK-MIG-011", "PK-MIG-015", "PK-MIG-018",
                 "PK-MIG-019", "PK-MIG-020", "PK-MIG-021",
                 "v0-migration/J6")
def test_dry_run_reports_every_manual_action(cli, manual):
    before = m.snapshot(manual)
    env = m.result(m.migrate(cli, manual, "--dry-run"), rc=1)
    assert m.errors(env) == _expected_errors()
    for code, file in set(_expected_errors()):
        m.manual_action(env, code, file)
    assert env["changes"] == []
    assert m.snapshot(manual) == before


@pytest.mark.req("PK-MIG-018", "PK-MIG-020", "v0-migration/J6")
def test_each_missing_required_field_is_one_manual_action(cli, manual):
    env = m.result(m.migrate(cli, manual, "--dry-run"), rc=1)
    found = m.diags(env, m.ITEM_INVALID, PROC)
    assert len(found) == len(REQUIRED)
    for d in found:
        assert d["evidence"]["targetKind"] == "ProcessSpecification"
        assert d["evidence"]["targetPath"] == PROC_TARGET
        assert d.get("constraint"), d
        assert "pointer" in d, d
    assert sorted(d["pointer"] for d in found) == sorted(
        f"/spec/{name}" for name in REQUIRED)


@pytest.mark.req("PK-MIG-020", "PK-MIG-021", "PK-MIG-022",
                 "v0-migration/J6")
def test_affected_items_are_blocked_and_the_rest_is_planned(
        cli, manual):
    env = m.result(m.migrate(cli, manual, "--dry-run"), rc=1)
    data = env["data"]
    for path in (PROC, BAD_SUPPLEMENT, SAME_A, SAME_B, SKILL_V3):
        assert m.item(data, path)["status"] == "blocked", path
    for path in (GOOD, SKILL_OK):
        assert m.item(data, path)["status"] == "convertible", path
    planned = m.by_action(env["plan"]["changes"])
    assert GOOD_TARGET in planned["create"]
    assert GOOD in planned["delete"]
    assert f"context/skills/{m.SKILL_INDEX}/skill.json" in (
        planned["create"])
    listed = set(planned["create"]) | set(planned["delete"])
    for path in (PROC, PROC_TARGET, BAD_SUPPLEMENT, BROKEN, SAME_A,
                 SAME_B, f"{DECISIONS}/dec-same-name.md", SKILL_V3,
                 f"context/skills/{m.SKILL_EVENT}/skill.json"):
        assert path not in listed, path


@pytest.mark.req("PK-MIG-006", "PK-MIG-021", "v0-migration/J6")
@pytest.mark.parametrize("args", [("--yes",), (), ("--dry-run=server",)])
def test_open_manual_action_fails_without_confirmation_or_write(
        cli, manual, args):
    before = m.snapshot(manual)
    env = m.result(m.migrate(cli, manual, *args), rc=1)
    assert env["outcome"] == "failed"
    assert env["changes"] == []
    assert m.errors(env) == _expected_errors()
    assert not m.diags(env, "cli.confirmation-required")
    assert m.snapshot(manual) == before
    for path in (GOOD_TARGET, PROC_TARGET,
                 f"context/skills/{m.SKILL_INDEX}/skill.json"):
        assert not (manual / path).exists(), path


@pytest.mark.req("PK-MIG-021", "v0-migration/J6")
def test_open_manual_action_asks_nothing_on_a_terminal(cli, manual):
    before = m.snapshot(manual)
    run = h2.run_pty(cli, "migrate", "--from", "v0", cwd=manual,
                     timeout=30)
    assert not run.timed_out, run.stderr
    assert run.returncode == 1, run.stderr
    assert m.TARGET_CONFLICT in run.stderr
    assert m.snapshot(manual) == before


@pytest.mark.req("PK-MIG-006", "PK-MIG-014", "PK-MIG-015", "PK-MIG-021",
                 "v0-migration/J6")
def test_supplement_and_fixes_resolve_the_manual_actions(
        cli, git, manual):
    files = _files()
    files[PROC] = m.process_text(meta=m.LABELS_LINE)
    files[BAD_SUPPLEMENT] = m.simple_dec("DEC-20260601_0000-Supplement")
    files[SAME_B] = m.simple_dec(
        "DEC-Same.Name", api=m.V0_V1,
        supplement={"name": "dec-same-name-two",
                    "spec": {"triggers": ["Reading the second one"],
                             "applicability": m.EVERYWHERE}})
    files[SKILL_V3] = m.skill_text(m.SKILL_EVENT, m.V0_V2)
    del files[BROKEN]
    (manual / BROKEN).unlink()
    for path, text in files.items():
        h1.write_text(manual / path, text)
    git.commit_all(manual, "resolve manual actions")
    env = m.result(m.migrate(cli, manual, "--yes"), rc=0)
    assert m.errors(env) == []
    assert all(i["status"] == "convertible" for i in env["data"]["items"])
    item = m.read_json(manual / PROC_TARGET)
    expected = m.expected_process()
    expected["metadata"]["labels"] = m.LABELS
    body_key = m.PREFIX + "body"
    item["metadata"]["annotations"].pop(body_key)
    expected["metadata"]["annotations"].pop(body_key)
    assert item == expected
    assert (manual / f"{DECISIONS}/dec-same-name.md").is_file()
    assert (manual / f"{DECISIONS}/dec-same-name-two.md").is_file()
    bad = [d for d in m.validate(cli, manual)["diagnostics"]
           if d["severity"] == "error" and d.get("file") == PROC_TARGET]
    assert bad == []


# --- single manual actions ------------------------------------------------

def _single(cli, git, repo, files: dict, code: str, file: str,
            pointer: str | None = None) -> dict:
    """One blocked source: the code is reported for ``file``, nothing
    is written, and the exit code is 1."""
    m.minimal(cli, git, repo, files)
    before = m.snapshot(repo)
    env = m.result(m.migrate(cli, repo, "--yes"), rc=1)
    action = m.manual_action(env, code, file)
    if pointer is not None:
        assert action.get("pointer") == pointer
    assert env["outcome"] == "failed"
    assert env["changes"] == []
    assert m.snapshot(repo) == before
    return env


ONE = f"{DECISIONS}/DEC-20260601_0000-One.md"


@pytest.mark.req("PK-MIG-015", "PK-MIG-020")
@pytest.mark.parametrize("supplement", [
    {},
    {"spec": {}},
    {"name": "Not A Name", "spec": {"triggers": ["Reading it"]}},
    {"name": "n" * 81},
    {"spec": ["triggers"]},
    "text",
    {"spec": {"triggers": ["Reading it"]}, "metadata": {}},
], ids=["empty", "empty-spec", "bad-name", "long-name", "spec-list",
        "string", "unknown-member"])
def test_supplement_of_another_shape_is_invalid(
        cli, git, repo, supplement):
    text = m.simple_dec("DEC-20260601_0000-One", supplement=supplement)
    env = _single(cli, git, repo, {ONE: text}, m.INVALID_SUPPLEMENT, ONE)
    assert m.item(env["data"], ONE)["status"] == "blocked"


@pytest.mark.req("PK-MIG-015", "PK-MIG-020")
def test_invalid_skill_supplement_is_reported_for_skill_md(
        cli, git, repo):
    path = "context/skills/misc/index-management/SKILL.md"
    text = m.skill_text(m.SKILL_INDEX, supplement={"other": True})
    _single(cli, git, repo, {path: text}, m.INVALID_SUPPLEMENT, path)


@pytest.mark.req("PK-MIG-011", "PK-MIG-020")
@pytest.mark.parametrize("text", [
    "---\nkind: DecisionRecord\nmetadata:\n  id: DEC-x\n",
    "---\nkind: DecisionRecord\nkind: DecisionRecord\n---\n",
    "---\nbase: &a {id: DEC-x}\nmetadata: *a\n---\n",
    b"---\nkind: DecisionRecord\nmetadata:\n  id: DEC-\xff\n---\n",
], ids=["unterminated", "duplicate-key", "anchor", "not-utf8"])
def test_unreadable_front_matter_in_a_converted_directory(
        cli, git, repo, text):
    _single(cli, git, repo, {ONE: text}, m.UNREADABLE_SOURCE, ONE)


@pytest.mark.req("PK-MIG-011", "PK-MIG-020")
@pytest.mark.parametrize("path", [
    "context/processes/PROC-broken.md",
    "context/artifacts/ART-20260601_0000-Broken.md",
    "context/skills/misc/broken/SKILL.md",
])
def test_unreadable_source_in_each_converted_directory(
        cli, git, repo, path):
    _single(cli, git, repo, {path: BROKEN_TEXT}, m.UNREADABLE_SOURCE,
            path)


@pytest.mark.req("PK-MIG-011", "PK-MIG-020")
@pytest.mark.parametrize("api", [V3, "example.org/v1",
                                 "processkit.projectious.work/v0"])
def test_unsupported_api_version_of_a_decision_record(
        cli, git, repo, api):
    text = m.simple_dec("DEC-20260601_0000-One", api=api)
    env = _single(cli, git, repo, {ONE: text}, m.UNSUPPORTED_SOURCE, ONE)
    assert m.item(env["data"], ONE)["status"] == "blocked"


@pytest.mark.req("PK-MIG-011", "PK-MIG-020")
def test_skill_directory_with_a_symbolic_link_is_unsupported(
        cli, git, repo):
    path = "context/skills/misc/index-management/SKILL.md"
    m.minimal(cli, git, repo, {path: m.skill_text(m.SKILL_INDEX)},
              commit=False)
    os.symlink("SKILL.md", repo / "context/skills/misc/index-management"
               / "alias.md")
    git.commit_all(repo, "v0 content with a link")
    before = m.snapshot(repo)
    env = m.result(m.migrate(cli, repo, "--yes"), rc=1)
    m.manual_action(env, m.UNSUPPORTED_SOURCE, path)
    assert m.snapshot(repo) == before


@pytest.mark.req("PK-MIG-019", "PK-MIG-020")
def test_existing_target_that_is_not_a_source_is_a_conflict(
        cli, git, repo):
    target = f"{DECISIONS}/dec-20260601-0000-one.md"
    existing = h1.decision_yaml("dec-20260601-0000-one")
    env = _single(cli, git, repo, {
        ONE: m.simple_dec("DEC-20260601_0000-One"),
        target: existing,
    }, m.TARGET_CONFLICT, ONE)
    assert m.item(env["data"], ONE)["status"] == "blocked"
    assert (repo / target).read_text(encoding="utf-8") == existing


@pytest.mark.req("PK-MIG-019", "PK-MIG-020")
def test_skill_and_process_target_conflicts(cli, git, repo):
    one = "context/skills/alpha/index-management/SKILL.md"
    two = "context/skills/beta/index-management/SKILL.md"
    m.minimal(cli, git, repo, {
        one: m.skill_text(m.SKILL_INDEX),
        two: m.skill_text(m.SKILL_INDEX),
    })
    before = m.snapshot(repo)
    env = m.result(m.migrate(cli, repo, "--yes"), rc=1)
    m.manual_action(env, m.TARGET_CONFLICT, one)
    m.manual_action(env, m.TARGET_CONFLICT, two)
    assert m.snapshot(repo) == before


@pytest.mark.req("PK-MIG-014", "PK-MIG-018", "PK-MIG-015")
def test_name_longer_than_80_blocks_until_the_supplement_names_it(
        cli, git, repo):
    v0_id = "DEC-20260601_0000-" + "Long" * 20
    assert len(m.name_from_id(v0_id)) > 80
    path = f"{DECISIONS}/{v0_id}.md"
    _single(cli, git, repo, {path: m.simple_dec(v0_id)}, m.ITEM_INVALID,
            path)
    h1.write_text(repo / path, m.simple_dec(v0_id, supplement={
        "name": "long-decision",
        "spec": {"triggers": ["Reading it"],
                 "applicability": m.EVERYWHERE}}))
    git.commit_all(repo, "name it")
    env = m.result(m.migrate(cli, repo, "--yes"), rc=0)
    assert m.item(env["data"], path)["targetName"] == "long-decision"
    assert (repo / f"{DECISIONS}/long-decision.md").is_file()


@pytest.mark.req("PK-MIG-006", "PK-MIG-018", "PK-MIG-020")
def test_decision_record_without_triggers_needs_the_supplement(
        cli, git, repo):
    """``spec.triggers`` has no v0 counterpart (supplement only)."""
    text = m.simple_dec("DEC-20260601_0000-One", supplement=None,
                        meta=m.LABELS_LINE)
    env = _single(cli, git, repo, {ONE: text}, m.ITEM_INVALID, ONE,
                  pointer="/spec/triggers")
    found = m.diags(env, m.ITEM_INVALID, ONE)
    assert len(found) == 1
    assert found[0]["evidence"] == {
        "targetKind": "DecisionRecord",
        "targetPath": f"{DECISIONS}/dec-20260601-0000-one.md"}


@pytest.mark.req("PK-MIG-006", "PK-MIG-018", "PK-MIG-020")
def test_artifact_process_definition_without_supplement_is_blocked(
        cli, git, repo):
    path = f"context/artifacts/{m.ART_ID}.md"
    text = m.artifact_text(supplement=None, meta=m.LABELS_LINE)
    env = _single(cli, git, repo, {path: text}, m.ITEM_INVALID, path)
    assert len(m.diags(env, m.ITEM_INVALID, path)) == 5
    entry = m.item(env["data"], path)
    assert entry["targetName"] == m.name_from_id(m.ART_ID)


@pytest.mark.req("PK-MIG-006", "PK-MIG-018")
def test_supplement_with_an_invalid_v1_value_is_validated_with_the_item(
        cli, git, repo):
    text = m.simple_dec("DEC-20260601_0000-One", supplement={
        "spec": {"triggers": ["Reading it"], "status": "approved",
                 "applicability": m.EVERYWHERE}})
    _single(cli, git, repo, {ONE: text}, m.ITEM_INVALID, ONE)
