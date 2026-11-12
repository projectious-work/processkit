"""Which commits a fetch needs, and for which lock entries
(PK-INH-036, PK-INH-037; plan section 4.12; baseline N-08, N-22)."""

from __future__ import annotations

from dataclasses import dataclass, field

from processkit.core.inheritance.lockfile import MAX_SEGMENTS
from processkit.core.kernel.sources import display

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
    digest named for each. ``digests`` are those of the serving lock;
    ``hints`` are named by an upstream's own lock for an entry the
    serving lock does not have yet. A hint never replaces a digest of
    the serving lock (PK-INH-004, PK-INH-037)."""

    source: str
    commit: str
    names: set[str] = field(default_factory=set)
    digests: dict[str, str] = field(default_factory=dict)
    hints: dict[str, str] = field(default_factory=dict)
    result: str | None = None
    actual: str | None = None  # the digest computed for the commit

    def named(self) -> dict[str, str]:
        """The digest named for each entry name; the serving lock wins."""
        return {**self.hints, **self.digests}

    def mismatched(self, actual: str) -> list[str]:
        """Entry names for which another digest is named (N-08)."""
        return sorted(n for n, d in self.named().items() if d != actual)

    def keeps(self, actual: str) -> bool:
        """A commit is kept when no digest is named for it, or when
        the computed digest equals at least one named digest."""
        named = self.named()
        return not named or actual in named.values()

    def fails(self, actual: str) -> bool:
        """Whether the commit is reported as failed: an entry of the
        serving lock names another digest."""
        return any(d != actual for d in self.digests.values())

    def row(self) -> dict[str, object]:
        return {
            "source": display(self.source),
            "commit": self.commit,
            "for": sorted(self.names),
            "result": self.result,
        }


class Needs:
    """Needed commits, each source and commit pair once."""

    def __init__(self) -> None:
        self._needs: dict[tuple[str, str], Need] = {}

    def add(
        self,
        source: str,
        commit: str,
        name: str,
        digest: str | None = None,
        hint: str | None = None,
    ) -> Need | None:
        if name.count("/") >= MAX_SEGMENTS:
            return None
        need = self._needs.setdefault((source, commit), Need(source, commit))
        need.names.add(name)
        if digest is not None:
            need.digests[name] = digest
        if hint is not None:
            need.hints[name] = hint
        return need

    def all(self) -> list[Need]:
        return [need for _, need in sorted(self._needs.items())]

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
