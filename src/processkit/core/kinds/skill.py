"""Skill rules that need the skill directory (PK-SKILL-013)."""

from __future__ import annotations

from processkit.core.repository.itemset import Item
from processkit.core.validation.engine import RuleContext, register


def parts_exist(context: RuleContext, item: Item) -> None:
    """Every listed part exists; skipped for drafts (PK-CONT-022)."""
    if item.draft:
        return
    for index, part in enumerate(item.spec.get("parts") or ()):
        path = part.get("path")
        if path not in item.files:
            context.report(
                item,
                "content-kinds.skill-part-missing",
                f"/spec/parts/{index}/path",
                "PK-SKILL-013",
                path=path,
            )


def is_script(path: str, content: bytes) -> bool:
    """Script label of a skill file (PK-SKILL-014)."""
    return path.startswith("scripts/") or content.startswith(b"#!")


register("Skill", parts_exist)
