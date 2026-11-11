"""The override engine (PK-INH-012, -013, -016, -050 to -053;
PK-STD-006, -007; PK-CONT-023; plan section 4.9).

Pure functions over item documents: ``O`` is the local overriding
item, ``U`` the inherited item after winners."""

from __future__ import annotations

import copy
from collections.abc import Collection, Mapping
from dataclasses import dataclass, field
from typing import Any

REPLACE = "replace"
AMEND = "amend"
# Effects each kind allows (content-kinds@v1 kind schemas).
EFFECTS: dict[str, tuple[str, ...]] = {
    "Standard": (REPLACE, AMEND),
    "ProcessSpecification": (REPLACE,),
    "Skill": (REPLACE,),
    "MCPServer": (REPLACE,),
}
_REQUIRED = ("upstream", "name", "version", "reason", "effect")


@dataclass(frozen=True)
class Finding:
    """One diagnostic of the engine, without a catalog."""

    code: str
    pointer: str
    evidence: Mapping[str, Any] = field(default_factory=dict)
    facts: Mapping[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class Outcome:
    """``applied``: the override takes effect. ``document`` is the
    served document of an ``amend``; a ``replace`` serves ``O``."""

    applied: bool
    findings: tuple[Finding, ...] = ()
    effect: str | None = None
    stale: bool = False
    document: dict[str, Any] | None = None


def declared(kind: str | None, document: Mapping[str, Any] | None) -> Any:
    """``spec.overrides`` of an item whose kind has overrides, when it
    has the members the engine relies on; else None. A malformed
    override is left to the schema of the kind."""
    if kind not in EFFECTS or not isinstance(document, dict):
        return None
    spec = document.get("spec")
    found = spec.get("overrides") if isinstance(spec, dict) else None
    if not isinstance(found, dict):
        return None
    if not all(isinstance(found.get(key), str) for key in _REQUIRED):
        return None
    if found["effect"] not in EFFECTS[kind]:
        return None
    for member, key in (("ruleLevels", "rule"), ("addRules", "id")):
        rows = found.get(member, [])
        if not isinstance(rows, list) or not all(
            isinstance(row, dict) and isinstance(row.get(key), str)
            for row in rows
        ):
            return None
    return found


def has_overrides(kind: str | None, document: Mapping[str, Any] | None) -> bool:
    """Whether the item states an override at all (well formed or not)."""
    if kind not in EFFECTS or not isinstance(document, dict):
        return False
    spec = document.get("spec")
    return isinstance(spec, dict) and "overrides" in spec


def _rules(document: Mapping[str, Any]) -> list[dict[str, Any]]:
    spec = document.get("spec")
    rules = spec.get("rules") if isinstance(spec, dict) else None
    if not isinstance(rules, list):
        return []
    return [rule for rule in rules if isinstance(rule, dict)]


def _normal(rule: Mapping[str, Any]) -> dict[str, Any]:
    """A rule with an absent ``final`` read as false (PK-INH-052)."""
    return {"final": False, **rule}


def apply(
    kind: str,
    namespace: str,
    name: str,
    local: Mapping[str, Any],
    upstream: Mapping[str, Any] | None,
    providers: Collection[str],
) -> Outcome:
    """Check and apply the override of ``local`` in the stated order;
    the first failing check rejects the override. ``upstream`` is U
    (None when no inherited item has the identity); ``providers`` are
    the declared upstreams that provide U after winners."""
    stated = declared(kind, local)
    assert stated is not None
    base = "/spec/overrides"
    if stated["name"] not in (name, f"{namespace}/{name}"):
        return Outcome(
            False,
            (
                Finding(
                    "inheritance.override-name-mismatch",
                    f"{base}/name",
                    facts={"name": stated["name"]},
                ),
            ),
        )
    if upstream is None or stated["upstream"] not in providers:
        return Outcome(
            False,
            (
                Finding(
                    "inheritance.override-target-not-found",
                    f"{base}/upstream",
                    {"upstream": stated["upstream"]},
                    {"upstream": stated["upstream"], "item": name},
                ),
            ),
        )
    spec = upstream.get("spec")
    spec = spec if isinstance(spec, dict) else {}
    if spec.get("final") is True:
        return Outcome(
            False,
            (
                Finding(
                    "inheritance.override-final-item",
                    base,
                    {"item": name},
                    {"item": name},
                ),
            ),
        )
    effect = stated["effect"]
    theirs = {rule.get("id"): rule for rule in _rules(upstream)}
    findings: list[Finding] = []
    if effect == AMEND:
        for index, row in enumerate(stated.get("ruleLevels", ())):
            if row["rule"] not in theirs:
                findings.append(
                    Finding(
                        "content-kinds.override-unknown-rule",
                        f"{base}/ruleLevels/{index}/rule",
                        {"rule": row["rule"]},
                        {"rule": row["rule"]},
                    )
                )
        for index, row in enumerate(stated.get("addRules", ())):
            if row["id"] in theirs:
                findings.append(
                    Finding(
                        "content-kinds.override-duplicate-rule",
                        f"{base}/addRules/{index}/id",
                        {"rule": row["id"]},
                        {"rule": row["id"]},
                    )
                )
        if findings:
            return Outcome(False, tuple(findings))
        changed = {row["rule"] for row in stated.get("ruleLevels", ())}
        pointer = f"{base}/ruleLevels"
    else:
        mine = {rule.get("id"): rule for rule in _rules(local)}
        changed = {
            identifier
            for identifier, rule in theirs.items()
            if identifier not in mine
            or _normal(mine[identifier]) != _normal(rule)
        }
        pointer = "/spec/rules"
    final = sorted(
        identifier
        for identifier, rule in theirs.items()
        if rule.get("final") is True and identifier in changed
    )
    if final:
        return Outcome(
            False,
            tuple(
                Finding(
                    "inheritance.override-final-rule",
                    pointer,
                    {"rule": identifier},
                    {"rule": identifier},
                )
                for identifier in final
            ),
        )
    stale = stated["version"] != spec.get("version")
    if stale:
        versions = {
            "overrideVersion": stated["version"],
            "upstreamVersion": spec.get("version"),
        }
        findings.append(
            Finding(
                "inheritance.override-stale",
                f"{base}/version",
                versions,
                versions,
            )
        )
    document = _amended(upstream, stated) if effect == AMEND else None
    return Outcome(True, tuple(findings), effect, stale, document)


def _amended(
    upstream: Mapping[str, Any], stated: Mapping[str, Any]
) -> dict[str, Any]:
    """U with the level of each named rule set and the added rules
    appended in order; every other member is U's (PK-INH-051)."""
    document = copy.deepcopy(dict(upstream))
    if not isinstance(document.get("spec"), dict):
        document["spec"] = {}
    levels = {
        row["rule"]: row["level"]
        for row in stated.get("ruleLevels", ())
        if isinstance(row.get("level"), str)
    }
    rules = document["spec"].setdefault("rules", [])
    for rule in rules:
        if isinstance(rule, dict) and rule.get("id") in levels:
            rule["level"] = levels[rule["id"]]
    rules.extend(copy.deepcopy(list(stated.get("addRules", ()))))
    return document
