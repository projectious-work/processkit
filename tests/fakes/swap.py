"""A racing writer made deterministic (PK1-P8 verification round 1,
V1-01 and V1-06).

``Swapper`` counts the file-system calls that a piece of code makes
below a repository root and the child processes it starts. Before call
number ``at`` it replaces one directory of the repository, the
ancestor, with a link to a directory outside the repository (``LINK``)
or takes it away (``GONE``), and with ``hold`` it puts the ancestor
back that many calls later, as a writer does that swaps to and fro. A
test first counts the calls of a run, then repeats the run once per
call number: the ancestor changes at every point at which a concurrent
writer could change it.
"""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

import pytest

LINK = "link"
GONE = "gone"
# Calls that name a path or a directory descriptor.
_CALLS = (
    "open",
    "mkdir",
    "lstat",
    "stat",
    "listdir",
    "scandir",
    "replace",
    "rename",
    "unlink",
    "rmdir",
    "readlink",
)


def snapshot(directory: Path) -> set[str]:
    """Every entry below ``directory``, links not followed."""
    found: set[str] = set()
    for base, dirs, files in os.walk(directory):
        for name in (*dirs, *files):
            found.add(os.path.relpath(os.path.join(base, name), directory))
    return found


class Swapper:
    def __init__(
        self,
        monkeypatch: pytest.MonkeyPatch,
        root: Path,
        ancestor: str,
        outside: Path,
        mode: str = LINK,
    ) -> None:
        self.root = root
        self.ancestor = root / ancestor
        self.away = root / (ancestor.replace("/", "_") + ".real")
        self.outside = outside
        self.mode = mode
        self.at: int | None = None
        self.hold: int | None = None
        self.count = 0
        self.swapped = False
        self._busy = False
        self._prefix = os.fspath(root) + os.sep
        for name in _CALLS:
            monkeypatch.setattr(os, name, self._wrap(getattr(os, name)))
        real = subprocess.Popen
        swapper = self

        class Popen(real):  # type: ignore[misc, valid-type]
            def __init__(self, *args, **kwargs) -> None:
                swapper.tick()
                super().__init__(*args, **kwargs)

        monkeypatch.setattr(subprocess, "Popen", Popen)

    # -- the mirror --------------------------------------------------
    def mirror(self) -> set[str]:
        """Make the outside directory a copy of the ancestor, so that
        every path that exists inside also exists behind the link."""
        self._busy = True
        try:
            shutil.rmtree(self.outside, ignore_errors=True)
            if self.outside.is_file() or self.outside.is_symlink():
                self.outside.unlink()
            if self.ancestor.is_file() and not self.ancestor.is_symlink():
                # A file is swapped too (PK1-P8 round 2, V2-01).
                shutil.copy2(self.ancestor, self.outside)
                return {""}
            if self.ancestor.is_dir():
                shutil.copytree(self.ancestor, self.outside, symlinks=True)
            else:
                self.outside.mkdir(parents=True)
            return snapshot(self.outside)
        finally:
            self._busy = False

    def arm(self, at: int | None, hold: int | None = None) -> None:
        self.at, self.hold, self.count, self.swapped = at, hold, 0, False

    def restore(self) -> None:
        """Put the ancestor back, as the racing writer does."""
        self._busy = True
        try:
            if self.ancestor.is_symlink():
                self.ancestor.unlink()
            if self.away.exists() and not self.ancestor.exists():
                self.away.rename(self.ancestor)
        finally:
            self._busy = False
        self.swapped = False

    # -- the calls ---------------------------------------------------
    def _relevant(self, args: tuple, kwargs: dict) -> bool:
        if kwargs.get("dir_fd") is not None:
            return True
        if kwargs.get("src_dir_fd") is not None:
            return True
        path = args[0] if args else kwargs.get("path")
        if isinstance(path, bytes):
            path = os.fsdecode(path)
        if isinstance(path, os.PathLike):
            path = os.fspath(path)
        if not isinstance(path, str):
            return False
        return path.startswith(self._prefix) or path.startswith("/proc/")

    def _wrap(self, real):
        def call(*args, **kwargs):
            if not self._busy and self._relevant(args, kwargs):
                self.tick()
            return real(*args, **kwargs)

        return call

    def tick(self) -> None:
        if self._busy:
            return
        self.count += 1
        if self.at is None:
            return
        if self.count == self.at and not self.swapped:
            self._busy = True
            try:
                real = self.ancestor.is_dir() or self.ancestor.is_file()
                if real and not self.ancestor.is_symlink():
                    self.ancestor.rename(self.away)
                    if self.mode == LINK:
                        self.ancestor.symlink_to(self.outside)
                    self.swapped = True
            finally:
                self._busy = False
        elif self.hold is not None and self.count == self.at + self.hold:
            was = self.swapped
            self.restore()
            self.swapped = was
