"""The effective item set of a repository (PK-INH-010, -011, -014,
-046 to -049; plan section 4.8 with review F-05, F-09, F-17).

A pure function over values: the local items of a repository, its
project configuration, the lock entries below it, and a function that
gives the content of a locked upstream. Every loop runs over values
sorted by Unicode code point; declaration order, lock entry order, and
the cache layout cannot reach a result (invariant I-27)."""

from __future__ import annotations

import copy
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from typing import Any

from processkit.core.config.project import ProjectConfig
from processkit.core.inheritance import declarations, overrides, provenance
from processkit.core.inheritance.declarations import Identity, typed_name
from processkit.core.inheritance.lockfile import Lock, LockEntry
from processkit.core.kernel.diagnostics import Diagnostic, DiagnosticCatalog
from processkit.core.repository.itemset import Item

FILE = "processkit.toml"
PREFIX = "inheritance."


@dataclass
class RepoInput:
    """One repository at one commit: configuration and local items."""

    project: ProjectConfig
    items: list[Item]
    commit: str | None


@dataclass
class Upstream:
    """What a locked entry gives. ``failure`` is the code of an
    unusable ``processkit.toml``; ``lock_problem`` the reason its own
    lock cannot be used; ``own_lock`` that lock when it is usable."""

    repo: RepoInput | None = None
    failure: str | None = None
    lock_problem: str | None = None
    lock_code: str | None = None
    own_lock: Lock | None = None


@dataclass
class Candidate:
    """An item as one declared upstream provides it. ``own`` is its
    provenance in that upstream's frame, ``framed`` in this one."""

    upstream: str
    item: Item
    own: dict[str, Any]
    framed: dict[str, Any]


@dataclass
class Effective:
    """The effective item set and what its resolution found."""

    items: list[Item] = field(default_factory=list)
    diagnostics: list[Diagnostic] = field(default_factory=list)
    profiles: frozenset[str] = frozenset()
    # Inherited items after winners and before local items apply: one
    # candidate, or all of them where no winner selects one.
    inherited: dict[Identity, list[Candidate]] = field(default_factory=dict)
    conflicting: set[Identity] = field(default_factory=set)
    lock_mismatch: bool = False


Load = Callable[[LockEntry], Upstream | None]


def _below(entries: Sequence[LockEntry], name: str) -> list[LockEntry]:
    prefix = name + "/"
    return [
        entry.renamed(entry.name[len(prefix) :])
        for entry in entries
        if entry.name.startswith(prefix)
    ]


def _inheritance_errors(found: Sequence[Diagnostic]) -> list[Diagnostic]:
    return [d for d in found if d.is_error and d.code.startswith(PREFIX)]


