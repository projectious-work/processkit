"""The style-B parser and the command table (WP-16)."""

from __future__ import annotations

import pytest

from processkit.cli import table
from processkit.cli.parser import parse
from processkit.cli.render import help as help_pages


def error(*argv: str) -> str | None:
    parsed = parse(list(argv))
    return parsed.error[0] if parsed.error else None


@pytest.mark.req("PK-CLI-022", "PK-CLI-024", "PK-CLI-055")
@pytest.mark.parametrize(
    ("argv", "code"),
    [
        (["foo"], "cli.unknown-command"),
        (["config", "show"], "cli.unknown-command"),
        (["get", "standards", "--no-such-option"], "cli.unknown-option"),
        (["-v"], "cli.unknown-option"),
        (["-x", "get", "standards"], "cli.unknown-option"),
        ([], "cli.missing-argument"),
        (["get"], "cli.missing-argument"),
        (["create", "standard"], "cli.missing-argument"),
        (["describe", "standard"], "cli.missing-argument"),
        (["apply"], "cli.missing-argument"),
        (["config"], "cli.missing-argument"),
        (["get", "standards", "-o"], "cli.missing-argument"),
        (["get", "standard", "a", "b"], "cli.unexpected-argument"),
        (["get", "context", "name"], "cli.unexpected-argument"),
        (["lock", "example"], "cli.unexpected-argument"),
        (["init", "extra"], "cli.unexpected-argument"),
        (["version", "--yes=1"], "cli.unexpected-argument"),
        (["get", "standards", "-o", "xml"], "cli.invalid-option-value"),
        (["format", "--dry-run=maybe"], "cli.invalid-option-value"),
        (["get", "standards", "--limit", "many"], "cli.invalid-option-value"),
        (["validate", "--log-level", "loud"], "cli.invalid-option-value"),
        (["migrate", "--from", "v9"], "cli.invalid-option-value"),
        (["init", "--governing", "--project"], "cli.conflicting-options"),
        (["get", "standards", "-A", "-n", "team-a"], "cli.conflicting-options"),
        (["validate", "-f", "-", "-f", "-"], "cli.conflicting-options"),
        (["validate", "-f", "a.json", "-f", "-"], "cli.conflicting-options"),
        (["validate", "standard", "x", "-f", "-"], "cli.conflicting-options"),
        (["validate", "standard", "-f", "a.json"], "cli.conflicting-options"),
        (
            ["format", "standard", "x", "-f", "a.json"],
            "cli.conflicting-options",
        ),
        (["apply", "-f", "-", "-f", "-"], "cli.conflicting-options"),
        (["mcp", "serve", "--stdio", "--http"], "cli.conflicting-options"),
        (["format", "-f", "-"], "cli.option-not-applicable"),
        (["get", "standard", "x", "-A"], "cli.option-not-applicable"),
        (["get", "standard", "x", "-l", "a=b"], "cli.option-not-applicable"),
        (["get", "standards", "--level", "1"], "cli.option-not-applicable"),
        (["describe", "standard", "x", "-A"], "cli.option-not-applicable"),
        (["validate", "-o", "name"], "cli.option-not-applicable"),
        (["get", "context", "-o", "name"], "cli.option-not-applicable"),
        (["version", "-o", "name"], "cli.option-not-applicable"),
        (["version", "--root", "x"], "cli.option-not-applicable"),
        (["validate", "--yes"], "cli.option-not-applicable"),
        (
            ["mcp", "serve", "--stdio", "-o", "json"],
            "cli.option-not-applicable",
        ),
        (["version", "--version"], "cli.option-not-applicable"),
        (["mcp", "serve"], "cli.missing-argument"),
        (["mcp", "serve", "--http"], "cli.missing-argument"),
        (["auth", "can-i", "get", "standard"], "cli.missing-argument"),
    ],
)
def test_usage_errors(argv: list[str], code: str) -> None:
    assert error(*argv) == code


