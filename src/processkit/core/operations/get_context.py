"""``get context``: the MCP ``get_context`` operation (PK-MCP-020,
PK-CLI-007). The CLI and the MCP server call this one function."""

from __future__ import annotations

from dataclasses import dataclass

from processkit.core.kernel.result import OperationResult
from processkit.core.operations.common import (
    access_of,
    cached,
    check_cancelled,
    decide_candidates,
    invalid_argument,
    pinned_of,
    result,
    tables,
    verb_of,
)
from processkit.core.operations.context import Context
from processkit.core.operations.repository import open_snapshot
from processkit.core.serving import assembly, listing, matching, profiles
from processkit.core.serving.arguments import (
    ArgumentError,
    normalize_context,
)

COMMAND = "get context"
TOOL = "get_context"


@dataclass(frozen=True)
class ContextRequest:
    """Arguments of ``get_context``; None means not given. ``exact``
    is the case-sensitive kind comparison of the MCP tool; the CLI
    resolves ``--kind`` like a TYPE operand (baseline N-27)."""

    task: str | None = None
    profiles: tuple[str, ...] | None = None
    paths: tuple[str, ...] | None = None
    kinds: tuple[str, ...] | None = None
    level: int | None = None
    excluded: bool | None = None
    exact: bool = False


def run(ctx: Context, request: ContextRequest) -> OperationResult:
    opened = open_snapshot(ctx)
    if opened.snapshot is None:
        return result(ctx, COMMAND, diagnostics=opened.diagnostics)
    snapshot = opened.snapshot

    def fail(*made) -> OperationResult:
        return result(ctx, COMMAND, diagnostics=made, snapshot=snapshot)

    kinds = request.kinds
    if kinds is not None and not request.exact:
        resolved = []
        for token in kinds:
            info = tables(ctx, snapshot)[0].resolve(token)
            if info is None:
                return fail(
                    ctx.catalog.make("content-kinds.unknown-kind", kind=token)
                )
            resolved.append(info.kind)
        kinds = tuple(resolved)
    try:
        arguments = normalize_context(
            request.task,
            request.profiles,
            request.paths,
            kinds,
            request.level,
            request.excluded,
        )
    except ArgumentError as error:
        return fail(invalid_argument(ctx, error.argument, error.reason))
    unknown = profiles.unknown(arguments.profiles, snapshot.profiles)
    if unknown:
        return fail(
            *(
                ctx.catalog.make(
                    "mcp-context-serving.unknown-profile",
                    evidence={"profile": name},
                    profile=name,
                )
                for name in unknown
            )
        )
    pinned = pinned_of(ctx)
    access = access_of(ctx, snapshot)
    key = listing.cache_key(
        ctx.release,
        TOOL,
        arguments.document(pinned),
        snapshot.generation,
        access.digest,
    )

    verb = verb_of(TOOL)
    decide_candidates(ctx, snapshot, verb, arguments.requested_kinds)
    visible, _ = tables(ctx, snapshot)

    def build() -> OperationResult:
        wanted = arguments.requested_kinds
        readable = [
            item
            for item in snapshot.served()
            if item.kind in wanted
            and access.may(verb, item.kind, item.namespace, item.name or "")
        ]
        check_cancelled(ctx)
        selection = matching.select(
            readable,
            pinned,
            arguments.profiles,
            arguments.task,
            arguments.paths,
        )
        data = assembly.context_data(
            selection,
            key,
            arguments.level,
            arguments.excluded,
            snapshot.revision["commit"],
            visible,
        )
        warnings = []
        if selection.filter.outside:
            outside = list(selection.filter.outside)
            warnings.append(
                ctx.catalog.make(
                    "mcp-context-serving.profiles-outside-pin",
                    evidence={"profiles": outside},
                    profiles=", ".join(outside),
                )
            )
        return result(
            ctx,
            COMMAND,
            data=data,
            diagnostics=warnings,
            snapshot=snapshot,
            names=[match.item.typed_name() for match in selection.entries],
        )

    return cached(ctx, TOOL, key, build)
