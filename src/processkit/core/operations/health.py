"""Health of the served state (PK-MCP-088, PK-MCP-089)."""

from __future__ import annotations

from typing import Any

from processkit.core.kernel import jcs
from processkit.core.operations.context import Context
from processkit.core.serving import health


def run(ctx: Context) -> dict[str, Any]:
    """The health report of the request's generation."""
    return health.report(ctx.request.state.loaded)


def text(ctx: Context) -> str:
    """The content of the resource ``processkit:health``."""
    return jcs.canonical_bytes(run(ctx)).decode("utf-8")
