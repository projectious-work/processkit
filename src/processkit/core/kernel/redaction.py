"""Redaction of secrets in diagnostics, logs, and reports (PK-OUT-004)."""

from __future__ import annotations

import re
from collections.abc import Iterable
from typing import Any

REPLACEMENT = "[REDACTED]"

_BUILT_IN = (
    re.compile(
        r"-----BEGIN [A-Z0-9 ]+-----.*?(?:-----END [A-Z0-9 ]+-----|\Z)",
        re.DOTALL,
    ),
    re.compile(r"(?i)\bbearer\s+[A-Za-z0-9._~+/-]{8,}=*"),
)
_URL_USER = re.compile(
    r"(?<![A-Za-z0-9+.-])([A-Za-z][A-Za-z0-9+.-]{0,31}://)[^/\s@]{1,2048}@"
)

# The query and the fragment of a URL may carry a token.
_URL_SECRET = re.compile(
    r"([A-Za-z][A-Za-z0-9+.-]*://[^\s?#\"'<>]*)[?#][^\s\"'<>]*"
)


class Redactor:
    """Replaces bearer material, PEM blocks, URL user information, and
    values that match operator patterns with ``[REDACTED]``."""

    def __init__(self, patterns: Iterable[str] = ()) -> None:
        self.invalid: list[int] = []
        self._operator: list[re.Pattern[str]] = []
        for index, pattern in enumerate(patterns):
            try:
                self._operator.append(re.compile(pattern))
            except re.error:
                self.invalid.append(index)

    def redact(self, text: str) -> str:
        """Return ``text`` with every secret replaced."""
        for pattern in _BUILT_IN:
            text = pattern.sub(REPLACEMENT, text)
        text = _URL_USER.sub(r"\1" + REPLACEMENT + "@", text)
        text = _URL_SECRET.sub(r"\1?" + REPLACEMENT, text)
        for pattern in self._operator:
            text = pattern.sub(REPLACEMENT, text)
        return text

    def redact_value(self, value: Any) -> Any:
        """Redact every string inside a JSON-like value."""
        if isinstance(value, str):
            return self.redact(value)
        if isinstance(value, list | tuple):
            return [self.redact_value(item) for item in value]
        if isinstance(value, dict):
            return {
                self.redact(str(key)): self.redact_value(item)
                for key, item in value.items()
            }
        return value

    def is_secret(self, text: str) -> bool:
        """Return whether redaction would change ``text``."""
        return self.redact(text) != text
