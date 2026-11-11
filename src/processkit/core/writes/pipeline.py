"""The one write path (invariant I-11; cli@v1 ``writing_commands``)."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field

from processkit.core import paths
from processkit.core.kernel.diagnostics import Diagnostic, DiagnosticCatalog
from processkit.core.ports import (
    CONFIRMED,
    DECLINED,
    LINK,
    AtomicReplaceError,
    Confirmer,
    FileSystem,
    GitError,
    GitReader,
    Interrupt,
)
from processkit.core.writes.plan import FileChange, Plan, current_digest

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
    confirmer.present(plan.to_json(), dry_run != NONE)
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
    for directory in plan.directories:
        fs.make_dirs(paths.join(plan.root, directory))
        problem = _contained(fs, catalog, plan.root, directory)
        if problem is not None:
            done.diagnostics.append(problem)
            return done
    for change in plan.changes:
        signal = interrupt.requested()
        if signal is not None:
            done.signal = signal
            done.diagnostics.append(
                catalog.make("cli.interrupted", signal=signal)
            )
            return done
        target = paths.join(plan.root, change.path)
        try:
            problem = _contained(fs, catalog, plan.root, change.path)
            if problem is None:
                fs.make_dirs(paths.parent(target))
                problem = _contained(fs, catalog, plan.root, change.path)
            if problem is not None:
                done.diagnostics.append(problem)
                return done
            fs.write_atomic(target, plan.contents[change.path])
        except AtomicReplaceError as error:
            done.diagnostics.append(
                catalog.make(
                    "storage.atomic-replace-failed",
                    file=change.path,
                    path=change.path,
                    reason=type(error).__name__,
                )
            )
            return done
        except OSError as error:
            done.diagnostics.append(
                catalog.make(
                    "storage.write-failed",
                    file=change.path,
                    path=change.path,
                    reason=type(error).__name__,
                )
            )
            return done
        except Exception as error:  # noqa: BLE001 - keep the change report
            done.diagnostics.append(
                catalog.make("cli.internal-error", kind=type(error).__name__)
            )
            return done
        done.changes.append(change)
    return done
