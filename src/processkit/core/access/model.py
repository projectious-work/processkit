"""The rule base of a served item set: access rules of Roles, grants
of ``grants-role`` Bindings, and the Container tree (PK-ACC-021,
-040, -041, -054; baseline N-21, N-22).

Everything is read from validated items. Whatever cannot be read as
the schemas state is left out, so a defect removes a grant and never
adds one (invariant I-37)."""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Any

from processkit.core.kernel.schemas import parse_date_time
from processkit.core.ontology.references import ROOT, parse_ref
from processkit.core.ontology.selectors import (
    Selector,
    SelectorError,
    parse_selector,
)
from processkit.core.repository.itemset import Item

VERBS = ("get", "list")
ROLE = "Role"
BINDING = "Binding"
CONTAINER = "Container"
GRANTS_ROLE = "grants-role"
USER = "User"
GROUP = "Group"
INVALID_SELECTOR = "ontology.invalid-selector"
_FRACTION = re.compile(r"\.(\d{1,9})(?=Z|z|[+-]\d{2}:\d{2}\Z)")


def typed_reference(kind: str, namespace: str, name: str) -> str:
    """``<Kind>/<name>`` in the root Container, else
    ``<Kind>/<namespace>/<name>`` (baseline N-21)."""
    if namespace == ROOT:
        return f"{kind}/{name}"
    return f"{kind}/{namespace}/{name}"


@dataclass(frozen=True)
class Rule:
    """One access rule of a Role; ``index`` is its place in
    ``spec.access``."""

    index: int
    kinds: frozenset[str]
    verbs: frozenset[str]
    names: frozenset[str] | None
    selector: Selector | None

    def covers(self, verb: str, kind: str) -> bool:
        return kind in self.kinds and verb in self.verbs

    def matches(
        self, verb: str, kind: str, name: str, labels: Mapping[str, str]
    ) -> bool:
        """PK-ACC-040: kind, verb, name where ``names`` is present,
        labels where ``selector`` is present."""
        if not self.covers(verb, kind):
            return False
        if self.names is not None and name not in self.names:
            return False
        return self.selector is None or self.selector.matches(labels)


@dataclass(frozen=True)
class Grant:
    """One valid ``grants-role`` Binding with the rules of its Role.
    ``source`` is the lock entry name of the repository that declares
    the Binding and the Role (None: the served repository)."""

    binding: str
    subject_kind: str
    subject_name: str
    role: str
    rules: tuple[Rule, ...]
    scope: str
    valid_from: float | None
    valid_until: float | None
    source: str | None

    def valid_at(self, time: float) -> bool:
        """``from <= t < until``; an absent bound does not limit."""
        if self.valid_from is not None and time < self.valid_from:
            return False
        return self.valid_until is None or time < self.valid_until


@dataclass(frozen=True)
class RuleBase:
    """Grants in the code-point order of their Binding reference, and
    for every Container the set of itself and its ancestors."""

    grants: tuple[Grant, ...]
    ancestors: Mapping[str, frozenset[str]]

    def scope_of(self, namespace: str) -> frozenset[str]:
        found = self.ancestors.get(namespace)
        return found if found is not None else frozenset({namespace, ROOT})

    def known(self, namespace: str) -> bool:
        return namespace in self.ancestors


def timestamp(value: Any) -> float | None:
    """Seconds since the epoch of an RFC 3339 timestamp with offset,
    fraction included; None when it is not one."""
    if not isinstance(value, str):
        return None
    parsed = parse_date_time(value)
    if parsed is None or parsed.tzinfo is None:
        return None
    fraction = _FRACTION.search(value)
    extra = float("0." + fraction.group(1)) if fraction else 0.0
    return parsed.timestamp() + extra


def _strings(value: Any) -> frozenset[str] | None:
    if not isinstance(value, list) or not value:
        return None
    if not all(isinstance(entry, str) for entry in value):
        return None
    return frozenset(value)


def _rule(index: int, raw: Any) -> Rule | None:
    if not isinstance(raw, dict):
        return None
    kinds = _strings(raw.get("kinds"))
    verbs = _strings(raw.get("verbs"))
    if kinds is None or verbs is None or not verbs <= set(VERBS):
        return None
    names = None
    if "names" in raw:
        names = _strings(raw["names"])
        if names is None:
            return None
    selector = None
    if "selector" in raw:
        if not isinstance(raw["selector"], str):
            return None
        try:
            selector = parse_selector(raw["selector"])
        except SelectorError:
            # Only this rule grants nothing (PK-ACC-054).
            return None
    return Rule(index, kinds, verbs, names, selector)


