"""``get TYPE``: the MCP ``list`` operation (PK-CLI-040, PK-CLI-051)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from processkit.core.kernel.result import OperationResult
from processkit.core.ontology.selectors import SelectorError, parse_selector
from processkit.core.operations.common import (
    access_of,
    invalid_argument,
    resolve_kind,
    result,
)
from processkit.core.operations.context import Context
from processkit.core.operations.repository import open_snapshot
from processkit.core.serving import listing

COMMAND = "get"


@dataclass(frozen=True)
class ListRequest:
    """Arguments of ``list``; None means the caller did not give it."""

    kind: str
    selector: str | None = None
    namespace: str | None = None
    limit: int | None = None
    cursor: str | None = None
    excluded: bool | None = None


def run(ctx: Context, request: ListRequest) -> OperationResult:
    opened = open_snapshot(ctx)
    if opened.snapshot is None:
        return result(ctx, COMMAND, diagnostics=opened.diagnostics)
    snapshot = opened.snapshot

    def fail(*made) -> OperationResult:
        return result(ctx, COMMAND, diagnostics=made, snapshot=snapshot)

    info, problems = resolve_kind(ctx, snapshot, request.kind)
    if info is None:
        return fail(*problems)
    try:
        selector = parse_selector(request.selector or "")
    except SelectorError as error:
        return fail(
            ctx.catalog.make(
                "ontology.invalid-selector",
                evidence={"offset": error.offset},
                offset=error.offset,
            )
        )
    maximum = ctx.settings.list_max_items
    limit = request.limit
    if limit is None:
        limit = min(listing.DEFAULT_LIMIT, maximum)
    elif not 1 <= limit <= maximum:
        return fail(
            invalid_argument(ctx, "limit", f"it is outside 1 to {maximum}")
        )
    arguments: dict[str, Any] = {"kind": info.kind, "limit": limit}
    if request.selector is not None:
        arguments["selector"] = request.selector
    if request.namespace is not None:
        arguments["namespace"] = request.namespace
    if request.cursor is not None:
        arguments["cursor"] = request.cursor
    arguments["excluded"] = bool(request.excluded)
    arguments["pinnedProfiles"] = []
    granted = access_of(ctx, snapshot)
    access = granted.digest
    position = 0
    if request.cursor is not None:
        try:
            position = listing.decode_cursor(
                request.cursor, snapshot.generation, arguments, access
            )
        except listing.CursorError as error:
            code = "cursor-stale" if error.stale else "cursor-invalid"
            return fail(ctx.catalog.make(f"mcp-context-serving.{code}"))
    items = listing.select(
        snapshot, info.kind, request.namespace, selector, granted
    )
    page = items[position : position + limit]
    following = position + limit
    commit = snapshot.revision["commit"]
    data = {
        "cacheKey": listing.cache_key(
            ctx.release, "list", arguments, snapshot.generation, access
        ),
        "items": [listing.entry(item, commit, snapshot.kinds) for item in page],
        "nextCursor": (
            listing.encode_cursor(
                snapshot.generation, arguments, access, following
            )
            if following < len(items)
            else None
        ),
        "excluded": {"items": []},
    }
    return result(
        ctx,
        COMMAND,
        data=data,
        snapshot=snapshot,
        names=[item.typed_name() for item in page],
    )
