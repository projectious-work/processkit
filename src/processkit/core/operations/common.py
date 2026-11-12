"""Helpers shared by the operations."""

from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import replace
from typing import Any

from processkit.core.config.project import FILE_NAME, LOCK_NAME
from processkit.core.inheritance.declarations import typed_name
from processkit.core.kernel.diagnostics import Diagnostic, ordered
from processkit.core.kernel.result import OperationResult
from processkit.core.ontology.kinds import KindInfo
from processkit.core.operations.context import Context
from processkit.core.ports import AccessSet
from processkit.core.repository.itemset import Item, Snapshot
from processkit.core.repository.revision import read_state
from processkit.core.writes.pipeline import Written
from processkit.core.writes.plan import Plan

WRITING_COMMANDS = frozenset(
    {"init", "create", "apply", "format", "lock", "migrate", "fetch"}
)


def result(
    ctx: Context,
    command: str,
    *,
    data: Any = None,
    diagnostics: Iterable[Diagnostic] = (),
    snapshot: Snapshot | None = None,
    plan: Plan | None = None,
    written: Written | None = None,
    names: Iterable[str] = (),
    text: dict[str, Any] | None = None,
    addressed: tuple[str, str, str] | None = None,
) -> OperationResult:
    """Build the result with diagnostics in the order of I-03.
    ``addressed`` is the identity a single-item command names."""
    found = list(diagnostics)
    signal = None
    changes = () if command in WRITING_COMMANDS else None
    if written is not None:
        found += written.diagnostics
        signal = written.signal
        changes = tuple(change.to_json() for change in written.changes)
    if snapshot is not None:
        found += repository_diagnostics(snapshot, command, addressed)
    if command == "validate":
        # PK-INH-045 with review F-07: an error in every form of
        # ``validate``, also when no snapshot could be opened.
        found = [
            replace(made, severity="error")
            if made.code == LOCK_OUTDATED
            else made
            for made in found
        ]
    revision = snapshot.revision if snapshot else basic_revision(ctx)
    return OperationResult(
        command=command,
        data=data,
        diagnostics=ordered(ctx.diagnostics, found),
        root=ctx.root,
        revision=revision,
        generation=snapshot.generation if snapshot else None,
        plan=plan.to_json() if plan else None,
        changes=changes,
        names=tuple(names),
        signal=signal,
        text=text or {},
    )


LOCK_OUTDATED = "inheritance.lock-outdated"


SINGLE_ITEM_COMMANDS = frozenset({"get item", "describe"})


def repository_diagnostics(
    snapshot: Snapshot,
    command: str,
    addressed: tuple[str, str, str] | None = None,
) -> list[Diagnostic]:
    """Findings of the resolution that no served item carries.

    Repository-scoped findings (the lock, the upstreams, the winners
    and lists of the configuration) are reported by every command; in
    ``validate`` an outdated lock is an error (PK-INH-045, F-07).

    An item-scoped finding (``inheritance.winner-missing``) belongs to
    the identity in its evidence (integration loop 1, IL4-06):
    ``validate`` reports it as an error; a single-item command reports
    it only when it addresses that identity; a command that returns
    many items reports it as a warning, so that the item is not left
    out silently and one unresolved identity does not fail the
    command."""
    wanted = typed_name(addressed) if addressed else None
    served = addressed is not None and snapshot.find(*addressed) is not None
    out = []
    for made in snapshot.diagnostics:
        concerns = (made.evidence or {}).get("item")
        if command == "validate" or not _item_scoped(made):
            out.append(made)
        elif command in SINGLE_ITEM_COMMANDS:
            if concerns != wanted:
                continue
            # The addressed identity: an error when the finding leaves
            # it unserved, a warning when another upstream provides it.
            out.append(replace(made, severity="warning") if served else made)
        else:
            out.append(replace(made, severity="warning"))
    return out


def _item_scoped(made: Diagnostic) -> bool:
    """A finding that concerns one item identity: scope ``item``, or
    ``inheritance.upstream-invalid`` that names the item an upstream
    error concerns (verification round 1, O-3)."""
    if made.scope == "item":
        return True
    named = (made.evidence or {}).get("item")
    return made.code == "inheritance.upstream-invalid" and bool(named)


