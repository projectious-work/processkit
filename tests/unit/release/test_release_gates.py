"""Source gates of the release build, each with its failing case."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from release_support import DEPENDENCIES, LICENSES, LOCK, commit, write

from fakes.gitrepo import git
from tools import generate
from tools.release import build, gates


def problems(result: gates.Gate) -> str:
    assert result.outcome == gates.FAIL, result
    return "\n".join(result.problems)


@pytest.mark.req("PK-REL-001")
def test_a_clean_tree_passes_and_records_commit_and_tree(
    project: Path,
) -> None:
    result = gates.source_identity(project)
    assert result.outcome == gates.PASS, result.problems
    assert len(result.evidence["sourceCommit"]) == 40
    assert len(result.evidence["sourceTree"]) == 40
    assert result.evidence["sourceCommit"] != result.evidence["sourceTree"]
    assert result.evidence["exactTag"] is None


@pytest.mark.req("PK-REL-001")
@pytest.mark.parametrize(
    ("name", "text"),
    [
        ("untracked.txt", "new\n"),
        ("CHANGELOG.md", "modified\n"),
        (gates.STAMP, "{}\n"),
    ],
)
def test_a_dirty_tree_is_refused(project: Path, name: str, text: str) -> None:
    write(project, name, text)
    assert "worktree is not clean" in problems(gates.source_identity(project))


@pytest.mark.req("PK-REL-001")
def test_a_tree_without_git_is_refused(tmp_path: Path) -> None:
    assert "not a Git worktree" in problems(gates.source_identity(tmp_path))


@pytest.mark.req("PK-REL-001")
def test_a_subdirectory_is_not_a_release_root(project: Path) -> None:
    result = gates.source_identity(project / "src")
    assert "not the root" in problems(result)


@pytest.mark.req("PK-SEC-031")
def test_a_stale_lock_is_refused(project: Path, tmp_path: Path) -> None:
    fake = tmp_path / "uv"
    fake.write_text("#!/bin/sh\necho stale >&2\nexit 2\n", encoding="utf-8")
    fake.chmod(0o755)
    assert "exit 2" in problems(gates.lock_check(project, str(fake)))
    missing = gates.lock_check(project, str(tmp_path / "no-such-uv"))
    assert "exit 127" in problems(missing)


@pytest.mark.req("PK-SEC-011")
def test_locked_registry_inputs_with_hashes_pass(project: Path) -> None:
    result = gates.immutable_inputs(project)
    assert result.outcome == gates.PASS, result.problems
    assert result.evidence["buildClosure"] == {"hatchling": "1.33.0"}


@pytest.mark.req("PK-SEC-011")
@pytest.mark.parametrize(
    ("name", "old", "new", "expected"),
    [
        (
            "uv.lock",
            'name = "h11"\nversion = "0.16.0"\n'
            'source = { registry = "https://pypi.org/simple" }',
            'name = "h11"\nversion = "0.16.0"\n'
            'source = { git = "https://example.invalid/h11?rev=main" }',
            "h11: source is not a registry",
        ),
        (
            "uv.lock",
            'source = { registry = "https://pypi.org/simple" }',
            'source = { registry = "https://mirror.example.invalid/simple" }',
            "registry https://mirror.example.invalid/simple",
        ),
        ("uv.lock", ', hash = "sha256:', ', size = "', "no sha256 hash"),
        (
            "pyproject.toml",
            '"hatchling==1.33.0"',
            '"hatchling"',
            "not an exact pin",
        ),
        (
            "pyproject.toml",
            '"hatchling==1.33.0"',
            '"hatchling>=1.33.0"',
            "not an exact pin",
        ),
        (
            "pyproject.toml",
            '"hatchling==1.33.0"',
            '"hatchling==1.34.0"',
            "does not pin hatchling==1.34.0",
        ),
        (
            "tools/release/build-constraints.txt",
            "    --hash=sha256:" + "cd" * 32,
            "",
            "hatchling has no sha256 hash",
        ),
        (
            "tools/release/tools-requirements.txt",
            "bandit==1.9.4",
            "bandit>=1.9",
            "not an exact pin",
        ),
    ],
)
def test_a_mutable_input_is_refused(
    project: Path, name: str, old: str, new: str, expected: str
) -> None:
    text = (project / name).read_text("utf-8")
    assert old in text
    write(project, name, text.replace(old, new))
    assert expected in problems(gates.immutable_inputs(project))


@pytest.mark.req("PK-SEC-011")
def test_a_path_source_in_pyproject_is_refused(project: Path) -> None:
    text = (project / "pyproject.toml").read_text("utf-8")
    text += '\n[tool.uv.sources]\nh11 = { path = "../h11" }\n'
    write(project, "pyproject.toml", text)
    assert "[tool.uv.sources]" in problems(gates.immutable_inputs(project))


@pytest.mark.req("PK-SEC-011", "PK-SEC-031")
def test_the_dependency_record_matches_the_direct_dependencies(
    project: Path,
) -> None:
    result = gates.dependency_record(project)
    assert result.outcome == gates.PASS, result.problems
    assert sorted(result.evidence["rows"]) == ["h11", "jsonschema"]


@pytest.mark.req("PK-SEC-011", "PK-SEC-031")
@pytest.mark.parametrize(
    ("old", "new", "expected"),
    [
        ("| `h11` | HTTP parsing | MIT | 2026-11-12 |\n", "", "no row for h11"),
        ("| HTTP parsing |", "| |", "h11 has no purpose"),
        ("MIT | 2026-11-12", "MIT | soon", "h11 has no review date"),
        ("MIT | 2026-11-12", "ISC | 2026-11-12", "differs from the license"),
        (
            "| `h11` | HTTP",
            "| `left-pad` | Padding | MIT | 2026-11-12 |\n| `h11` | HTTP",
            "row left-pad is not a direct dependency",
        ),
    ],
)
def test_a_wrong_dependency_row_is_refused(
    project: Path, old: str, new: str, expected: str
) -> None:
    assert old in DEPENDENCIES
    write(project, "docs/dependencies.md", DEPENDENCIES.replace(old, new))
    assert expected in problems(gates.dependency_record(project))


@pytest.mark.req("PK-SEC-011")
def test_the_license_review_covers_the_locked_closure(project: Path) -> None:
    result = gates.license_review(project)
    assert result.outcome == gates.PASS, result.problems
    assert result.evidence["closure"] == {
        "attrs": "26.1.0",
        "h11": "0.16.0",
        "jsonschema": "4.26.0",
    }


@pytest.mark.req("PK-SEC-011")
def test_license_review_failures(project: Path) -> None:
    def review(change) -> str:
        data = json.loads(json.dumps(LICENSES))
        change(data)
        write(project, "tools/release/licenses.json", json.dumps(data))
        return problems(gates.license_review(project))

    assert "no review for attrs" in review(lambda d: d["packages"].pop("attrs"))
    assert "is not allowed" in review(
        lambda d: d["packages"]["attrs"].update(license="GPL-3.0-only")
    )
    assert "is not allowed" in review(
        lambda d: d["packages"]["attrs"].update(license="MIT OR GPL-3.0-only")
    )
    assert "not in the locked closure" in review(
        lambda d: d["packages"].update(extra=d["packages"]["attrs"])
    )
    write(project, "tools/release/licenses.json", json.dumps(LICENSES))
    installed = {"attrs": {"version": "26.1.0", "declared": "Apache-2.0"}}
    changed = problems(gates.license_review(project, installed))
    assert "declares 'Apache-2.0', reviewed 'MIT'" in changed
    unknown = {"left-pad": {"version": "1", "declared": "MIT"}}
    assert "left-pad is not in the locked closure" in problems(
        gates.license_review(project, unknown)
    )


@pytest.mark.req("PK-ARCH-013")
def test_generator_drift_is_refused(project: Path) -> None:
    assert gates.generator_check(project).outcome == gates.PASS
    write(
        project,
        "tools/generate.py",
        "import sys\nprint('ontology.gen.drift: x', file=sys.stderr)\n"
        "sys.exit(1)\n",
    )
    assert "ontology.gen.drift: x" in problems(gates.generator_check(project))


@pytest.mark.req("PK-ARCH-013")
def test_a_changed_frozen_specification_is_refused(project: Path) -> None:
    result = gates.spec_freeze(project)
    assert result.outcome == gates.PASS, result.problems
    assert result.evidence["files"] == 1
    write(project, "docs/specs/cli/v1/requirements.md", "edited\n")
    assert "differs from its digest" in problems(gates.spec_freeze(project))
    (project / "docs/specs/cli/v1/requirements.md").unlink()
    assert "is missing" in problems(gates.spec_freeze(project))


def _edit_frozen(project: Path, text: str) -> None:
    """Change a frozen file and its digest together, as one commit."""
    import hashlib

    digest = hashlib.sha256(text.encode()).hexdigest()
    write(project, "docs/specs/cli/v1/requirements.md", text)
    write(
        project,
        "docs/specs/cli/v1/FREEZE.sha256",
        f"{digest}  requirements.md\n",
    )
    commit(project, "edit a frozen specification")


@pytest.mark.req("PK-ARCH-013", "PK-REL-001")
def test_v108_a_frozen_file_edited_with_its_digest_is_refused(
    project: Path,
) -> None:
    """PK1-P8 verification round 1, V1-08: the digest file is no
    proof of its own; the freeze tag fixes the frozen version."""
    passed = gates.spec_freeze(project)
    assert passed.outcome == gates.PASS, passed.problems
    tagged = git(project, "rev-parse", "spec/cli/v1^{commit}").strip()
    assert passed.evidence["tags"] == {"spec/cli/v1": tagged}
    _edit_frozen(project, "frozen\nPK-CLI-999: one more requirement\n")
    assert gates.source_identity(project).outcome == gates.PASS
    found = problems(gates.spec_freeze(project))
    assert "differs from its digest" not in found
    assert (
        "frozen file docs/specs/cli/v1/requirements.md differs from the "
        "tree of tag spec/cli/v1" in found
    )
    assert (
        "docs/specs/cli/v1/FREEZE.sha256 differs from the tree of tag" in found
    )


@pytest.mark.req("PK-ARCH-013")
def test_v108_added_and_removed_frozen_files_are_refused(
    project: Path,
) -> None:
    write(project, "docs/specs/cli/v1/schemas/new.schema.json", "{}\n")
    commit(project, "add a file to a frozen specification")
    found = problems(gates.spec_freeze(project))
    assert "docs/specs/cli/v1/schemas/new.schema.json is not in tag" in found
    git(project, "rm", "-q", "docs/specs/cli/v1/schemas/new.schema.json")
    git(
        project,
        "mv",
        "docs/specs/cli/v1/requirements.md",
        "docs/specs/cli/v1/r.md",
    )
    write(
        project,
        "docs/specs/cli/v1/FREEZE.sha256",
        (project / "docs/specs/cli/v1/FREEZE.sha256")
        .read_text("utf-8")
        .replace("requirements.md", "r.md"),
    )
    commit(project, "rename a frozen file")
    found = problems(gates.spec_freeze(project))
    assert (
        "docs/specs/cli/v1/requirements.md of tag spec/cli/v1 is missing"
        in found
    )
    assert "docs/specs/cli/v1/r.md is not in tag spec/cli/v1" in found


@pytest.mark.req("PK-ARCH-013")
def test_a_tag_made_before_the_move_still_fixes_the_version(
    project: Path,
) -> None:
    """Company rule MIG-003: freeze tags older than the move to
    ``docs/specs/`` hold the version at ``spec/<slug>/v<N>/``."""
    git(project, "mv", "docs/specs", "spec")
    commit(project, "the former layout")
    git(project, "tag", "-f", "-a", "spec/cli/v1", "-m", "freeze cli v1")
    (project / "docs").mkdir(exist_ok=True)
    git(project, "mv", "spec", "docs/specs")
    commit(project, "move specifications to docs/specs")
    passed = gates.spec_freeze(project)
    assert passed.outcome == gates.PASS, passed.problems
    assert list(passed.evidence["tags"]) == ["spec/cli/v1"]
    _edit_frozen(project, "frozen\nPK-CLI-999: one more requirement\n")
    found = problems(gates.spec_freeze(project))
    assert (
        "frozen file docs/specs/cli/v1/requirements.md differs from the "
        "tree of tag spec/cli/v1" in found
    )


@pytest.mark.req("PK-ARCH-013")
def test_v108_a_missing_freeze_tag_fails_closed(project: Path) -> None:
    git(project, "tag", "-d", "spec/cli/v1")
    found = problems(gates.spec_freeze(project))
    assert "tag spec/cli/v1 is missing in this repository" in found
    # A branch of that name is no tag.
    git(project, "branch", "spec/cli/v1")
    assert "tag spec/cli/v1 is missing" in problems(gates.spec_freeze(project))


@pytest.mark.req("PK-ARCH-013")
def test_v108_a_frozen_version_without_a_digest_file_is_refused(
    project: Path,
) -> None:
    """A tagged version cannot leave the gate by dropping its file."""
    git(project, "rm", "-q", "docs/specs/cli/v1/FREEZE.sha256")
    commit(project, "drop the digest file")
    found = problems(gates.spec_freeze(project))
    assert (
        "docs/specs/cli/v1/FREEZE.sha256 of tag spec/cli/v1 is missing" in found
    )


AB, CD = "ab" * 32, "cd" * 32
INDEX = {
    "attrs": {"attrs-26.1.0.tar.gz": AB, "attrs-26.1.0-py3-none-any.whl": CD},
    "h11": {"h11-0.16.0.tar.gz": AB},
    "jsonschema": {"jsonschema-4.26.0.tar.gz": AB},
    "hatchling": {"hatchling-1.33.0-py3-none-any.whl": CD},
    "bandit": {"bandit-1.9.4-py3-none-any.whl": CD},
}


def fake_index(files: dict = INDEX):
    asked = []

    def index(registry: str, name: str) -> dict[str, str]:
        asked.append((registry, name))
        return files[name]

    index.asked = asked
    return index


@pytest.mark.req("PK-SEC-011", "PK-SEC-031")
def test_v109_locked_digests_that_the_index_has_pass(project: Path) -> None:
    index = fake_index()
    result = gates.locked_digests(project, index)
    assert result.outcome == gates.PASS, result.problems
    assert result.id == "locked-digests"
    assert result.evidence == {
        "registry": "https://pypi.org/simple",
        "lockedFiles": 3,
        "requirementDigests": 2,
        "projects": ["attrs", "bandit", "h11", "hatchling", "jsonschema"],
    }
    assert sorted(index.asked) == [
        ("https://pypi.org/simple", name)
        for name in result.evidence["projects"]
    ]


@pytest.mark.req("PK-SEC-011", "PK-SEC-031")
def test_v109_a_false_digest_in_a_lock_copy_is_refused(project: Path) -> None:
    """PK1-P8 verification round 1, V1-09: one character of one digest
    of ``uv.lock``, of a file that this platform never installs."""
    text = (project / "uv.lock").read_text("utf-8")
    locked = f'h11-0.16.0.tar.gz", hash = "sha256:{AB}"'
    assert text.count(locked) == 1
    false = "0" + AB[1:]
    write(project, "uv.lock", text.replace(locked, locked.replace(AB, false)))
    commit(project, "a false digest")
    # Every gate that existed passes: the digest is well-formed.
    assert gates.immutable_inputs(project).outcome == gates.PASS
    found = problems(gates.locked_digests(project, fake_index()))
    assert found == (
        f"uv.lock: h11 0.16.0: h11-0.16.0.tar.gz is locked with sha256 "
        f"{false}; the index has {AB}"
    )


@pytest.mark.req("PK-SEC-011")
def test_v109_a_locked_file_that_the_index_lacks_is_refused(
    project: Path,
) -> None:
    files = {**INDEX, "attrs": {"attrs-26.1.0-py3-none-any.whl": CD}}
    found = problems(gates.locked_digests(project, fake_index(files)))
    assert found == (
        "uv.lock: attrs 26.1.0: the index does not list attrs-26.1.0.tar.gz"
    )


@pytest.mark.req("PK-SEC-011")
@pytest.mark.parametrize(
    "name",
    [
        "tools/release/build-constraints.txt",
        "tools/release/tools-requirements.txt",
    ],
)
def test_v109_a_false_digest_in_a_requirements_file_is_refused(
    project: Path, name: str
) -> None:
    text = (project / name).read_text("utf-8")
    write(project, name, text.replace(CD, "ef" * 32))
    found = problems(gates.locked_digests(project, fake_index()))
    assert f"{name}: " in found and "is a digest of no file of" in found
    assert "ef" * 32 in found


OLDER = "ef" * 32


@pytest.mark.req("PK-SEC-011")
@pytest.mark.parametrize(
    "name",
    [
        "tools/release/build-constraints.txt",
        "tools/release/tools-requirements.txt",
    ],
)
def test_v203_a_digest_of_another_version_is_refused(
    project: Path, name: str
) -> None:
    """PK1-P8 verification round 2, V2-03: the real digest of a file
    of another version of the pinned project (the verifier used the
    wheel of hatchling 1.27.0 under ``hatchling==1.33.0``)."""
    files = {
        **INDEX,
        "hatchling": {
            **INDEX["hatchling"],
            "hatchling-1.27.0-py3-none-any.whl": OLDER,
        },
        "bandit": {
            **INDEX["bandit"],
            "bandit-1.9.3-py3-none-any.whl": OLDER,
            "bandit-1.9.4.tar.gz": AB,
        },
    }
    assert gates.locked_digests(project, fake_index(files)).outcome == (
        gates.PASS
    )
    text = (project / name).read_text("utf-8")
    write(project, name, text.replace(CD, OLDER))
    found = problems(gates.locked_digests(project, fake_index(files)))
    pinned = "hatchling 1.33.0" if "constraints" in name else "bandit 1.9.4"
    assert found == (
        f"{name}: {pinned}: sha256 {OLDER} is a digest of no file of "
        f"{pinned.replace(' ', ' version ')} in the index"
    )


@pytest.mark.req("PK-SEC-011")
def test_v203_file_names_give_the_version() -> None:
    version = gates.file_version
    assert version("hatchling-1.33.0-py3-none-any.whl") == (
        "hatchling",
        "1.33.0",
    )
    assert version("pyyaml-6.0.3-cp312-cp312-manylinux_2_17_aarch64.whl") == (
        "pyyaml",
        "6.0.3",
    )
    assert version("PyYAML-6.0.3.tar.gz") == ("pyyaml", "6.0.3")
    assert version("zope.interface-7.0.zip") == ("zope-interface", "7.0")
    assert version("typing_extensions-4.16.0-1-py3-none-any.whl") == (
        "typing-extensions",
        "4.16.0",
    )
    assert version("readme.txt") is None


@pytest.mark.req("PK-SEC-011")
@pytest.mark.parametrize(
    "error", [OSError("no route"), ValueError("no JSON"), KeyError("files")]
)
def test_v109_an_index_that_cannot_be_read_fails_closed(
    project: Path, error: Exception
) -> None:
    def index(registry: str, name: str) -> dict[str, str]:
        if name == "h11":
            raise error
        return INDEX[name]

    found = problems(gates.locked_digests(project, index))
    assert "h11: the index https://pypi.org/simple cannot be read" in found
    assert "the locked digests of h11 are not verified" in found


@pytest.mark.req("PK-SEC-011")
def test_v109_an_unreadable_lock_fails_closed(project: Path) -> None:
    write(project, "uv.lock", "version = \n")
    run = build.Build(project, "3.12")
    run.check_lock_digests(fake_index())
    assert [(g.id, g.outcome) for g in run.gates] == [
        ("locked-digests", gates.FAIL)
    ]
    (project / "uv.lock").unlink()
    run = build.Build(project, "3.12")
    run.check_lock_digests(fake_index())
    assert run.ok is False


@pytest.mark.req("PK-SEC-011")
def test_v109_the_index_reader_asks_for_digests_over_https(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import io
    import urllib.request

    seen = []
    body = {
        "files": [
            {"filename": "a-1.tar.gz", "hashes": {"sha256": AB}},
            {"filename": "a-1-py3-none-any.whl", "hashes": {"md5": "x"}},
        ]
    }

    def opened(request, timeout):
        seen.append((request.full_url, request.get_header("Accept"), timeout))
        return io.BytesIO(json.dumps(body).encode())

    monkeypatch.setattr(urllib.request, "urlopen", opened)
    assert gates.index_files("https://pypi.org/simple", "a") == {
        "a-1.tar.gz": AB
    }
    assert seen == [
        (
            "https://pypi.org/simple/a/",
            "application/vnd.pypi.simple.v1+json",
            gates.INDEX_SECONDS,
        )
    ]
    with pytest.raises(ValueError):
        gates.index_files("http://pypi.org/simple", "a")
    with pytest.raises(ValueError):
        gates.index_files("https://pypi.org/simple", "../a")


@pytest.mark.req("PK-OUT-005")
def test_a_version_mismatch_is_refused(project: Path) -> None:
    assert gates.version_consistency(project).outcome == gates.PASS
    text = (project / "pyproject.toml").read_text("utf-8")
    write(project, "pyproject.toml", text.replace("1.0.0b1.dev0", "1.0.0b2"))
    found = problems(gates.version_consistency(project))
    assert "denotes '1.0.0-beta.2'" in found
    assert "uv.lock has the package at ['1.0.0b1.dev0']" in found


@pytest.mark.req("PK-OUT-005")
def test_stale_release_data_is_refused(project: Path) -> None:
    write(project, "src/processkit/_data/release.json", '{"release": "1.0.0"}')
    assert "has release '1.0.0'" in problems(gates.version_consistency(project))


@pytest.mark.parametrize(
    "version", ["1.0.0", "1.0.0b1", "1.0.0b1.dev0", "1.2.3rc4", "2.0.0a1"]
)
def test_the_version_mapping_equals_the_generator(version: str) -> None:
    assert gates.semver(version) == generate.semver_release(version)


def test_an_unsupported_version_has_no_release() -> None:
    assert gates.semver("1.0") is None
    assert gates.semver("1.0.0.post1") is None


@pytest.mark.req("PK-SEC-012")
def test_the_security_policy_gate(project: Path) -> None:
    assert gates.security_policy(project).outcome == gates.PASS
    advisory = "GHSA-abcd-1234-wxyz"
    write(
        project,
        "tools/release/advisories.json",
        json.dumps({"advisories": [advisory]}),
    )
    commit(project)
    found = problems(gates.security_policy(project))
    assert f"no test names advisory {advisory}" in found
    write(project, "tests/unit/test_x.py", f'"""Regression {advisory}."""\n')
    commit(project)
    assert gates.security_policy(project).outcome == gates.PASS
    write(project, "SECURITY.md", "# Security\n\nOpen a public issue.\n")
    assert "no private reporting channel" in problems(
        gates.security_policy(project)
    )


def test_hashed_requirements_are_parsed() -> None:
    text = (
        "# comment\n"
        "a-b==1.0 ; python_version < '3.13' \\\n"
        "    --hash=sha256:" + "0" * 64 + " \\\n"
        "    --hash=sha256:" + "1" * 64 + "\n"
        "    # via x\n"
        "C_d==2.0\n"
        "e>=3\n"
    )
    entries, unpinned = gates.parse_requirements(text)
    assert entries["a-b"] == {"version": "1.0", "hashes": ["0" * 64, "1" * 64]}
    assert entries["c-d"] == {"version": "2.0", "hashes": []}
    assert unpinned == ["e>=3"]


def test_the_lock_fixture_is_valid_toml() -> None:
    import tomllib

    assert len(tomllib.loads(LOCK)["package"]) == 4


@pytest.mark.req("PK-REL-001")
def test_check_only_reports_every_failing_source_gate(
    project: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write(project, "untracked.txt", "x\n")
    write(project, "docs/specs/cli/v1/requirements.md", "edited\n")
    run = build.Build(project, "3.12")
    assert run.check_source() is False
    failed = {g.id for g in run.gates if not g.ok}
    assert {"clean-tree", "spec-freeze"} <= failed
    record = run.record("check-only")
    assert record["result"] == "failed"
    assert record["signatures"]["present"] is False


@pytest.mark.req("PK-SEC-011")
@pytest.mark.parametrize(
    ("name", "pin"),
    [
        ("tools/release/build-constraints.txt", "hatchling==1.33.0"),
        ("tools/release/tools-requirements.txt", "bandit==1.9.4"),
    ],
)
@pytest.mark.parametrize("first", ["0" * 64, OLDER, CD])
def test_v307_a_project_pinned_twice_is_refused(
    project: Path, name: str, pin: str, first: str
) -> None:
    """PK1-P8 verification round 3, V3-07: a second line for the same
    project hid the digests of the first from the gate. Every line is
    checked, and the duplicate itself fails, also when both lines
    carry real digests."""
    text = (project / name).read_text("utf-8")
    write(project, name, f"{pin} \\\n    --hash=sha256:{first}\n{text}")
    commit(project, "pin twice")
    found = problems(gates.locked_digests(project, fake_index()))
    project_name = pin.split("==")[0]
    assert f"{name}: {project_name} is pinned on more than one line" in found
    false = f"sha256 {first} is a digest of no file of"
    assert (false in found) == (first != CD)
    assert f"{name}: {project_name} is pinned on more than one line" in (
        problems(gates.immutable_inputs(project))
    )


def test_v307_every_pinned_line_is_kept_in_order() -> None:
    text = (
        "a==1.0 \\\n    --hash=sha256:" + "0" * 64 + "\n"
        "b==2.0 --hash=sha256:" + "1" * 64 + "\n"
        "A==1.0 --hash=sha256:" + "2" * 64 + "\n"
    )
    pinned, unpinned = gates.requirement_lines(text)
    assert [(name, entry["hashes"]) for name, entry in pinned] == [
        ("a", ["0" * 64]),
        ("b", ["1" * 64]),
        ("a", ["2" * 64]),
    ]
    assert unpinned == []
    assert gates.duplicate_pins(pinned) == ["a"]
