"""Assembly of the ``get_context`` data and of the exclusion report
(``context-result.schema.json``; PK-MCP-044, -060, -072, -073)."""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from typing import Any

from processkit.core.ontology.kinds import KindTable
from processkit.core.repository.itemset import Item
from processkit.core.serving import listing
from processkit.core.serving.matching import (
    Match,
    Selection,
    order_key,
)
from processkit.core.serving.profiles import pin_reference


def ref(item: Item) -> dict[str, Any]:
    return {"kind": item.kind, "namespace": item.namespace, "name": item.name}


def excluded_report(
    always: Iterable[tuple[Item, str]],
    pin_excluded: Sequence[tuple[Item, str]],
    pinned: Sequence[str],
    pin_count: int,
    listed: bool,
) -> dict[str, Any]:
    """``$defs/excluded``: ``always`` and, when ``listed``, the
    pin-excluded items, in the order given; ``pinned`` exactly while
    profiles are pinned."""
    rows = list(always) + (list(pin_excluded) if listed else [])
    report: dict[str, Any] = {
        "items": [{"ref": ref(item), "reason": reason} for item, reason in rows]
    }
    if pinned:
        report["pinned"] = {
            "count": pin_count,
            "reference": pin_reference(pinned),
            "listed": listed,
        }
    return report


def context_data(
    selection: Selection,
    cache_key: str,
    level: int,
    listed: bool,
    commit: str | None,
    kinds: KindTable,
) -> dict[str, Any]:
    """The ``data`` of ``get_context``."""
    items = []
    for match in selection.entries:
        made = listing.entry(match.item, commit, kinds, level)
        made["basis"] = [basis.to_json() for basis in match.bases]
        items.append(made)
    shown: list[Match] = list(selection.excluded)
    if listed:
        shown += selection.pin_excluded
    shown.sort(key=lambda match: order_key(match.item, match.bases))
    effective = selection.filter.effective
    return {
        "cacheKey": cache_key,
        "level": level,
        "profileFilter": list(effective) if effective is not None else None,
        "items": items,
        "excluded": excluded_report(
            [(match.item, match.reason or "") for match in shown],
            (),
            selection.filter.pinned,
            len(selection.pin_excluded),
            listed,
        ),
    }
