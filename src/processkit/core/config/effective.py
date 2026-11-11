"""Effective configuration: layers, sources, and the report
(PK-CONFIG-003, -006, -007)."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

from processkit.core.config.keys import KeyCatalog
from processkit.core.config.project import FILE_NAME, ProjectConfig
from processkit.core.kernel.diagnostics import Diagnostic
from processkit.core.kernel.limits import Limits
from processkit.core.kernel.redaction import REPLACEMENT, Redactor


@dataclass(frozen=True)
class Invocation:
    """Values of the invocation layer for configuration keys."""

    log_level_flag: str | None = None
    log_level_env: str | None = None


@dataclass(frozen=True)
class Settings:
    """Effective values the core and the CLI act on."""

    limits: Limits
    log_level: str
    log_sink: str
    log_file: str | None
    redaction_patterns: tuple[str, ...]
    list_max_items: int
    operator: Mapping[str, Any] = field(default_factory=dict)


def settings(
    keys: KeyCatalog, operator: Mapping[str, Any], invocation: Invocation
) -> Settings:
    """Combine defaults, operator values, and the invocation layer."""

    def value(key: str) -> Any:
        return operator.get(key, keys.default(key))

    limits = Limits.from_values(
        {key: value(key) for key in Limits.KEYS.values()}
    )
    level = (
        invocation.log_level_flag
        or invocation.log_level_env
        or value("logging.level")
    )
    return Settings(
        limits=limits,
        log_level=level,
        log_sink=value("logging.sink"),
        log_file=value("logging.file"),
        redaction_patterns=tuple(value("redaction.patterns")),
        list_max_items=value("mcp.list-max-items"),
        operator=dict(operator),
    )


def report(
    keys: KeyCatalog,
    project: ProjectConfig,
    project_path: str | None,
    operator: Mapping[str, Any],
    operator_path: str | None,
    operator_loaded: bool,
    invocation: Invocation,
    diagnostics: list[Diagnostic],
    redactor: Redactor,
) -> dict[str, Any]:
    """Build the data of ``processkit config view``."""
    files = []
    if project_path is not None:
        files.append(
            {"layer": "project", "path": project_path, "loaded": project.loaded}
        )
    files.append(
        {"layer": "operator", "path": operator_path, "loaded": operator_loaded}
    )
    values = []
    for key in sorted(keys.keys):
        entry = keys.keys[key]
        layer = entry["layer"]
        present = project.values if layer == "project" else operator
        origin_path = project_path if layer == "project" else operator_path
        overridden: list[dict[str, str]] = []
        if key in present:
            value, source, origin = present[key], layer, origin_path
        else:
            value, source, origin = entry["default"], "default", None
        if key == "logging.level":
            layers = []
            if source != "default":
                layers.append((source, origin, value))
            if invocation.log_level_env:
                layers.append(
                    (
                        "environment",
                        "PROCESSKIT_LOG_LEVEL",
                        invocation.log_level_env,
                    )
                )
            if invocation.log_level_flag:
                layers.append(
                    ("flag", "--log-level", invocation.log_level_flag)
                )
            if layers:
                source, origin, value = layers[-1]
                overridden = [
                    {"source": s, "origin": o} for s, o, _ in layers[:-1]
                ]
        redacted = redactor.redact_value(value) != value
        row: dict[str, Any] = {
            "key": key,
            "value": REPLACEMENT if redacted else value,
            "source": source,
            "origin": origin,
            "redacted": redacted,
        }
        if overridden:
            row["overridden"] = overridden
        values.append(row)
    rejected = []
    for item in diagnostics:
        key = (item.evidence or {}).get("key")
        if not key or not item.is_error:
            continue
        is_project = item.file == FILE_NAME
        rejected.append(
            {
                "key": key,
                "source": "project" if is_project else "operator",
                "origin": (project_path if is_project else operator_path) or "",
                "code": item.code,
            }
        )
    rejected.sort(key=lambda row: (row["source"], row["key"], row["code"]))
    return {"files": files, "values": values, "rejected": rejected}
