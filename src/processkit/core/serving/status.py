"""Derived ``status`` of a served item (PK-MODEL-014, PK-MODEL-062)."""

from __future__ import annotations

from typing import Any

from processkit.core.repository.itemset import Item


def provenance(item: Item, commit: str | None) -> dict[str, Any]:
    """Provenance of a local item (inheritance@v1 shape; P4 adds more)."""
    return {
        "origin": {
            "upstream": None,
            "source": None,
            "commit": commit,
            "path": item.path,
        },
        "overrides": [],
        "restricted": False,
    }


def list_status(item: Item, commit: str | None) -> dict[str, Any]:
    """The reduced shape ``$defs/listStatus`` for list entries."""
    return {
        "validation": {"outcome": "valid" if item.valid else "invalid"},
        "digest": item.digest,
        "source": {"path": item.path},
        "provenance": provenance(item, commit),
        "uncommitted": item.uncommitted,
    }


def full_status(item: Item, commit: str | None) -> dict[str, Any]:
    """The full status of single-item results."""
    ordered = sorted(item.diagnostics, key=lambda made: made.sort_key())
    return {
        "validation": {
            "outcome": "valid" if item.valid else "invalid",
            "diagnostics": [made.to_json() for made in ordered],
        },
        "digest": item.digest,
        "source": {"path": item.path},
        "provenance": provenance(item, commit),
        "references": [dict(entry) for entry in item.references],
        "uncommitted": item.uncommitted,
    }
