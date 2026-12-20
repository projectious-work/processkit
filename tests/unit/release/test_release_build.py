"""The release build end to end, on a copy of this repository.

These tests run ``uv build``, create environments, and query the
advisory database, so they are marked ``slow`` and are not part of the
default run::

    uv run pytest -q -m slow tests/unit/release
"""

from __future__ import annotations

import json
import shutil
import subprocess
import tarfile
import zipfile
from pathlib import Path

import pytest

from tools.release import artifact_env, build, gates

pytestmark = pytest.mark.slow

REPO = Path(__file__).resolve().parents[3]
SKIPPED = ("archive/", "docs-site/", "installer/", "docs/dev-notes/", "tests/")
ZEROS = "0" * 40
IDENTITY = ("-c", "user.name=Test", "-c", "user.email=test@example.invalid")


def git(cwd: Path, *args: str) -> str:
    done = subprocess.run(
        ["git", *IDENTITY, *args],
        cwd=cwd,
        check=True,
        capture_output=True,
        text=True,
    )
    return done.stdout.strip()


@pytest.fixture(scope="module")
def source(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """The working files of this repository, committed in a new one."""
    root = tmp_path_factory.mktemp("source") / "processkit"
    listed = subprocess.run(
        ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
        cwd=REPO,
        check=True,
        capture_output=True,
    ).stdout.decode("utf-8")
    for name in listed.split("\0"):
        origin = REPO / name
        if not name or name.startswith(SKIPPED) or not origin.is_file():
            continue
        target = root / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(origin, target)
    (root / "archive").mkdir()
    (root / "archive" / "old.md").write_text("retired\n", encoding="utf-8")
    git(root, "init", "-q", "-b", "main")
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "copy")
    # The freeze tags of the specifications, which the gate
    # ``spec-freeze`` compares the frozen versions with (V1-08).
    git(
        root,
        "fetch",
        "-q",
        "--no-tags",
        "--depth=1",
        str(REPO),
        "refs/tags/spec/*:refs/tags/spec/*",
    )
    return root


@pytest.fixture(scope="module")
def built(
    source: Path, tmp_path_factory: pytest.TempPathFactory
) -> tuple[Path, dict]:
    out = tmp_path_factory.mktemp("evidence")
    code, target = build.run(source, out, "3.12")
    assert target is not None
    record = json.loads((target / "build-record.json").read_text("utf-8"))
    failed = [g for g in record["gates"] if g["outcome"] not in ("pass",)]
    assert code == 0 and not failed, failed
    return target, record


def variant(
    source: Path, tmp_path: Path, name: str, old: str, new: str
) -> Path:
    clone = tmp_path / "clone"
    git(tmp_path, "clone", "-q", str(source), str(clone))
    text = (clone / name).read_text("utf-8")
    assert old in text
    (clone / name).write_text(text.replace(old, new, 1), encoding="utf-8")
    git(clone, "commit", "-q", "-am", "change")
    return clone


def failed_gates(target: Path) -> set[str]:
    assert target.name.endswith("-failed")
    assert sorted(p.name for p in target.iterdir()) == ["build-record.json"]
    record = json.loads((target / "build-record.json").read_text("utf-8"))
    assert record["result"] == "failed" and record["artifacts"] == []
    return {g["id"] for g in record["gates"] if g["outcome"] == "fail"}


@pytest.mark.req("PK-REL-001")
def test_the_build_passes_and_leaves_the_evidence(
    source: Path, built: tuple[Path, dict]
) -> None:
    target, record = built
    head = git(source, "rev-parse", "HEAD")
    assert target.name == head and target.parent.name == record["version"]
    assert record["result"] == "passed" and record["mode"] == "build"
    assert record["source"]["sourceCommit"] == head
    assert record["source"]["sourceTree"] == git(
        source, "rev-parse", "HEAD^{tree}"
    )
    assert record["signatures"]["present"] is False
    assert gates.verify_checksums(target) == []
    names = sorted(p.name for p in target.iterdir())
    version = record["version"]
    assert names == [
        "SHA256SUMS",
        "build-record.json",
        "logs",
        f"processkit-{version}-py3-none-any.whl",
        f"processkit-{version}.cdx.json",
        f"processkit-{version}.tar.gz",
        "requirements-base.txt",
        "requirements-server.txt",
    ]
    assert not list(target.glob("*.sig")) + list(target.glob("*.sigstore*"))
    assert git(source, "status", "--porcelain") == ""
    toolchain = record["toolchain"]
    assert toolchain["buildClosure"]["hatchling"] == "1.33.0"
    assert toolchain["uv"] and toolchain["git"] and toolchain["buildPython"]


