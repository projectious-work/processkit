"""cli@v1 journeys 7 and 11: plans, confirmation, committed targets."""

from __future__ import annotations

import json

import helpers_part2 as h
import pytest

CODE = "storage.target-not-committed"


@pytest.fixture
def messy(cli, git, repo):
    """Journey 7 state: example-rule mis-formatted and committed."""
    h.rule_repo(cli, git, repo)
    h.misformat(repo / h.RULE)
    git.commit_all(repo, "mis-format")
    return repo


def _formatted(raw: bytes) -> bytes:
    return h.canonical(json.loads(raw)).encode()


# --- journey 7: reviewed plans and confirmation ----------------------------

@pytest.mark.req("PK-CLI-004", "PK-CLI-012", "PK-CLI-031", "PK-CLI-052",
                 "cli/J7")
def test_format_dry_run_binds_root_release_and_digests(cli, messy):
    raw = (messy / h.RULE).read_bytes()
    before = h.snapshot(messy)
    release = h.envelope(cli("version", "-o", "json",
                             cwd=messy))["data"]["release"]
    text = cli("format", "--dry-run", cwd=messy)
    assert text.returncode == 0
    assert h.RULE in text.stdout
    result = cli("format", "--dry-run", "-o", "json", cwd=messy)
    env = h.envelope(result, command="format", rc=0)
    plan = env["plan"]
    assert plan["operation"] == "format"
    assert h.same_path(plan["root"], messy)
    assert plan["release"] == release
    assert plan["confirmationRequired"] is True
    inputs = {i["path"]: i["digest"] for i in plan["inputs"]}
    assert inputs[h.RULE] == h.sha(raw)
    assert list(inputs) == sorted(inputs)
    assert plan["changes"] == [{
        "path": h.RULE, "action": "replace",
        "digest_before": h.sha(raw),
        "digest_after": h.sha(_formatted(raw)),
    }]
    assert env["changes"] == []
    assert h.snapshot(messy) == before


@pytest.mark.req("PK-CLI-014", "PK-CLI-034", "PK-CLI-031", "cli/J7")
def test_format_without_yes_is_refused(cli, messy):
    before = h.snapshot(messy)
    result = cli("format", cwd=messy)
    h.expect_error(result, "cli.confirmation-required", 4)
    assert h.RULE in result.stderr
    assert h.snapshot(messy) == before


@pytest.mark.req("PK-CLI-004", "PK-CLI-014", "PK-CLI-031", "PK-CLI-006",
                 "cli/J7")
def test_format_yes_rewrites_and_reports_the_file(cli, git, messy):
    raw = (messy / h.RULE).read_bytes()
    state = h.git_state(git, messy)
    result = cli("format", "--yes", "-o", "json", cwd=messy)
    env = h.envelope(result, command="format", rc=0)
    assert (messy / h.RULE).read_bytes() == _formatted(raw)
    assert env["changes"] == [{
        "path": h.RULE, "action": "replace",
        "digest_before": h.sha(raw),
        "digest_after": h.sha(_formatted(raw)),
    }]
    assert h.git_state(git, messy) == state
    assert git("status", "--porcelain", cwd=messy).split() == [
        "M", h.RULE]
    git.commit_all(messy, "formatted")
    again = cli("format", "-o", "json", cwd=messy)
    env = h.envelope(again, command="format", rc=0)
    assert env["plan"]["changes"] == []
    assert env["plan"]["confirmationRequired"] is False
    assert env["changes"] == []
    assert (messy / h.RULE).read_bytes() == _formatted(raw)


@pytest.mark.req("PK-CLI-033", "PK-CLI-032", "PK-CLI-014", "cli/J7")
@pytest.mark.parametrize("answer", ["n", "", "maybe", "yes please", "j"])
def test_interactive_decline(cli, messy, answer):
    before = h.snapshot(messy)
    result = h.run_pty(cli, "format", cwd=messy, answer=answer)
    assert not result.timed_out and result.acted
    assert result.returncode == 4
    assert "cli.confirmation-declined" in result.stderr
    assert h.RULE in result.stderr
    assert h.RULE not in result.stdout
    assert h.snapshot(messy) == before


@pytest.mark.req("PK-CLI-033", "cli/J7")
def test_interactive_end_of_input_declines(cli, messy):
    before = h.snapshot(messy)
    result = h.run_pty(cli, "format", cwd=messy, eof=True)
    assert not result.timed_out and result.acted
    assert result.returncode == 4
    assert "cli.confirmation-declined" in result.stderr
    assert h.snapshot(messy) == before


