"""Shared harness for black-box acceptance tests.

Acceptance tests exercise public interfaces only: the ``processkit``
command line (and, from PK1-P3, MCP). They never import ``processkit``.
Each test names the requirement or journey IDs it verifies with
``@pytest.mark.req("PK-CLI-027", "cli/J3")``.

The command under test is ``python -m processkit`` of the current
interpreter, or the program named by ``PROCESSKIT_TEST_CMD`` (split on
whitespace), so release candidates can be tested from their artifacts.
"""

from __future__ import annotations

import json
import os
import shlex
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

import pytest


@dataclass(frozen=True)
class CliResult:
    """Outcome of one CLI invocation."""

    args: tuple[str, ...]
    returncode: int
    stdout: str
    stderr: str

    def json(self) -> dict:
        """Parse standard output as exactly one JSON document."""
        return json.loads(self.stdout)


def _base_command() -> list[str]:
    override = os.environ.get("PROCESSKIT_TEST_CMD")
    if override:
        return shlex.split(override)
    return [sys.executable, "-m", "processkit"]


def clean_env(home: Path, extra: dict[str, str] | None = None) -> dict:
    """Environment without ambient credentials or user configuration."""
    env = {
        "PATH": os.environ.get("PATH", ""),
        "HOME": str(home),
        "XDG_CONFIG_HOME": str(home / ".config"),
        "LANG": "C.UTF-8",
        "LC_ALL": "C.UTF-8",
        "GIT_CONFIG_GLOBAL": str(home / ".gitconfig"),
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_AUTHOR_NAME": "Test Author",
        "GIT_AUTHOR_EMAIL": "author@example.invalid",
        "GIT_COMMITTER_NAME": "Test Author",
        "GIT_COMMITTER_EMAIL": "author@example.invalid",
        "GIT_TERMINAL_PROMPT": "0",
    }
    for key in ("PYTHONPATH", "VIRTUAL_ENV", "SYSTEMROOT"):
        if key in os.environ:
            env[key] = os.environ[key]
    if extra:
        env.update(extra)
    return env


class Cli:
    """Runs the processkit CLI as a subprocess in a clean environment."""

    def __init__(self, home: Path) -> None:
        self.home = home

    def __call__(
        self,
        *args: str,
        cwd: Path | str,
        stdin: str | None = None,
        env: dict[str, str] | None = None,
        timeout: float = 60,
    ) -> CliResult:
        proc = subprocess.run(
            [*_base_command(), *args],
            cwd=str(cwd),
            input=stdin if stdin is not None else "",
            capture_output=True,
            text=True,
            env=clean_env(self.home, env),
            timeout=timeout,
            check=False,
        )
        return CliResult(tuple(args), proc.returncode, proc.stdout,
                         proc.stderr)


class Git:
    """Runs git in a clean environment (test setup only)."""

    def __init__(self, home: Path) -> None:
        self.home = home

    def __call__(self, *args: str, cwd: Path | str) -> str:
        proc = subprocess.run(
            ["git", *args],
            cwd=str(cwd),
            capture_output=True,
            text=True,
            env=clean_env(self.home),
            check=True,
        )
        return proc.stdout

    def init(self, path: Path) -> Path:
        """Create a Git working copy with one empty initial commit."""
        path.mkdir(parents=True, exist_ok=True)
        self("init", "-q", "-b", "main", cwd=path)
        self("commit", "-q", "--allow-empty", "-m", "initial", cwd=path)
        return path

    def commit_all(self, path: Path, message: str = "change") -> None:
        """Stage and commit every change in the working copy."""
        self("add", "-A", cwd=path)
        self("commit", "-q", "--allow-empty", "-m", message, cwd=path)


@pytest.fixture
def home(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """An empty, isolated home directory."""
    return tmp_path_factory.mktemp("home")


@pytest.fixture
def cli(home: Path) -> Cli:
    """The processkit CLI runner."""
    return Cli(home)


@pytest.fixture
def git(home: Path) -> Git:
    """A git runner for arranging test repositories."""
    return Git(home)


@pytest.fixture
def repo(tmp_path: Path, git: Git) -> Path:
    """An empty Git working copy with one initial commit."""
    return git.init(tmp_path / "repo")
