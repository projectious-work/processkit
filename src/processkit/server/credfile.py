"""The credential file rule (security@v1 PK-SEC-016, PK-SEC-029).

After symbolic links are followed, no read or write bit for group or
others may be set. The owner is not compared and the containing
directory is not checked."""

from __future__ import annotations

from processkit.core.ports import FILE, FileStat

FORBIDDEN_BITS = 0o066
CODE = "security.credential-file-permissions"


def mode_text(stat: FileStat) -> str:
    """The permission bits as an octal string, for example ``0644``."""
    return format(stat.mode & 0o7777, "04o")


def refused(stat: FileStat | None) -> str | None:
    """The mode text of a file that fails the rule, else None. A
    missing file or one that is no regular file is not a permission
    failure: the caller reports it as unusable (review F-18)."""
    if stat is None or stat.kind != FILE:
        return None
    if stat.mode & FORBIDDEN_BITS:
        return mode_text(stat)
    return None
