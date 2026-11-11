"""Use cases behind a serving session: loading the served state."""

from __future__ import annotations

from processkit.core import paths
from processkit.core.config.project import LOCK_NAME, ProjectConfig
from processkit.core.operations.context import Context, read_project
from processkit.core.operations.repository import open_snapshot
from processkit.core.ports import (
    DIRECTORY,
    FAILED,
    PASSED,
    UNAVAILABLE,
    CheckOutcome,
    FileSystem,
    GitReader,
)
from processkit.core.serving.snapshot import Loaded

_SKIPPED = CheckOutcome(UNAVAILABLE)


def load_state(base: Context, fs: FileSystem, git: GitReader) -> Loaded:
    """Load and validate the repository of ``base.root`` once.

    Errors of the working copy, the configuration, or the upstreams do
    not raise: they give a blocked state (baseline N-10)."""
    root = base.root
    assert root is not None
    ctx = base.for_request(
        fs=fs,
        git=git,
        project=ProjectConfig(),
        project_bytes=None,
        config_diagnostics=[],
        request=None,
    )
    catalog = ctx.catalog
    found = fs.stat(root)
    if found is None or found.kind != DIRECTORY:
        made = catalog.make("cli.root-not-found", directory=root)
        return _blocked(made, working_copy=CheckOutcome(FAILED, made.code))
    top = git.toplevel(root)
    if top is None or fs.real_path(top) != root:
        made = catalog.make("storage.not-a-working-copy", root=root)
        return _blocked(made, working_copy=CheckOutcome(FAILED, made.code))
    if fs.lstat(paths.join(root, "processkit.toml")) is None:
        made = catalog.make("cli.root-not-found", directory=root)
        return _blocked(made, configuration=CheckOutcome(FAILED, made.code))
    usable = read_project(ctx)
    errors = [d for d in ctx.diagnostics if d.is_error]
    if not usable or errors:
        return Loaded(
            snapshot=None,
            blocking=tuple(ctx.diagnostics),
            configuration=CheckOutcome(FAILED, errors[0].code),
            lock=_SKIPPED,
            upstreams=_SKIPPED,
        )
    names = [entry["name"] for entry in ctx.project.upstreams]
    present = fs.lstat(paths.join(root, LOCK_NAME)) is not None
    lock, upstreams = ctx.upstreams.health(names, present)
    if lock.outcome != PASSED:
        upstreams = _SKIPPED
    notices = tuple(ctx.diagnostics)
    opened = open_snapshot(ctx)
    return Loaded(
        snapshot=opened.snapshot,
        blocking=tuple(opened.diagnostics),
        project=ctx.project,
        project_bytes=ctx.project_bytes,
        notices=notices,
        lock=lock,
        upstreams=upstreams,
    )


def _blocked(made, **outcomes: CheckOutcome) -> Loaded:
    checks = {
        "working_copy": CheckOutcome(PASSED),
        "configuration": _SKIPPED,
        "lock": _SKIPPED,
        "upstreams": _SKIPPED,
    }
    if "working_copy" in outcomes:
        checks["configuration"] = _SKIPPED
    checks.update(outcomes)
    return Loaded(snapshot=None, blocking=(made,), **checks)
