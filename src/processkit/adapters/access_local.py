"""The ``local`` principal: get and list on every item (PK-ACC-046)."""

from __future__ import annotations

from collections.abc import Iterable

from processkit.core.kernel import jcs
from processkit.core.kernel.digest import sha256_digest
from processkit.core.ports import AccessSet, ItemIdentity, Principal

VERBS = ("get", "list")


class _Everything:
    """The access set of the local principal."""

    def __init__(self, digest: str) -> None:
        self.digest = digest

    def may(self, verb: str, kind: str, namespace: str, name: str) -> bool:
        return verb in VERBS


def digest_of(rows: Iterable[list[str]]) -> str:
    """Digest of [verb, kind, namespace, name] rows (access-control@v1
    ``access_set.digest``)."""
    return sha256_digest(jcs.canonical_bytes(sorted(rows)))


class LocalAccess:
    """Allows both verbs on every item without evaluating Roles; the
    digest covers every valid item (``access_set.local_principal``)."""

    def access_set(
        self, principal: Principal, items: Iterable[ItemIdentity]
    ) -> AccessSet:
        rows = [
            [verb, item.kind, item.namespace, item.name]
            for item in items
            if item.valid
            for verb in VERBS
        ]
        return _Everything(digest_of(rows))
