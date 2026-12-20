"""Conflicts, manual actions of validation, plan content, leftovers
(PK-MIG-013, -018, -019, -027; PK1-P7 plan 4.10, readings E-06, N-02,
N-03, N-14). Pure functions over converted items."""

from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import dataclass, field

from processkit.core import paths
from processkit.core.kernel.diagnostics import Diagnostic, DiagnosticCatalog
from processkit.core.migration.mapping import Draft

TEMPLATES = "context/templates/"


@dataclass
class Candidate:
    """A draft with its target files; ``actions`` block it."""

    draft: Draft
    contents: dict[str, bytes] = field(default_factory=dict)
    actions: list[Diagnostic] = field(default_factory=list)

    @property
    def blocked(self) -> bool:
        return bool(self.actions)

    @property
    def sources(self) -> tuple[str, ...]:
        return self.draft.source.paths


def unnamed(candidate: Candidate, catalog: DiagnosticCatalog) -> Diagnostic:
    """The manual action of an item without a usable name (N-14)."""
    missing = candidate.draft.name is None
    return catalog.make(
        "migration.converted-item-invalid",
        file=candidate.draft.source.path,
        pointer="/metadata/name",
        constraint="ontology.missing-field"
        if missing
        else "content-kinds.invalid-name",
        evidence={"targetKind": candidate.draft.target_kind},
        path=candidate.draft.source.path,
        reason="the v1 name is missing"
        if missing
        else "the v1 name is not a valid name or a file path of the "
        "item cannot be built",
    )


def conflicts(
    candidates: Iterable[Candidate],
    tracked: Iterable[str],
    exists: Callable[[str], bool],
    catalog: DiagnosticCatalog,
    obstructed: Callable[[str], bool] = lambda target: False,
) -> None:
    """Add ``migration.target-conflict`` to every candidate whose
    target is shared, exists without being a source file of the plan,
    collides with another path by case folding or normalization, or
    lies below an existing file. ``obstructed`` says whether the
    parent path of a target holds an entry that is no directory, or a
    nested repository, in the working tree."""
    candidates = list(candidates)
    by_key: dict[str, set[int]] = {}
    for index, candidate in enumerate(candidates):
        for target in candidate.contents:
            by_key.setdefault(paths.collision_key(target), set()).add(index)
    plan_sources = {
        path
        for candidate in candidates
        if not candidate.blocked
        for path in candidate.sources
    }
    tracked = set(tracked)
    tracked_keys: dict[str, set[str]] = {}
    for path in tracked:
        tracked_keys.setdefault(paths.collision_key(path), set()).add(path)
    failing: dict[int, str] = {}
    for index, candidate in enumerate(candidates):
        if candidate.blocked:
            continue
        for target in sorted(candidate.contents):
            key = paths.collision_key(target)
            shared = len(by_key[key]) > 1
            foreign = exists(target) and target not in plan_sources
            folded = bool(tracked_keys.get(key, set()) - {target})
            parent = paths.parent(target)
            below_file = False
            while parent:
                if parent in tracked:
                    below_file = True
                parent = paths.parent(parent)
            if shared or foreign or folded or below_file or obstructed(target):
                failing.setdefault(index, target)
    # Every source that shares a target is named, blocked or not.
    for indexes in by_key.values():
        if len(indexes) > 1:
            for index in indexes:
                target = next(
                    t
                    for t in sorted(candidates[index].contents)
                    if len(by_key[paths.collision_key(t)]) > 1
                )
                failing.setdefault(index, target)
    for index, target in sorted(failing.items()):
        candidate = candidates[index]
        if any(
            action.code == "migration.target-conflict"
            for action in candidate.actions
        ):
            continue
        candidate.actions.append(
            catalog.make(
                "migration.target-conflict",
                file=candidate.draft.source.path,
                evidence={"targetPath": target},
                path=candidate.draft.source.path,
                target=target,
            )
        )


def invalid_actions(
    candidate: Candidate,
    found: Iterable[Diagnostic],
    catalog: DiagnosticCatalog,
) -> list[Diagnostic]:
    """One manual action per validation error of the item
    (PK-MIG-018); warnings are not reported (reading N-34)."""
    envelope = min(candidate.contents) if candidate.contents else None
    out = []
    for made in found:
        if not made.is_error:
            continue
        evidence = {"targetKind": candidate.draft.target_kind}
        if made.file or envelope:
            evidence["targetPath"] = made.file or envelope
        out.append(
            catalog.make(
                "migration.converted-item-invalid",
                file=candidate.draft.source.path,
                pointer=made.pointer,
                constraint=made.code,
                evidence=evidence,
                path=candidate.draft.source.path,
                reason=made.message.rstrip("."),
            )
        )
    return out


def plan_content(
    candidates: Iterable[Candidate],
) -> tuple[dict[str, bytes], list[str]]:
    """Target bytes and deletes of the convertible items: every source
    file that is no target path is deleted (PK-MIG-013)."""
    contents: dict[str, bytes] = {}
    sources: set[str] = set()
    for candidate in candidates:
        if candidate.blocked:
            continue
        contents.update(candidate.contents)
        sources.update(candidate.sources)
    return contents, sorted(sources - set(contents))


def leftovers(
    tracked: Iterable[str],
    locations: Iterable[str],
    planned: Iterable[str],
    claimed: Iterable[str],
    v1_files: Iterable[str],
    catalog: DiagnosticCatalog,
) -> list[Diagnostic]:
    """Tracked files that stay at a declared location and are neither
    plan targets, files of a source, nor files of a v1 item (N-02)."""
    prefixes = tuple(location.rstrip("/") + "/" for location in locations)
    skip = set(planned) | set(claimed) | set(v1_files)
    out = []
    for path in sorted(set(tracked)):
        if path in skip or path.startswith(TEMPLATES):
            continue
        if path.startswith(prefixes):
            out.append(
                catalog.make(
                    "migration.leftover-in-content-location",
                    file=path,
                    path=path,
                )
            )
    return out
