"""Change detection from file metadata and Git metadata (PK-MCP-092,
baseline N-17). No file content of the repository is read and no
process is started."""

from __future__ import annotations

import os
import time

from processkit.core.ports import Stamp

RACY_NANOSECONDS = 2_000_000_000
_HEAD_BYTES = 4096


def _meta(path: str) -> tuple[tuple[int, ...] | None, int]:
    try:
        found = os.lstat(path)
    except OSError:
        return None, 0
    state = (
        found.st_mode,
        found.st_size,
        found.st_mtime_ns,
        found.st_ctime_ns,
        found.st_ino,
        found.st_dev,
    )
    return state, max(found.st_mtime_ns, found.st_ctime_ns)


def _small(path: str) -> str | None:
    try:
        with open(path, "rb") as handle:
            return handle.read(_HEAD_BYTES).decode("utf-8", "replace").strip()
    except OSError:
        return None


class LocalProbe:
    """Stamps of the local filesystem. A file that changed within the
    last two seconds is ``racy``: a later edit of the same size could
    keep the same timestamps."""

    def stamp(self, path: str) -> Stamp:
        state, changed = _meta(path)
        return Stamp(state, self._racy(changed))

    @staticmethod
    def _racy(changed: int) -> bool:
        return changed > 0 and time.time_ns() - changed < RACY_NANOSECONDS

    def repository(self, root: str) -> Stamp:
        """HEAD, the reference it names, packed references, and the
        index, from metadata; ``HEAD`` itself is read (Git metadata)."""
        git_dir = os.path.join(root, ".git")
        pointer = _small(git_dir) if os.path.isfile(git_dir) else None
        if pointer and pointer.startswith("gitdir:"):
            git_dir = os.path.normpath(
                os.path.join(root, pointer[len("gitdir:") :].strip())
            )
        common = git_dir
        shared = _small(os.path.join(git_dir, "commondir"))
        if shared:
            common = os.path.normpath(os.path.join(git_dir, shared))
        head = _small(os.path.join(git_dir, "HEAD"))
        watched = [
            os.path.join(git_dir, "HEAD"),
            os.path.join(git_dir, "index"),
            os.path.join(common, "packed-refs"),
        ]
        if head and head.startswith("ref:"):
            name = head[len("ref:") :].strip()
            if ".." not in name.split("/") and not name.startswith("/"):
                watched.append(os.path.join(common, name))
        states = []
        racy = False
        for path in watched:
            state, changed = _meta(path)
            states.append(state)
            racy = racy or self._racy(changed)
        return Stamp((head, tuple(states)), racy)
