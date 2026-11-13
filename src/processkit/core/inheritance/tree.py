"""A stored upstream tree behind the read methods of ``FileSystem``
(invariant I-28; plan section 4.5; review F-18).

The P2 loader reads an upstream copy through this class exactly as it
reads a working copy. Nothing here touches a filesystem: answers come
from the manifest, content from the blob store, and symbolic links are
resolved lexically inside the tree.
"""

from __future__ import annotations

from processkit.core.inheritance.digest import blob_sha256
from processkit.core.ports import (
    DIRECTORY,
    EXECUTABLE_ENTRY,
    FILE,
    LINK,
    SYMLINK_ENTRY,
    CommitRecord,
    FileStat,
    TreeEntry,
    UpstreamCache,
)

ROOT = "/upstream"
OUTSIDE = "/outside-the-upstream-tree"
MAX_LINKS = 40
MAX_TARGET_BYTES = 4096
# Ceiling of ``limits.file-bytes``; larger blobs are not stored (N-28).
MAX_BLOB_BYTES = 16_777_216


class TreeReader:
    """Read-only view of one commit; ``ROOT`` is its virtual root.

    ``damaged`` becomes true when a blob is missing or does not have
    the SHA-256 the manifest names; the caller then treats the commit
    as not fetched."""

    def __init__(self, record: CommitRecord, cache: UpstreamCache) -> None:
        self._cache = cache
        self._entries: dict[str, TreeEntry] = {}
        self._dirs: dict[str, set[str]] = {"": set()}
        self.damaged = False
        for entry in record.entries:
            try:
                path = entry.path.decode("utf-8")
            except UnicodeDecodeError:
                continue
            parts = path.split("/")
            if "\0" in path or any(p in ("", ".", "..") for p in parts):
                continue
            self._entries[path] = entry
            for depth in range(len(parts)):
                parent = "/".join(parts[:depth])
                self._dirs.setdefault(parent, set()).add(parts[depth])
                if depth:
                    self._dirs.setdefault(parent, set())
        for path in list(self._dirs):
            if path in self._entries:
                # A file and a directory of one name cannot both exist.
                del self._dirs[path]

    # -- helpers -----------------------------------------------------
    @staticmethod
    def _relative(path: str) -> str | None:
        if path == ROOT:
            return ""
        if not path.startswith(ROOT + "/"):
            return None
        return path[len(ROOT) + 1 :]

    def _target(self, entry: TreeEntry) -> str | None:
        if not entry.stored or entry.size > MAX_TARGET_BYTES:
            return None
        try:
            data = self._cache.blob(entry.sha256, MAX_TARGET_BYTES)
        except OSError:
            self.damaged = True
            return None
        if blob_sha256(data) != entry.sha256:
            self.damaged = True
            return None
        try:
            return data.decode("utf-8")
        except UnicodeDecodeError:
            return None

    def _resolve(self, relative: str, follow_last: bool) -> str | None:
        """Resolve links in ``relative`` lexically; None for an escape,
        a broken link, or a chain longer than ``MAX_LINKS``."""
        pending = [part for part in relative.split("/") if part]
        done: list[str] = []
        hops = 0
        while pending:
            part = pending.pop(0)
            if part == ".":
                continue
            if part == "..":
                if not done:
                    return None
                done.pop()
                continue
            current = "/".join([*done, part])
            entry = self._entries.get(current)
            is_last = not pending
            if (
                entry is None
                or entry.type != SYMLINK_ENTRY
                or (is_last and not follow_last)
            ):
                done.append(part)
                continue
            hops += 1
            target = self._target(entry)
            if hops > MAX_LINKS or target is None or target.startswith("/"):
                return None
            pending = [p for p in target.split("/") if p] + pending
        return "/".join(done)

    def _stat(self, relative: str | None) -> FileStat | None:
        if relative is None:
            return None
        entry = self._entries.get(relative)
        if entry is not None:
            if entry.type == SYMLINK_ENTRY:
                return FileStat(LINK, entry.size, 0o777, 1)
            mode = 0o755 if entry.type == EXECUTABLE_ENTRY else 0o644
            return FileStat(FILE, entry.size, mode, 1)
        if relative in self._dirs:
            return FileStat(DIRECTORY, 0, 0o755, 1)
        return None

    # -- the read methods of ``FileSystem`` --------------------------
    def cwd(self) -> str:
        return ROOT

    def lstat(self, path: str) -> FileStat | None:
        relative = self._relative(path)
        if relative is None:
            return None
        return self._stat(self._resolve(relative, False))

    def stat(self, path: str) -> FileStat | None:
        relative = self._relative(path)
        if relative is None:
            return None
        return self._stat(self._resolve(relative, True))

    def real_path(self, path: str) -> str:
        relative = self._relative(path)
        resolved = None if relative is None else self._resolve(relative, True)
        if resolved is None:
            return OUTSIDE
        return f"{ROOT}/{resolved}" if resolved else ROOT

    def list_dir(self, path: str, *, root: str | None = None) -> list[str]:
        # A tree is resolved from its manifest; ``root`` changes nothing.
        relative = self._relative(path)
        resolved = None if relative is None else self._resolve(relative, True)
        if resolved is None or resolved not in self._dirs:
            raise NotADirectoryError(path)
        return sorted(self._dirs[resolved])

    def read_bytes(
        self,
        path: str,
        limit: int,
        *,
        root: str | None = None,
        within: str | None = None,
    ) -> bytes:
        relative = self._relative(path)
        resolved = None if relative is None else self._resolve(relative, True)
        entry = self._entries.get(resolved) if resolved is not None else None
        if entry is None or entry.type == SYMLINK_ENTRY:
            raise FileNotFoundError(path)
        if not entry.stored or entry.size > MAX_BLOB_BYTES:
            # Not kept in the cache: report it as over any limit.
            return b"\0" * (limit + 1)
        try:
            data = self._cache.blob(entry.sha256, limit)
        except OSError:
            self.damaged = True
            raise
        if len(data) <= limit and blob_sha256(data) != entry.sha256:
            self.damaged = True
            raise OSError("the stored blob does not match its digest")
        return data

    def make_dirs(self, path: str, *, root: str | None = None) -> None:
        raise PermissionError("an upstream tree is read-only")

    def write_atomic(
        self, path: str, data: bytes, *, root: str | None = None
    ) -> None:
        raise PermissionError("an upstream tree is read-only")

    def remove_file(self, path: str, *, root: str | None = None) -> None:
        raise PermissionError("an upstream tree is read-only")

    def remove_dir(self, path: str, *, root: str | None = None) -> None:
        raise PermissionError("an upstream tree is read-only")
