"""Fakes for inheritance: an in-memory upstream cache, a scripted
fetcher, and a builder for chains of governing repositories (the
common fixture of ``inheritance@v1`` ``journeys.md``) without Git."""

from __future__ import annotations

import contextlib
import hashlib
from collections.abc import Iterable, Mapping, Sequence
from typing import Any

from fakes import MemoryFS
from fakes import repos as documents
from processkit.adapters import upstream_cache_fs as layout
from processkit.adapters.upstream_cache_fs import FsUpstreamCache
from processkit.core.inheritance.digest import content_digest
from processkit.core.inheritance.lockfile import Lock, LockEntry, serialize
from processkit.core.ports import (
    MISSING,
    CommitRecord,
    FetchFailure,
    TreeEntry,
)

Files = Mapping[str, Any]


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def blobs_of(files: Files) -> dict[bytes, tuple[str, bytes]]:
    """Normalize ``path -> bytes | str | (type, bytes)``."""
    out: dict[bytes, tuple[str, bytes]] = {}
    for path, value in files.items():
        kind = "file"
        if isinstance(value, tuple):
            kind, value = value
        if isinstance(value, str):
            value = value.encode("utf-8")
        key = path if isinstance(path, bytes) else path.encode("utf-8")
        out[key] = (kind, value)
    return out


def record_of(commit: str, files: Files) -> CommitRecord:
    """The record a correct fetch computes for a tree."""
    entries = tuple(
        TreeEntry(path, kind, _sha(data), len(data))
        for path, (kind, data) in sorted(blobs_of(files).items())
    )
    fmt = "sha256" if len(commit) == 64 else "sha1"
    return CommitRecord(commit, fmt, content_digest(entries), entries)


def commit_id(text: str) -> str:
    """A deterministic 40-digit commit ID for a label."""
    return hashlib.sha1(text.encode()).hexdigest()  # noqa: S324


class _MemoryStaged:
    def __init__(self, cache: MemoryCache, source: str, commit: str) -> None:
        self._cache = cache
        self._source = source
        self._commit = commit
        self.blobs: list[bytes] = []
        cache.staged.append(self)
        self.open = True

    def add(self, chunks: Iterable[bytes]) -> int:
        self._cache.writes.append(("add", self._commit))
        self.blobs.append(b"".join(chunks))
        return len(self.blobs) - 1

    def seal(self, record: CommitRecord, blobs: Mapping[int, str]) -> None:
        cache = self._cache
        cache.writes.append(("seal", self._commit))
        for number, sha256 in blobs.items():
            cache.store.put(
                f"{cache.root}/{layout.blob_path(sha256)}", self.blobs[number]
            )
        cache.store.put(
            f"{cache.root}/{layout.manifest_path(self._source, self._commit)}",
            layout.manifest_bytes(record),
        )
        self.open = False

    def discard(self) -> None:
        self._cache.writes.append(("discard", self._commit))
        self.blobs.clear()
        self.open = False


class MemoryCache(FsUpstreamCache):
    """The real read side over a ``MemoryFS``; the write side stores
    into the same ``MemoryFS`` and records every call."""

    def __init__(
        self,
        store: MemoryFS,
        root: str = "/repo",
        *,
        fs: Any = None,
        writable: bool = True,
    ) -> None:
        super().__init__(fs or store, root)
        self.store = store
        self.root = root
        self.can_write = writable
        self.writes: list[tuple[str, str]] = []
        self.staged: list[_MemoryStaged] = []

    def _check(self) -> None:
        if not self.can_write:
            raise PermissionError("the upstream cache is read-only here")

    def clean(self) -> None:
        self._check()
        self.writes.append(("clean", ""))

    def stage(self, source: str, commit: str) -> _MemoryStaged:
        self._check()
        return _MemoryStaged(self, source, commit)

    def put_resolution(self, source: str, ref: str, commit: str) -> None:
        self._check()
        self.writes.append(("resolution", f"{ref}={commit}"))
        known = self._resolutions(source)
        known[ref] = commit
        self.store.put(
            f"{self.root}/{layout.refs_path(source)}",
            layout._line(dict(sorted(known.items()))),
        )

    def drop(self, source: str, commit: str) -> None:
        self._check()
        self.writes.append(("drop", commit))
        self.store.remove(f"{self.root}/{layout.manifest_path(source, commit)}")

    # -- arranging ---------------------------------------------------
    def put(
        self, source: str, commit: str, files: Files, ref: str | None = None
    ) -> CommitRecord:
        """Store a commit as a correct fetch would."""
        record = record_of(commit, files)
        for _path, (_kind, data) in blobs_of(files).items():
            self.store.put(f"{self.root}/{layout.blob_path(_sha(data))}", data)
        self.store.put(
            f"{self.root}/{layout.manifest_path(source, commit)}",
            layout.manifest_bytes(record),
        )
        if ref is not None:
            known = self._resolutions(source)
            known[ref] = commit
            self.store.put(
                f"{self.root}/{layout.refs_path(source)}",
                layout._line(dict(sorted(known.items()))),
            )
        return record

    def forget(self, source: str, commit: str) -> None:
        self.store.remove(f"{self.root}/{layout.manifest_path(source, commit)}")

    def wipe(self) -> None:
        """Delete ``.processkit/`` (PK-STORE-003)."""
        prefix = f"{self.root}/.processkit/"
        for path in [p for p in self.store.files if p.startswith(prefix)]:
            del self.store.files[path]
        self.store.dirs = {
            d for d in self.store.dirs if not (d + "/").startswith(prefix)
        }


