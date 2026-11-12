"""The new lock from the declarations and the local cache
(PK-INH-002, -040 to -043; plan section 4.13). No function here can
reach a Git source (PK-CLI-044, PK-SEC-018)."""

from __future__ import annotations

from collections.abc import Collection, Sequence
from dataclasses import dataclass, field, replace

from processkit.core.inheritance import service
from processkit.core.inheritance.declarations import UpstreamDecl
from processkit.core.inheritance.lockfile import (
    MAX_ENTRIES,
    MAX_SEGMENTS,
    Lock,
    LockEntry,
)
from processkit.core.kernel.diagnostics import Diagnostic
from processkit.core.ports import UpstreamCache


@dataclass
class Planned:
    """The new lock, what prevents it, and the cache files it was
    computed from (baseline N-25)."""

    lock: Lock
    diagnostics: list[Diagnostic] = field(default_factory=list)
    inputs: list[str] = field(default_factory=list)

    @property
    def failed(self) -> bool:
        return any(made.is_error for made in self.diagnostics)


def _mismatch(env: service.Env, name: str, expected: str, actual: str):
    made = env.catalog.make(
        "inheritance.digest-mismatch",
        evidence={"upstream": name, "expected": expected, "actual": actual},
        upstream=name,
    )
    return replace(made, next_action="run-fetch")


def _resolve(
    env: service.Env, cache: UpstreamCache, decl: UpstreamDecl, out: Planned
) -> list[LockEntry]:
    """Entries of a new or re-resolved declaration: the commit that
    the latest fetch stored for its source and ref, and the entries of
    that commit's own lock, copied without resolving again."""
    catalog = env.catalog
    out.inputs += cache.paths(decl.source)
    commit = cache.resolution(decl.source, decl.ref)
    probe = LockEntry(decl.name, decl.source, decl.ref, commit or "", "")
    record = cache.record(decl.source, commit) if commit else None
    if record is not None:
        probe = replace(probe, digest=record.digest)
        record = service.usable(cache, probe)
    if record is None:
        out.diagnostics.append(service.not_fetched(catalog, decl.name))
        return []
    out.inputs += cache.paths(decl.source, record.commit)
    entries = [probe]
    own, problem, code = service.inspect(env, cache, record)
    if problem is not None:
        evidence = {"upstream": decl.name, "reason": problem}
        if code:
            evidence["code"] = code
        out.diagnostics.append(
            catalog.make(
                "inheritance.upstream-lock-invalid",
                evidence=evidence,
                upstream=decl.name,
                reason=problem,
            )
        )
        return []
    for inner in own.entries if own else ():
        name = f"{decl.name}/{inner.name}"
        if name.count("/") >= MAX_SEGMENTS:
            out.diagnostics.append(
                catalog.make(
                    "inheritance.upstream-lock-invalid",
                    evidence={"upstream": decl.name, "reason": "schema"},
                    upstream=decl.name,
                    reason="schema",
                )
            )
            return []
        stored = cache.record(inner.source, inner.commit)
        out.inputs += cache.paths(inner.source, inner.commit)
        if stored is None:
            out.diagnostics.append(service.not_fetched(catalog, name))
        elif stored.digest != inner.digest:
            out.diagnostics.append(
                _mismatch(env, name, inner.digest, stored.digest)
            )
        elif service.usable(cache, inner) is None:
            out.diagnostics.append(service.not_fetched(catalog, name))
        entries.append(inner.renamed(name))
    return entries


def new_lock(
    env: service.Env,
    cache: UpstreamCache,
    declared: Sequence[UpstreamDecl],
    current: Lock,
    update: Collection[str],
) -> Planned:
    """Keep the entry, and the entries below it, of every declaration
    whose source and ref are unchanged and that is not in ``update``;
    resolve every other declaration from the cache; drop the entries
    of upstreams that are no longer declared."""
    out = Planned(Lock())
    entries: list[LockEntry] = []
    for decl in sorted(declared, key=lambda decl: decl.name):
        kept = current.get(decl.name)
        if (
            kept is not None
            and (kept.source, kept.ref) == (decl.source, decl.ref)
            and decl.name not in update
        ):
            prefix = decl.name + "/"
            group = [kept]
            group += [e for e in current.entries if e.name.startswith(prefix)]
            for entry in group:
                # PK-INH-004, PK-INH-037: a cached commit that does not
                # match its locked digest fails the run, also when
                # nothing is resolved. An absent commit is no failure
                # here: a kept entry needs no cached data (N-09).
                stored = cache.record(entry.source, entry.commit)
                if stored is not None and stored.digest != entry.digest:
                    out.diagnostics.append(
                        _mismatch(env, entry.name, entry.digest, stored.digest)
                    )
            entries += group
            continue
        entries += _resolve(env, cache, decl, out)
    if len(entries) > MAX_ENTRIES:
        out.diagnostics.append(
            env.catalog.make(
                "security.limit-exceeded",
                file="processkit.lock",
                evidence={"limit": "lock-entries", "maximum": MAX_ENTRIES},
                limit="lock-entries",
                maximum=MAX_ENTRIES,
            )
        )
    out.lock = Lock.of(entries)
    out.inputs = sorted(set(out.inputs))
    return out
