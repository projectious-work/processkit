"""The style-B argument parser (PK-CLI-021 to -024, -049 to -055).

``argparse`` is not used: it cannot give the stable codes and the rules
of cli@v1 (options before and after operands, ``--dry-run`` with an
optional value only as ``--dry-run=VALUE``, help that wins).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from processkit.cli import table
from processkit.core.paths import is_utf8, printable

STDIN = "-"


@dataclass
class Parsed:
    """An invocation; ``error`` is (code, facts) of the first problem."""

    command: table.Command | None = None
    operands: list[str] = field(default_factory=list)
    options: dict[str, Any] = field(default_factory=dict)
    error: tuple[str, dict[str, Any]] | None = None
    help: bool = False
    version: bool = False
    short_help: bool = False

    @property
    def output(self) -> str | None:
        value = self.options.get("output")
        return value if value in table.OUTPUTS else None

    @property
    def envelope(self) -> str | None:
        """The ``command`` value of the envelope, if the path has one."""
        if self.command is None or self.command.envelope is None:
            return None
        if self.command.path == "get" and len(self.operands) >= 2:
            return "get item"
        return self.command.envelope

    def fail(self, code: str, **facts: Any) -> None:
        if self.error is None:
            self.error = (code, facts)


def _tokens(argv: list[str], parsed: Parsed, bad: set[int]) -> None:
    index = 0
    options = parsed.options
    first_operand = True
    while index < len(argv):
        token = argv[index]
        index += 1
        if token == "--":
            for position in range(index, len(argv)):
                if position in bad and not (
                    first_operand and position == index
                ):
                    parsed.fail(
                        "cli.unexpected-argument", argument=argv[position]
                    )
            parsed.operands += argv[index:]
            return
        if token.startswith("--"):
            name, equals, attached = token.partition("=")
            option = table.BY_LONG.get(name)
        elif token.startswith("-") and len(token) > 1:
            name, equals, attached = token[:2], bool(token[2:]), token[2:]
            attached = attached.removeprefix("=")
            option = table.BY_SHORT.get(name)
            if option is not None and option.value is None and equals:
                option = None
                name = token
        else:
            if index - 1 in bad and not first_operand:
                parsed.fail("cli.unexpected-argument", argument=token)
            first_operand = False
            parsed.operands.append(token)
            continue
        if option is None:
            parsed.fail("cli.unknown-option", option=name)
            continue
        if option.value is None:
            if equals:
                parsed.fail("cli.unexpected-argument", argument=token)
            options[option.key] = True
            continue
        if index - 1 in bad and equals:
            parsed.fail("cli.invalid-option-value", option=name, value=attached)
        if equals:
            value = attached
        elif option.optional_value is not None:
            value = option.optional_value
        elif index < len(argv):
            value = argv[index]
            if index in bad:
                parsed.fail(
                    "cli.invalid-option-value", option=name, value=value
                )
            index += 1
        else:
            parsed.fail("cli.missing-argument", argument=f"a value for {name}")
            continue
        if option.repeatable:
            options.setdefault(option.key, []).append(value)
        else:
            options[option.key] = value


def _command(parsed: Parsed) -> None:
    operands = parsed.operands
    if not operands:
        parsed.short_help = True
        parsed.fail("cli.missing-argument", argument="a command")
        return
    first = operands[0]
    if first in table.GROUPS:
        if len(operands) < 2:
            parsed.short_help = True
            parsed.fail(
                "cli.missing-argument", argument=f"a {first} subcommand"
            )
            return
        path = f"{first} {operands[1]}"
        if path not in table.BY_PATH:
            parsed.fail("cli.unknown-command", command=path)
            return
        parsed.command = table.BY_PATH[path]
        del operands[:2]
    elif first == "get" and operands[1:2] == ["context"]:
        parsed.command = table.BY_PATH["get context"]
        del operands[:2]
    elif first in table.BY_PATH:
        parsed.command = table.BY_PATH[first]
        del operands[:1]
    else:
        parsed.fail("cli.unknown-command", command=first)
        return
    if parsed.command.resource and operands and "/" in operands[0]:
        kind, _, name = operands[0].partition("/")
        if kind and name and len(operands) == 1:
            operands[:1] = [kind, name]


def _values(parsed: Parsed) -> None:
    command = parsed.command
    assert command is not None
    for key, value in parsed.options.items():
        option = table.BY_KEY[key]
        if not command.allows(key) and key != "version":
            parsed.fail(
                "cli.option-not-applicable",
                option=option.long,
                command=command.path,
            )
        values = value if isinstance(value, list) else [value]
        for item in values:
            if option.choices and item not in option.choices:
                parsed.fail(
                    "cli.invalid-option-value", option=option.long, value=item
                )
            if option.integer:
                try:
                    parsed.options[key] = int(item)
                except ValueError:
                    parsed.fail(
                        "cli.invalid-option-value",
                        option=option.long,
                        value=item,
                    )


def _operands(parsed: Parsed) -> None:
    command = parsed.command
    assert command is not None
    low, high = command.operands
    count = len(parsed.operands)
    if count < low:
        parsed.short_help = True
        parsed.fail("cli.missing-argument", argument=command.operand_names)
    elif high is not None and count > high:
        parsed.fail("cli.unexpected-argument", argument=parsed.operands[high])


def _rules(parsed: Parsed) -> None:
    command = parsed.command
    assert command is not None
    options = parsed.options
    operands = parsed.operands
    path = command.path

    def conflict(*names: str) -> None:
        parsed.fail("cli.conflicting-options", options=" and ".join(names))

    def not_applicable(key: str) -> None:
        parsed.fail(
            "cli.option-not-applicable",
            option=table.BY_KEY[key].long,
            command=parsed.envelope or path,
        )

    if options.get("output") == "name" and (
        path not in table.NAME_OUTPUT or command.envelope is None
    ):
        not_applicable("output")
    if path == "init" and options.get("governing") and options.get("project"):
        conflict("--governing", "--project")
    if "all_namespaces" in options and "namespace" in options:
        conflict("-A", "-n")
    if path == "get":
        single = len(operands) >= 2
        wrong = (
            ("all_namespaces", "selector", "limit", "cursor", "excluded")
            if single
            else ("level", "section")
        )
        for key in wrong:
            if key in options:
                not_applicable(key)
    files = options.get("filename", [])
    if path in ("validate", "format", "apply"):
        stdin = files.count(STDIN)
        if stdin and path == "format":
            not_applicable("filename")
        if stdin > 1:
            conflict("-f -", "-f -")
        if path != "apply":
            if stdin and len(files) > 1:
                conflict("-f -", "-f PATH")
            if stdin and len(operands) > 1:
                conflict("NAME", "-f -")
            if operands and any(item != STDIN for item in files):
                conflict("TYPE", "-f PATH")
        elif not files:
            parsed.short_help = True
            parsed.fail("cli.missing-argument", argument="-f FILE, DIR, or -")
    if path == "lock" and operands and "update" not in options:
        parsed.fail("cli.unexpected-argument", argument=operands[0])
    if path == "mcp serve":
        if options.get("stdio") and options.get("http"):
            conflict("--stdio", "--http")
        elif not options.get("stdio") and not options.get("http"):
            parsed.fail("cli.missing-argument", argument="--stdio or --http")
        elif options.get("http") and "listen" not in options:
            parsed.fail("cli.missing-argument", argument="--listen ADDRESS")
        elif options.get("stdio") and "listen" in options:
            not_applicable("listen")
    if path == "auth can-i" and "as_user" not in options:
        parsed.fail("cli.missing-argument", argument="--as USER")


def parse(argv: list[str]) -> Parsed:
    """Parse ``argv``; never raises for an invalid invocation."""
    parsed = Parsed()
    bad = {index for index, token in enumerate(argv) if not is_utf8(token)}
    argv = [printable(token) for token in argv]
    _tokens(argv, parsed, bad)
    token_error = parsed.error
    parsed.error = None
    _command(parsed)
    if parsed.options.get("help"):
        parsed.help = True
        parsed.error = None
        return parsed
    if parsed.options.get("version"):
        if parsed.command is None and not parsed.operands and not token_error:
            parsed.version = True
            parsed.error = None
            return parsed
        if parsed.command is not None:
            parsed.fail(
                "cli.option-not-applicable",
                option="--version",
                command=parsed.command.path,
            )
    if parsed.command is None:
        if token_error and (parsed.error or ("",))[0] == "cli.missing-argument":
            parsed.error = token_error
            parsed.short_help = False
        return parsed
    command_error = parsed.error
    parsed.error = token_error or command_error
    _values(parsed)
    _operands(parsed)
    _rules(parsed)
    return parsed
