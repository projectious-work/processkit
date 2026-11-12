"""What a release schema allows, in words for a message (PK1-P6 F-04).

A schema violation names its keyword in ``constraint``. Where that
keyword states a fixed set (``enum``, ``const``, members that exclude
each other), the message can say the set. The words are a function of
``constraint`` and of the schemas of the release, and of nothing else:
never of the offending value (PK-SEC-022), and never of a schema that
repository content or an OntologyExtension contributes, because the
store that is asked holds the release schemas only.
"""

from __future__ import annotations

import json
from collections.abc import Iterable
from dataclasses import replace
from typing import Any

from processkit.core.kernel.diagnostics import Diagnostic, DiagnosticCatalog
from processkit.core.kernel.schemas import SchemaStore

CODES = frozenset(
    {
        "ontology.schema-violation",
        "content-kinds.schema-violation",
        "access.schema-violation",
    }
)
_WORDS = 180


def _listed(values: Iterable[Any]) -> str:
    return ", ".join(json.dumps(value, ensure_ascii=False) for value in values)


def _members(branch: Any) -> list[str] | None:
    """The members of a branch that only requires members."""
    if not isinstance(branch, dict) or set(branch) != {"required"}:
        return None
    names = branch["required"]
    if not names or not all(isinstance(name, str) for name in names):
        return None
    return list(names)


def _words(keyword: str, value: Any) -> str | None:
    if keyword == "enum" and isinstance(value, list) and value:
        return "allowed values: " + _listed(value)
    if keyword == "const":
        return "required value: " + _listed([value])
    if keyword == "not":
        names = _members(value)
        if names is None:
            return None
        if len(names) == 1:
            return f"the member {names[0]} is not allowed here"
        return "these members are not allowed together: " + ", ".join(names)
    if keyword in ("oneOf", "anyOf") and isinstance(value, list):
        branches = [_members(branch) for branch in value]
        if not branches or any(branch is None for branch in branches):
            return None
        groups = "; ".join(" and ".join(branch or ()) for branch in branches)
        how = "exactly one" if keyword == "oneOf" else "at least one"
        return f"{how} of these is required: {groups}"
    return None


def allowed(store: SchemaStore, constraint: str | None) -> str | None:
    """Words for the keyword at ``constraint``, or None when the
    keyword is not in a schema of ``store`` or states no fixed set."""
    if not constraint or "#" not in constraint:
        return None
    try:
        _, parts, value = store.walk(constraint, ())
    except (KeyError, IndexError, TypeError, ValueError):
        return None
    if not parts:
        return None
    words = _words(parts[-1], value)
    if words is None or "\n" in words:
        return None
    return words if len(words) <= _WORDS else words[: _WORDS - 1] + "…"


def explained(
    diagnostics: Iterable[Diagnostic],
    store: SchemaStore,
    catalog: DiagnosticCatalog,
) -> list[Diagnostic]:
    """The diagnostics, with the message of each generic schema
    violation completed by what its keyword allows. Only ``message``
    changes; a message that already says more than the keyword is kept."""
    out = []
    for made in diagnostics:
        words = allowed(store, made.constraint) if made.code in CODES else None
        if words is not None:
            keyword = (made.constraint or "").rsplit("/", 1)[-1]
            reason = f"keyword {keyword}"
            if made.message == catalog.make(made.code, reason=reason).message:
                text = catalog.make(made.code, reason=f"{reason}; {words}")
                made = replace(made, message=text.message)
        out.append(made)
    return out
