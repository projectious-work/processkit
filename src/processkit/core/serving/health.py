"""The health report (PK-MCP-046, -047, -089; ``health.checks``).

Built from check outcomes only: no item name, count, or rule can
reach the report."""

from __future__ import annotations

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


def content_outcome(loaded: Loaded) -> CheckOutcome:
    """Whether every item of the effective item set is valid."""
    snapshot = loaded.snapshot
    if snapshot is None:
        return CheckOutcome(UNAVAILABLE)
    errors = [made for made in snapshot.all_diagnostics() if made.is_error]
    if not errors:
        return CheckOutcome(PASSED)
    first = min(errors, key=Diagnostic.sort_key)
    return CheckOutcome(FAILED, first.code)


def report(loaded: Loaded) -> dict[str, Any]:
    """The document of ``health-report.schema.json``. A check after a
    failed or unavailable blocking check is unavailable; an unavailable
    check never counts as passed."""
    outcomes = [
        loaded.working_copy,
        loaded.configuration,
        loaded.lock,
        loaded.upstreams,
        content_outcome(loaded),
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
