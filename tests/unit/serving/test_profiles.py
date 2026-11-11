"""Profiles, the profile filter, and the pin partition (WP3-03)."""

from __future__ import annotations

import hashlib

import pytest

from fakes import repos, validating
from processkit.core.serving import profiles
from processkit.core.serving.profiles import (
    pin_partition,
    pin_reference,
    profile_filter,
    within,
)


def items() -> dict:
    snapshot = validating.snapshot(repos.governed())
    return {item.name: item for item in snapshot.served()}


def names(group) -> list[str]:
    return sorted(item.name for item in group)


@pytest.mark.req("PK-MCP-074")
def test_within() -> None:
    by_name = items()
    assert within(by_name["ticket-handling"], ["service"])  # none declared
    assert within(by_name["ticket-handling"], [])
    assert within(by_name["always-on"], ["anything"])  # *
    assert within(by_name["always-on"], [])
    assert within(by_name["release-rules"], ["documentation", "service"])
    assert not within(by_name["release-rules"], ["documentation"])
    assert not within(by_name["release-rules"], [])
    assert profiles.declared_profiles(by_name["doc-style"]) == (
        "documentation",
    )
    assert profiles.unknown(["service", "x", "a"], ["service"]) == ["a", "x"]


@pytest.mark.req("PK-MCP-076", "PK-MCP-053")
def test_profile_filter() -> None:
    assert profile_filter((), ()).effective is None
    assert profile_filter((), ["b", "a", "b"]).effective == ("a", "b")
    pin_only = profile_filter(["service"], ())
    assert pin_only.effective == ("service",) and pin_only.unpinned is None
    both = profile_filter(["a", "b"], ["b", "c"])
    assert both.effective == ("b",) and both.outside == ("c",)
    assert both.unpinned == ("b", "c") and both.pinned == ("a", "b")
    empty = profile_filter(["service"], ["documentation"])
    assert empty.effective == () and empty.outside == ("documentation",)
    by_name = items()
    assert empty.passes(by_name["always-on"])
    assert empty.passes(by_name["ticket-handling"])
    assert not empty.passes(by_name["doc-style"])
    assert not empty.passes(by_name["release-rules"])


@pytest.mark.req("PK-MCP-072")
def test_pin_reference_is_the_digest_of_the_sorted_array() -> None:
    expected = "sha256:" + hashlib.sha256(b'["service"]').hexdigest()
    assert pin_reference(["service"]) == expected
    assert pin_reference(["b", "a", "b"]) == (
        "sha256:" + hashlib.sha256(b'["a","b"]').hexdigest()
    )


@pytest.mark.req("PK-MCP-044", "PK-MCP-073", "PK-MCP-072")
def test_pin_partition_and_the_n04_corner() -> None:
    by_name = items()
    everything = list(by_name.values())
    unpinned = pin_partition(everything, (), ["service"])
    assert names(unpinned.profile_excluded) == ["doc-style"]
    assert not unpinned.pin_excluded
    nothing = pin_partition(everything, (), ())
    assert len(nothing.kept) == len(everything)
    pinned = pin_partition(everything, ["service"])
    assert names(pinned.pin_excluded) == ["doc-style"]
    assert not pinned.profile_excluded
    assert "doc-style" not in names(pinned.kept)
    # The caller's profiles also leave doc-style out: not only the pin.
    narrowed = pin_partition(everything, ["service"], ["service"])
    assert names(narrowed.profile_excluded) == ["doc-style"]
    assert not narrowed.pin_excluded
    # The caller asks for what the pin leaves out: only the pin does it.
    asked = pin_partition(everything, ["service"], ["documentation"])
    assert names(asked.pin_excluded) == ["doc-style"]
    assert names(asked.profile_excluded) == ["release-rules"]
    # An item within the pin by a profile the caller did not ask for is
    # left out by the caller's filter, not by the pin.
    both = pin_partition(
        [by_name["release-rules"], by_name["doc-style"]],
        ["service", "documentation"],
        ["documentation"],
    )
    assert names(both.kept) == ["doc-style"]
    assert names(both.profile_excluded) == ["release-rules"]
