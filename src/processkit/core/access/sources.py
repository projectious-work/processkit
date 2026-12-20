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


def importable(
    names: Iterable[object], declared: Iterable[str] | None
) -> tuple[str, ...]:
    """The import names that may be rule sources: lock entry names
    whose first segment is an upstream the served repository
    declares. The resolver follows an upstream's own lock entries
    only where that upstream declares them (inheritance@v1
    PK-INH-046), so a transitive name below a declared upstream is
    admitted by it; a direct lock entry that the served repository
    does not declare is never a rule source, although reads under an
    outdated lock still serve its items. Without the declared names
    nothing is imported (fail closed)."""
    if declared is None:
        return ()
    known = set(declared)
    return tuple(
        sorted(
            {
                name
                for name in names
                if isinstance(name, str) and name.split("/")[0] in known
            }
        )
    )


def restricted_by(item: Item) -> str | None:
    """The lock entry name of the repository that marks ``item``
    restricted, else None. An item the served repository marks itself
    is not restricted there (inheritance@v1 ``provenance``)."""
    provenance = item.provenance or {}
    if not provenance.get("restricted"):
        return None
    marking = provenance.get("restrictedBy")
    return marking if isinstance(marking, str) and marking else None