def access_of(ctx: Context, snapshot: Snapshot) -> AccessSet:
    """The access set of the request (one per request, PK-MCP-080)."""
    if ctx.request is not None:
        return ctx.request.access
    return ctx.access.access_set(ctx.principal, snapshot.served())


def pinned_of(ctx: Context) -> tuple[str, ...]:
    """The sorted pinned profiles of the request; empty for the CLI."""
    return tuple(ctx.request.pinned) if ctx.request is not None else ()


def basic_revision(ctx: Context) -> dict[str, Any] | None:
    """Revision of the selected root when no snapshot was opened.

    Without loaded items, every uncommitted path below the content
    directory counts, besides ``processkit.toml`` and ``processkit.lock``.
    """
    if ctx.root is None:
        return None
    commit, status, known = read_state(ctx.git, ctx.root)
    dirty = status.all_paths()
    content = ctx.project.content_directory + "/"
    uncommitted = (
        commit is None
        or not known
        or any(
            path in (FILE_NAME, LOCK_NAME) or path.startswith(content)
            for path in dirty
        )
    )
    return {"commit": commit, "uncommitted": uncommitted}


class Cancelled(Exception):
    """The request was cancelled or timed out; its work stops."""


def check_cancelled(ctx: Context) -> None:
    """Stop the work of a serving request whose cancel flag is set
    (PK-MCP-040). The CLI handles its own signals and is not checked."""
    if ctx.request is not None and ctx.interrupt.requested() is not None:
        raise Cancelled


CACHE_HIT = "mcp-context-serving.cache-hit"
CACHE_MISS = "mcp-context-serving.cache-miss"


def cached(
    ctx: Context,
    tool: str,
    key: str,
    build: Callable[[], OperationResult],
) -> OperationResult:
    """Answer from the result cache of the session, or assemble and
    store. The cache state goes to the log, never into the result
    (PK-MCP-086)."""
    cache = ctx.cache
    source = ctx.request.state.source_digest if ctx.request else ""
    found = cache.get(key, source) if cache is not None else None
    event = CACHE_HIT if found is not None else CACHE_MISS
    ctx.log(
        "info",
        event,
        f"{tool} answered {'from the cache' if found else 'by assembly'}",
        fields={"tool": tool, "cacheKey": key},
        operation=tool,
    )
    if found is not None:
        return found
    check_cancelled(ctx)
    made = build()
    check_cancelled(ctx)
    if cache is not None:
        cache.put(key, source, made)
    return made


def resolve_kind(
    ctx: Context, snapshot: Snapshot, token: str, exact: bool = False
) -> tuple[KindInfo | None, list[Diagnostic]]:
    """Resolve a TYPE operand (PK-CLI-049), or with ``exact`` the
    case-sensitive ``kind`` argument of a tool (PK-CONT-019)."""
    kinds = snapshot.kinds
    info = kinds.get(token) if exact else kinds.resolve(token)
    if info is None:
        return None, [
            ctx.catalog.make("content-kinds.unknown-kind", kind=token)
        ]
    return info, []


def not_found(ctx: Context, kind: str, namespace: str, name: str) -> Diagnostic:
    return ctx.catalog.make(
        "mcp-context-serving.item-not-found",
        kind=kind,
        namespace=namespace,
        name=name,
    )


def invalid_argument(ctx: Context, argument: str, reason: str) -> Diagnostic:
    return ctx.catalog.make(
        "mcp-context-serving.invalid-argument",
        evidence={"argument": argument},
        argument=argument,
        reason=reason,
    )


def find_item(
    ctx: Context, snapshot: Snapshot, kind: str, namespace: str, name: str
) -> Item | None:
    """Find a served item the principal may get; a forbidden item and
    a missing item take the same path (PK-ACC-023)."""
    item = snapshot.find(kind, namespace, name)
    access = access_of(ctx, snapshot)
    if item is None or not access.may("get", kind, namespace, name):
        return None
    return item
