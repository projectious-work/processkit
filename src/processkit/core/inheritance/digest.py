"""The content digest of a commit (PK-INH-038; ``content_digest``)."""

from __future__ import annotations

import hashlib
from collections.abc import Iterable, Iterator

from processkit.core.ports import TreeEntry

PREFIX = "sha256:"


def manifest_line(path: bytes, kind: str, sha256: str) -> bytes:
    """``<path> 0x00 <type> 0x00 <sha256 hex of the blob> 0x0A``."""
    return b"%s\0%s\0%s\n" % (path, kind.encode("ascii"), sha256.encode())


def content_digest(entries: Iterable[TreeEntry]) -> str:
    """SHA-256 over the manifest of every entry, sorted by path bytes.
    Object IDs, modification times, and submodules never enter."""
    hasher = hashlib.sha256()
    for entry in sorted(entries, key=lambda entry: entry.path):
        hasher.update(manifest_line(entry.path, entry.type, entry.sha256))
    return PREFIX + hasher.hexdigest()


class HashedStream:
    """Passes chunks through and hashes them, so every byte of a blob
    is read once. ``sha256`` and ``size`` are final after the last
    chunk."""

    def __init__(self, chunks: Iterable[bytes]) -> None:
        self._chunks = chunks
        self._hasher = hashlib.sha256()
        self.size = 0

    def __iter__(self) -> Iterator[bytes]:
        for chunk in self._chunks:
            self._hasher.update(chunk)
            self.size += len(chunk)
            yield chunk

    def drain(self) -> None:
        for _ in self:
            pass

    @property
    def sha256(self) -> str:
        return self._hasher.hexdigest()


def blob_sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()
