"""Names of ``inheritance.import-access-rules`` against the lock
(PK-INH-059; baseline N-27). Nothing is imported before PK1-P5: this
module only checks the list and reports unknown entry names."""

from __future__ import annotations

from collections.abc import Iterable

from processkit.core.inheritance.lockfile import Lock
from processkit.core.kernel.diagnostics import Diagnostic, DiagnosticCatalog

KEY = "inheritance.import-access-rules"


def imported(names: Iterable[object], lock: Lock | None) -> tuple[str, ...]:
    """The listed entry names that the lock has, sorted (the rule
    sources PK1-P5 evaluates)."""
    known = {entry.name for entry in lock.entries} if lock else set()
    return tuple(
        sorted({n for n in names if isinstance(n, str) and n in known})
    )


def unknown(
    names: Iterable[object], lock: Lock | None, catalog: DiagnosticCatalog
) -> list[Diagnostic]:
    """One warning for every listed name that is not a lock entry."""
    known = {entry.name for entry in lock.entries} if lock else set()
    return [
        catalog.make(
            "inheritance.import-unknown-upstream",
            evidence={"key": KEY, "upstream": name},
            upstream=name,
        )
        for name in sorted({str(n) for n in names} - known)
    ]
