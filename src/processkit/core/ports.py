"""Ports: the only way the core reaches the outside world (PK-ARCH-011).

Every Protocol here has a local adapter in ``processkit.adapters`` or
``processkit.cli`` and an in-memory fake in ``tests/fakes``.
"""

from __future__ import annotations

from collections.abc import Hashable, Iterable, Mapping, Sequence
from contextlib import AbstractContextManager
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


class LinkRefused(OSError):
    """A rooted read met a link it may not follow: one whose target
    leaves the boundary of the read, or any link for a read that
    follows none (PK-STORE-013; PK1-P8 round 2, V2-01)."""


class NotRegularFile(OSError):
    """A read opened something that is not a regular file; ``errno``
    is ``EISDIR`` for a directory."""


class GitError(Exception):
    """The Git state could not be determined; callers fail closed."""


class UnmergedIndex(GitError):
    """The index holds an unmerged entry at ``path``.

    ``entries`` is the whole listing with each path once (an unmerged
    path with the mode of its first stage), or None when the listing
    could not be completed.
    """

    def __init__(
        self, path: str, entries: tuple[TrackedFile, ...] | None = None
    ) -> None:
        super().__init__("the index holds an unmerged entry")
        self.path = path
        self.entries = entries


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

    def read_bytes(
        self,
        path: str,
        limit: int,
        *,
        root: str | None = None,
        within: str | None = None,
    ) -> bytes:
        """Read at most ``limit + 1`` bytes of a regular file.

        With ``root`` (a read of a repository file, PK-STORE-013):
        ``path`` lies below ``root``, and every component below it is
        opened relative to a descriptor of its parent without
        following a link. A link that is met is read and followed by
        the walk itself, only while the resolved path stays inside
        ``within`` (default ``root``); otherwise ``LinkRefused``. The
        kind is taken from the opened descriptor: anything but a
        regular file is ``NotRegularFile``. ``root`` itself is trusted.
        """
        ...

    def read_regular(
        self, path: str, limit: int, *, root: str | None = None
    ) -> bytes:
        """Like ``read_bytes``, but no link is followed: the last
        component (with ``root``: any component below it) being a link
        is ``LinkRefused``; not a regular file is ``NotRegularFile``."""
        ...

    def list_dir(self, path: str, *, root: str | None = None) -> list[str]:
        """Entry names sorted by Unicode code point. With ``root`` the
        directory is opened by the walk of ``make_dirs``: a component
        below ``root`` that is a link is ``OSError``."""
        ...

    def real_path(self, path: str) -> str:
        """The path with every link resolved. It never raises; a path
        that cannot be resolved resolves to ``/``."""
        ...

    def make_dirs(self, path: str, *, root: str | None = None) -> None:
        """Create ``path`` and its missing parents.

        ``root`` on this and the three calls below: ``path`` is ``root``
        or lies below it, and every component below ``root`` is opened
        relative to a descriptor of its parent without following a
        link. A component that is a link or no directory is ``OSError``
        and nothing is changed behind it. ``root`` itself is trusted.
        """
        ...

    def write_atomic(
        self, path: str, data: bytes, *, root: str | None = None
    ) -> None: ...

    def remove_file(self, path: str, *, root: str | None = None) -> None:
        """Remove a regular file; never follow a link. ``OSError`` when
        the path is missing or is not a regular file."""
        ...

    def remove_dir(self, path: str, *, root: str | None = None) -> None:
        """Remove an empty directory; ``OSError`` otherwise."""
        ...


# Index modes reported by ``GitReader.tracked``.
MODE_FILE = "100644"
MODE_EXECUTABLE = "100755"
MODE_LINK = "120000"
MODE_SUBMODULE = "160000"


@dataclass(frozen=True)
class TrackedFile:
    """One entry of the Git index: the path relative to the root
    (POSIX; undecodable bytes are surrogate escapes) and its mode."""

    path: str
    mode: str

    @property
    def regular(self) -> bool:
        return self.mode in (MODE_FILE, MODE_EXECUTABLE)


