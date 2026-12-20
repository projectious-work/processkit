"""The one write path (invariant I-11; cli@v1 ``writing_commands``)."""

from __future__ import annotations

import errno
from collections.abc import Callable
from dataclasses import dataclass, field

from processkit.core import paths
from processkit.core.kernel.diagnostics import Diagnostic, DiagnosticCatalog
from processkit.core.kernel.digest import sha256_digest
from processkit.core.ports import (
    CONFIRMED,
    DECLINED,
    DIRECTORY,
    FILE,
    LINK,
    AtomicReplaceError,
    Confirmer,
    FileSystem,
    GitError,
    GitReader,
    Interrupt,
    LinkRefused,
    NotRegularFile,
)
from processkit.core.writes.plan import (
    DELETE,
    READ_LIMIT,
    FileChange,
    Plan,
    current_digest,
    deletable,
)

NONE = "none"
CLIENT = "client"
SERVER = "server"


@dataclass
class Written:
    """What a run of the pipeline did."""

    changes: list[FileChange] = field(default_factory=list)
    diagnostics: list[Diagnostic] = field(default_factory=list)
    signal: int | None = None


def _uncommitted(
    git: GitReader, catalog: DiagnosticCatalog, plan: Plan, severity: str | None
) -> list[Diagnostic]:
    """The committed-target check of PK-STORE-056."""
    targets = [c.path for c in plan.changes if c.action != "create"]
    try:
        status = git.status(plan.root, targets)
        failing = [path for path in targets if status.dirty(path)]
    except GitError:
        failing = targets
    return [
        catalog.make(
            "storage.target-not-committed",
            file=path,
            path=path,
            severity=severity,
        )
        for path in failing
    ]


def _contained(
    fs: FileSystem, catalog: DiagnosticCatalog, root: str, path: str
) -> Diagnostic | None:
    """Reject a target whose path passes a link or a nested repository.

    processkit never writes through a link (``paths.rejected``) and
    never into a nested repository (PK-STORE-001, PK-STORE-044).
    """
    current = root
    parts = path.split("/")
    for index, part in enumerate(parts):
        current = paths.join(current, part)
        found = fs.lstat(current)
        if found is None:
            return None
        if found.kind == LINK:
            return catalog.make(
                "storage.symlink-escape",
                file=path,
                path="/".join(parts[: index + 1]),
                reason="processkit never writes through a link",
            )
        last = index == len(parts) - 1
        if not last and fs.lstat(current + "/.git") is not None:
            return catalog.make("storage.undeclared-path", file=path, path=path)
    return None


def execute(
    plan: Plan,
    *,
    fs: FileSystem,
    git: GitReader,
    catalog: DiagnosticCatalog,
    confirmer: Confirmer,
    interrupt: Interrupt,
    dry_run: str = NONE,
    yes: bool = False,
    checks: Callable[[], list[Diagnostic]] | None = None,
) -> Written:
    """Run the ordered steps of a writing command."""
    done = Written()
    # A plan with a target it could not describe is refused before it
    # is shown (V3-02).
    done.diagnostics += blocked_targets(plan, fs, catalog)
    if done.diagnostics:
        return done
    confirmer.present(plan.to_json(), dry_run != NONE)
    for change in plan.changes:
        # Defense in depth: the pipeline deletes nothing outside the
        # cleanup prefix, whatever the planner asked for.
        if change.action == DELETE and not deletable(
            change.path, plan.cleanup, ()
        ):
            done.diagnostics.append(
                catalog.make("cli.internal-error", kind="DeleteOutsidePrefix")
            )
            return done
    for path in (*(c.path for c in plan.changes), *plan.directories):
        problem = _contained(fs, catalog, plan.root, path)
        if problem is not None:
            done.diagnostics.append(problem)
    if done.diagnostics:
        return done
    severity = "warning" if dry_run == CLIENT else None
    done.diagnostics += _uncommitted(git, catalog, plan, severity)
    if dry_run == CLIENT:
        return done
    refused = bool(done.diagnostics)
    if refused and dry_run == NONE:
        return done
    if checks is not None:
        done.diagnostics += checks()
    if dry_run == SERVER or any(d.is_error for d in done.diagnostics):
        return done
    if not plan.changes:
        return done
    if plan.confirmation_required and not yes:
        try:
            answer = confirmer.confirm(plan.to_json())
        except KeyboardInterrupt:
            done.signal = interrupt.requested() or 2
            done.diagnostics.append(
                catalog.make("cli.interrupted", signal=done.signal)
            )
            return done
        if answer != CONFIRMED:
            code = (
                "cli.confirmation-declined"
                if answer == DECLINED
                else "cli.confirmation-required"
            )
            done.diagnostics.append(catalog.make(code))
            return done
    for path, digest in plan.inputs:
        if current_digest(fs, plan.root, path) != digest:
            done.diagnostics.append(
                catalog.make("cli.plan-stale", file=path, path=path)
            )
    if not done.diagnostics:
        done.diagnostics += _uncommitted(git, catalog, plan, None)
    # Repeat the containment check after confirmation, immediately before
    # the first write: a link may have appeared while the prompt waited.
    checked = (*(c.path for c in plan.changes), *plan.directories)
    for path in checked:
        problem = _contained(fs, catalog, plan.root, path)
        if problem is not None:
            done.diagnostics.append(problem)
    if done.diagnostics:
        return done
    if plan.directories and _interrupted(done, catalog, interrupt):
        return done  # a directory is created by a write as well
    for directory in plan.directories:
        problem = _make_dirs(fs, catalog, plan.root, directory)
        if problem is not None:
            done.diagnostics.append(problem)
            return done
    try:
        _apply(plan, done, fs, git, catalog, interrupt)
    finally:
        done.changes.sort(key=lambda change: change.path)
    return done


