"""Repository root selection (PK-CLI-008 to -011, -039, -048)."""

from __future__ import annotations

from dataclasses import dataclass

from processkit.core import paths
from processkit.core.config.project import FILE_NAME, lenient_content_directory
from processkit.core.kernel.diagnostics import Diagnostic, DiagnosticCatalog
from processkit.core.ports import DIRECTORY, FILE, FileSystem

_READ_LIMIT = 1 << 20


@dataclass(frozen=True)
class RootSelection:
    """The selected root (None when none was found) and diagnostics."""

    root: str | None
    diagnostics: tuple[Diagnostic, ...] = ()


def _has_config(fs: FileSystem, directory: str) -> bool:
    found = fs.stat(paths.join(directory, FILE_NAME))
    return found is not None and found.kind == FILE


def _ancestors(directory: str) -> list[str]:
    out = []
    while directory != "/":
        directory = paths.parent(directory)
        out.append(directory)
    return out


def select_root(
    fs: FileSystem,
    catalog: DiagnosticCatalog,
    *,
    flag: str | None,
    environment: str | None,
    for_init: bool,
) -> RootSelection:
    """Select the root from ``--root``, ``PROCESSKIT_ROOT``, or discovery."""
    cwd = fs.cwd()
    named = flag if flag is not None else environment
    if named is not None:
        directory = fs.real_path(paths.absolute(named, cwd))
        found = fs.stat(directory)
        if found is None or found.kind != DIRECTORY:
            return _not_found(catalog, directory)
        if for_init or _has_config(fs, directory):
            return RootSelection(directory)
        for ancestor in _ancestors(directory):
            if not _has_config(fs, ancestor):
                continue
            try:
                data = fs.read_bytes(
                    paths.join(ancestor, FILE_NAME), _READ_LIMIT
                )
            except OSError:
                # Gone since it was seen (OD-100): as if absent.
                break
            content = lenient_content_directory(data)
            if content and paths.join(ancestor, content) == directory:
                note = catalog.make(
                    "cli.root-normalized", directory=directory, root=ancestor
                )
                return RootSelection(ancestor, (note,))
            break
        return _not_found(catalog, directory)
    directory = fs.real_path(cwd)
    start = directory
    while True:
        if _has_config(fs, directory):
            return RootSelection(directory)
        if directory == "/":
            break
        above = paths.parent(directory)
        here, there = fs.stat(directory), fs.stat(above)
        if here is None or there is None or here.device != there.device:
            break
        directory = above
    if for_init:
        return RootSelection(start)
    return _not_found(catalog, start)


def _not_found(catalog: DiagnosticCatalog, directory: str) -> RootSelection:
    made = catalog.make("cli.root-not-found", directory=directory)
    return RootSelection(None, (made,))
