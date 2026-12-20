"""``processkit validate`` and the MCP ``validate`` tool
(PK-CLI-042, PK-CLI-043, PK-CONT-012, PK-CONT-022)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from processkit.core.kernel.diagnostics import Diagnostic
from processkit.core.kernel.digest import sha256_digest
from processkit.core.kernel.result import OperationResult
from processkit.core.ontology.kinds import MARKDOWN
from processkit.core.operations.common import (
    LOCK_OUTDATED,
    check_cancelled,
    repository_diagnostics,
    result,
    tables,
)
from processkit.core.operations.context import Context
from processkit.core.operations.repository import make_loader, open_snapshot
from processkit.core.operations.selection import select_items
from processkit.core.repository.itemset import DRAFT_FILE, Item
from processkit.core.serving.status import list_status
from processkit.core.text.encoding import TextError, decode_text

COMMAND = "validate"


@dataclass(frozen=True)
class ValidateRequest:
    kind: str | None = None
    names: tuple[str, ...] = ()
    namespace: str | None = None
    files: tuple[str, ...] = ()
    draft: bytes | None = None
    exact: bool = False


def run(ctx: Context, request: ValidateRequest) -> OperationResult:
    if request.draft is not None:
        return _draft(ctx, request)
    opened = open_snapshot(ctx)
    if opened.snapshot is None:
        return result(ctx, COMMAND, diagnostics=opened.diagnostics)
    snapshot = opened.snapshot
    items, problems = select_items(
        ctx,
        snapshot,
        request.kind,
        request.names,
        request.namespace,
        request.files,
    )
    found: list[Diagnostic] = list(problems)
    found += repository_diagnostics(snapshot, COMMAND)
    for item in items:
        found += item.diagnostics
    commit = snapshot.revision["commit"]
    shown = sorted(
        (item for item in items if item.identified and not item.shadow),
        key=lambda item: (
            snapshot.kinds.order(item.kind or ""),
            item.namespace,
            item.name,
        ),
    )
    rows = [
        {
            "ref": {"kind": i.kind, "namespace": i.namespace, "name": i.name},
            "status": list_status(i, commit),
        }
        for i in shown
    ]
    failed = any(d.is_error or d.code == LOCK_OUTDATED for d in found)
    data = {"outcome": "invalid" if failed else "valid", "items": rows}
    return result(ctx, COMMAND, data=data, diagnostics=found, snapshot=snapshot)


def _draft(ctx: Context, request: ValidateRequest) -> OperationResult:
    """Validate one draft as one item; nothing is written."""
    catalog = ctx.catalog
    data = request.draft or b""
    opened = open_snapshot(ctx)
    if opened.snapshot is None:
        return result(ctx, COMMAND, diagnostics=opened.diagnostics)
    kinds, registry = tables(ctx, opened.snapshot)
    info = None
    instance = None
    if request.kind is not None:
        if request.exact:
            info = kinds.get(request.kind)
        else:
            info = kinds.resolve(request.kind)
        if info is None and registry.is_instance(request.kind):
            # An instance concept is no kind; the draft is validated and
            # fails with ontology.instance-kind (PK-MODEL-003).
            instance = request.kind
        elif info is None:
            made = catalog.make("content-kinds.unknown-kind", kind=request.kind)
            return result(
                ctx, COMMAND, diagnostics=[made], snapshot=opened.snapshot
            )

    def failed(made: Diagnostic) -> OperationResult:
        payload = {"kind": info.kind, "outcome": "invalid"} if info else None
        return result(
            ctx,
            COMMAND,
            data=payload,
            diagnostics=[made],
            snapshot=opened.snapshot,
        )

    limit = ctx.settings.limits.file_bytes
    if len(data) > limit:
        return failed(
            catalog.make(
                "security.limit-exceeded",
                file=DRAFT_FILE,
                evidence={"limit": "limits.file-bytes", "maximum": limit},
                limit="limits.file-bytes",
                maximum=limit,
            )
        )
    loader = make_loader(ctx)
    try:
        text = decode_text(data)
        markdown = info.format == MARKDOWN if info else text.startswith("---")
        doc, body = loader.parse_document(text, markdown)
    except TextError as error:
        return failed(
            catalog.make(
                error.code,
                file=DRAFT_FILE,
                evidence=error.evidence,
                **error.facts,
            )
        )
    assert doc is not None
    if info is not None and "kind" not in doc:
        doc = {**doc, "kind": info.kind}
    elif instance is not None and "kind" not in doc:
        doc = {**doc, "kind": instance}
    kind = doc.get("kind")
    if not isinstance(kind, str):
        return failed(
            catalog.make(
                "ontology.missing-field",
                file=DRAFT_FILE,
                pointer="/kind",
                constraint="PK-CLI-042",
                field="/kind",
            )
        )
    item = Item(
        DRAFT_FILE, sha256_digest(data), kind, doc=doc, body=body, draft=True
    )
    check_cancelled(ctx)
    checked = open_snapshot(ctx, draft=item)
    assert checked.snapshot is not None
    found = list(item.diagnostics)
    expected = info.kind if info is not None else instance
    if expected is not None and kind != expected:
        found.append(
            catalog.make(
                "ontology.schema-violation",
                file=DRAFT_FILE,
                pointer="/kind",
                constraint="PK-CLI-042",
                reason=f"the draft is not a {expected}",
            )
        )
    payload: dict[str, Any] = {
        "kind": expected or kind,
        "outcome": "invalid" if any(d.is_error for d in found) else "valid",
    }
    return result(
        ctx, COMMAND, data=payload, diagnostics=found, snapshot=opened.snapshot
    )
