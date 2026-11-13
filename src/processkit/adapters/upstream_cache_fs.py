"""The local cache of fetched upstream commits (PK-STORE-003,
PK-SEC-021; plan section 4.5, ADR 0003).

Everything lives under ``<root>/.processkit/upstreams/v1/``. A commit
is a manifest (JSON Lines) plus files named by their SHA-256. No
upstream path, link target, or file name ever becomes a filesystem
path: blobs are named by digest, sources by the digest of the source
string, commits by their validated hexadecimal ID.

Reads go through the ``FileSystem`` port they are given, so a serving
snapshot stamps every cache file it used. Writes exist only for
``processkit fetch``; they use the local filesystem through directory
descriptors opened without following a link, so nothing is ever written
through a link, and every file appears by an atomic replace.
"""

from __future__ import annotations

import contextlib
import fcntl
import hashlib
import json
import os
import re
import secrets
import shutil
import stat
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
# A private directory of ``tmp`` is locked by the run that made it.
# One that is older than this and whose lock is free belongs to a run
# that ended without removing it (PK1-P8 verification round 1, V1-07).
GRACE_SECONDS = 60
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


_DIR_FLAGS = (
    os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0)
)
_FILE_FLAGS = (
    os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0)
)


def _walk(root: str, relative: str, create: bool) -> int:
    current = os.open(root, _DIR_FLAGS)
    try:
        for part in relative.split("/"):
            try:
                following = os.open(part, _DIR_FLAGS, dir_fd=current)
            except FileNotFoundError:
                if not create:
                    raise
                with contextlib.suppress(FileExistsError):
                    os.mkdir(part, dir_fd=current)
                following = os.open(part, _DIR_FLAGS, dir_fd=current)
            os.close(current)
            current = following
    except BaseException:
        os.close(current)
        raise
    return current


def _descend(root: str, relative: str) -> int:
    """Open (and create) the directory ``relative`` below ``root``
    component by component without following a link, and return its
    descriptor. Every cache write is relative to such a descriptor, so
    a link placed anywhere in the cache is never written through."""
    try:
        return _walk(root, relative, create=True)
    except OSError as error:
        raise PermissionError(
            "a cache directory is a link or cannot be opened"
        ) from error


def lock_private(folder: int) -> None:
    """Mark an open private directory of ``tmp`` as in use until its
    descriptor is closed; where the file system has no such lock, the
    directory is cleaned by its age only."""
    with contextlib.suppress(OSError):
        fcntl.flock(folder, fcntl.LOCK_EX | fcntl.LOCK_NB)


