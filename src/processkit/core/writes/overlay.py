"""A read-only view of the repository with planned files laid over it,
so planned content is validated before anything is written."""

from __future__ import annotations

from collections.abc import Iterable, Mapping

from processkit.core import paths
from processkit.core.ports import DIRECTORY, FILE, FileStat, FileSystem


class OverlayFS:
    """Reads planned bytes first, then the underlying filesystem. A
    hidden path (a file the plan deletes) does not exist."""

    def __init__(
        self,
        base: FileSystem,
        files: Mapping[str, bytes],
        hidden: Iterable[str] = (),
    ) -> None:
        self._base = base
        self._files = dict(files)
        self._hidden = frozenset(hidden) - set(self._files)
        self._dirs: set[str] = set()
        for path in self._files:
            directory = paths.parent(path)
            while directory not in self._dirs and directory != "/":
                self._dirs.add(directory)
                directory = paths.parent(directory)

    def cwd(self) -> str:
        return self._base.cwd()

    def lstat(self, path: str) -> FileStat | None:
        if path in self._files:
            return FileStat(FILE, len(self._files[path]), 0o644, 0)
        if path in self._hidden:
            return None
        found = self._base.lstat(path)
        if found is None and path in self._dirs:
            return FileStat(DIRECTORY, 0, 0o755, 0)
        return found

    def stat(self, path: str) -> FileStat | None:
        if path in self._files or (
            path in self._dirs and self._base.lstat(path) is None
        ):
            return self.lstat(path)
        if path in self._hidden:
            return None
        return self._base.stat(path)

    def read_bytes(
        self,
        path: str,
        limit: int,
        *,
        root: str | None = None,
        within: str | None = None,
    ) -> bytes:
        if path in self._files:
            return self._files[path][: limit + 1]
        if path in self._hidden:
            raise FileNotFoundError(path)
        return self._base.read_bytes(path, limit, root=root, within=within)

    def read_regular(
        self, path: str, limit: int, *, root: str | None = None
    ) -> bytes:
        if path in self._files:
            return self._files[path][: limit + 1]
        if path in self._hidden:
            raise FileNotFoundError(path)
        return self._base.read_regular(path, limit, root=root)

    def list_dir(self, path: str, *, root: str | None = None) -> list[str]:
        names: set[str] = set()
        if self._base.lstat(path) is not None:
            names.update(self._base.list_dir(path, root=root))
        prefix = path.rstrip("/") + "/"
        for item in self._hidden:
            if item.startswith(prefix) and "/" not in item[len(prefix) :]:
                names.discard(item[len(prefix) :])
        for item in (*self._files, *self._dirs):
            if item.startswith(prefix):
                names.add(item[len(prefix) :].split("/")[0])
        return sorted(names)

    def real_path(self, path: str) -> str:
        return self._base.real_path(path)

    def make_dirs(self, path: str, *, root: str | None = None) -> None:
        raise PermissionError("the overlay is read-only")

    def write_atomic(
        self, path: str, data: bytes, *, root: str | None = None
    ) -> None:
        raise PermissionError("the overlay is read-only")

    def remove_file(self, path: str, *, root: str | None = None) -> None:
        raise PermissionError("the overlay is read-only")

    def remove_dir(self, path: str, *, root: str | None = None) -> None:
        raise PermissionError("the overlay is read-only")
