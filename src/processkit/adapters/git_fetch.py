"""Hardened Git child processes for ``processkit fetch`` (PK-INH-034,
PK-INH-036, PK-SEC-003, PK-SEC-015, PK-SEC-028; plan section 4.4 with
the review amendments F-01, F-02, F-03, F-16).

The only code that starts a process for upstream content. Rules:

- The program is the absolute path of ``git`` found once on ``PATH``;
  every call is an argument vector without a shell, built from the
  fixed command table below.
- Every command names a private bare repository with ``--git-dir`` and
  runs in a private, empty working directory; repository discovery is
  stopped by ``GIT_CEILING_DIRECTORIES``. The serving repository, its
  configuration, and its hooks are never read or changed.
- The private directory and everything processkit creates in it are
  reached by descriptor from the repository root, without following a
  link (PK-STORE-013; PK1-P8 verification round 1, V1-01). processkit
  lays out the bare repository itself, because ``git init`` works on
  the resolved path of its directory. Git is given the directories as
  descriptor paths (``/proc/<pid>/fd/<n>``) where the platform has
  them, so a path component that is replaced while Git runs cannot
  redirect it; see ``_Run`` for the platforms without them.
- A source and a commit are validated here again before they become
  an argument, and stand after ``--`` or ``--end-of-options``.
- processkit adds no credential to the arguments, the environment, or
  the configuration. The Git configuration of the operating-system
  user stays in force, so credential helpers and SSH settings work.
- Every process has a time limit and its own process group; on a
  time-out, an interrupt, a size bound, or an error the group is
  killed and the private directory is removed, relative to the
  descriptor of its parent.
- Output of Git never reaches a diagnostic or a result.
"""

from __future__ import annotations

import contextlib
import fcntl
import os
import re
import secrets
import select
import shutil
import signal
import subprocess
import time
from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence
from functools import partial
from typing import Any

from processkit.core.kernel.sources import (
    is_commit_id,
    source_problem,
    valid_ref_name,
)
from processkit.core.ports import (
    EXECUTABLE_ENTRY,
    FILE_ENTRY,
    MISSING,
    SYMLINK_ENTRY,
    TOO_LARGE,
    UNREACHABLE,
    ExportedBlob,
    FetchFailure,
)

# Release constants (baseline N-22); see docs/reference/inheritance.md.
MINIMUM_GIT = (2, 47, 0)
LIST_SECONDS = 120
FETCH_SECONDS = 600
LOCAL_SECONDS = 120
MAX_LISTING_BYTES = 1 << 20
MAX_TREE_ENTRIES = 200_000
MAX_TREE_BYTES = 256 << 20
MAX_COMMIT_BYTES = 2 << 30
MAX_STDERR_BYTES = 64 << 10
DEBUG_BYTES = 2048
CHUNK = 1 << 16
POLL_SECONDS = 0.02
SIZE_CHECK_SECONDS = 0.5

