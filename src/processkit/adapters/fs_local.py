"""Local filesystem adapter (PK-STORE-020, -058, -059)."""

from __future__ import annotations

import errno
import os
import secrets
import stat as stat_module

from processkit.core.ports import (
    DIRECTORY,
    FILE,
    LINK,
    SPECIAL,
    AtomicReplaceError,
    FileStat,
    LinkRefused,
    NotRegularFile,
)

_RESOLVE_ATTEMPTS = 8
_NOFOLLOW = getattr(os, "O_NOFOLLOW", 0)
_READ = os.O_RDONLY | getattr(os, "O_NONBLOCK", 0)
# What ``open`` with ``O_NOFOLLOW`` reports for a link (FreeBSD:
# EMLINK; Linux and macOS: ELOOP).
_LINK_ERRORS = (errno.ELOOP, errno.EMLINK)
MAX_LINKS = 40


class _Unreadable(Exception):
    """A component was a link, and its target could not be read."""


def _resolve(path: str) -> str:
    """Resolve the links of ``path`` (made absolute against the
    working directory) by ``lstat`` and ``readlink`` of each component.

    For a tree that does not change, the answer is the one that
    ``os.path.realpath`` gives on CPython 3.12, 3.13, and 3.14:

    - a component that does not exist, or that cannot be examined
      (its directory cannot be searched, the name is too long), stays
      as it is named, and so does what follows it; nothing below such
      a component can be opened;
    - a link that leads back to itself stays in the answer,
      unresolved, with what follows it. The callers examine the
      answer again and refuse the link.

    A component that is a link whose target cannot be read raises
    ``_Unreadable``: the one case in which the interpreters differ.
    """
    try:
        if not path.startswith("/"):
            path = os.getcwd().rstrip("/") + "/" + path
        return _join("/", path, {})[0]
    except (OSError, ValueError, RecursionError):
        # ``readlink`` failed, the path holds a NUL, or the links are
        # nested deeper than can be followed.
        raise _Unreadable from None


def _join(
    base: str, rest: str, seen: dict[str, str | None]
) -> tuple[str, bool]:
    """Append ``rest`` to the resolved directory ``base``. ``seen``
    maps each link met so far to its resolution, None while it is
    being resolved. False: a link led back to itself."""
    if rest.startswith("/"):
        base = "/"
    while rest:
        name, _, rest = rest.partition("/")
        if name in ("", "."):
            continue
        if name == "..":
            base = base.rpartition("/")[0] or "/"
            continue
        current = base.rstrip("/") + "/" + name
        try:
            linked = stat_module.S_ISLNK(os.lstat(current).st_mode)
        except OSError:
            linked = False
        if not linked:
            base = current
            continue
        if current in seen:
            known = seen[current]
            if known is None:
                return _lexical(current, rest), False
            base = known
            continue
        seen[current] = None
        target = os.readlink(current)
        base, complete = _join(base, target, seen)
        if not complete:
            return _lexical(base, rest), False
        seen[current] = base
    return base, True


def _lexical(base: str, rest: str) -> str:
    return base.rstrip("/") + "/" + rest if rest else base


def _convert(result: os.stat_result) -> FileStat:
    mode = result.st_mode
    if stat_module.S_ISLNK(mode):
        kind = LINK
    elif stat_module.S_ISREG(mode):
        kind = FILE
    elif stat_module.S_ISDIR(mode):
        kind = DIRECTORY
    else:
        kind = SPECIAL
    return FileStat(kind, result.st_size, mode, result.st_dev)


