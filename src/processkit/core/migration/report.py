"""``data`` of the envelope (``migrate-result.schema.json``;
PK-MIG-022, PK-MIG-026; reading E-04)."""

from __future__ import annotations

import re
from typing import Any

from processkit.core.migration.model import Analysis

_RELEASE = re.compile(r"v0\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\Z")


def data(analysis: Analysis) -> dict[str, Any]:
    """Exactly the members of the schema, every list in its order."""
    release = analysis.v0_release
    if release is not None and not _RELEASE.match(release):
        release = None
    items = []
    for item in sorted(analysis.items, key=lambda i: i.source.paths[0]):
        fields = {(entry.source, entry.target): entry for entry in item.fields}
        ordered = sorted(
            fields.values(),
            key=lambda e: (e.source, e.target is not None, e.target or ""),
        )
        items.append(
            {
                "sourceKind": item.source.kind,
                "sourceId": item.source.id,
                "sourcePaths": list(item.source.paths),
                "targetKind": item.target_kind,
                "targetName": item.target_name,
                "targetPaths": sorted(item.contents),
                "status": item.status,
                "fields": [entry.to_json() for entry in ordered],
            }
        )
    return {
        "mode": analysis.mode,
        "source": {"v0Release": release},
        "items": items,
        "untouched": [
            {"kind": kind, "count": count}
            for kind, count in sorted(analysis.untouched)
        ],
    }