class _Resolver:
    def __init__(self, catalog: DiagnosticCatalog, load: Load) -> None:
        self.catalog = catalog
        self.load = load

    # -- one repository ---------------------------------------------
    def resolve(
        self, repo: RepoInput, entries: Sequence[LockEntry]
    ) -> Effective:
        out = Effective(profiles=frozenset(repo.project.profiles))
        groups: dict[Identity, list[Candidate]] = {}
        loose: dict[tuple[Any, ...], Item] = {}
        direct = sorted(
            (e for e in entries if "/" not in e.name), key=lambda e: e.name
        )
        for entry in direct:
            self._upstream(
                entry, _below(entries, entry.name), out, groups, loose
            )
        served = self._winners(repo, direct, groups, out)
        out.inherited = {
            key: ([served[key]] if key in served else list(groups[key]))
            for key in sorted(groups)
        }
        local = self._locals(repo, groups, served, out)
        self._restricted(repo, local, out)
        inherited = [candidate.item for candidate in served.values()]
        for candidate in served.values():
            self._frame(candidate)
        out.items = sorted(
            [*repo.items, *local, *inherited, *loose.values()],
            key=lambda item: (item.upstream or "", item.path),
        )
        return out

    @staticmethod
    def _frame(candidate: Candidate) -> None:
        """Move a served upstream item into this repository's frame."""
        item = candidate.item
        item.provenance = candidate.framed
        mine = item.upstream
        name = candidate.upstream
        item.upstream = name if mine is None else f"{name}/{mine}"

    # -- upstreams ---------------------------------------------------
    def _upstream(self, entry, below, out, groups, loose) -> None:
        name = entry.name
        found = self.load(entry)
        if found is None:
            return
        if found.failure is not None or found.repo is None:
            out.diagnostics.append(self._invalid(name, found.failure or "?"))
            return
        if found.lock_problem is not None:
            evidence = {"upstream": name, "reason": found.lock_problem}
            if found.lock_code:
                evidence["code"] = found.lock_code
            out.diagnostics.append(
                self.catalog.make(
                    "inheritance.upstream-lock-invalid",
                    evidence=evidence,
                    upstream=name,
                    reason=found.lock_problem,
                )
            )
            below = []
        else:
            own = found.own_lock.entries if found.own_lock else ()
            if sorted(below, key=lambda e: e.name) != sorted(
                own, key=lambda e: e.name
            ):
                # The lock in use contradicts this upstream's own
                # (valid) lock: the lock in use is outdated, at any
                # depth (PK-INH-045). Only the entries that both locks
                # name alike are resolved, so the upstream is not
                # blamed for the difference.
                out.lock_mismatch = True
                named = {(e.name, e.source, e.ref, e.commit) for e in own}
                # A digest that differs is judged where the commit is
                # read (PK-INH-037), not here.
                below = [
                    e
                    for e in below
                    if (e.name, e.source, e.ref, e.commit) in named
                ]
            # PK-INH-046: an upstream provides its local items and the
            # effective sets of the upstreams it declares, and nothing
            # else. An entry that the upstream does not declare, with
            # everything below it, is never read.
            declared = {
                decl.name: (decl.source, decl.ref)
                for decl in declarations.upstreams(found.repo.project)
            }
            allowed = {
                e.name
                for e in below
                if "/" not in e.name
                and declared.get(e.name) == (e.source, e.ref)
            }
            below = [e for e in below if e.name.split("/")[0] in allowed]
        sub = self.resolve(found.repo, below)
        if sub.lock_mismatch:
            # The entries below this upstream do not match the locks of
            # its own upstreams: by the rule of the serving lock
            # (PK-INH-045) its lock is outdated, at any depth. It
            # contributes its own items only (PK-INH-041).
            out.diagnostics.append(
                self.catalog.make(
                    "inheritance.upstream-lock-invalid",
                    evidence={"upstream": name, "reason": "outdated"},
                    upstream=name,
                    reason="outdated",
                )
            )
            again = self.load(entry)
            if again is None or again.repo is None:
                return
            sub = self.resolve(again.repo, [])
        out.profiles |= sub.profiles
        for made in _inheritance_errors(sub.diagnostics):
            evidence = made.evidence or {}
            out.diagnostics.append(
                self._invalid(name, made.code, evidence.get("item"))
            )
        for item in sub.items:
            if item.shadow:
                continue
            bad = _inheritance_errors(item.diagnostics)
            if item.amended_by is not None:
                bad += _inheritance_errors(item.amended_by.diagnostics)
            if bad:
                # PK-INH-048: the items an upstream error concerns
                # are not served.
                shown = typed_name(item.key) if item.identified else None
                for code in sorted({made.code for made in bad}):
                    out.diagnostics.append(self._invalid(name, code, shown))
                continue
            own = item.provenance or provenance.local(entry.commit, item.path)
            framed = provenance.reframe(own, name, entry.source, entry.commit)
            candidate = Candidate(name, item, own, framed)
            if item.identified:
                groups.setdefault(item.key, []).append(candidate)
                continue
            origin = framed["origin"]
            key = (origin["source"], origin["commit"], origin["path"])
            if key not in loose:
                self._frame(candidate)
                loose[key] = item

    def _invalid(
        self, upstream: str, code: str, item: str | None = None
    ) -> Diagnostic:
        evidence = {"upstream": upstream, "code": code}
        if item:
            evidence["item"] = item
        return self.catalog.make(
            "inheritance.upstream-invalid",
            evidence=evidence,
            upstream=upstream,
            cause=code,
        )

    # -- winners -----------------------------------------------------
    def _winners(self, repo, direct, groups, out) -> dict[Identity, Candidate]:
        declared = {entry.name for entry in direct}
        winners: dict[Identity, list[declarations.WinnerDecl]] = {}
        for winner in declarations.winners(repo.project):
            winners.setdefault(winner.identity, []).append(winner)
        chosen: dict[Identity, str] = {}
        for identity, found in sorted(winners.items()):
            item = typed_name(identity)
            providers = {c.upstream for c in groups.get(identity, ())}
            reason = None
            if len(found) > 1:
                reason = "two winners name the item"
            elif found[0].upstream not in declared:
                reason = "the upstream is not declared"
            elif found[0].upstream not in providers:
                reason = "the upstream does not provide the item"
            if reason is not None:
                out.diagnostics.append(
                    self.catalog.make(
                        "inheritance.winner-invalid",
                        file=FILE,
                        evidence={
                            "item": item,
                            "upstream": found[0].upstream,
                        },
                        item=item,
                        reason=reason,
                    )
                )
            elif len(providers) < 2:
                out.diagnostics.append(
                    self.catalog.make(
                        "inheritance.winner-unused",
                        file=FILE,
                        evidence={"item": item},
                        item=item,
                    )
                )
            else:
                chosen[identity] = found[0].upstream
        served: dict[Identity, Candidate] = {}
        for identity in sorted(groups):
            candidates = sorted(groups[identity], key=lambda c: c.upstream)
            groups[identity] = candidates
            wanted = chosen.get(identity)
            by_winner = [c for c in candidates if c.upstream == wanted]
            identical = all(
                provenance.same(candidates[0].own, other.own)
                for other in candidates[1:]
            )
            if by_winner:
                served[identity] = by_winner[0]
            elif identical:
                served[identity] = candidates[0]
            else:
                names = sorted({c.upstream for c in candidates})
                item = typed_name(identity)
                out.conflicting.add(identity)
                out.diagnostics.append(
                    self.catalog.make(
                        "inheritance.winner-missing",
                        evidence={"item": item, "upstreams": names},
                        item=item,
                        upstreams=", ".join(names),
                    )
                )
        return served

    # -- local items -------------------------------------------------
    def _locals(self, repo, groups, served, out) -> list[Item]:
        """Apply conflicts and overrides; return the amended items."""
        amended: list[Item] = []
        for item in sorted(repo.items, key=lambda item: item.path):
            item.provenance = provenance.local(repo.commit, item.path)
            if not item.identified:
                continue
            key = item.key
            stated = overrides.declared(item.kind, item.doc)
            if stated is None:
                if key not in groups:
                    continue
                served.pop(key, None)
                if overrides.has_overrides(item.kind, item.doc):
                    continue  # the kind's schema reports the override
                out.conflicting.add(key)
                shown = typed_name(key)
                item.diagnostics.append(
                    self.catalog.make(
                        "inheritance.conflict",
                        file=item.path,
                        evidence={
                            "item": shown,
                            "upstreams": sorted(
                                {c.upstream for c in groups[key]}
                            ),
                        },
                        item=shown,
                    )
                )
                continue
            target = served.get(key)
            providers: set[str] = set()
            if target is not None:
                providers = {
                    c.upstream
                    for c in groups[key]
                    if provenance.same(c.own, target.own)
                }
            outcome = overrides.apply(
                item.kind or "",
                item.namespace,
                item.name or "",
                item.doc or {},
                target.item.doc if target else None,
                providers,
            )
            for finding in outcome.findings:
                item.diagnostics.append(
                    self.catalog.make(
                        finding.code,
                        file=item.path,
                        pointer=finding.pointer,
                        evidence=dict(finding.evidence),
                        **finding.facts,
                    )
                )
            if key in groups:
                served.pop(key, None)
            if not outcome.applied or target is None:
                continue
            record = provenance.overridden(
                target.framed,
                provenance.location(None, None, repo.commit, item.path),
                stated,
                outcome.stale,
            )
            if outcome.document is None:
                item.provenance = record
                continue
            amended.append(self._amended(item, target, outcome, record))
        return amended

    @staticmethod
    def _amended(local: Item, target: Candidate, outcome, record) -> Item:
        """The inherited item with the amendment applied; the local
        item becomes its shadow."""
        base = target.item
        local.shadow = True
        # ``_frame`` is not run for this item: frame it here.
        upstream = target.upstream
        if base.upstream is not None:
            upstream = f"{upstream}/{base.upstream}"
        return Item(
            path=base.path,
            digest=base.digest,
            location_kind=base.location_kind,
            doc=outcome.document,
            body=base.body,
            files=dict(base.files),
            file_digests=dict(base.file_digests),
            diagnostics=copy.copy(base.diagnostics),
            source=base.source,
            front=base.front,
            upstream=upstream,
            provenance=record,
            override_files=(
                *base.override_files,
                *sorted(local.file_digests.items()),
            ),
            amended_by=local,
        )

    # -- restricted marks -------------------------------------------
    def _restricted(self, repo, amended: list[Item], out) -> None:
        own: dict[Identity, Item] = {}
        for item in repo.items:
            if item.identified and not item.shadow:
                own.setdefault(item.key, item)
        for item in amended:
            own[item.key] = item
        for name in declarations.restricted(repo.project):
            item = own.get(declarations.identity_of(name))
            if item is None:
                out.diagnostics.append(
                    self.catalog.make(
                        "inheritance.restricted-unknown-item",
                        file=FILE,
                        evidence={"item": name},
                        item=name,
                    )
                )
            elif item.provenance and not item.provenance["restricted"]:
                item.provenance = provenance.restrict(item.provenance)


def resolve(
    repo: RepoInput,
    entries: Sequence[LockEntry],
    load: Load,
    catalog: DiagnosticCatalog,
) -> Effective:
    """Resolve ``repo`` with the lock entries below it. ``load`` gives
    the content of a direct entry (None: treat its items as absent)."""
    return _Resolver(catalog, load).resolve(repo, entries)
