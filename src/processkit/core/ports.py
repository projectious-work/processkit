"""Ports: the only way the core reaches the outside world (PK-ARCH-011).

Every Protocol here has a local adapter in ``processkit.adapters`` or
``processkit.cli`` and an in-memory fake in ``tests/fakes``.
"""

from __future__ import annotations

from collections.abc import Hashable, Iterable, Mapping, Sequence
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


PASSED = "passed"
FAILED = "failed"
UNAVAILABLE = "unavailable"


@dataclass(frozen=True)
class CheckOutcome:
    """Outcome of one health check; ``code`` only when it failed."""

    outcome: str
    code: str | None = None


class Upstreams(Protocol):
    """Resolves inherited items; PK1-P4 supplies the real adapter."""

    def missing(self, upstream_names: Sequence[str]) -> list[str]:
        """Names of declared upstreams whose data is not available."""
        ...

    def health(
        self, upstream_names: Sequence[str], lock_present: bool
    ) -> tuple[CheckOutcome, CheckOutcome]:
        """Outcomes of the health checks ``lock`` and
        ``upstreams-fetched`` (mcp-context-serving@v1 ``health``)."""
        ...


@dataclass(frozen=True)
class Principal:
    """Who a request acts for, in the shape of access-control@v1
    ``principal.schema.json``; it never holds credential material."""

    user: str
    groups: tuple[str, ...] = ()
    authenticator: str = "local"

    def to_json(self) -> dict[str, Any]:
        return {
            "user": self.user,
            "groups": sorted(set(self.groups)),
            "authenticator": self.authenticator,
        }


class ItemIdentity(Protocol):
    """What an access policy sees of an item."""

    @property
    def kind(self) -> str | None: ...

    @property
    def namespace(self) -> str: ...

    @property
    def name(self) -> str | None: ...

    @property
    def valid(self) -> bool: ...


class AccessSet(Protocol):
    """Every (verb, kind, namespace, name) one request may read
    (access-control@v1 ``access_set``); computed once per request."""

    @property
    def digest(self) -> str: ...

    def may(self, verb: str, kind: str, namespace: str, name: str) -> bool: ...


class AccessPolicy(Protocol):
    """Decides what a principal may read; PK1-P5 adds Roles."""

    def access_set(
        self, principal: Principal, items: Iterable[ItemIdentity]
    ) -> AccessSet: ...


class PinPolicy(Protocol):
    """The profiles pinned for a principal (PK-MCP-051, PK-MCP-057)."""

    def pinned_profiles(self, principal: Principal) -> tuple[str, ...]:
        """Sorted profile names; empty when nothing is pinned."""
        ...


@dataclass(frozen=True)
class Stamp:
    """Metadata of one watched input. ``racy`` is true while the
    metadata cannot prove that the content is unchanged (the input
    changed too recently), so the content must be read again."""

    state: Hashable
    racy: bool = False


class WorkingCopyProbe(Protocol):
    """Cheap change detection from metadata, without reading content
    (PK-MCP-092). PK1-P4 adds the upstream cache."""

    def stamp(self, path: str) -> Stamp:
        """Metadata of one file or directory."""
        ...

    def repository(self, root: str) -> Stamp:
        """Metadata of the Git state: HEAD, its reference, the index."""
        ...


class Timer(Protocol):
    def monotonic(self) -> float:
        """Seconds of a clock that never goes backwards."""
        ...