REMOVED = frozenset(
    {
        "GIT_DIR",
        "GIT_WORK_TREE",
        "GIT_INDEX_FILE",
        "GIT_OBJECT_DIRECTORY",
        "GIT_ALTERNATE_OBJECT_DIRECTORIES",
        "GIT_COMMON_DIR",
        "GIT_NAMESPACE",
        "GIT_PREFIX",
        "GIT_SHALLOW_FILE",
        "GIT_GRAFT_FILE",
        "GIT_REPLACE_REF_BASE",
        "GIT_TEMPLATE_DIR",
        "GIT_EXEC_PATH",
        "GIT_CURL_VERBOSE",
        "GIT_EDITOR",
        "GIT_PAGER",
        "GIT_EXTERNAL_DIFF",
        "GIT_DEFAULT_HASH",
        "GIT_CEILING_DIRECTORIES",
        "GIT_DISCOVERY_ACROSS_FILESYSTEM",
        "GIT_NO_LAZY_FETCH",
        "GIT_ALLOW_PROTOCOL",
    }
)
REMOVED_PREFIXES = ("GIT_TRACE", "PROCESSKIT_")
FIXED_ENVIRONMENT = {
    "GIT_TERMINAL_PROMPT": "0",
    "GIT_OPTIONAL_LOCKS": "0",
    "GIT_ALLOW_PROTOCOL": "file:https:ssh",
    "GIT_NO_LAZY_FETCH": "1",
    "GIT_DISCOVERY_ACROSS_FILESYSTEM": "0",
    "LC_ALL": "C",
}
FIXED_CONFIGURATION = (
    "core.fsmonitor=false",
    "protocol.version=2",
    "fetch.fsckObjects=true",
    "submodule.recurse=false",
    "fetch.recurseSubmodules=false",
    "gc.auto=0",
    "maintenance.auto=false",
    "http.followRedirects=false",
    "http.lowSpeedLimit=1000",
    "http.lowSpeedTime=60",
)
FETCH_OPTIONS = (
    "fetch",
    "--quiet",
    "--no-tags",
    "--no-recurse-submodules",
    "--no-write-fetch-head",
    "--no-auto-maintenance",
)
FALLBACK_REFSPECS = (
    "+refs/heads/*:refs/pk/heads/*",
    "+refs/tags/*:refs/pk/tags/*",
)
_MODES = {
    b"100644": FILE_ENTRY,
    b"100664": FILE_ENTRY,
    b"100755": EXECUTABLE_ENTRY,
    b"120000": SYMLINK_ENTRY,
}
_SUBMODULE = b"160000"
_VERSION = re.compile(rb"git version (\d+)\.(\d+)(?:\.(\d+))?")
_LAYOUT = (".processkit", "upstreams", "v1", "tmp")
CACHE = "cache-directory"
PROC = "proc"
CHDIR = "chdir"
# The path of an open descriptor of a process, where the platform has
# one that can be walked through (Linux).
_PROC = "/proc/{pid}/fd/{fd}"
_ROOT = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0)
_DIR = _ROOT | getattr(os, "O_NOFOLLOW", 0)
_FILE = os.O_RDWR | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0)
_HEAD = b"ref: refs/heads/main\n"
_CONFIG = {
    "sha1": b"[core]\n\trepositoryformatversion = 0\n\tbare = true\n",
    "sha256": (
        b"[core]\n\trepositoryformatversion = 1\n\tbare = true\n"
        b"[extensions]\n\tobjectformat = sha256\n"
    ),
}
_SKELETON = (
    "objects",
    "objects/info",
    "objects/pack",
    "refs",
    "refs/heads",
    "refs/tags",
)


class _Stopped(Exception):
    """A child was killed: ``why`` is ``timeout``, ``interrupted``, or
    the name of the bound that was exceeded."""

    def __init__(self, why: str) -> None:
        super().__init__(why)
        self.why = why


def _failure(stopped: _Stopped) -> FetchFailure:
    if stopped.why in ("timeout", "interrupted"):
        return FetchFailure(UNREACHABLE, stopped.why)
    return FetchFailure(TOO_LARGE, stopped.why)


def _tree_size(folder: int) -> int:
    """Bytes of the files below an open directory; no link is
    followed and no path is used."""
    total = 0
    try:
        for _base, _dirs, files, inner in os.fwalk(".", dir_fd=folder):
            for name in files:
                try:
                    found = os.stat(name, dir_fd=inner, follow_symlinks=False)
                except OSError:
                    continue
                total += found.st_size
    except OSError:
        pass
    return total


def _empty(folder: int) -> None:
    """Remove every entry of an open directory; no link is followed.
    The listing uses a descriptor of its own: the read position of
    ``folder`` is shared with whoever else lists it."""
    try:
        fresh = os.open(".", _ROOT, dir_fd=folder)
    except OSError:
        return
    try:
        for name in os.listdir(fresh):
            try:
                os.unlink(name, dir_fd=fresh)
            except OSError:
                shutil.rmtree(name, dir_fd=fresh, ignore_errors=True)
    except OSError:
        pass
    finally:
        os.close(fresh)


