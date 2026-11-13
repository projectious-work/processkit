"""One immutable snapshot per generation (PK-MCP-042, PK-MCP-092;
invariant I-14).

``SnapshotManager.current()`` is called at the start of every request.
It compares the metadata stamps of every input the last load touched
and loads again only when one moved. A load reads the repository
through a memoizing, read-only filesystem, so everything a request
reads later (for example for a draft) belongs to the same state.
"""

from __future__ import annotations

import copy
import threading
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field, replace
from typing import Any

from processkit.core.config.project import ProjectConfig
from processkit.core.kernel import jcs
from processkit.core.kernel.diagnostics import Diagnostic
from processkit.core.kernel.digest import sha256_digest
from processkit.core.ports import (
    PASSED,
    UNAVAILABLE,
    CheckOutcome,
    FileStat,
    FileSystem,
    GitReader,
    GitStatus,
    Stamp,
    WorkingCopyProbe,
)
from processkit.core.repository.itemset import Snapshot

MAX_LOADS = 3


class ReadOnlyFileSystem:
    """A ``FileSystem`` whose write methods raise (invariant I-19)."""

    def __init__(self, inner: FileSystem) -> None:
        self._inner = inner

    def cwd(self) -> str:
        return self._inner.cwd()

    def lstat(self, path: str) -> FileStat | None:
        return self._inner.lstat(path)

    def stat(self, path: str) -> FileStat | None:
        return self._inner.stat(path)

    def read_bytes(
        self,
        path: str,
        limit: int,
        *,
        root: str | None = None,
        within: str | None = None,
    ) -> bytes:
        return self._inner.read_bytes(path, limit, root=root, within=within)

    def read_regular(
        self, path: str, limit: int, *, root: str | None = None
    ) -> bytes:
        return self._inner.read_regular(path, limit, root=root)

    def list_dir(self, path: str, *, root: str | None = None) -> list[str]:
        return self._inner.list_dir(path, root=root)

    def real_path(self, path: str) -> str:
        return self._inner.real_path(path)

    def make_dirs(self, path: str, *, root: str | None = None) -> None:
        raise PermissionError("the serving filesystem is read-only")

    def write_atomic(
        self, path: str, data: bytes, *, root: str | None = None
    ) -> None:
        raise PermissionError("the serving filesystem is read-only")

    def remove_file(self, path: str, *, root: str | None = None) -> None:
        raise PermissionError("the serving filesystem is read-only")

    def remove_dir(self, path: str, *, root: str | None = None) -> None:
        raise PermissionError("the serving filesystem is read-only")


class RecordingFileSystem(ReadOnlyFileSystem):
    """Remembers every answer and stamps each path before its first
    use, so the answers and the stamps describe one state."""

    def __init__(self, inner: FileSystem, probe: WorkingCopyProbe) -> None:
        super().__init__(inner)
        self._probe = probe
        self._lock = threading.Lock()
        self._memo: dict[tuple[str, str, int], tuple[bool, Any]] = {}
        self.stamps: dict[str, Stamp] = {}
        self.sealed = False

    def _ask(
        self, method: str, path: str, limit: int = 0, **options: Any
    ) -> Any:
        # One answer per path: every read of a load is rooted the same
        # way, so the options are not part of the key.
        key = (method, path, limit)
        with self._lock:
            known = self._memo.get(key)
            if known is None:
                if not self.sealed and path not in self.stamps:
                    self.stamps[path] = self._probe.stamp(path)
                inner = getattr(self._inner, method)
                try:
                    if limit:
                        value = inner(path, limit, **options)
                    else:
                        value = inner(path, **options)
                    known = (True, value)
                except OSError as error:
                    # Kept without its traceback: a traceback holds
                    # the frames of the request that read the path.
                    known = (False, error.with_traceback(None))
                self._memo[key] = known
        if not known[0]:
            # A new exception for every caller. Raising the kept one
            # again would add the caller's frames to its traceback,
            # and with them the context and the view of every request
            # for as long as the state is served (verification round
            # 2, W-02).
            raise copy.copy(known[1])
        value = known[1]
        return list(value) if isinstance(value, list) else value

    def lstat(self, path: str) -> FileStat | None:
        return self._ask("lstat", path)

    def stat(self, path: str) -> FileStat | None:
        return self._ask("stat", path)

    def read_bytes(
        self,
        path: str,
        limit: int,
        *,
        root: str | None = None,
        within: str | None = None,
    ) -> bytes:
        return self._ask("read_bytes", path, limit, root=root, within=within)

    def read_regular(
        self, path: str, limit: int, *, root: str | None = None
    ) -> bytes:
        return self._ask("read_regular", path, limit, root=root)

    def list_dir(self, path: str, *, root: str | None = None) -> list[str]:
        return self._ask("list_dir", path, root=root)

    def real_path(self, path: str) -> str:
        return self._ask("real_path", path)

    def seal(self) -> str:
        """Stop stamping and return the digest of everything read
        (the internal source digest of baseline N-16)."""
        with self._lock:
            self.sealed = True
            rows = []
            for (method, path, _), (fine, value) in self._memo.items():
                if method in ("read_bytes", "read_regular"):
                    shown = sha256_digest(value) if fine else "unreadable"
                elif method == "list_dir":
                    shown = "\n".join(value) if fine else "unreadable"
                elif method == "lstat":
                    shown = value.kind if fine and value else "absent"
                else:
                    continue
                rows.append([method, path, shown])
        return sha256_digest(jcs.canonical_bytes(sorted(rows)))


