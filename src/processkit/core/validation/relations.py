"""Reference resolution and relations stored as Bindings
(PK-MODEL-020, -023, -070, -071)."""

from __future__ import annotations

from dataclasses import replace

from processkit.core.kernel.schemas import parse_date_time
from processkit.core.ontology.kinds import KindTable
from processkit.core.ontology.registry import Registry
from processkit.core.ontology.selectors import SelectorError, parse_selector
from processkit.core.repository.itemset import Item
from processkit.core.validation.base import BINDING, CONTAINER, RuleBase
from processkit.core.validation.refs import find_references, target_key

ROLE = "Role"
UNRESOLVED = "ontology.unresolved-reference"


class RelationRules(RuleBase):
    """Resolves typed references and checks Bindings."""

    def _references(
        self,
        live,
        kinds: KindTable,
        index,
        containers,
        phantoms: frozenset[tuple[str, str, str]] = frozenset(),
    ) -> None:
        unscoped = {i.kind for i in kinds.kinds if not i.namespaced}
        for item in live:
            if not item.kind:
                continue
            for pointer, text, ref, severity in find_references(
                item.kind, item.spec
            ):
                resolved = False
                key = None
                if ref is not None and kinds.get(ref.kind) is not None:
                    key = target_key(ref, unscoped)
                    resolved = (
                        key in index
                        or (ref.kind == CONTAINER and ref.name in containers)
                        # An item that exists outside the items given:
                        # the reference of a stored item resolves
                        # (N-17); a draft's does not.
                        or (key in phantoms and not item.draft)
                    )
                entry = {"pointer": pointer, "ref": text, "resolved": resolved}
                target = index.get(key) if resolved and ref else None
                origin = (getattr(target, "provenance", None) or {}).get(
                    "origin"
                )
                if origin and origin.get("upstream") is not None:
                    # The target is inherited (PK-INH-055, N-15).
                    entry["origin"] = dict(origin)
                item.references.append(entry)
                if ref is None or resolved or severity is None:
                    continue
                self._add_severity(item, pointer, text, severity)

    def _add_severity(self, item: Item, pointer: str, text: str, severity: str):
        item.diagnostics.append(
            self.catalog.make(
                "ontology.unresolved-reference",
                file=item.path,
                pointer=pointer,
                constraint="PK-MODEL-023",
                severity=severity,
                ref=text,
            )
        )

    def _access_rules(self, live: list[Item]) -> None:
        """Selectors of the access rules of Roles (PK-ACC-025,
        PK-ACC-054): an invalid selector is an error of the Role and
        disables only its own rule."""
        for item in live:
            if item.kind != ROLE:
                continue
            rules = item.spec.get("access")
            if not isinstance(rules, list):
                continue
            for index, rule in enumerate(rules):
                selector = (
                    rule.get("selector") if isinstance(rule, dict) else None
                )
                if not isinstance(selector, str):
                    continue
                try:
                    parse_selector(selector)
                except SelectorError as error:
                    made = self.catalog.make(
                        "ontology.invalid-selector",
                        file=item.path,
                        pointer=f"/spec/access/{index}/selector",
                        constraint="PK-ACC-054",
                        evidence={"offset": error.offset},
                        category="validation",
                        offset=error.offset,
                    )
                    # The catalog entry describes the ``-l`` option;
                    # in content the finding belongs to the item.
                    item.diagnostics.append(
                        replace(
                            made,
                            scope="item",
                            fix="Correct the selector of the access rule.",
                            next_action="fix-content",
                        )
                    )

    def _bindings(self, live: list[Item], kinds: KindTable, registry: Registry):
        by_subject: dict[tuple[str, str], list[tuple[Item, str]]] = {}
        by_target: dict[tuple[str, str], list[tuple[Item, str]]] = {}
        for item in live:
            if item.kind != BINDING:
                continue
            spec = item.spec
            relation = spec.get("relation")
            if not isinstance(relation, str):
                continue
            kind_type = registry.relation_type(relation)
            if kind_type is None:
                self._add(
                    item,
                    "ontology.unknown-relation-type",
                    "/spec/relation",
                    "PK-MODEL-070",
                    relation=relation,
                )
                continue
            excluded = set(kind_type.get("excluded", ()))
            ends: dict[str, str | None] = {}
            for side in ("subject", "target"):
                value = spec.get(side)
                allowed = kind_type[side]
                reason = None
                if isinstance(value, dict):
                    ends[side] = None
                    if "principal" not in allowed:
                        reason = f"the {side} must be a typed reference"
                elif isinstance(value, str):
                    kind = value.split("/", 1)[0]
                    ends[side] = kind
                    if "principal" in allowed and len(allowed) == 1:
                        reason = f"the {side} must be a principal"
                    elif kind in excluded:
                        reason = f"{kind} is excluded as {side}"
                    elif "*" in allowed:
                        if kinds.get(kind) is None:
                            reason = f"{kind} is not a kind"
                    elif kind not in allowed:
                        reason = f"{kind} is not allowed as {side}"
                if reason:
                    self._add(
                        item,
                        "ontology.relation-endpoint",
                        f"/spec/{side}",
                        "PK-MODEL-070",
                        relation=relation,
                        reason=reason,
                    )
                    if allowed == ["principal"]:
                        # The endpoint takes no typed reference at all,
                        # so the text is not an unresolved one
                        # (access-control@v1 ``validation_errors``).
                        item.diagnostics[:] = [
                            made
                            for made in item.diagnostics
                            if not (
                                made.code == UNRESOLVED
                                and made.pointer == f"/spec/{side}"
                            )
                        ]
            if (
                relation == "hierarchy"
                and ends.get("subject")
                and ends.get("target")
                and ends["subject"] != ends["target"]
            ):
                self._add(
                    item,
                    "ontology.relation-endpoint",
                    "/spec/target",
                    "PK-MODEL-070",
                    relation=relation,
                    reason="subject and target must have the same kind",
                )
            if "scope" in spec and not kind_type["scope"]:
                self._add(
                    item,
                    "ontology.relation-endpoint",
                    "/spec/scope",
                    "PK-MODEL-070",
                    relation=relation,
                    reason="the relation type allows no scope",
                )
            validity = spec.get("validity")
            if isinstance(validity, dict):
                start = parse_date_time(str(validity.get("from", "")))
                end = parse_date_time(str(validity.get("until", "")))
                if start and end and start >= end:
                    self._add(
                        item,
                        "access.invalid-validity",
                        "/spec/validity",
                        "PK-MODEL-020",
                        reason="from is not earlier than until",
                    )
            subject, target = spec.get("subject"), spec.get("target")
            if isinstance(subject, str) and isinstance(target, str):
                cardinality = kind_type["cardinality"]
                if cardinality in ("many-to-one", "one-to-one"):
                    by_subject.setdefault((relation, subject), []).append(
                        (item, target)
                    )
                if cardinality in ("one-to-many", "one-to-one"):
                    by_target.setdefault((relation, target), []).append(
                        (item, subject)
                    )
        for groups, pointer in (
            (by_subject, "/spec/target"),
            (by_target, "/spec/subject"),
        ):
            for (relation, end), members in groups.items():
                if len({other for _, other in members}) > 1:
                    for item, _ in members:
                        self._add(
                            item,
                            "ontology.relation-cardinality",
                            pointer,
                            "PK-MODEL-070",
                            relation=relation,
                            subject=end,
                        )
