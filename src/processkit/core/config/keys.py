"""The configuration key catalog (cli@v1 ``configuration``)."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any


class KeyCatalog:
    """Access to ``config-keys.json`` of the release."""

    def __init__(self, data: Mapping[str, Any]) -> None:
        self.data = data
        self.keys = {entry["key"]: entry for entry in data["keys"]}
        self.max_bytes: int = data["configurationFileMaxBytes"]
        self.forbidden_tables = set(data["forbiddenProjectTables"])
        self.forbidden_names = set(data["forbiddenProjectNames"])
        self.environment = {
            entry["name"]: entry for entry in data["environment"]
        }

    def layer(self, layer: str) -> dict[str, Mapping[str, Any]]:
        return {k: e for k, e in self.keys.items() if e["layer"] == layer}

    def default(self, key: str) -> Any:
        return self.keys[key]["default"]

    def is_limit(self, key: str) -> bool:
        entry = self.keys.get(key)
        return bool(entry and entry.get("limit"))
