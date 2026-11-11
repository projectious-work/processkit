"""The cache store and the tree reader (PK-STORE-003, PK-SEC-021;
plan section 4.5; review F-04, F-18)."""

from __future__ import annotations

import hashlib
import os
from pathlib import Path

import pytest

from fakes import MemoryFS
from fakes.context import LIMITS, services
from fakes.inheritance import MemoryCache, blobs_of, record_of
from processkit.adapters import upstream_cache_fs as layout
from processkit.adapters.fs_local import LocalFileSystem
from processkit.adapters.upstream_cache_fs import (
    FsUpstreamCache,
    LocalUpstreams,
)
from processkit.core.inheritance import tree as trees
from processkit.core.inheritance.digest import content_digest
from processkit.core.inheritance.tree import ROOT, TreeReader
from processkit.core.ports import DIRECTORY, FILE, LINK
from processkit.core.repository.loader import Loader

SOURCE = "/srv/git/company"
COMMIT = "a" * 40
FILES = {
    "README.md": "hello\n",
    "context/standards/a.json": "{}\n",
    "bin/run": ("executable", b"#!/bin/sh\n"),
}


def store(cache, commit: str = COMMIT, files=FILES, source: str = SOURCE):
    """Stage and seal a commit as ``fetch`` does."""
    record = record_of(commit, files)
    staged = cache.stage(source, commit)
    numbers = {}
    for path, (_kind, data) in blobs_of(files).items():
        numbers[staged.add([data[:3], data[3:]])] = hashlib.sha256(
            data
        ).hexdigest()
        assert path
    staged.seal(record, numbers)
    return record


def local(root: Path, writable: bool = True) -> FsUpstreamCache:
    return FsUpstreamCache(LocalFileSystem(), str(root), writable)


def listing(root: Path) -> list[str]:
    return sorted(
        str(path.relative_to(root))
        for path in root.rglob("*")
        if path.is_file()
    )


@pytest.mark.req("PK-STORE-003")
def test_a_commit_is_visible_only_after_it_is_sealed(tmp_path: Path) -> None:
    cache = local(tmp_path)
    staged = cache.stage(SOURCE, COMMIT)
    staged.add([b"hello\n"])
    assert cache.record(SOURCE, COMMIT) is None
    staged.discard()
    assert listing(tmp_path) == []
    record = store(cache)
    assert cache.record(SOURCE, COMMIT) == record
    assert content_digest(record.entries) == record.digest
    sha = hashlib.sha256(b"hello\n").hexdigest()
    assert cache.blob(sha, 100) == b"hello\n"
    assert cache.blob(sha, 2) == b"hel"
    assert list((tmp_path / ".processkit/upstreams/v1/tmp").iterdir()) == []
    everything = listing(tmp_path)
    assert all(
        name.startswith(".processkit/upstreams/v1/") for name in everything
    )
    assert not any(
        "README" in name or "standards" in name for name in everything
    )


@pytest.mark.req("PK-STORE-003")
def test_a_failure_before_the_manifest_leaves_no_commit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    cache = local(tmp_path)
    monkeypatch.setattr(
        layout,
        "manifest_bytes",
        lambda record: 1 / 0,  # noqa: ARG005
    )
    with pytest.raises(ZeroDivisionError):
        store(cache)
    assert cache.record(SOURCE, COMMIT) is None


@pytest.mark.req("PK-STORE-003")
def test_commits_share_blobs_and_resolutions_persist(tmp_path: Path) -> None:
    cache = local(tmp_path)
    store(cache)
    store(cache, "b" * 40, {**FILES, "extra.md": "more\n"})
    blobs = [n for n in listing(tmp_path) if "/blobs/" in n]
    assert len(blobs) == 4
    assert cache.resolution(SOURCE, "main") is None
    cache.put_resolution(SOURCE, "main", COMMIT)
    cache.put_resolution(SOURCE, "v1", "b" * 40)
    cache.put_resolution(SOURCE, "main", "b" * 40)
    assert cache.resolution(SOURCE, "main") == "b" * 40
    assert cache.resolution(SOURCE, "v1") == "b" * 40
    assert cache.resolution("/srv/git/other", "main") is None
    cache.drop(SOURCE, COMMIT)
    assert cache.record(SOURCE, COMMIT) is None
    assert cache.record(SOURCE, "b" * 40) is not None
    assert cache.paths(SOURCE, COMMIT) == [
        layout.refs_path(SOURCE),
        layout.manifest_path(SOURCE, COMMIT),
    ]


