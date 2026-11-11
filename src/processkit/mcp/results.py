"""Rendering of tool results: one value, two renderings (PK-MCP-058,
invariant I-16)."""

from __future__ import annotations

from typing import Any

from processkit.core.kernel import jcs
from processkit.core.kernel.result import OperationResult


def document(result: OperationResult, tool: str, contract: str) -> dict:
    """The document of ``tool-result.schema.json``."""
    return {
        "apiVersion": contract,
        "tool": tool,
        "revision": dict(result.revision) if result.revision else None,
        "generation": result.generation,
        "data": result.data,
        "diagnostics": [item.to_json() for item in result.diagnostics],
    }


def tool_result(
    result: OperationResult, tool: str, contract: str
) -> dict[str, Any]:
    """The MCP ``CallToolResult``: ``structuredContent``, one text item
    with its RFC 8785 form, and ``isError`` exactly for an error."""
    shown = document(result, tool, contract)
    return {
        "content": [
            {"type": "text", "text": jcs.canonical_bytes(shown).decode()}
        ],
        "structuredContent": shown,
        "isError": any(item.is_error for item in result.diagnostics),
    }
