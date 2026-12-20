"""MCPServer catalog rules (PK-CAT-003 to PK-CAT-006)."""

from __future__ import annotations

from processkit.core.kinds.secrets import compile_patterns, strings
from processkit.core.repository.itemset import Item
from processkit.core.validation.engine import RuleContext, register


def no_secrets(context: RuleContext, item: Item) -> None:
    """No string value, metadata included, matches a secret pattern."""
    patterns = compile_patterns(context.secret_patterns)
    for pointer, value in strings(item.doc):
        for name, pattern in patterns:
            if pattern.search(value):
                context.report(
                    item,
                    "content-kinds.secret-in-catalog-entry",
                    pointer,
                    "PK-CAT-005",
                    evidence={"pattern": name},
                    pattern=name,
                )
                break


def upstreams(context: RuleContext, item: Item) -> None:
    """A gateway upstream without an entry is a warning (PK-CAT-006)."""
    for index, name in enumerate(item.spec.get("upstreams") or ()):
        if ("MCPServer", item.namespace, name) in context.index:
            continue
        if any(
            key[0] == "MCPServer" and key[2] == name for key in context.index
        ):
            continue
        context.report(
            item,
            "content-kinds.upstream-not-catalogued",
            f"/spec/upstreams/{index}",
            "PK-CAT-006",
            name=name,
        )


register("MCPServer", no_secrets)
register("MCPServer", upstreams)
