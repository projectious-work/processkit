"""The generated reference page agrees with the code (PK-ARCH-013;
PK-INH-056; review F-10; baseline N-22)."""

from __future__ import annotations

from pathlib import Path

import pytest

from processkit.adapters import git_fetch, upstream_cache_fs
from processkit.core.inheritance import fetchplan, lockfile, tree
from tools.gen import inheritance as page

REPO = Path(__file__).resolve().parents[3]
SRC = REPO / "src" / "processkit"


@pytest.mark.req("PK-ARCH-013")
def test_bounds_and_git_settings_of_the_page_are_those_of_the_code() -> None:
    bounds = page.BOUNDS
    floor = ".".join(str(part) for part in git_fetch.MINIMUM_GIT)
    assert bounds["minimum Git version"] == floor
    assert list(bounds.values())[1:] == [
        git_fetch.LIST_SECONDS,
        git_fetch.FETCH_SECONDS,
        git_fetch.LOCAL_SECONDS,
        git_fetch.MAX_LISTING_BYTES,
        fetchplan.MAX_TREE_ENTRIES,
        fetchplan.MAX_COMMIT_BYTES,
        fetchplan.MAX_PATH_BYTES,
        fetchplan.MAX_BLOB_BYTES,
        upstream_cache_fs.MAX_LINE_BYTES,
        lockfile.MAX_ENTRIES,
        lockfile.MAX_SEGMENTS,
        tree.MAX_LINKS,
    ]
    assert git_fetch.MAX_TREE_ENTRIES == fetchplan.MAX_TREE_ENTRIES
    assert git_fetch.MAX_COMMIT_BYTES == fetchplan.MAX_COMMIT_BYTES
    assert upstream_cache_fs.MAX_ENTRIES == fetchplan.MAX_TREE_ENTRIES
    assert tree.MAX_BLOB_BYTES == fetchplan.MAX_BLOB_BYTES
    assert page.GIT_ENVIRONMENT == git_fetch.FIXED_ENVIRONMENT
    assert page.CLEANING == {
        "grace": upstream_cache_fs.GRACE_SECONDS,
        "stale": upstream_cache_fs.STALE_SECONDS,
    }
    text = (REPO / "docs" / "reference" / "inheritance.md").read_text("utf-8")
    assert lockfile.API_VERSION in text
    for option in git_fetch.FETCH_OPTIONS:
        assert option in text
    # V1-01, V1-07: no ``git init``; the directory is removed.
    assert "| private repository |" not in text and "`init " not in text
    assert "is older than 60 seconds and whose run no longer holds" in text
    assert "reason `cache-directory`" in text


@pytest.mark.req("PK-INH-056")
def test_no_prov_serialization_is_emitted() -> None:
    """The mapping is documentation; no code names a PROV term."""
    text = (REPO / "docs" / "reference" / "inheritance.md").read_text("utf-8")
    for term in ("prov:Entity", "prov:hadPrimarySource", "prov:wasRevisionOf"):
        assert term in text
    for path in SRC.rglob("*.py"):
        assert "prov:" not in path.read_text("utf-8"), path


@pytest.mark.req("PK-SEC-031")
def test_git_is_recorded_as_an_external_prerequisite() -> None:
    text = (REPO / "docs" / "dependencies.md").read_text("utf-8")
    floor = ".".join(str(part) for part in git_fetch.MINIMUM_GIT)
    assert "External runtime prerequisites" in text and floor in text
