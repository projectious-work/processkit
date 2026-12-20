"""``api-resources`` and ``explain TYPE`` (PK-MODEL-057)."""

from __future__ import annotations

from processkit.core.kernel.result import OperationResult
from processkit.core.operations.common import (
    invalid_argument,
    result,
    tables,
)
from processkit.core.operations.context import Context
from processkit.core.operations.repository import open_snapshot


def api_resources(ctx: Context) -> OperationResult:
    """The registry with the entries of every valid extension added."""
    opened = open_snapshot(ctx)
    if opened.snapshot is None:
        return result(ctx, "api-resources", diagnostics=opened.diagnostics)
    snapshot = opened.snapshot
    kinds, registry = tables(ctx, snapshot)
    rows = {
        info.concept: {"plural": info.plural, "short": info.short}
        for info in kinds.kinds
    }
    return result(
        ctx,
        "api-resources",
        data=dict(registry.document),
        snapshot=snapshot,
        text={"kinds": rows},
    )


def explain(ctx: Context, token: str, exact: bool = False) -> OperationResult:
    """One concept entry, by concept name or by a kind's type name;
    with ``exact`` (the MCP tool) by the concept name only."""
    opened = open_snapshot(ctx)
    if opened.snapshot is None:
        return result(ctx, "explain", diagnostics=opened.diagnostics)
    snapshot = opened.snapshot
    if not token:
        made = invalid_argument(ctx, "concept", "it is empty")
        return result(ctx, "explain", diagnostics=[made], snapshot=snapshot)
    kinds, registry = tables(ctx, snapshot)
    entry = registry.concept(token)
    if exact and entry is not None and entry["name"] != token:
        entry = None
    if entry is None and not exact:
        info = kinds.resolve(token)
        entry = registry.concept(info.concept) if info else None
    if entry is None:
        made = ctx.catalog.make("ontology.unknown-concept", concept=token)
        return result(ctx, "explain", diagnostics=[made], snapshot=snapshot)
    return result(ctx, "explain", data=dict(entry), snapshot=snapshot)
