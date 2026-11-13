"""In-memory fakes of the core ports, shared by the unit tests."""

from __future__ import annotations

import posixpath
from collections.abc import Mapping, Sequence
from typing import Any

from processkit.core.ports import (
    CONFIRMED,
    DIRECTORY,
    FILE,
    LINK,
    REQUIRED,
    SPECIAL,
    AtomicReplaceError,
    FileStat,
    GitError,
    GitStatus,
    LinkRefused,
    NotRegularFile,
)


class MemoryFS:
    """A filesystem held in dictionaries, with fault injection."""

    def __init__(self, cwd: str = "/repo") -> None:
        self.files: dict[str, bytes] = {}
        self.dirs: set[str] = {"/"}
        self.links: dict[str, str] = {}
        self.specials: set[str] = set()
        self.modes: dict[str, int] = {}
        self.devices: dict[str, int] = {}
        self.fail_write: dict[str, Exception] = {}
        self.written: list[str] = []
        self.removed: list[str] = []
        self.removed_dirs: list[str] = []
        self.made_dirs: list[str] = []
        self.fail_remove: dict[str, Exception] = {}
        self.before_write: Any = None
        self.before_remove: Any = None
        # Writing calls that named no root (PK1-P8 FU-01).
        self.unrooted: list[str] = []
        # Reads with and without a root (PK1-P8 round 2, V2-01).
        self.rooted: list[str] = []
        self.unrooted_reads: list[str] = []
        self._cwd = cwd
        self.mkdir(cwd)

    # -- arranging ---------------------------------------------------
    def mkdir(self, path: str) -> None:
        while path not in self.dirs:
            self.dirs.add(path)
            path = posixpath.dirname(path) or "/"

    def put(self, path: str, data: bytes | str) -> None:
        if isinstance(data, str):
            data = data.encode("utf-8")
        self.mkdir(posixpath.dirname(path))
        self.files[path] = data

    def link(self, path: str, target: str) -> None:
        self.mkdir(posixpath.dirname(path))
        self.links[path] = target

    def special(self, path: str) -> None:
        self.mkdir(posixpath.dirname(path))
        self.specials.add(path)

    def remove(self, path: str) -> None:
        self.files.pop(path, None)
        self.links.pop(path, None)
        self.specials.discard(path)

    # -- port --------------------------------------------------------
    def cwd(self) -> str:
        return self._cwd

    def _device(self, path: str) -> int:
        best = ""
        for prefix in self.devices:
            if (
                path == prefix or path.startswith(prefix.rstrip("/") + "/")
            ) and len(prefix) > len(best):
                best = prefix
        return self.devices.get(best, 1)

    def _resolve(self, path: str, depth: int = 0) -> str:
        if depth > 16:
            return path
        parts = [part for part in path.split("/") if part]
        current = ""
        for index, part in enumerate(parts):
            current = f"{current}/{part}"
            if current in self.links:
                target = self.links[current]
                if not target.startswith("/"):
                    target = posixpath.join(posixpath.dirname(current), target)
                rest = "/".join(parts[index + 1 :])
                joined = posixpath.normpath(posixpath.join(target, rest))
                return self._resolve(joined, depth + 1)
        return current or "/"

    def lstat(self, path: str) -> FileStat | None:
        device = self._device(path)
        if path in self.links:
            return FileStat(LINK, 0, 0o777, device)
        if path in self.files:
            mode = self.modes.get(path, 0o644)
            return FileStat(FILE, len(self.files[path]), mode, device)
        if path in self.specials:
            return FileStat(SPECIAL, 0, 0o644, device)
        if path in self.dirs:
            return FileStat(DIRECTORY, 0, 0o755, device)
        return None

    def stat(self, path: str) -> FileStat | None:
        resolved = self._resolve(path)
        return None if resolved in self.links else self.lstat(resolved)

    def _rooted(self, path: str, root: str, within: str | None) -> str:
        """The rooted read of the local adapter: links are followed only
        while they stay inside ``within`` (default ``root``)."""
        self.rooted.append(path)
        boundary = (within or root).rstrip("/")
        resolved = self._resolve(path)
        if resolved != boundary and not resolved.startswith(boundary + "/"):
            raise LinkRefused(f"a link leaves its root: {path}")
        return resolved

    def read_bytes(
        self,
        path: str,
        limit: int,
        *,
        root: str | None = None,
        within: str | None = None,
    ) -> bytes:
        if root is None:
            self.unrooted_reads.append(path)
            resolved = self._resolve(path)
        else:
            resolved = self._rooted(path, root, within)
        if resolved in self.specials or resolved in self.dirs:
            raise NotRegularFile(f"not a regular file: {path}")
        if resolved not in self.files:
            raise FileNotFoundError(path)
        return self.files[resolved][: limit + 1]

    def list_dir(self, path: str, *, root: str | None = None) -> list[str]:
        if root is not None:
            self._walk("list_dir", path + "/.", root)
            if path in self.links:
                raise OSError(f"a link: {path}")
        resolved = self._resolve(path)
        if resolved not in self.dirs:
            raise NotADirectoryError(path)
        prefix = resolved.rstrip("/") + "/"
        names = set()
        for group in (self.files, self.dirs, self.links, self.specials):
            for item in group:
                if item.startswith(prefix) and item != resolved:
                    names.add(item[len(prefix) :].split("/")[0])
        return sorted(names)

    def real_path(self, path: str) -> str:
        return self._resolve(path)

    def read_regular(
        self, path: str, limit: int, *, root: str | None = None
    ) -> bytes:
        if root is not None:
            self._walk("read_regular", path, root)
        if path in self.links:
            raise LinkRefused(f"a link: {path}")
        if path not in self.files:
            raise NotRegularFile(f"not a regular file: {path}")
        return self.files[path][: limit + 1]

    def _walk(self, call: str, path: str, root: str | None) -> None:
        """With a root, no component below it may be a link, as the
        descriptor walk of the local adapter guarantees."""
        if root is None:
            self.unrooted.append(f"{call} {path}")
            return
        if path != root and not path.startswith(root.rstrip("/") + "/"):
            raise OSError(f"outside the root: {path}")
        current = root
        for part in path[len(root) :].strip("/").split("/")[:-1]:
            current = f"{current}/{part}"
            if current in self.links:
                raise OSError(f"a link on the path: {current}")

    def make_dirs(self, path: str, *, root: str | None = None) -> None:
        self._walk("make_dirs", path + "/.", root)
        if path in self.links or path in self.files:
            raise OSError(f"not a directory: {path}")
        if path not in self.dirs:
            self.made_dirs.append(path)
        self.mkdir(path)

    def remove_file(self, path: str, *, root: str | None = None) -> None:
        if self.before_remove:
            self.before_remove(path)
        self._walk("remove_file", path, root)
        if path in self.fail_remove:
            raise self.fail_remove[path]
        if path not in self.files:
            raise OSError(f"not a regular file: {path}")
        del self.files[path]
        self.removed.append(path)

    def remove_dir(self, path: str, *, root: str | None = None) -> None:
        self._walk("remove_dir", path, root)
        if path not in self.dirs:
            raise NotADirectoryError(path)
        if self.list_dir(path):
            raise OSError(f"directory not empty: {path}")
        self.dirs.discard(path)
        self.removed_dirs.append(path)

    def write_atomic(
        self, path: str, data: bytes, *, root: str | None = None
    ) -> None:
        if self.before_write:
            self.before_write(path)
        self._walk("write_atomic", path, root)
        if root is None:
            # Without a root the parent path is followed, as a path
            # based system call does.
            parent = self._resolve(posixpath.dirname(path))
            path = f"{parent}/{posixpath.basename(path)}"
        if path in self.fail_write:
            raise self.fail_write[path]
        if posixpath.dirname(path) not in self.dirs:
            raise FileNotFoundError(path)
        self.files[path] = data
        self.written.append(path)


