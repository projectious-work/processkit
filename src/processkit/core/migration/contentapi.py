"""``processkit migrate`` without ``--from``: the content API version
rewrite (PK-MIG-024, PK-COMPAT-003; ``without_from``). v1 has one
content API version and registers no rewriter, so nothing is ever
rewritten; the seam is exercised by component tests."""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from typing import Any

Rewriter = Callable[[dict[str, Any]], dict[str, Any]]


def plan(
    documents: Mapping[str, dict[str, Any]],
    versions: Sequence[str],
    rewriters: Mapping[str, Rewriter],
) -> dict[str, dict[str, Any]]:
    """Path -> rewritten document for every item whose ``apiVersion``
    is a supported version older than the current one (the last entry
    of ``versions``). ``rewriters`` maps a version to the function that
    rewrites a document of that version to the next one; the function
    sets the new ``apiVersion`` itself. An unsupported ``apiVersion``
    is left to validation and never rewritten."""
    out: dict[str, dict[str, Any]] = {}
    if not versions:
        return out
    current = versions[-1]
    for path in sorted(documents):
        document = documents[path]
        declared = document.get("apiVersion")
        if declared not in versions or declared == current:
            continue
        changed = document
        position = versions.index(declared)
        complete = True
        for version in versions[position:-1]:
            rewriter = rewriters.get(version)
            if rewriter is None:
                complete = False
                break
            changed = rewriter(changed)
        if complete and changed != document:
            out[path] = changed
    return out
