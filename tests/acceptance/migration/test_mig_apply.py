"""v0-migration@v1 journey 2: convert v0 decision records, skills, and
process definitions (PK-MIG-001, PK-MIG-012 to PK-MIG-016, PK-MIG-023)
and the confirmation half of cli@v1 for ``migrate`` (PK-CLI-034)."""

from __future__ import annotations

import helpers_migration as m
import helpers_part1 as h1
import helpers_part2 as h2
import pytest

LAYOUTS = list(m.LAYOUTS)


@pytest.fixture(params=LAYOUTS)
def v(request, cli, git, repo):
    """Each of the three v0 source formats, committed."""
    return m.build(cli, git, repo, request.param)


@pytest.fixture
def v28(cli, git, repo):
    return m.build(cli, git, repo, "v0.28")


# --- confirmation ----------------------------------------------------------

@pytest.mark.req("PK-MIG-001", "PK-CLI-034", "PK-CLI-004", "PK-CLI-031",
                 "PK-CLI-006", "PK-STORE-021", "PK-STORE-040",
                 "v0-migration/J2")
def test_interactive_run_prints_plan_then_writes_after_confirmation(
        cli, git, v):
    before = m.files(v.repo)
    state = h2.git_state(git, v.repo)
    seen = {}

    def at_prompt():
        seen["files"] = m.files(v.repo)

    run = h2.run_pty(cli, "migrate", "--from", "v0", cwd=v.repo,
                     answer="y", before_answer=at_prompt)
    assert not run.timed_out and run.acted, run.stderr
    assert run.returncode == 0, run.stderr
    assert seen["files"] == before, "written before confirmation"
    for path in v.planned_creates:
        assert (v.repo / path).is_file(), path
    for path in v.planned_deletes:
        assert not (v.repo / path).exists(), path
    assert h2.git_state(git, v.repo) == state
    assert git("diff", "--cached", "--name-only", cwd=v.repo) == ""
    changed = sorted(c["path"] for c in m.actual_changes(
        before, m.files(v.repo)))
    assert changed == sorted(v.planned_creates + v.planned_deletes)
    assert h1.porcelain(git, v.repo) == changed


@pytest.mark.req("PK-CLI-034", "PK-CLI-014", "v0-migration/J2")
@pytest.mark.parametrize("answer", ["n", ""])
def test_interactive_run_declined_writes_nothing(cli, v28, answer):
    before = m.files(v28.repo)
    run = h2.run_pty(cli, "migrate", "--from", "v0", cwd=v28.repo,
                     answer=answer)
    assert not run.timed_out and run.acted, run.stderr
    assert run.returncode == 4, run.stderr
    assert "cli.confirmation-declined" in run.stderr
    assert m.files(v28.repo) == before


@pytest.mark.req("PK-CLI-034", "PK-CLI-014", "PK-MIG-001")
def test_non_interactive_run_without_yes_is_refused(cli, v):
    before = m.files(v.repo)
    env = m.result(m.migrate(cli, v.repo), rc=4)
    assert env["outcome"] == "refused"
    found = m.diags(env, "cli.confirmation-required")
    assert found and found[0]["category"] == "refused"
    assert env["changes"] == []
    assert env["plan"]["confirmationRequired"] is True
    assert m.files(v.repo) == before


@pytest.mark.req("PK-CLI-034")
def test_plan_that_only_creates_files_still_needs_confirmation(
        cli, git, repo):
    """Flat v0.8 skills keep their files; the plan only creates
    skill.json."""
    m.minimal(cli, git, repo, {
        "context/skills/index-management/SKILL.md":
            m.skill_text(m.SKILL_INDEX, m.V0_V1),
    })
    before = m.files(repo)
    dry = m.result(m.migrate(cli, repo, "--dry-run"), rc=0)
    assert dry["plan"]["changes"] and all(
        c["action"] == "create" for c in dry["plan"]["changes"])
    assert dry["plan"]["confirmationRequired"] is True
    env = m.result(m.migrate(cli, repo), rc=4)
    assert m.diags(env, "cli.confirmation-required")
    assert m.files(repo) == before