@pytest.mark.req("PK-CLI-033", "PK-CLI-032", "PK-CLI-014")
@pytest.mark.parametrize("answer", ["y", "yes", "Y", "YES", "Yes"])
def test_interactive_confirmation(cli, messy, answer):
    raw = (messy / h.RULE).read_bytes()
    result = h.run_pty(cli, "format", cwd=messy, answer=answer)
    assert not result.timed_out and result.acted
    assert result.returncode == 0, result.stderr
    assert (messy / h.RULE).read_bytes() == _formatted(raw)


@pytest.mark.req("PK-CLI-032", "PK-CLI-033", "PK-CLI-031")
def test_output_format_does_not_change_interactivity(cli, messy):
    raw = (messy / h.RULE).read_bytes()
    result = h.run_pty(cli, "format", "-o", "json", cwd=messy,
                       answer="y")
    assert not result.timed_out and result.acted
    env = h.envelope(result, command="format", rc=0)
    assert [c["path"] for c in env["changes"]] == [h.RULE]
    assert (messy / h.RULE).read_bytes() == _formatted(raw)


@pytest.mark.req("PK-CLI-013", "PK-CLI-035", "cli/J7")
def test_stale_plan_is_refused(cli, messy):
    path = messy / h.RULE
    doc = json.loads(path.read_text(encoding="utf-8"))
    doc["spec"]["owner"] = "Edited while the prompt was open"
    edited = json.dumps(doc, indent=3) + "\n"

    def edit():
        path.write_text(edited, encoding="utf-8")

    result = h.run_pty(cli, "format", cwd=messy, answer="yes",
                       before_answer=edit)
    assert not result.timed_out and result.acted
    assert result.returncode == 4
    assert "cli.plan-stale" in result.stderr
    assert path.read_text(encoding="utf-8") == edited


@pytest.mark.req("PK-CLI-032", "PK-CLI-034", "cli/J7")
def test_no_input_on_a_terminal_does_not_prompt(cli, messy):
    before = h.snapshot(messy)
    result = h.run_pty(cli, "format", "--no-input", cwd=messy)
    assert not result.timed_out
    assert result.returncode == 4
    assert "cli.confirmation-required" in result.stderr
    assert h.snapshot(messy) == before


@pytest.mark.req("PK-CLI-033")
def test_yes_on_a_terminal_does_not_ask(cli, messy):
    raw = (messy / h.RULE).read_bytes()
    result = h.run_pty(cli, "format", "--yes", cwd=messy)
    assert not result.timed_out
    assert result.returncode == 0, result.stderr
    assert (messy / h.RULE).read_bytes() == _formatted(raw)


@pytest.mark.req("PK-CLI-014", "PK-CONT-020")
def test_create_over_an_existing_item_needs_confirmation(cli, messy):
    before = h.snapshot(messy)
    result = cli("create", "standard", "example-rule", "-o", "json",
                 cwd=messy)
    env = h.expect_error(result, "cli.confirmation-required", 4)
    assert env is not None
    assert env["plan"]["confirmationRequired"] is True
    assert [c["action"] for c in env["plan"]["changes"]] == ["replace"]
    assert env["changes"] == []
    assert h.snapshot(messy) == before


# --- signals (PK-CLI-029) -------------------------------------------------

@pytest.mark.req("PK-CLI-029", "PK-CLI-027", "PK-OUT-006")
@pytest.mark.parametrize("signum,code", [(h.SIGINT, 130),
                                         (h.SIGTERM, 143)],
                         ids=["SIGINT", "SIGTERM"])
def test_signal_at_the_prompt_cancels_without_writing(cli, messy, signum,
                                                      code):
    before = h.snapshot(messy)
    result = h.run_pty(cli, "format", "-o", "json", cwd=messy,
                       send_signal=signum)
    assert not result.timed_out and result.acted
    assert result.returncode == code
    assert "cli.interrupted" in result.stderr
    env = json.loads(result.stdout)
    h.check_schema(env, "cli", "result-envelope.schema.json")
    assert env["outcome"] == "cancelled"
    assert env["changes"] == []
    found = h.diag(env, "cli.interrupted")
    assert found["category"] == "cancelled"
    assert h.snapshot(messy) == before


# --- journey 11: committed targets and dry-run modes -----------------------