class LocalFileSystem:
    """Reads and writes local files; the only writer is ``write_atomic``."""

    def cwd(self) -> str:
        return os.getcwd()

    def lstat(self, path: str) -> FileStat | None:
        try:
            return _convert(os.lstat(path))
        except (OSError, ValueError):
            return None

    def stat(self, path: str) -> FileStat | None:
        try:
            return _convert(os.stat(path))
        except (OSError, ValueError):
            return None

    def read_bytes(
        self,
        path: str,
        limit: int,
        *,
        root: str | None = None,
        within: str | None = None,
    ) -> bytes:
        if root is None:
            return _read_open(os.open(path, _READ), limit)
        return _read_open(_open_file(path, root, within, True), limit)

    def read_regular(
        self, path: str, limit: int, *, root: str | None = None
    ) -> bytes:
        if root is None:
            try:
                descriptor = os.open(path, _READ | _NOFOLLOW)
            except OSError as error:
                if error.errno in _LINK_ERRORS:
                    raise LinkRefused(error.errno, "a link", path) from None
                raise
            return _read_open(descriptor, limit)
        return _read_open(_open_file(path, root, None, False), limit)

    def list_dir(self, path: str, *, root: str | None = None) -> list[str]:
        if root is None:
            return sorted(os.listdir(path))
        folder = _open_directory(path, root)
        try:
            return sorted(os.listdir(folder))
        finally:
            os.close(folder)

    def real_path(self, path: str) -> str:
        """The path with every link resolved; never raises.

        The path is walked component by component here, not by
        ``os.path.realpath``: that function raises on CPython 3.12
        when a link cannot be read and answers the unresolved path on
        3.13 and 3.14, where a link to a file outside the repository
        was then taken for a file inside it.

        A component that another process replaces while the path is
        resolved (a link that is no link any more, or that is gone)
        makes the resolution start again: the answer is the state of
        one moment. A path with a link that still cannot be read
        resolves to ``/``, which lies inside no repository, so every
        caller treats it as outside (PK1-P8 verification round 1,
        V1-06). See ``_resolve`` for the components that stay as they
        are named.
        """
        for _ in range(_RESOLVE_ATTEMPTS):
            try:
                return _resolve(path)
            except _Unreadable:
                continue
        return "/"

    def make_dirs(self, path: str, *, root: str | None = None) -> None:
        if root is None:
            os.makedirs(path, exist_ok=True)
            return
        os.close(_open_directory(path, root, create=True))

    def write_atomic(
        self, path: str, data: bytes, *, root: str | None = None
    ) -> None:
        """Write through a descriptor of the destination directory.

        The directory is opened without following a link, the temporary
        file is created exclusively relative to it, and the replace is
        relative to it too, so a link swapped in for the directory or
        the file after the checks is not followed. With ``root``, every
        directory between the root and the file is reached that way, so
        a link swapped in for an ancestor is not followed either.
        """
        directory, name = os.path.split(path)
        temporary = f".{name}.processkit-tmp-{secrets.token_hex(8)}"
        nofollow = getattr(os, "O_NOFOLLOW", 0)
        folder = _open_directory(directory or ".", root)
        try:
            flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | nofollow
            descriptor = os.open(temporary, flags, 0o666, dir_fd=folder)
            try:
                with os.fdopen(descriptor, "wb") as handle:
                    handle.write(data)
                    handle.flush()
                    os.fsync(handle.fileno())
                    try:
                        existing = os.stat(
                            name, dir_fd=folder, follow_symlinks=False
                        )
                    except FileNotFoundError:
                        existing = None
                    if existing is not None:
                        if stat_module.S_ISLNK(existing.st_mode):
                            raise AtomicReplaceError(
                                "the destination is a link"
                            )
                        os.fchmod(
                            handle.fileno(),
                            stat_module.S_IMODE(existing.st_mode),
                        )
                try:
                    os.replace(
                        temporary, name, src_dir_fd=folder, dst_dir_fd=folder
                    )
                except OSError as error:
                    raise AtomicReplaceError(str(error)) from error
            finally:
                try:
                    os.unlink(temporary, dir_fd=folder)
                except FileNotFoundError:
                    pass
        finally:
            os.close(folder)

    def remove_file(self, path: str, *, root: str | None = None) -> None:
        """Unlink a regular file relative to a descriptor of its
        directory; a link, a directory, or a special file is refused."""
        directory, name = os.path.split(path)
        folder = _open_directory(directory or ".", root)
        try:
            found = os.stat(name, dir_fd=folder, follow_symlinks=False)
            if not stat_module.S_ISREG(found.st_mode):
                raise OSError("not a regular file")
            os.unlink(name, dir_fd=folder)
        finally:
            os.close(folder)

    def remove_dir(self, path: str, *, root: str | None = None) -> None:
        """Remove an empty directory; ``rmdir`` follows no link."""
        if root is None:
            os.rmdir(path)
            return
        directory, name = os.path.split(path)
        folder = _open_directory(directory, root)
        try:
            os.rmdir(name, dir_fd=folder)
        finally:
            os.close(folder)


_DIRECTORY = (
    os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0)
)


