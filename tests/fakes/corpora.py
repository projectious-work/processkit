"""The golden corpora of the v0 migration as test input (read-only)."""

from __future__ import annotations

import json
from pathlib import Path

from fakes import FakeGit, MemoryFS

GOLDEN = Path(__file__).resolve().parents[1] / "golden" / "v0-migration"
NAMES = (
    "v0.8-flat",
    "v0.24-nested",
    "v0.28-v2",
    "unknown-fields",
    "manual-actions",
    "unsupported-release",
)
WITH_TREE = NAMES[:3]
IGNORED = "/private/"


def tree(name: str, part: str = "input") -> dict[str, bytes]:
    root = GOLDEN / name / part
    return {
        path.relative_to(root).as_posix(): path.read_bytes()
        for path in sorted(root.rglob("*"))
        if path.is_file()
    }


def golden_diagnostics(name: str) -> list[dict]:
    path = GOLDEN / name / "expected-diagnostics.json"
    return json.loads(path.read_text("utf-8"))


def shape(diagnostics) -> list[dict]:
    """Diagnostics of a result in the golden shape and order (N-26)."""
    out = []
    for made in diagnostics:
        entry = made if isinstance(made, dict) else made.to_json()
        out.append(
            {
                key: entry[key]
                for key in ("code", "severity", "file", "pointer")
                if key in entry
            }
        )
    return sorted(
        out,
        key=lambda e: (
            e.get("file", ""),
            e["code"],
            "pointer" in e,
            e.get("pointer", ""),
            e["severity"],
        ),
    )


def memory(name: str) -> tuple[MemoryFS, FakeGit]:
    """A corpus as a committed in-memory repository at ``/repo``; the
    ignored note is on disk and not in the index."""
    fs, git = MemoryFS("/repo"), FakeGit()
    for path, data in tree(name).items():
        fs.put(f"/repo/{path}", data)
        if IGNORED not in path:
            git.index[path] = "100644"
    return fs, git


def working_tree(fs: MemoryFS) -> dict[str, bytes]:
    return {
        path[len("/repo/") :]: data
        for path, data in fs.files.items()
        if path.startswith("/repo/")
    }


def commit(fs: MemoryFS, git: FakeGit) -> None:
    """Make the index equal to the working tree."""
    git.index = {
        path: "100644" for path in working_tree(fs) if IGNORED not in path
    }
