"""Text decoding rules (PK-STORE-048) and the parser error type."""

from __future__ import annotations

from typing import Any


class TextError(Exception):
    """A file-level failure; ``code`` is a catalog code."""

    def __init__(
        self,
        code: str,
        *,
        evidence: dict[str, Any] | None = None,
        **facts: Any,
    ) -> None:
        super().__init__(code)
        self.code = code
        self.evidence = evidence or {}
        self.facts = facts


def limit_error(key: str, maximum: int, **position: int) -> TextError:
    """Build the one diagnostic of a failed limit (PK-SEC-022)."""
    evidence: dict[str, Any] = {"limit": key, "maximum": maximum}
    evidence.update(position)
    return TextError(
        "security.limit-exceeded", evidence=evidence, limit=key, maximum=maximum
    )


def decode_text(data: bytes) -> str:
    """Decode UTF-8 without BOM and without carriage returns."""
    if data.startswith(b"\xef\xbb\xbf"):
        raise TextError("storage.invalid-encoding")
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError as error:
        raise TextError("storage.invalid-encoding") from error
    if "\r" in text:
        line = text.count("\n", 0, text.index("\r")) + 1
        raise TextError("storage.invalid-line-ending", evidence={"line": line})
    return text


def line_column(text: str, index: int) -> tuple[int, int]:
    """1-based line and column of a character index."""
    line = text.count("\n", 0, index) + 1
    column = index - (text.rfind("\n", 0, index) + 1) + 1
    return line, column
