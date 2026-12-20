"""Listing: scope, selector, order, pages, cursor, cache key
(consumed rules of mcp-context-serving@v1: PK-MCP-060, -062, -063,
-083, -087; ``cache_key``)."""

from __future__ import annotations

import base64
import json
import re
from collections.abc import Mapping
from typing import Any

from processkit.core.kernel import jcs
from processkit.core.kernel.digest import sha256_digest
from processkit.core.ontology.kinds import KindTable
from processkit.core.ontology.selectors import Selector
from processkit.core.ports import AccessSet
from processkit.core.repository.itemset import Item, Snapshot
from processkit.core.serving.status import list_status
from processkit.core.serving.views import view

DEFAULT_LIMIT = 50
TOOL_CONTRACT = "mcp.processkit.projectious.work/v1"


class CursorError(Exception):
    """``stale`` tells an earlier generation from a foreign cursor."""

    def __init__(self, stale: bool) -> None:
        super().__init__("cursor")
        self.stale = stale


def select(
    snapshot: Snapshot,
    kind: str,
    namespace: str | None,
    selector: Selector,
    access: AccessSet,
) -> list[Item]:
    """Items of a kind in scope, ordered by namespace, then name."""
    found = [
        item
        for item in snapshot.served()
        if item.kind == kind
        and (namespace is None or item.namespace == namespace)
        and selector.matches(item.labels)
        and access.may("list", kind, item.namespace, item.name or "")
    ]
    return sorted(found, key=lambda item: (item.namespace, item.name))


def entry(
    item: Item, commit: str | None, kinds: KindTable, level: int = 0
) -> dict[str, Any]:
    """One entry (``context-result`` ``$defs/entry``) at a level."""
    info = kinds.get(item.kind or "")
    trusted = item.valid and info is not None and info.trust == "instruction"
    return {
        "ref": {
            "kind": item.kind,
            "namespace": item.namespace,
            "name": item.name,
        },
        "uri": f"processkit://{item.namespace}/{item.kind}/{item.name}",
        "trust": "instruction" if trusted else "reference",
        "item": view(item, level),
        "status": list_status(item, commit),
    }


def cache_key(
    release: str,
    tool: str,
    arguments: Mapping[str, Any],
    generation: str,
    access: str,
) -> str:
    """Cache key by the consumed preimage."""
    document = {
        "apiVersion": TOOL_CONTRACT,
        "release": release,
        "tool": tool,
        "arguments": dict(arguments),
        "generation": generation,
        "accessSetDigest": access,
    }
    return sha256_digest(jcs.canonical_bytes(document))


def _binding(arguments: Mapping[str, Any], access: str) -> str:
    bound = {k: v for k, v in arguments.items() if k not in ("limit", "cursor")}
    bound["accessSetDigest"] = access
    return sha256_digest(jcs.canonical_bytes(bound))[7:39]


_CURSOR = re.compile(r"[A-Za-z0-9_-]{1,512}")


def _encode(value: list[Any]) -> str:
    raw = json.dumps(value, separators=(",", ":"))
    return (
        base64.urlsafe_b64encode(raw.encode("ascii"))
        .decode("ascii")
        .rstrip("=")
    )


def encode_cursor(
    generation: str, arguments: Mapping[str, Any], access: str, position: int
) -> str:
    """Opaque cursor bound to generation, arguments, and access set."""
    return _encode([generation[7:39], _binding(arguments, access), position])


def decode_cursor(
    cursor: str, generation: str, arguments: Mapping[str, Any], access: str
) -> int:
    """Return the position of a cursor or raise ``CursorError``.

    Only the exact string ``encode_cursor`` gives is accepted: the
    form of the input schema, no padding, no other spelling of the
    same content (PK-MCP-063). The caller checks the position against
    the length of its result."""
    if not isinstance(cursor, str) or not _CURSOR.fullmatch(cursor):
        raise CursorError(False)
    try:
        padded = cursor + "=" * (-len(cursor) % 4)
        raw = base64.b64decode(padded.encode("ascii"), b"-_", validate=True)
        value = json.loads(raw)
        made, bound, position = value
    except (ValueError, TypeError):
        raise CursorError(False) from None
    if type(position) is not int or position < 1 or not isinstance(made, str):
        raise CursorError(False)
    if not isinstance(bound, str) or len(bound) != 32 or len(made) != 32:
        raise CursorError(False)
    if _encode([made, bound, position]) != cursor:
        raise CursorError(False)
    if made != generation[7:39]:
        raise CursorError(True)
    if bound != _binding(arguments, access):
        raise CursorError(False)
    return position