class FakeGit:
    """Git facts set by the test."""

    def __init__(
        self, top: str | None = "/repo", commit: str | None = "a" * 40
    ):
        self.top = top
        self.commit = commit
        self.untracked: set[str] = set()
        self.staged: set[str] = set()
        self.unstaged: set[str] = set()
        self.ignored: set[str] = set()
        self.calls: list[tuple[Any, ...]] = []
        self.fail_status = False
        # Index entries: path relative to the root -> mode.
        self.index: dict[str, str] = {}
        self.fail_tracked = False
        self.on_status: Any = None

    def toplevel(self, directory: str) -> str | None:
        self.calls.append(("toplevel", directory))
        if self.top and (
            directory == self.top or directory.startswith(self.top + "/")
        ):
            return self.top
        return None

    def head_commit(self, root: str) -> str | None:
        return self.commit

    def status(
        self, root: str, paths: Sequence[str] | None = None
    ) -> GitStatus:
        self.calls.append(("status", root, tuple(paths or ())))
        if self.on_status:
            self.on_status(paths)
        if self.fail_status:
            raise GitError("unreadable index")

        def pick(group: set[str]) -> frozenset[str]:
            if paths is None:
                return frozenset(group)
            return frozenset(item for item in group if item in paths)

        return GitStatus(
            pick(self.untracked),
            pick(self.staged),
            pick(self.unstaged),
            pick(self.ignored),
        )

    def tracked(self, root: str, prefix: str):
        from processkit.core.ports import TrackedFile

        self.calls.append(("tracked", root, prefix))
        if self.fail_tracked:
            raise GitError("unreadable index")
        start = prefix.rstrip("/") + "/"
        return tuple(
            TrackedFile(path, mode)
            for path, mode in sorted(self.index.items())
            if path.startswith(start)
        )


