"""Write plans and file changes (PK-CLI-012, PK-STORE-057)."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

from processkit.core import paths
from processkit.core.kernel.digest import sha256_digest
from processkit.core.ports import FILE, FileSystem

READ_LIMIT = 64 << 20
DELETE = "delete"


@dataclass(frozen=True)
class FileChange:
    """One entry of a plan or of a change report."""

    path: str
    action: str
    digest_before: str | None
    digest_after: str | None

    def to_json(self) -> dict[str, Any]:
        return {
            "path": self.path,
            "action": self.action,
            "digest_before": self.digest_before,
            "digest_after": self.digest_after,
        }


@dataclass
class Plan:
    """The reviewed plan of one writing invocation."""

    operation: str
    root: str
    release: str
    inputs: list[tuple[str, str | None]]
    changes: list[FileChange]
    confirmation_required: bool
    contents: dict[str, bytes] = field(default_factory=dict)
    directories: tuple[str, ...] = ()
    # Directory prefix below which the plan may delete files and remove
    # the directories its deletes leave empty (PK-MIG-013).
    cleanup: str | None = None
    # Targets that exist but whose content could not be read by the
    # walk from the root (a link out of it, a special or unreadable
    # file). They are no ``create``, and no digest of them is known, so
    # the plan cannot be applied or shown (``writes.precondition``;
    # PK1-P8 verification round 3, V3-02).
    blocked: tuple[str, ...] = ()

    def to_json(self) -> dict[str, Any]:
        return {
            "operation": self.operation,
            "root": self.root,
            "release": self.release,
            "inputs": [
                {"path": path, "digest": digest} for path, digest in self.inputs
            ],
            "changes": [change.to_json() for change in self.changes],
            "confirmationRequired": self.confirmation_required,
        }


def current_digest(fs: FileSystem, root: str, path: str) -> str | None:
    """Digest of a repository file now; None when it does not exist."""
    absolute = path if path.startswith("/") else paths.join(root, path)
    if fs.lstat(absolute) is None:
        return None
    try:
        # A repository file is read by the walk from the root; an input
        # outside it (``apply -f``) is no repository read.
        inside = paths.is_inside(absolute, root)
        data = fs.read_bytes(
            absolute, READ_LIMIT, root=root if inside else None
        )
        return sha256_digest(data)
    except OSError:
        return None


def build_plan(
    fs: FileSystem,
    *,
    operation: str,
    root: str,
    release: str,
    contents: Mapping[str, bytes],
    inputs: Mapping[str, str | None] | None = None,
    always_confirm: bool = False,
    directories: tuple[str, ...] = (),
    deletes: Sequence[str] = (),
    cleanup: str | None = None,
    protected: Sequence[str] = (),
    known: Mapping[str, str] | None = None,
) -> Plan:
    """Bind the root, the operation, the release, and every digest.

    ``deletes`` are files the plan removes after every create and
    replace. Each must be a regular file below the directory
    ``cleanup`` and outside every ``protected`` directory; anything
    else is a defect of the caller (``ValueError``). A path that is
    both written and deleted is written only.

    ``known`` maps a path to the digest of the bytes the caller read
    and built the plan from. That digest, not a second read, is bound
    for the path and is the ``digest_before`` of its change, so a file
    that changed after the caller read it makes the plan stale. That
    holds also for a delete whose file is gone or is no regular file
    any more when the plan is built: the caller read it, so this is
    no defect of the caller, and the run finds the plan stale.
    """
    known = known or {}
    bound: dict[str, str | None] = dict(inputs or {})
    changes: list[FileChange] = []
    kept: dict[str, bytes] = {}
    blocked: list[str] = []
    for path in sorted(contents):
        data = contents[path]
        before = known.get(path) or current_digest(fs, root, path)
        if before is None and fs.lstat(paths.join(root, path)) is not None:
            # It exists: never a ``create``.
            blocked.append(path)
            continue
        bound[path] = before
        after = sha256_digest(data)
        if before == after:
            continue
        action = "create" if before is None else "replace"
        changes.append(FileChange(path, action, before, after))
        kept[path] = data
    for path in sorted(set(deletes) - set(contents)):
        if not deletable(path, cleanup, protected):
            raise ValueError(f"delete outside the cleanup prefix: {path!r}")
        found = fs.lstat(paths.join(root, path))
        read = known.get(path)
        before = read or current_digest(fs, root, path)
        usable = found is not None and found.kind == FILE and before
        if not usable and read is None:
            raise ValueError(f"delete of a path that is no file: {path!r}")
        bound[path] = before
        changes.append(FileChange(path, DELETE, before, None))
    for path, digest in known.items():
        bound[path] = digest
    changes.sort(key=lambda change: change.path)
    required = bool(changes) and (
        always_confirm or any(change.action != "create" for change in changes)
    )
    return Plan(
        operation=operation,
        root=root,
        release=release,
        inputs=sorted(bound.items()),
        changes=changes,
        confirmation_required=required,
        contents=kept,
        directories=directories,
        cleanup=cleanup,
        blocked=tuple(blocked),
    )


def deletable(path: str, cleanup: str | None, protected: Sequence[str]) -> bool:
    """Whether a plan may delete ``path``: normalized, strictly below
    the cleanup directory, and outside every protected directory."""
    if not cleanup:
        return False
    try:
        normal = paths.normalize(path)
    except paths.PathError:
        return False
    if normal != path or not path.startswith(cleanup.rstrip("/") + "/"):
        return False
    return not any(
        path.startswith(directory.rstrip("/") + "/") for directory in protected
    )
