"""Resources and prompts: names, order, and pages (PK-MCP-023,
PK-MCP-067, PK-MCP-068; baseline N-12, N-13)."""

from __future__ import annotations

import re
from collections.abc import Iterable, Sequence
from typing import Any

from processkit.core.ontology.references import ROOT
from processkit.core.ports import AccessSet
from processkit.core.repository.itemset import Item
from processkit.core.serving import listing
from processkit.core.serving.arguments import CONTEXT_KINDS
from processkit.core.serving.profiles import within

HEALTH_URI = "processkit:health"
JSON_TYPE = "application/json"
PROMPT_KINDS = ("ProcessSpecification", "Skill")
_NAME = r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*"
_KIND = r"[A-Z][A-Za-z0-9]*"
_URI = re.compile(rf"processkit://({_NAME})/({_KIND})/({_NAME})")
_PROMPT = re.compile(rf"({_KIND})/(?:({_NAME})/)?({_NAME})")
_CURSOR = re.compile(r"[A-Za-z0-9_-]{1,512}")
MAX_URI = 1024


def uri_of(item: Item) -> str:
    return f"processkit://{item.namespace}/{item.kind}/{item.name}"


def parse_uri(uri: Any) -> tuple[str, str, str] | None:
    """(namespace, kind, name) of an item resource URI, else None."""
    if not isinstance(uri, str) or len(uri) > MAX_URI:
        return None
    found = _URI.fullmatch(uri)
    return (found[1], found[2], found[3]) if found else None


def prompt_name(item: Item) -> str:
    """The ontology@v1 reference form of a prompt (PK-MCP-068)."""
    if item.namespace == ROOT:
        return f"{item.kind}/{item.name}"
    return f"{item.kind}/{item.namespace}/{item.name}"


def parse_prompt(name: Any) -> tuple[str, str, str] | None:
    """(kind, namespace, name) of a prompt name, else None."""
    if not isinstance(name, str) or len(name) > MAX_URI:
        return None
    found = _PROMPT.fullmatch(name)
    if not found or found[1] not in PROMPT_KINDS or found[2] == ROOT:
        return None
    return (found[1], found[2] or ROOT, found[3])


def _order(item: Item) -> tuple:
    kind = item.kind or ""
    position = (
        CONTEXT_KINDS.index(kind)
        if kind in CONTEXT_KINDS
        else len(CONTEXT_KINDS)
    )
    return (position, kind, item.namespace, item.name or "")


def listed(
    items: Iterable[Item],
    access: AccessSet,
    pinned: Sequence[str],
    kinds: Sequence[str] | None = None,
) -> list[Item]:
    """Items the caller may list, within the pinned set, ordered by
    kind (``kind_tokens``, then other kinds by code point), namespace,
    and name. Access is applied first (invariant I-18)."""
    found = [
        item
        for item in items
        if (kinds is None or (item.kind in kinds and item.valid))
        and access.may("list", item.kind or "", item.namespace, item.name or "")
        and (not pinned or within(item, pinned))
    ]
    return sorted(found, key=_order)


def resource(item: Item) -> dict[str, Any]:
    """Descriptor of one item resource."""
    out: dict[str, Any] = {
        "uri": uri_of(item),
        "name": item.typed_name(),
        "mimeType": JSON_TYPE,
    }
    if item.valid:
        for member, key in (("title", "title"), ("description", "summary")):
            value = item.spec.get(key)
            if isinstance(value, str) and value:
                out[member] = value
    return out


def health_resource() -> dict[str, Any]:
    return {
        "uri": HEALTH_URI,
        "name": "health",
        "title": "Server health",
        "description": "Health state and checks of this server.",
        "mimeType": JSON_TYPE,
    }


def prompt(item: Item) -> dict[str, Any]:
    out: dict[str, Any] = {"name": prompt_name(item), "arguments": []}
    summary = item.spec.get("summary")
    if isinstance(summary, str) and summary:
        out["description"] = summary
    return out


def page(
    items: Sequence[Item],
    method: str,
    cursor: Any,
    size: int,
    generation: str,
    access: str,
    pinned: Sequence[str],
) -> tuple[list[Item], str | None, int]:
    """One page, the next cursor, and the position of the page. Cursors
    follow PK-MCP-063; raises ``listing.CursorError``."""
    arguments = {"method": method, "pinnedProfiles": sorted(pinned)}
    position = 0
    if cursor is not None:
        if not isinstance(cursor, str) or not _CURSOR.fullmatch(cursor):
            raise listing.CursorError(False)
        position = listing.decode_cursor(cursor, generation, arguments, access)
        if position >= len(items):
            raise listing.CursorError(False)
    following = position + size
    more = (
        listing.encode_cursor(generation, arguments, access, following)
        if following < len(items)
        else None
    )
    return list(items[position:following]), more, position
