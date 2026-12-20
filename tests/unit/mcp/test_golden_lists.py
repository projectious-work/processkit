"""Golden fixtures of ``tools/list``, ``resources/list``, ``prompts/list``.

ANI-067: the list results are committed fixtures without the volatile
members ``ttlMs`` and ``cacheScope``; a change shows up in review as a
diff of ``tests/fixtures/mcp/*.json``.

Regenerate after an intended change::

    UPDATE_MCP_FIXTURES=1 uv run --no-sync pytest \
        tests/unit/mcp/test_golden_lists.py

then review and commit the diff.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest
from mcp_support import FIXTURES, VOLATILE, governed_repository, strip_volatile

from fakes.mcpclient import Client

METHODS = {
    "tools-list.json": ("tools/list", "tools"),
    "resources-list.json": ("resources/list", "resources"),
    "prompts-list.json": ("prompts/list", "prompts"),
}
UPDATE = os.environ.get("UPDATE_MCP_FIXTURES") == "1"


def render(document: dict) -> str:
    return json.dumps(document, indent=2, sort_keys=True) + "\n"


def listing(client: Client, method: str, member: str) -> dict:
    """All pages of a list method, joined into one result."""
    items: list = []
    first: dict | None = None
    cursor = None
    while True:
        reply = client.request(method, {"cursor": cursor} if cursor else {})
        assert "result" in reply, reply
        result = reply["result"]
        first = first or result
        items += result[member]
        cursor = result.get("nextCursor")
        if not cursor:
            break
    assert first is not None
    merged = strip_volatile(first)
    merged.pop("nextCursor", None)
    merged[member] = items
    return merged


@pytest.fixture()
def live(git_env: Path):
    root = governed_repository(git_env / "repo")
    client = Client(root, "--stdio")
    try:
        client.initialized = client.initialize()  # type: ignore[attr-defined]
        yield client
    finally:
        client.kill()


def test_the_server_offers_what_the_fixtures_cover(live: Client) -> None:
    result = live.initialized  # type: ignore[attr-defined]
    offered = set(result["capabilities"]) & {
        "tools",
        "resources",
        "prompts",
    }
    covered = {member for _, member in METHODS.values()}
    assert offered == covered, (
        f"the server advertises {sorted(offered)} but fixtures cover "
        f"{sorted(covered)}; add a golden fixture for every offered list "
        "method (ANI-067) in tests/fixtures/mcp/ and METHODS."
    )


@pytest.mark.parametrize("name", sorted(METHODS))
def test_list_result_equals_the_golden_fixture(live: Client, name: str) -> None:
    method, member = METHODS[name]
    actual = listing(live, method, member)
    assert not any(key in actual for key in VOLATILE)
    path = FIXTURES / name
    if UPDATE:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(render(actual), encoding="utf-8")
    assert path.exists(), (
        f"missing {path}; generate it with: UPDATE_MCP_FIXTURES=1 uv run "
        "--no-sync pytest tests/unit/mcp/test_golden_lists.py"
    )
    expected = json.loads(path.read_text(encoding="utf-8"))
    assert actual == expected, (
        f"the live {method} result differs from {path.name}. If the change "
        "is intended, regenerate with: UPDATE_MCP_FIXTURES=1 uv run "
        "--no-sync pytest tests/unit/mcp/test_golden_lists.py "
        "and review the diff of tests/fixtures/mcp/ in the pull request."
    )
    assert path.read_text(encoding="utf-8") == render(expected), (
        f"{path.name} is not in canonical form (indent 2, sorted keys, "
        "final newline); regenerate it."
    )
