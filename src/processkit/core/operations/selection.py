"""Selects the items a command addresses (PK-CLI-043, PK-STORE-047)."""

from __future__ import annotations

from collections.abc import Sequence

from processkit.core import paths
from processkit.core.kernel.diagnostics import Diagnostic
from processkit.core.ontology.references import ROOT
from processkit.core.operations.common import not_found, resolve_kind
from processkit.core.operations.context import Context
from processkit.core.operations.repository import make_loader
from processkit.core.repository.itemset import Item, Snapshot


def _files_of(item: Item) -> set[str]:
    """Files of the serving repository; none for an inherited item."""
    return item.local_paths()


def _declared(ctx: Context, snapshot: Snapshot, relative: str) -> bool:
    content = ctx.project.content_directory
    locations = list(make_loader(ctx).location_dirs())
    for directory in locations:
        if paths.is_inside("/" + relative, "/" + directory):
            return True
        if relative == content or (
            paths.is_inside("/" + directory, "/" + relative)
            and paths.is_inside("/" + relative, "/" + content)
        ):
            return True
    return any(
        path == relative or path.startswith(relative + "/")
        for item in snapshot.items
        if item.location_kind == "Document"
        for path in _files_of(item)
    )


def _path_like(ctx: Context, kind: str, names: Sequence[str]) -> bool:
    """Whether TYPE and NAME read like a path. No type name and no item
    name holds a separator or a dot, and the content directory is no
    kind, so a valid invocation is never taken for one."""
    content = ctx.project.content_directory.split("/")[0]
    return kind == content or any(
        "/" in token or "." in token for token in (kind, *names)
    )


def select_items(
    ctx: Context,
    snapshot: Snapshot,
    kind: str | None,
    names: Sequence[str],
    namespace: str | None,
    files: Sequence[str],
) -> tuple[list[Item], list[Diagnostic]]:
    """Items by TYPE and NAME, by ``-f`` paths, or all of them."""
    assert ctx.root is not None
    if kind is not None:
        info, problems = resolve_kind(ctx, snapshot, kind)
        if info is None:
            if _path_like(ctx, kind, names):
                # ``validate PATH``: the fix names ``-f`` (PK1-P6 F-08).
                problems = [
                    ctx.catalog.make(
                        problems[0].code, kind=kind, variant="path-operand"
                    )
                ]
            return [], problems
        scope = namespace or ROOT
        found = [
            item
            for item in snapshot.items
            if item.identified
            and not item.shadow
            and item.kind == info.kind
            and item.namespace == scope
        ]
        if not names:
            return found, []
        by_name = {item.name: item for item in found}
        missing = [
            not_found(ctx, info.kind, scope, name)
            for name in names
            if name not in by_name
        ]
        chosen = [
            by_name[name] for name in dict.fromkeys(names) if name in by_name
        ]
        return chosen, missing
    if not files:
        return list(snapshot.items), []
    selected: dict[str, Item] = {}
    problems: list[Diagnostic] = []
    for given in files:
        absolute = ctx.fs.real_path(paths.absolute(given, ctx.fs.cwd()))
        lexical = paths.absolute(given, ctx.fs.cwd())
        relative = paths.relative_to(lexical, ctx.root)
        if relative is None:
            relative = paths.relative_to(absolute, ctx.root)
        if not relative or not _declared(ctx, snapshot, relative):
            problems.append(
                ctx.catalog.make(
                    "storage.undeclared-path", file=relative or None, path=given
                )
            )
            continue
        if ctx.fs.lstat(paths.join(ctx.root, relative)) is None:
            problems.append(
                ctx.catalog.make(
                    "cli.io-error", file=relative, path=given, reason="missing"
                )
            )
            continue
        for item in snapshot.items:
            if any(
                path == relative or path.startswith(relative + "/")
                for path in _files_of(item)
            ):
                selected[item.path] = item
    return [selected[path] for path in sorted(selected)], problems
