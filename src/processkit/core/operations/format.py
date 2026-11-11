"""``processkit format`` (PK-STORE-050)."""

from __future__ import annotations

from dataclasses import dataclass

from processkit.core.config.project import FILE_NAME
from processkit.core.kernel.diagnostics import Diagnostic
from processkit.core.kernel.digest import sha256_digest
from processkit.core.kernel.result import OperationResult
from processkit.core.operations.common import result
from processkit.core.operations.context import Context
from processkit.core.operations.planned import write
from processkit.core.operations.repository import make_loader, open_snapshot
from processkit.core.operations.selection import select_items
from processkit.core.repository.itemset import Item
from processkit.core.repository.loader import SKILL_JSON, SKILL_MD
from processkit.core.text import frontmatter
from processkit.core.text.encoding import TextError
from processkit.core.text.jsonio import dumps, parse_json
from processkit.core.writes.pipeline import NONE
from processkit.core.writes.plan import build_plan

COMMAND = "format"


@dataclass(frozen=True)
class FormatRequest:
    kind: str | None = None
    names: tuple[str, ...] = ()
    namespace: str | None = None
    files: tuple[str, ...] = ()
    dry_run: str = NONE
    yes: bool = False


def formatted(data: bytes, markdown: bool, limits) -> bytes:
    """Deterministic form of one file; raises ``TextError``."""
    if data.startswith(b"\xef\xbb\xbf"):
        raise TextError("storage.invalid-encoding")
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        raise TextError("storage.invalid-encoding") from None
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    if not markdown:
        return dumps(parse_json(text, limits)).encode("utf-8")
    meta, parts = frontmatter.parse(text, limits)
    if parts.form == frontmatter.JSON:
        assert meta is not None
        text = frontmatter.join_json(meta, parts.body)
    if text:
        text = text.rstrip("\n") + "\n"
    return text.encode("utf-8")


def _targets(item: Item) -> list[str]:
    out = [item.path]
    if item.path.endswith("/" + SKILL_JSON):
        body = item.path[: -len(SKILL_JSON)] + SKILL_MD
        if body in item.file_digests:
            out.append(body)
    return out


def run(ctx: Context, request: FormatRequest) -> OperationResult:
    opened = open_snapshot(ctx, needs_upstreams=False)
    assert opened.snapshot is not None
    snapshot = opened.snapshot
    items, problems = select_items(
        ctx,
        snapshot,
        request.kind,
        request.names,
        request.namespace,
        request.files,
    )
    if any(d.is_error for d in problems):
        return result(ctx, COMMAND, diagnostics=problems, snapshot=snapshot)
    loader = make_loader(ctx)
    contents: dict[str, bytes] = {}
    owners: dict[str, Item] = {}
    found: list[Diagnostic] = []
    for item in items:
        for path in _targets(item):
            data, problem = loader.read(path, item.location_kind == "Document")
            if data is None:
                unread = item.doc is None and item.diagnostics
                found += item.diagnostics if unread else [problem]
                continue
            try:
                contents[path] = formatted(
                    data, path.endswith(".md"), ctx.settings.limits
                )
                owners[path] = item
            except TextError as error:
                found.append(
                    ctx.catalog.make(
                        error.code,
                        file=path,
                        evidence=error.evidence,
                        **error.facts,
                    )
                )
    plan = build_plan(
        ctx.fs,
        operation=COMMAND,
        root=snapshot.root,
        release=ctx.release,
        contents=contents,
        inputs={FILE_NAME: sha256_digest(ctx.project_bytes or b"")},
    )
    written = write(ctx, plan, request.dry_run, request.yes)
    names = list(
        dict.fromkeys(
            owners[change.path].typed_name()
            for change in plan.changes
            if owners[change.path].identified
        )
    )
    return result(
        ctx,
        COMMAND,
        diagnostics=found,
        snapshot=snapshot,
        plan=plan,
        written=written,
        names=names,
    )
