"""No-upstream adapter: PK1-P4 replaces it with the real resolver."""

from __future__ import annotations

from collections.abc import Sequence

from processkit.core.ports import FAILED, PASSED, UNAVAILABLE, CheckOutcome


class NoUpstreams:
    """Knows no fetched upstream, so every declared one is missing."""

    def missing(self, upstream_names: Sequence[str]) -> list[str]:
        return sorted(upstream_names)

    def health(
        self, upstream_names: Sequence[str], lock_present: bool
    ) -> tuple[CheckOutcome, CheckOutcome]:
        """A lock file cannot be evaluated before PK1-P4, so its check
        is unavailable; a declared upstream is never fetched."""
        lock = CheckOutcome(UNAVAILABLE if lock_present else PASSED)
        if self.missing(upstream_names):
            return lock, CheckOutcome(FAILED, "cli.upstream-not-fetched")
        return lock, CheckOutcome(PASSED)
