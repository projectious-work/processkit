"""Ports: the only way the core reaches the outside world (PK-ARCH-011).

Every Protocol here has a local adapter in ``processkit.adapters`` or
``processkit.cli`` and an in-memory fake in ``tests/fakes``.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Protocol

# File kinds reported by ``FileSystem.lstat`` and ``FileSystem.stat``.
FILE = "file"
DIRECTORY = "directory"
LINK = "link"
SPECIAL = "special"


@dataclass(frozen=True)
class FileStat:
    """Facts about one path; ``kind`` is one of the constants above."""

    kind: str
    size: int
    mode: int
    device: int


class AtomicReplaceError(OSError):
    """The atomic replace of a destination failed (PK-STORE-059)."""


class GitError(Exception):
    """The Git state could not be determined; callers fail closed."""


@dataclass(frozen=True)
class GitStatus:
    """Paths (relative to the root, POSIX) with a change against HEAD."""

    untracked: frozenset[str]
    staged: frozenset[str]
    unstaged: frozenset[str]
    ignored: frozenset[str]

    def dirty(self, path: str) -> bool:
        """Return whether ``path`` fails the committed-target rule."""
        return any(
            path in group
            for group in (
                self.untracked,
                self.staged,
                self.unstaged,
                self.ignored,
            )
        )

    def all_paths(self) -> frozenset[str]:
        """Every path with an uncommitted state, ignored files excluded."""
        return self.untracked | self.staged | self.unstaged


class FileSystem(Protocol):
    """Absolute POSIX paths in, bytes and facts out."""

    def cwd(self) -> str: ...

    def lstat(self, path: str) -> FileStat | None: ...

    def stat(self, path: str) -> FileStat | None: ...

    def read_bytes(self, path: str, limit: int) -> bytes:
        """Read at most ``limit + 1`` bytes."""
        ...

    def list_dir(self, path: str) -> list[str]:
        """Entry names sorted by Unicode code point."""
        ...

    def real_path(self, path: str) -> str: ...

    def make_dirs(self, path: str) -> None: ...

    def write_atomic(self, path: str, data: bytes) -> None: ...


class GitReader(Protocol):
    """Read-only Git facts (PK-STORE-040, invariant I-10)."""

    def toplevel(self, directory: str) -> str | None: ...

    def head_commit(self, root: str) -> str | None: ...

    def status(
        self, root: str, paths: Sequence[str] | None = None
    ) -> GitStatus:
        """Raise ``GitError`` when the state cannot be determined."""
        ...


class Clock(Protocol):
    def now_utc(self) -> str:
        """RFC 3339 UTC timestamp."""
        ...


class Identity(Protocol):
    def login_name(self) -> str: ...


class ReleaseData(Protocol):
    """Release-owned package data (PK-STORE-030)."""

    def read(self, name: str) -> bytes: ...

    def names(self, prefix: str) -> list[str]: ...


class LogSink(Protocol):
    def emit(self, record: Mapping[str, Any]) -> None: ...


CONFIRMED = "confirmed"
DECLINED = "declined"
REQUIRED = "required"


class Confirmer(Protocol):
    """Shows plans and asks for confirmation (PK-CLI-032, -033)."""

    def present(self, plan: Mapping[str, Any], dry_run: bool) -> None: ...

    def confirm(self, plan: Mapping[str, Any]) -> str:
        """Return ``CONFIRMED``, ``DECLINED``, or ``REQUIRED``."""
        ...


class Interrupt(Protocol):
    def requested(self) -> int | None:
        """Signal number of a pending SIGINT or SIGTERM, else None."""
        ...


class Upstreams(Protocol):
    """Resolves inherited items; PK1-P4 supplies the real adapter."""

    def missing(self, upstream_names: Sequence[str]) -> list[str]:
        """Names of declared upstreams whose data is not available."""
        ...


class AccessPolicy(Protocol):
    """Decides what the principal may read; PK1-P5 adds Roles."""

    def readable(
        self, verb: str, kind: str, namespace: str, name: str
    ) -> bool: ...
