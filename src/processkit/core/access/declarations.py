"""The verb every operation requires (PK-ACC-022, PK-ACC-045;
``interfaces.yaml`` ``authorization.operation_declarations``).

One registry for the MCP operations, the CLI commands, and the MCP
methods the endpoint dispatches. A method without a declaration is
not dispatched (review F-03: fail closed)."""

from __future__ import annotations

from dataclasses import dataclass

GET = "get"
LIST = "list"
IMPERSONATE = "impersonate"
NONE = None


@dataclass(frozen=True)
class Declaration:
    """``verb`` is the verb the principal must hold on each item the
    operation reads; None when it reads no stored item."""

    operation: str
    verb: str | None
    kinds: str = "none"


MCP_OPERATIONS = (
    Declaration("get_context", GET, "kinds argument, or every kind"),
    Declaration("list", LIST, "kind argument"),
    Declaration("get", GET, "kind argument"),
    Declaration("explain", GET, "kind argument"),
    Declaration("validate", NONE),
    Declaration("ontology", NONE),
    Declaration("resources/list", LIST, "every kind"),
    Declaration("resources/read", GET, "kind in the URI"),
    Declaration("resources/read of processkit:health", NONE),
    Declaration("prompts/list", LIST, "Skill, ProcessSpecification"),
    Declaration("prompts/get", GET, "Skill, ProcessSpecification"),
    Declaration("briefing index", LIST, "every indexed kind"),
    Declaration("briefing rules of always-on standards", GET, "Standard"),
    Declaration("excluded-item report (PK-MCP-045)", "same"),
    Declaration("reference resolution", GET, "target kind"),
)

CLI_COMMANDS = (
    Declaration("get TYPE", LIST),
    Declaration("get TYPE NAME", GET),
    Declaration("get context", GET),
    Declaration("describe", GET),
    Declaration("api-resources", NONE),
    Declaration("explain", NONE),
    Declaration("auth can-i", IMPERSONATE),
    Declaration("init", NONE),
    Declaration("create", NONE),
    Declaration("apply", NONE),
    Declaration("validate", NONE),
    Declaration("format", NONE),
    Declaration("lock", NONE),
    Declaration("fetch", NONE),
    Declaration("migrate", NONE),
    Declaration("config view", NONE),
    Declaration("version", NONE),
    Declaration("auth whoami", NONE),
    Declaration("mcp serve", NONE),
)

# MCP method -> the declared operations it runs. ``tools/call`` runs
# the operation its tool names. Lifecycle and discovery methods read
# no stored item.
METHODS: dict[str, tuple[str, ...]] = {
    "initialize": ("briefing index", "briefing rules of always-on standards"),
    "ping": (),
    "tools/list": (),
    "tools/call": (
        "get_context",
        "list",
        "get",
        "explain",
        "validate",
        "ontology",
    ),
    "resources/list": ("resources/list",),
    "resources/read": (
        "resources/read",
        "resources/read of processkit:health",
    ),
    "resources/templates/list": (),
    "prompts/list": ("prompts/list",),
    "prompts/get": ("prompts/get",),
}

_MCP = {entry.operation: entry for entry in MCP_OPERATIONS}
_CLI = {entry.operation: entry for entry in CLI_COMMANDS}


def method_declared(method: str) -> bool:
    """Whether the endpoint may dispatch ``method``."""
    return method in METHODS


def operation(name: str) -> Declaration:
    """The declaration of an MCP operation; ``KeyError`` when there
    is none (the caller then serves nothing)."""
    return _MCP[name]


def tool_verb(tool: str) -> str | None:
    """The verb of a tool of the manifest."""
    return _MCP[tool].verb


def command(path: str) -> Declaration:
    """The declaration of a CLI command; ``get`` has two forms."""
    return _CLI[path]