@pytest.mark.req("PK-STORE-003", "PK-SEC-005")
def test_the_read_only_cache_refuses_every_write(tmp_path: Path) -> None:
    cache = LocalUpstreams().cache(LocalFileSystem(), str(tmp_path))
    for call in (
        lambda: cache.stage(SOURCE, COMMIT),
        lambda: cache.put_resolution(SOURCE, "main", COMMIT),
        lambda: cache.drop(SOURCE, COMMIT),
        cache.clean,
    ):
        with pytest.raises(PermissionError):
            call()
    assert listing(tmp_path) == []


@pytest.mark.req("PK-SEC-001", "PK-STORE-013")
def test_names_are_validated_and_a_linked_cache_is_not_used(
    tmp_path: Path,
) -> None:
    cache = local(tmp_path)
    with pytest.raises(ValueError):
        cache.stage(SOURCE, "../../x")
    with pytest.raises(ValueError):
        layout.blob_path("../x")
    assert cache.record(SOURCE, "../../etc/passwd") is None
    outside = tmp_path / "outside"
    outside.mkdir()
    repo = tmp_path / "repo"
    repo.mkdir()
    os.symlink(outside, repo / ".processkit")
    linked = local(repo)
    with pytest.raises(PermissionError):
        linked.stage(SOURCE, COMMIT)
    assert list(outside.iterdir()) == []
    assert linked.record(SOURCE, COMMIT) is None


@pytest.mark.req("PK-STORE-003")
def test_another_layout_version_is_ignored_and_stale_runs_are_removed(
    tmp_path: Path,
) -> None:
    cache = local(tmp_path)
    record = store(cache)
    other = tmp_path / ".processkit/upstreams/v2/sources"
    other.mkdir(parents=True)
    assert cache.record(SOURCE, COMMIT) == record
    stale = tmp_path / ".processkit/upstreams/v1/tmp/git-old"
    stale.mkdir(parents=True)
    fresh = tmp_path / ".processkit/upstreams/v1/tmp/git-new"
    fresh.mkdir()
    os.utime(stale, (0, 0))
    cache.clean()
    assert not stale.exists() and fresh.exists()


