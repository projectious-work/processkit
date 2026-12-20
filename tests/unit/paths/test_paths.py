"""Path normalization, containment, collisions, patterns (WP-05)."""

from __future__ import annotations

import pytest

from processkit.core import paths


@pytest.mark.req("PK-STORE-055")
def test_normalize() -> None:
    assert paths.normalize("a/./b//c/../d") == "a/b/d"
    assert paths.normalize("./") == ""
    for bad in ("../x", "a/../../x", "/etc/passwd", "a\0b"):
        with pytest.raises(paths.PathError) as caught:
            paths.normalize(bad)
        assert caught.value.code == "storage.path-traversal"


@pytest.mark.req("PK-STORE-055")
def test_containment_helpers() -> None:
    assert paths.is_inside("/r/a", "/r") and paths.is_inside("/r", "/r")
    assert not paths.is_inside("/rx/a", "/r")
    assert paths.relative_to("/r/a/b", "/r") == "a/b"
    assert paths.relative_to("/x", "/r") is None
    assert paths.absolute("../b/./c", "/r/a") == "/r/b/c"
    assert paths.parent("/r/a/b") == "/r/a" and paths.parent("/r") == "/"


@pytest.mark.req("PK-STORE-055")
def test_collision_key() -> None:
    assert paths.collision_key("Case.json") == paths.collision_key("case.json")
    assert paths.collision_key("straße") == paths.collision_key("STRASSE")
    assert paths.collision_key("é") == paths.collision_key("é")
    assert paths.collision_key("a") != paths.collision_key("b")


@pytest.mark.req("PK-DOC-003")
def test_document_source_patterns() -> None:
    match = paths.match_pattern
    assert match("handbook/*.md", "handbook/a.md")
    assert not match("handbook/*.md", "handbook/x/a.md")
    assert not match("handbook/*.md", "Handbook/a.md")
    assert match("handbook/**/*.md", "handbook/a.md")
    assert match("handbook/**/*.md", "handbook/x/y/a.md")
    assert match("**/*.md", "a.md") and match("**/*.md", "x/a.md")
    assert match("doc?.md", "doc1.md") and not match("doc?.md", "doc/.md")
    assert match("a.b/*.md", "a.b/c.md") and not match("a.b/*.md", "aXb/c.md")
    assert paths.pattern_prefix("handbook/sub/*.md") == "handbook/sub"
    assert paths.pattern_prefix("handbook/**/*.md") == "handbook"
    assert paths.pattern_prefix("*.md") == ""