def _usable(item: Item, tolerated: tuple[str, ...] = ()) -> bool:
    """No error other than the tolerated codes, and not changed by a
    downstream override (baseline N-22)."""
    if any(
        made.is_error and made.code not in tolerated
        for made in item.diagnostics
    ):
        return False
    return not (item.provenance or {}).get("overrides")


def role_rules(item: Item) -> tuple[Rule, ...]:
    """The rules a Role yields: none when it has an error other than
    an invalid selector; a rule with an invalid selector is dropped."""
    if not _usable(item, (INVALID_SELECTOR,)):
        return ()
    raw = item.spec.get("access")
    if not isinstance(raw, list):
        return ()
    rules = (_rule(index, entry) for index, entry in enumerate(raw))
    return tuple(rule for rule in rules if rule is not None)


def _ancestors(items: Iterable[Item]) -> dict[str, frozenset[str]]:
    declared = {
        item.name: item
        for item in items
        if item.kind == CONTAINER and item.name
    }
    out: dict[str, frozenset[str]] = {ROOT: frozenset({ROOT})}
    for name in declared:
        chain = {name, ROOT}
        current = name
        while True:
            item = declared.get(current)
            # An invalid Container contributes no parent link.
            if item is None or not item.valid:
                break
            parent = item.spec.get("parent")
            if not isinstance(parent, str):
                break
            current = parent.removeprefix("Container/")
            if current in chain and current != ROOT:
                break
            chain.add(current)
            if current == ROOT:
                break
        out[name] = frozenset(chain)
    return out


def _grant(
    item: Item,
    roles: Mapping[tuple[str, str], tuple[Item, tuple[Rule, ...]]],
    known: Mapping[str, frozenset[str]],
) -> Grant | None:
    spec = item.spec
    if spec.get("relation") != GRANTS_ROLE or not _usable(item):
        return None
    subject = spec.get("subject")
    if not isinstance(subject, dict):
        return None
    subject_kind = subject.get("principal")
    subject_name = subject.get("name")
    if subject_kind not in (USER, GROUP) or not isinstance(subject_name, str):
        return None
    if not subject_name:
        return None
    target = parse_ref(spec.get("target"))  # type: ignore[arg-type]
    if target is None or target.kind != ROLE:
        return None
    found = roles.get((target.namespace or ROOT, target.name))
    if found is None:
        return None
    role, rules = found
    # A grant counts only when one repository declares both the
    # Binding and the Role (baseline N-22).
    if role.upstream != item.upstream or not rules:
        return None
    scope = parse_ref(spec.get("scope"))  # type: ignore[arg-type]
    if scope is None or scope.kind != CONTAINER or scope.namespace:
        return None
    if scope.name not in known:
        return None
    validity = spec.get("validity")
    start = end = None
    if validity is not None:
        if not isinstance(validity, dict):
            return None
        if "from" in validity:
            start = timestamp(validity["from"])
            if start is None:
                return None
        if "until" in validity:
            end = timestamp(validity["until"])
            if end is None:
                return None
        if start is not None and end is not None and start >= end:
            return None
    return Grant(
        binding=typed_reference(BINDING, item.namespace, item.name or ""),
        subject_kind=subject_kind,
        subject_name=subject_name,
        role=typed_reference(ROLE, role.namespace, role.name or ""),
        rules=rules,
        scope=scope.name,
        valid_from=start,
        valid_until=end,
        source=item.upstream,
    )


def build(items: Iterable[Item]) -> RuleBase:
    """The rule base of the served items of one snapshot."""
    served = [item for item in items if item.identified and not item.unserved]
    ancestors = _ancestors(served)
    roles = {
        (item.namespace, item.name or ""): (item, role_rules(item))
        for item in served
        if item.kind == ROLE
    }
    grants = []
    for item in served:
        if item.kind != BINDING:
            continue
        try:
            made = _grant(item, roles, ancestors)
        except Exception:  # noqa: BLE001 - a defect removes the grant
            made = None
        if made is not None:
            grants.append(made)
    grants.sort(key=lambda grant: grant.binding)
    return RuleBase(tuple(grants), ancestors)
