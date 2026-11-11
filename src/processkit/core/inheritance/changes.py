"""The change summary of two resolutions (PK-INH-020, -057, -058;
``results.lock_change_summary``; interim reading E-01, review F-11)."""

from __future__ import annotations

from typing import Any

from processkit.core.inheritance import provenance
from processkit.core.inheritance.declarations import typed_name
from processkit.core.inheritance.lockfile import Lock
from processkit.core.inheritance.resolve import Effective
from processkit.core.kernel import jcs

GROUPS = (
    ("added", "added"),
    ("changed", "changed"),
    ("removed", "removed"),
    ("newlyConflicting", "newly-conflicting"),
)


def empty() -> dict[str, Any]:
    return {
        "upstreams": [],
        "added": [],
        "changed": [],
        "removed": [],
        "newlyConflicting": [],
    }


def _view(effective: Effective | None) -> dict[str, bytes]:
    """Inherited items (after winners, before local items apply) by
    typed name; where no winner selects one candidate, the item is the
    set of all candidates. The value compares what PK-INH-057 names:
    the origin by source and path, the overrides whole, and the bytes
    of every source file."""
    if effective is None:
        return {}
    out: dict[str, bytes] = {}
    for identity, candidates in effective.inherited.items():
        rows = sorted(
            jcs.canonical_bytes(
                [
                    provenance.summary_key(candidate.framed),
                    candidate.item.file_pairs(),
                ]
            )
            for candidate in candidates
        )
        out[typed_name(identity)] = b"\n".join(rows)
    return out


def _conflicting(effective: Effective | None) -> set[str]:
    if effective is None:
        return set()
    return {typed_name(identity) for identity in effective.conflicting}


def upstream_rows(current: Lock, new: Lock) -> list[dict[str, Any]]:
    """Every entry the run adds, moves to another commit, or removes."""
    before = {entry.name: entry.commit for entry in current.entries}
    after = {entry.name: entry.commit for entry in new.entries}
    return [
        {
            "name": name,
            "previousCommit": before.get(name),
            "commit": after.get(name),
        }
        for name in sorted(set(before) | set(after))
        if before.get(name) != after.get(name)
    ]


def summary(
    current: Lock,
    new: Lock,
    before: Effective | None,
    after: Effective | None,
) -> dict[str, Any]:
    """The data of ``lock`` in the shape of ``lock-result.schema.json``.
    The four lists are sorted and are not disjoint: an item that only
    the new lock provides and that conflicts is added and newly
    conflicting (E-01)."""
    old, fresh = _view(before), _view(after)
    return {
        "upstreams": upstream_rows(current, new),
        "added": sorted(set(fresh) - set(old)),
        "changed": sorted(
            name for name in set(old) & set(fresh) if old[name] != fresh[name]
        ),
        "removed": sorted(set(old) - set(fresh)),
        "newlyConflicting": sorted(_conflicting(after) - _conflicting(before)),
    }


def lines(data: dict[str, Any]) -> list[str]:
    """One line per list entry, in group order, each group sorted."""
    return [
        f"{label} {name}" for member, label in GROUPS for name in data[member]
    ]
