"""Secret patterns for catalog entries (content-kinds@v1
``secret_patterns``; PK-CAT-005)."""

from __future__ import annotations

import re
from collections.abc import Iterator, Sequence
from typing import Any

BUILT_IN = (
    ("private-key", r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    ("bearer-token", r"(?i)\bbearer\s+[A-Za-z0-9._~+/-]{16,}=*"),
    ("url-credentials", r"[A-Za-z][A-Za-z0-9+.-]*://[^/\s:@]+:[^/\s@]+@"),
    ("github-token", r"\bgh[pousr]_[A-Za-z0-9]{36,}\b"),
    ("aws-access-key-id", r"\bAKIA[0-9A-Z]{16}\b"),
    ("slack-token", r"\bxox[abposr]-[A-Za-z0-9-]{10,}"),
    ("api-key-prefix", r"\bsk-[A-Za-z0-9_-]{20,}"),
    (
        "assignment",
        r"(?i)\b(passw(or)?d|secret|token|api[_-]?key)\s*[:=]\s*\S{8,}",
    ),
)


def compile_patterns(
    operator: Sequence[str],
) -> list[tuple[str, re.Pattern[str]]]:
    """Built-in patterns followed by ``operator-<n>`` patterns."""
    out = [(name, re.compile(pattern)) for name, pattern in BUILT_IN]
    for index, pattern in enumerate(operator):
        try:
            out.append((f"operator-{index}", re.compile(pattern)))
        except re.error:
            continue
    return out


def strings(node: Any, pointer: str = "") -> Iterator[tuple[str, str]]:
    """Every string value of a document with its JSON pointer."""
    if isinstance(node, str):
        yield pointer, node
    elif isinstance(node, dict):
        for key, value in node.items():
            escaped = str(key).replace("~", "~0").replace("/", "~1")
            yield from strings(value, f"{pointer}/{escaped}")
    elif isinstance(node, list):
        for index, value in enumerate(node):
            yield from strings(value, f"{pointer}/{index}")
