"""Project configuration ``processkit.toml`` (PK-CONFIG-001, -002, -005;
PK-STORE-042; PK-SEC-019, -028)."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from typing import Any

from processkit.core import paths
from processkit.core.config.keys import KeyCatalog
from processkit.core.kernel.diagnostics import Diagnostic, DiagnosticCatalog
from processkit.core.kernel.schemas import ID_BASE, SchemaStore, to_pointer
from processkit.core.kernel.sources import source_problem
from processkit.core.text.encoding import TextError, decode_text
from processkit.core.text.tomlio import parse_toml

FILE_NAME = "processkit.toml"
LOCK_NAME = "processkit.lock"
_SHAPE = {
    "content": {"directory"},
    "briefing": {"budget-bytes"},
    "downstream": {"restricted"},
}
_LISTS = ("profiles", "document-sources", "upstream", "winner")
_SCHEMAS = {
    "profiles": "mcp-context-serving/project-config.schema.json"
    "#/properties/profiles",
    "briefing": "mcp-context-serving/project-config.schema.json"
    "#/properties/briefing",
    "document-sources": "document-sources.schema.json",
    "upstream": "inheritance/inheritance-config.schema.json"
    "#/properties/upstream",
    "winner": "inheritance/inheritance-config.schema.json#/properties/winner",
    "downstream": "inheritance/inheritance-config.schema.json"
    "#/properties/downstream",
}


@dataclass(frozen=True)
class DocumentSource:
    """One ``[[document-sources]]`` table (PK-DOC-003)."""

    pattern: str
    namespace: str
    labels: Mapping[str, str]
    summary: str | None = None
    triggers: tuple[str, ...] | None = None


@dataclass(frozen=True)
class ProjectConfig:
    """The loaded project layer; ``values`` holds the keys that are set."""

    content_directory: str = "context"
    profiles: tuple[str, ...] = ()
    document_sources: tuple[DocumentSource, ...] = ()
    upstreams: tuple[Mapping[str, Any], ...] = ()
    values: Mapping[str, Any] = field(default_factory=dict)
    loaded: bool = False


def content_directory_error(value: object) -> str | None:
    """Reason why a ``[content] directory`` value is invalid, or None."""
    if not isinstance(value, str) or not value:
        return "it is empty or not a string"
    if value.startswith("/") or "\\" in value or "\0" in value:
        return "it is not a relative path with / as separator"
    if ".." in value.split("/"):
        return "it contains a .. segment"
    normal = paths.normalize(value)
    if not normal:
        return "it names the repository root"
    if paths.collision_key(normal.split("/")[0]) in (".git", ".processkit"):
        return "it is inside .git or .processkit"
    return None


def lenient_content_directory(data: bytes) -> str | None:
    """Content directory of a ``processkit.toml`` for root normalization."""
    try:
        document = parse_toml(data, len(data))
    except TextError:
        return None
    content = document.get("content")
    value = (
        content.get("directory", "context")
        if isinstance(content, dict)
        else "context"
    )
    if content_directory_error(value):
        return None
    return paths.normalize(value)


def _leaves(prefix: str, value: Any) -> list[str]:
    if isinstance(value, dict) and value:
        out: list[str] = []
        for key, item in value.items():
            out += _leaves(f"{prefix}.{key}", item)
        return out
    return [prefix]


def _has_forbidden_name(value: Any, names: set[str]) -> bool:
    if isinstance(value, dict):
        return any(
            key in names or _has_forbidden_name(item, names)
            for key, item in value.items()
        )
    if isinstance(value, list):
        return any(_has_forbidden_name(item, names) for item in value)
    return False


def _check_upstreams(
    raw: Any,
    values: dict[str, Any],
    diagnostics: list[Diagnostic],
    report: Callable[..., None],
) -> None:
    """Source forms, credentials, and unique names of ``[[upstream]]``
    (PK-INH-032, PK-INH-033; baseline N-03, N-04, N-30).

    A source with a credential gives ``cli.config-forbidden-key`` and
    nothing else for that key; no diagnostic echoes a source."""
    entries = raw if isinstance(raw, list) else []
    usable = "upstream" in values
    seen: set[str] = set()
    for index, entry in enumerate(entries):
        if not isinstance(entry, dict):
            continue
        key = f"upstream.{index}.source"
        problem = source_problem(entry.get("source"))
        if problem is not None and problem.credential:
            diagnostics[:] = [
                made
                for made in diagnostics
                if (made.evidence or {}).get("key") != key
            ]
            report(
                "cli.config-forbidden-key",
                key,
                reason="the upstream source carries user information",
            )
            usable = False
        elif problem is not None and "upstream" in values:
            report("cli.config-invalid-value", key, reason=problem.reason)
            usable = False
        name = entry.get("name")
        if isinstance(name, str) and "upstream" in values:
            if name in seen:
                report(
                    "cli.config-invalid-value",
                    f"upstream.{index}.name",
                    reason="the upstream name is declared twice",
                )
                usable = False
            seen.add(name)
    if not usable:
        values.pop("upstream", None)


def load_project(
    data: bytes,
    keys: KeyCatalog,
    schemas: SchemaStore,
    catalog: DiagnosticCatalog,
) -> tuple[ProjectConfig, list[Diagnostic]]:
    """Parse and check ``processkit.toml`` against its closed schema."""
    diagnostics: list[Diagnostic] = []

    def report(code: str, key: str, **facts: Any) -> None:
        diagnostics.append(
            catalog.make(
                code, file=FILE_NAME, evidence={"key": key}, key=key, **facts
            )
        )

    try:
        if len(data) <= keys.max_bytes:
            decode_text(data)
        document = parse_toml(data, keys.max_bytes)
    except TextError as error:
        made = catalog.make(
            error.code, file=FILE_NAME, evidence=error.evidence, **error.facts
        )
        return ProjectConfig(), [made]
    version = document.get("schema-version")
    if type(version) is not int or version != keys.data["schemaVersion"]:
        made = catalog.make(
            "cli.config-version-unsupported", file=FILE_NAME, path=FILE_NAME
        )
        return ProjectConfig(), [made]

    values: dict[str, Any] = {}
    for name, value in document.items():
        if name == "schema-version":
            continue
        operator_limits = [
            leaf for leaf in _leaves(name, value) if keys.is_limit(leaf)
        ]
        if name in keys.forbidden_tables or name in keys.forbidden_names:
            for leaf in _leaves(name, value):
                report(
                    "cli.config-forbidden-key",
                    leaf,
                    reason="it is an operator setting",
                )
        elif operator_limits:
            for leaf in operator_limits:
                report("cli.config-forbidden-key", leaf, reason="it is a limit")
        elif _has_forbidden_name(value, keys.forbidden_names):
            for leaf in _leaves(name, value):
                if set(leaf.split(".")) & keys.forbidden_names:
                    report(
                        "cli.config-forbidden-key",
                        leaf,
                        reason="it configures a credential, a listen "
                        "address, or an executable",
                    )
        elif name in _SHAPE:
            if not isinstance(value, dict):
                report("cli.config-invalid-value", name, reason="not a table")
                continue
            for key, item in value.items():
                if key in _SHAPE[name]:
                    values[f"{name}.{key}"] = item
                else:
                    for leaf in _leaves(f"{name}.{key}", item):
                        report("cli.config-unknown-key", leaf)
        elif name in _LISTS:
            values[name] = value
        else:
            for leaf in _leaves(name, value):
                report("cli.config-unknown-key", leaf)

    def check(name: str, value: Any, key: str) -> bool:
        validator = schemas.validator(ID_BASE + _SCHEMAS[name])
        clean = True
        for error in validator.iter_errors(value):
            where = key + to_pointer(error.absolute_path).replace("/", ".")
            reason = error.validator
            if error.validator == "additionalProperties":
                report("cli.config-unknown-key", where)
            else:
                report(
                    "cli.config-invalid-value",
                    where,
                    reason=f"it violates {reason}",
                )
            clean = False
        return clean

    config: dict[str, Any] = {}
    directory = values.get("content.directory", "context")
    reason = content_directory_error(directory)
    if reason:
        diagnostics.append(
            catalog.make(
                "storage.invalid-content-directory",
                file=FILE_NAME,
                evidence={"key": "content.directory"},
                directory=directory,
                reason=reason,
            )
        )
    else:
        config["content_directory"] = paths.normalize(directory)
    if "profiles" in values and check(
        "profiles", values["profiles"], "profiles"
    ):
        config["profiles"] = tuple(values["profiles"])
    if "briefing.budget-bytes" in values:
        budget = values["briefing.budget-bytes"]
        if type(budget) is not int:
            # JSON Schema counts 4096.0 as an integer; the key does not.
            report(
                "cli.config-invalid-value",
                "briefing.budget-bytes",
                reason="it is not an integer",
            )
            values.pop("briefing.budget-bytes")
        elif not check("briefing", {"budget-bytes": budget}, "briefing"):
            values.pop("briefing.budget-bytes")
    if "downstream.restricted" in values:
        check(
            "downstream",
            {"restricted": values["downstream.restricted"]},
            "downstream",
        )
    raw_upstreams = values.get("upstream")
    for name in ("winner", "upstream", "document-sources"):
        if name in values and not check(name, values[name], name):
            values.pop(name)
    _check_upstreams(raw_upstreams, values, diagnostics, report)
    config["upstreams"] = tuple(values.get("upstream", ()))
    config["document_sources"] = tuple(
        DocumentSource(
            pattern=entry["pattern"],
            namespace=entry["namespace"],
            labels=dict(entry["labels"]),
            summary=entry.get("summary"),
            triggers=(
                tuple(entry["triggers"]) if "triggers" in entry else None
            ),
        )
        for entry in values.get("document-sources", ())
    )
    return ProjectConfig(values=values, loaded=True, **config), diagnostics
