"""Release-owned package data read through ``importlib.resources``."""

from __future__ import annotations

from importlib import resources


class PackageReleaseData:
    """Reads files below ``processkit/_data`` of the installed release."""

    def __init__(self) -> None:
        self._root = resources.files("processkit").joinpath("_data")

    def read(self, name: str) -> bytes:
        return self._root.joinpath(*name.split("/")).read_bytes()

    def names(self, prefix: str) -> list[str]:
        base = self._root.joinpath(*prefix.strip("/").split("/"))
        found: list[str] = []
        _walk(base, prefix.strip("/"), found)
        return sorted(found)


def _walk(node, prefix: str, found: list[str]) -> None:
    if not node.is_dir():
        return
    for child in node.iterdir():
        name = f"{prefix}/{child.name}"
        if child.is_dir():
            _walk(child, name, found)
        else:
            found.append(name)
