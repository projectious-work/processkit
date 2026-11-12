"""The health report (PK-MCP-046, -047, -089; ``health.checks``).

Built from check outcomes only: no item name, count, or rule can
reach the report."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from processkit.core.kernel.diagnostics import Diagnostic
from processkit.core.ports import FAILED, PASSED, UNAVAILABLE, CheckOutcome
from processkit.core.serving.snapshot import Loaded

BLOCKED = "blocked"
DEGRADED = "degraded"
HEALTHY = "healthy"
CHECKS = (
    ("working-copy", BLOCKED),
    ("project-configuration", BLOCKED),
    ("lock", BLOCKED),
    ("upstreams-fetched", BLOCKED),
    ("content", DEGRADED),
)


Readable = Callable[[Any], bool]


def content_outcome(
    loaded: Loaded, readable: Readable | None = None
) -> CheckOutcome:
    """Whether every item of the effective item set is valid. The
    outcome is that of the whole set for every caller. With
    ``readable`` (a non-local principal) the code is taken only from
    a finding of an item the caller may ``get``, and left out
    otherwise (PK1-P5 review F-10, N-34)."""
    snapshot = loaded.snapshot
    if snapshot is None:
        return CheckOutcome(UNAVAILABLE)
    errors = [made for made in snapshot.all_diagnostics() if made.is_error]
    if not errors:
        return CheckOutcome(PASSED)
    if readable is not None:
        errors = [
            made
            for item in snapshot.items
            if item.identified and readable(item)
            for made in item.diagnostics
            if made.is_error
        ]
        if not errors:
            return CheckOutcome(FAILED)
    first = min(errors, key=Diagnostic.sort_key)
    return CheckOutcome(FAILED, first.code)


def report(loaded: Loaded, readable: Readable | None = None) -> dict[str, Any]:
    """The document of ``health-report.schema.json``. A check after a
    failed or unavailable blocking check is unavailable; an unavailable
    check never counts as passed."""
    outcomes = [
        loaded.working_copy,
        loaded.configuration,
        loaded.lock,
        loaded.upstreams,
        content_outcome(loaded, readable),
    ]
    checks = []
    state = HEALTHY
    stopped = False
    for (name, effect), found in zip(CHECKS, outcomes, strict=True):
        outcome = UNAVAILABLE if stopped else found.outcome
        row: dict[str, Any] = {"id": name, "effect": effect, "outcome": outcome}
        if outcome == FAILED and found.code:
            row["code"] = found.code
        checks.append(row)
        if outcome != PASSED:
            if effect == BLOCKED:
                state, stopped = BLOCKED, True
            elif state == HEALTHY:
                state = DEGRADED
    return {"state": state, "checks": checks}