class GitReader(Protocol):
    """Read-only Git facts (PK-STORE-040, invariant I-10)."""

    def toplevel(self, directory: str) -> str | None: ...

    def head_commit(self, root: str) -> str | None: ...

    def status(
        self, root: str, paths: Sequence[str] | None = None
    ) -> GitStatus:
        """Raise ``GitError`` when the state cannot be determined."""
        ...

    def tracked(self, root: str, prefix: str) -> tuple[TrackedFile, ...]:
        """Index entries below the directory ``prefix``, sorted by
        path. Raise ``GitError`` when the index cannot be read, holds
        an unmerged entry, or holds more entries than the adapter's
        bound."""
        ...


class Clock(Protocol):
    def now_utc(self) -> str:
        """RFC 3339 UTC timestamp."""
        ...

    def now(self) -> float:
        """Seconds since the epoch. A shared-server request reads it
        once: the request time of access-control@v1 PK-ACC-043."""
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

    def note(self, lines: Sequence[str], dry_run: bool = False) -> None:
        """Show lines that belong to a plan, before any prompt: the
        change summary of ``lock``, the sources ``fetch`` contacts."""
        ...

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


FILE_ENTRY = "file"
EXECUTABLE_ENTRY = "executable"
SYMLINK_ENTRY = "symlink"
UNREACHABLE = "unreachable"
MISSING = "missing"
TOO_LARGE = "limit"


@dataclass(frozen=True)
class TreeEntry:
    """One file or symbolic link of an upstream commit. ``path`` is the
    path from the tree root as bytes; ``sha256`` is the lowercase hex
    digest of the blob (of the target for a link); ``stored`` is false
    when the blob is not kept in the cache."""

    path: bytes
    type: str
    sha256: str
    size: int
    stored: bool = True


@dataclass(frozen=True)
class CommitRecord:
    """What the cache knows about one stored commit: the content
    digest computed when it was stored, and its tree."""

    commit: str
    object_format: str
    digest: str
    entries: tuple[TreeEntry, ...]


class FetchFailure(Exception):
    """A typed failure of the fetcher: ``kind`` is ``UNREACHABLE``,
    ``MISSING``, or ``TOO_LARGE``; ``reason`` is a fixed word, never
    output of Git."""

    def __init__(self, kind: str, reason: str = "") -> None:
        super().__init__(kind)
        self.kind = kind
        self.reason = reason


class StagedCommit(Protocol):
    """A commit that is being stored; invisible until sealed."""

    def add(self, chunks: Iterable[bytes]) -> int:
        """Store one blob; return its number within the staged commit."""
        ...

    def seal(self, record: CommitRecord, blobs: Mapping[int, str]) -> None:
        """Publish the commit: the numbered blobs under their SHA-256
        names first, the manifest last."""
        ...

    def discard(self) -> None:
        """Remove everything staged."""
        ...


class UpstreamCache(Protocol):
    """The local cache of fetched upstream commits (PK-STORE-003).
    Only ``processkit fetch`` calls the write side."""

    def resolution(self, source: str, ref: str) -> str | None:
        """The commit the latest fetch stored for ``source`` and
        ``ref`` (PK-INH-042)."""
        ...

    def record(self, source: str, commit: str) -> CommitRecord | None:
        """The stored commit, or None when it is absent or damaged."""
        ...

    def blob(self, sha256: str, limit: int) -> bytes:
        """At most ``limit + 1`` bytes of a stored blob; ``OSError``
        when it is absent."""
        ...

    def paths(self, source: str, commit: str | None = None) -> list[str]:
        """Repository-relative cache files a result depends on."""
        ...

    def clean(self) -> None:
        """Remove what an interrupted fetch run left behind."""
        ...

    def stage(self, source: str, commit: str) -> StagedCommit: ...

    def put_resolution(self, source: str, ref: str, commit: str) -> None: ...

    def drop(self, source: str, commit: str) -> None: ...


class Upstreams(Protocol):
    """Opens the upstream cache of a repository. Reads go through the
    given filesystem, so a serving snapshot stamps what it read."""

    def cache(self, fs: FileSystem, root: str) -> UpstreamCache: ...


ExportedBlob = tuple[bytes, str, int, Iterable[bytes]]


