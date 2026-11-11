"""cli@v1 journeys 10 and 12: command-line conventions, output formats."""

from __future__ import annotations

import json
import os
import stat

import helpers_part2 as h
import pytest

ESC = "\x1b"


# --- help (PK-CLI-022) -----------------------------------------------------

HELP_COMMANDS = [
    (), ("init",), ("create",), ("apply",), ("validate",), ("format",),
    ("get",), ("describe",), ("api-resources",), ("explain",),
    ("config", "view"), ("version",),
]


@pytest.mark.req("PK-CLI-022", "cli/J10")
@pytest.mark.parametrize("command", HELP_COMMANDS,
                         ids=lambda c: " ".join(c) or "processkit")
@pytest.mark.parametrize("flag", ["--help", "-h"])
def test_help_goes_to_stdout_and_exits_0(cli, tmp_path, command, flag):
    result = cli(*command, flag, cwd=tmp_path)
    assert result.returncode == 0
    assert "processkit" in result.stdout
    assert h.snapshot(tmp_path) == {}


@pytest.mark.req("PK-CLI-022", "cli/J10")
def test_help_ignores_the_other_arguments(cli, git, repo):
    h.rule_repo(cli, git, repo)
    plain = cli("get", "--help", cwd=repo)
    result = cli("get", "standard", "example-rule", "--no-such-option",
                 "--help", cwd=repo)
    assert result.returncode == 0
    assert result.stdout == plain.stdout
    assert "cli.unknown-option" not in result.stderr


# --- option grammar (PK-CLI-021, PK-CLI-024) ------------------------------

@pytest.mark.req("PK-CLI-021", "PK-CLI-024", "cli/J10")
def test_options_interleave_and_double_dash_ends_options(cli, git, repo):
    h.rule_repo(cli, git, repo)
    runs = [
        ("get", "standard", "-o", "json", "example-rule"),
        ("get", "-o", "json", "--", "standard", "example-rule"),
        ("get", "standard/example-rule", "-o", "json"),
        ("get", "standard", "example-rule", "--output", "json"),
    ]
    envs = [h.envelope(cli(*args, cwd=repo), command="get item", rc=0)
            for args in runs]
    assert all(env == envs[0] for env in envs[1:])


@pytest.mark.req("PK-CLI-024")
def test_after_double_dash_an_option_is_an_operand(cli, git, repo):
    h.rule_repo(cli, git, repo)
    result = cli("get", "standard", "example-rule", "--", "-o", "json",
                 cwd=repo)
    h.expect_error(result, "cli.unexpected-argument", 2)


@pytest.mark.req("PK-CLI-024")
@pytest.mark.parametrize("args", [
    ("get", "standards", "-o"),
    ("get", "standards", "-n"),
    ("validate", "-f"),
    ("validate", "--root"),
])
def test_option_value_is_required(cli, git, repo, args):
    h.rule_repo(cli, git, repo)
    result = cli(*args, cwd=repo)
    assert result.returncode == 2
    assert result.stdout == ""


@pytest.mark.req("PK-CLI-021")
def test_get_item_takes_exactly_one_name(cli, git, repo):
    h.rule_repo(cli, git, repo)
    result = cli("get", "standard", "example-rule", "other", cwd=repo)
    h.expect_error(result, "cli.unexpected-argument", 2)


@pytest.mark.req("PK-CLI-021", "cli/J10")
def test_type_slash_name_everywhere(cli, git, repo):
    h.rule_repo(cli, git, repo)
    pairs = [
        (("describe", "standard", "example-rule"),
         ("describe", "standard/example-rule")),
        (("validate", "standard", "example-rule"),
         ("validate", "standard/example-rule")),
        (("create", "standard", "slash-rule", "--dry-run"),
         ("create", "standard/slash-rule", "--dry-run")),
    ]
    for spaced, slashed in pairs:
        one = h.envelope(cli(*spaced, "-o", "json", cwd=repo), rc=0)
        two = h.envelope(cli(*slashed, "-o", "json", cwd=repo), rc=0)
        assert one == two


# --- plugins (PK-CLI-055) -------------------------------------------------

@pytest.mark.req("PK-CLI-055", "cli/J10")
def test_no_plugin_program_is_executed(cli, git, repo, tmp_path):
    h.rule_repo(cli, git, repo)
    bin_dir = tmp_path / "plugins"
    bin_dir.mkdir()
    marker = tmp_path / "marker"
    program = bin_dir / "processkit-foo"
    program.write_text(f"#!/bin/sh\ntouch '{marker}'\n", encoding="utf-8")
    program.chmod(program.stat().st_mode | stat.S_IXUSR)
    path = str(bin_dir) + os.pathsep + os.environ.get("PATH", "")
    result = cli("foo", "-o", "json", cwd=repo, env={"PATH": path})
    h.expect_error(result, "cli.unknown-command", 2)
    assert not marker.exists()


# --- colour (PK-CLI-026) --------------------------------------------------

@pytest.mark.req("PK-CLI-026", "cli/J10")
def test_piped_output_has_no_control_sequences(cli, git, repo):
    h.rule_repo(cli, git, repo)
    for args in (("get", "standards"), ("get", "standards", "-o", "wide"),
                 ("validate",), ("version",), ("--help",)):
        result = cli(*args, cwd=repo)
        assert result.returncode == 0
        assert ESC not in result.stdout
        assert ESC not in result.stderr


