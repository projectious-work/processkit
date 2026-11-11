"""The result of one operation and the exit-code rule (I-04, I-05)."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from typing import Any

from processkit.core.kernel.diagnostics import CATEGORIES, Diagnostic

EXIT_CODES = {
    "internal": 5,
    "usage": 2,
    "environment": 3,
    "refused": 4,
    "validation": 1,
}
SIGINT = 2
SIGTERM = 15


@dataclass(frozen=True)
class OperationResult:
    """What every operation returns; adapters render it."""

    command: str
    data: Any = None
    diagnostics: tuple[Diagnostic, ...] = ()
    root: str | None = None
    revision: Mapping[str, Any] | None = None
    generation: str | None = None
    plan: Mapping[str, Any] | None = None
    changes: tuple[Mapping[str, Any], ...] | None = None
    names: tuple[str, ...] = ()
    signal: int | None = None
    text: Mapping[str, Any] = field(default_factory=dict)


def exit_code(
    diagnostics: Iterable[Diagnostic], signal: int | None = None
) -> int:
    """Derive the exit code from the error categories (PK-CLI-028)."""
    present = {item.category for item in diagnostics if item.is_error}
    for category in CATEGORIES:
        if category not in present:
            continue
        if category == "cancelled":
            return 143 if signal == SIGTERM else 130
        return EXIT_CODES[category]
    return 0


def outcome(code: int, changed: bool) -> str:
    """Map an exit code to the envelope outcome (PK-OUT-006)."""
    if code == 0:
        return "succeeded"
    if code == 4:
        return "refused"
    if code in (130, 143):
        return "cancelled"
    if code in (3, 5) and changed:
        return "partial"
    return "failed"
