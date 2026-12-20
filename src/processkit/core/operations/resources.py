"""MCP resources and prompts as use cases (PK-MCP-023, -067, -068).

These operations have no tool result; a failure is one diagnostic,
raised as ``Refused``, which the adapter delivers as a JSON-RPC
error (baseline E-02)."""

from __future__ import annotations

from typing import Any

from processkit.core.kernel import jcs
from processkit.core.kernel.diagnostics import Diagnostic
from processkit.core.operations import get_item
from processkit.core.operations.common import (
    access_of,
    decide_candidates,
    is_remote,
    pinned_of,
    tables,
    verb_of,
)
from processkit.core.operations.context import Context
from processkit.core.operations.repository import open_snapshot
from processkit.core.repository.itemset import Snapshot
from processkit.core.serving import catalog, listing

NOT_FOUND = "mcp-context-serving.item-not-found"


class Refused(Exception):
    """The request is answered with exactly one diagnostic."""

    def __init__(self, diagnostic: Diagnostic) -> None:
        super().__init__(diagnostic.code)
        self.diagnostic = diagnostic


def _snapshot(ctx: Context) -> Snapshot:
    opened = open_snapshot(ctx)
    if opened.snapshot is None:
        raise Refused(opened.diagnostics[0])
    return opened.snapshot


def _not_found(ctx: Context, parts: tuple[str, str, str] | None) -> Refused:
    kind, namespace, name = parts or ("?", "?", "?")
    return Refused(
        ctx.catalog.make(NOT_FOUND, kind=kind, namespace=namespace, name=name)
    )


def _page(ctx: Context, snapshot: Snapshot, method: str, items, cursor: Any):
    size = min(listing.DEFAULT_LIMIT, ctx.settings.list_max_items)
    try:
        return catalog.page(
            items,
            method,
            cursor,
            size,
            snapshot.generation,
            access_of(ctx, snapshot).digest,
            pinned_of(ctx),
        )
    except listing.CursorError as error:
        code = "cursor-stale" if error.stale else "cursor-invalid"
        raise Refused(ctx.catalog.make(f"mcp-context-serving.{code}")) from None


def list_resources(
    ctx: Context, cursor: Any = None
) -> tuple[list[dict[str, Any]], str | None]:
    """One page of resource descriptors and the next cursor. The health
    resource is the first entry and counts against its page like an
    item. In a blocked state only the health resource is listed."""
    opened = open_snapshot(ctx)
    if opened.snapshot is None:
        return [catalog.health_resource()], None
    snapshot = opened.snapshot
    decide_candidates(ctx, snapshot, verb_of("resources/list"))
    served = snapshot.served()
    if is_remote(ctx):
        # An item of a kind the principal cannot resolve is not
        # listed (baseline N-19).
        kinds, _ = tables(ctx, snapshot)
        served = [item for item in served if kinds.get(item.kind or "")]
    items = catalog.listed(served, access_of(ctx, snapshot), pinned_of(ctx))
    shown, following, _ = _page(
        ctx, snapshot, "resources/list", [None, *items], cursor
    )
    rows = [
        catalog.health_resource() if item is None else catalog.resource(item)
        for item in shown
    ]
    return rows, following


def item_text(ctx: Context, parts: tuple[str, str, str] | None) -> str:
    """RFC 8785 text of ``get`` at level 1 for (kind, namespace, name);
    a missing and an unreadable item fail alike (PK-ACC-023)."""
    if parts is None:
        raise _not_found(ctx, None)
    kind, namespace, name = parts
    done = get_item.get(
        ctx, get_item.GetRequest(kind, name, namespace, level=1, exact=True)
    )
    if done.data is None:
        blocked = [d for d in done.diagnostics if d.category != "usage"]
        if blocked:
            raise Refused(blocked[0])
        raise _not_found(ctx, parts)
    return jcs.canonical_bytes(done.data).decode("utf-8")


def read_resource(ctx: Context, uri: Any) -> str:
    """The content of an item resource (PK-MCP-067)."""
    found = catalog.parse_uri(uri)
    if found is None:
        raise _not_found(ctx, None)
    namespace, kind, name = found
    return item_text(ctx, (kind, namespace, name))


def list_prompts(
    ctx: Context, cursor: Any = None
) -> tuple[list[dict[str, Any]], str | None]:
    """One page of prompts: valid Skills and ProcessSpecifications the
    caller may list, within the pinned set."""
    opened = open_snapshot(ctx)
    if opened.snapshot is None:
        return [], None
    snapshot = opened.snapshot
    decide_candidates(
        ctx, snapshot, verb_of("prompts/list"), catalog.PROMPT_KINDS
    )
    items = catalog.listed(
        snapshot.served(),
        access_of(ctx, snapshot),
        pinned_of(ctx),
        catalog.PROMPT_KINDS,
    )
    shown, following, _ = _page(ctx, snapshot, "prompts/list", items, cursor)
    return [catalog.prompt(item) for item in shown], following


def get_prompt(ctx: Context, name: Any) -> tuple[str | None, str]:
    """(description, message text) of one prompt (PK-MCP-068)."""
    found = catalog.parse_prompt(name)
    if found is None:
        raise _not_found(ctx, None)
    snapshot = _snapshot(ctx)
    text = item_text(ctx, found)
    item = snapshot.find(*found)
    summary = item.spec.get("summary") if item and item.valid else None
    return (summary if isinstance(summary, str) else None), text
