"""Health of the served state (PK-MCP-088, PK-MCP-089)."""

from __future__ import annotations

from typing import Any

from processkit.core.kernel import jcs
from processkit.core.operations.common import is_remote
from processkit.core.operations.context import Context
from processkit.core.serving import health


def run(ctx: Context) -> dict[str, Any]:
    """The health report of the request's generation. The state and
    the outcomes are those of the whole served set for every caller
    (PK-MCP-088); for a non-local principal the code of the
    ``content`` check comes only from an item it may ``get``."""
    request = ctx.request
    if not is_remote(ctx):
        return health.report(request.state.loaded)
    access = request.access

    def readable(item) -> bool:
        return access.may(
            "get", item.kind or "", item.namespace, item.name or ""
        )

    return health.report(request.state.loaded, readable)


def text(ctx: Context) -> str:
    """The content of the resource ``processkit:health``."""
    return jcs.canonical_bytes(run(ctx)).decode("utf-8")
