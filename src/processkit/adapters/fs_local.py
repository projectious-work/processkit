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
)

_RESOLVE_ATTEMPTS = 8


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

    def read_bytes(self, path: str, limit: int) -> bytes:
        return self._read(path, limit, 0)

    def read_regular(self, path: str, limit: int) -> bytes:
        return self._read(path, limit, getattr(os, "O_NOFOLLOW", 0))

    def _read(self, path: str, limit: int, extra: int) -> bytes:
        flags = os.O_RDONLY | getattr(os, "O_NONBLOCK", 0) | extra
        descriptor = os.open(path, flags)
        try:
            if not stat_module.S_ISREG(os.fstat(descriptor).st_mode):
                raise OSError("not a regular file")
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

    def list_dir(self, path: str) -> list[str]:
        return sorted(os.listdir(path))

    def real_path(self, path: str) -> str:
        """The path with every link resolved; never raises.

        A component that another process replaces while the path is
        resolved makes the resolution fail (a link that is no link any
        more, or that is gone). It is then resolved again: the answer
        is the state of one moment. A path that keeps changing
        resolves to ``/``, which lies inside no repository, so every
        caller treats it as outside (PK1-P8 verification round 1,
        V1-06).
        """
        for _ in range(_RESOLVE_ATTEMPTS):
            try:
                return os.path.realpath(path)
            except (OSError, ValueError):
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
