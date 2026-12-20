"""Release-owned package data read through ``importlib.resources``."""

from __future__ import annotations

import json
import re
from importlib import resources

STAMP = "_stamp.json"
_COMMIT = re.compile(r"[0-9a-f]{40}")


class PackageReleaseData:
    """Reads files below ``processkit/_data`` of the installed release.

    A built artifact carries ``processkit/_stamp.json``, written by the
    release build (``tools/release``) into its build tree only. Its
    ``sourceCommit`` is added to ``release.json`` (PK-OUT-005). A source
    tree and an editable install have no stamp and stay unstamped.
    """

    def __init__(self) -> None:
        package = resources.files("processkit")
        self._root = package.joinpath("_data")
        self._stamp = package.joinpath(STAMP)

    def read(self, name: str) -> bytes:
        data = self._root.joinpath(*name.split("/")).read_bytes()
        if name == "release.json" and self._stamp.is_file():
            return _stamped(data, self._stamp.read_bytes())
        return data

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


def _stamped(release: bytes, stamp: bytes) -> bytes:
    """``release.json`` with the source commit of the build stamp."""
    commit = json.loads(stamp).get("sourceCommit")
    if not isinstance(commit, str) or not _COMMIT.fullmatch(commit):
        raise ValueError(f"processkit/{STAMP}: sourceCommit is not valid")
    merged = {**json.loads(release), "sourceCommit": commit}
    text = json.dumps(merged, ensure_ascii=False, indent=2, sort_keys=True)
    return (text + "\n").encode("utf-8")
