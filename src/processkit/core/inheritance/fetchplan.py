"""Which commits a fetch needs, and for which lock entries
(PK-INH-036, PK-INH-037; plan section 4.12; baseline N-08, N-22)."""

from __future__ import annotations

from dataclasses import dataclass, field

from processkit.core.inheritance.lockfile import MAX_SEGMENTS

# Release constants (baseline N-22); see docs/reference/inheritance.md.
MAX_TREE_ENTRIES = 200_000
MAX_COMMIT_BYTES = 2 << 30
MAX_BLOB_BYTES = 16_777_216
MAX_PATH_BYTES = 4096

FETCHED = "fetched"
PRESENT = "present"
FAILED = "failed"


@dataclass
class Need:
    """One source and commit: the entry names that need it and the
    digest each lock names for it (None: no lock names one)."""

    source: str
    commit: str
    names: set[str] = field(default_factory=set)
    digests: dict[str, str] = field(default_factory=dict)
    result: str | None = None

    def mismatched(self, actual: str) -> list[str]:
        """Entry names whose lock names another digest (N-08)."""
        return sorted(n for n, d in self.digests.items() if d != actual)

    def keeps(self, actual: str) -> bool:
        """A commit is kept when no digest is named for it, or when
        the computed digest equals at least one named digest."""
        return not self.digests or actual in self.digests.values()

    def row(self) -> dict[str, object]:
        return {
            "source": self.source,
            "commit": self.commit,
            "for": sorted(self.names),
            "result": self.result,
        }


class Needs:
    """Needed commits, each source and commit pair once."""

    def __init__(self) -> None:
        self._needs: dict[tuple[str, str], Need] = {}

    def add(
        self, source: str, commit: str, name: str, digest: str | None = None
    ) -> Need | None:
        if name.count("/") >= MAX_SEGMENTS:
            return None
        need = self._needs.setdefault((source, commit), Need(source, commit))
        need.names.add(name)
        if digest is not None:
            need.digests[name] = digest
        return need

    def pending(self) -> list[Need]:
        """Needs without a result, sorted by source, then commit."""
        return [
            need
            for _, need in sorted(self._needs.items())
            if need.result is None
        ]

    def rows(self, only: tuple[str, ...] | None = None) -> list[dict]:
        return [
            need.row()
            for _, need in sorted(self._needs.items())
            if need.result is not None and (only is None or need.result in only)
        ]