@pytest.mark.req("PK-CLI-013", "PK-CLI-035")
def test_source_changed_after_the_plan_makes_it_stale(cli, v28):
    source = v28.repo / v28.dec_old
    changed = source.read_bytes() + b"\nLate edit.\n"

    def at_prompt():
        source.write_bytes(changed)

    before = m.files(v28.repo)
    run = h2.run_pty(cli, "migrate", "--from", "v0", cwd=v28.repo,
                     answer="y", before_answer=at_prompt)
    assert not run.timed_out and run.acted, run.stderr
    assert run.returncode == 4, run.stderr
    assert "cli.plan-stale" in run.stderr
    before[v28.dec_old] = changed
    assert m.files(v28.repo) == before


# --- apply -----------------------------------------------------------------

@pytest.mark.req("PK-MIG-001", "PK-MIG-013", "PK-COMPAT-003",
                 "PK-CLI-031", "PK-CLI-006", "PK-STORE-021",
                 "PK-STORE-040", "PK-STORE-057", "v0-migration/J2")
def test_yes_applies_the_plan_and_reports_every_change(cli, git, v):
    before = m.files(v.repo)
    state = h2.git_state(git, v.repo)
    env = m.applied(cli, v)
    assert env["outcome"] == "succeeded"
    assert env["changes"] == env["plan"]["changes"]
    assert env["changes"] == m.actual_changes(before, m.files(v.repo))
    actions = m.by_action(env["changes"])
    assert actions["create"] == v.planned_creates
    assert actions["delete"] == v.planned_deletes
    assert actions["replace"] == []
    assert h2.git_state(git, v.repo) == state
    assert h1.temp_files(v.repo) == []


@pytest.mark.req("PK-MIG-012", "PK-MIG-013", "v0-migration/J2")
def test_converted_items_are_at_their_kind_locations(cli, v):
    m.applied(cli, v)
    after = m.files(v.repo)
    for path in v.target_files:
        assert path in after, path
    for path in v.planned_deletes:
        assert path not in after, path
    assert m.empty_dirs(v.repo / "context") == []
    if not v.flat:
        assert not (v.repo / "context/skills/processkit").exists()


@pytest.mark.req("PK-MIG-013")
def test_flat_skill_files_are_not_listed_and_stay_in_place(
        cli, git, repo):
    v = m.build(cli, git, repo, "v0.8")
    before = m.files(repo)
    env = m.applied(cli, v)
    listed = {c["path"] for c in env["plan"]["changes"]}
    for name in v.skill_dirs:
        for path in v.skill_sources(name):
            assert path not in listed, path
            assert m.files(repo)[path] == before[path]
        assert f"context/skills/{name}/skill.json" in listed


@pytest.mark.req("PK-MIG-012", "PK-MIG-014", "PK-MIG-015", "PK-MIG-016",
                 "PK-STORE-049", "v0-migration/J2")
def test_decision_record_front_matter_follows_the_field_mapping(cli, v):
    m.applied(cli, v)
    front, _ = m.read_decision(v.repo / v.dec_main_target)
    assert front == m.expected_dec_main(v.api)
    old, body = m.read_decision(v.repo / v.dec_old_target)
    assert old == m.expected_dec_old(v.api)
    assert body.strip() == ""


@pytest.mark.req("PK-MIG-014", "v0-migration/J2")
def test_decision_record_body_starts_with_the_rationale(cli, v28):
    m.applied(cli, v28)
    _, body = m.read_decision(v28.repo / v28.dec_main_target)
    assert body == m.DEC_MAIN_BODY


@pytest.mark.req("PK-MIG-016", "v0-migration/J2")
def test_unmapped_fields_become_prefixed_annotations(cli, v):
    m.applied(cli, v)
    front, _ = m.read_decision(v.repo / v.dec_main_target)
    notes = front["metadata"]["annotations"]
    assert notes[m.PREFIX + "metadata/id"] == m.jcs(m.DEC_MAIN_ID)
    assert all(k.startswith(m.PREFIX) for k in notes), sorted(notes)
    assert "namespace" not in front["metadata"]


