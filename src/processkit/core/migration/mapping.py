"""Interpreter of the mapping table, with the supplement and the
annotations (PK-MIG-014 to -017; PK1-P7 plan 4.6 to 4.8, readings
E-04, N-08, N-18, N-23 and review finding 9). Pure: values in, a
draft of the converted item out."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from typing import Any

from processkit.core.kernel.diagnostics import Diagnostic, DiagnosticCatalog
from processkit.core.kernel.jcs import canonical_bytes
from processkit.core.migration import transforms
from processkit.core.migration.model import (
    ANNOTATED,
    KEPT,
    MAPPED,
    SKILL,
    SUPPLEMENT,
    FieldEntry,
    V0Source,
)
from processkit.core.migration.transforms import SKIP, Env

BODY = "body"
MAX_ANNOTATIONS = 64
MAX_KEY = 317
MAX_VALUE = 4096
_MISSING = object()


@dataclass
class Draft:
    """A converted item before it is placed. ``name`` is the derived
    v1 name (any value, unchecked); ``document`` has no annotations
    yet when ``actions`` block the item."""

    source: V0Source
    target_kind: str
    name: Any
    document: dict[str, Any]
    body: str | None
    entries: list[FieldEntry] = field(default_factory=list)
    actions: list[Diagnostic] = field(default_factory=list)


def escape(part: str) -> str:
    return part.replace("~", "~0").replace("/", "~1")


def members(front: Mapping[str, Any], expand: list[str]) -> dict[str, Any]:
    """Pointer -> value of every member with a treatment: the members
    of the root and of each expanded mapping (E-04)."""
    out: dict[str, Any] = {}

    def walk(prefix: str, node: Mapping[str, Any]) -> None:
        for key, value in node.items():
            pointer = f"{prefix}/{escape(str(key))}"
            if pointer in expand and isinstance(value, dict):
                walk(pointer, value)
            else:
                out[pointer] = value

    walk("", front)
    return out


def _set(document: dict[str, Any], pointer: str, value: Any) -> None:
    parts = pointer.split("/")[1:]
    node = document
    for part in parts[:-1]:
        node = node.setdefault(part, {})
    node[parts[-1]] = value


def convert(
    source: V0Source,
    table: Mapping[str, Any],
    env: Env,
    supplement_valid: Callable[[Any], bool],
    catalog: DiagnosticCatalog,
    target_file: Callable[[Any, str], str | None],
) -> Draft:
    """Apply one mapping of the table to one source. ``target_file``
    gives the target path of a kept skill file for a name, or None."""
    prefix = table["annotationPrefix"]
    skill = source.kind == SKILL
    found = members(source.front, table["expand"])
    draft = Draft(source, table["targetKind"], None, {}, None)
    document = draft.document
    entries = draft.entries
    where = table["supplement"]
    given = found.get(where, _MISSING)
    extra: dict[str, Any] = {}
    named = _MISSING
    if given is not _MISSING:
        entries.append(FieldEntry(where, SUPPLEMENT, None))
        valid = supplement_valid(given) and not (skill and "name" in given)
        if not valid:
            draft.actions.append(
                catalog.make(
                    "migration.invalid-supplement",
                    file=source.path,
                    pointer=where,
                    path=source.path,
                    reason="only the members name and spec are allowed, "
                    "and name is not allowed for a skill",
                )
            )
        else:
            extra = dict(given.get("spec", {}))
            named = given.get("name", _MISSING)
    set_by_supplement = {f"/spec/{key}" for key in extra}
    if named is not _MISSING:
        set_by_supplement.add("/metadata/name")

    for entry in table["fixed"]:
        _set(document, entry["target"], entry["value"])
    carried: set[str] = set()
    explicit: set[str] = set()
    reason: Any = SKIP
    has_body_row = False
    for row in table["rows"]:
        pointer = row["source"]
        treatment = row["treatment"]
        value = source.body if pointer == BODY else found.get(pointer, _MISSING)
        if value is _MISSING or treatment == SUPPLEMENT:
            continue
        if treatment == ANNOTATED:
            explicit.add(pointer)
            continue
        target = row["target"]
        transform = row["transform"]
        if target in set_by_supplement:
            continue
        if transform == "selects-mapping":
            result: Any = None
        elif transform == "const":
            result = row["value"]
        elif transform == "rationale-body":
            reason = result = transforms.rationale(value)
        elif transform == "body-append":
            has_body_row = True
            result = None
        else:
            result = transforms.BY_NAME[transform](value, env)
        if result is SKIP:
            continue
        carried.add(pointer)
        entries.append(FieldEntry(pointer, MAPPED, target))
        if target not in (None, BODY):
            _set(document, target, result)
    if has_body_row:
        draft.body = transforms.compose_body(reason, source.body)

    derived = table.get("name")
    if named is not _MISSING:
        draft.name = named
    elif derived is not None:
        made = transforms.name_from_id(found.get(derived["source"]))
        draft.name = None if made is SKIP else made
    else:
        draft.name = document.get("metadata", {}).get("name")
    if draft.name is not None:
        _set(document, "/metadata/name", draft.name)
    for key, value in extra.items():
        _set(document, f"/spec/{key}", value)

    if skill:
        kept = target_file(draft.name, "SKILL.md")
        for pointer in found:
            if pointer not in carried and pointer != where:
                entries.append(FieldEntry(pointer, KEPT, kept))
        if BODY not in carried:
            entries.append(FieldEntry(BODY, KEPT, kept))
        for relative, _ in source.files:
            entries.append(
                FieldEntry(relative, KEPT, target_file(draft.name, relative))
            )
        return draft

    # Annotations: explicit rows always; any member no row carried.
    pending: list[tuple[str, Any]] = []
    for pointer, value in found.items():
        if pointer == where:
            continue
        if pointer in explicit or pointer not in carried:
            pending.append((pointer, value))
    if BODY in explicit or BODY not in carried:
        pending.append((BODY, source.body))
    annotations: dict[str, str] = {}
    for pointer, value in pending:
        is_body = pointer == BODY
        key = prefix + (BODY if is_body else pointer[1:])
        text = value if is_body else canonical_bytes(value).decode("utf-8")
        entries.append(FieldEntry(pointer, ANNOTATED, key))
        problem = None
        if key in annotations:
            problem = "two fields get the same annotation key"
        elif len(key) > MAX_KEY:
            problem = f"the annotation key is longer than {MAX_KEY} characters"
        elif len(text) > MAX_VALUE:
            problem = f"the value is longer than {MAX_VALUE} characters"
        elif len(annotations) >= MAX_ANNOTATIONS:
            problem = f"more than {MAX_ANNOTATIONS} annotations are needed"
        if problem is not None:
            draft.actions.append(
                catalog.make(
                    "migration.field-not-preservable",
                    file=source.path,
                    pointer=None if is_body else pointer,
                    path=source.path,
                    field=pointer,
                    reason=problem,
                )
            )
            continue
        annotations[key] = text
    if annotations:
        _set(document, "/metadata/annotations", annotations)
    return draft
