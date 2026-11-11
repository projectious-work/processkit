"""The ``local`` principal: get and list on every item (PK-ACC-046)."""

from __future__ import annotations


class LocalAccess:
    def readable(self, verb: str, kind: str, namespace: str, name: str) -> bool:
        return verb in ("get", "list")
