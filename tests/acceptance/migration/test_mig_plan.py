"""v0-migration@v1 journey 1: analyse and plan without writing; how v0
content is recognized (PK-MIG-003, PK-MIG-008 to PK-MIG-010,
PK-MIG-022) and the dry-run half of cli@v1 for ``migrate``."""

from __future__ import annotations

import helpers_migration as m
import helpers_part1 as h1
import helpers_part2 as h2
import pytest


@pytest.fixture
def v(cli, git, repo):
    """The v0.28 format, committed, clean."""
    return m.build(cli, git, repo, "v0.28")


@pytest.mark.req("PK-MIG-001", "PK-MIG-003", "PK-CLI-004", "PK-CLI-031",
                 "v0-migration/J1")
def test_dry_run_text_prints_plan_to_stdout_and_writes_nothing(
        cli, git, v):
    before = m.snapshot(v.repo)
    res = cli("migrate", "--from", "v0", "--dry-run", cwd=v.repo)
    assert res.returncode == 0, res.stderr
    for names in v.names.values():
        for name in names:
            assert name in res.stdout, name
    for kind in ("LogEntry", "Note", "WorkItem"):
        assert kind in res.stdout, kind
    assert m.snapshot(v.repo) == before
    assert h1.porcelain(git, v.repo) == []


@pytest.mark.req("PK-MIG-001", "PK-MIG-003", "PK-MIG-009", "PK-MIG-010",
                 "PK-MIG-022", "PK-COMPAT-003", "PK-CLI-031",
                 "v0-migration/J1")
def test_dry_run_json_carries_analysis_and_plan(cli, git, v):
    before = m.snapshot(v.repo)
    state = h2.git_state(git, v.repo)
    env = m.result(m.migrate(cli, v.repo, "--dry-run"), rc=0)
    data = env["data"]
    assert data["mode"] == "v0"
    assert data["source"] == {"v0Release": "v0.28.8"}
    assert [i["sourcePaths"] for i in data["items"]] == list(
        v.sources.values())
    for entry in data["items"]:
        assert entry["status"] == "convertible", entry
        assert entry["targetPaths"] == v.targets[entry["sourcePaths"][0]]
    assert data["untouched"] == v.untouched
    actions = m.by_action(env["plan"]["changes"])
    assert actions["create"] == v.planned_creates
    assert actions["delete"] == v.planned_deletes
    assert actions["replace"] == []
    assert env["changes"] == []
    assert m.snapshot(v.repo) == before
    assert h1.porcelain(git, v.repo) == []
    assert h2.git_state(git, v.repo) == state


@pytest.mark.req("PK-MIG-022", "v0-migration/J1")
def test_items_name_kind_id_and_target(cli, v):
    data = m.result(m.migrate(cli, v.repo, "--dry-run"), rc=0)["data"]
    main = m.item(data, v.dec_main)
    assert (main["sourceKind"], main["sourceId"], main["targetKind"],
            main["targetName"]) == (
        "DecisionRecord", m.DEC_MAIN_ID, "DecisionRecord", m.DEC_MAIN)
    proc = m.item(data, v.proc_src)
    assert (proc["sourceKind"], proc["sourceId"], proc["targetKind"],
            proc["targetName"]) == (
        "Artifact", m.ART_ID, "ProcessSpecification", m.ART_NAME)
    skill = m.item(data, v.skill_sources(m.SKILL_EVENT)[0])
    assert (skill["sourceKind"], skill["sourceId"], skill["targetKind"],
            skill["targetName"]) == (
        "Skill", f"SKILL-{m.SKILL_EVENT}", "Skill", m.SKILL_EVENT)
    assert skill["sourcePaths"] == v.skill_sources(m.SKILL_EVENT)


@pytest.mark.req("PK-MIG-022", "PK-MIG-010")
@pytest.mark.parametrize("layout", ["v0.8", "v0.24"])
def test_process_kind_and_legacy_api_version_are_recognized(
        cli, git, repo, layout):
    v = m.build(cli, git, repo, layout)
    data = m.result(m.migrate(cli, repo, "--dry-run"), rc=0)["data"]
    assert data["source"] == {"v0Release": m.LAYOUT_RELEASE[layout]}
    assert [i["sourcePaths"] for i in data["items"]] == list(
        v.sources.values())
    proc = m.item(data, v.proc_src)
    assert (proc["sourceKind"], proc["sourceId"], proc["targetKind"],
            proc["targetName"], proc["status"]) == (
        "Process", m.PROC_ID, "ProcessSpecification", m.PROC_NAME,
        "convertible")
    assert data["untouched"] == v.untouched


