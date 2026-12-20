"""``get TYPE``: the MCP ``list`` operation (PK-CLI-040, PK-CLI-051)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from processkit.core.kernel.result import OperationResult
from processkit.core.ontology.selectors import SelectorError, parse_selector
from processkit.core.operations.common import (
    access_of,
    cached,
    decide_candidates,
    invalid_argument,
    pinned_of,
    resolve_kind,
    result,
    tables,
    verb_of,
)
from processkit.core.operations.context import Context
from processkit.core.operations.repository import open_snapshot
from processkit.core.serving import assembly, listing
from processkit.core.serving.matching import REASON_PIN
from processkit.core.serving.profiles import pin_partition

COMMAND = "get"
TOOL = "list"


@dataclass(frozen=True)
class ListRequest:
    """Arguments of ``list``; None means the caller did not give it."""

    kind: str
    selector: str | None = None
    namespace: str | None = None
    limit: int | None = None
    cursor: str | None = None
    excluded: bool | None = None
    exact: bool = False


def run(ctx: Context, request: ListRequest) -> OperationResult:
    opened = open_snapshot(ctx)
    if opened.snapshot is None:
        return result(ctx, COMMAND, diagnostics=opened.diagnostics)
    snapshot = opened.snapshot

    def fail(*made) -> OperationResult:
        return result(ctx, COMMAND, diagnostics=made, snapshot=snapshot)

    info, problems = resolve_kind(ctx, snapshot, request.kind, request.exact)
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
    listed = bool(request.excluded)
    pinned = pinned_of(ctx)
    arguments["excluded"] = listed
    arguments["pinnedProfiles"] = list(pinned)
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
    key = listing.cache_key(
        ctx.release, TOOL, arguments, snapshot.generation, access
    )
    # Every candidate is decided, also when the cache answers (N-16).
    decide_candidates(
        ctx, snapshot, verb_of(TOOL), (info.kind,), request.namespace
    )
    kinds, _ = tables(ctx, snapshot)

    def build() -> OperationResult:
        items = listing.select(
            snapshot, info.kind, request.namespace, selector, granted
        )
        parts = pin_partition(items, pinned)
        outside = {id(item) for item in parts.pin_excluded}
        # With ``excluded`` the pin-excluded items are paged with the
        # entries in one order and count against the limit (PK-MCP-073).
        sequence = items if listed else list(parts.kept)
        if request.cursor is not None and position >= len(sequence):
            # No page of this result starts there (PK-MCP-063).
            return fail(ctx.catalog.make("mcp-context-serving.cursor-invalid"))
        page = sequence[position : position + limit]
        following = position + limit
        shown = [item for item in page if id(item) not in outside]
        left_out = [item for item in page if id(item) in outside]
        commit = snapshot.revision["commit"]
        data = {
            "cacheKey": key,
            "items": [listing.entry(item, commit, kinds) for item in shown],
            "nextCursor": (
                listing.encode_cursor(
                    snapshot.generation, arguments, access, following
                )
                if following < len(sequence)
                else None
            ),
            "excluded": assembly.excluded_report(
                (),
                [(item, REASON_PIN) for item in left_out],
                pinned,
                len(parts.pin_excluded),
                listed,
            ),
        }
        return result(
            ctx,
            COMMAND,
            data=data,
            snapshot=snapshot,
            names=[item.typed_name() for item in shown],
        )

    return cached(ctx, TOOL, key, build)
