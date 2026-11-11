"""Opens the selected repository as a validated snapshot."""

from __future__ import annotations

from dataclasses import dataclass

import processkit.core.kinds  # noqa: F401  (registers the kind rules)
from processkit.core import paths
from processkit.core.config.project import FILE_NAME, LOCK_NAME
from processkit.core.kernel.diagnostics import Diagnostic
from processkit.core.kernel.digest import sha256_digest
from processkit.core.operations.context import Context
from processkit.core.ports import FileSystem
from processkit.core.repository import revision
from processkit.core.repository.itemset import Item, Snapshot
from processkit.core.repository.loader import Loader
from processkit.core.validation.engine import Engine


@dataclass
class Opened:
    """A snapshot, or the diagnostics that prevented one."""

    snapshot: Snapshot | None
    diagnostics: list[Diagnostic]


def make_loader(ctx: Context, fs: FileSystem | None = None) -> Loader:
    """Loader over the selected root."""
    assert ctx.root is not None
    return Loader(
        fs or ctx.fs,
        ctx.root,
        ctx.project.content_directory,
        ctx.settings.limits,
        ctx.catalog,
        ctx.services.kinds,
        ctx.services.kinds_data["extensionLocation"],
    )


def make_engine(ctx: Context) -> Engine:
    services = ctx.services
    return Engine(
        ctx.catalog,
        services.kinds,
        services.registry,
        services.schemas,
        services.release["contentApiVersions"],
        ctx.project.profiles,
        ctx.settings.redaction_patterns,
        services.kinds_data["extensionLocation"],
    )


def missing_upstreams(ctx: Context) -> list[Diagnostic]:
    """``cli.upstream-not-fetched`` for every unavailable upstream."""
    names = [entry["name"] for entry in ctx.project.upstreams]
    return [
        ctx.catalog.make("cli.upstream-not-fetched", upstream=name)
        for name in ctx.upstreams.missing(names)
    ]


def open_snapshot(
    ctx: Context,
    *,
    draft: Item | None = None,
    fs: FileSystem | None = None,
    needs_upstreams: bool = True,
) -> Opened:
    """Load, validate, and attribute the repository (offline).

    Within a serving request the snapshot of the request is returned,
    so one request sees one generation (invariant I-14)."""
    assert ctx.root is not None
    if ctx.request is not None and draft is None and fs is None:
        state = ctx.request.state
        return Opened(state.snapshot, list(state.loaded.blocking))
    missing = missing_upstreams(ctx) if needs_upstreams else []
    if missing:
        return Opened(None, missing)
    loader = make_loader(ctx, fs)
    items = loader.load(ctx.project.document_sources)
    if draft is not None:
        items = [
            item
            for item in items
            if not (
                item.identified and draft.identified and item.key == draft.key
            )
        ]
        items.append(draft)
    validated = make_engine(ctx).validate(items)
    commit = ctx.git.head_commit(ctx.root)
    status = ctx.git.status(ctx.root)
    stored = [item for item in items if not item.draft]
    revision.mark_uncommitted(stored, commit, status)
    rev = revision.revision_object(
        commit, status, stored, (FILE_NAME, LOCK_NAME)
    )
    reader = fs or ctx.fs
    limit = ctx.services.keys.max_bytes
    lock_path = paths.join(ctx.root, LOCK_NAME)
    lock = (
        sha256_digest(reader.read_bytes(lock_path, limit))
        if reader.lstat(lock_path)
        else None
    )
    config = sha256_digest(ctx.project_bytes or b"")
    snapshot = Snapshot(
        root=ctx.root,
        items=items,
        kinds=validated.kinds,
        registry=validated.registry,
        revision=rev,
        generation=revision.generation(rev, config, lock, stored),
        containers=validated.containers,
    )
    return Opened(snapshot, [])
