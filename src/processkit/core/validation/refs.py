"""Typed references in ``spec``: where they are and how they resolve
(PK-MODEL-021, -023, -071; content-kinds@v1 ``fields``)."""

from __future__ import annotations

from collections.abc import Iterator
from typing import Any

from processkit.core.kernel.schemas import to_pointer
from processkit.core.ontology.references import ROOT, TypedRef, parse_ref

ERROR = "error"
WARNING = "warning"
_STATE = ("stateMachine", "states", "*")
_GATE = ("stateMachine", "transitions", "*", "gates", "*")

# kind -> [(path pattern below spec, kind prefix or None, severity)]
REFERENCE_FIELDS: dict[str, list[tuple[tuple[str, ...], str | None, str]]] = {
    "Standard": [
        (("references", "*", "ref"), None, ERROR),
        (("supersedes", "*"), "Standard", ERROR),
        (("decisions", "*"), "DecisionRecord", ERROR),
    ],
    "ProcessSpecification": [
        (("instanceSystem", "mcpServer"), None, ERROR),
        (("decisions", "*"), "DecisionRecord", ERROR),
        ((*_STATE, "references", "*"), None, ERROR),
        ((*_STATE, "inputs", "*", "ref"), None, ERROR),
        ((*_STATE, "artifacts", "*", "template"), None, ERROR),
        (("stateMachine", "transitions", "*", "roles", "*"), None, ERROR),
        ((*_GATE, "validator", "mcpServer"), None, ERROR),
        ((*_GATE, "validator", "standard"), None, ERROR),
        ((*_GATE, "authority", "*"), None, ERROR),
        ((*_GATE, "waiver", "authority", "*"), None, ERROR),
    ],
    "Skill": [
        (("dependencies", "*"), None, ERROR),
        (("requiredMcpServers", "*"), None, ERROR),
        (("agent", "persona"), None, ERROR),
    ],
    "DecisionRecord": [(("supersedes", "*"), None, ERROR)],
    "Container": [(("parent",), None, None)],
    "Role": [(("capabilities", "*"), None, WARNING)],
    "Binding": [
        (("subject",), None, ERROR),
        (("target",), None, ERROR),
        (("scope",), None, ERROR),
    ],
}


def _matches(pattern: tuple[str, ...], path: tuple[Any, ...]) -> bool:
    return len(pattern) == len(path) and all(
        want == "*" or want == have
        for want, have in zip(pattern, path, strict=True)
    )


def _strings(node: Any, path: tuple[Any, ...]) -> Iterator[tuple[tuple, str]]:
    if isinstance(node, str):
        yield path, node
    elif isinstance(node, dict):
        for key, value in node.items():
            yield from _strings(value, (*path, key))
    elif isinstance(node, list):
        for index, value in enumerate(node):
            yield from _strings(value, (*path, index))


def find_references(
    kind: str, spec: Any
) -> list[tuple[str, str, TypedRef | None, str | None]]:
    """Typed references of a spec in document order.

    Each entry is (pointer, text as written, parsed reference, severity).
    """
    fields = REFERENCE_FIELDS.get(kind, ())
    out = []
    for path, text in _strings(spec, ()):
        shape = tuple("*" if isinstance(part, int) else part for part in path)
        for pattern, prefix, severity in fields:
            if _matches(pattern, shape):
                full = f"{prefix}/{text}" if prefix else text
                pointer = "/spec" + to_pointer(path)
                out.append((pointer, full, parse_ref(full), severity))
                break
    return out


def target_key(ref: TypedRef, unscoped: set[str]) -> tuple[str, str, str]:
    """Identity a reference names (PK-MODEL-071)."""
    if ref.kind in unscoped:
        return (ref.kind, ROOT, ref.name)
    return (ref.kind, ref.namespace or ROOT, ref.name)
