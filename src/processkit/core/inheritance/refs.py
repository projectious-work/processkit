"""Ref classification and the resolution order (PK-INH-035)."""

from __future__ import annotations

from collections.abc import Mapping

from processkit.core.kernel.sources import is_commit_id, valid_ref_name

COMMIT = "commit"
FULL = "full"
SHORT = "short"
PEELED = "^{}"


def classify(ref: str) -> str:
    """``commit`` for 40 or 64 lowercase hex digits, ``full`` for a
    value that starts with ``refs/``, else ``short``."""
    if is_commit_id(ref):
        return COMMIT
    return FULL if ref.startswith("refs/") else SHORT


def wanted(ref: str) -> tuple[str, ...]:
    """Reference names to list at the source, in resolution order.
    Empty for a commit ID and for a name Git would not accept."""
    if not valid_ref_name(ref) or is_commit_id(ref):
        return ()
    if classify(ref) == FULL:
        return (ref,)
    return (f"refs/tags/{ref}", f"refs/heads/{ref}")


def resolve(ref: str, advertised: Mapping[str, str]) -> str | None:
    """The commit of ``ref``: the ref itself when it is a commit ID,
    else the first listed name; a peeled value wins over the tag
    object. None when the ref is missing."""
    if is_commit_id(ref):
        return ref
    for name in wanted(ref):
        for candidate in (name + PEELED, name):
            found = advertised.get(candidate)
            if is_commit_id(found):
                return found
    return None
