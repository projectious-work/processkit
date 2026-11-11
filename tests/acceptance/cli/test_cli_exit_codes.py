"""cli@v1 journey 3: exit codes and outcomes."""

from __future__ import annotations

import json

import helpers_part2 as h
import pytest


def _break(repo) -> None:
    """Make example-rule violate its schema (version is not SemVer)."""
    path = repo / h.RULE
    doc = json.loads(path.read_text(encoding="utf-8"))
    doc["spec"]["version"] = "one"
    path.write_text(h.canonical(doc), encoding="utf-8")


@pytest.mark.req("PK-CLI-003", "PK-CLI-027", "PK-OUT-006", "cli/J3")
def test_success_is_exit_0(cli, git, repo):
    h.rule_repo(cli, git, repo)
    result = cli("get", "standards", "-o", "json", cwd=repo)
    env = h.envelope(result, command="get", rc=0)
    assert env["outcome"] == "succeeded"


@pytest.mark.req("PK-CLI-003", "PK-CLI-027", "cli/J3")
def test_unknown_option_is_exit_2(cli, git, repo):
    h.rule_repo(cli, git, repo)
    result = cli("get", "standards", "--no-such-option", cwd=repo)
    h.expect_error(result, "cli.unknown-option", 2)


@pytest.mark.req("PK-CLI-022", "PK-CLI-027", "cli/J3")
@pytest.mark.parametrize("args", [
    ("get",),
    ("describe",),
    ("create",),
    ("explain",),
])
def test_missing_operand_prints_short_help_on_stderr(cli, git, repo, args):
    h.rule_repo(cli, git, repo)
    before = h.snapshot(repo)
    result = cli(*args, cwd=repo)
    h.expect_error(result, "cli.missing-argument", 2)
    assert h.snapshot(repo) == before


@pytest.mark.req("PK-CLI-003", "PK-CLI-027", "PK-OUT-006", "cli/J3")
def test_validation_failure_is_exit_1(cli, git, repo):
    h.rule_repo(cli, git, repo)
    _break(repo)
    result = cli("validate", "-o", "json", cwd=repo)
    env = h.envelope(result, command="validate", rc=1)
    assert env["outcome"] == "failed"
    errors = [d for d in env["diagnostics"] if d["severity"] == "error"]
    assert errors
    assert {d["category"] for d in errors} == {"validation"}


@pytest.mark.req("PK-CLI-003", "PK-CLI-027", "PK-OUT-006", "PK-CLI-014",
                 "cli/J3")
def test_refusal_is_exit_4(cli, git, repo):
    h.rule_repo(cli, git, repo)
    h.misformat(repo / h.RULE)
    git.commit_all(repo, "mis-format")
    result = cli("format", "-o", "json", cwd=repo)
    env = h.envelope(result, command="format", rc=4)
    assert env["outcome"] == "refused"
    assert "cli.confirmation-required" in h.codes(env)
    result = cli("format", cwd=repo)
    h.expect_error(result, "cli.confirmation-required", 4)


@pytest.mark.req("PK-CLI-028", "cli/J3")
def test_usage_wins_over_validation(cli, git, repo):
    h.rule_repo(cli, git, repo)
    _break(repo)
    result = cli("validate", "--no-such-option", cwd=repo)
    assert result.returncode == 2
    assert "cli.unknown-option" in result.stderr


@pytest.mark.req("PK-CLI-028", "PK-CONFIG-008")
def test_warnings_do_not_change_the_exit_code(cli, git, repo):
    h.rule_repo(cli, git, repo)
    result = cli("validate", "-o", "json", cwd=repo,
                 env={"PROCESSKIT_NO_SUCH_VARIABLE": "1"})
    env = h.envelope(result, command="validate", rc=0)
    found = h.diag(env, "cli.unknown-environment-variable")
    assert found["severity"] == "warning"
    assert env["outcome"] == "succeeded"


@pytest.mark.req("PK-CLI-055", "PK-CLI-027")
def test_unknown_command_is_a_usage_error(cli, git, repo):
    h.rule_repo(cli, git, repo)
    result = cli("frobnicate", cwd=repo)
    h.expect_error(result, "cli.unknown-command", 2)


@pytest.mark.req("PK-OUT-002", "PK-OUT-007", "cli/J2")
def test_diagnostics_are_text_on_stderr_also_with_json(cli, git, repo):
    h.rule_repo(cli, git, repo)
    _break(repo)
    result = cli("validate", "-o", "json", cwd=repo)
    env = h.envelope(result, rc=1)
    for found in env["diagnostics"]:
        assert found["code"] in result.stderr
        assert found["severity"] in result.stderr
        assert found["message"] in result.stderr
    assert h.ENVELOPE_API not in result.stderr


@pytest.mark.req("PK-OUT-007", "PK-CLI-036", "cli/J11")
def test_fix_is_the_last_line_of_a_text_diagnostic(cli, git, repo):
    h.rule_repo(cli, git, repo)
    h.misformat(repo / h.RULE)
    result = cli("format", "--yes", "-o", "json", "--log-level", "error",
                 cwd=repo)
    env = h.envelope(result, command="format", rc=4)
    assert h.codes(env) == ["storage.target-not-committed"]
    fix = env["diagnostics"][0]["fix"]
    lines = [line for line in result.stderr.splitlines() if line.strip()]
    lines = [line for line in lines
             if not h.log_records(line)]
    assert fix in lines[-1]
