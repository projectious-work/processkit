"""The kind table: type names, locations, formats, templates
(PK-CLI-049, PK-STORE-045, amendment F-08)."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Any

JSON = "json"
MARKDOWN = "markdown"
FILE_LAYOUT = "file"
DIRECTORY_LAYOUT = "directory"
SOURCES_LAYOUT = "document-sources"


@dataclass(frozen=True)
class KindInfo:
    """Facts about one content kind."""

    kind: str
    plural: str
    short: str
    concept: str
    location: str | None
    layout: str
    format: str
    schema: str | None
    schema_owner: str
    templates: tuple[tuple[str, str], ...]
    trust: str
    namespaced: bool
    content_kind: bool
    extension: str | None = None
    spec_schema: Mapping[str, Any] | None = None

    @property
    def extension_suffix(self) -> str:
        return ".md" if self.format == MARKDOWN else ".json"

    def item_path(self, name: str) -> str | None:
        """Path of an item's envelope file relative to the content dir."""
        if self.location is None:
            return None
        if self.layout == DIRECTORY_LAYOUT:
            return f"{self.location}/{name}/skill.json"
        return f"{self.location}/{name}{self.extension_suffix}"


class KindTable:
    """Resolves TYPE operands and kind names to kinds."""

    def __init__(
        self, kinds: Iterable[KindInfo], reserved: Iterable[str] = ("context",)
    ) -> None:
        self.kinds = tuple(kinds)
        self.reserved = tuple(reserved)
        self._by_kind = {info.kind: info for info in self.kinds}
        self._by_token: dict[str, KindInfo] = {}
        for info in self.kinds:
            for token in (info.kind, info.plural, info.short):
                self._by_token.setdefault(token.lower(), info)

    @classmethod
    def from_data(cls, data: Mapping[str, Any]) -> KindTable:
        """Build the table of the release from ``kinds.json``."""
        kinds = [
            KindInfo(
                kind=entry["kind"],
                plural=entry["plural"],
                short=entry["short"],
                concept=entry["concept"],
                location=entry["location"],
                layout=entry["layout"],
                format=entry["format"],
                schema=entry["schema"],
                schema_owner=entry["schemaOwner"],
                templates=tuple(
                    (item["source"], item["target"])
                    for item in entry["templates"]
                ),
                trust=entry["trust"],
                namespaced=entry["namespaced"],
                content_kind=entry["contentKind"],
            )
            for entry in data["kinds"]
        ]
        return cls(kinds, data["reservedTypeNames"])

    def get(self, kind: str) -> KindInfo | None:
        """Find a kind by its exact ``kind`` value (MCP comparison)."""
        return self._by_kind.get(kind)

    def resolve(self, token: str) -> KindInfo | None:
        """Find a kind by name, plural, or short name, any letter case."""
        return self._by_token.get(token.lower())

    def tokens(self) -> set[str]:
        """Every lowercase type name in use, reserved words included."""
        return set(self._by_token) | {word.lower() for word in self.reserved}

    def order(self, kind: str) -> int:
        """Position of a kind for result ordering."""
        for index, info in enumerate(self.kinds):
            if info.kind == kind:
                return index
        return len(self.kinds)

    def extended(self, kinds: Iterable[KindInfo]) -> KindTable:
        """Return a table with extension kinds added."""
        return KindTable([*self.kinds, *kinds], self.reserved)