@pytest.mark.req("PK-MIG-012", "PK-MIG-014", "PK-MIG-015", "PK-MIG-016",
                 "PK-STORE-049", "v0-migration/J2")
def test_process_definition_follows_the_field_mapping(cli, v):
    m.applied(cli, v)
    item = m.read_json(v.repo / v.proc_target)
    expected = v.expected_process()
    body_key = m.PREFIX + "body"
    body = item["metadata"]["annotations"].pop(body_key)
    wanted = expected["metadata"]["annotations"].pop(body_key)
    assert item == expected
    assert body.strip() == wanted.strip()


@pytest.mark.req("PK-MIG-012", "PK-MIG-014", "PK-MIG-015", "PK-MIG-016",
                 "PK-STORE-049", "v0-migration/J2")
def test_skill_json_follows_the_field_mapping(cli, v):
    m.applied(cli, v)
    base = v.repo / "context/skills"
    assert m.read_json(base / m.SKILL_EVENT / "skill.json") == (
        m.expected_skill(m.SKILL_EVENT, uses=(m.SKILL_INDEX,)))
    assert m.read_json(base / m.SKILL_INDEX / "skill.json") == (
        m.expected_skill(m.SKILL_INDEX))


@pytest.mark.req("PK-MIG-016", "PK-MIG-012", "v0-migration/J2")
def test_skill_files_are_byte_identical_copies(cli, v):
    before = m.files(v.repo)
    m.applied(cli, v)
    after = m.files(v.repo)
    for name, base in v.skill_dirs.items():
        for source in v.skill_sources(name):
            target = f"context/skills/{name}" + source[len(base):]
            assert after[target] == before[source], target


@pytest.mark.req("PK-MIG-001", "PK-MIG-018", "v0-migration/J2")
def test_converted_items_validate(cli, v):
    m.applied(cli, v)
    env = m.validate(cli, v.repo)
    bad = [d for d in env["diagnostics"] if d["severity"] == "error"
           and d.get("file") in v.target_files]
    assert bad == []
    for path in (v.dec_main_target, v.dec_old_target):
        front, _ = m.read_decision(v.repo / path)
        assert front["apiVersion"] == m.API
    assert m.read_json(v.repo / v.proc_target)["apiVersion"] == m.API


@pytest.mark.req("PK-MIG-001", "v0-migration/J2")
def test_converted_items_are_served_by_get(cli, v):
    m.applied(cli, v)
    for kind, names in v.names.items():
        assert m.listed(cli, v.repo, kind) == names, kind


@pytest.mark.req("PK-MIG-001", "PK-MIG-014", "v0-migration/J2")
def test_converted_items_are_served_by_name_and_described(cli, v28):
    m.applied(cli, v28)
    wanted = [("DecisionRecord", m.DEC_MAIN),
              ("ProcessSpecification", v28.proc_name),
              ("Skill", m.SKILL_EVENT)]
    for kind, name in wanted:
        res = cli("get", kind, name, "-o", "json", cwd=v28.repo)
        env = h2.envelope(res, command="get item", rc=0)
        assert env["data"]["metadata"]["name"] == name
        res = cli("describe", kind, name, "-o", "json", cwd=v28.repo)
        env = h2.envelope(res, command="describe", rc=0)
        assert env["data"]["item"]["metadata"]["name"] == name


@pytest.mark.req("PK-MIG-023", "PK-CLI-034", "v0-migration/J2")
def test_second_run_has_nothing_to_migrate(cli, v):
    m.applied(cli, v)
    after = m.files(v.repo)
    env = m.result(m.migrate(cli, v.repo), rc=0)
    found = m.diags(env, m.NOTHING)
    assert found and found[0]["severity"] == "info"
    assert not m.diags(env, "cli.confirmation-required")
    assert env["data"]["mode"] == "v0"
    assert env["data"]["items"] == []
    assert env.get("changes", []) == []
    assert m.files(v.repo) == after


