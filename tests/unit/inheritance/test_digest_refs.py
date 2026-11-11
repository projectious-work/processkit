"""Content digest and ref rules (PK-INH-035, PK-INH-038)."""

from __future__ import annotations

import hashlib

import pytest

from processkit.core.inheritance import digest, refs
from processkit.core.ports import TreeEntry

A = "a" * 40
B = "b" * 40
C = "c" * 64


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def entry(path: bytes, data: bytes, kind: str = "file") -> TreeEntry:
    return TreeEntry(path, kind, sha(data), len(data))


@pytest.mark.req("PK-INH-038")
def test_digest_vectors_written_from_the_manifest_rule() -> None:
    empty = digest.content_digest([])
    assert empty == "sha256:" + sha(b"")
    one = digest.content_digest([entry(b"README.md", b"x\n")])
    line = b"README.md\x00file\x00" + sha(b"x\n").encode() + b"\n"
    assert one == "sha256:" + sha(line)
    tree = [
        entry(b"run.sh", b"#!/bin/sh\n", "executable"),
        entry(b"link", b"run.sh", "symlink"),
        entry(b"a/b/c.json", b"{}"),
        entry("ü.md".encode(), b"u"),
        entry(b"\xff.bin", b"raw"),
    ]
    manifest = b"".join(
        digest.manifest_line(e.path, e.type, e.sha256)
        for e in sorted(tree, key=lambda e: e.path)
    )
    assert digest.content_digest(tree) == "sha256:" + sha(manifest)
    assert digest.content_digest(reversed(tree)) == digest.content_digest(tree)
    assert b"link\x00symlink\x00" + sha(b"run.sh").encode() in manifest


@pytest.mark.req("PK-INH-038")
def test_order_is_by_path_bytes_not_by_code_point_or_locale() -> None:
    # U+E000 sorts before U+10000 by code point and by UTF-8 bytes,
    # but "a-" sorts before "a/" by bytes while a locale may differ.
    tree = [entry(b"a/x", b"1"), entry(b"a-x", b"2"), entry(b"A", b"3")]
    first = [
        line.split(b"\0")[0]
        for line in b"".join(
            digest.manifest_line(e.path, e.type, e.sha256)
            for e in sorted(tree, key=lambda e: e.path)
        ).splitlines()
    ]
    assert first == [b"A", b"a-x", b"a/x"]


@pytest.mark.req("PK-INH-038")
def test_streaming_hash_is_independent_of_the_chunk_size() -> None:
    data = bytes(range(256)) * 100
    for size in (1, 4096, len(data)):
        chunks = [data[i : i + size] for i in range(0, len(data), size)]
        stream = digest.HashedStream(chunks)
        assert b"".join(stream) == data
        assert (stream.sha256, stream.size) == (sha(data), len(data))
    assert digest.blob_sha256(data) == sha(data)


@pytest.mark.req("PK-INH-035")
def test_ref_classification() -> None:
    assert refs.classify(A) == refs.COMMIT
    assert refs.classify(C) == refs.COMMIT
    assert refs.classify(A.upper()) == refs.SHORT
    assert refs.classify("a" * 41) == refs.SHORT
    assert refs.classify("refs/heads/release") == refs.FULL
    assert refs.classify("main") == refs.SHORT
    assert refs.wanted("main") == ("refs/tags/main", "refs/heads/main")
    assert refs.wanted("refs/heads/release") == ("refs/heads/release",)
    assert refs.wanted(A) == ()
    assert refs.wanted("--upload-pack=x") == ()


@pytest.mark.req("PK-INH-035")
def test_resolution_order() -> None:
    assert refs.resolve(A, {}) == A
    both = {"refs/tags/v1": A, "refs/heads/v1": B}
    assert refs.resolve("v1", both) == A
    assert refs.resolve("v1", {"refs/heads/v1": B}) == B
    annotated = {"refs/tags/v1": A, "refs/tags/v1^{}": B}
    assert refs.resolve("v1", annotated) == B
    assert refs.resolve("refs/heads/v1", both) == B
    assert refs.resolve("refs/heads/x", both) is None
    assert refs.resolve("v2", both) is None
    assert refs.resolve("-x", {"refs/tags/-x": A}) is None
    assert refs.resolve("v1", {"refs/tags/v1": "not-a-commit"}) is None
