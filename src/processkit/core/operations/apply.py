"""``processkit apply -f`` (PK-CLI-053)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from processkit.core import paths
from processkit.core.kernel.diagnostics import Diagnostic
from processkit.core.kernel.digest import sha256_digest
from processkit.core.kernel.result import OperationResult
from processkit.core.ontology.kinds import DIRECTORY_LAYOUT, MARKDOWN
from processkit.core.ontology.references import ROOT, is_name
from processkit.core.operations.common import result
from processkit.core.operations.context import Context
from processkit.core.operations.planned import (
    bound_inputs,
    validate_planned,
    write,
)
from processkit.core.operations.repository import make_loader, open_snapshot
from processkit.core.ports import DIRECTORY, FILE, LinkRefused
from processkit.core.repository.itemset import DRAFT_FILE, Snapshot
from processkit.core.repository.loader import SKILL_JSON, SKILL_MD
from processkit.core.text.encoding import TextError, decode_text
from processkit.core.text.jsonio import dumps
from processkit.core.writes.pipeline import NONE
from processkit.core.writes.plan import build_plan

COMMAND = "apply"


@dataclass(frozen=True)
class ApplyRequest:
    files: tuple[str, ...] = ()
    draft: bytes | None = None
    dry_run: str = NONE
    yes: bool = False


@dataclass
class _Source:
    label: str
    data: bytes
    markdown: bool
    companion: bytes | None = None


def _collect(ctx: Context, request: ApplyRequest):
    """Read every input document; inputs may lie outside the repository.

    An input below the repository root is a repository file: it is read
    by the walk from the root, and a link on its path that leaves the
    root is ``storage.symlink-escape`` and is not read (PK-STORE-013,
    ``paths.category``; PK1-P8 verification round 3, V3-01). Inputs
    outside the repository are read by their path (OD-60).
    """
    fs = ctx.fs
    root = ctx.root
    limit = ctx.settings.limits.file_bytes
    sources: list[_Source] = []
    problems: list[Diagnostic] = []
    bound: dict[str, str | None] = {}

    def inside(path: str) -> bool:
        return root is not None and paths.is_inside(path, root)

    def escape(label: str, given: bool) -> None:
        problems.append(
            ctx.catalog.make(
                "storage.symlink-escape",
                file=label,
                path=label,
                reason="its target is outside its root",
                category="usage" if given else None,
            )
        )

    def leaves(path: str) -> bool:
        """A directory below the root that a link takes out of it."""
        if root is None or not inside(path):
            return False
        return not paths.is_inside(fs.real_path(path), root)

    def read(path: str, label: str, given: bool = False) -> bytes | None:
        try:
            within = root if inside(path) else None
            data = fs.read_bytes(path, limit, root=within)
        except LinkRefused:
            escape(label, given)
            return None
        except OSError as error:
            problems.append(
                ctx.catalog.make(
                    "cli.io-error", path=label, reason=type(error).__name__
                )
            )
            return None
        if len(data) > limit:
            problems.append(
                ctx.catalog.make(
                    "security.limit-exceeded",
                    file=label,
                    evidence={"limit": "limits.file-bytes", "maximum": limit},
                    limit="limits.file-bytes",
                    maximum=limit,
                )
            )
            return None
        relative = paths.relative_to(path, root or "/")
        bound[relative if relative and root else path] = sha256_digest(data)
        return data

    def add_file(path: str, label: str, given: bool = False) -> None:
        name = path.rsplit("/", 1)[-1]
        beside = paths.parent(path)
        in_skill = fs.lstat(f"{beside}/{SKILL_JSON}") is not None
        if in_skill and name != SKILL_JSON:
            return
        data = read(path, label, given)
        if data is None:
            return
        companion = None
        if name == SKILL_JSON and fs.lstat(f"{beside}/{SKILL_MD}") is not None:
            companion = read(f"{beside}/{SKILL_MD}", label)
        markdown = name.endswith(".md")
        if markdown and not data.startswith((b"---\n", b"---json\n")):
            return
        sources.append(_Source(label, data, markdown, companion))

    def walk(directory: str, label: str, given: bool = False) -> None:
        if leaves(directory):
            # Not listed: the names of an outside directory are not
            # disclosed either.
            escape(label, given)
            return
        if inside(directory):
            # Listed by the walk from the root over its real location,
            # so a link swapped in after the check is not followed.
            assert root is not None
            try:
                names = fs.list_dir(fs.real_path(directory), root=root)
            except OSError as error:
                problems.append(
                    ctx.catalog.make(
                        "cli.io-error", path=label, reason=type(error).__name__
                    )
                )
                return
        else:
            names = fs.list_dir(directory)
        for name in names:
            path, shown = f"{directory}/{name}", f"{label}/{name}"
            found = fs.stat(path)
            if found is None:
                continue
            if found.kind == DIRECTORY and name != ".git":
                walk(path, shown)
            elif found.kind == FILE and name.endswith((".json", ".md")):
                add_file(path, shown)

    for given in request.files:
        path = paths.absolute(given, fs.cwd())
        found = fs.stat(path)
        if found is None:
            problems.append(
                ctx.catalog.make("cli.io-error", path=given, reason="missing")
            )
        elif found.kind == DIRECTORY:
            walk(path, given.rstrip("/"), True)
        elif found.kind == FILE:
            add_file(path, given, True)
        else:
            problems.append(
                ctx.catalog.make(
                    "storage.special-file", path=given, category="usage"
                )
            )
    if request.draft is not None:
        data = request.draft
        if len(data) > limit:
            problems.append(
                ctx.catalog.make(
                    "security.limit-exceeded",
                    file=DRAFT_FILE,
                    evidence={"limit": "limits.file-bytes", "maximum": limit},
                    limit="limits.file-bytes",
                    maximum=limit,
                )
            )
        else:
            sources.append(_Source(DRAFT_FILE, data, data.startswith(b"---")))
    return sources, problems, bound


def _place(ctx: Context, snapshot: Snapshot, source: _Source):
    """Return (target contents, typed name) or a diagnostic."""
    catalog = ctx.catalog
    loader = make_loader(ctx)
    try:
        text = decode_text(source.data)
        doc, _ = loader.parse_document(text, source.markdown)
    except TextError as error:
        return (
            None,
            None,
            catalog.make(
                error.code,
                file=source.label,
                evidence=error.evidence,
                **error.facts,
            ),
        )
    assert doc is not None
    kind = doc.get("kind")
    metadata: Any = doc.get("metadata")
    name = metadata.get("name") if isinstance(metadata, dict) else None

    def missing(pointer: str) -> Diagnostic:
        return catalog.make(
            "ontology.missing-field",
            file=source.label,
            pointer=pointer,
            constraint="PK-MODEL-010",
            field=pointer,
        )

    if not isinstance(kind, str):
        return None, None, missing("/kind")
    info = snapshot.kinds.get(kind)
    if info is None:
        code = (
            "ontology.instance-kind"
            if snapshot.registry.is_instance(kind)
            else "content-kinds.unknown-kind"
        )
        return (
            None,
            None,
            catalog.make(
                code,
                file=source.label,
                pointer="/kind",
                kind=kind,
                category="validation",
            ),
        )
    if info.location is None:
        return (
            None,
            None,
            catalog.make(
                "storage.undeclared-path", file=source.label, path=source.label
            ),
        )
    if name is None:
        return None, None, missing("/metadata/name")
    if not is_name(name):
        return (
            None,
            None,
            catalog.make(
                "content-kinds.invalid-name",
                file=source.label,
                name=name,
                category="validation",
            ),
        )
    namespace = metadata.get("namespace") or ROOT
    for item in snapshot.items:
        same = item.kind == kind and item.metadata.get("name") == name
        if same and item.namespace != namespace:
            return (
                None,
                None,
                catalog.make(
                    "ontology.duplicate-name",
                    file=source.label,
                    pointer="/metadata/name",
                    constraint="PK-MODEL-010",
                    kind=kind,
                    name=name,
                ),
            )
    base = f"{ctx.project.content_directory}/{info.location}"
    if info.layout == DIRECTORY_LAYOUT:
        contents = {f"{base}/{name}/{SKILL_JSON}": dumps(doc).encode("utf-8")}
        if source.companion is not None:
            contents[f"{base}/{name}/{SKILL_MD}"] = source.companion
    elif info.format == MARKDOWN:
        contents = {f"{base}/{name}.md": source.data}
    else:
        contents = {f"{base}/{name}.json": dumps(doc).encode("utf-8")}
    return contents, f"{kind}/{namespace}/{name}", None


def run(ctx: Context, request: ApplyRequest) -> OperationResult:
    opened = open_snapshot(ctx)
    if opened.snapshot is None:
        return result(ctx, COMMAND, diagnostics=opened.diagnostics)
    snapshot = opened.snapshot
    sources, problems, bound = _collect(ctx, request)
    contents: dict[str, bytes] = {}
    owners: dict[str, str] = {}
    for source in sources:
        placed, typed, problem = _place(ctx, snapshot, source)
        if problem is not None:
            problems.append(problem)
            continue
        for path, data in placed.items():
            if path in contents and contents[path] != data:
                problems.append(
                    ctx.catalog.make(
                        "ontology.duplicate-name",
                        file=source.label,
                        pointer="/metadata/name",
                        constraint="PK-MODEL-010",
                        kind=typed.split("/")[0],
                        name=typed.split("/")[-1],
                    )
                )
            contents[path] = data
            owners[path] = typed
    if not any(d.is_error for d in problems):
        problems += validate_planned(ctx, contents)
    if any(d.is_error for d in problems):
        return result(ctx, COMMAND, diagnostics=problems, snapshot=snapshot)
    plan = build_plan(
        ctx.fs,
        operation=COMMAND,
        root=snapshot.root,
        release=ctx.release,
        contents=contents,
        inputs={**bound_inputs(ctx, snapshot), **bound},
    )
    written = write(ctx, plan, request.dry_run, request.yes)
    names = list(dict.fromkeys(owners[change.path] for change in plan.changes))
    return result(
        ctx,
        COMMAND,
        diagnostics=problems,
        snapshot=snapshot,
        plan=plan,
        written=written,
        names=names,
    )
