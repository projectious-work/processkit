"""DecisionRecord supersession rules (PK-DEC-006)."""

from __future__ import annotations

from processkit.core.ontology.references import ROOT, parse_ref
from processkit.core.repository.itemset import Item
from processkit.core.validation.engine import RuleContext, register

KIND = "DecisionRecord"


def _targets(item: Item) -> list[tuple[int, tuple[str, str, str]]]:
    out = []
    for index, text in enumerate(item.spec.get("supersedes") or ()):
        ref = parse_ref(text)
        if ref is not None:
            out.append((index, (KIND, ref.namespace or ROOT, ref.name)))
    return out


def supersession(context: RuleContext, item: Item) -> None:
    """Superseded records carry the status, and are named by a successor."""
    for index, key in _targets(item):
        target = context.index.get(key)
        if target is not None and target.spec.get("status") != "superseded":
            context.report(
                item,
                "content-kinds.supersession-status",
                f"/spec/supersedes/{index}",
                "PK-DEC-006",
                name=key[2],
            )
    if item.spec.get("status") != "superseded":
        return
    named = any(
        key == item.key
        for other in context.of_kind(KIND)
        if other is not item
        for _, key in _targets(other)
    )
    if not named:
        context.report(
            item,
            "content-kinds.supersession-missing",
            "/spec/status",
            "PK-DEC-006",
        )


register(KIND, supersession)