@pytest.mark.req("PK-OUT-005", "PK-OUT-010")
def test_the_installed_wheel_reports_the_real_source_commit(
    source: Path, built: tuple[Path, dict]
) -> None:
    _, record = built
    version = record["installed"]["version"]
    assert version["sourceCommit"] == git(source, "rev-parse", "HEAD")
    assert version["sourceCommit"] != ZEROS
    assert version["release"] == record["release"]
    assert not (source / gates.STAMP).exists()


@pytest.mark.req("PK-REL-001")
def test_two_builds_of_one_commit_are_byte_identical(
    built: tuple[Path, dict],
) -> None:
    target, record = built
    gate = next(g for g in record["gates"] if g["id"] == "reproducible-build")
    assert gate["outcome"] == "pass"
    assert gate["evidence"]["first"] == gate["evidence"]["second"]
    for name, digest in gate["evidence"]["first"].items():
        assert gates.sha256_file(target / name) == digest


@pytest.mark.req("PK-PROD-002", "PK-CLI-047")
def test_the_artifacts_hold_the_package_and_nothing_else(
    built: tuple[Path, dict],
) -> None:
    target, record = built
    version = record["version"]
    prefix = f"processkit-{version}/"
    with tarfile.open(target / f"processkit-{version}.tar.gz") as archive:
        names = [n.removeprefix(prefix) for n in archive.getnames()]
    tops = {name.split("/")[0] for name in names}
    assert tops == {
        ".gitignore",
        "CHANGELOG.md",
        "LICENSE",
        "PKG-INFO",
        "docs",
        "pyproject.toml",
        "src",
        "tools",
        "uv.lock",
    }
    assert [n for n in names if n.startswith("docs/")] == [
        "docs/package-readme.md"
    ]
    assert not [n for n in names if n.startswith("src/context")]
    wheel = target / f"processkit-{version}-py3-none-any.whl"
    with zipfile.ZipFile(wheel) as archive:
        members = archive.namelist()
        metadata = archive.read(
            f"processkit-{version}.dist-info/METADATA"
        ).decode("utf-8")
    assert {name.split("/")[0] for name in members} == {
        "processkit",
        f"processkit-{version}.dist-info",
    }
    assert "processkit/_data/ontology-registry.json" in members
    assert "Status: prerelease." in metadata
    assert "v1.0.0-alpha" not in metadata


@pytest.mark.req("PK-REL-001")
def test_evidence_is_never_overwritten(
    source: Path, built: tuple[Path, dict]
) -> None:
    target, _ = built
    code, again = build.run(source, target.parents[1], "3.12")
    assert (code, again) == (1, None)


