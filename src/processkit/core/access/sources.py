"""Rule sources with inheritance (PK-INH-030, -031, -060, -061;
baseline N-22): the served repository's own rules always count; the
rules of an upstream count only when the operator imports them."""

from __future__ import annotations

from collections.abc import Iterable

from processkit.core.access.model import Grant
from processkit.core.repository.itemset import Item


def admitted(grants: Iterable[Grant], imported: Iterable[str]) -> list[Grant]:
    """Grants of the served repository and of the imported lock
    entries, in the order given."""
    names = set(imported)
    return [
        grant
        for grant in grants
        if grant.source is None or grant.source in names
    ]


def restricted_by(item: Item) -> str | None:
    """The lock entry name of the repository that marks ``item``
    restricted, else None. An item the served repository marks itself
    is not restricted there (inheritance@v1 ``provenance``)."""
    provenance = item.provenance or {}
    if not provenance.get("restricted"):
        return None
    marking = provenance.get("restrictedBy")
    return marking if isinstance(marking, str) and marking else None
