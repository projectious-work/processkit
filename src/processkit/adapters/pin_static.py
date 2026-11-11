"""The pin of ``--profile``: the same profiles for every principal
(PK-MCP-051). PK1-P5 adds the group defaults of the shared server."""

from __future__ import annotations

from collections.abc import Iterable

from processkit.core.ports import Principal


class StaticPins:
    def __init__(self, profiles: Iterable[str] = ()) -> None:
        self._profiles = tuple(sorted(set(profiles)))

    def pinned_profiles(self, principal: Principal) -> tuple[str, ...]:
        return self._profiles
