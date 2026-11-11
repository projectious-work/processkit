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
        descriptor = os.open(path, os.O_RDONLY | getattr(os, "O_NONBLOCK", 0))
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
        directory, name = os.path.split(path)
        temporary = os.path.join(
            directory, f".{name}.processkit-tmp-{secrets.token_hex(8)}"
        )
        flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
        descriptor = os.open(temporary, flags, 0o666)
        try:
            try:
                with os.fdopen(descriptor, "wb") as handle:
                    handle.write(data)
                    handle.flush()
                    os.fsync(handle.fileno())
                try:
                    existing = os.lstat(path)
                except FileNotFoundError:
                    existing = None
                if existing is not None:
                    os.chmod(temporary, stat_module.S_IMODE(existing.st_mode))
            except OSError:
                raise
            try:
                os.replace(temporary, path)
            except OSError as error:
                raise AtomicReplaceError(str(error)) from error
        finally:
            try:
                os.unlink(temporary)
            except FileNotFoundError:
                pass
