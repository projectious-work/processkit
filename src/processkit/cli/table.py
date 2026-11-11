"""The command and option registry of cli@v1 (style B).

The parser is generic over this table; help is rendered from it. No
option and no ``PROCESSKIT_`` variable takes a credential (PK-CLI-025).
"""

from __future__ import annotations

from dataclasses import dataclass

OUTPUTS = ("json", "yaml", "name", "wide")
LOG_LEVELS = ("debug", "info", "warning", "error")
DRY_RUNS = ("none", "client", "server")
ENVIRONMENT = ("PROCESSKIT_ROOT", "PROCESSKIT_CONFIG", "PROCESSKIT_LOG_LEVEL")


@dataclass(frozen=True)
class Option:
    """One option; ``key`` names it in the parsed result."""

    key: str
    long: str
    short: str | None = None
    value: str | None = None
    repeatable: bool = False
    optional_value: str | None = None
    choices: tuple[str, ...] | None = None
    integer: bool = False
    env: str | None = None
    help: str = ""


OPTIONS = (
    Option("help", "--help", "-h", help="show help and exit"),
    Option("version", "--version", help="print the release and exit"),
    Option(
        "output",
        "--output",
        "-o",
        "FORMAT",
        choices=OUTPUTS,
        help="json, yaml, name, or wide",
    ),
    Option(
        "root",
        "--root",
        value="PATH",
        env="PROCESSKIT_ROOT",
        help="repository root",
    ),
    Option(
        "config",
        "--config",
        value="PATH",
        env="PROCESSKIT_CONFIG",
        help="operator configuration file",
    ),
    Option("no_input", "--no-input", help="never prompt"),
    Option("no_color", "--no-color", help="plain output"),
    Option(
        "log_level",
        "--log-level",
        value="LEVEL",
        choices=LOG_LEVELS,
        env="PROCESSKIT_LOG_LEVEL",
        help="debug, info, warning, or error",
    ),
    Option("namespace", "--namespace", "-n", "N", help="Container to address"),
    Option("all_namespaces", "--all-namespaces", "-A", help="every namespace"),
    Option("selector", "--selector", "-l", "S", help="label selector"),
    Option(
        "filename",
        "--filename",
        "-f",
        "PATH",
        repeatable=True,
        help="file or directory; - reads standard input",
    ),
    Option(
        "dry_run",
        "--dry-run",
        value="MODE",
        optional_value="client",
        choices=DRY_RUNS,
        help="none, client (default when given), or server",
    ),
    Option("yes", "--yes", help="confirm the plan without a prompt"),
    Option(
        "governing", "--governing", help="initialize a governing repository"
    ),
    Option("project", "--project", help="initialize a project repository"),
    Option("limit", "--limit", value="N", integer=True, help="page size"),
    Option("cursor", "--cursor", value="C", help="cursor of the next page"),
    Option("excluded", "--excluded", help="also list pin-excluded items"),
    Option(
        "level", "--level", value="L", integer=True, help="disclosure level"
    ),
    Option("section", "--section", value="S", help="one section in full"),
    Option("task", "--task", value="T", help="task description"),
    Option("profile", "--profile", value="P", repeatable=True, help="profile"),
    Option("path", "--path", value="PATH", repeatable=True, help="path"),
    Option("kind", "--kind", value="K", repeatable=True, help="content kind"),
    Option("update", "--update", help="re-resolve refs"),
    Option("as_user", "--as", value="USER", help="user to explain access for"),
    Option("as_group", "--as-group", value="G", repeatable=True, help="group"),
    Option("stdio", "--stdio", help="serve over standard input and output"),
    Option("http", "--http", help="run the shared server"),
    Option("listen", "--listen", value="ADDRESS", help="listen address"),
    Option(
        "from_version",
        "--from",
        value="VERSION",
        choices=("v0",),
        help="source format",
    ),
)
BY_LONG = {option.long: option for option in OPTIONS}
BY_SHORT = {option.short: option for option in OPTIONS if option.short}
BY_KEY = {option.key: option for option in OPTIONS}
GLOBAL = (
    "help",
    "output",
    "root",
    "config",
    "no_input",
    "no_color",
    "log_level",
)
WRITING = ("dry_run", "yes")


@dataclass(frozen=True)
class Command:
    """One command path with its operands and options."""

    path: str
    usage: str
    summary: str
    examples: tuple[str, ...]
    options: tuple[str, ...] = ()
    operands: tuple[int, int | None] = (0, 0)
    operand_names: str = ""
    resource: bool = False
    writing: bool = False
    needs_root: bool = True
    later_phase: bool = False
    envelope: str | None = None
    no_global: tuple[str, ...] = ()

    def allows(self, key: str) -> bool:
        if key in self.no_global:
            return False
        return key in GLOBAL or key in self.options