class FakeClock:
    """A settable clock; ``reads`` counts the request-time readings."""

    def __init__(self, now: float = 1794355200.0) -> None:
        self.time = now
        self.reads = 0

    def now_utc(self) -> str:
        return "2026-11-11T00:00:00.000000Z"

    def now(self) -> float:
        self.reads += 1
        return self.time


class FakeIdentity:
    def login_name(self) -> str:
        return "tester"


class ListLog:
    def __init__(self) -> None:
        self.records: list[Mapping[str, Any]] = []

    def emit(self, record: Mapping[str, Any]) -> None:
        self.records.append(record)


class FakeConfirmer:
    """Answers with a fixed result and records what it was shown."""

    def __init__(self, answer: str = REQUIRED) -> None:
        self.answer = answer
        self.presented: list[tuple[Mapping[str, Any], bool]] = []
        self.notes: list[tuple[list[str], bool]] = []
        self.events: list[str] = []
        self.asked = 0
        self.on_confirm: Any = None

    def present(self, plan: Mapping[str, Any], dry_run: bool) -> None:
        self.presented.append((plan, dry_run))

    def note(self, lines, dry_run: bool = False) -> None:
        self.notes.append((list(lines), dry_run))
        self.events.append("note")

    def confirm(self, plan: Mapping[str, Any]) -> str:
        self.asked += 1
        if self.on_confirm:
            self.on_confirm()
        return self.answer


class FakeInterrupt:
    """Reports a signal once ``after`` writes were checked."""

    def __init__(self, signal: int | None = None, after: int = 0) -> None:
        self.signal = signal
        self.after = after
        self.checks = 0

    def requested(self) -> int | None:
        self.checks += 1
        if self.signal is not None and self.checks > self.after:
            return self.signal
        return None


__all__ = [
    "AtomicReplaceError",
    "CONFIRMED",
    "FakeClock",
    "FakeConfirmer",
    "FakeGit",
    "FakeIdentity",
    "FakeInterrupt",
    "ListLog",
    "MemoryFS",
]


class FakeAccessSet:
    """An access set that hides the given (kind, namespace, name) keys,
    or single verbs on them as (verb, kind, namespace, name)."""

    def __init__(self, rows: list[list[str]]) -> None:
        from processkit.adapters.access_local import digest_of

        self.rows = {tuple(row) for row in rows}
        self.digest = digest_of(rows)

    def may(self, verb: str, kind: str, namespace: str, name: str) -> bool:
        return (verb, kind, namespace, name) in self.rows

    def binding(self, verb: str, kind: str, namespace: str, name: str):
        return None


class FakeAccess:
    """A restricting access policy; counts how often it is asked."""

    def __init__(self, hidden: Sequence[tuple[str, ...]] = ()) -> None:
        self.hidden = set(hidden)
        self.calls = 0
        self.times: list[Any] = []
        self.principals: list[Any] = []

    def access_set(
        self,
        principal: Any,
        items: Any,
        request_time: Any = None,
        declared: Any = None,
    ) -> FakeAccessSet:
        self.calls += 1
        self.times.append(request_time)
        self.principals.append(principal)
        rows = []
        for item in items:
            key = (item.kind, item.namespace, item.name)
            for verb in ("get", "list"):
                if key in self.hidden or (verb, *key) in self.hidden:
                    continue
                rows.append([verb, *key])
        return FakeAccessSet(rows)


class FakePins:
    """Pins the same profiles for every principal."""

    def __init__(self, *profiles: str) -> None:
        self.profiles = tuple(sorted(set(profiles)))

    def pinned_profiles(self, principal: Any) -> tuple[str, ...]:
        return self.profiles


class FakeProbe:
    """Stamps from the content of a ``MemoryFS`` and a ``FakeGit``."""

    def __init__(self, fs: MemoryFS, git: FakeGit) -> None:
        self.fs = fs
        self.git = git
        self.stamps = 0
        self.racy: set[str] = set()
        self.touched: dict[str, int] = {}

    def stamp(self, path: str) -> Any:
        from processkit.core.ports import Stamp

        self.stamps += 1
        fs = self.fs
        resolved = fs._resolve(path)
        if resolved in fs.files:
            state: Any = ("file", fs.files[resolved])
        elif resolved in fs.dirs:
            state = ("directory", tuple(fs.list_dir(resolved)))
        else:
            state = None
        return Stamp((state, self.touched.get(path, 0)), path in self.racy)

    def repository(self, root: str) -> Any:
        from processkit.core.ports import Stamp

        git = self.git
        state = (
            git.top,
            git.commit,
            tuple(sorted(git.untracked)),
            tuple(sorted(git.staged)),
            tuple(sorted(git.unstaged)),
        )
        return Stamp(state)


class FakeTimer:
    def __init__(self, now: float = 0.0) -> None:
        self.now = now

    def monotonic(self) -> float:
        return self.now
