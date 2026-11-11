"""Standard rules outside the schema (PK-STD-001, PK-STD-002)."""

from __future__ import annotations

from processkit.core.repository.itemset import Item
from processkit.core.validation.engine import RuleContext, register


def unique_ids(context: RuleContext, item: Item) -> None:
    """Rule ids and section ids are unique within the Standard."""
    spec = item.spec
    groups = (
        ("rules", "rule id", spec.get("rules")),
        ("sections", "section id", spec.get("sections")),
        (
            "overrides/addRules",
            "rule id",
            (spec.get("overrides") or {}).get("addRules"),
        ),
    )
    for member, what, entries in groups:
        seen: set[str] = set()
        for index, entry in enumerate(entries or ()):
            identifier = entry.get("id")
            if identifier in seen:
                context.report(
                    item,
                    "content-kinds.duplicate-id",
                    f"/spec/{member}/{index}/id",
                    "PK-STD-001",
                    what=what,
                    id=identifier,
                )
            seen.add(identifier)


register("Standard", unique_ids)