@pytest.mark.req("PK-CLI-012", "PK-CLI-034", "v0-migration/J1")
def test_plan_binds_root_release_and_input_digests(cli, v):
    files = m.snapshot(v.repo)
    release = h2.envelope(cli("version", "-o", "json",
                              cwd=v.repo))["data"]["release"]
    plan = m.result(m.migrate(cli, v.repo, "--dry-run"), rc=0)["plan"]
    assert h2.same_path(plan["root"], v.repo)
    assert plan["release"] == release
    assert plan["confirmationRequired"] is True
    inputs = {i["path"]: i["digest"] for i in plan["inputs"]}
    assert list(inputs) == sorted(inputs)
    for path in v.source_files:
        assert inputs.get(path) == m.sha(files[path]), path
    for path in v.planned_creates:
        assert path in inputs and inputs[path] is None, path


@pytest.mark.req("PK-MIG-013", "PK-MIG-003", "PK-STORE-057",
                 "v0-migration/J1")
def test_plan_changes_carry_digests_of_sources_and_copies(cli, v):
    files = m.snapshot(v.repo)
    plan = m.result(m.migrate(cli, v.repo, "--dry-run"), rc=0)["plan"]
    changes = {c["path"]: c for c in plan["changes"]}
    for path in v.planned_deletes:
        assert changes[path]["digest_before"] == m.sha(files[path])
    for name, base in v.skill_dirs.items():
        for source in v.skill_sources(name):
            target = f"context/skills/{name}" + source[len(base):]
            assert changes[target]["digest_after"] == m.sha(
                files[source]), target


@pytest.mark.req("PK-CLI-004", "PK-CLI-052", "PK-CLI-034", "PK-MIG-003")
@pytest.mark.parametrize("mode", ["--dry-run", "--dry-run=client",
                                  "--dry-run=server"])
def test_every_dry_run_mode_plans_without_confirmation_or_write(
        cli, v, mode):
    before = m.snapshot(v.repo)
    env = m.result(m.migrate(cli, v.repo, mode), rc=0)
    assert m.by_action(env["plan"]["changes"])["create"] == (
        v.planned_creates)
    assert env["changes"] == []
    assert env["diagnostics"] == []
    assert m.snapshot(v.repo) == before


@pytest.mark.req("PK-CLI-052", "PK-CLI-031")
def test_dry_run_modes_report_the_same_plan(cli, v):
    plans = [m.result(m.migrate(cli, v.repo, mode), rc=0)["plan"]
             for mode in ("--dry-run", "--dry-run=client",
                          "--dry-run=server")]
    assert plans[0] == plans[1] == plans[2]


@pytest.mark.req("PK-CLI-052")
def test_dry_run_none_runs_the_command(cli, v):
    env = m.result(m.migrate(cli, v.repo, "--dry-run=none", "--yes"),
                   rc=0)
    assert env["changes"] == env["plan"]["changes"]
    assert env["changes"]
    for path in v.planned_deletes:
        assert not (v.repo / path).exists()


@pytest.mark.req("PK-CLI-052")
def test_dry_run_rejects_an_unknown_mode(cli, v):
    before = m.snapshot(v.repo)
    res = cli("migrate", "--from", "v0", "--dry-run=later", cwd=v.repo)
    h2.expect_error(res, "cli.invalid-option-value", 2)
    assert m.snapshot(v.repo) == before


@pytest.mark.req("PK-MIG-008", "v0-migration/J3")
def test_templates_untracked_and_ignored_files_are_not_v0_content(
        cli, git, v):
    (v.repo / ".gitignore").write_text(
        (v.repo / ".gitignore").read_text(encoding="utf-8")
        + "context/**/private/\n", encoding="utf-8")
    git.commit_all(v.repo, "ignore private")
    v.write("context/decisions/DEC-20260601_0000-Untracked-draft.md",
            m.simple_dec("DEC-20260601_0000-Untracked-draft"))
    v.write("context/decisions/private/DEC-20260602_0000-Ignored.md",
            m.simple_dec("DEC-20260602_0000-Ignored"))
    v.write("context/notes/private/NOTE-20260603_0000-Ignored.md",
            m.history_text("Note", "NOTE-20260603_0000-Ignored"))
    v.write("context/notes/NOTE-20260604_0000-Untracked.md",
            m.history_text("Note", "NOTE-20260604_0000-Untracked"))
    env = m.result(m.migrate(cli, v.repo, "--dry-run"), rc=0)
    data = env["data"]
    assert [i["sourcePaths"] for i in data["items"]] == list(
        v.sources.values())
    assert data["untouched"] == v.untouched
    touched = {c["path"] for c in env["plan"]["changes"]}
    assert not {p for p in touched if "/templates/" in p
                or "/private/" in p or "Untracked" in p}


@pytest.mark.req("PK-MIG-008")
def test_v0_content_outside_context_is_not_read(cli, git, repo):
    m.minimal(cli, git, repo, {
        "docs/decisions/DEC-20260601_0000-Elsewhere.md":
            m.simple_dec("DEC-20260601_0000-Elsewhere"),
    })
    env = m.result(m.migrate(cli, repo, "--dry-run"), rc=0)
    assert env["data"]["items"] == []
    assert env["data"]["untouched"] == []
    assert m.diags(env, m.NOTHING)


