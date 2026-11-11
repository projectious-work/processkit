"""Level and section views of every kind (content-kinds@v1 ``levels``;
PK-CONT-001, -013, -015, -018)."""

from __future__ import annotations

import base64
import copy
from typing import Any

from processkit.core.kinds.skill import is_script
from processkit.core.repository.itemset import Item
from processkit.core.repository.loader import SKILL_MD
from processkit.core.text.headings import heading_index, section_body

_COMMON = ("title", "summary", "triggers", "applicability")
_LEVEL_0 = {
    "Standard": ("version",),
    "ProcessSpecification": ("version",),
    "Skill": ("version",),
    "DecisionRecord": ("status", "date"),
}
_PROCESS_1 = (
    "status",
    "owner",
    "workItemType",
    "instanceSystem",
    "shape",
    "decisions",
    "final",
    "overrides",
)
_DECISION_1 = ("deciders", "decision", "consequences", "supersedes")
CONTENT_KINDS = (
    "Standard",
    "ProcessSpecification",
    "Skill",
    "MCPServer",
    "DecisionRecord",
    "Document",
)


class UnknownSection(Exception):
    """The item has no section with the requested key."""


def _pick(spec: Any, names: tuple[str, ...]) -> dict[str, Any]:
    return {name: copy.deepcopy(spec[name]) for name in names if name in spec}


def _skill_index(item: Item) -> list[dict[str, Any]]:
    return [
        {"path": path, "script": is_script(path, item.files[path])}
        for path in sorted(item.files)
        if path != SKILL_MD
    ]


def _decision_sections(item: Item) -> list[str]:
    out = []
    if "context" in item.spec:
        out.append("context")
    if item.spec.get("alternatives"):
        out.append("alternatives")
    if (item.body or "").strip():
        out.append("notes")
    return out


def view(item: Item, level: int, section: str | None = None) -> dict[str, Any]:
    """Serve ``item`` at a level; level 2 needs ``section``."""
    kind = item.kind or ""
    out: dict[str, Any] = {
        "kind": kind,
        "metadata": {"name": item.name, "namespace": item.namespace},
    }
    disclosure: dict[str, Any] = {"level": level}
    out["disclosure"] = disclosure
    if not item.valid:
        return out
    out["metadata"]["labels"] = dict(item.labels)
    spec = item.spec
    content = kind in CONTENT_KINDS
    if content:
        shown = _pick(spec, _COMMON + _LEVEL_0.get(kind, ()))
    else:
        shown = _pick(spec, ("title",))
    if kind == "Document":
        headings = heading_index(item.body or "")
        disclosure["index"] = [heading.entry() for heading in headings]
    if level == 1:
        if kind == "Standard":
            shown = {
                k: copy.deepcopy(v) for k, v in spec.items() if k != "sections"
            }
            disclosure["index"] = [
                {"id": entry["id"], "title": entry["title"]}
                for entry in spec.get("sections", ())
            ]
        elif kind == "ProcessSpecification":
            shown.update(_pick(spec, _PROCESS_1))
            machine = spec["stateMachine"]
            shown["stateMachine"] = {
                "initial": machine["initial"],
                "states": [
                    {
                        "id": state["id"],
                        "title": state["title"],
                        "terminal": state.get("terminal", False),
                    }
                    for state in machine["states"]
                ],
                "transitions": [_outline(t) for t in machine["transitions"]],
            }
            disclosure["index"] = [
                {"id": state["id"], "title": state["title"]}
                for state in machine["states"]
            ]
        elif kind == "Skill":
            shown = copy.deepcopy(dict(spec))
            disclosure["body"] = item.body or ""
            disclosure["index"] = _skill_index(item)
        elif kind == "DecisionRecord":
            shown.update(_pick(spec, _DECISION_1))
            disclosure["index"] = [
                {"id": key} for key in _decision_sections(item)
            ]
        elif kind != "Document":
            shown = copy.deepcopy(dict(spec))
    elif level == 2:
        disclosure["section"] = _section(item, kind, section or "")
    out["spec"] = shown
    return out


def _outline(transition: Any) -> dict[str, Any]:
    out = _pick(transition, ("from", "to", "title", "roles"))
    if "gates" in transition:
        out["gates"] = [
            {"id": gate["id"], "title": gate["title"]}
            for gate in transition["gates"]
        ]
    return out


def _section(item: Item, kind: str, key: str) -> dict[str, Any]:
    spec = item.spec
    if kind == "Standard":
        for entry in spec.get("sections", ()):
            if entry["id"] == key:
                return copy.deepcopy(entry)
    elif kind == "ProcessSpecification":
        machine = spec["stateMachine"]
        for state in machine["states"]:
            if state["id"] != key:
                continue
            out = copy.deepcopy(state)
            out["transitions"] = []
            for transition in machine["transitions"]:
                if transition["from"] != key:
                    continue
                full = copy.deepcopy(transition)
                for gate in full.get("gates", ()):
                    gate.setdefault("blocking", True)
                out["transitions"].append(full)
            return out
    elif kind == "Skill":
        if key != SKILL_MD and key in item.files:
            data = item.files[key]
            try:
                content, encoding = data.decode("utf-8"), "utf-8"
            except UnicodeDecodeError:
                content = base64.b64encode(data).decode("ascii")
                encoding = "base64"
            return {
                "path": key,
                "script": is_script(key, data),
                "encoding": encoding,
                "content": content,
            }
    elif kind == "DecisionRecord":
        if key in _decision_sections(item):
            if key == "context":
                return {"id": key, "body": spec["context"]}
            if key == "alternatives":
                return {"id": key, "alternatives": copy.deepcopy(spec[key])}
            return {"id": key, "body": item.body}
    elif kind == "Document":
        body = item.body or ""
        for heading in heading_index(body):
            if heading.id == key:
                return {**heading.entry(), "body": section_body(body, heading)}
    raise UnknownSection(key)
