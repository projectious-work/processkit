"""Provenance values in the shape of ``provenance.schema.json``
(PK-INH-015, PK-INH-055, PK-INH-061, PK-INH-062; invariant I-34).

The only module that creates or changes provenance. Values are plain
mappings; every function returns a new one."""

from __future__ import annotations

import copy
from collections.abc import Mapping
from typing import Any

from processkit.core.kernel.sources import display

Provenance = dict[str, Any]


def location(
    upstream: str | None, source: str | None, commit: str | None, path: str
) -> dict[str, Any]:
    return {
        "upstream": upstream,
        "source": source,
        "commit": commit,
        "path": path,
    }


def local(commit: str | None, path: str) -> Provenance:
    """Provenance of an item of the repository that is being resolved:
    no entry name, no source, the commit of that repository."""
    return {
        "origin": location(None, None, commit, path),
        "overrides": [],
        "restricted": False,
    }


def overridden(
    inherited: Mapping[str, Any],
    declared_at: Mapping[str, Any],
    overrides: Mapping[str, Any],
    stale: bool,
) -> Provenance:
    """The inherited item's provenance with one more override record,
    so the list is in the order applied, nearest to the origin first.
    ``origin`` and the restricted mark stay the inherited item's."""
    made = copy.deepcopy(dict(inherited))
    made["overrides"].append(
        {
            "declaredAt": dict(declared_at),
            "upstream": overrides["upstream"],
            "name": overrides["name"],
            "version": overrides["version"],
            "reason": overrides["reason"],
            "effect": overrides["effect"],
            "stale": stale,
        }
    )
    return made


def _reframed(place: Mapping[str, Any], name: str, source: str, commit: str):
    if place["upstream"] is None:
        return location(name, source, commit, place["path"])
    return location(
        f"{name}/{place['upstream']}",
        place["source"],
        place["commit"],
        place["path"],
    )


def reframe(
    provenance: Mapping[str, Any], name: str, source: str, commit: str
) -> Provenance:
    """Move a provenance from the frame of an upstream into the frame
    of the repository that declares it as ``name``: entry names get
    the prefix, a null entry name becomes ``name`` with the entry's
    source and commit. Nothing else changes."""
    made: Provenance = {
        "origin": _reframed(provenance["origin"], name, source, commit),
        "overrides": [
            {
                **record,
                "declaredAt": _reframed(
                    record["declaredAt"], name, source, commit
                ),
            }
            for record in provenance["overrides"]
        ],
        "restricted": provenance["restricted"],
    }
    if provenance["restricted"]:
        by = provenance.get("restrictedBy")
        made["restrictedBy"] = f"{name}/{by}" if by else name
    return made


def restrict(provenance: Mapping[str, Any]) -> Provenance:
    """Mark an item restricted in the repository that marks it. The
    entry name of that repository is filled in by ``reframe``; a mark
    made nearer to the origin is kept (baseline N-18)."""
    made = copy.deepcopy(dict(provenance))
    made["restricted"] = True
    return made


def served(provenance: Mapping[str, Any]) -> Provenance:
    """The form a result carries. The serving repository has no lock
    entry name, so an item it marks itself is not restricted there."""
    made = copy.deepcopy(dict(provenance))
    if made["restricted"] and "restrictedBy" not in made:
        made["restricted"] = False
    # A query or fragment of a source may carry a token: never shown.
    places = [made["origin"], *(r["declaredAt"] for r in made["overrides"])]
    for place in places:
        if place["source"] is not None:
            place["source"] = display(place["source"])
    return made


def same(first: Mapping[str, Any], second: Mapping[str, Any]) -> bool:
    """Identical candidates (PK-INH-047): the same origin and the same
    overrides, compared in the providing upstream's own frame, before
    re-framing (interim reading E-03, review F-09)."""
    return (
        first["origin"] == second["origin"]
        and first["overrides"] == second["overrides"]
    )


def summary_key(provenance: Mapping[str, Any]) -> list[Any]:
    """What the change summary compares (PK-INH-057): the origin by
    source and path, the overrides whole (review F-11)."""
    origin = provenance["origin"]
    return [origin["source"], origin["path"], provenance["overrides"]]
