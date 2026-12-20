"""Operational log records (cli@v1 ``schemas/log-record.schema.json``)."""

from __future__ import annotations

from typing import Any

from processkit.core.kernel.redaction import Redactor

LEVELS = ("debug", "info", "warning", "error")


def enabled(level: str, threshold: str) -> bool:
    """Return whether a record of ``level`` passes ``threshold``."""
    return LEVELS.index(level) >= LEVELS.index(threshold)


def make_record(
    *,
    time: str,
    level: str,
    event: str,
    message: str,
    correlation_id: str,
    redactor: Redactor,
    component: str | None = None,
    operation: str | None = None,
    fields: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Build one redacted log record."""
    record: dict[str, Any] = {
        "time": time,
        "level": level,
        "event": event,
        "message": redactor.redact(message),
        "correlationId": correlation_id,
    }
    if component:
        record["component"] = component
    if operation:
        record["operation"] = operation
    if fields:
        record["fields"] = redactor.redact_value(fields)
    return record
