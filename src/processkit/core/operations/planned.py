"""Shared steps of the commands that write items."""

from __future__ import annotations

from collections.abc import Iterable, Mapping

from processkit.core import paths
from processkit.core.config.project import FILE_NAME, LOCK_NAME
from processkit.core.kernel.diagnostics import Diagnostic
from processkit.core.kernel.digest import sha256_digest
from processkit.core.operations.context import Context
from processkit.core.operations.repository import open_snapshot
from processkit.core.repository.itemset import Snapshot
from processkit.core.writes.overlay import OverlayFS
from processkit.core.writes.pipeline import Written, execute
from processkit.core.writes.plan import Plan, current_digest


def validate_overlay(
    ctx: Context, contents: Mapping[str, bytes], hidden: Iterable[str] = ()
) -> tuple[Snapshot | None, list[Diagnostic]]:
    """Open the repository with planned files laid over it and hidden
    files (those a plan deletes) removed. Without a snapshot the
    diagnostics say why."""
    assert ctx.root is not None
    root = ctx.root
    overlay = OverlayFS(
        ctx.fs,
        {paths.join(root, path): data for path, data in contents.items()},
        [paths.join(root, path) for path in hidden],
    )
    opened = open_snapshot(ctx, fs=overlay)
    return opened.snapshot, opened.diagnostics


def validate_planned(
    ctx: Context, contents: Mapping[str, bytes]
) -> list[Diagnostic]:
    """Validate planned files in the context of the repository."""
    snapshot, problems = validate_overlay(ctx, contents)
    if snapshot is None:
        return problems
    found: list[Diagnostic] = []
    for item in snapshot.items:
        if item.local_paths() & set(contents):
            found += item.diagnostics
    return found


def bound_inputs(ctx: Context, snapshot: Snapshot) -> dict[str, str | None]:
    """Inputs a plan depends on besides its targets (PK-CLI-012).

    ``processkit.toml`` and every repository file that was read to
    validate the planned content.
    """
    bound: dict[str, str | None] = {
        FILE_NAME: sha256_digest(ctx.project_bytes or b"")
    }
    for item in snapshot.items:
        if item.upstream is None:
            bound.update(item.file_digests)
        bound.update(dict(item.override_files))
    # Inherited items come from the lock: bind it too.
    bound[LOCK_NAME] = current_digest(ctx.fs, snapshot.root, LOCK_NAME)
    return bound


def write(
    ctx: Context, plan: Plan, dry_run: str, yes: bool, checks=None
) -> Written:
    """Run the write pipeline with the ports of the context."""
    return execute(
        plan,
        fs=ctx.fs,
        git=ctx.git,
        catalog=ctx.catalog,
        confirmer=ctx.confirmer,
        interrupt=ctx.interrupt,
        dry_run=dry_run,
        yes=yes,
        checks=checks,
    )
