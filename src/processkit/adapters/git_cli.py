"""Read-only Git adapter (PK-STORE-040, PK-CLI-006, invariant I-10).

The only module that starts a process. It has no method that changes the
index, refs, HEAD, or configuration, and it adds no credential to the
arguments or the environment of Git.
"""

from __future__ import annotations

import os
import subprocess
from collections.abc import Sequence

from processkit.core.ports import GitError, GitStatus

_TIMEOUT_SECONDS = 60


class GitCli:
    """Runs ``git`` with an argument vector and no shell."""

    def __init__(self, executable: str = "git") -> None:
        self._executable = executable

    def _run(self, directory: str, *args: str) -> bytes | None:
        environment = dict(os.environ)
        environment["GIT_OPTIONAL_LOCKS"] = "0"
        environment["GIT_TERMINAL_PROMPT"] = "0"
        command = [
            self._executable,
            "--no-optional-locks",
            "-C",
            directory,
            *args,
        ]
        try:
            done = subprocess.run(  # noqa: S603
                command,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                env=environment,
                timeout=_TIMEOUT_SECONDS,
                check=False,
            )
        except (OSError, subprocess.SubprocessError):
            return None
        return done.stdout if done.returncode == 0 else None

    def toplevel(self, directory: str) -> str | None:
        out = self._run(directory, "rev-parse", "--show-toplevel")
        if out is None:
            return None
        text = out.decode("utf-8", "surrogateescape").rstrip("\n")
        return text or None

    def head_commit(self, root: str) -> str | None:
        out = self._run(root, "rev-parse", "--verify", "--quiet", "HEAD")
        if out is None:
            return None
        return out.decode("ascii", "replace").strip() or None

    def status(
        self, root: str, paths: Sequence[str] | None = None
    ) -> GitStatus:
        args = [
            "status",
            "--porcelain=v1",
            "-z",
            "--untracked-files=all",
            "--no-renames",
        ]
        if paths is not None:
            if not paths:
                return GitStatus(*(frozenset() for _ in range(4)))
            args.append("--ignored=matching")
            args += ["--", *[f":(literal){path}" for path in paths]]
        out = self._run(root, *args)
        if out is None:
            raise GitError("git status failed")
        untracked, staged, unstaged, ignored = set(), set(), set(), set()
        for entry in out.split(b"\0"):
            if not entry:
                continue
            if len(entry) < 4 or entry[2:3] != b" ":
                raise GitError("git status output does not parse")
            code = entry[:2].decode("ascii", "replace")
            if any(char not in " MADRCUT?!" for char in code):
                raise GitError("git status output does not parse")
            path = entry[3:].decode("utf-8", "surrogateescape")
            if code == "??":
                untracked.add(path)
            elif code == "!!":
                ignored.add(path)
            else:
                if code[0] != " ":
                    staged.add(path)
                if code[1] != " ":
                    unstaged.add(path)
        return GitStatus(
            frozenset(untracked),
            frozenset(staged),
            frozenset(unstaged),
            frozenset(ignored),
        )
