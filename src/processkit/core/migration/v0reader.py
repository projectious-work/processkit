"""Bounded reading of v0 front matter (``v0_sources.read_rules``;
PK-MIG-011; PK1-P7 plan 4.3 as amended by review findings 6 and 7).

Candidacy is decided on the first bytes; the size, encoding, and YAML
rules apply to candidates only. Nothing here raises for file content
and nothing evaluates content."""

from __future__ import annotations

import re
from decimal import Decimal, InvalidOperation

import yaml

from processkit.core.kernel.limits import Limits
from processkit.core.migration.model import Unreadable, V0File
from processkit.core.text.encoding import TextError
from processkit.core.text.yamlsubset import parse_yaml

BOM = b"\xef\xbb\xbf"
DELIMITER = "---"
# Fixed words for messages; content is never quoted (PK-SEC-022).
REASONS = {
    "security.limit-exceeded": "a size or depth limit is exceeded",
    "storage.invalid-encoding": "the file is not UTF-8 without byte order mark",
    "storage.front-matter-delimiter": "the front matter has no closing "
    "line or is not a mapping",
    "storage.unsafe-yaml": "the YAML uses a construct outside the "
    "supported subset",
    "storage.duplicate-key": "a key occurs twice",
    "security.malformed-input": "the YAML does not parse",
    "storage.special-file": "the path is not a regular file",
}


_FLOAT = re.compile(r"[-+]?(\.[0-9]+|[0-9]+(\.[0-9]*)?)([eE][-+]?[0-9]+)?\Z")
_INT = re.compile(r"[-+]?[0-9]+\Z")


def inexact_floats(raw: str) -> frozenset[float]:
    """Doubles of plain scalars whose text a double does not hold
    exactly to the written digits (for example 0.12345678901234567891).
    Such a value cannot be preserved unchanged as an annotation."""
    found: set[float] = set()
    try:
        for token in yaml.scan(raw, Loader=yaml.SafeLoader):
            if not isinstance(token, yaml.ScalarToken) or not token.plain:
                continue
            text = token.value
            if _INT.match(text) or not _FLOAT.match(text):
                continue
            try:
                value = float(text)
                if Decimal(text) != Decimal(repr(value)):
                    found.add(value)
            except (InvalidOperation, ValueError, OverflowError):
                continue
    except yaml.YAMLError:
        return frozenset()
    return frozenset(found)


def reason(code: str) -> str:
    return REASONS.get(code, "the front matter cannot be read")


def is_candidate(data: bytes) -> bool:
    """Whether the first line is exactly ``---`` (after a byte order
    mark, which makes the candidate unreadable; reading N-27)."""
    head = data[3:8] if data.startswith(BOM) else data[:5]
    return head in (b"---",) or head.startswith((b"---\n", b"---\r\n"))


def read(path: str, data: bytes, limits: Limits) -> V0File | Unreadable | None:
    """Read one tracked file: ``None`` when it is no candidate."""
    if not is_candidate(data):
        return None
    if len(data) > limits.file_bytes:
        return Unreadable(
            path,
            "security.limit-exceeded",
            {"limit": "limits.file-bytes", "maximum": limits.file_bytes},
        )
    if data.startswith(BOM):
        return Unreadable(path, "storage.invalid-encoding", {})
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        return Unreadable(path, "storage.invalid-encoding", {})
    lines = text.replace("\r\n", "\n").split("\n")
    try:
        end = lines.index(DELIMITER, 1)
    except ValueError:
        return Unreadable(path, "storage.front-matter-delimiter", {})
    raw = "\n".join(lines[1:end]) + "\n"
    try:
        front = parse_yaml(raw, limits)
    except TextError as error:
        return Unreadable(path, error.code, dict(error.evidence))
    except RecursionError:
        return Unreadable(path, "security.limit-exceeded", {})
    if not isinstance(front, dict):
        return Unreadable(path, "storage.front-matter-delimiter", {})
    return V0File(path, front, "\n".join(lines[end + 1 :]), inexact_floats(raw))