def _abandoned(folder: int, name: str) -> int | None:
    """The locked descriptor of a private directory whose run is
    gone; None while a run holds it or when that cannot be told."""
    try:
        found = os.open(name, _DIR_FLAGS, dir_fd=folder)
    except OSError:
        return None
    try:
        fcntl.flock(found, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        os.close(found)
        return None
    return found


def _write(folder: int, name: str, chunks: Iterable[bytes]) -> None:
    """Create ``name`` exclusively in ``folder`` and write it."""
    descriptor = os.open(name, _FILE_FLAGS, 0o666, dir_fd=folder)
    with os.fdopen(descriptor, "wb") as handle:
        for chunk in chunks:
            handle.write(chunk)
        handle.flush()
        os.fsync(handle.fileno())


def _publish(root: str, relative: str, data: bytes) -> None:
    """Write a cache file atomically: exclusive temporary file in the
    destination directory, then a replace relative to that directory."""
    directory, _, name = relative.rpartition("/")
    folder = _descend(root, directory)
    temporary = f".{name}.tmp-{secrets.token_hex(8)}"
    try:
        _write(folder, temporary, [data])
        os.replace(temporary, name, src_dir_fd=folder, dst_dir_fd=folder)
    finally:
        with contextlib.suppress(FileNotFoundError):
            os.unlink(temporary, dir_fd=folder)
        os.close(folder)


class _Staged:
    """Blobs of one commit in a private directory until sealed."""

    def __init__(self, root: str, source: str, commit: str) -> None:
        self._root = root
        self._source = source
        self._commit = commit
        self._name = "stage-" + secrets.token_hex(8)
        self._tmp = _descend(root, f"{LAYOUT}/tmp")
        try:
            os.mkdir(self._name, dir_fd=self._tmp)
            self._folder = os.open(self._name, _DIR_FLAGS, dir_fd=self._tmp)
        except OSError:
            os.close(self._tmp)
            raise
        lock_private(self._folder)
        self._count = 0
        self._open = True

    def add(self, chunks: Iterable[bytes]) -> int:
        number = self._count
        self._count += 1
        _write(self._folder, str(number), chunks)
        return number

    def seal(self, record: CommitRecord, blobs: Mapping[int, str]) -> None:
        try:
            for number, sha256 in sorted(blobs.items()):
                directory, _, name = blob_path(sha256).rpartition("/")
                target = _descend(self._root, directory)
                try:
                    # Always replace: a stored file of that name may be
                    # damaged, and the staged one was just hashed. A
                    # link in its place is replaced, never followed.
                    os.replace(
                        str(number),
                        name,
                        src_dir_fd=self._folder,
                        dst_dir_fd=target,
                    )
                finally:
                    os.close(target)
            _publish(
                self._root,
                manifest_path(self._source, self._commit),
                manifest_bytes(record),
            )
        finally:
            self.discard()

    def discard(self) -> None:
        if not self._open:
            return
        self._open = False
        os.close(self._folder)
        try:
            shutil.rmtree(self._name, dir_fd=self._tmp, ignore_errors=True)
        finally:
            os.close(self._tmp)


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
            data = self._fs.read_bytes(path, limit, root=self._root)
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
        return self._fs.read_bytes(
            self._absolute(blob_path(sha256)), limit, root=self._root
        )

    def paths(self, source: str, commit: str | None = None) -> list[str]:
        found = [refs_path(source)]
        if commit is not None:
            found.append(manifest_path(source, commit))
        return found

    # -- write side: ``processkit fetch`` only -----------------------
    def _check(self) -> None:
        if not self._writable:
            raise PermissionError("the upstream cache is read-only here")

    def clean(self) -> None:
        """Remove what earlier runs left in ``tmp``: everything older
        than ``STALE_SECONDS``, and after ``GRACE_SECONDS`` a private
        directory whose run no longer holds its lock. Entries are
        removed relative to the opened ``tmp``; no link is followed."""
        self._check()
        try:
            folder = _walk(self._root, f"{LAYOUT}/tmp", create=False)
        except FileNotFoundError:
            return  # nothing to clean, and nothing is created
        except OSError as error:
            raise PermissionError(
                "a cache directory is a link or cannot be opened"
            ) from error
        try:
            for name in os.listdir(folder):
                try:
                    found = os.stat(name, dir_fd=folder, follow_symlinks=False)
                except OSError:
                    continue
                age = time.time() - found.st_mtime
                if not stat.S_ISDIR(found.st_mode):
                    if age > STALE_SECONDS:
                        with contextlib.suppress(OSError):
                            os.unlink(name, dir_fd=folder)
                    continue
                if age <= GRACE_SECONDS:
                    continue
                held = _abandoned(folder, name)
                if held is None and age <= STALE_SECONDS:
                    continue
                try:
                    shutil.rmtree(name, dir_fd=folder, ignore_errors=True)
                finally:
                    if held is not None:
                        os.close(held)
        finally:
            os.close(folder)

    def stage(self, source: str, commit: str) -> _Staged:
        self._check()
        if not is_commit_id(commit):
            raise ValueError("not a commit ID")
        return _Staged(self._root, source, commit)

    def put_resolution(self, source: str, ref: str, commit: str) -> None:
        self._check()
        if not is_commit_id(commit):
            raise ValueError("not a commit ID")
        known = self._resolutions(source)
        known[ref] = commit
        _publish(
            self._root, refs_path(source), _line(dict(sorted(known.items())))
        )

    def drop(self, source: str, commit: str) -> None:
        self._check()
        directory, _, name = manifest_path(source, commit).rpartition("/")
        folder = _descend(self._root, directory)
        try:
            with contextlib.suppress(FileNotFoundError):
                os.unlink(name, dir_fd=folder)
        finally:
            os.close(folder)


class LocalUpstreams:
    """The ``Upstreams`` port: opens the read-only cache of a root."""

    def cache(self, fs: FileSystem, root: str) -> FsUpstreamCache:
        return FsUpstreamCache(fs, root)
