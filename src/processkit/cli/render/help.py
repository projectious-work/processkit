"""Help texts; each begins with examples (PK-CLI-022)."""

from __future__ import annotations

from processkit.cli import table


def _options(keys: tuple[str, ...]) -> list[str]:
    lines = []
    for key in keys:
        option = table.BY_KEY[key]
        names = ", ".join(n for n in (option.short, option.long) if n)
        if option.value:
            names += f" {option.value}"
        lines.append(f"  {names:<28} {option.help}")
    return lines


def command_help(command: table.Command) -> str:
    """Help of one command."""
    lines = ["Examples:"]
    lines += [f"  {example}" for example in command.examples]
    lines += ["", command.summary, "", "Usage:"]
    lines += [f"  {line.strip()}" for line in command.usage.split("\n")]
    if command.options:
        lines += ["", "Options:", *_options(command.options)]
    shared = tuple(k for k in table.GLOBAL if k not in command.no_global)
    lines += ["", "Global options:", *_options(shared)]
    return "\n".join(lines) + "\n"


def top_help() -> str:
    """Help of ``processkit`` itself."""
    lines = [
        "Examples:",
        "  processkit init --dry-run",
        "  processkit create standard git-branching",
        "  processkit validate",
        "  processkit get standards -o json",
        "",
        "processkit validates, inspects, and serves governance content.",
        "",
        "Usage:",
        "  processkit <command> [operands] [options]",
        "  processkit --version",
        "",
        "Commands:",
    ]
    lines += [f"  {c.path:<16} {c.summary}" for c in table.COMMANDS]
    lines += ["", "Global options:", *_options(table.GLOBAL)]
    lines += ["", "Run processkit <command> --help for a command."]
    return "\n".join(lines) + "\n"


def short_help(command: table.Command | None) -> str:
    """Short help for a missing operand, written to standard error."""
    if command is None:
        return "Usage: processkit <command> [operands] [options]\n" + (
            "Run processkit --help to list the commands.\n"
        )
    usage = " ".join(command.usage.split("\n")[0].split())
    return (
        f"Usage: {usage}\nRun processkit {command.path} --help for details.\n"
    )
