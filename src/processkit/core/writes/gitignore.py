"""The managed processkit block of ``.gitignore`` (PK-CLI-015, -037)."""

from __future__ import annotations

BEGIN = b"# BEGIN processkit (managed block; do not edit)"
END = b"# END processkit"
BLOCK = BEGIN + b"\n/.processkit/\n" + END + b"\n"


def with_block(existing: bytes | None) -> bytes:
    """Return the file with the block; bytes outside it are kept."""
    if existing is None:
        return BLOCK
    lines = existing.split(b"\n")
    try:
        start = lines.index(BEGIN)
        end = lines.index(END, start + 1)
    except ValueError:
        separator = b"" if not existing or existing.endswith(b"\n") else b"\n"
        return existing + separator + BLOCK
    head = b"\n".join(lines[:start])
    tail = b"\n".join(lines[end + 1 :])
    return (head + b"\n" if start else b"") + BLOCK + tail
