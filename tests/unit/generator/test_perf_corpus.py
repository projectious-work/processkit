"""The seeded performance corpus (WP3-13; PK-PERF-004)."""

from __future__ import annotations

import collections

import pytest

from fakes import MemoryFS, validating
from tools.perf import corpus


@pytest.mark.req("PK-PERF-004")
def test_the_corpus_is_seeded_valid_and_has_the_stated_counts() -> None:
    files = corpus.generate(1)
    assert corpus.digest(files) == corpus.digest(corpus.generate(1))
    assert corpus.digest(files) != corpus.digest(corpus.generate(2))
    fs = MemoryFS("/repo")
    for path, data in files.items():
        fs.put(f"/repo/{path}", data)
    snapshot = validating.snapshot(fs)
    problems = [d.code for item in snapshot.items for d in item.diagnostics]
    assert problems == []
    counts = collections.Counter(item.kind for item in snapshot.served())
    assert dict(counts) == corpus.COUNTS and sum(counts.values()) == 500
