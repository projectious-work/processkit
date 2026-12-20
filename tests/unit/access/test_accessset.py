"""The access set and its digest (PK-ACC-044, component-only part):
hand-computed RFC 8785 serializations for fixed sets."""

from __future__ import annotations

import hashlib

import pytest

from fakes import access as fixture
from fakes.access import ALICE, CI_BOT, NOW
from processkit.adapters.access_local import LocalAccess
from processkit.adapters.access_rules import RuleAccess
from processkit.core.access.accessset import GrantedSet, digest_of
from processkit.core.ports import Principal

CASES = [
    ({}, b"[]"),
    (
        {("get", "Standard", "engineering", "eng-std"): "Binding/b"},
        b'[["get","Standard","engineering","eng-std"]]',
    ),
    (
        {
            ("list", "Standard", "root", "b"): "Binding/b",
            ("get", "Standard", "root", "b"): "Binding/b",
            ("get", "Skill", "root", "été"): "Binding/a",
            ("get", "Standard", "engineering", "z"): "Binding/a",
        },
        (
            '[["get","Skill","root","été"],'
            '["get","Standard","engineering","z"],'
            '["get","Standard","root","b"],'
            '["list","Standard","root","b"]]'
        ).encode(),
    ),
]


@pytest.mark.req("PK-ACC-044")
@pytest.mark.parametrize(("granted", "serialized"), CASES)
def test_digest_of_fixed_sets(granted, serialized: bytes) -> None:
    expected = "sha256:" + hashlib.sha256(serialized).hexdigest()
    found = GrantedSet(granted)
    assert found.digest == expected
    assert digest_of([list(row) for row in reversed(list(granted))]) == expected
    for row, binding in granted.items():
        assert found.may(*row) and found.binding(*row) == binding
    assert not found.may("get", "Standard", "root", "missing")
    assert found.binding("list", "Skill", "root", "été") is None


@pytest.mark.req("PK-ACC-044", "PK-ACC-046")
def test_the_rule_policy_and_the_local_policy_share_the_formula() -> None:
    items = fixture.snapshot(fixture.common()).served()
    policy = RuleAccess()
    everything = LocalAccess().access_set(Principal("tester"), items)
    assert all(
        everything.may(verb, item.kind, item.namespace, item.name)
        for item in items
        for verb in ("get", "list")
    )
    alice = policy.access_set(ALICE, items, NOW)
    rows = [["get", "Standard", "engineering", "eng-std"]]
    rows.append(["list", "Standard", "engineering", "eng-std"])
    assert alice.digest == digest_of(rows)
    assert alice.digest != everything.digest
    # One rule base per item list; none per principal or request.
    policy.access_set(CI_BOT, items, NOW + 5)
    assert policy.builds == 1
    policy.access_set(ALICE, fixture.snapshot(fixture.common()).served(), NOW)
    assert policy.builds == 2


@pytest.mark.req("PK-ACC-046", "PK-ACC-020")
def test_the_rule_policy_fails_closed() -> None:
    """Review F-07: no local principal and no decision without the
    request time."""
    items = fixture.snapshot(fixture.common()).served()
    policy = RuleAccess()
    with pytest.raises(ValueError):
        policy.access_set(Principal("tester"), items, NOW)
    with pytest.raises(ValueError):
        policy.access_set(ALICE, items)


@pytest.mark.req("PK-ACC-044", "PK-ACC-043", "PK-MCP-080")
def test_equal_grants_share_one_set_and_nothing_else_does() -> None:
    """Review F-07: the memo of the rule policy is keyed by the grants
    that bind the principal at the request time, never by identity or
    time."""
    items = fixture.snapshot(fixture.common()).served()
    policy = RuleAccess()
    first = policy.access_set(ALICE, items, NOW)
    assert policy.access_set(ALICE, items, NOW + 30) is first
    twin = Principal("bob", ("engineering@example.com", "x"), "x509")
    assert policy.access_set(twin, items, NOW) is first
    other = policy.access_set(CI_BOT, items, NOW)
    assert other is not first and other.digest != first.digest
    nobody = policy.access_set(Principal("zed", (), "oidc"), items, NOW)
    assert len(nobody) == 0
    # After the Binding ends the principal gets another set.
    late = policy.access_set(ALICE, items, 4102444800.0)
    assert late is not first and len(late) == 0
    # A new item list starts a new memo.
    again = fixture.snapshot(fixture.common()).served()
    assert policy.access_set(ALICE, again, NOW) is not first
    assert policy.access_set(ALICE, again, NOW).digest == first.digest
