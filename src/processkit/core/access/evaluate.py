"""Authorization decisions (PK-ACC-020, -021, -043, -044; baseline
N-20 to N-22). Deny by default: a decision is ``allow`` only when a
grant allows it, and nothing here reads a clock."""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass

from processkit.core.access.accessset import File, GrantedSet, Row
from processkit.core.access.model import (
    GROUP,
    USER,
    VERBS,
    Grant,
    RuleBase,
)
from processkit.core.access.sources import (
    admitted,
    importable,
    restricted_by,
)
from processkit.core.ports import Principal
from processkit.core.repository.itemset import Item


@dataclass(frozen=True)
class Decision:
    """``allow`` with the granting Binding, its Role, and the lowest
    matching rule index; else ``deny`` with nothing."""

    allowed: bool
    binding: str | None = None
    role: str | None = None
    rule: int | None = None

    @property
    def outcome(self) -> str:
        return "allow" if self.allowed else "deny"


DENY = Decision(False)


def grants_of(
    base: RuleBase,
    principal: Principal,
    time: float,
    imported: Iterable[str] = (),
) -> list[Grant]:
    """The admitted grants that bind ``principal`` at ``time``: the
    subject is its user or one of its groups by exact string equality,
    and the time is within the validity. Order: by Binding reference."""
    groups = set(principal.groups)
    return [
        grant
        for grant in admitted(base.grants, imported)
        if grant.valid_at(time)
        and (
            (
                grant.subject_kind == USER
                and grant.subject_name == principal.user
            )
            or (grant.subject_kind == GROUP and grant.subject_name in groups)
        )
    ]


def bound_grants(
    base: RuleBase,
    principal: Principal,
    time: float,
    imports: Iterable[object],
    declared: Iterable[str] | None,
) -> list[Grant]:
    """The one assembly of rule sources and grants, for the shared
    server and for ``auth can-i`` alike (delta review DR-11):
    ``imports`` is the operator's import list, ``declared`` the
    upstream names the served repository declares. Without the
    declared names nothing is imported."""
    return grants_of(base, principal, time, importable(imports, declared))


def explain(
    base: RuleBase,
    items: Iterable[Item],
    principal: Principal,
    time: float,
    imports: Iterable[object],
    declared: Iterable[str] | None,
    verb: str,
    kind: str,
    namespace: str,
    name: str | None,
) -> Decision:
    """The decision for one request of ``principal``: with ``name``
    for the served item of that identity (``deny`` when there is
    none), without it on kind and verb alone (PK-ACC-047)."""
    grants = bound_grants(base, principal, time, imports, declared)
    if name is None:
        return decide_kind(grants, base, verb, kind, namespace)
    for item in items:
        if (
            item.identified
            and not item.unserved
            and item.key == (kind, namespace, name)
        ):
            return decide(grants, base, verb, item)
    return DENY


def _first(
    grants: Sequence[Grant], base: RuleBase, verb: str, item: Item
) -> Decision:
    scope = base.scope_of(item.namespace)
    kind = item.kind or ""
    name = item.name or ""
    labels = item.labels
    for grant in grants:
        if grant.scope not in scope:
            continue
        for rule in grant.rules:
            if rule.matches(verb, kind, name, labels):
                return Decision(True, grant.binding, grant.role, rule.index)
    return DENY


def decide(
    grants: Sequence[Grant], base: RuleBase, verb: str, item: Item
) -> Decision:
    """The decision for one served item. ``grants`` are those of the
    principal (``grants_of``). A restricted inherited item needs an
    allow from the marking repository's rules and one from the served
    repository's rules; the record names the latter (baseline N-22)."""
    if verb not in VERBS:
        return DENY
    marking = restricted_by(item)
    if marking is None:
        return _first(grants, base, verb, item)
    upstream = [grant for grant in grants if grant.source == marking]
    own = [grant for grant in grants if grant.source is None]
    if not _first(upstream, base, verb, item).allowed:
        return DENY
    return _first(own, base, verb, item)


def decide_kind(
    grants: Sequence[Grant],
    base: RuleBase,
    verb: str,
    kind: str,
    namespace: str,
) -> Decision:
    """``can-i`` without NAME: a rule matches on kind and verb alone,
    scoped against the Container ``namespace`` (PK-ACC-047)."""
    if verb not in VERBS:
        return DENY
    scope = base.scope_of(namespace)
    for grant in grants:
        if grant.scope not in scope:
            continue
        for rule in grant.rules:
            if rule.covers(verb, kind):
                return Decision(True, grant.binding, grant.role, rule.index)
    return DENY


def granted_rows(
    base: RuleBase, grants: Sequence[Grant], items: Iterable[Item]
) -> GrantedSet:
    """The access set that a list of grants gives over the items. It
    depends on the grants and the items only, never on who holds the
    grants.

    Only a defect of an item's own file removes its row: whether a
    kind is known, a name is taken, or a namespace exists is decided
    among the items a principal may read, never here (verification
    round 2, W-01). Where several files carry one identity, the row
    is granted when one of them is, and the files that are not are
    ``hidden``: they are no part of what the principal reads."""
    granted: dict[Row, str] = {}
    allowed: dict[tuple[str, str, str], set[File]] = {}
    refused: dict[tuple[str, str, str], set[File]] = {}
    if not grants:
        return GrantedSet(granted)
    for item in items:
        if not item.identified or getattr(item, "own_stop", False):
            continue
        key = (item.kind or "", item.namespace, item.name or "")
        any_verb = False
        for verb in VERBS:
            found = decide(grants, base, verb, item)
            if found.allowed and found.binding is not None:
                granted.setdefault((verb, *key), found.binding)
                any_verb = True
        path = getattr(item, "path", None)
        if path is not None:
            file = (getattr(item, "upstream", None), path)
            (allowed if any_verb else refused).setdefault(key, set()).add(file)
    hidden = frozenset(
        path
        for key, paths in refused.items()
        if key in allowed
        for path in paths
    )
    return GrantedSet(granted, hidden)


def access_set(
    base: RuleBase,
    principal: Principal,
    time: float,
    items: Iterable[Item],
    imported: Iterable[str] = (),
) -> GrantedSet:
    """Every row the principal may read at ``time`` over the served
    items, valid or not (baseline N-20)."""
    grants = grants_of(base, principal, time, imported)
    return granted_rows(base, grants, items)
