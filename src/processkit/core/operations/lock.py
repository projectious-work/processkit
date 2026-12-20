"""``processkit lock [--update] [UPSTREAM...]`` (PK-INH-002, -020,
-041 to -044, -057, -058; PK-CLI-004, -044; PK-SEC-018; plan section
4.13). The only writer of ``processkit.lock`` (invariant I-33); it
resolves only from the local cache and receives no fetcher."""

from __future__ import annotations

from dataclasses import dataclass

from processkit.core.config.project import FILE_NAME, LOCK_NAME
from processkit.core.inheritance import (
    changes,
    declarations,
    lockfile,
    locking,
    service,
)
from processkit.core.inheritance.lockfile import Lock, LockError
from processkit.core.kernel.diagnostics import Diagnostic
from processkit.core.kernel.digest import sha256_digest
from processkit.core.kernel.result import OperationResult
from processkit.core.operations.common import result
from processkit.core.operations.context import Context
from processkit.core.operations.planned import write
from processkit.core.operations.repository import (
    inheritance_env,
    make_loader,
)
from processkit.core.writes.pipeline import NONE
from processkit.core.writes.plan import build_plan, current_digest

COMMAND = "lock"


@dataclass(frozen=True)
class LockRequest:
    update: bool = False
    upstreams: tuple[str, ...] = ()
    dry_run: str = NONE
    yes: bool = False


def _valid(ctx: Context, data: bytes) -> list[Diagnostic]:
    """The planned content is a lock by the schema, in every mode."""
    try:
        lockfile.parse(data, ctx.settings.limits, ctx.services.schemas)
    except LockError as error:
        return [service.lock_error(ctx.catalog, error)]
    return []


def run(ctx: Context, request: LockRequest) -> OperationResult:
    assert ctx.root is not None
    catalog = ctx.catalog
    env = inheritance_env(ctx)
    cache = ctx.upstreams.cache(ctx.fs, ctx.root)
    declared = declarations.upstreams(ctx.project)
    names = {decl.name for decl in declared}
    if request.upstreams and not request.update:
        made = catalog.make(
            "cli.unexpected-argument", argument=request.upstreams[0]
        )
        return result(ctx, COMMAND, diagnostics=[made])
    unknown = [
        catalog.make(
            "inheritance.unknown-upstream",
            evidence={"upstream": name},
            upstream=name,
        )
        for name in dict.fromkeys(request.upstreams)
        if name not in names
    ]
    if unknown:
        return result(ctx, COMMAND, diagnostics=unknown)
    read = service.read_lock(env, ctx.fs, ctx.root, ctx.project)
    if read.state == lockfile.BROKEN:
        # The author repairs or removes the file (baseline N-10).
        return result(ctx, COMMAND, diagnostics=read.diagnostics)
    current = read.lock or Lock()
    update = set(request.upstreams) if request.upstreams else set()
    if request.update and not request.upstreams:
        update = names
    planned = locking.new_lock(env, cache, declared, current, update)
    found = list(planned.diagnostics)
    if planned.failed:
        return result(ctx, COMMAND, diagnostics=found)
    new = planned.lock
    data = changes.empty()
    if new != current:
        commit = ctx.git.head_commit(ctx.root)

        def local():
            return make_loader(ctx).load(ctx.project.document_sources)

        before, missing = service.effective_set(
            env, cache, current, ctx.project, local(), commit
        )
        for name in missing:
            # PK-INH-058: its items count as absent in the current lock.
            found.append(
                catalog.make(
                    "inheritance.previous-lock-unavailable",
                    evidence={"upstream": name},
                    upstream=name,
                )
            )
        after, missing = service.effective_set(
            env, cache, new, ctx.project, local(), commit
        )
        if missing:
            found += [service.not_fetched(catalog, name) for name in missing]
            return result(ctx, COMMAND, diagnostics=found)
        data = changes.summary(current, new, before, after)
    content = lockfile.serialize(new)
    inputs = {FILE_NAME: sha256_digest(ctx.project_bytes or b"")}
    for path in planned.inputs:
        inputs[path] = current_digest(ctx.fs, ctx.root, path)
    plan = build_plan(
        ctx.fs,
        operation=COMMAND,
        root=ctx.root,
        release=ctx.release,
        contents={LOCK_NAME: content},
        inputs=inputs,
    )
    # The summary is shown with the plan, before any prompt.
    ctx.confirmer.note(changes.lines(data), request.dry_run != NONE)
    written = write(
        ctx,
        plan,
        request.dry_run,
        request.yes,
        checks=lambda: _valid(ctx, content),
    )
    return result(
        ctx, COMMAND, data=data, diagnostics=found, plan=plan, written=written
    )