@pytest.mark.req("PK-MIG-023", "v0-migration/J2")
def test_run_after_commit_is_idempotent(cli, git, v):
    m.applied(cli, v)
    git.commit_all(v.repo, "migrate to v1")
    after = m.files(v.repo)
    for args in (("--yes",), ("--dry-run",), ("--dry-run=server",)):
        env = m.result(m.migrate(cli, v.repo, *args), rc=0)
        assert m.diags(env, m.NOTHING), args
        assert env["data"]["items"] == []
        assert env["data"]["untouched"] == v.untouched
    assert m.files(v.repo) == after
    assert h1.porcelain(git, v.repo) == []


@pytest.mark.req("PK-MIG-023")
def test_nothing_to_migrate_asks_no_confirmation_on_a_terminal(
        cli, git, v28):
    m.applied(cli, v28)
    git.commit_all(v28.repo, "migrate to v1")
    run = h2.run_pty(cli, "migrate", "--from", "v0", cwd=v28.repo,
                     timeout=30)
    assert not run.timed_out, run.stderr
    assert run.returncode == 0, run.stderr
    assert m.NOTHING in run.stderr


@pytest.mark.req("PK-MIG-012")
def test_targets_follow_the_configured_content_directory(
        cli, git, repo):
    """v0 sources are read from context/; targets go to the content
    directory of processkit.toml."""
    v = m.build(cli, git, repo, "v0.28", commit=False)
    h1.set_content_directory(repo, "governance")
    git.commit_all(repo, "v0 content, content directory governance")
    env = m.result(m.migrate(cli, repo, "--yes"), rc=0)
    created = m.by_action(env["changes"])["create"]
    assert created == sorted(
        "governance" + p[len("context"):] for p in v.target_files)
    assert m.by_action(env["changes"])["delete"] == v.source_files
    assert not (repo / "context/decisions").exists()
    assert not (repo / "context/skills").exists()
    for path in v.history:
        assert (repo / path).is_file(), path
    assert m.listed(cli, repo, "DecisionRecord") == (
        v.names["DecisionRecord"])


@pytest.mark.req("PK-MIG-014")
def test_empty_and_null_values_leave_the_v1_field_unset(cli, git, repo):
    path = "context/decisions/DEC-20260601_0000-Empty.md"
    m.minimal(cli, git, repo, {path: m.simple_dec(
        "DEC-20260601_0000-Empty",
        spec="  alternatives: []\n  supersedes: null\n")})
    m.result(m.migrate(cli, repo, "--yes"), rc=0)
    front, _ = m.read_decision(
        repo / "context/decisions/dec-20260601-0000-empty.md")
    assert "alternatives" not in front["spec"]
    assert "supersedes" not in front["spec"]
    notes = front["metadata"]["annotations"]
    assert notes[m.key("/spec/alternatives")] == "[]"
    assert notes[m.key("/spec/supersedes")] == "null"


@pytest.mark.req("PK-MIG-014", "PK-MIG-015")
def test_supersedes_uses_the_supplement_name_of_the_converted_item(
        cli, git, repo):
    old = m.simple_dec(
        "DEC-20260501_0000-Old", state="superseded",
        supplement={"name": "old-layout",
                    "spec": {"triggers": ["Reading old-layout"],
                             "applicability": m.EVERYWHERE}})
    new = m.simple_dec("DEC-20260601_0000-New",
                       spec="  supersedes: DEC-20260501_0000-Old\n")
    m.minimal(cli, git, repo, {
        "context/decisions/DEC-20260501_0000-Old.md": old,
        "context/decisions/DEC-20260601_0000-New.md": new,
    })
    m.result(m.migrate(cli, repo, "--yes"), rc=0)
    assert (repo / "context/decisions/old-layout.md").is_file()
    front, _ = m.read_decision(
        repo / "context/decisions/dec-20260601-0000-new.md")
    assert front["spec"]["supersedes"] == ["DecisionRecord/old-layout"]
