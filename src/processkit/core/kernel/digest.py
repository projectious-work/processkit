"""Content digests in the form ``sha256:<64 lowercase hex>``."""

from __future__ import annotations

import hashlib


def sha256_digest(data: bytes) -> str:
    """Return the digest of ``data``."""
    return "sha256:" + hashlib.sha256(data).hexdigest()
