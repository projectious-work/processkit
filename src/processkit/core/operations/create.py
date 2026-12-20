"""``processkit create TYPE NAME`` (PK-CONT-020)."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass

from processkit.core import paths
from processkit.core.kernel.diagnostics import Diagnostic
from processkit.core.kernel.result import OperationResult
from processkit.core.ontology.kinds import KindInfo
from processkit.core.ontology.references import ROOT, is_name
from processkit.core.operations.common import resolve_kind, result
from processkit.core.operations.context import Context
from processkit.core.operations.planned import (
    bound_inputs,
    validate_planned,
    write,
)
from processkit.core.operations.repository import open_snapshot
from processkit.core.text.jsonio import dumps
from processkit.core.writes.pipeline import NONE
from processkit.core.writes.plan import build_plan

COMMAND = "create"
_NAME_LINE = re.compile(r"^(\s*)name: \S+$", re.MULTILINE)


@dataclass(frozen=True)
class CreateRequest:
    kind: str
    name: str
    namespace: str | None = None
    dry_run: str = NONE
    yes: bool = False


def fill_template(
    data: bytes, source: str, name: str, namespace: str | None
) -> bytes:
    """Replace the placeholder name; a literal substitution (I-12)."""
    if source.endswith(".json"):
        document = json.loads(data)
        document["metadata"]["name"] = name
        if namespace:
            document["metadata"]["namespace"] = namespace
        return dumps(document).encode("utf-8")
    text = data.decode("utf-8")
    match = _NAME_LINE.search(text)
    if match is None:
        return data
    line = f"{match.group(1)}name: {name}"
    if namespace and match.group(1):
        line += f"\n{match.group(1)}namespace: {namespace}"
    return (text[: match.start()] + line + text[match.end() :]).encode("utf-8")


def _no_template(ctx: Context, info: KindInfo, name: str) -> Diagnostic:
    """``content-kinds.no-template``. For a kind of the release that has
    a location, the fix names the file to write and the members its
    published schema requires (PK1-P6 F-05). Both come from release
    data; of the invocation only a valid name is repeated."""
    catalog = ctx.catalog
    code = "content-kinds.no-template"
    path = info.item_path(name if is_name(name) else "<name>")
    if path is None or info.schema is None or info.extension is not None:
        return catalog.make(code, kind=info.kind)
    schemas = ctx.services.schemas
    schema = schemas.schema(info.schema)
    properties = schema.get("properties", {})
    members: list[str] = []
    for member in schema.get("required", ()):
        _, node = schemas.deref(info.schema, properties.get(member, {}))
        inner = node.get("required", ()) if isinstance(node, dict) else ()
        members += [f"{member}.{name}" for name in inner] or [member]
    return catalog.make(
        code,
        kind=info.kind,
        variant="release-kind",
        path=f"{ctx.project.content_directory}/{path}",
        members=", ".join(members),
        api=properties.get("apiVersion", {}).get("const", ""),
    )


def run(ctx: Context, request: CreateRequest) -> OperationResult:
    opened = open_snapshot(ctx)
    if opened.snapshot is None:
        return result(ctx, COMMAND, diagnostics=opened.diagnostics)
    snapshot = opened.snapshot
    catalog = ctx.catalog

    def fail(made) -> OperationResult:
        return result(ctx, COMMAND, diagnostics=[made], snapshot=snapshot)

    info, problems = resolve_kind(ctx, snapshot, request.kind)
    if info is None:
        return fail(problems[0])
    if not info.templates or info.location is None:
        return fail(_no_template(ctx, info, request.name))
    name = request.name
    try:
        escaped = paths.normalize(name) != name or "/" in name
    except paths.PathError:
        escaped = True
    if escaped and (
        ".." in name.split("/") or name.startswith("/") or "\0" in name
    ):
        return fail(
            catalog.make("storage.path-traversal", path=name, category="usage")
        )
    if not is_name(name):
        return fail(catalog.make("content-kinds.invalid-name", name=name))
    namespace = request.namespace or ROOT
    for item in snapshot.items:
        same = item.kind == info.kind and item.metadata.get("name") == name
        if same and item.namespace != namespace:
            return fail(
                catalog.make(
                    "ontology.duplicate-name",
                    file=item.path,
                    pointer="/metadata/name",
                    constraint="PK-MODEL-010",
                    kind=info.kind,
                    name=name,
                )
            )
    declared = namespace if namespace != ROOT else None
    base = f"{ctx.project.content_directory}/{info.location}"
    contents = {
        f"{base}/{target.format(name=name)}": fill_template(
            ctx.services.template(source),
            source,
            name,
            None if target.endswith("SKILL.md") else declared,
        )
        for source, target in info.templates
    }
    plan = build_plan(
        ctx.fs,
        operation=COMMAND,
        root=snapshot.root,
        release=ctx.release,
        contents=contents,
        inputs=bound_inputs(ctx, snapshot),
    )
    written = write(
        ctx,
        plan,
        request.dry_run,
        request.yes,
        checks=lambda: validate_planned(ctx, contents),
    )
    names = [f"{info.kind}/{namespace}/{name}"] if plan.changes else []
    return result(
        ctx, COMMAND, snapshot=snapshot, plan=plan, written=written, names=names
    )
