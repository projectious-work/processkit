"""Every relative link of ``README.md``, ``docs/guide``, and
``docs/reference`` resolves: the file exists, and a fragment names a
heading of the target page."""

from __future__ import annotations

import re
from pathlib import Path
from urllib.parse import unquote

import pytest

REPO = Path(__file__).resolve().parents[3]
PAGES = [
    REPO / "README.md",
    *sorted((REPO / "docs" / "guide").glob("*.md")),
    *sorted((REPO / "docs" / "reference").glob("*.md")),
]
EXTERNAL = ("http://", "https://", "mailto:")
INLINE = re.compile(r"!?\[[^\]\[]*(?:\[[^\]]*\][^\]\[]*)*\]\(([^()\s]+)\)")
DEFINITION = re.compile(r"^\[[^\]]+\]:\s*(\S+)", re.M)
SOURCE = re.compile(r"""\b(?:src|href)=["']([^"']+)["']""")


def prose(text: str) -> str:
    """The page without fenced code blocks and inline code spans."""
    kept, fenced = [], False
    for line in text.splitlines():
        if line.lstrip().startswith("```"):
            fenced = not fenced
            continue
        if not fenced:
            kept.append(re.sub(r"`[^`\n]*`", "`code`", line))
    return "\n".join(kept)


def headings(text: str) -> list[str]:
    out, fenced = [], False
    for line in text.splitlines():
        if line.startswith("```"):
            fenced = not fenced
        elif not fenced and re.match(r"#{1,6} ", line):
            out.append(line.lstrip("#").strip())
    return out


def anchors(text: str) -> set[str]:
    """The heading anchors that GitHub generates for a page."""
    seen: dict[str, int] = {}
    out = set()
    for heading in headings(text):
        plain = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", heading)
        slug = re.sub(r"[^\w\- ]", "", plain.lower()).replace(" ", "-")
        count = seen.get(slug, 0)
        seen[slug] = count + 1
        out.add(slug if count == 0 else f"{slug}-{count}")
    return out


def targets(text: str) -> list[str]:
    body = prose(text)
    found = INLINE.findall(body) + DEFINITION.findall(body)
    return found + SOURCE.findall(body)


def name(path: Path) -> str:
    return path.relative_to(REPO).as_posix()


def test_the_page_set_is_complete() -> None:
    names = {name(path) for path in PAGES}
    for required in (
        "README.md",
        "docs/guide/README.md",
        "docs/guide/install.md",
        "docs/guide/quick-start.md",
        "docs/guide/concepts.md",
        "docs/guide/journeys.md",
        "docs/guide/authoring.md",
        "docs/guide/mcp-setup.md",
        "docs/guide/shared-server.md",
        "docs/guide/migration.md",
        "docs/guide/security.md",
        "docs/guide/troubleshooting.md",
        "docs/reference/cli.md",
    ):
        assert required in names


@pytest.mark.parametrize("path", PAGES, ids=name)
def test_relative_links_resolve(path: Path) -> None:
    text = path.read_text("utf-8")
    problems = []
    for target in targets(text):
        if target.startswith(EXTERNAL):
            continue
        location, _, fragment = target.partition("#")
        resolved = (
            (path.parent / unquote(location)).resolve() if location else path
        )
        if REPO not in (resolved, *resolved.parents):
            problems.append(f"{target}: leaves the repository")
        elif not resolved.exists():
            problems.append(f"{target}: no such file")
        elif fragment and resolved.suffix == ".md":
            page = resolved.read_text("utf-8")
            if unquote(fragment) not in anchors(page):
                problems.append(f"{target}: no such heading")
        elif fragment and resolved.is_dir():
            problems.append(f"{target}: fragment on a directory")
    assert not problems, f"{name(path)}: " + "; ".join(problems)


def test_the_guide_index_links_every_guide_page() -> None:
    index = (REPO / "docs" / "guide" / "README.md").read_text("utf-8")
    linked = set(targets(index))
    for path in (REPO / "docs" / "guide").glob("*.md"):
        if path.name != "README.md":
            assert path.name in linked, path.name
    for path in (REPO / "docs" / "reference").glob("*.md"):
        assert f"../reference/{path.name}" in {
            target.partition("#")[0] for target in linked
        }, path.name


def test_the_anchor_rule_matches_known_headings() -> None:
    text = "# A\n\n## 1. Install it\n\n### `get context`\n\n## A\n"
    assert anchors(text) == {"a", "1-install-it", "get-context", "a-1"}
