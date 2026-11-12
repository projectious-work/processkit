"""The connection briefing as a use case (PK-PROD-008, PK-MCP-069)."""

from __future__ import annotations

from processkit.core.operations.common import (
    basic_revision,
    decide_candidates,
    is_remote,
    verb_of,
)
from processkit.core.operations.context import Context
from processkit.core.operations.repository import open_snapshot
from processkit.core.serving import briefing

BUDGET_KEY = "briefing.budget-bytes"
OVER_BUDGET = "mcp-context-serving.briefing-over-budget"


def budget(ctx: Context) -> int:
    """``briefing.budget-bytes`` of ``processkit.toml`` or its default."""
    # A value that is set was checked when the configuration was
    # loaded (integer, within the range); an invalid one blocks serving.
    return ctx.project.values.get(
        BUDGET_KEY, ctx.services.keys.default(BUDGET_KEY)
    )


def run(ctx: Context) -> str:
    """The server instructions of the request's principal."""
    rc = ctx.request
    state = rc.state
    limit = budget(ctx)
    if state.snapshot is not None:
        # Candidates (baseline N-16): every indexed item with ``list``
        # and every always-on Standard with ``get``, before the pin.
        decide_candidates(
            ctx,
            state.snapshot,
            verb_of("briefing index"),
            briefing.INDEX_KINDS,
        )
        decide_candidates(
            ctx,
            state.snapshot,
            verb_of("briefing rules of always-on standards"),
            ("Standard",),
            only=lambda item: item.valid and item.spec.get("alwaysOn") is True,
        )
    snapshot, revision = state.snapshot, state.revision
    if is_remote(ctx):
        # The view of the principal: its items and the revision of
        # its items (verification round 1, V-02 to V-04).
        snapshot = open_snapshot(ctx).snapshot
        revision = snapshot.revision if snapshot else basic_revision(ctx)
    text, form = briefing.build(snapshot, revision, rc.access, rc.pinned, limit)
    if form == briefing.FALLBACK:
        ctx.log(
            "warning",
            OVER_BUDGET,
            "the always-on rules and the index exceed the briefing budget",
            fields={"limit": BUDGET_KEY, "maximum": limit},
            operation="briefing",
        )
    return text
