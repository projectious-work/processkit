"""Write plans and file changes (PK-CLI-012, PK-STORE-057)."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

from processkit.core import paths
from processkit.core.kernel.digest import sha256_digest
from processkit.core.ports import FileSystem

READ_LIMIT = 64 << 20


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
        return sha256_digest(fs.read_bytes(absolute, READ_LIMIT))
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
) -> Plan:
    """Bind the root, the operation, the release, and every digest."""
    bound: dict[str, str | None] = dict(inputs or {})
    changes: list[FileChange] = []
    kept: dict[str, bytes] = {}
    for path in sorted(contents):
        data = contents[path]
        before = current_digest(fs, root, path)
        bound[path] = before
        after = sha256_digest(data)
        if before == after:
            continue
        action = "create" if before is None else "replace"
        changes.append(FileChange(path, action, before, after))
        kept[path] = data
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
    )