class FrozenGit:
    """Git facts read once per snapshot."""

    def __init__(self, inner: GitReader) -> None:
        self._inner = inner
        self._lock = threading.Lock()
        self._memo: dict[tuple[Any, ...], Any] = {}

    def _ask(self, key: tuple[Any, ...], read: Callable[[], Any]) -> Any:
        with self._lock:
            if key not in self._memo:
                self._memo[key] = read()
            return self._memo[key]

    def toplevel(self, directory: str) -> str | None:
        return self._ask(
            ("toplevel", directory), lambda: self._inner.toplevel(directory)
        )

    def head_commit(self, root: str) -> str | None:
        return self._ask(("head", root), lambda: self._inner.head_commit(root))

    def status(
        self, root: str, paths: Sequence[str] | None = None
    ) -> GitStatus:
        key = ("status", root, None if paths is None else tuple(paths))
        return self._ask(key, lambda: self._inner.status(root, paths))


@dataclass(frozen=True)
class Loaded:
    """What one load of the repository gives. Without ``snapshot`` the
    state is blocked and ``blocking`` says why (baseline N-10)."""

    snapshot: Snapshot | None
    blocking: tuple[Diagnostic, ...] = ()
    project: ProjectConfig = field(default_factory=ProjectConfig)
    project_bytes: bytes | None = None
    notices: tuple[Diagnostic, ...] = ()
    working_copy: CheckOutcome = CheckOutcome(PASSED)
    configuration: CheckOutcome = CheckOutcome(PASSED)
    lock: CheckOutcome = CheckOutcome(PASSED)
    upstreams: CheckOutcome = CheckOutcome(PASSED)


@dataclass(frozen=True)
class Served:
    """The state every result of one request is taken from."""

    root: str
    loaded: Loaded
    fs: FileSystem
    git: GitReader
    source_digest: str
    stamps: Mapping[str, Stamp]
    repository: Stamp
    serial: int
    _candidates: dict[str, Any] = field(
        default_factory=dict, compare=False, repr=False
    )
    _memo_lock: Any = field(
        default_factory=threading.Lock, compare=False, repr=False
    )

    def memo(self, name: str, build: Callable[[], Any]) -> Any:
        """A value that depends on this state only, built once and
        shared by every request of the state (for example the loaded
        and resolved files that every principal view starts from)."""
        with self._memo_lock:
            if name not in self._candidates:
                self._candidates[name] = build()
            return self._candidates[name]

    @property
    def snapshot(self) -> Snapshot | None:
        return self.loaded.snapshot

    @property
    def candidates(self) -> tuple[Any, ...]:
        """Every identified item of the state, served or not; the
        same tuple for every request of the state."""
        snapshot = self.loaded.snapshot
        if snapshot is None:
            return ()
        found = self._candidates.get("items")
        if found is None:
            found = tuple(
                item
                for item in snapshot.items
                if item.identified and not item.shadow and not item.draft
            )
            self._candidates["items"] = found
        return found

    @property
    def generation(self) -> str | None:
        snapshot = self.loaded.snapshot
        return snapshot.generation if snapshot else None

    @property
    def revision(self) -> Mapping[str, Any] | None:
        snapshot = self.loaded.snapshot
        return snapshot.revision if snapshot else None

    @property
    def known_profiles(self) -> tuple[str, ...]:
        """Profiles of the serving repository and of its locked
        upstreams (PK-MCP-090). In a blocked state only those of the
        serving repository are known (baseline N-26)."""
        snapshot = self.loaded.snapshot
        if snapshot is not None:
            return tuple(snapshot.profiles)
        return tuple(self.loaded.project.profiles)

    @property
    def racy(self) -> bool:
        return self.repository.racy or any(
            stamp.racy for stamp in self.stamps.values()
        )


