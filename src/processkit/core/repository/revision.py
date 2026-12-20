"""Working-copy revision and the generation identifier
(PK-STORE-041, -062; mcp-context-serving@v1 ``generations``)."""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any

from processkit.core.kernel import jcs
from processkit.core.kernel.digest import sha256_digest
from processkit.core.ports import GitError, GitReader, GitStatus
from processkit.core.repository.itemset import Item

UNKNOWN = GitStatus(frozenset(), frozenset(), frozenset(), frozenset())


def read_state(git: GitReader, root: str) -> tuple[str | None, GitStatus, bool]:
    """HEAD commit, status, and whether the status is known.

    An unknown state is never reported as committed (PK-STORE-062).
    """
    commit = git.head_commit(root)
    try:
        return commit, git.status(root), True
    except GitError:
        return commit, UNKNOWN, False


def mark_uncommitted(
    items: Iterable[Item],
    commit: str | None,
    status: GitStatus,
    known: bool = True,
) -> None:
    """Set ``uncommitted`` on every item from one status call."""
    dirty = status.all_paths()
    for item in items:
        files = item.local_paths()
        if not files:
            # Inherited: locked content has no working-copy state
            # (``revision.per_item.upstream_items``, baseline N-16).
            item.uncommitted = False
            continue
        item.uncommitted = commit is None or not known or bool(files & dirty)


def revision_object(
    commit: str | None,
    status: GitStatus,
    items: Iterable[Item],
    watched: Iterable[str],
    known: bool = True,
) -> dict[str, Any]:
    """Build the object of ``revision.schema.json``."""
    dirty = status.all_paths()
    uncommitted = (
        commit is None
        or not known
        or any(path in dirty for path in watched)
        or any(item.uncommitted for item in items if not item.unserved)
    )
    return {"commit": commit, "uncommitted": bool(uncommitted)}


def generation(
    revision: dict[str, Any],
    config_digest: str,
    lock_digest: str | None,
    items: Iterable[Item],
) -> str:
    """Identifier of the served state; equal content gives equal values."""
    rows = []
    for item in items:
        if not item.identified or item.shadow:
            continue
        pairs = item.file_pairs()
        rows.append(
            [
                item.kind,
                item.namespace,
                item.name,
                sha256_digest(jcs.canonical_bytes(pairs)),
            ]
        )
    document = {
        "revision": revision,
        "configDigest": config_digest,
        "lockDigest": lock_digest,
        "items": sorted(rows),
    }
    return sha256_digest(jcs.canonical_bytes(document))
