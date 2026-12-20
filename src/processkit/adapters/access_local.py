"""The ``local`` principal: get and list on every item (PK-ACC-046)."""

from __future__ import annotations

from collections.abc import Iterable, Sequence

from processkit.core.kernel import jcs
from processkit.core.kernel.digest import sha256_digest
from processkit.core.ports import AccessSet, ItemIdentity, Principal

VERBS = ("get", "list")
LOCAL = "local"


class _Rows:
    """An access set that allows exactly the rows of its digest."""

    def __init__(self, rows: list[list[str]]) -> None:
        self._rows = {tuple(row) for row in rows}
        self.digest = digest_of(rows)

    def may(self, verb: str, kind: str, namespace: str, name: str) -> bool:
        return (verb, kind, namespace, name) in self._rows

    def binding(
        self, verb: str, kind: str, namespace: str, name: str
    ) -> str | None:
        return None


def digest_of(rows: Iterable[list[str]]) -> str:
    """Digest of [verb, kind, namespace, name] rows (access-control@v1
    ``access_set.digest``)."""
    return sha256_digest(jcs.canonical_bytes(sorted(rows)))


class LocalAccess:
    """Allows both verbs on every item without evaluating Roles
    (PK-ACC-046). The set and its digest cover the same items: every
    item given, valid or not, so two different sets never share a
    digest."""

    def access_set(
        self,
        principal: Principal,
        items: Sequence[ItemIdentity],
        request_time: float | None = None,
        declared: Sequence[str] | None = None,
    ) -> AccessSet:
        if principal.authenticator != LOCAL:
            # Everything is allowed for the local principal only; any
            # other principal needs the rule policy (PK-ACC-046;
            # delta review DR-07).
            raise ValueError("the local policy serves only local")
        rows = [
            [verb, item.kind or "", item.namespace, item.name or ""]
            for item in items
            for verb in VERBS
        ]
        return _Rows(rows)
