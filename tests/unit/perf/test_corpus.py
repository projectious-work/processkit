"""The corpus of ``performance.method`` (PK-PERF-004): 500 items by
kind, deterministic from the seed, in one repository or split over
the repository and two upstreams that the real CLI fetches and
locks."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from tools.perf import corpus

# The digest of the one-repository corpus of seed 1, as the PK1-P3
# dev note records it: the items did not change when the split came.
ONE_REPOSITORY = (
    "5d1427dca561e77530273ee454674860131af6f7fedc7c6bd22cf8b7a420ee4d"
)


def test_the_corpus_holds_the_items_of_the_method() -> None:
    assert corpus.COUNTS == {
        "Standard": 200,
        "Skill": 100,
        "ProcessSpecification": 100,
        "MCPServer": 50,
        "DecisionRecord": 25,
        "Document": 25,
    }
    found: dict[str, int] = {}
    for kind, _index, _files in corpus.items(1):
        found[kind] = found.get(kind, 0) + 1
    assert found == corpus.COUNTS
    assert sum(found.values()) == 500


def test_the_one_repository_corpus_is_unchanged() -> None:
    assert corpus.digest(corpus.generate(1)) == ONE_REPOSITORY


def test_the_corpus_depends_on_the_seed_only() -> None:
    assert corpus.generate(7) == corpus.generate(7)
    assert corpus.generate_split(7) == corpus.generate_split(7)
    assert corpus.generate(7) != corpus.generate(8)
    first = corpus.split_digest(corpus.generate_split(7))
    assert first != corpus.split_digest(corpus.generate_split(8))


def test_the_split_moves_items_and_changes_none() -> None:
    split = corpus.generate_split(1)
    assert set(split) == {corpus.REPOSITORY, *corpus.UPSTREAMS}
    merged: dict[str, bytes] = {}
    for files in split.values():
        for path, data in files.items():
            if path in ("processkit.toml", ".gitignore"):
                continue
            assert path not in merged
            merged[path] = data
    whole = dict(corpus.generate(1))
    del whole["processkit.toml"]
    assert merged == whole


def test_the_split_is_252_124_124() -> None:
    counts = {name: 0 for name in (corpus.REPOSITORY, *corpus.UPSTREAMS)}
    for _kind, index, _files in corpus.items(1):
        counts[corpus.owner(index)] += 1
    assert counts == {"repo": 252, "company": 124, "platform": 124}
    expected = corpus.expected(2)
    assert expected["Standard"] == {"company": 50, "platform": 50, "repo": 100}
    assert expected["Document"] == {"company": 6, "platform": 6, "repo": 13}
    assert corpus.expected(0)["Skill"] == {"repo": 100}
    assert corpus.owner(3, upstreams=0) == corpus.REPOSITORY


def test_the_digest_of_the_split_ignores_the_directory() -> None:
    plain = corpus.generate_split(1)
    placed = corpus.generate_split(
        1, {"company": "/a/company", "platform": "/a/platform"}
    )
    toml = placed[corpus.REPOSITORY]["processkit.toml"].decode()
    assert 'source = "/a/company"' in toml
    assert 'source = "/a/platform"' in toml
    assert plain["company"] == placed["company"]
    assert corpus.split_digest(plain) != corpus.split_digest(placed)


def test_options_reads_values_and_flags() -> None:
    given = corpus.options(
        ["x", "--seed", "3", "--check", "--cmd", "pk"],
        {"--seed": int, "--check": bool, "--cmd": str, "--upstreams": int},
    )
    assert given == {"--seed": 3, "--check": True, "--cmd": "pk"}


def test_build_rejects_another_number_of_upstreams(tmp_path: Path) -> None:
    with pytest.raises(ValueError):
        corpus.build(tmp_path, upstreams=1)


def test_two_upstreams_are_fetched_and_locked_by_the_cli(
    git_env: Path,
) -> None:
    first = corpus.build(git_env / "first", 1, 2)
    second = corpus.build(git_env / "second", 1, 2)
    assert first["corpusDigest"] == second["corpusDigest"]
    assert first["corpusDigest"] == "sha256:" + corpus.split_digest(
        corpus.generate_split(1)
    )
    # Equal content and a fixed identity and time: equal commits of
    # the upstreams, and so equal lock entries in any directory.
    for name in corpus.UPSTREAMS:
        assert first["commits"][name] == second["commits"][name]
    assert first["lock"] == second["lock"]
    assert [entry["name"] for entry in first["lock"]] == ["company", "platform"]
    root = Path(first["root"])
    lock = json.loads((root / "processkit.lock").read_text("utf-8"))
    for entry in lock["upstreams"]:
        assert entry["commit"] == first["commits"][entry["name"]]
        assert entry["source"] == str(git_env / "first" / entry["name"])
    assert corpus.git(root, "status", "--porcelain") == ""
    assert corpus.cli(root, "validate", "-o", "json").returncode == 0
    assert corpus.served(root) == corpus.expected(2)


def test_the_one_repository_build_serves_500_items(git_env: Path) -> None:
    built = corpus.build(git_env / "one", 1, 0)
    assert built["corpusDigest"] == "sha256:" + ONE_REPOSITORY
    assert built["lock"] == []
    assert corpus.served(Path(built["root"])) == corpus.expected(0)