@pytest.mark.req("PK-REL-002")
def test_the_artifact_environments_run_the_installed_program(
    source: Path,
    built: tuple[Path, dict],
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    target, _ = built
    monkeypatch.setenv("PYTHONPATH", str(REPO / "src"))
    monkeypatch.setenv("VIRTUAL_ENV", str(REPO / ".venv"))
    work = tmp_path / "work"
    arguments = ["--artifacts", str(target), "--work", str(work)]
    assert artifact_env.main([*arguments, "--python", "3.12"]) == 0
    printed = capsys.readouterr().out
    document = json.loads((work / "artifact-envs.json").read_text("utf-8"))
    path = Path(document["minimalPath"])
    assert [p.name for p in path.iterdir()] == ["git"]
    assert f"PATH={path}" in printed
    head = git(source, "rev-parse", "HEAD")
    variants = {}
    for record in document["environments"]:
        variants[record["variant"]] = record
        assert f"PROCESSKIT_TEST_CMD={record['program']}" in printed
        assert Path(record["module"]).is_relative_to(work)
        assert "site-packages" in record["module"]
        assert record["smoke"]["version"]["sourceCommit"] == head
        assert record["smoke"]["outcomes"] == {
            "version": "succeeded",
            "init": "succeeded",
            "validate": "succeeded",
        }
    assert sorted(variants) == ["base", "server"]
    assert "cryptography" in variants["server"]["distributions"]
    assert "cryptography" not in variants["base"]["distributions"]
    assert "jsonschema" in variants["base"]["distributions"]


@pytest.mark.req("PK-REL-002")
def test_tampered_artifacts_get_no_environment(
    built: tuple[Path, dict],
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    target, record = built
    copy = tmp_path / "copy"
    shutil.copytree(target, copy)
    wheel = copy / f"processkit-{record['version']}-py3-none-any.whl"
    wheel.write_bytes(wheel.read_bytes() + b"x")
    arguments = ["--artifacts", str(copy), "--work", str(tmp_path / "work")]
    assert artifact_env.main([*arguments, "--python", "3.12"]) == 1
    assert "has another digest" in capsys.readouterr().err
    assert not (tmp_path / "work").exists()


@pytest.mark.req("PK-REL-001")
def test_a_dirty_tree_builds_nothing(source: Path, tmp_path: Path) -> None:
    extra = source / "untracked.txt"
    extra.write_text("x\n", encoding="utf-8")
    try:
        code, target = build.run(source, tmp_path / "out", "3.12")
    finally:
        extra.unlink()
    assert code == 1 and target is not None
    assert failed_gates(target) == {"clean-tree"}


@pytest.mark.req("PK-ARCH-013")
def test_generator_drift_builds_nothing(source: Path, tmp_path: Path) -> None:
    clone = variant(
        source,
        tmp_path,
        "src/processkit/_data/release.json",
        '"ontologyVersion": "1.0.0"',
        '"ontologyVersion": "1.0.1"',
    )
    code, target = build.run(clone, tmp_path / "out", "3.12")
    assert code == 1 and target is not None
    assert failed_gates(target) == {"generator-drift"}


@pytest.mark.req("PK-OUT-005")
def test_a_version_mismatch_builds_nothing(
    source: Path, tmp_path: Path
) -> None:
    clone = variant(
        source,
        tmp_path,
        "pyproject.toml",
        'version = "1.0.0b1.dev0"',
        'version = "1.0.0b1"',
    )
    code, target = build.run(clone, tmp_path / "out", "3.12")
    assert code == 1 and target is not None
    assert {"version-consistency", "lock-check"} <= failed_gates(target)


@pytest.mark.req("PK-ARCH-013", "PK-REL-001")
def test_v108_a_frozen_file_edited_with_its_digest_builds_nothing(
    source: Path, tmp_path: Path
) -> None:
    """PK1-P8 verification round 1, V1-08 (``attack.sh``): a
    requirement is appended to a frozen file and the new digest is
    written into ``FREEZE.sha256`` in the same commit."""
    import hashlib

    clone = tmp_path / "clone"
    git(tmp_path, "clone", "-q", str(source), str(clone))
    frozen = clone / "docs/specs/cli/v1/requirements.md"
    with frozen.open("a", encoding="utf-8") as handle:
        handle.write("\n- **PK-CLI-999:** one more requirement.\n")
    digest = hashlib.sha256(frozen.read_bytes()).hexdigest()
    freeze = clone / "docs/specs/cli/v1/FREEZE.sha256"
    lines = [
        f"{digest}  requirements.md"
        if line.endswith("  requirements.md")
        else line
        for line in freeze.read_text("utf-8").splitlines()
    ]
    freeze.write_text("\n".join(lines) + "\n", encoding="utf-8")
    git(clone, "commit", "-q", "-am", "edit a frozen specification")
    run = build.Build(clone, "3.12")
    assert run.check_source() is False
    (failed,) = [g for g in run.gates if not g.ok]
    assert failed.id == "spec-freeze"
    assert not any("its digest" in problem for problem in failed.problems)
    assert any("tree of tag spec/cli/v1" in p for p in failed.problems)
    code, target = build.run(clone, tmp_path / "out", "3.12")
    assert code == 1 and target is not None
    assert failed_gates(target) == {"spec-freeze"}


@pytest.mark.req("PK-ARCH-013")
def test_v108_a_checkout_without_the_freeze_tags_builds_nothing(
    source: Path, tmp_path: Path
) -> None:
    clone = tmp_path / "clone"
    git(tmp_path, "clone", "-q", "--no-tags", str(source), str(clone))
    code, target = build.run(clone, tmp_path / "out", "3.12")
    assert code == 1 and target is not None
    assert failed_gates(target) == {"spec-freeze"}
    record = json.loads((target / "build-record.json").read_text("utf-8"))
    (gate,) = [g for g in record["gates"] if g["id"] == "spec-freeze"]
    assert len(gate["problems"]) == 9
    assert all("is missing in this repository" in p for p in gate["problems"])


@pytest.mark.req("PK-SEC-011", "PK-SEC-031")
def test_v109_a_false_digest_in_the_lock_builds_nothing(
    source: Path, tmp_path: Path
) -> None:
    """PK1-P8 verification round 1, V1-09: one character of the
    digest of the source distribution of ``pyyaml``, a file that no
    environment of the build installs. Every source gate passes; the
    comparison with the index fails, and nothing is built, so no bill
    of materials and no export carries the digest."""
    import tomllib

    lock = tomllib.loads((source / "uv.lock").read_text("utf-8"))
    (package,) = [p for p in lock["package"] if p["name"] == "pyyaml"]
    digest = package["sdist"]["hash"].removeprefix("sha256:")
    false = ("0" if digest[0] != "0" else "1") + digest[1:]
    clone = variant(source, tmp_path, "uv.lock", digest, false)
    run = build.Build(clone, "3.12")
    assert run.check_source() is True
    code, target = build.run(clone, tmp_path / "out", "3.12")
    assert code == 1 and target is not None
    assert failed_gates(target) == {"locked-digests"}
    record = json.loads((target / "build-record.json").read_text("utf-8"))
    (gate,) = [g for g in record["gates"] if g["id"] == "locked-digests"]
    assert gate["problems"] == [
        f"uv.lock: pyyaml {package['version']}: pyyaml-{package['version']}"
        f".tar.gz is locked with sha256 {false}; the index has {digest}"
    ]


@pytest.mark.req("PK-SEC-011")
def test_v109_a_false_digest_of_an_installed_file_stops_the_install(
    built: tuple[Path, dict], tmp_path: Path
) -> None:
    """The artifact environments install with ``--require-hashes`` and
    the hashed export: a constraint whose digests are all false for a
    package that is installed creates no environment."""
    import re

    target, _ = built
    copy = tmp_path / "artifacts"
    shutil.copytree(target, copy)
    found = artifact_env.find_artifacts(copy)
    text = found["constraints"].read_text("utf-8")
    block = re.search(r"^attrs==.*?(?=^\S)", text, re.MULTILINE | re.DOTALL)
    assert block is not None
    false = re.sub(
        r"sha256:[0-9a-f]",
        lambda m: "sha256:" + "f0"[m[0][-1] == "f"],
        block[0],
    )
    constraints = tmp_path / "constraints.txt"
    constraints.write_text(text.replace(block[0], false), encoding="utf-8")
    with pytest.raises(artifact_env.ArtifactError) as caught:
        artifact_env.create(
            "3.12", "base", tmp_path / "envs", found["wheel"], constraints
        )
    assert "attrs" in str(caught.value) and "hash" in str(caught.value).lower()
