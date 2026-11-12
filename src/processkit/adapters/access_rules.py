"""The access policy of the shared server: Roles and Bindings of the
served snapshot (PK-ACC-020, PK-ACC-021). The only adapter over the
access evaluator, and the only policy the shared server wires."""

from __future__ import annotations

import threading
from collections.abc import Sequence
from typing import Any

from processkit.core.access import evaluate, model, sources
from processkit.core.ports import AccessSet, ItemIdentity, Principal

LOCAL = "local"
MAX_SETS = 1024


class RuleAccess:
    """Evaluates rules for non-local principals. The rule base is
    built once per served item list and holds nothing of a principal;
    ``imports`` are the lock entry names whose rules the operator
    imports (PK-INH-059)."""

    def __init__(self, imports: Sequence[str] = ()) -> None:
        self._imports = tuple(imports)
        self._lock = threading.Lock()
        self._items: tuple[Any, ...] = ()
        self._base: model.RuleBase | None = None
        self._sets: dict[tuple[str, ...], AccessSet] = {}
        self._sets_of: model.RuleBase | None = None
        self.builds = 0

    def rule_base(self, items: Sequence[Any]) -> model.RuleBase:
        """The rule base of ``items``, kept while the same item
        objects are served (one snapshot)."""
        with self._lock:
            known = self._items
            if (
                self._base is None
                or len(known) != len(items)
                or any(a is not b for a, b in zip(known, items, strict=True))
            ):
                self._base = model.build(items)
                self._items = tuple(items)
                self.builds += 1
            return self._base

    def access_set(
        self,
        principal: Principal,
        items: Sequence[ItemIdentity],
        request_time: float | None = None,
        declared: Sequence[str] | None = None,
    ) -> AccessSet:
        if principal.authenticator == LOCAL:
            # The local principal never reaches the evaluator
            # (PK-ACC-046); a shared server never has one.
            raise ValueError("the rule policy does not serve local")
        if request_time is None:
            raise ValueError("the rule policy needs the request time")
        base = self.rule_base(items)
        # Only entries below a declared upstream are rule sources.
        imports = sources.importable(self._imports, declared)
        grants = evaluate.grants_of(base, principal, request_time, imports)
        # The set is a function of the rule base and of the grants
        # that bind the principal at the request time, so equal grant
        # lists share one immutable set. The key holds no identity
        # and no time (review F-07; PK-ACC-043).
        key = tuple(grant.binding for grant in grants)
        with self._lock:
            if self._sets_of is not base:
                self._sets = {}
                self._sets_of = base
            found = self._sets.get(key)
        if found is None:
            found = evaluate.granted_rows(base, grants, items)
            with self._lock:
                if self._sets_of is base:
                    if len(self._sets) >= MAX_SETS:
                        self._sets.clear()
                    self._sets[key] = found
        return found
