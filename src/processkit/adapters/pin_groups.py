"""Group default pinned profiles of the shared server
(mcp-context-serving@v1 PK-MCP-057, PK-MCP-077): the union of the
profiles of the principal's listed groups."""

from __future__ import annotations

from collections.abc import Iterable, Sequence

from processkit.core.ports import Principal


class GroupPins:
    """``mcp.group-profiles`` as a ``PinPolicy``. A principal in no
    listed group has no pin. Pins never grant access: they apply after
    the access set."""

    def __init__(self, bindings: Iterable[tuple[str, Sequence[str]]]) -> None:
        self._profiles: dict[str, set[str]] = {}
        for group, profiles in bindings:
            self._profiles.setdefault(group, set()).update(profiles)

    def names(self) -> tuple[str, ...]:
        """Every profile the key names, sorted."""
        found: set[str] = set()
        for profiles in self._profiles.values():
            found |= profiles
        return tuple(sorted(found))

    def pinned_profiles(self, principal: Principal) -> tuple[str, ...]:
        found: set[str] = set()
        for group in principal.groups:
            found |= self._profiles.get(group, set())
        return tuple(sorted(found))