@pytest.mark.req("PK-SEC-021", "PK-SEC-022")
def test_damaged_and_oversized_cache_metadata_makes_the_commit_absent(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Review F-04 (N-34): every parsed unit is bounded."""
    cache = local(tmp_path)
    record = store(cache)
    path = tmp_path / layout.manifest_path(SOURCE, COMMIT)
    good = path.read_bytes()
    assert layout.parse_manifest(good, COMMIT) == record
    for bad in (
        good[:-1],
        good.replace(b'"entries":3', b'"entries":4'),
        good + b"{}\n",
        b"not json\n",
        good.replace(b'"type":"file"', b'"type":"device"', 1),
        good.replace(COMMIT.encode(), b"b" * 40),
        good.replace(b'"size":6', b'"size":"6"'),
    ):
        path.write_bytes(bad)
        assert cache.record(SOURCE, COMMIT) is None
    path.write_bytes(good)
    monkeypatch.setattr(layout, "MAX_LINE_BYTES", 40)
    assert cache.record(SOURCE, COMMIT) is None
    monkeypatch.setattr(layout, "MAX_LINE_BYTES", 16384)
    monkeypatch.setattr(layout, "MAX_ENTRIES", 2)
    assert cache.record(SOURCE, COMMIT) is None
    monkeypatch.setattr(layout, "MAX_ENTRIES", 3)
    assert cache.record(SOURCE, COMMIT) == record
    monkeypatch.setattr(layout, "MAX_MANIFEST_BYTES", len(good) - 1)
    assert cache.record(SOURCE, COMMIT) is None
    refs = tmp_path / layout.refs_path(SOURCE)
    cache.put_resolution(SOURCE, "main", COMMIT)
    refs.write_bytes(b'{"main": "not-a-commit", "x": 1}')
    assert cache.resolution(SOURCE, "main") is None
    refs.write_bytes(b"[")
    assert cache.resolution(SOURCE, "main") is None
    monkeypatch.setattr(layout, "MAX_REFS_BYTES", 4)
    refs.write_bytes(b'{"main": "' + COMMIT.encode() + b'"}')
    assert cache.resolution(SOURCE, "main") is None


@pytest.mark.req("PK-INH-038")
def test_non_utf8_paths_round_trip_through_the_manifest() -> None:
    record = record_of(COMMIT, {b"\xff\xfe.bin": b"x", "ok.md": "y"})
    again = layout.parse_manifest(layout.manifest_bytes(record), COMMIT)
    assert again == record
    assert b"pathHex" in layout.manifest_bytes(record)


# -- TreeReader ------------------------------------------------------


def reader(files, cache: MemoryCache | None = None) -> TreeReader:
    cache = cache or MemoryCache(MemoryFS())
    return TreeReader(cache.put(SOURCE, COMMIT, files), cache)


TREE = {
    "context/standards/a.json": "{}\n",
    "context/standards/b.json": "{}\n",
    "docs/guide.md": "# Guide\n",
    "inside": ("symlink", b"docs/guide.md"),
    "linked-dir": ("symlink", b"context/standards"),
    "deep/up": ("symlink", b"../docs/guide.md"),
    "out": ("symlink", b"../outside"),
    "absolute": ("symlink", b"/etc/passwd"),
    "loop-a": ("symlink", b"loop-b"),
    "loop-b": ("symlink", b"loop-a"),
    b"\xff.bin": b"raw",
}


@pytest.mark.req("PK-SEC-001", "PK-STORE-013")
def test_tree_reader_answers_like_a_filesystem() -> None:
    tree = reader(TREE)
    assert tree.list_dir(ROOT) == sorted(
        ["absolute", "context", "deep", "docs", "inside", "linked-dir"]
        + ["loop-a", "loop-b", "out"]
    )
    assert tree.list_dir(f"{ROOT}/context/standards") == ["a.json", "b.json"]
    assert tree.lstat(f"{ROOT}/context").kind == DIRECTORY
    assert tree.lstat(f"{ROOT}/docs/guide.md").kind == FILE
    assert tree.lstat(f"{ROOT}/missing") is None
    assert tree.lstat("/elsewhere") is None
    assert tree.read_bytes(f"{ROOT}/docs/guide.md", 100) == b"# Guide\n"
    assert tree.read_bytes(f"{ROOT}/docs/guide.md", 3) == b"# Gu"
    with pytest.raises(OSError):
        tree.read_bytes(f"{ROOT}/missing", 10)
    with pytest.raises(OSError):
        tree.read_bytes(f"{ROOT}/docs/../../etc/passwd", 10)
    with pytest.raises(PermissionError):
        tree.write_atomic(f"{ROOT}/x", b"")
    with pytest.raises(PermissionError):
        tree.make_dirs(f"{ROOT}/x")


@pytest.mark.req("PK-SEC-001", "PK-STORE-013")
def test_links_resolve_lexically_and_never_leave_the_tree() -> None:
    tree = reader(TREE)
    assert tree.lstat(f"{ROOT}/inside").kind == LINK
    assert tree.stat(f"{ROOT}/inside").kind == FILE
    assert tree.real_path(f"{ROOT}/inside") == f"{ROOT}/docs/guide.md"
    assert tree.read_bytes(f"{ROOT}/inside", 100) == b"# Guide\n"
    assert tree.real_path(f"{ROOT}/deep/up") == f"{ROOT}/docs/guide.md"
    # A directory link in an intermediate component (review F-18).
    assert tree.stat(f"{ROOT}/linked-dir").kind == DIRECTORY
    assert tree.list_dir(f"{ROOT}/linked-dir") == ["a.json", "b.json"]
    assert tree.lstat(f"{ROOT}/linked-dir/a.json").kind == FILE
    assert tree.read_bytes(f"{ROOT}/linked-dir/a.json", 9) == b"{}\n"
    for name in ("out", "absolute", "loop-a"):
        assert tree.real_path(f"{ROOT}/{name}") == trees.OUTSIDE
        assert tree.stat(f"{ROOT}/{name}") is None
        with pytest.raises(OSError):
            tree.read_bytes(f"{ROOT}/{name}", 10)


@pytest.mark.req("PK-SEC-021", "PK-INH-037")
def test_unreadable_and_damaged_blobs() -> None:
    cache = MemoryCache(MemoryFS())
    record = cache.put(SOURCE, COMMIT, {"big.bin": b"x" * 10, "a.md": "a\n"})
    big = [e for e in record.entries if e.path == b"big.bin"][0]
    entries = tuple(
        e if e is not big else type(e)(e.path, e.type, e.sha256, e.size, False)
        for e in record.entries
    )
    tree = TreeReader(
        type(record)(COMMIT, "sha1", record.digest, entries), cache
    )
    # Not stored (N-28): reads as over any limit.
    assert len(tree.read_bytes(f"{ROOT}/big.bin", 5)) == 6
    assert not tree.damaged
    sha = hashlib.sha256(b"a\n").hexdigest()
    cache.store.put(f"/repo/{layout.blob_path(sha)}", b"tampered")
    with pytest.raises(OSError):
        tree.read_bytes(f"{ROOT}/a.md", 100)
    assert tree.damaged
    cache.store.remove(f"/repo/{layout.blob_path(sha)}")
    again = TreeReader(record, cache)
    with pytest.raises(OSError):
        again.read_bytes(f"{ROOT}/a.md", 100)
    assert again.damaged


@pytest.mark.req("PK-STORE-013", "PK-SEC-001")
def test_the_loader_reads_an_upstream_tree_like_a_working_copy() -> None:
    """A4-03 and security journey 2: a link out of the copy."""
    from fakes.inheritance import rule, standard
    from fakes.repos import dumps

    files = {
        "context/standards/secure-coding.json": dumps(
            standard("secure-coding", rules=[rule("SEC-001")])
        ),
        "context/standards/leak.json": ("symlink", b"../../../etc/passwd"),
        "context/standards/alias.json": (
            "symlink",
            b"secure-coding.json",
        ),
    }
    tree = reader(files)
    loaded = services()
    loader = Loader(
        tree,
        ROOT,
        "context",
        LIMITS,
        loaded.catalog,
        loaded.kinds,
        loaded.kinds_data["extensionLocation"],
    )
    items = {item.path: item for item in loader.load(())}
    good = items["context/standards/secure-coding.json"]
    assert good.name == "secure-coding" and good.diagnostics == []
    leak = items["context/standards/leak.json"]
    assert [d.code for d in leak.diagnostics] == ["storage.symlink-escape"]
    assert items["context/standards/alias.json"].name == "secure-coding"


@pytest.mark.req("PK-STORE-013", "PK-SEC-001")
def test_cache_writes_never_go_through_a_link(tmp_path: Path) -> None:
    """Every write is relative to a directory opened without following
    a link: a link anywhere inside the cache refuses the write."""
    outside = tmp_path / "outside"
    outside.mkdir()
    for inner in ("blobs", "sources", "tmp"):
        repo = tmp_path / f"repo-{inner}"
        base = repo / ".processkit" / "upstreams" / "v1"
        base.mkdir(parents=True)
        os.symlink(outside, base / inner)
        cache = local(repo)
        with pytest.raises(PermissionError):
            store(cache)
        if inner == "sources":
            with pytest.raises(PermissionError):
                cache.put_resolution(SOURCE, "main", COMMIT)
        assert list(outside.iterdir()) == []
        assert cache.record(SOURCE, COMMIT) is None
    # a link in place of a blob file is not written through either
    repo = tmp_path / "repo-file"
    cache = local(repo)
    victim = outside / "victim"
    victim.write_bytes(b"keep")
    sha = hashlib.sha256(b"hello\n").hexdigest()
    target = repo / layout.blob_path(sha)
    target.parent.mkdir(parents=True)
    os.symlink(victim, target)
    store(cache)
    assert victim.read_bytes() == b"keep"