def _open_directory(
    directory: str, root: str | None, create: bool = False
) -> int:
    """A descriptor of ``directory``, opened without following a link.

    With ``root``, the walk starts at a descriptor of the root and
    opens each component below it relative to the descriptor of its
    parent (PK-STORE-013; PK1-P2 closure, residual risk). A directory
    that is replaced by a link at any moment is therefore either the
    directory that was checked or an error, never the link's target.
    ``create`` makes each missing component.
    """
    if root is None:
        return os.open(directory, _DIRECTORY)
    base = root.rstrip("/") or "/"
    if directory == base:
        parts: list[str] = []
    elif directory.startswith(base.rstrip("/") + "/"):
        parts = directory[len(base.rstrip("/")) + 1 :].split("/")
    else:
        raise OSError(errno.EXDEV, "the path is outside the root", directory)
    if any(part in ("", ".", "..") for part in parts):
        raise OSError(errno.EINVAL, "the path is not normalized", directory)
    current = os.open(base, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
    try:
        for part in parts:
            if create:
                try:
                    os.mkdir(part, dir_fd=current)
                except FileExistsError:
                    pass
            following = os.open(part, _DIRECTORY, dir_fd=current)
            os.close(current)
            current = following
    except BaseException:
        os.close(current)
        raise
    return current


def _read_open(descriptor: int, limit: int) -> bytes:
    """At most ``limit + 1`` bytes of an open regular file; the kind
    is that of the descriptor, never of a path. Closes it."""
    try:
        mode = os.fstat(descriptor).st_mode
        if stat_module.S_ISDIR(mode):
            raise NotRegularFile(errno.EISDIR, "a directory")
        if not stat_module.S_ISREG(mode):
            raise NotRegularFile(errno.EINVAL, "not a regular file")
        chunks = []
        remaining = limit + 1
        while remaining > 0:
            chunk = os.read(descriptor, min(remaining, 1 << 20))
            if not chunk:
                break
            chunks.append(chunk)
            remaining -= len(chunk)
        return b"".join(chunks)
    finally:
        os.close(descriptor)


def _below(path: str, base: str) -> list[str]:
    """Components of an absolute, normalized ``path`` below ``base``."""
    if path == base:
        return []
    prefix = base.rstrip("/") + "/"
    if not path.startswith(prefix):
        raise LinkRefused(errno.EXDEV, "the path is outside the root", path)
    parts = path[len(prefix) :].split("/")
    if any(part in ("", ".", "..") for part in parts):
        raise OSError(errno.EINVAL, "the path is not normalized", path)
    return parts


def _open_file(path: str, root: str, within: str | None, follow: bool) -> int:
    """A descriptor of the regular file ``path`` below ``root``.

    The walk starts at a descriptor of the root and opens each
    component relative to the descriptor of its parent with
    ``O_NOFOLLOW`` (PK-STORE-013; PK1-P8 round 2, V2-01), so a link
    that another process swaps in after a check is never followed by
    the kernel. A link that the walk meets is read with ``readlink``
    relative to its directory; with ``follow`` its target is walked
    the same way, otherwise it is refused. The components walked so
    far are the real location, so the target is resolved against
    them, and the file opened at the end must lie inside ``within``.
    Every link that leaves the root, or the boundary, is
    ``LinkRefused``; the file's kind is taken from its descriptor.
    """
    base = root.rstrip("/") or "/"
    todo = _below(path, base)
    boundary = _below(within, base) if within is not None else []
    if not todo:
        raise NotRegularFile(errno.EISDIR, "the root is no file", path)
    chain = [os.open(base, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))]
    done: list[str] = []
    links = 0
    try:
        while todo:
            name = todo.pop(0)
            if name in ("", "."):
                continue
            if name == "..":
                if not done:
                    raise LinkRefused(
                        errno.EXDEV, "a link leaves the root", path
                    )
                done.pop()
                os.close(chain.pop())
                continue
            last = not todo
            try:
                opened = os.open(
                    name,
                    (_READ | _NOFOLLOW) if last else _DIRECTORY,
                    dir_fd=chain[-1],
                )
            except OSError as error:
                # A link: ELOOP (EMLINK on FreeBSD); for a directory
                # opened with O_DIRECTORY, Linux answers ENOTDIR.
                maybe = _LINK_ERRORS + (() if last else (errno.ENOTDIR,))
                if error.errno not in maybe:
                    raise
                try:
                    target = os.readlink(name, dir_fd=chain[-1])
                except OSError as other:
                    if other.errno not in (errno.EINVAL, errno.ENOENT):
                        raise
                    if error.errno == errno.ENOTDIR:
                        raise error from None  # a file, not a link
                    target = None  # no link any more: open it again
                if not follow and target is not None:
                    raise LinkRefused(errno.ELOOP, "a link", path) from None
                links += 1
                if links > MAX_LINKS:
                    raise LinkRefused(
                        errno.ELOOP, "too many links", path
                    ) from None
                if target is None:
                    todo.insert(0, name)
                    continue
                if target.startswith("/"):
                    normal = os.path.normpath(target)
                    rest = _below(normal, base)
                    while done:
                        done.pop()
                        os.close(chain.pop())
                    todo = rest + todo
                else:
                    todo = target.split("/") + todo
                continue
            chain.append(opened)
            done.append(name)
        if done[: len(boundary)] != boundary:
            raise LinkRefused(errno.EXDEV, "a link leaves its root", path)
        return chain.pop()
    finally:
        for descriptor in chain:
            os.close(descriptor)