def _close(descriptors: Iterable[int]) -> None:
    for descriptor in descriptors:
        with contextlib.suppress(OSError):
            os.close(descriptor)


def _walk(root: str, create: bool) -> tuple[list[int], list[int]]:
    """Descriptors of the root and of each directory of the layout
    below it, each opened relative to its parent without following a
    link, and the positions of the directories that were created.
    The root itself is trusted and may be reached through a link, as
    on the write path (``fs_local._open_directory``)."""
    chain = [os.open(root, _ROOT)]
    created: list[int] = []
    try:
        for position, part in enumerate(_LAYOUT):
            if create:
                try:
                    os.mkdir(part, dir_fd=chain[-1])
                    created.append(position)
                except FileExistsError:
                    pass
            chain.append(os.open(part, _DIR, dir_fd=chain[-1]))
    except BaseException:
        _unmake(chain, created)
        _close(chain)
        raise
    return chain, created


def _unmake(chain: list[int], created: list[int]) -> None:
    """Remove again the layout directories that a run created and
    that are still empty; ``rmdir`` follows no link."""
    for position in reversed(created):
        with contextlib.suppress(OSError):
            os.rmdir(_LAYOUT[position], dir_fd=chain[position])


def _fill(folder: int, name: str, data: bytes) -> None:
    descriptor = os.open(name, _FILE, 0o666, dir_fd=folder)
    try:
        os.write(descriptor, data)
    finally:
        os.close(descriptor)


def _read(descriptor: int, limit: int) -> bytes:
    chunks = []
    offset = 0
    while offset < limit:
        chunk = os.pread(descriptor, min(CHUNK, limit - offset), offset)
        if not chunk:
            break
        chunks.append(chunk)
        offset += len(chunk)
    return b"".join(chunks)


