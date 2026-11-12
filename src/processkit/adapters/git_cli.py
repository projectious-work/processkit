"""Read-only Git adapter (PK-STORE-040, PK-CLI-006, invariant I-10).

The only module that starts a process. It has no method that changes the
index, refs, HEAD, or configuration, and it adds no credential to the
arguments or the environment of Git.
"""

from __future__ import annotations

import os
import subprocess
from collections.abc import Sequence

from processkit.core.ports import (
    GitError,
    GitStatus,
    TrackedFile,
    UnmergedIndex,
)

_TIMEOUT_SECONDS = 60
# Bound of one index listing (PK1-P7 plan review, finding 16).
MAX_TRACKED = 1_000_000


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

    def tracked(self, root: str, prefix: str) -> tuple[TrackedFile, ...]:
        """``git ls-files -z --stage`` below ``prefix``; read-only."""
        out = self._run(
            root,
            "ls-files",
            "-z",
            "--stage",
            "--",
            f":(literal){prefix.rstrip('/')}/",
        )
        if out is None:
            raise GitError("git ls-files failed")
        entries = [entry for entry in out.split(b"\0") if entry]
        if len(entries) > MAX_TRACKED:
            raise GitError("the index holds too many entries")
        found: dict[str, TrackedFile] = {}
        unmerged: str | None = None
        for entry in entries:
            head, tab, name = entry.partition(b"\t")
            fields = head.split(b" ")
            if not tab or len(fields) != 3 or not name:
                if unmerged is not None:
                    raise UnmergedIndex(unmerged)
                raise GitError("git ls-files output does not parse")
            if fields[2] != b"0" and unmerged is None:
                unmerged = name.decode("utf-8", "backslashreplace")
            path = name.decode("utf-8", "surrogateescape")
            found.setdefault(
                path, TrackedFile(path, fields[0].decode("ascii", "replace"))
            )
        listed = tuple(sorted(found.values(), key=lambda item: item.path))
        if unmerged is not None:
            raise UnmergedIndex(unmerged, listed)
        return listed
