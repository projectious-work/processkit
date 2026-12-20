"""Repository paths: normalization, containment, collisions, patterns
(PK-STORE-013, PK-STORE-055)."""

from __future__ import annotations

import re
import unicodedata
from functools import lru_cache


class PathError(Exception):
    """A rejected path; ``code`` is a ``storage.*`` catalog code."""

    def __init__(self, code: str, path: str, reason: str = "") -> None:
        super().__init__(code)
        self.code = code
        self.path = path
        self.reason = reason


def normalize(path: str) -> str:
    """Normalize a relative POSIX path lexically and keep it in its root.

    Returns ``""`` for the root itself.
    """
    if "\0" in path or path.startswith("/"):
        raise PathError("storage.path-traversal", path)
    parts: list[str] = []
    for part in path.split("/"):
        if part in ("", "."):
            continue
        if part == "..":
            if not parts:
                raise PathError("storage.path-traversal", path)
            parts.pop()
        else:
            parts.append(part)
    return "/".join(parts)


def join(root: str, relative: str) -> str:
    """Join an absolute root and a normalized relative path."""
    if not relative:
        return root
    return root.rstrip("/") + "/" + relative


def is_inside(path: str, root: str) -> bool:
    """Return whether absolute ``path`` is ``root`` or below it."""
    root = root.rstrip("/") or "/"
    return path == root or path.startswith(root.rstrip("/") + "/")


def relative_to(path: str, root: str) -> str | None:
    """Path of absolute ``path`` relative to ``root``; None when outside."""
    if not is_inside(path, root):
        return None
    return path[len(root.rstrip("/")) :].lstrip("/")


def absolute(path: str, cwd: str) -> str:
    """Make ``path`` absolute against ``cwd`` and normalize it lexically."""
    if not path.startswith("/"):
        path = cwd.rstrip("/") + "/" + path
    parts: list[str] = []
    for part in path.split("/"):
        if part in ("", "."):
            continue
        if part == "..":
            if parts:
                parts.pop()
        else:
            parts.append(part)
    return "/" + "/".join(parts)


def parent(path: str) -> str:
    """Parent directory of an absolute or relative POSIX path."""
    head, _, _ = path.rstrip("/").rpartition("/")
    return head or ("/" if path.startswith("/") else "")


def is_utf8(text: str) -> bool:
    """Whether a name or argument from the platform is valid UTF-8."""
    try:
        text.encode("utf-8")
    except UnicodeEncodeError:
        return False
    return True


def printable(text: str) -> str:
    """Form of a name that is safe to report: undecodable bytes become
    ``\\xNN``."""
    raw = text.encode("utf-8", "surrogateescape")
    return raw.decode("utf-8", "backslashreplace")


def collision_key(path: str) -> str:
    """NFC followed by full case folding (PK-STORE-055)."""
    return unicodedata.normalize("NFC", path).casefold()


@lru_cache(maxsize=256)
def _pattern_regex(pattern: str) -> re.Pattern[str]:
    out = []
    segments = pattern.split("/")
    for index, segment in enumerate(segments):
        last = index == len(segments) - 1
        if segment == "**":
            out.append("(?:[^/]+/)*" if not last else "(?:[^/]+(?:/[^/]+)*)?")
            continue
        piece = "".join(
            "[^/]*"
            if char == "*"
            else "[^/]"
            if char == "?"
            else re.escape(char)
            for char in segment
        )
        out.append(piece + ("" if last else "/"))
    return re.compile("".join(out) + r"\Z")


def match_pattern(pattern: str, path: str) -> bool:
    """Match a document source pattern (case-sensitive)."""
    return _pattern_regex(pattern).match(path) is not None


def pattern_prefix(pattern: str) -> str:
    """Leading directory segments of a pattern without wildcards."""
    parts = []
    for segment in pattern.split("/")[:-1]:
        if any(char in segment for char in "*?"):
            break
        parts.append(segment)
    return "/".join(parts)