class _Run:
    """One private directory ``tmp/git-<random>``: a bare repository,
    an empty hooks directory, and an empty working directory.

    Every directory and file is created and opened relative to the
    descriptor of its parent, starting at the repository root, and no
    component is followed as a link. The directory is private to the
    user (mode 0700) and locked while the run lives, so that a later
    ``fetch`` can tell the directory of a dead run from a live one.

    Git needs paths. Two ways to give it some that a replaced
    component cannot redirect:

    - ``proc``: the Git directory, the hooks directory, and the
      working directory are named ``/proc/<pid>/fd/<n>``, the
      descriptors this process holds. Git builds every path it writes
      from the Git directory it was given, so everything it creates
      is created in the opened directory, wherever a path leads now.
    - ``chdir``, where the platform has no such paths: the child
      changes to the opened Git directory by descriptor and names it
      ``.``. Git turns ``.`` into the absolute path of its working
      directory when it starts and writes its lock files by that
      path, so a component that is replaced by a link after that
      moment, while Git runs, can still redirect those writes.

    In both ways the path from the root to the private directory is
    walked again by descriptor before and after every Git process; a
    run whose directory is no longer the one below the root fails.
    """

    def __init__(self, fetcher: GitFetcher, object_format: str) -> None:
        self._fetcher = fetcher
        self._children: list[subprocess.Popen[bytes]] = []
        self._serial = 0
        self._open: list[int] = []
        self.name = "git-" + secrets.token_hex(8)
        self.directory = os.path.join(fetcher.tmp_root, self.name)
        self._chain, self._created = _walk(fetcher.root, create=True)
        self.tmp_fd = self._chain[-1]
        self._made = False
        try:
            os.mkdir(self.name, 0o700, dir_fd=self.tmp_fd)
            self._made = True
            self.run_fd = self._inner(self.tmp_fd, self.name, make=False)
            # In use until the descriptor is closed; the cache adapter
            # removes a directory whose lock is free (``clean``).
            with contextlib.suppress(OSError):
                fcntl.flock(self.run_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            self.hooks_fd = self._inner(self.run_fd, "hooks")
            self.work_fd = self._inner(self.run_fd, "work")
            self.git_fd = self._inner(self.run_fd, "repo.git")
            for part in _SKELETON:
                os.mkdir(part, dir_fd=self.git_fd)
            _fill(self.git_fd, "HEAD", _HEAD)
            _fill(self.git_fd, "config", _CONFIG[object_format])
            self.pin = fetcher.pin or self._pin()
        except BaseException:
            self.close()
            raise

    def _inner(self, parent: int, name: str, make: bool = True) -> int:
        if make:
            os.mkdir(name, 0o700, dir_fd=parent)
        descriptor = os.open(name, _DIR, dir_fd=parent)
        self._open.append(descriptor)
        return descriptor

    def _path(self, descriptor: int) -> str:
        return _PROC.format(pid=os.getpid(), fd=descriptor)

    def _pin(self) -> str:
        """``proc`` when the descriptor path of the Git directory
        leads to that directory, ``chdir`` otherwise."""
        try:
            named = os.stat(self._path(self.git_fd))
        except OSError:
            return CHDIR
        held = os.fstat(self.git_fd)
        same = (named.st_dev, named.st_ino) == (held.st_dev, held.st_ino)
        return PROC if same else CHDIR

    def check(self) -> None:
        """The private directory is still the one that the path from
        the root leads to; ``OSError`` otherwise."""
        chain, _ = _walk(self._fetcher.root, create=False)
        try:
            found = os.open(self.name, _DIR, dir_fd=chain[-1])
            chain.append(found)
            now, held = os.fstat(found), os.fstat(self.run_fd)
        finally:
            _close(chain)
        if (now.st_dev, now.st_ino) != (held.st_dev, held.st_ino):
            raise OSError("the private directory was replaced")

    def vector(self, arguments: Sequence[str], with_git_dir: bool = True):
        fetcher = self._fetcher
        if self.pin == PROC:
            hooks, git_dir = self._path(self.hooks_fd), self._path(self.git_fd)
        else:
            hooks, git_dir = "../hooks", "."
        prefix = [fetcher.program, "-c", f"core.hooksPath={hooks}"]
        for setting in FIXED_CONFIGURATION:
            prefix += ["-c", setting]
        if with_git_dir:
            prefix.append(f"--git-dir={git_dir}")
        return [*prefix, *arguments]

    def environment(self) -> dict[str, str]:
        return self._fetcher.environment(self.directory)

    def _file(self, name: str) -> tuple[str, int]:
        self._serial += 1
        name = f"{name}-{self._serial}"
        return name, os.open(name, _FILE, 0o600, dir_fd=self.run_fd)

    def _start(self, arguments, with_git_dir, **streams):
        """Start Git in the opened working directory."""
        self.check()
        where: dict[str, Any] = {}
        if self.pin == PROC:
            where["cwd"] = self._path(self.work_fd)
        else:
            where["preexec_fn"] = partial(os.fchdir, self.git_fd)
        child = subprocess.Popen(  # noqa: S603 - fixed argument vector
            self.vector(arguments, with_git_dir),
            env=self.environment(),
            start_new_session=True,
            close_fds=True,
            **where,
            **streams,
        )
        self._children.append(child)
        return child

    def call(
        self,
        arguments: Sequence[str],
        seconds: float,
        *,
        with_git_dir: bool = True,
        limit: int = MAX_LISTING_BYTES,
    ) -> tuple[int, bytes]:
        """Run to the end with closed standard input; return the exit
        status and standard output (bounded). Raises ``_Stopped``, and
        ``OSError`` when the private directory cannot be used."""
        fetcher = self._fetcher
        out_name, out = self._file("out")
        try:
            err_name, err = self._file("err")
        except BaseException:
            os.close(out)
            raise
        try:
            child = self._start(
                arguments,
                with_git_dir,
                stdin=subprocess.DEVNULL,
                stdout=out,
                stderr=err,
            )
            deadline = time.monotonic() + seconds
            checked = 0.0
            while child.poll() is None:
                now = time.monotonic()
                if now > deadline:
                    self._kill(child)
                    raise _Stopped("timeout")
                if fetcher.interrupted():
                    self._kill(child)
                    raise _Stopped("interrupted")
                if now - checked > SIZE_CHECK_SECONDS:
                    checked = now
                    if _tree_size(self.run_fd) > MAX_COMMIT_BYTES:
                        self._kill(child)
                        raise _Stopped("upstream-commit-bytes")
                time.sleep(POLL_SECONDS)
            self._children.remove(child)
            self._debug(err)
            if os.fstat(out).st_size > limit:
                raise _Stopped("upstream-listing-bytes")
            data = _read(out, limit)
        finally:
            _close((out, err))
            for name in (out_name, err_name):
                with contextlib.suppress(OSError):
                    os.unlink(name, dir_fd=self.run_fd)
        self.check()
        return child.returncode, data

    def _debug(self, err: int) -> None:
        log = self._fetcher.debug
        if log is None:
            return
        try:
            text = _read(err, MAX_STDERR_BYTES)[:DEBUG_BYTES]
        except OSError:
            return
        if text:
            log(text.decode("utf-8", "replace"))

    def batch(self) -> subprocess.Popen[bytes]:
        _, err = self._file("err")
        try:
            return self._start(
                ("cat-file", "--batch"),
                True,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=err,
                bufsize=0,
            )
        finally:
            os.close(err)

    @staticmethod
    def _kill(child: subprocess.Popen[bytes]) -> None:
        try:
            os.killpg(child.pid, signal.SIGKILL)
        except (ProcessLookupError, PermissionError):
            pass
        for stream in (child.stdin, child.stdout):
            if stream is not None:
                with contextlib.suppress(OSError):
                    stream.close()
        with contextlib.suppress(Exception):
            child.wait(timeout=10)

    def close(self) -> None:
        """Kill what still runs and remove the private directory,
        relative to the descriptor of its parent: also when a path
        component changed, and never through a link."""
        for child in list(self._children):
            self._kill(child)
        self._children.clear()
        if self._made:
            self._made = False
            if self._open:
                # By descriptor first: what the run wrote is removed
                # also when the directory was renamed meanwhile.
                _empty(self._open[0])
            shutil.rmtree(self.name, dir_fd=self.tmp_fd, ignore_errors=True)
        _close(self._open)
        self._open = []
        # Leave no trace: a cache directory that this run created and
        # that is still empty is removed again, so a dry run leaves
        # the cache byte-identical (verification round 1, F-05).
        _unmake(self._chain, self._created)
        _close(self._chain)
        self._chain, self._created = [], []


class GitFetcher:
    """The ``UpstreamFetcher`` port over the ``git`` program."""

    def __init__(
        self,
        root: str,
        *,
        environ: Mapping[str, str] | None = None,
        interrupted: Callable[[], bool] | None = None,
        debug: Callable[[str], None] | None = None,
        seconds: Mapping[str, float] | None = None,
        pin: str | None = None,
    ) -> None:
        self.root = root
        self.pin = pin
        self._environ = dict(os.environ if environ is None else environ)
        self._interrupted = interrupted
        self.debug = debug
        self._seconds = {
            "list": LIST_SECONDS,
            "fetch": FETCH_SECONDS,
            "local": LOCAL_SECONDS,
            **(seconds or {}),
        }
        self.tmp_root = os.path.join(root, *_LAYOUT)
        found = shutil.which("git", path=self._environ.get("PATH"))
        self.program = os.path.abspath(found) if found else None

    # -- shared ------------------------------------------------------
    def interrupted(self) -> bool:
        return bool(self._interrupted and self._interrupted())

    def environment(self, directory: str) -> dict[str, str]:
        """The caller's environment minus the deny list, plus the
        fixed variables; nothing else is added (baseline N-23)."""
        kept = {
            name: value
            for name, value in self._environ.items()
            if name not in REMOVED and not name.startswith(REMOVED_PREFIXES)
        }
        kept.update(FIXED_ENVIRONMENT)
        kept["GIT_CEILING_DIRECTORIES"] = os.path.dirname(directory)
        return kept

    def _open(self, object_format: str = "sha1") -> _Run:
        if self.program is None:
            raise FetchFailure(UNREACHABLE, "git-missing")
        try:
            return _Run(self, object_format)
        except OSError:
            # A component that is a link, that is no directory, or that
            # disappeared during the walk (PK-STORE-013).
            raise FetchFailure(UNREACHABLE, CACHE) from None

    @staticmethod
    def _checked_source(source: str) -> str:
        if source_problem(source) is not None:
            raise FetchFailure(UNREACHABLE, "source-not-accepted")
        return source

    # -- the port ----------------------------------------------------
    def probe(self) -> None:
        """``git version`` must report the supported floor or later."""
        run = self._open()
        try:
            code, out = run.call(
                ("version",), self._seconds["local"], with_git_dir=False
            )
        except _Stopped as stopped:
            raise _failure(stopped) from None
        except OSError:
            raise FetchFailure(UNREACHABLE, CACHE) from None
        finally:
            run.close()
        found = _VERSION.match(out) if code == 0 else None
        if found is None:
            raise FetchFailure(UNREACHABLE, "git-version")
        version = tuple(int(part or 0) for part in found.groups())
        if version < MINIMUM_GIT:
            raise FetchFailure(UNREACHABLE, "git-version")

    def list_refs(self, source: str, names: Sequence[str]) -> dict[str, str]:
        self._checked_source(source)
        wanted = [
            name
            for name in names
            if name.startswith("refs/") and valid_ref_name(name)
        ]
        if not wanted:
            return {}
        # A peeled tag is listed only when its own pattern is given.
        patterns = [*wanted, *(name + "^{}" for name in wanted)]
        run = self._open()
        try:
            code, out = run.call(
                ("ls-remote", "--", source, *patterns), self._seconds["list"]
            )
        except _Stopped as stopped:
            raise _failure(stopped) from None
        except OSError:
            raise FetchFailure(UNREACHABLE, CACHE) from None
        finally:
            run.close()
        if code != 0:
            raise FetchFailure(UNREACHABLE, "ls-remote")
        accepted = set(wanted) | {name + "^{}" for name in wanted}
        found: dict[str, str] = {}
        for line in out.split(b"\n"):
            oid, _, name = line.partition(b"\t")
            try:
                key, value = name.decode("utf-8"), oid.decode("ascii")
            except UnicodeDecodeError:
                continue
            if key in accepted and is_commit_id(value):
                found[key] = value
        return found

    @contextlib.contextmanager
    def export(
        self, source: str, commit: str
    ) -> Iterator[Iterable[ExportedBlob]]:
        self._checked_source(source)
        if not is_commit_id(commit):
            raise FetchFailure(MISSING, "commit-not-accepted")
        object_format = "sha256" if len(commit) == 64 else "sha1"
        run = self._open(object_format)
        try:
            try:
                self._fetch(run, source, commit)
                entries = self._tree(run, commit)
            except _Stopped as stopped:
                raise _failure(stopped) from None
            except OSError:
                raise FetchFailure(UNREACHABLE, CACHE) from None
            yield self._blobs(run, entries)
        finally:
            run.close()

    # -- steps -------------------------------------------------------
    def _fetch(self, run: _Run, source: str, commit: str) -> None:
        seconds = self._seconds["fetch"]
        shallow = (*FETCH_OPTIONS, "--depth=1", "--", source, commit)
        code, _ = run.call(shallow, seconds)
        if code != 0:
            everything = (*FETCH_OPTIONS, "--", source, *FALLBACK_REFSPECS)
            code, _ = run.call(everything, seconds)
            if code != 0:
                raise FetchFailure(UNREACHABLE, "fetch")
        verify = (
            "rev-parse",
            "--verify",
            "--quiet",
            "--end-of-options",
            commit + "^{commit}",
        )
        code, _ = run.call(verify, self._seconds["local"])
        if code != 0:
            raise FetchFailure(MISSING, "commit")

    def _tree(self, run: _Run, commit: str) -> list[tuple[bytes, str, str]]:
        """(path, type, object ID) of every file and link, in the
        order Git gives; submodule entries are left out."""
        listing = (
            "ls-tree",
            "-r",
            "-z",
            "--full-tree",
            "--end-of-options",
            commit,
        )
        try:
            code, out = run.call(
                listing, self._seconds["local"], limit=MAX_TREE_BYTES
            )
        except _Stopped as stopped:
            if stopped.why == "upstream-listing-bytes":
                raise _Stopped("upstream-tree-entries") from None
            raise
        if code != 0:
            raise FetchFailure(UNREACHABLE, "ls-tree")
        entries = []
        for row in out.split(b"\0"):
            if not row:
                continue
            head, tab, path = row.partition(b"\t")
            parts = head.split(b" ")
            if not tab or len(parts) != 3 or not path:
                raise FetchFailure(UNREACHABLE, "ls-tree")
            mode, _, oid = parts
            if mode == _SUBMODULE:
                continue
            name = oid.decode("ascii", "replace")
            if mode not in _MODES or not is_commit_id(name):
                raise FetchFailure(UNREACHABLE, "unsupported-tree-entry")
            entries.append((path, _MODES[mode], name))
            if len(entries) > MAX_TREE_ENTRIES:
                raise FetchFailure(TOO_LARGE, "upstream-tree-entries")
        return entries

    def _blobs(
        self, run: _Run, entries: list[tuple[bytes, str, str]]
    ) -> Iterator[ExportedBlob]:
        """Raw blob bytes from one ``cat-file --batch`` process: no
        filter, no attribute, and no path of the upstream is applied."""
        try:
            child = run.batch()
        except OSError:
            raise FetchFailure(UNREACHABLE, CACHE) from None
        reader = _Reader(self, child, self._seconds["local"])
        total = 0
        try:
            for path, kind, oid in entries:
                reader.finish()
                child.stdin.write(oid.encode("ascii") + b"\n")
                head = reader.line().split(b" ")
                if len(head) != 3 or head[1] != b"blob":
                    raise FetchFailure(MISSING, "object")
                size = int(head[2])
                total += size
                if total > MAX_COMMIT_BYTES:
                    raise FetchFailure(TOO_LARGE, "upstream-commit-bytes")
                yield path, kind, size, reader.content(size)
            reader.finish()
        except _Stopped as stopped:
            raise _failure(stopped) from None
        except (OSError, ValueError):
            raise FetchFailure(UNREACHABLE, "cat-file") from None


class _Reader:
    """Bounded, timed reads from the standard output of ``cat-file``."""

    def __init__(
        self, fetcher: GitFetcher, child: subprocess.Popen[bytes], seconds
    ) -> None:
        self._fetcher = fetcher
        self._fd = child.stdout.fileno()
        self._seconds = seconds
        self._buffer = b""
        self._pending = 0

    def _more(self) -> None:
        deadline = time.monotonic() + self._seconds
        while True:
            ready, _, _ = select.select([self._fd], [], [], 0.2)
            if ready:
                data = os.read(self._fd, CHUNK)
                if not data:
                    raise OSError("cat-file ended")
                self._buffer += data
                return
            if self._fetcher.interrupted():
                raise _Stopped("interrupted")
            if time.monotonic() > deadline:
                raise _Stopped("timeout")

    def line(self) -> bytes:
        while b"\n" not in self._buffer:
            if len(self._buffer) > 256:
                raise OSError("header too long")
            self._more()
        head, _, self._buffer = self._buffer.partition(b"\n")
        return head

    def content(self, size: int) -> Iterator[bytes]:
        """``size`` bytes in chunks, then the line end that follows."""
        self._pending = size + 1
        while self._pending > 1:
            if not self._buffer:
                self._more()
            chunk = self._buffer[: self._pending - 1]
            self._buffer = self._buffer[len(chunk) :]
            self._pending -= len(chunk)
            if chunk:
                yield chunk
        self.finish()

    def finish(self) -> None:
        """Skip what the consumer left of the current blob."""
        while self._pending > 0:
            if not self._buffer:
                self._more()
            taken = min(self._pending, len(self._buffer))
            self._buffer = self._buffer[taken:]
            self._pending -= taken
