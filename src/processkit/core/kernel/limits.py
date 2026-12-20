"""Parser limits (security@v1 ``limits``); values come from the key
catalog and operator configuration, never from a literal here."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Limits:
    """Effective parser limits of one invocation."""

    file_bytes: int
    nesting_depth: int
    collection_items: int
    string_bytes: int

    KEYS = {
        "file_bytes": "limits.file-bytes",
        "nesting_depth": "limits.nesting-depth",
        "collection_items": "limits.collection-items",
        "string_bytes": "limits.string-bytes",
    }

    @classmethod
    def from_values(cls, values: dict[str, int]) -> Limits:
        """Build limits from a mapping of dotted key to value."""
        return cls(**{name: values[key] for name, key in cls.KEYS.items()})
