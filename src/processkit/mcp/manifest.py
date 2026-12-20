"""The fixed tool manifest of the release (PK-MCP-024, PW-AGENT-024)."""

from __future__ import annotations

import copy
import json
from typing import Any

from processkit.core.ports import ReleaseData

NAMES = ("get_context", "list", "get", "explain", "validate", "ontology")


class Manifest:
    """Loaded once at start; repository content never reaches it."""

    def __init__(self, data: ReleaseData) -> None:
        document = json.loads(data.read("mcp-tools.json"))
        tools = document["tools"]
        names = tuple(tool["name"] for tool in tools)
        if names != NAMES:
            raise ValueError("the packaged tool manifest is not the six tools")
        self._tools = tools
        self._inputs = {tool["name"]: tool["inputSchema"] for tool in tools}

    def names(self) -> tuple[str, ...]:
        return NAMES

    def input_schema(self, tool: str) -> dict[str, Any]:
        return self._inputs[tool]

    def tools_list(self) -> dict[str, Any]:
        """The result of ``tools/list``; a fresh copy per call."""
        return {"tools": copy.deepcopy(self._tools)}