COMMANDS = (
    Command(
        "init",
        "processkit init [--governing | --project]",
        "Create configuration and the content directory from a reviewed plan.",
        ("processkit init --dry-run", "processkit init --governing --yes"),
        ("governing", "project", *WRITING),
        writing=True,
        envelope="init",
    ),
    Command(
        "create",
        "processkit create TYPE NAME [-n N]",
        "Create an item from the published template.",
        (
            "processkit create standard git-branching",
            "processkit create skill triage-ticket --dry-run",
        ),
        ("namespace", *WRITING),
        (2, 2),
        "TYPE and NAME",
        True,
        True,
        envelope="create",
    ),
    Command(
        "apply",
        "processkit apply -f FILE|DIR|- [-f ...]",
        "Write item documents to their locations from a reviewed plan.",
        (
            "processkit apply -f drafts/new-rule.json",
            "processkit apply -f drafts --dry-run -o json",
        ),
        ("filename", *WRITING),
        writing=True,
        envelope="apply",
    ),
    Command(
        "validate",
        "processkit validate [TYPE [NAME...]] [-n N] [-f PATH|-]...",
        "Validate items, references, and configuration.",
        (
            "processkit validate",
            "processkit validate standard git-branching",
            "processkit validate -f - < draft.json",
        ),
        ("namespace", "filename"),
        (0, None),
        resource=True,
        envelope="validate",
    ),
    Command(
        "format",
        "processkit format [TYPE [NAME...]] [-n N] [-f PATH]...",
        "Rewrite items in deterministic serialization.",
        ("processkit format --dry-run", "processkit format --yes"),
        ("namespace", "filename", *WRITING),
        (0, None),
        resource=True,
        writing=True,
        envelope="format",
    ),
    Command(
        "get",
        "processkit get TYPE [-l S] [-n N | -A] [--limit N] [--cursor C]\n"
        "       processkit get TYPE NAME [-n N] [--level L] [--section S]",
        "List items at level 0, or show one item at a level.",
        (
            "processkit get standards",
            "processkit get std -l area=delivery -A",
            "processkit get standard git-branching --section details -o json",
        ),
        (
            "selector",
            "namespace",
            "all_namespaces",
            "limit",
            "cursor",
            "excluded",
            "level",
            "section",
        ),
        (1, 2),
        "TYPE",
        True,
        envelope="get",
    ),
    Command(
        "get context",
        "processkit get context [--task T] [--profile P]... [--path PATH]...",
        "Assemble the context an agent would receive.",
        ('processkit get context --task "review a change" --profile cli',),
        ("task", "profile", "path", "kind", "level", "excluded"),
        needs_root=False,
        later_phase=True,
        envelope="get context",
    ),
    Command(
        "describe",
        "processkit describe TYPE NAME [-n N]",
        "Show provenance, applicability basis, and validation status.",
        ("processkit describe standard git-branching -o json",),
        ("namespace",),
        (2, 2),
        "TYPE and NAME",
        True,
        envelope="describe",
    ),
    Command(
        "lock",
        "processkit lock [--update] [UPSTREAM...]",
        "Resolve upstreams from fetched data and write the lock.",
        ("processkit lock", "processkit lock --update company"),
        ("update", *WRITING),
        (0, None),
        writing=True,
        needs_root=False,
        later_phase=True,
        envelope="lock",
    ),
    Command(
        "fetch",
        "processkit fetch",
        "Fetch the declared and locked upstreams into the local cache.",
        ("processkit fetch", "processkit fetch --dry-run"),
        WRITING,
        writing=True,
        needs_root=False,
        later_phase=True,
        envelope="fetch",
    ),
    Command(
        "api-resources",
        "processkit api-resources",
        "List the concepts of the published ontology registry.",
        ("processkit api-resources", "processkit api-resources -o json"),
        envelope="api-resources",
    ),
    Command(
        "explain",
        "processkit explain TYPE",
        "Show one concept of the published ontology registry.",
        ("processkit explain Container", "processkit explain std -o json"),
        (),
        (1, 1),
        "TYPE",
        envelope="explain",
    ),
    Command(
        "auth whoami",
        "processkit auth whoami",
        "Show the current principal.",
        ("processkit auth whoami",),
        needs_root=False,
        later_phase=True,
        envelope="auth whoami",
    ),
    Command(
        "auth can-i",
        "processkit auth can-i VERB TYPE [NAME] --as USER [--as-group G]...",
        "Explain an access decision.",
        ("processkit auth can-i get standard git-branching --as alice",),
        ("as_user", "as_group", "namespace"),
        (2, 3),
        "VERB and TYPE",
        needs_root=False,
        later_phase=True,
        envelope="auth can-i",
    ),
    Command(
        "mcp serve",
        "processkit mcp serve --stdio [--profile NAME]...\n"
        "       processkit mcp serve --http --listen ADDRESS [--profile P]...",
        "Serve the repository over MCP.",
        ("processkit mcp serve --stdio",),
        ("stdio", "http", "listen", "profile"),
        needs_root=False,
        later_phase=True,
        no_global=("output",),
    ),
    Command(
        "migrate",
        "processkit migrate [--from v0]",
        "Rewrite content to a newer content API version from a reviewed plan.",
        ("processkit migrate --from v0 --dry-run",),
        ("from_version", *WRITING),
        writing=True,
        needs_root=False,
        later_phase=True,
        envelope="migrate",
    ),
    Command(
        "config view",
        "processkit config view",
        "Show effective configuration with value sources, secrets redacted.",
        ("processkit config view", "processkit config view -o json"),
        envelope="config view",
    ),
    Command(
        "version",
        "processkit version",
        "Report the release, ontology, and contract versions.",
        ("processkit version", "processkit version -o json"),
        needs_root=False,
        envelope="version",
        no_global=("root",),
    ),
)
BY_PATH = {command.path: command for command in COMMANDS}
GROUPS = {"config": ("view",), "mcp": ("serve",), "auth": ("whoami", "can-i")}
NAME_OUTPUT = ("get", "create", "apply", "format")
