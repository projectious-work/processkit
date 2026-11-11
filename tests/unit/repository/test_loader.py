"""The loader reads declared locations only (WP-09)."""

from __future__ import annotations

import pytest

from fakes import repos
from fakes.context import LIMITS, services
from processkit.core.config.project import DocumentSource
from processkit.core.ports import GitStatus
from processkit.core.repository import revision
from processkit.core.repository.loader import Loader

S = services()


def load(fs, sources=()):
    loader = Loader(fs, "/repo", "context", LIMITS, S.catalog, S.kinds)
    return loader.load(sources)


def by_path(items):
    return {item.path: item for item in items}


def codes(item):
    return [d.code for d in item.diagnostics]


@pytest.mark.req("PK-STORE-002", "PK-STORE-045")
def test_one_item_per_declared_location() -> None:
    fs = repos.repo(
        repos.standard(),
        repos.skill(),
        repos.mcp_server(),
        repos.container("engineering"),
        files={"context/decisions/trunk-based.md": repos.decision()},
    )
    items = by_path(load(fs))
    assert sorted(items) == [
        "context/decisions/trunk-based.md",
        "context/mcp-servers/issue-tracker.json",
        "context/ontology/containers/engineering.json",
        "context/skills/triage-ticket/skill.json",
        "context/standards/git-branching.json",
    ]
    assert all(item.diagnostics == [] for item in items.values())
    skill = items["context/skills/triage-ticket/skill.json"]
    assert list(skill.files) == ["SKILL.md"] and skill.body.startswith(
        "\n# Example"
    )
    assert items["context/decisions/trunk-based.md"].body == "Notes.\n"
    assert items["context/standards/git-branching.json"].key == (
        "Standard",
        "root",
        "git-branching",
    )


@pytest.mark.req("PK-STORE-002")
def test_undeclared_paths_are_never_read() -> None:
    fs = repos.repo(repos.standard("example-rule"))
    repos.put(fs, "context/stray/other.json", repos.standard("other"))
    repos.put(fs, "notes/other.json", repos.standard("other"))
    repos.put(fs, "context/standards/sub/deep.json", repos.standard("deep"))
    repos.put(fs, "context/standards/README.txt", "x")
    assert [i.path for i in load(fs)] == ["context/standards/example-rule.json"]


@pytest.mark.req("PK-STORE-001", "PK-STORE-044")
def test_nested_repositories_are_not_entered() -> None:
    fs = repos.repo(repos.standard("example-rule"))
    repos.put(fs, "context/skills/vendor/.git", "gitdir: x")
    repos.put(fs, "context/skills/vendor/skill.json", repos.skill("vendor"))
    repos.put(fs, "context/standards/.git", "gitdir: x")
    assert load(fs) == []


@pytest.mark.req("PK-STORE-013", "PK-STORE-055")
def test_path_rules_for_links_special_files_and_collisions() -> None:
    fs = repos.repo(repos.standard("example-rule"))
    fs.put("/outside/secret.json", "{}")
    fs.link("/repo/context/standards/link.json", "/outside/secret.json")
    fs.link(
        "/repo/context/standards/inner.json",
        "/repo/context/standards/example-rule.json",
    )
    fs.special("/repo/context/standards/pipe")
    repos.put(fs, "context/standards/Case.json", repos.standard("case"))
    repos.put(fs, "context/standards/case.json", repos.standard("case"))
    items = by_path(load(fs))
    assert codes(items["context/standards/link.json"]) == [
        "storage.symlink-escape"
    ]
    assert items["context/standards/link.json"].doc is None
    assert codes(items["context/standards/inner.json"]) == []
    assert items["context/standards/inner.json"].name == "example-rule"
    assert codes(items["context/standards/pipe"]) == ["storage.special-file"]
    assert codes(items["context/standards/Case.json"]) == [
        "storage.case-collision"
    ]
    assert codes(items["context/standards/case.json"]) == [
        "storage.case-collision"
    ]
    for item in items.values():
        assert all(d.category == "validation" for d in item.diagnostics)