@pytest.mark.req("PK-CLI-021", "PK-CLI-024", "PK-CLI-052")
def test_accepted_forms() -> None:
    a = parse(["get", "standard", "-o", "json", "example-rule"])
    b = parse(["get", "-o", "json", "--", "standard", "example-rule"])
    c = parse(["get", "standard/example-rule", "-ojson"])
    d = parse(["--output=json", "get", "standard", "example-rule"])
    for parsed in (a, b, c, d):
        assert parsed.error is None
        assert parsed.operands == ["standard", "example-rule"]
        assert parsed.output == "json" and parsed.envelope == "get item"
    assert parse(["get", "standards"]).envelope == "get"
    assert parse(["get", "context", "--task", "t"]).envelope == "get context"
    assert parse(["format", "--dry-run"]).options["dry_run"] == "client"
    assert parse(["format", "--dry-run=server"]).options["dry_run"] == "server"
    operand = parse(["format", "--dry-run", "server"])
    assert operand.options["dry_run"] == "client" and operand.operands == [
        "server"
    ]
    many = parse(
        ["validate", "-f", "a", "--filename", "b", "--filename=c", "-f=d"]
    )
    assert many.options["filename"] == ["a", "b", "c", "d"]
    assert parse(["validate", "standard", "-f", "-"]).error is None
    assert parse(["apply", "-f", "-", "-f", "x.json"]).error is None
    assert parse(["lock", "--update", "company"]).error is None
    assert parse(["get", "std", "--limit", "5"]).options["limit"] == 5
    assert parse(["create", "Standard", "../../escape"]).operands == [
        "Standard",
        "../../escape",
    ]
    assert parse(["mcp", "serve", "--stdio", "--profile", "a"]).error is None
    assert parse(["auth", "can-i", "get", "std", "--as", "alice"]).error is None
    assert parse(["--version"]).version and not parse(["version"]).version


@pytest.mark.req("PK-CLI-022")
def test_help_wins_and_begins_with_examples() -> None:
    for argv in (
        ["--help"],
        ["get", "--help"],
        ["get", "standard", "example-rule", "--no-such-option", "--help"],
        ["-h", "nosuchcommand"],
    ):
        assert parse(argv).help
    assert help_pages.top_help().startswith("Examples:\n")
    for command in table.COMMANDS:
        page = help_pages.command_help(command)
        assert page.startswith("Examples:\n  processkit "), command.path
        assert command.usage.split("\n")[0].strip() in page


@pytest.mark.req("PK-CLI-025", "PK-SEC-015")
def test_no_option_and_no_variable_takes_a_credential() -> None:
    words = ("password", "token", "secret", "credential", "key", "bearer")
    for option in table.OPTIONS:
        assert not any(word in option.long for word in words), option.long
    for name in table.ENVIRONMENT:
        assert not any(word.upper() in name for word in words)
    assert set(table.ENVIRONMENT) == {
        option.env for option in table.OPTIONS if option.env
    }
    assert {o.short for o in table.OPTIONS if o.short} == {
        "-h",
        "-o",
        "-n",
        "-A",
        "-l",
        "-f",
    }


@pytest.mark.req("PK-OUT-006", "PK-CLI-004")
def test_table_matches_the_envelope_command_enum() -> None:
    import json
    from pathlib import Path

    schema = json.loads(
        (
            Path(__file__).resolve().parents[3]
            / "docs/specs/cli/v1/schemas/result-envelope.schema.json"
        ).read_text("utf-8")
    )
    names = {c.envelope for c in table.COMMANDS if c.envelope} | {"get item"}
    assert names == set(schema["properties"]["command"]["enum"])
    writing = {c.path for c in table.COMMANDS if c.writing}
    assert writing == {
        "init",
        "create",
        "apply",
        "format",
        "lock",
        "migrate",
        "fetch",
    }