def blocked_targets(
    plan: Plan, fs: FileSystem, catalog: DiagnosticCatalog
) -> list[Diagnostic]:
    """Why each existing target that the plan could not read is refused:
    a link on its path is ``storage.symlink-escape`` (processkit never
    writes through a link), a special file ``storage.special-file``,
    anything else that cannot be read ``cli.io-error``
    (``writes.precondition``, ``paths.rejected``; PK1-P8 verification
    round 3, V3-02). A target readable again by now changed after it
    was planned: ``cli.plan-stale``."""
    found: list[Diagnostic] = []
    for path in plan.blocked:
        problem = _contained(fs, catalog, plan.root, path)
        if problem is None:
            problem = _unreadable(fs, catalog, plan.root, path)
        found.append(problem)
    return found


def _unreadable(
    fs: FileSystem, catalog: DiagnosticCatalog, root: str, path: str
) -> Diagnostic:
    try:
        fs.read_bytes(paths.join(root, path), READ_LIMIT, root=root)
    except LinkRefused:
        return catalog.make(
            "storage.symlink-escape",
            file=path,
            path=path,
            reason="its target is outside its root",
        )
    except NotRegularFile as error:
        if error.errno != errno.EISDIR:
            return catalog.make("storage.special-file", file=path, path=path)
        return catalog.make(
            "cli.io-error", file=path, path=path, reason="IsADirectoryError"
        )
    except OSError as error:
        return catalog.make(
            "cli.io-error", file=path, path=path, reason=type(error).__name__
        )
    return catalog.make("cli.plan-stale", file=path, path=path)


def _make_dirs(
    fs: FileSystem, catalog: DiagnosticCatalog, root: str, directory: str
) -> Diagnostic | None:
    """Create a directory below the root, then check containment again.

    The port walks every component below the root by descriptor and
    follows no link (PK-STORE-013), so a link that appeared since the
    last check makes it fail. That link is reported as it was before
    the walk existed, by the containment check; any other failure is
    the caller's.
    """
    try:
        fs.make_dirs(paths.join(root, directory), root=root)
    except OSError:
        problem = _contained(fs, catalog, root, directory)
        if problem is None:
            raise
        return problem
    return _contained(fs, catalog, root, directory)


def present_only(plan: Plan, confirmer: Confirmer, dry_run: bool) -> None:
    """Show a plan that this run will not apply (an open manual action
    of ``migrate``); nothing else of the pipeline runs."""
    confirmer.present(plan.to_json(), dry_run)


def _failure(
    catalog: DiagnosticCatalog, path: str, error: Exception
) -> Diagnostic:
    if isinstance(error, AtomicReplaceError):
        code = "storage.atomic-replace-failed"
    elif isinstance(error, OSError):
        code = "storage.write-failed"
    else:
        return catalog.make("cli.internal-error", kind=type(error).__name__)
    return catalog.make(code, file=path, path=path, reason=type(error).__name__)


def _interrupted(
    done: Written, catalog: DiagnosticCatalog, interrupt: Interrupt
) -> bool:
    signal = interrupt.requested()
    if signal is None:
        return False
    done.signal = signal
    done.diagnostics.append(catalog.make("cli.interrupted", signal=signal))
    return True