@pytest.mark.req("PK-CLI-026", "cli/J10")
@pytest.mark.parametrize("args,env", [
    (("get", "standards"), {"NO_COLOR": "1"}),
    (("get", "standards", "--no-color"), None),
    (("validate", "--no-color"), None),
], ids=["NO_COLOR", "--no-color", "validate --no-color"])
def test_terminal_output_is_plain_when_colour_is_off(cli, git, repo,
                                                     args, env):
    h.rule_repo(cli, git, repo)
    result = h.run_pty(cli, *args, cwd=repo, env=env, tty_stdout=True)
    assert not result.timed_out
    assert result.returncode == 0
    assert "example-rule" in result.stdout or args[0] == "validate"
    assert ESC not in result.stdout
    assert ESC not in result.stderr


# --- output formats (PK-CLI-002, PK-CLI-030, PK-CLI-050) -------------------

def _data_commands(tmp_path):
    draft = tmp_path / "draft.json"
    draft.write_text(h.canonical(h.standard("draft-rule")),
                     encoding="utf-8")
    return [
        (("version",), "version"),
        (("config", "view"), "config view"),
        (("api-resources",), "api-resources"),
        (("explain", "standard"), "explain"),
        (("validate",), "validate"),
        (("get", "standards"), "get"),
        (("get", "standard", "example-rule"), "get item"),
        (("describe", "standard", "example-rule"), "describe"),
        (("format", "--dry-run"), "format"),
        (("create", "standard", "new-rule", "--dry-run"), "create"),
        (("apply", "-f", str(draft), "--dry-run"), "apply"),
    ]


WRITING = {"init", "create", "apply", "format"}
REPOSITORY_BOUND = {"validate", "get", "get item", "describe", "format",
                    "create", "apply"}


@pytest.mark.req("PK-CLI-002", "PK-CLI-030", "PK-CLI-050", "PK-OUT-001",
                 "PK-OUT-002", "PK-OUT-006", "PK-CLI-031", "cli/J9")
def test_every_command_writes_one_envelope_with_json(cli, git, repo,
                                                     tmp_path):
    h.rule_repo(cli, git, repo)
    for args, command in _data_commands(tmp_path):
        result = cli(*args, "-o", "json", cwd=repo)
        env = h.envelope(result, command=command, rc=0)
        assert ("plan" in env) == (command in WRITING), command
        assert ("changes" in env) == (command in WRITING), command
        if command in REPOSITORY_BOUND:
            assert h.same_path(env["root"], repo), command
            assert env["revision"] is not None, command
        assert h.ENVELOPE_API not in result.stderr


@pytest.mark.req("PK-CLI-050", "cli/J12")
def test_yaml_output_equals_json_output(cli, git, repo, tmp_path):
    h.rule_repo(cli, git, repo)
    for args, command in _data_commands(tmp_path):
        as_json = cli(*args, "-o", "json", cwd=repo)
        as_yaml = cli(*args, "-o", "yaml", cwd=repo)
        assert as_yaml.returncode == 0, command
        documents = h.yaml12_load_all(as_yaml.stdout)
        assert len(documents) == 1, command
        assert documents[0] == json.loads(as_json.stdout), command


@pytest.mark.req("PK-CLI-050", "cli/J12")
def test_name_output_of_get(cli, git, repo):
    h.rule_repo(cli, git, repo)
    result = cli("get", "standards", "-o", "name", cwd=repo)
    assert result.returncode == 0
    assert result.stdout == "Standard/root/example-rule\n"
    result = cli("get", "standard", "example-rule", "-o", "name",
                 cwd=repo)
    assert result.returncode == 0
    assert result.stdout == "Standard/root/example-rule\n"


@pytest.mark.req("PK-CLI-050", "cli/J12")
def test_wide_output_names_the_item(cli, git, repo):
    h.rule_repo(cli, git, repo)
    result = cli("get", "standards", "-o", "wide", cwd=repo)
    assert result.returncode == 0
    assert "example-rule" in result.stdout


@pytest.mark.req("PK-CLI-002")
def test_text_output_names_are_in_the_envelope(cli, git, repo):
    h.rule_repo(cli, git, repo)
    text = cli("get", "standards", cwd=repo)
    assert text.returncode == 0
    assert "example-rule" in text.stdout
    env = h.envelope(cli("get", "standards", "-o", "json", cwd=repo))
    names = [e["ref"]["name"] for e in env["data"]["items"]]
    assert names == ["example-rule"]


@pytest.mark.req("PK-CLI-050", "PK-CLI-030", "cli/J12")
@pytest.mark.parametrize("args", [
    ("validate",),
    ("version",),
    ("config", "view"),
    ("describe", "standard", "example-rule"),
    ("api-resources",),
    ("explain", "standard"),
    ("init",),
], ids=lambda a: " ".join(a))
def test_name_output_is_not_applicable_elsewhere(cli, git, repo, args):
    h.rule_repo(cli, git, repo)
    before = h.snapshot(repo)
    result = cli(*args, "-o", "name", cwd=repo)
    h.expect_error(result, "cli.option-not-applicable", 2)
    assert result.stdout == ""
    assert h.snapshot(repo) == before


@pytest.mark.req("PK-CLI-050", "cli/J12")
@pytest.mark.parametrize("value", ["xml", "text"])
def test_unknown_output_format_is_invalid(cli, git, repo, value):
    h.rule_repo(cli, git, repo)
    result = cli("get", "standards", "-o", value, cwd=repo)
    h.expect_error(result, "cli.invalid-option-value", 2)
