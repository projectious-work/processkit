"""Health of the served state (PK-MCP-088, PK-MCP-089)."""

from __future__ import annotations

from typing import Any

from processkit.core.kernel import jcs
from processkit.core.operations.common import is_remote
from processkit.core.operations.context import Context
from processkit.core.operations.repository import open_snapshot
from processkit.core.serving import health


def run(ctx: Context) -> dict[str, Any]:
    """The health report of the request's generation. The state and
    the outcomes are those of the whole served set for every caller
    (PK-MCP-088; residual N-34); for a non-local principal the code
    of the ``content`` check comes only from a finding its own view
    holds (verification round 1, V-02)."""
    request = ctx.request
    if not is_remote(ctx):
        return health.report(request.state.loaded)
    return health.report(request.state.loaded, open_snapshot(ctx).snapshot)


def text(ctx: Context) -> str:
    """The content of the resource ``processkit:health``."""
    return jcs.canonical_bytes(run(ctx)).decode("utf-8")
