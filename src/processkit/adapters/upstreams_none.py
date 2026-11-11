"""No-upstream adapter: PK1-P4 replaces it with the real resolver."""

from __future__ import annotations

from collections.abc import Sequence

from processkit.core.ports import FAILED, PASSED, CheckOutcome


class NoUpstreams:
    """Knows no fetched upstream, so every declared one is missing."""

    def missing(self, upstream_names: Sequence[str]) -> list[str]:
        return sorted(upstream_names)

    def health(
        self, upstream_names: Sequence[str], lock_present: bool
    ) -> tuple[CheckOutcome, CheckOutcome]:
        """Before PK1-P4 the lock is not evaluated: reads ignore it,
        so the check passes, as the CLI reads do (amendment F-14). A
        declared upstream is never fetched."""
        lock = CheckOutcome(PASSED)
        if self.missing(upstream_names):
            return lock, CheckOutcome(FAILED, "cli.upstream-not-fetched")
        return lock, CheckOutcome(PASSED)
