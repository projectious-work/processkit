"""Local filesystem adapter (PK-STORE-020, -058, -059)."""

from __future__ import annotations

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
        return os.path.realpath(path)

    def make_dirs(self, path: str) -> None:
        os.makedirs(path, exist_ok=True)

    def write_atomic(self, path: str, data: bytes) -> None:
        """Write through a descriptor of the destination directory.

        The directory is opened without following a link, the temporary
        file is created exclusively relative to it, and the replace is
        relative to it too, so a link swapped in for the directory or
        the file after the checks is not followed.
        """
        directory, name = os.path.split(path)
        temporary = f".{name}.processkit-tmp-{secrets.token_hex(8)}"
        nofollow = getattr(os, "O_NOFOLLOW", 0)
        folder = os.open(
            directory or ".",
            os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | nofollow,
        )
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

    def remove_file(self, path: str) -> None:
        """Unlink a regular file relative to a descriptor of its
        directory; a link, a directory, or a special file is refused."""
        directory, name = os.path.split(path)
        folder = os.open(
            directory or ".",
            os.O_RDONLY
            | getattr(os, "O_DIRECTORY", 0)
            | getattr(os, "O_NOFOLLOW", 0),
        )
        try:
            found = os.stat(name, dir_fd=folder, follow_symlinks=False)
            if not stat_module.S_ISREG(found.st_mode):
                raise OSError("not a regular file")
            os.unlink(name, dir_fd=folder)
        finally:
            os.close(folder)

    def remove_dir(self, path: str) -> None:
        """Remove an empty directory; ``rmdir`` follows no link."""
        os.rmdir(path)
