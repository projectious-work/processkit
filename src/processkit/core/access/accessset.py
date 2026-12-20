"""The access set of one request and its digest (PK-ACC-044;
``interfaces.yaml`` ``access_set``)."""

from __future__ import annotations

from collections.abc import Mapping

from processkit.core.kernel import jcs
from processkit.core.kernel.digest import sha256_digest

Row = tuple[str, str, str, str]
# One file of the effective item set: (upstream or None, path).
File = tuple[str | None, str]


def digest_of(rows: list[list[str]]) -> str:
    """``sha256:`` and the SHA-256 of the RFC 8785 form of the rows,
    sorted by code point of verb, kind, namespace, and name."""
    return sha256_digest(jcs.canonical_bytes(sorted(rows)))


class GrantedSet:
    """Every (verb, kind, namespace, name) a principal may read, each
    with the typed reference of its granting Binding. Immutable after
    creation; ``may`` is one lookup."""

    def __init__(
        self, granted: Mapping[Row, str], hidden: frozenset[File] = frozenset()
    ) -> None:
        self._granted = dict(granted)
        # Files that carry a granted identity but are themselves not
        # granted (duplicates of an identity with other labels).
        self.hidden = hidden
        self.digest = digest_of([list(row) for row in self._granted])

    def __len__(self) -> int:
        return len(self._granted)

    def rows(self) -> list[Row]:
        return sorted(self._granted)

    def may(self, verb: str, kind: str, namespace: str, name: str) -> bool:
        return (verb, kind, namespace, name) in self._granted

    def binding(
        self, verb: str, kind: str, namespace: str, name: str
    ) -> str | None:
        return self._granted.get((verb, kind, namespace, name))
