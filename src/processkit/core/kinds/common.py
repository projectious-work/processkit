"""Rules of every content kind: applicability and profiles
(PK-CONT-004, PK-CONT-021)."""

from __future__ import annotations

from processkit.core.repository.itemset import Item
from processkit.core.validation.engine import RuleContext, register


def applicability(context: RuleContext, item: Item) -> None:
    """Applicability or a label is required; profiles must be declared."""
    spec = item.spec
    if "overrides" in spec and "summary" not in spec:
        return
    declared = spec.get("applicability")
    if declared is None and not item.labels:
        context.report(
            item,
            "content-kinds.applicability-missing",
            "/spec",
            "PK-CONT-021",
        )
    places = []
    if isinstance(declared, dict):
        places.append(
            ("/spec/applicability/profiles", declared.get("profiles"))
        )
    for index, rule in enumerate(spec.get("rules") or ()):
        if isinstance(rule, dict):
            places.append(
                (f"/spec/rules/{index}/profiles", rule.get("profiles"))
            )
    for pointer, profiles in places:
        for index, profile in enumerate(profiles or ()):
            if profile != "*" and profile not in context.profiles:
                context.report(
                    item,
                    "content-kinds.undeclared-profile",
                    f"{pointer}/{index}",
                    "PK-CONT-021",
                    profile=profile,
                )


register("*", applicability)
