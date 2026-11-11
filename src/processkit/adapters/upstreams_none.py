"""No-upstream adapter: PK1-P4 replaces it with the real resolver."""

from __future__ import annotations

from collections.abc import Sequence


class NoUpstreams:
    """Knows no fetched upstream, so every declared one is missing."""

    def missing(self, upstream_names: Sequence[str]) -> list[str]:
        return sorted(upstream_names)