def _dirty(git, repo, how: str) -> None:
    path = repo / h.RULE
    doc = json.loads(path.read_text(encoding="utf-8"))
    doc["spec"]["owner"] = "Changed, not committed"
    path.write_text(json.dumps(doc, indent=4) + "\n", encoding="utf-8")
    if how == "staged":
        git("add", h.RULE, cwd=repo)


@pytest.mark.req("PK-CLI-036", "PK-OUT-006", "cli/J11")
@pytest.mark.parametrize("how", ["unstaged", "staged"])
def test_uncommitted_target_is_refused(cli, git, messy, how):
    _dirty(git, messy, how)
    before = h.snapshot(messy)
    result = cli("format", "--yes", "-o", "json", cwd=messy)
    env = h.envelope(result, command="format", rc=4)
    assert env["outcome"] == "refused"
    assert h.codes(env) == [CODE]
    found = env["diagnostics"][0]
    assert found["severity"] == "error"
    assert found["category"] == "refused"
    assert found["nextAction"] == "commit-or-stash"
    assert found["fix"]
    assert h.RULE in json.dumps(found)
    assert env["changes"] == []
    assert h.snapshot(messy) == before


@pytest.mark.req("PK-CLI-036")
def test_untracked_target_is_refused(cli, git, messy):
    path = h.write_item(messy, h.standard("untracked-rule"))
    h.misformat(path)
    before = h.snapshot(messy)
    result = cli("format", "-f", "context/standards/untracked-rule.json",
                 "--yes", "-o", "json", cwd=messy)
    env = h.envelope(result, command="format", rc=4)
    assert h.codes(env) == [CODE]
    assert h.snapshot(messy) == before


@pytest.mark.req("PK-CLI-036", "PK-CLI-033")
def test_uncommitted_target_is_refused_before_any_prompt(cli, git, messy):
    _dirty(git, messy, "unstaged")
    before = h.snapshot(messy)
    result = h.run_pty(cli, "format", cwd=messy, answer="yes")
    assert not result.timed_out
    assert result.returncode == 4
    assert CODE in result.stderr
    assert "cli.confirmation-declined" not in result.stderr
    assert h.snapshot(messy) == before


@pytest.mark.req("PK-CLI-036", "PK-CLI-052", "PK-CLI-031", "cli/J11")
def test_dry_run_client_reports_warnings(cli, git, messy):
    _dirty(git, messy, "unstaged")
    before = h.snapshot(messy)
    envs = []
    for flag in ("--dry-run=client", "--dry-run"):
        result = cli("format", flag, "-o", "json", cwd=messy)
        env = h.envelope(result, command="format", rc=0)
        found = h.diag(env, CODE)
        assert found["severity"] == "warning"
        assert env["changes"] == []
        assert env["plan"]["changes"][0]["path"] == h.RULE
        envs.append(env)
    assert envs[0]["plan"] == envs[1]["plan"]
    assert envs[0]["diagnostics"] == envs[1]["diagnostics"]
    assert h.snapshot(messy) == before


@pytest.mark.req("PK-CLI-036", "PK-CLI-052", "cli/J11")
def test_dry_run_server_refuses_like_a_real_run(cli, git, messy):
    _dirty(git, messy, "unstaged")
    before = h.snapshot(messy)
    result = cli("format", "--dry-run=server", "--yes", "-o", "json",
                 cwd=messy)
    env = h.envelope(result, command="format", rc=4)
    assert env["outcome"] == "refused"
    assert h.diag(env, CODE)["severity"] == "error"
    assert env["plan"]["operation"] == "format"
    assert env["changes"] == []
    assert h.snapshot(messy) == before


@pytest.mark.req("PK-CLI-052", "cli/J11")
@pytest.mark.parametrize("value", ["maybe", "", "Client", "true"])
def test_invalid_dry_run_value(cli, messy, value):
    before = h.snapshot(messy)
    result = cli("format", f"--dry-run={value}", "--yes", cwd=messy)
    h.expect_error(result, "cli.invalid-option-value", 2)
    assert h.snapshot(messy) == before


@pytest.mark.req("PK-CLI-052", "PK-CLI-024")
def test_dry_run_value_needs_the_equals_form(cli, messy):
    before = h.snapshot(messy)
    result = cli("format", "--dry-run", "server", "--yes", cwd=messy)
    h.expect_error(result, "content-kinds.unknown-kind", 2)
    assert h.snapshot(messy) == before


