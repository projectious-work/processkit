"""Shared setup of the MCP golden-fixture and conformance tests."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from fakes.gitrepo import git
from fakes.mcpclient import write_repo

FIXTURES = Path(__file__).resolve().parents[2] / "fixtures" / "mcp"
VOLATILE = ("ttlMs", "cacheScope")


def governed_repository(root: Path) -> Path:
    """Commit the governed fixture repository (``fakes.repos.governed``)."""
    root.mkdir(parents=True, exist_ok=True)
    git(root, "init", "-q", "-b", "main")
    write_repo(root)
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "content")
    return root


def strip_volatile(result: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in result.items() if k not in VOLATILE}
