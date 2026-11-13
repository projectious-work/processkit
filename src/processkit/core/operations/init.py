"""``processkit init`` (PK-STORE-060, PK-CLI-037, PK-CLI-038)."""

from __future__ import annotations

from dataclasses import dataclass

from processkit.core import paths
from processkit.core.config.project import FILE_NAME
from processkit.core.kernel.result import OperationResult
from processkit.core.operations.common import result
from processkit.core.operations.context import Context
from processkit.core.writes.gitignore import with_block
from processkit.core.writes.pipeline import NONE, execute
from processkit.core.writes.plan import READ_LIMIT, build_plan

COMMAND = "init"
CONTENT_DIRECTORY = "context"
PROJECT_FILE = (
    f'schema-version = 1\n\n[content]\ndirectory = "{CONTENT_DIRECTORY}"\n'
).encode()
IGNORE_FILE = ".gitignore"


@dataclass(frozen=True)
class InitRequest:
    dry_run: str = NONE
    yes: bool = False


def run(ctx: Context, request: InitRequest) -> OperationResult:
    """Plan configuration and the ignore block; always confirm."""
    assert ctx.root is not None
    ignore_path = paths.join(ctx.root, IGNORE_FILE)
    existing = None
    if ctx.fs.lstat(ignore_path) is not None:
        try:
            existing = ctx.fs.read_bytes(ignore_path, READ_LIMIT, root=ctx.root)
        except OSError:
            # Gone, a link out of the root, or no file: planned as new;
            # the write path refuses a link in its place.
            existing = None
    plan = build_plan(
        ctx.fs,
        operation=COMMAND,
        root=ctx.root,
        release=ctx.release,
        contents={FILE_NAME: PROJECT_FILE, IGNORE_FILE: with_block(existing)},
        always_confirm=True,
        directories=(CONTENT_DIRECTORY,),
    )
    if ctx.fs.lstat(paths.join(ctx.root, FILE_NAME)) is not None:
        made = ctx.catalog.make("cli.already-initialized", root=ctx.root)
        return result(ctx, COMMAND, diagnostics=[made], plan=plan)
    written = execute(
        plan,
        fs=ctx.fs,
        git=ctx.git,
        catalog=ctx.catalog,
        confirmer=ctx.confirmer,
        interrupt=ctx.interrupt,
        dry_run=request.dry_run,
        yes=request.yes,
    )
    return result(ctx, COMMAND, plan=plan, written=written)
