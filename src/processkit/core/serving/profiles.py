"""Profiles: within, the profile filter, and the pin (PK-MCP-074,
PK-MCP-076, PK-MCP-072; baseline N-04, amendment F-07)."""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass

from processkit.core.kernel import jcs
from processkit.core.kernel.digest import sha256_digest
from processkit.core.repository.itemset import Item

STAR = "*"


def declared_profiles(item: Item) -> tuple[str, ...] | None:
    """``spec.applicability.profiles`` of a valid item, else None."""
    if not item.valid:
        return None
    declared = item.spec.get("applicability")
    if not isinstance(declared, dict):
        return None
    profiles = declared.get("profiles")
    if not isinstance(profiles, list):
        return None
    return tuple(name for name in profiles if isinstance(name, str))


def profiles_within(
    declared: Sequence[str] | None, profiles: Iterable[str]
) -> bool:
    """PK-MCP-074 for a declared profile list (None: not declared)."""
    if declared is None or STAR in declared:
        return True
    return bool(set(declared) & set(profiles))


def within(item: Item, profiles: Iterable[str]) -> bool:
    """Whether ``item`` is within a profile set (PK-MCP-074)."""
    return profiles_within(declared_profiles(item), profiles)


def unknown(profiles: Iterable[str], known: Iterable[str]) -> list[str]:
    """Profiles that are not known to the served instance, sorted."""
    return sorted(set(profiles) - set(known))


def pin_reference(pinned: Sequence[str]) -> str:
    """The stable reference of a pinned set (``pinning.reference``)."""
    return sha256_digest(jcs.canonical_bytes(sorted(set(pinned))))


@dataclass(frozen=True)
class Filter:
    """The profile filter of one call (PK-MCP-076).

    ``effective`` is F: None when no filter applies. ``unpinned`` is
    the filter the same call has on a server without a pin.
    ``outside`` are the caller's profiles that are not pinned."""

    effective: tuple[str, ...] | None
    unpinned: tuple[str, ...] | None
    pinned: tuple[str, ...]
    outside: tuple[str, ...]

    def passes(self, item: Item) -> bool:
        return self.effective is None or within(item, self.effective)


def profile_filter(pinned: Sequence[str], caller: Sequence[str]) -> Filter:
    """Combine the pin and the caller's ``profiles`` argument."""
    pinned = tuple(sorted(set(pinned)))
    given = tuple(sorted(set(caller)))
    unpinned = given or None
    if not pinned:
        return Filter(unpinned, unpinned, (), ())
    if not given:
        return Filter(pinned, None, pinned, ())
    inside = tuple(name for name in given if name in pinned)
    outside = tuple(name for name in given if name not in pinned)
    return Filter(inside, unpinned, pinned, outside)


@dataclass(frozen=True)
class Partition:
    """Items split by the profile filter, input order kept."""

    kept: tuple[Item, ...]
    pin_excluded: tuple[Item, ...]
    profile_excluded: tuple[Item, ...]


def pin_partition(
    items: Iterable[Item], pinned: Sequence[str], caller: Sequence[str] = ()
) -> Partition:
    """The one place that decides what a pin leaves out.

    ``kept`` passes the filter F. ``pin_excluded`` is what only the pin
    leaves out: it passes the filter of the same call without a pin and
    is outside the pinned set. Every other item that fails F is
    ``profile_excluded``."""
    chosen = profile_filter(pinned, caller)
    kept, by_pin, by_profile = [], [], []
    for item in items:
        if chosen.passes(item):
            kept.append(item)
        elif (
            chosen.pinned
            and not within(item, chosen.pinned)
            and (chosen.unpinned is None or within(item, chosen.unpinned))
        ):
            by_pin.append(item)
        else:
            by_profile.append(item)
    return Partition(tuple(kept), tuple(by_pin), tuple(by_profile))
