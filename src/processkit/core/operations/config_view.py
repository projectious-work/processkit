"""``processkit config view`` (PK-CONFIG-003, PK-CONFIG-007)."""

from __future__ import annotations

from processkit.core import paths
from processkit.core.config import effective
from processkit.core.config.project import FILE_NAME
from processkit.core.kernel.result import OperationResult
from processkit.core.operations.common import result
from processkit.core.operations.context import Context


def run(ctx: Context) -> OperationResult:
    """Report every key once with its source; secrets redacted."""
    project_path = paths.join(ctx.root, FILE_NAME) if ctx.root else None
    data = effective.report(
        ctx.services.keys,
        ctx.project,
        project_path,
        ctx.settings.operator,
        ctx.operator_path,
        ctx.operator_loaded,
        ctx.invocation,
        ctx.config_diagnostics,
        ctx.catalog.redactor,
    )
    return result(ctx, "config view", data=data)