@pytest.mark.req("PK-CLI-052", "PK-CLI-032", "cli/J11")
def test_dry_run_server_does_not_prompt(cli, messy):
    before = h.snapshot(messy)
    result = h.run_pty(cli, "format", "--dry-run=server", "-o", "json",
                       cwd=messy)
    assert not result.timed_out
    env = h.envelope(result, command="format", rc=0)
    assert CODE not in h.codes(env)
    assert env["plan"]["changes"][0]["path"] == h.RULE
    assert env["changes"] == []
    assert h.snapshot(messy) == before


@pytest.mark.req("PK-CLI-052", "cli/J11")
def test_dry_run_none_runs_the_command(cli, messy):
    raw = (messy / h.RULE).read_bytes()
    result = cli("format", "--dry-run=none", "--yes", "-o", "json",
                 cwd=messy)
    env = h.envelope(result, command="format", rc=0)
    assert [c["path"] for c in env["changes"]] == [h.RULE]
    assert (messy / h.RULE).read_bytes() == _formatted(raw)


@pytest.mark.req("PK-CLI-052", "PK-CLI-004")
@pytest.mark.parametrize("flag", ["--dry-run", "--dry-run=client",
                                  "--dry-run=server"])
def test_dry_run_wins_over_yes_on_every_writing_command(cli, messy,
                                                        tmp_path, flag):
    draft = tmp_path / "draft.json"
    draft.write_text(h.canonical(h.standard("draft-rule")),
                     encoding="utf-8")
    before = h.snapshot(messy)
    runs = [
        (("format",), "format"),
        (("create", "standard", "new-rule"), "create"),
        (("create", "skill", "new-skill"), "create"),
        (("apply", "-f", str(draft)), "apply"),
    ]
    for args, command in runs:
        result = cli(*args, flag, "--yes", "-o", "json", cwd=messy)
        env = h.envelope(result, command=command, rc=0)
        assert env["plan"]["operation"] == command
        assert env["plan"]["changes"], command
        assert env["changes"] == []
    assert h.snapshot(messy) == before


@pytest.mark.req("PK-CLI-031")
@pytest.mark.parametrize("flag", ["--dry-run", "--dry-run=server"])
def test_dry_run_text_plan_is_on_stdout(cli, messy, flag):
    result = cli("create", "standard", "new-rule", flag, cwd=messy)
    assert result.returncode == 0
    assert "context/standards/new-rule.json" in result.stdout


@pytest.mark.req("PK-CLI-031", "PK-OUT-002")
def test_real_run_text_plan_is_on_stderr(cli, messy):
    result = cli("create", "standard", "new-rule", cwd=messy)
    assert result.returncode == 0
    assert "context/standards/new-rule.json" in result.stderr


# --- only writing commands write (PK-CLI-004, PK-CLI-006) -----------------

READ_COMMANDS = [
    ("validate",),
    ("validate", "standards"),
    ("get", "standards"),
    ("get", "standards", "-A"),
    ("get", "standard", "example-rule"),
    ("get", "standard", "example-rule", "--level", "0"),
    ("describe", "standard", "example-rule"),
    ("api-resources",),
    ("explain", "standard"),
    ("config", "view"),
    ("version",),
]


@pytest.mark.req("PK-CLI-004", "PK-CLI-006", "PK-PROD-021",
                 "PK-PROC-004", "PK-DEC-004")
def test_read_commands_write_nothing(cli, git, messy):
    before = h.snapshot(messy)
    state = h.git_state(git, messy)
    for args in READ_COMMANDS:
        for output in ((), ("-o", "json")):
            result = cli(*args, *output, cwd=messy)
            assert result.returncode == 0, (args, result.stderr)
    assert h.snapshot(messy) == before
    assert h.git_state(git, messy) == state
    assert git("status", "--porcelain", cwd=messy) == ""


@pytest.mark.req("PK-CLI-006", "PK-CLI-004")
def test_writing_commands_change_no_git_state(cli, git, messy, tmp_path):
    draft = tmp_path / "draft.json"
    draft.write_text(h.canonical(h.standard("draft-rule")),
                     encoding="utf-8")
    state = h.git_state(git, messy)
    for args in (("create", "standard", "new-rule"),
                 ("create", "skill", "new-skill"),
                 ("apply", "-f", str(draft)),
                 ("format", "--yes")):
        result = cli(*args, cwd=messy)
        assert result.returncode == 0, (args, result.stderr)
    assert h.git_state(git, messy) == state
    assert git("diff", "--cached", "--name-only", cwd=messy) == ""