@pytest.mark.req("PK-STORE-048", "PK-STORE-049", "PK-STORE-051", "PK-SEC-021")
def test_file_level_failures() -> None:
    fs = repos.repo()
    fs.put("/repo/context/standards/a.json", b"\xff\xfe")
    fs.put("/repo/context/standards/b.json", b"\xef\xbb\xbf{}")
    fs.put("/repo/context/standards/c.json", b"{}\r\n")
    fs.put("/repo/context/standards/d.json", b'{"a": 1, "a": 2}')
    fs.put("/repo/context/standards/e.json", b'{"a": ')
    fs.put("/repo/context/standards/f.json", b" " * (LIMITS.file_bytes + 1))
    fs.put("/repo/context/standards/g.json", b"[1]")
    fs.put("/repo/context/decisions/h.md", b"---\na: 1\n")
    fs.put("/repo/context/decisions/i.md", b"---\na: &x 1\n---\n")
    found = {i.path.rsplit("/", 1)[1]: codes(i) for i in load(fs)}
    assert found == {
        "a.json": ["storage.invalid-encoding"],
        "b.json": ["storage.invalid-encoding"],
        "c.json": ["storage.invalid-line-ending"],
        "d.json": ["storage.duplicate-key"],
        "e.json": ["security.malformed-input"],
        "f.json": ["security.limit-exceeded"],
        "g.json": ["security.malformed-input"],
        "h.md": ["storage.front-matter-delimiter"],
        "i.md": ["storage.unsafe-yaml"],
    }


@pytest.mark.req("PK-STORE-054", "PK-SKILL-015")
def test_skill_md_front_matter_name_must_match() -> None:
    fs = repos.repo(repos.skill("example-skill"))
    repos.put(
        fs,
        "context/skills/example-skill/SKILL.md",
        "---\nname: other-name\n---\nB\n",
    )
    item = load(fs)[0]
    assert codes(item) == ["storage.location-mismatch"] and item.unserved
    repos.put(
        fs,
        "context/skills/example-skill/SKILL.md",
        "---\nname: example-skill\ndescription: d\nunknown: 1\n---\nB\n",
    )
    assert codes(load(fs)[0]) == []
    repos.put(fs, "context/skills/example-skill/SKILL.md", "No front matter\n")
    item = load(fs)[0]
    assert codes(item) == [] and item.body == "No front matter\n"


@pytest.mark.req("PK-DOC-001", "PK-DOC-004")
def test_documents_come_from_declared_sources_only() -> None:
    fs = repos.repo(repos.standard())
    repos.put(
        fs,
        "handbook/onboarding.md",
        "---\nsummary: How to start.\n---\n# Onboarding\n\n## First day\n",
    )
    repos.put(fs, "notes/private.md", "# Private\n")
    repos.put(fs, "context/standards/readme.md", "# Not a document\n")
    repos.put(fs, ".git/x.md", "# no\n")
    source = DocumentSource(
        "handbook/*.md", "root", {"area": "handbook"}, None, ("T",)
    )
    wide = DocumentSource("**/*.md", "root", {"area": "all"}, "S", ("T",))
    items = by_path(load(fs, [source]))
    doc = items["handbook/onboarding.md"]
    assert doc.key == ("Document", "root", "onboarding")
    assert doc.doc["spec"] == {
        "title": "Onboarding",
        "summary": "How to start.",
        "triggers": ["T"],
    }
    assert doc.labels == {"area": "handbook"}
    assert "notes/private.md" not in items
    both = by_path(load(fs, [source, wide]))
    assert codes(both["handbook/onboarding.md"]) == [
        "content-kinds.document-source-overlap"
    ]
    assert sorted(p for p in both if p.endswith(".md")) == [
        "handbook/onboarding.md",
        "notes/private.md",
    ]


@pytest.mark.req("PK-STORE-041", "PK-STORE-062")
def test_revision_and_generation() -> None:
    fs = repos.repo(repos.standard("a"), repos.standard("b"))
    items = load(fs)
    clean = GitStatus(*(frozenset() for _ in range(4)))
    dirty = GitStatus(
        frozenset({"context/standards/a.json"}),
        frozenset(),
        frozenset(),
        frozenset(),
    )
    revision.mark_uncommitted(items, "c" * 40, dirty)
    assert [i.uncommitted for i in items] == [True, False]
    watched = ["processkit.toml", "processkit.lock"]
    assert revision.revision_object("c" * 40, dirty, items, watched) == {
        "commit": "c" * 40,
        "uncommitted": True,
    }
    revision.mark_uncommitted(items, "c" * 40, clean)
    rev = revision.revision_object("c" * 40, clean, items, watched)
    assert rev == {"commit": "c" * 40, "uncommitted": False}
    toml_dirty = GitStatus(
        frozenset(), frozenset(), frozenset({"processkit.toml"}), frozenset()
    )
    assert revision.revision_object("c" * 40, toml_dirty, items, watched)[
        "uncommitted"
    ]
    revision.mark_uncommitted(items, None, clean)
    assert all(i.uncommitted for i in items)
    assert revision.revision_object(None, clean, items, watched) == {
        "commit": None,
        "uncommitted": True,
    }
    first = revision.generation(rev, "sha256:x", None, items)
    again = revision.generation(rev, "sha256:x", None, load(fs))
    assert first == again and first.startswith("sha256:")
    repos.put(
        fs, "context/standards/a.json", repos.standard("a", owner="Other")
    )
    assert revision.generation(rev, "sha256:x", None, load(fs)) != first
