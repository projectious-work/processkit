"""The result envelope of cli@v1 (PK-OUT-001, PK-OUT-006)."""

from __future__ import annotations

import json
from typing import Any

from processkit.core.kernel.result import OperationResult, exit_code, outcome
from processkit.core.operations.common import WRITING_COMMANDS

API_VERSION = "cli.processkit.projectious.work/v1"


def build(result: OperationResult, command: str) -> dict[str, Any]:
    """Exactly the members of ``result-envelope.schema.json``."""
    code = exit_code(result.diagnostics, result.signal)
    envelope: dict[str, Any] = {
        "apiVersion": API_VERSION,
        "kind": "Result",
        "command": command,
        "outcome": outcome(code, bool(result.changes)),
        "root": result.root,
        "revision": dict(result.revision) if result.revision else None,
        "data": result.data,
        "diagnostics": [item.to_json() for item in result.diagnostics],
    }
    if result.plan is not None:
        envelope["plan"] = dict(result.plan)
    if result.changes is not None or command in WRITING_COMMANDS:
        envelope["changes"] = [dict(change) for change in result.changes or ()]
    return envelope


def to_json(value: Any) -> str:
    """Canonical JSON: sorted keys, two spaces, one trailing LF."""
    return (
        json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    )