@pytest.mark.req("PK-MIG-010")
def test_file_without_string_metadata_id_is_not_a_v0_item(
        cli, git, repo):
    numeric = m.simple_dec("DEC-x").replace("  id: DEC-x\n",
                                            "  id: 20260409\n")
    assert numeric != m.simple_dec("DEC-x")
    m.minimal(cli, git, repo, {
        "context/decisions/v1-style.md": h1.decision_yaml("v1-style"),
        "context/decisions/numeric-id.md": numeric,
        "context/logs/LOG-no-id.md": m.doc("kind: LogEntry\n"),
        "context/decisions/DEC-20260601_0000-Real.md":
            m.simple_dec("DEC-20260601_0000-Real", api=m.V0_V1),
    })
    env = m.result(m.migrate(cli, repo, "--dry-run"))
    data = env["data"]
    assert [i["sourcePaths"] for i in data["items"]] == [
        ["context/decisions/DEC-20260601_0000-Real.md"]]
    assert data["untouched"] == []
    touched = {c["path"] for c in env["plan"]["changes"]}
    assert "context/decisions/v1-style.md" not in touched
    assert "context/decisions/numeric-id.md" not in touched


@pytest.mark.req("PK-MIG-010")
def test_skill_needs_processkit_block_with_string_id(cli, git, repo):
    plain = ("---\nname: plain-skill\ndescription: No processkit "
             "block.\n---\n\n# Plain skill\n")
    m.minimal(cli, git, repo, {
        "context/skills/misc/plain-skill/SKILL.md": plain,
        "context/skills/misc/index-management/SKILL.md":
            m.skill_text(m.SKILL_INDEX),
    })
    env = m.result(m.migrate(cli, repo, "--dry-run"))
    assert [i["sourcePaths"] for i in env["data"]["items"]] == [
        ["context/skills/misc/index-management/SKILL.md"]]
    touched = {c["path"] for c in env["plan"]["changes"]}
    assert not {p for p in touched if "plain-skill" in p}


@pytest.mark.req("PK-MIG-010", "PK-MIG-002")
def test_artifact_of_another_kind_is_not_a_process_definition(
        cli, git, v):
    data = m.result(m.migrate(cli, v.repo, "--dry-run"), rc=0)["data"]
    other = "context/artifacts/ART-20260503_1424-ModelSpec-x.md"
    assert not [i for i in data["items"] if other in i["sourcePaths"]]
    assert {"kind": "Artifact", "count": 1} in data["untouched"]


@pytest.mark.req("PK-MIG-009", "v0-migration/J1")
@pytest.mark.parametrize("release", ["v0.8.0", "v0.10.0", "v0.28.8"])
def test_supported_release_marker_is_reported(cli, git, repo, release):
    m.minimal(cli, git, repo, {
        "context/decisions/DEC-20260601_0000-Real.md":
            m.simple_dec("DEC-20260601_0000-Real"),
    }, release=release)
    env = m.result(m.migrate(cli, repo, "--dry-run"), rc=0)
    assert env["data"]["source"] == {"v0Release": release}
    assert len(env["data"]["items"]) == 1


@pytest.mark.req("PK-MIG-009", "v0-migration/J9")
@pytest.mark.parametrize("release", ["v0.7.0", "v0.7.9", "v0.28.9",
                                     "v0.29.0"])
@pytest.mark.parametrize("args", [("--dry-run",), ("--yes",),
                                  ("--dry-run=server",)])
def test_unsupported_release_marker_stops_the_run(
        cli, git, repo, release, args):
    m.minimal(cli, git, repo, {
        "context/decisions/DEC-20260601_0000-Real.md":
            m.simple_dec("DEC-20260601_0000-Real"),
    }, release=release)
    before = m.snapshot(repo)
    env = m.result(m.migrate(cli, repo, *args), rc=1)
    found = m.diags(env, m.UNSUPPORTED_RELEASE)
    assert found
    assert found[0]["severity"] == "error"
    assert found[0]["category"] == "validation"
    assert env.get("changes", []) == []
    assert m.snapshot(repo) == before


@pytest.mark.req("PK-MIG-009")
def test_absent_marker_is_reported_as_null(cli, git, repo):
    m.minimal(cli, git, repo, {
        "context/decisions/DEC-20260601_0000-Real.md":
            m.simple_dec("DEC-20260601_0000-Real"),
    })
    env = m.result(m.migrate(cli, repo, "--dry-run"), rc=0)
    assert env["data"]["source"] == {"v0Release": None}


@pytest.mark.req("PK-MIG-008", "PK-MIG-010")
def test_crlf_source_is_read_as_lf(cli, git, repo):
    text = m.simple_dec("DEC-20260601_0000-Crlf").replace("\n", "\r\n")
    path = "context/decisions/DEC-20260601_0000-Crlf.md"
    m.minimal(cli, git, repo, {path: text.encode("utf-8")})
    data = m.result(m.migrate(cli, repo, "--dry-run"), rc=0)["data"]
    entry = m.item(data, path)
    assert entry["status"] == "convertible"
    assert entry["targetName"] == "dec-20260601-0000-crlf"
