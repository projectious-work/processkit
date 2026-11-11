"""The local cache of fetched upstream commits (PK-STORE-003,
PK-SEC-021; plan section 4.5, ADR 0003).

Everything lives under ``<root>/.processkit/upstreams/v1/``. A commit
is a manifest (JSON Lines) plus files named by their SHA-256. No
upstream path, link target, or file name ever becomes a filesystem
path: blobs are named by digest, sources by the digest of the source
string, commits by their validated hexadecimal ID.

Reads go through the ``FileSystem`` port they are given, so a serving
snapshot stamps every cache file it used. Writes use the local
filesystem directly and exist only for ``processkit fetch``.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import secrets
import shutil
import time
from collections.abc import Iterable, Mapping
from typing import Any

from processkit.core.kernel.sources import is_commit_id
from processkit.core.ports import (
    DIRECTORY,
    EXECUTABLE_ENTRY,
    FILE_ENTRY,
    SYMLINK_ENTRY,
    CommitRecord,
    FileSystem,
    TreeEntry,
)

LAYOUT = ".processkit/upstreams/v1"
# Release constants (baseline N-22, N-34); listed in
# docs/reference/inheritance.md.
MAX_ENTRIES = 200_000
MAX_LINE_BYTES = 16_384
MAX_MANIFEST_BYTES = 256 << 20
MAX_REFS_BYTES = 1 << 20
MAX_REFS = 4096
STALE_SECONDS = 3600
_TYPES = (FILE_ENTRY, EXECUTABLE_ENTRY, SYMLINK_ENTRY)
_SHA256 = re.compile(r"[0-9a-f]{64}\Z")
_DIGEST = re.compile(r"sha256:[0-9a-f]{64}\Z")
_FORMATS = ("sha1", "sha256")


def source_key(source: str) -> str:
    """Directory name of a source: the SHA-256 of the source string."""
    return hashlib.sha256(source.encode("utf-8", "surrogatepass")).hexdigest()


def blob_path(sha256: str) -> str:
    if not _SHA256.match(sha256):
        raise ValueError("not a SHA-256 name")
    return f"{LAYOUT}/blobs/{sha256[:2]}/{sha256[2:]}"


def manifest_path(source: str, commit: str) -> str:
    if not is_commit_id(commit):
        raise ValueError("not a commit ID")
    return f"{LAYOUT}/sources/{source_key(source)}/commits/{commit}.jsonl"


def refs_path(source: str) -> str:
    return f"{LAYOUT}/sources/{source_key(source)}/refs.json"


def _line(value: Mapping[str, Any]) -> bytes:
    text = json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    )
    return text.encode("utf-8") + b"\n"


def manifest_bytes(record: CommitRecord) -> bytes:
    """One header line, then one line per entry in path-byte order."""
    lines = [
        _line(
            {
                "commit": record.commit,
                "objectFormat": record.object_format,
                "digest": record.digest,
                "entries": len(record.entries),
            }
        )
    ]
    for entry in sorted(record.entries, key=lambda entry: entry.path):
        row: dict[str, Any] = {
            "type": entry.type,
            "sha256": entry.sha256,
            "size": entry.size,
            "stored": entry.stored,
        }
        try:
            row["path"] = entry.path.decode("utf-8")
        except UnicodeDecodeError:
            row["pathHex"] = entry.path.hex()
        lines.append(_line(row))
    return b"".join(lines)


def parse_manifest(data: bytes, commit: str) -> CommitRecord | None:
    """Read a manifest; None when it is damaged or over a bound. Every
    parsed unit is one bounded line (review F-04)."""
    if len(data) > MAX_MANIFEST_BYTES or not data.endswith(b"\n"):
        return None
    lines = data[:-1].split(b"\n")
    if len(lines) - 1 > MAX_ENTRIES:
        return None
    try:
        if any(len(line) > MAX_LINE_BYTES for line in lines):
            return None
        head = json.loads(lines[0])
        if (
            not isinstance(head, dict)
            or head.get("commit") != commit
            or head.get("objectFormat") not in _FORMATS
            or not isinstance(head.get("digest"), str)
            or not _DIGEST.match(head["digest"])
            or head.get("entries") != len(lines) - 1
        ):
            return None
        entries = [_entry(json.loads(line)) for line in lines[1:]]
    except (ValueError, TypeError, KeyError, RecursionError):
        return None
    return CommitRecord(
        commit, head["objectFormat"], head["digest"], tuple(entries)
    )


def _entry(row: Any) -> TreeEntry:
    if not isinstance(row, dict):
        raise ValueError
    if "pathHex" in row:
        path = bytes.fromhex(row["pathHex"])
    else:
        path = row["path"].encode("utf-8")
    size, stored = row["size"], row["stored"]
    if (
        not path
        or row["type"] not in _TYPES
        or not _SHA256.match(row["sha256"])
        or type(size) is not int
        or size < 0
        or type(stored) is not bool
    ):
        raise ValueError
    return TreeEntry(path, row["type"], row["sha256"], size, stored)


class _Staged:
    """Blobs of one commit in a private directory until sealed."""

    def __init__(self, base: str, source: str, commit: str) -> None:
        self._base = base
        self._source = source
        self._commit = commit
        self._directory = os.path.join(
            base, "tmp", "stage-" + secrets.token_hex(8)
        )
        os.makedirs(self._directory)
        self._count = 0

    def add(self, chunks: Iterable[bytes]) -> int:
        number = self._count
        self._count += 1
        flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
        path = os.path.join(self._directory, str(number))
        with os.fdopen(os.open(path, flags, 0o666), "wb") as handle:
            for chunk in chunks:
                handle.write(chunk)
        return number

    def seal(self, record: CommitRecord, blobs: Mapping[int, str]) -> None:
        root = os.path.dirname(os.path.dirname(os.path.dirname(self._base)))
        for number, sha256 in sorted(blobs.items()):
            staged = os.path.join(self._directory, str(number))
            target = os.path.join(root, blob_path(sha256))
            if os.path.lexists(target):
                os.unlink(staged)
                continue
            os.makedirs(os.path.dirname(target), exist_ok=True)
            os.replace(staged, target)
        manifest = os.path.join(root, manifest_path(self._source, self._commit))
        os.makedirs(os.path.dirname(manifest), exist_ok=True)
        staged = os.path.join(self._directory, "manifest")
        with open(staged, "xb") as handle:
            handle.write(manifest_bytes(record))
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(staged, manifest)
        self.discard()

    def discard(self) -> None:
        shutil.rmtree(self._directory, ignore_errors=True)


class FsUpstreamCache:
    """``UpstreamCache`` over one repository root. Without ``writable``
    every write method raises (invariant I-32)."""

    def __init__(
        self, fs: FileSystem, root: str, writable: bool = False
    ) -> None:
        self._fs = fs
        self._root = root.rstrip("/")
        self._writable = writable

    # -- read side ---------------------------------------------------
    def _absolute(self, relative: str) -> str:
        return f"{self._root}/{relative}"

    def _contained(self) -> bool:
        """The cache directories are real directories, never links."""
        current = self._root
        for part in LAYOUT.split("/"):
            current = f"{current}/{part}"
            found = self._fs.lstat(current)
            if found is None:
                return True
            if found.kind != DIRECTORY:
                return False
        return True

    def _read(self, relative: str, limit: int) -> bytes | None:
        if not self._contained():
            return None
        path = self._absolute(relative)
        if self._fs.lstat(path) is None:
            return None
        try:
            data = self._fs.read_bytes(path, limit)
        except OSError:
            return None
        return data if len(data) <= limit else None

    def _resolutions(self, source: str) -> dict[str, str]:
        data = self._read(refs_path(source), MAX_REFS_BYTES)
        if data is None:
            return {}
        try:
            value = json.loads(data)
        except (ValueError, RecursionError):
            return {}
        if not isinstance(value, dict) or len(value) > MAX_REFS:
            return {}
        return {
            ref: commit
            for ref, commit in value.items()
            if isinstance(ref, str) and is_commit_id(commit)
        }

    def resolution(self, source: str, ref: str) -> str | None:
        return self._resolutions(source).get(ref)

    def record(self, source: str, commit: str) -> CommitRecord | None:
        if not is_commit_id(commit):
            return None
        data = self._read(manifest_path(source, commit), MAX_MANIFEST_BYTES)
        return None if data is None else parse_manifest(data, commit)

    def blob(self, sha256: str, limit: int) -> bytes:
        if not self._contained():
            raise FileNotFoundError(sha256)
        return self._fs.read_bytes(self._absolute(blob_path(sha256)), limit)

    def paths(self, source: str, commit: str | None = None) -> list[str]:
        found = [refs_path(source)]
        if commit is not None:
            found.append(manifest_path(source, commit))
        return found

    # -- write side: ``processkit fetch`` only -----------------------
    def _base(self) -> str:
        if not self._writable:
            raise PermissionError("the upstream cache is read-only here")
        current = self._root
        for part in LAYOUT.split("/"):
            current = os.path.join(current, part)
            if os.path.islink(current):
                raise PermissionError("the cache directory is a link")
        os.makedirs(current, exist_ok=True)
        return current

    def clean(self) -> None:
        directory = os.path.join(self._base(), "tmp")
        try:
            names = os.listdir(directory)
        except OSError:
            return
        for name in names:
            path = os.path.join(directory, name)
            try:
                age = time.time() - os.lstat(path).st_mtime
            except OSError:
                continue
            if age > STALE_SECONDS:
                shutil.rmtree(path, ignore_errors=True)

    def stage(self, source: str, commit: str) -> _Staged:
        if not is_commit_id(commit):
            raise ValueError("not a commit ID")
        return _Staged(self._base(), source, commit)

    def put_resolution(self, source: str, ref: str, commit: str) -> None:
        if not is_commit_id(commit):
            raise ValueError("not a commit ID")
        base = self._base()
        known = self._resolutions(source)
        known[ref] = commit
        target = os.path.join(self._root, refs_path(source))
        os.makedirs(os.path.dirname(target), exist_ok=True)
        os.makedirs(os.path.join(base, "tmp"), exist_ok=True)
        staged = os.path.join(base, "tmp", "refs-" + secrets.token_hex(8))
        with open(staged, "xb") as handle:
            handle.write(_line(dict(sorted(known.items()))))
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(staged, target)

    def drop(self, source: str, commit: str) -> None:
        self._base()
        try:
            os.unlink(os.path.join(self._root, manifest_path(source, commit)))
        except FileNotFoundError:
            pass


class LocalUpstreams:
    """The ``Upstreams`` port: opens the read-only cache of a root."""

    def cache(self, fs: FileSystem, root: str) -> FsUpstreamCache:
        return FsUpstreamCache(fs, root)