class UpstreamFetcher(Protocol):
    """Reaches Git sources; only ``processkit fetch`` holds one
    (PK-INH-003, PK-SEC-005). Failures raise ``FetchFailure``."""

    def probe(self) -> None:
        """Check that a supported ``git`` program exists."""
        ...

    def list_refs(self, source: str, names: Sequence[str]) -> dict[str, str]:
        """Advertised references among ``names`` (and their peeled
        ``^{}`` forms) with their object IDs."""
        ...

    def export(
        self, source: str, commit: str
    ) -> AbstractContextManager[Iterable[ExportedBlob]]:
        """The tree of ``commit`` as (path, type, size, chunks); every
        chunk iterator is consumed before the next entry is taken."""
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

    def binding(
        self, verb: str, kind: str, namespace: str, name: str
    ) -> str | None:
        """Typed reference of the granting Binding of an allowed row;
        None for a denied row and for the ``local`` principal."""
        ...


class AccessPolicy(Protocol):
    """Decides what a principal may read. ``request_time`` (seconds
    since the epoch) is an input of the decision only (PK-ACC-043);
    the policy of the ``local`` principal ignores it."""

    def access_set(
        self,
        principal: Principal,
        items: Sequence[ItemIdentity],
        request_time: float | None = None,
        declared: Sequence[str] | None = None,
    ) -> AccessSet:
        """``declared`` are the upstream names the served repository
        declares; only rules of entries below them can be imported."""
        ...


class AuditLog(Protocol):
    """Access decision and impersonation records (PK-ACC-026, -053).
    Never filtered by the log level."""

    def write(self, records: Sequence[Mapping[str, Any]]) -> None:
        """Write all records of one request; raise ``OSError`` when
        one cannot be written (the request then fails closed)."""
        ...


# Reasons a bearer token is rejected before its claims are read.
TOKEN_MALFORMED = "invalid-token"
TOKEN_ALGORITHM = "rejected-algorithm"
TOKEN_UNKNOWN_KEY = "unknown-key"
TOKEN_SIGNATURE = "bad-signature"


class TokenRejected(Exception):
    """A token failed verification; ``reason`` is one of the constants
    above, never text of a library or of the token."""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


@dataclass(frozen=True)
class KeySet:
    """The public signing keys of an issuer as JWK objects."""

    keys: tuple[Mapping[str, Any], ...] = ()


class TokenVerifier(Protocol):
    """Verifies the signature of a compact JWS with one key of a key
    set. It never checks time, issuer, or audience."""

    def verify(self, token: str, keys: KeySet) -> Mapping[str, Any]:
        """The verified claims; raise ``TokenRejected``."""
        ...


class IssuerUnavailable(Exception):
    """Discovery or the key fetch failed; ``reason`` is a fixed word."""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


class IssuerKeys(Protocol):
    """The signing keys of the configured OIDC issuer (PK-ACC-036)."""

    def load(self) -> KeySet:
        """Discovery and key fetch at start; raise
        ``IssuerUnavailable``."""
        ...

    def current(self) -> KeySet: ...

    def refresh(self) -> KeySet:
        """Fetch again for an unknown key ID: at most once per 60
        seconds, one fetch at a time; a failure keeps the keys."""
        ...


@dataclass(frozen=True)
class LeafFacts:
    """What the server reads from a verified client certificate; no
    certificate content beyond the subject names is kept."""

    common_names: tuple[str, ...]
    organizations: tuple[str, ...]
    client_auth: bool
    not_before: float
    not_after: float


@dataclass(frozen=True)
class CaFacts:
    """One certificate of a CA bundle: its DER form, its subject name
    in the canonical form in which the TLS library compares names,
    and its public key, each as bytes for comparison only; and
    whether it is self-signed, that is, whether it can anchor a
    chain."""

    der: bytes
    subject: bytes
    key: bytes
    self_signed: bool = False


@dataclass(frozen=True)
class CrlFacts:
    """One revocation list: the issuer name (canonical form, as
    ``CaFacts.subject``), the next update, and whether it is a delta
    list (it carries a delta indicator)."""

    issuer: bytes
    next_update: float | None
    delta: bool = False


class CertificateReader(Protocol):
    """Reads certificates, bundles, and revocation lists. It verifies
    nothing: chain, validity, purpose, and revocation are checked by
    the TLS library in the handshake."""

    def leaf(self, der: bytes) -> LeafFacts | None:
        """Facts of one certificate; None when it cannot be read."""
        ...

    def bundle(self, pem: bytes) -> tuple[CaFacts, ...]:
        """Certificates of a PEM bundle; raise ``ValueError``."""
        ...

    def revocation_lists(self, pem: bytes) -> tuple[CrlFacts, ...]:
        """Lists of a PEM file; raise ``ValueError``."""
        ...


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
