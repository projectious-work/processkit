"""The level-0 connection briefing (PK-MCP-010 to -012, -055, -070;
``interfaces.yaml`` ``briefing``; baseline N-07 to N-09).

A pure function of the snapshot, the access set, the pinned set, and
the budget (invariant I-24): LF line endings, one LF at the end."""

from __future__ import annotations

import unicodedata
from collections.abc import Mapping, Sequence
from typing import Any

from processkit.core.ports import AccessSet
from processkit.core.repository.itemset import Item, Snapshot
from processkit.core.serving.profiles import profiles_within, within

INDEX_KINDS = ("Standard", "ProcessSpecification", "Skill", "MCPServer")
FULL = "full"
SUMMARIZED = "summarized"
FALLBACK = "fallback"
NONE = "(none)"
TASK = (
    "## Start of a task",
    "",
    "Call get_context at the start of every task, with the task",
    "description and, when known, profiles and paths. Use get to load more",
    "detail one level at a time.",
)
OVER_BUDGET = "The always-on rules and the index exceed the briefing budget."


def neutral(value: Any) -> str:
    """Text on one line: every run of control characters and line or
    paragraph separators becomes one space, so content cannot forge a
    heading of the briefing (baseline N-08)."""
    out: list[str] = []
    gap = False
    for character in str(value):
        if unicodedata.category(character) in ("Cc", "Zl", "Zp"):
            gap = True
            continue
        if gap and out:
            out.append(" ")
        gap = False
        out.append(character)
    return "".join(out).strip()


def _key(item: Item) -> tuple[str, str]:
    return (item.namespace, item.name or "")


def _may(access: AccessSet, verb: str, item: Item) -> bool:
    return access.may(verb, item.kind or "", item.namespace, item.name or "")


def _head(
    revision: Mapping[str, Any] | None, pinned: Sequence[str]
) -> list[str]:
    commit = revision["commit"] if revision else None
    line = f"Revision: {commit or 'none'}"
    if revision and revision["uncommitted"]:
        line += " (uncommitted)"
    lines = ["# processkit briefing", "", line]
    if pinned:
        lines.append("Pinned profiles: " + ", ".join(sorted(pinned)))
    return lines


def _rules(
    items: Sequence[Item], access: AccessSet, pinned: Sequence[str]
) -> list[str]:
    """Blocks of the always-on Standards the principal may get."""
    blocks: list[str] = []
    standards = [
        item
        for item in items
        if item.kind == "Standard"
        and item.valid
        and item.spec.get("alwaysOn") is True
        and _may(access, "get", item)
        and (not pinned or within(item, pinned))
    ]
    for item in sorted(standards, key=_key):
        lines = []
        for rule in item.spec.get("rules", ()):
            declared = rule.get("profiles")
            if pinned and not profiles_within(declared, pinned):
                continue
            lines.append(
                f"- {neutral(rule.get('id', ''))} "
                f"{neutral(rule.get('level', ''))}: "
                f"{neutral(rule.get('text', ''))}"
            )
        if not lines:
            continue
        if blocks:
            blocks.append("")
        spec = item.spec
        blocks.append(
            f"### {neutral(spec.get('title', ''))} (Standard/"
            f"{item.namespace}/{item.name} {neutral(spec.get('version', ''))})"
        )
        blocks += lines
    return blocks or [NONE]


def _indexed(
    items: Sequence[Item], access: AccessSet, pinned: Sequence[str]
) -> list[Item]:
    found = [
        item
        for item in items
        if item.kind in INDEX_KINDS
        and item.valid
        and _may(access, "list", item)
        and (not pinned or within(item, pinned))
    ]
    return sorted(
        found, key=lambda item: (INDEX_KINDS.index(item.kind), *_key(item))
    )


def _index(indexed: Sequence[Item]) -> list[str]:
    lines = [
        f"- {item.kind}/{item.namespace}/{item.name}: "
        f"{neutral(item.spec.get('title', ''))} - "
        f"{neutral(item.spec.get('summary', ''))}"
        for item in indexed
    ]
    return lines or [NONE]


def _summary(indexed: Sequence[Item]) -> list[str]:
    lines: list[str] = []
    for kind in INDEX_KINDS:
        group = [item for item in indexed if item.kind == kind]
        if not group:
            continue
        lines.append(f"- {kind}: {len(group)} items")
        counts: dict[tuple[str, str], int] = {}
        bare = 0
        for item in group:
            labels = item.labels
            bare += not labels
            for pair in labels.items():
                counts[pair] = counts.get(pair, 0) + 1
        for key, value in sorted(counts):
            lines.append(
                f"  - {neutral(key)}={neutral(value)}: {counts[(key, value)]}"
            )
        if bare:
            lines.append(f"  - (no labels): {bare}")
    if not lines:
        lines.append(NONE)
    return [*lines, "Use list and get_context to find items."]


def _text(lines: Sequence[str]) -> str:
    return "\n".join(lines) + "\n"


def build(
    snapshot: Snapshot | None,
    revision: Mapping[str, Any] | None,
    access: AccessSet,
    pinned: Sequence[str],
    budget: int,
) -> tuple[str, str]:
    """Return the briefing and its form: the full form if it is within
    the budget in UTF-8 bytes, else the summarized form if that is,
    else the fallback form (the caller logs the warning)."""
    items = snapshot.served() if snapshot is not None else []
    head = _head(revision, pinned)
    rules = ["", "## Always-on rules", "", *_rules(items, access, pinned)]
    indexed = _indexed(items, access, pinned)
    forms = (
        (FULL, [*rules, "", "## Index", "", *_index(indexed)]),
        (
            SUMMARIZED,
            [*rules, "", "## Index (summarized)", "", *_summary(indexed)],
        ),
    )
    for form, body in forms:
        text = _text([*head, *body, "", *TASK])
        if len(text.encode("utf-8")) <= budget:
            return text, form
    return _text([*head, "", OVER_BUDGET, "", *TASK]), FALLBACK