def _apply(
    plan: Plan,
    done: Written,
    fs: FileSystem,
    git: GitReader,
    catalog: DiagnosticCatalog,
    interrupt: Interrupt,
) -> None:
    """Write every created and replaced file, then delete, then remove
    the directories the deletes left empty (PK-MIG-013). The first
    failure stops the run; ``done.changes`` holds what was changed."""
    deletes = [c for c in plan.changes if c.action == DELETE]
    for change in plan.changes:
        if change.action == DELETE:
            continue
        if _interrupted(done, catalog, interrupt):
            return
        target = paths.join(plan.root, change.path)
        try:
            problem = _contained(fs, catalog, plan.root, change.path)
            if problem is None:
                problem = _make_dirs(
                    fs, catalog, plan.root, paths.parent(change.path)
                ) or _contained(fs, catalog, plan.root, change.path)
            if problem is not None:
                done.diagnostics.append(problem)
                return
            fs.write_atomic(target, plan.contents[change.path], root=plan.root)
        except Exception as error:  # noqa: BLE001 - keep the change report
            done.diagnostics.append(_failure(catalog, change.path, error))
            return
        done.changes.append(change)
    for change in deletes:
        if _interrupted(done, catalog, interrupt):
            return
        try:
            problem = _delete_refused(plan, change, fs, git, catalog)
            if problem is not None:
                done.diagnostics.append(problem)
                return
            fs.remove_file(paths.join(plan.root, change.path), root=plan.root)
        except Exception as error:  # noqa: BLE001 - keep the change report
            done.diagnostics.append(_failure(catalog, change.path, error))
            return
        done.changes.append(change)
    if deletes:
        _remove_emptied(plan, deletes, done, fs, catalog)


def _delete_refused(
    plan: Plan,
    change: FileChange,
    fs: FileSystem,
    git: GitReader,
    catalog: DiagnosticCatalog,
) -> Diagnostic | None:
    """The checks immediately before one unlink (PK-MIG-004; PK1-P7
    plan review, finding 4): the path is inside the cleanup prefix, no
    component is a link, it is a regular file with the bound digest,
    and Git holds exactly that content, so Git can restore it."""
    path = change.path
    if not deletable(path, plan.cleanup, ()):
        return catalog.make("cli.internal-error", kind="DeleteOutsidePrefix")
    problem = _contained(fs, catalog, plan.root, path)
    if problem is not None:
        return problem
    absolute = paths.join(plan.root, path)
    found = fs.lstat(absolute)
    current = None
    if found is not None and found.kind == FILE:
        try:
            data = fs.read_regular(absolute, READ_LIMIT, root=plan.root)
            current = sha256_digest(data)
        except OSError:
            current = None
    if current is None or current != change.digest_before:
        return catalog.make("cli.plan-stale", file=path, path=path)
    try:
        dirty = git.status(plan.root, [path]).dirty(path)
    except GitError:
        dirty = True
    if dirty:
        return catalog.make(
            "storage.target-not-committed", file=path, path=path
        )
    return None


def _remove_emptied(
    plan: Plan,
    deletes: list[FileChange],
    done: Written,
    fs: FileSystem,
    catalog: DiagnosticCatalog,
) -> None:
    """Remove each directory below the cleanup prefix that the deletes
    left empty, deepest first. A directory that still holds an entry
    stays, silently; only an unexpected error is reported."""
    assert plan.cleanup is not None
    top = plan.cleanup.rstrip("/")
    candidates: set[str] = set()
    for change in deletes:
        directory = paths.parent(change.path)
        while directory.startswith(top + "/"):
            candidates.add(directory)
            directory = paths.parent(directory)
    ordered = sorted(candidates, key=lambda d: (-d.count("/"), d))
    for directory in ordered:
        absolute = paths.join(plan.root, directory)
        try:
            if _contained(fs, catalog, plan.root, directory) is not None:
                continue
            found = fs.lstat(absolute)
            if found is None or found.kind != DIRECTORY:
                continue
            if fs.list_dir(absolute, root=plan.root):
                continue
            fs.remove_dir(absolute, root=plan.root)
        except OSError as error:
            try:
                emptied = not fs.list_dir(absolute, root=plan.root)
            except OSError:
                emptied = True
            if emptied:
                done.diagnostics.append(_failure(catalog, directory, error))
                return
