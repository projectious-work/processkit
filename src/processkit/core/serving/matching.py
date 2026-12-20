"""Matching and ordering of ``get_context`` (PK-MCP-082 to -084;
``interfaces.yaml`` ``matching``). Pure: declared triggers, profiles,
labels, and paths only; no score, weight, or lexical signal exists
here (PK-MCP-034)."""

from __future__ import annotations

from collections.abc import Collection, Iterable, Sequence
from dataclasses import dataclass

from processkit.core.repository.itemset import Item
from processkit.core.serving.arguments import CONTEXT_KINDS, words
from processkit.core.serving.profiles import (
    STAR,
    Filter,
    declared_profiles,
    pin_partition,
    profile_filter,
)

TIERS = ("always-on", "profile", "path", "label", "trigger")
PROFILE = "profile"
REASON_PROFILE = "profile"
REASON_PIN = "pinned-profile"


@dataclass(frozen=True)
class Basis:
    """One match basis; ``value`` is absent for ``always-on``."""

    type: str
    value: str | None = None

    def to_json(self) -> dict[str, str]:
        if self.value is None:
            return {"type": self.type}
        return {"type": self.type, "value": self.value}


def bases(
    item: Item,
    profiles: Sequence[str] | None,
    task: Collection[str],
    paths: Iterable[str],
) -> tuple[Basis, ...]:
    """Every basis of ``item`` under the profile filter ``profiles``,
    ordered by tier, then by value."""
    found: list[Basis] = []
    valid = item.valid
    if valid and item.kind == "Standard" and item.spec.get("alwaysOn") is True:
        found.append(Basis("always-on"))
    declared = declared_profiles(item)
    if profiles and declared:
        if STAR in declared:
            found.append(Basis(PROFILE, STAR))
        found += [
            Basis(PROFILE, name) for name in set(declared) & set(profiles)
        ]
    source = item.path
    origin = (item.provenance or {}).get("origin") or {}
    if origin.get("upstream") is not None:
        # An inherited or overridden item never matches by path
        # (``matching.bases.path``, baseline N-29).
        paths = ()
    if any(source == path or source.startswith(path + "/") for path in paths):
        found.append(Basis("path", source))
    for key, value in item.labels.items():
        needed = words(value)
        if needed and needed <= set(task):
            found.append(Basis("label", f"{key}={value}"))
    triggers = item.spec.get("triggers") if valid else None
    for trigger in triggers if isinstance(triggers, list) else ():
        if not isinstance(trigger, str):
            continue
        needed = words(trigger)
        if needed and needed <= set(task):
            found.append(Basis("trigger", trigger))
    unique = {(TIERS.index(b.type), b.value or ""): b for b in found}
    return tuple(unique[key] for key in sorted(unique))


def order_key(item: Item, found: Sequence[Basis]) -> tuple:
    """Tier of the most shared basis, kind, namespace, name."""
    kind = item.kind or ""
    position = (
        CONTEXT_KINDS.index(kind)
        if kind in CONTEXT_KINDS
        else len(CONTEXT_KINDS)
    )
    tier = min(TIERS.index(basis.type) for basis in found)
    return (tier, position, kind, item.namespace, item.name or "")


@dataclass(frozen=True)
class Match:
    item: Item
    bases: tuple[Basis, ...]
    reason: str | None = None


@dataclass(frozen=True)
class Selection:
    """Entries and the exclusion report, each in result order."""

    filter: Filter
    entries: tuple[Match, ...]
    excluded: tuple[Match, ...]
    pin_excluded: tuple[Match, ...]


def select(
    items: Iterable[Item],
    pinned: Sequence[str],
    profiles: Sequence[str],
    task: Collection[str],
    paths: Sequence[str],
) -> Selection:
    """Select from ``items``, which the caller may read and whose kinds
    were requested. Access is applied before this function, so nothing
    here can count or order a hidden item (invariant I-18)."""
    chosen = profile_filter(pinned, profiles)
    parts = pin_partition(items, pinned, profiles)

    def ordered(found: list[Match]) -> tuple[Match, ...]:
        return tuple(sorted(found, key=lambda m: order_key(m.item, m.bases)))

    entries = []
    for item in parts.kept:
        found = bases(item, chosen.effective, task, paths)
        if found:
            entries.append(Match(item, found))
    by_pin = []
    for item in parts.pin_excluded:
        found = bases(item, chosen.unpinned, task, paths)
        if found:
            by_pin.append(Match(item, found, REASON_PIN))
    by_profile = []
    for item in parts.profile_excluded:
        found = tuple(
            basis
            for basis in bases(item, chosen.effective, task, paths)
            if basis.type != PROFILE
        )
        if found:
            by_profile.append(Match(item, found, REASON_PROFILE))
    return Selection(
        chosen, ordered(entries), ordered(by_profile), ordered(by_pin)
    )