Load = Callable[[FileSystem, GitReader], Loaded]


def _unsettled() -> Loaded:
    skipped = CheckOutcome(UNAVAILABLE)
    return Loaded(
        snapshot=None,
        working_copy=skipped,
        configuration=skipped,
        lock=skipped,
        upstreams=skipped,
    )


class SnapshotManager:
    """Holds the current snapshot; one load at a time (single flight)."""

    def __init__(
        self,
        fs: FileSystem,
        git: GitReader,
        probe: WorkingCopyProbe,
        root: str,
        load: Load,
        unsettled: Callable[[], Loaded] | None = None,
    ) -> None:
        self._fs = fs
        self._git = git
        self._probe = probe
        self._root = root
        self._load = load
        self._unsettled = unsettled or _unsettled
        self._lock = threading.Lock()
        self._served: Served | None = None
        # Single flight of ``current_shared``: checks started, whether
        # one runs, and the last finished one with its number.
        self._flight = threading.Condition()
        self._flights = 0
        self._flying = False
        self._landed: tuple[int, Any] = (0, None)
        self.loads = 0

    def current(self) -> Served:
        """The snapshot of a request that starts now."""
        with self._lock:
            return self._current()

    def current_shared(self) -> Served:
        """The snapshot for callers that may arrive in any number
        (``GET /healthz``): concurrent callers share one change check
        instead of each queueing one behind the lock (delta review
        DR-08). The answer is never older than the caller: it comes
        from a check that started after the caller arrived, so a
        change made before a read is always seen (PK-MCP-042,
        PK-MCP-089). At most one such check runs at a time."""
        with self._flight:
            # A check that starts from now on is fresh for this caller.
            wanted = self._flights + 1
            while True:
                if self._landed[0] >= wanted:
                    return self._landed[1]
                if not self._flying:
                    self._flying = True
                    self._flights += 1
                    mine = self._flights
                    break
                self._flight.wait()
        try:
            served = self.current()
        except BaseException:
            with self._flight:
                self._flying = False
                self._flight.notify_all()
            raise
        with self._flight:
            self._landed = (mine, served)
            self._flying = False
            self._flight.notify_all()
        return served

    def _current(self) -> Served:
        served = self._served
        if served is not None and not self._moved(served, strict=True):
            return served
        for _ in range(MAX_LOADS):
            served = self._read()
            if not self._moved(served, strict=False):
                self._served = served
                return served
        # The inputs moved during every load: what was read may mix
        # two states, so it is never served (PK-MCP-042). The request
        # gets a blocked state; the next request loads again.
        assert served is not None
        self._served = None
        return replace(served, loaded=self._unsettled())

    def _read(self) -> Served:
        repository = self._probe.repository(self._root)
        fs = RecordingFileSystem(self._fs, self._probe)
        git = FrozenGit(self._git)
        loaded = self._load(fs, git)
        digest = fs.seal()
        self.loads += 1
        return Served(
            root=self._root,
            loaded=loaded,
            fs=fs,
            git=git,
            source_digest=digest,
            stamps=dict(fs.stamps),
            repository=repository,
            serial=self.loads,
        )

    def _moved(self, served: Served, strict: bool) -> bool:
        """Whether an input changed since ``served`` was stamped. With
        ``strict`` a racy stamp counts as a change (baseline N-17)."""
        if strict and served.racy:
            return True
        now = self._probe.repository(self._root)
        if now.state != served.repository.state or (strict and now.racy):
            return True
        for path, stamp in served.stamps.items():
            now = self._probe.stamp(path)
            if now.state != stamp.state or (strict and now.racy):
                return True
        return False
