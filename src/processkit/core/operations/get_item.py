"""``get TYPE NAME`` and ``describe``: the MCP ``get`` and ``explain``
operations (PK-MCP-061, PK-MCP-065 as consumed)."""

from __future__ import annotations

from dataclasses import dataclass

from processkit.core.kernel.result import OperationResult
from processkit.core.ontology.references import ROOT
from processkit.core.operations.common import (
    find_item,
    invalid_argument,
    not_found,
    pinned_of,
    resolve_kind,
    result,
)
from processkit.core.operations.context import Context
from processkit.core.operations.repository import open_snapshot
from processkit.core.serving.profiles import within
from processkit.core.serving.status import full_status
from processkit.core.serving.views import UnknownSection, view

GET = "get item"
MAX_SECTION = 1024
DESCRIBE = "describe"


@dataclass(frozen=True)
class GetRequest:
    kind: str
    name: str
    namespace: str | None = None
    level: int | None = None
    section: str | None = None
    exact: bool = False


def _locate(ctx: Context, command: str, request: GetRequest):
    opened = open_snapshot(ctx)
    if opened.snapshot is None:
        return None, None, result(ctx, command, diagnostics=opened.diagnostics)
    snapshot = opened.snapshot
    info, problems = resolve_kind(ctx, snapshot, request.kind, request.exact)
    if info is None:
        return (
            None,
            None,
            result(ctx, command, diagnostics=problems, snapshot=snapshot),
        )
    namespace = request.namespace or ROOT
    item = find_item(ctx, snapshot, info.kind, namespace, request.name)
    if item is None:
        made = not_found(ctx, info.kind, namespace, request.name)
        return (
            None,
            None,
            result(
                ctx,
                command,
                diagnostics=[made],
                snapshot=snapshot,
                addressed=(info.kind, namespace, request.name),
            ),
        )
    return snapshot, item, None


def get(ctx: Context, request: GetRequest) -> OperationResult:
    """Serve one item at a level, or one section, with full status."""
    snapshot, item, failed = _locate(ctx, GET, request)
    if failed is not None:
        return failed
    level = request.level
    if level is None:
        level = 2 if request.section is not None else 1
    problem = None
    section = request.section
    if section is not None and not 1 <= len(section) <= MAX_SECTION:
        problem = invalid_argument(
            ctx, "section", f"it is empty or longer than {MAX_SECTION}"
        )
    elif level not in (0, 1, 2):
        problem = invalid_argument(ctx, "level", "it is not 0, 1, or 2")
    elif level == 2 and request.section is None:
        problem = invalid_argument(ctx, "level", "level 2 needs a section")
    elif level != 2 and request.section is not None:
        problem = invalid_argument(ctx, "section", "a section needs level 2")
    if problem is not None:
        return result(
            ctx,
            GET,
            diagnostics=[problem],
            snapshot=snapshot,
            addressed=item.key,
        )
    try:
        data = view(item, level, request.section)
    except UnknownSection:
        made = ctx.catalog.make(
            "content-kinds.unknown-section",
            file=item.path,
            section=request.section,
        )
        return result(
            ctx, GET, diagnostics=[made], snapshot=snapshot, addressed=item.key
        )
    if level == 2 and "section" not in data["disclosure"]:
        # An invalid item is served without content, so it has no
        # section with any key (PK-CONT-015).
        made = ctx.catalog.make(
            "content-kinds.unknown-section",
            file=item.path,
            section=request.section,
        )
        return result(
            ctx, GET, diagnostics=[made], snapshot=snapshot, addressed=item.key
        )
    data["status"] = full_status(item, snapshot.revision["commit"])
    return result(
        ctx,
        GET,
        data=data,
        snapshot=snapshot,
        names=[item.typed_name()],
        addressed=item.key,
    )


def describe(ctx: Context, request: GetRequest) -> OperationResult:
    """Provenance, applicability basis, and validation status."""
    snapshot, item, failed = _locate(ctx, DESCRIBE, request)
    if failed is not None:
        return failed
    pinned = pinned_of(ctx)
    shown = view(item, 0)
    shown["status"] = full_status(item, snapshot.revision["commit"])
    declared = item.spec.get("applicability") if item.valid else None
    profiles = declared.get("profiles") if isinstance(declared, dict) else None
    triggers = item.spec.get("triggers") if item.valid else None
    data = {
        "item": shown,
        "applicability": {
            "alwaysOn": bool(item.valid and item.spec.get("alwaysOn", False)),
            "profiles": list(profiles) if profiles is not None else None,
            "labels": dict(item.labels) if item.valid else {},
            "triggers": list(triggers) if isinstance(triggers, list) else [],
            "withinPin": within(item, pinned) if pinned else None,
        },
    }
    return result(
        ctx, DESCRIBE, data=data, snapshot=snapshot, addressed=item.key
    )