class MemoryUpstreams:
    """The ``Upstreams`` port over a ``MemoryFS``: read-only caches."""

    def __init__(self, store: MemoryFS) -> None:
        self.store = store

    def cache(self, fs: Any, root: str) -> MemoryCache:
        return MemoryCache(self.store, root, fs=fs, writable=False)


class FakeFetcher:
    """A scripted ``UpstreamFetcher``: sources hold refs and trees."""

    def __init__(self) -> None:
        self.refs: dict[str, dict[str, str]] = {}
        self.trees: dict[tuple[str, str], Files] = {}
        self.unreachable: set[str] = set()
        self.probe_failure: FetchFailure | None = None
        self.calls: list[tuple[str, ...]] = []
        self.refuse = False
        self.after_export: Any = None

    def add(self, source: str, commit: str, files: Files, *refs: str) -> None:
        self.trees[(source, commit)] = files
        for name in refs:
            self.refs.setdefault(source, {})[name] = commit

    def _reach(self, source: str) -> None:
        if self.refuse:
            raise AssertionError("the fetcher must not be called")
        if source in self.unreachable:
            raise FetchFailure("unreachable", "fetch")

    def probe(self) -> None:
        if self.refuse:
            raise AssertionError("the fetcher must not be called")
        self.calls.append(("probe",))
        if self.probe_failure is not None:
            raise self.probe_failure

    def list_refs(self, source: str, names: Sequence[str]) -> dict[str, str]:
        self._reach(source)
        self.calls.append(("list", source, *names))
        known = self.refs.get(source, {})
        accepted = set(names) | {name + "^{}" for name in names}
        return {n: c for n, c in known.items() if n in accepted}

    @contextlib.contextmanager
    def export(self, source: str, commit: str):
        self._reach(source)
        self.calls.append(("export", source, commit))
        files = self.trees.get((source, commit))
        if files is None:
            raise FetchFailure(MISSING, "commit")
        blobs = blobs_of(files)
        yield (
            (
                path,
                kind,
                len(data),
                [data[i : i + 5] for i in range(0, len(data), 5)],
            )
            for path, (kind, data) in blobs.items()
        )
        if self.after_export:
            self.after_export(source, commit)


# -- repository chains ---------------------------------------------------

TOML_HEAD = 'schema-version = 1\n\n[content]\ndirectory = "context"\n'


def toml(
    upstreams: Sequence[tuple[str, str, str]] = (),
    winners: Sequence[tuple[str, str]] = (),
    restricted: Sequence[str] = (),
    profiles: Sequence[str] = (),
    extra: str = "",
) -> str:
    """A ``processkit.toml``; upstreams are (name, source, ref)."""
    text = ""
    if profiles:
        names = ", ".join(f'"{name}"' for name in profiles)
        text += f"profiles = [{names}]\n"
    text = TOML_HEAD.replace(
        "\n\n[content]", f"\n{text}\n[content]" if text else "\n\n[content]"
    )
    for name, source, ref in upstreams:
        text += (
            f'\n[[upstream]]\nname = "{name}"\nsource = "{source}"\n'
            f'ref = "{ref}"\n'
        )
    for item, upstream in winners:
        text += f'\n[[winner]]\nitem = "{item}"\nupstream = "{upstream}"\n'
    if restricted:
        names = ", ".join(f'"{name}"' for name in restricted)
        text += f"\n[downstream]\nrestricted = [{names}]\n"
    return text + extra


def standard(name: str, version: str = "1.0.0", **spec: Any) -> dict:
    """A valid Standard with the given rules and version."""
    doc = documents.standard(name, version=version, **spec)
    return doc


def rule(identifier: str, level: str = "MUST", **more: Any) -> dict:
    return {
        "id": identifier,
        "level": level,
        "text": f"Rule {identifier}.",
        **more,
    }


