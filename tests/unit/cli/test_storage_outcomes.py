"""Outcomes for repository paths that are links, special files, or gone
(PK-STORE-013, ``writes.precondition``, PK-CLI-008, PK-CLI-027; PK1-P8
verification round 3, V3-01, V3-02, V3-04, V3-05)."""

from __future__ import annotations

import io
import json
import os
from pathlib import Path

import pytest

from fakes import repos
from fakes.context import services
from fakes.gitrepo import git
from processkit.cli.main import main

S = services()
B = "https://schemas.projectious.work/processkit/v1/"
ENVELOPE = S.schemas.validator(B + "cli/result-envelope.schema.json")
MARK = "SECRET-OUTSIDE"


def run(*argv: str, cwd: Path) -> tuple[int, dict]:
    out, err = io.StringIO(), io.StringIO()
    previous = os.getcwd()
    os.chdir(cwd)
    try:
        code = main(
            [*argv, "-o", "json"],
            stdin=io.StringIO(""),
            stdout=out,
            stderr=err,
            environ={},
        )
    finally:
        os.chdir(previous)
    document = json.loads(out.getvalue())
    ENVELOPE.validate(document)
    assert MARK not in out.getvalue() + err.getvalue()
    return code, document


def codes(document: dict) -> list[str]:
    return [d["code"] for d in document["diagnostics"]]


def project(root: Path) -> None:
    """A committed repository with the Standard ``a``."""
    root.mkdir()
    git(root, "init", "-q", "-b", "main")
    assert run("init", "--governing", "--yes", cwd=root)[0] == 0
    (root / "context/standards").mkdir(parents=True)
    (root / "context/standards/a.json").write_text(
        repos.dumps(repos.standard("a")), encoding="utf-8"
    )
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "c")


def outside_standard(path: Path, name: str) -> str:
    document = repos.standard(name)
    document["spec"]["title"] = MARK
    text = repos.dumps(document)
    path.write_text(text, encoding="utf-8")
    return text


# -- V3-02: no create for a path that exists ----------------------------


@pytest.mark.req("PK-STORE-013", "PK-STORE-056")
def test_v302_apply_over_an_item_that_links_out(git_env: Path) -> None:
    """Before, the plan said ``create context/standards/a.json`` for
    the existing link (and earlier ``replace`` with the outside
    digest). Now the plan is refused before it is shown."""
    root = git_env / "work"
    project(root)
    target = root / "context/standards/a.json"
    target.unlink()
    outside_standard(git_env / "a.json", "a")
    target.symlink_to(git_env / "a.json")
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "link")
    drafts = git_env / "drafts"
    drafts.mkdir()
    (drafts / "a.json").write_text(
        repos.dumps(repos.standard("a")), encoding="utf-8"
    )
    for flag in ("--dry-run", "--yes"):
        code, document = run("apply", "-f", str(drafts), flag, cwd=root)
        assert codes(document) == ["storage.symlink-escape"], document
        assert code == 1 and "plan" not in document
        assert target.is_symlink()


@pytest.mark.req("PK-STORE-013", "PK-CLI-022")
def test_v302_init_with_a_gitignore_that_links_out(git_env: Path) -> None:
    root = git_env / "fresh"
    root.mkdir()
    git(root, "init", "-q", "-b", "main")
    (git_env / "ignored").write_text(f"# {MARK}\n", encoding="utf-8")
    (root / ".gitignore").symlink_to(git_env / "ignored")
    for flag in ("--dry-run", "--yes"):
        code, document = run("init", flag, cwd=root)
        assert codes(document) == ["storage.symlink-escape"], document
        assert document["diagnostics"][0]["file"] == ".gitignore"
        assert code == 1 and "plan" not in document
    assert not (root / "processkit.toml").exists()
    assert (git_env / "ignored").read_text("utf-8") == f"# {MARK}\n"


@pytest.mark.req("PK-STORE-022", "PK-STORE-056")
def test_v302_an_unreadable_target_is_no_create(git_env: Path) -> None:
    """A target that exists but cannot be read was planned as a
    ``create`` and replaced without the confirmation and the committed
    check that a ``replace`` needs."""
    if os.geteuid() == 0:
        pytest.skip("root reads a file of mode 000")
    root = git_env / "work"
    project(root)
    target = root / "context/standards/a.json"
    target.chmod(0)
    drafts = git_env / "drafts"
    drafts.mkdir()
    (drafts / "a.json").write_text(
        repos.dumps(repos.standard("a", title="Changed")), encoding="utf-8"
    )
    try:
        code, document = run("apply", "-f", str(drafts), "--yes", cwd=root)
    finally:
        target.chmod(0o644)
    assert "plan" not in document and code != 0, document
    assert codes(document) == ["cli.io-error"], document
    assert "Changed" not in target.read_text("utf-8")


# -- V3-04: a special processkit.lock -----------------------------------


@pytest.mark.req("PK-STORE-013", "PK-STORE-055")
@pytest.mark.parametrize(
    ("kind", "code", "exit_code"),
    [
        ("fifo", "storage.special-file", 1),
        ("directory", "cli.io-error", 3),
    ],
)
def test_v304_a_lock_that_is_no_regular_file(
    git_env: Path, kind: str, code: str, exit_code: int
) -> None:
    """A FIFO is a special file (``paths.rejected``), found in the
    repository: validation, exit 1 (was ``cli.io-error``, exit 3). A
    directory is no special file and stays ``cli.io-error``."""
    root = git_env / "work"
    project(root)
    lock = root / "processkit.lock"
    if kind == "fifo":
        os.mkfifo(lock)
    else:
        lock.mkdir()
    result, document = run("get", "std", "a", cwd=root)
    assert codes(document) == [code], document
    assert result == exit_code


# -- V3-05: processkit.toml vanishes after root selection ----------------


@pytest.mark.req("PK-CLI-008", "PK-CLI-027")
@pytest.mark.parametrize(
    "argv", [("validate",), ("get", "std", "a"), ("config", "view")]
)
def test_v305_a_config_that_vanished_after_root_selection(
    git_env: Path, monkeypatch, argv: tuple[str, ...]
) -> None:
    """Before, ``validate`` and ``get`` ended ``succeeded``, exit 0,
    data null, and no diagnostic."""
    from processkit.core.operations import context

    root = git_env / "work"
    project(root)
    real = context.read_project

    def vanished(ctx, **kwargs):
        (root / "processkit.toml").rename(git_env / "away.toml")
        try:
            return real(ctx, **kwargs)
        finally:
            (git_env / "away.toml").rename(root / "processkit.toml")

    monkeypatch.setattr(context, "read_project", vanished)
    code, document = run(*argv, cwd=root)
    assert "cli.root-not-found" in codes(document), document
    assert document["outcome"] == "failed"
    assert code == 3
