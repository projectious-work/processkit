"""Helpers shared by the operations."""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any

from processkit.core.config.project import FILE_NAME, LOCK_NAME
from processkit.core.kernel.diagnostics import Diagnostic, ordered
from processkit.core.kernel.result import OperationResult
from processkit.core.ontology.kinds import KindInfo
from processkit.core.operations.context import Context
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
) -> OperationResult:
    """Build the result with diagnostics in the order of I-03."""
    found = list(diagnostics)
    signal = None
    changes = () if command in WRITING_COMMANDS else None
    if written is not None:
        found += written.diagnostics
        signal = written.signal
        changes = tuple(change.to_json() for change in written.changes)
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


def resolve_kind(
    ctx: Context, snapshot: Snapshot, token: str
) -> tuple[KindInfo | None, list[Diagnostic]]:
    """Resolve a TYPE operand (PK-CLI-049, PK-CONT-019)."""
    info = snapshot.kinds.resolve(token)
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
    """Find a served item the local principal may read."""
    item = snapshot.find(kind, namespace, name)
    if item is None or not ctx.access.readable("get", kind, namespace, name):
        return None
    return item