def override(
    name: str,
    upstream: str,
    version: str,
    effect: str = "amend",
    reason: str = "local need",
    **more: Any,
) -> dict:
    """A local Standard whose spec is an amending override."""
    return {
        "apiVersion": documents.API,
        "kind": "Standard",
        "metadata": {"name": name},
        "spec": {
            "overrides": {
                "upstream": upstream,
                "name": name,
                "version": version,
                "reason": reason,
                "effect": effect,
                **more,
            }
        },
    }


def item_path(doc: Mapping[str, Any]) -> str:
    kind = doc["kind"]
    info = documents.services().kinds.get(kind)
    return f"context/{info.location}/{doc['metadata']['name']}.json"


class Repo:
    """One governing or project repository as files in memory."""

    def __init__(self, name: str, source: str | None = None) -> None:
        self.name = name
        self.source = source or f"/srv/git/{name}"
        self.files: dict[str, Any] = {"processkit.toml": toml()}
        self.serial = 0
        self.commits: dict[str, dict[str, Any]] = {}
        self.refs: dict[str, str] = {}

    def add(self, *docs: Mapping[str, Any]) -> Repo:
        for doc in docs:
            self.files[item_path(doc)] = documents.dumps(doc)
        return self

    def remove(self, doc_or_path: Any) -> Repo:
        path = (
            doc_or_path
            if isinstance(doc_or_path, str)
            else item_path(doc_or_path)
        )
        self.files.pop(path, None)
        return self

    def configure(self, **settings: Any) -> Repo:
        self.files["processkit.toml"] = toml(**settings)
        return self

    def lock(self, *entries: LockEntry) -> Repo:
        self.files["processkit.lock"] = serialize(Lock.of(entries))
        return self

    def commit(self, *refs: str) -> str:
        """Snapshot the files as a new commit and move ``refs`` to it
        (``refs/heads/main`` when none is given)."""
        self.serial += 1
        commit = commit_id(f"{self.name}:{self.serial}")
        self.commits[commit] = dict(self.files)
        for name in refs or ("refs/heads/main",):
            self.refs[name] = commit
        return commit

    def entry(
        self, name: str, ref: str, commit: str | None = None
    ) -> LockEntry:
        """The lock entry a downstream writes for this repository."""
        commit = commit or self.resolve(ref)
        record = record_of(commit, self.commits[commit])
        return LockEntry(name, self.source, ref, commit, record.digest)

    def resolve(self, ref: str) -> str:
        for name in (ref, f"refs/tags/{ref}", f"refs/heads/{ref}"):
            if name in self.refs:
                return self.refs[name]
        return ref

    def locked(self, name: str, ref: str, *below: LockEntry) -> list[LockEntry]:
        """This repository's entry plus its own lock's entries, keyed
        as a downstream lock keys them."""
        commit = self.resolve(ref)
        own = self.commits[commit].get("processkit.lock")
        entries = [self.entry(name, ref, commit)]
        if own is not None:
            from fakes.context import LIMITS
            from processkit.core.inheritance.lockfile import parse

            data = own if isinstance(own, bytes) else own.encode()
            for inner in parse(
                data, LIMITS, documents.services().schemas
            ).entries:
                entries.append(inner.renamed(f"{name}/{inner.name}"))
        return entries

    def publish(self, fetcher: FakeFetcher) -> None:
        """Make every commit and ref available at the fake source."""
        for commit, files in self.commits.items():
            fetcher.add(self.source, commit, files)
        fetcher.refs[self.source] = dict(self.refs)

    def store(self, cache: MemoryCache) -> None:
        """Put every commit and the current resolutions in the cache."""
        for commit, files in self.commits.items():
            cache.put(self.source, commit, files)


def company() -> Repo:
    """``company`` of the common fixture, tagged ``v1.0.0``."""
    repo = Repo("company")
    repo.add(
        standard(
            "secure-coding",
            "1.0.0",
            rules=[rule("SEC-001"), rule("SEC-002", final=True)],
        ),
        standard("code-review", "1.0.0", rules=[rule("REV-001")]),
    )
    repo.commit("refs/tags/v1.0.0", "refs/heads/main")
    return repo


def platform(upstream: Repo) -> Repo:
    """``platform`` of the common fixture: declares ``company`` at
    ``v1.0.0``, locked and committed, on branch ``main``."""
    repo = Repo("platform")
    repo.configure(upstreams=[("company", upstream.source, "v1.0.0")])
    repo.lock(upstream.entry("company", "v1.0.0"))
    repo.add(
        standard(
            "api-design",
            "2.0.0",
            rules=[rule("API-001"), rule("API-002", "SHOULD")],
        ),
        standard("release-notes", "1.0.0", rules=[rule("REL-001")]),
    )
    repo.commit()
    return repo
