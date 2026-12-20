"""Opens the selected repository as a validated snapshot."""

from __future__ import annotations

import dataclasses
from collections.abc import Sequence
from dataclasses import dataclass

import processkit.core.kinds  # noqa: F401  (registers the kind rules)
from processkit.core import paths
from processkit.core.config.project import FILE_NAME, LOCK_NAME
from processkit.core.inheritance import access_import, overrides, service
from processkit.core.kernel.diagnostics import Diagnostic
from processkit.core.kernel.digest import sha256_digest
from processkit.core.operations.context import Context
from processkit.core.operations.disclosure import blocked_for_remote
from processkit.core.ports import PASSED, CheckOutcome, FileSystem
from processkit.core.repository import revision
from processkit.core.repository.itemset import Item, Snapshot
from processkit.core.repository.loader import Loader
from processkit.core.validation.engine import Engine


@dataclass
class Opened:
    """A snapshot, or the diagnostics that prevented one, with the
    outcomes of the health checks ``lock`` and ``upstreams-fetched``."""

    snapshot: Snapshot | None
    diagnostics: list[Diagnostic]
    lock: CheckOutcome = CheckOutcome(PASSED)
    fetched: CheckOutcome = CheckOutcome(PASSED)


def make_loader(ctx: Context, fs: FileSystem | None = None) -> Loader:
    """Loader over the selected root."""
    assert ctx.root is not None
    return Loader(
        fs or ctx.fs,
        ctx.root,
        ctx.project.content_directory,
        ctx.settings.limits,
        ctx.catalog,
        ctx.services.kinds,
        ctx.services.kinds_data["extensionLocation"],
    )


def make_engine(ctx: Context, profiles: Sequence[str] | None = None) -> Engine:
    """The engine; ``profiles`` are the known profiles of the effective
    item set (PK-MCP-090), else those of the repository."""
    services = ctx.services
    return Engine(
        ctx.catalog,
        services.kinds,
        services.registry,
        services.schemas,
        services.release["contentApiVersions"],
        ctx.project.profiles if profiles is None else profiles,
        ctx.settings.redaction_patterns,
        services.kinds_data["extensionLocation"],
    )


def inheritance_env(ctx: Context) -> service.Env:
    """Release tables, limits, and the operator's import list."""
    services = ctx.services
    return service.Env(
        catalog=ctx.catalog,
        limits=ctx.settings.limits,
        schemas=services.schemas,
        keys=services.keys,
        kinds=services.kinds,
        extension_location=services.kinds_data["extensionLocation"],
        imports=tuple(ctx.settings.operator.get(access_import.KEY, ())),
    )


def _attribute(items: list[Item]) -> None:
    """After validation: a finding inside an upstream copy names the
    upstream (invariant I-35), and the item an ``amend`` override
    serves carries the findings of the overriding local item."""
    for item in items:
        if item.upstream is not None:
            item.diagnostics = [
                dataclasses.replace(
                    made,
                    evidence={
                        **(made.evidence or {}),
                        "upstream": item.upstream,
                    },
                )
                for made in item.diagnostics
            ]
        if item.amended_by is not None:
            item.diagnostics += item.amended_by.diagnostics


@dataclass(frozen=True)
class Gathered:
    """The files of the repository, loaded and resolved against the
    upstreams, before any validation; and the Git state."""

    items: tuple[Item, ...]
    notices: tuple[Diagnostic, ...]
    profiles: tuple[str, ...]
    lock_check: CheckOutcome
    fetched_check: CheckOutcome
    blocking: tuple[Diagnostic, ...]
    commit: str | None
    status: object
    known: bool


def _gather(
    ctx: Context,
    reader: FileSystem,
    fs: FileSystem | None,
    draft: Item | None,
    needs_upstreams: bool,
) -> Gathered:
    """Load the files and resolve them. A ``draft`` takes the place
    of the stored item of its identity before the resolution."""
    items = make_loader(ctx, fs).load(ctx.project.document_sources)
    if draft is not None:
        items = [
            item
            for item in items
            if not (
                item.identified and draft.identified and item.key == draft.key
            )
        ]
        items.append(draft)
    commit, status, known = revision.read_state(ctx.git, ctx.root)
    profiles = tuple(ctx.project.profiles)
    notices: list[Diagnostic] = []
    blocking: list[Diagnostic] = []
    lock_check = fetched_check = CheckOutcome(PASSED)
    if needs_upstreams:
        # Inherited items come offline from the lock and the local
        # cache (PK-CLI-005); no code on this path can fetch.
        found = service.resolve_reads(
            inheritance_env(ctx),
            reader,
            ctx.upstreams.cache(reader, ctx.root),
            ctx.root,
            ctx.project,
            items,
            commit,
        )
        lock_check, fetched_check = found.lock_check, found.fetched_check
        if found.blocking:
            blocking = [*found.diagnostics, *found.blocking]
        else:
            items, notices, profiles = (
                found.items,
                found.diagnostics,
                tuple(found.profiles),
            )
    return Gathered(
        tuple(items),
        tuple(notices),
        profiles,
        lock_check,
        fetched_check,
        tuple(blocking),
        commit,
        status,
        known,
    )


def _copies(items: list[Item]) -> list[Item]:
    """Items of one view: validation writes findings, references, and
    flags into an item, so a view gets its own shells around the
    shared parsed documents."""
    made = {
        id(item): dataclasses.replace(
            item,
            diagnostics=list(item.diagnostics),
            references=list(item.references),
        )
        for item in items
    }
    for copy in made.values():
        amending = copy.amended_by
        if amending is not None:
            copy.amended_by = made.get(id(amending)) or dataclasses.replace(
                amending,
                diagnostics=list(amending.diagnostics),
                references=list(amending.references),
            )
    return list(made.values())


def open_snapshot(
    ctx: Context,
    *,
    draft: Item | None = None,
    fs: FileSystem | None = None,
    needs_upstreams: bool = True,
) -> Opened:
    """Load, validate, and attribute the repository (offline).

    Within a serving request the snapshot of the request is returned,
    so one request sees one generation (invariant I-14)."""
    assert ctx.root is not None
    request = ctx.request
    view_key = None
    if request is not None and draft is None and fs is None:
        state = request.state
        loaded = state.loaded
        blocking = list(loaded.blocking)
        if request.local:
            return Opened(
                state.snapshot, blocking, loaded.lock, loaded.upstreams
            )
        # Also a blocked state shows a non-local principal no finding
        # that names an item or the operator configuration (delta
        # review DR-02).
        blocking = blocked_for_remote(blocking, ctx.catalog)
        if state.snapshot is None:
            return Opened(None, blocking, loaded.lock, loaded.upstreams)
        # A non-local principal reads the served state as its access
        # set sees it: the items it may read, validated among
        # themselves (verification round 1, V-02 and V-03). One view
        # per served state and access-set digest.
        view_key = (
            state.serial,
            state.source_digest,
            request.access.digest,
            getattr(request.access, "hidden", frozenset()),
        )
        if request.views is not None:
            known_view = request.views.get(view_key)
            if known_view is not None:
                return Opened(
                    known_view, blocking, loaded.lock, loaded.upstreams
                )
    reader = fs or ctx.fs
    remote = request is not None and not request.local and fs is None
    # A non-local principal's override draft is resolved against its
    # upstream target only when the principal may ``get`` that target
    # (the inherited item of the draft's own identity); otherwise it
    # is answered exactly as for a target that does not exist (delta
    # review DR-06).
    stated = (
        overrides.declared(draft.kind, draft.doc)
        if remote and draft is not None and draft.identified
        else None
    )
    resolved = stated is not None and request.access.may("get", *draft.key)
    # The loaded and resolved files are the same for every principal
    # of a served state: they are read once per state, and a view
    # copies the items it validates (verification round 2, W-02).
    shared = remote and needs_upstreams and not resolved
    if shared:
        base = request.state.memo(
            "gathered", lambda: _gather(ctx, reader, None, None, True)
        )
    else:
        joining = draft if draft is not None and not remote else None
        if resolved:
            joining = draft
        base = _gather(ctx, reader, fs, joining, needs_upstreams)
    lock_check, fetched_check = base.lock_check, base.fetched_check
    if base.blocking:
        return Opened(None, list(base.blocking), lock_check, fetched_check)
    items = list(base.items)
    notices, profiles = list(base.notices), base.profiles
    commit, status, known = base.commit, base.status, base.known
    phantoms: frozenset[tuple[str, str, str]] = frozenset()
    namespaces: frozenset[str] = frozenset()
    if remote:
        # A non-local principal sees the items it may read (with
        # ``get`` or ``list``), validated among themselves: every
        # rule that judges one item by another runs over these items
        # only, so no outcome, diagnostic, kind, or count depends on
        # an item the principal may not read (PK-PROD-011,
        # PK-ACC-023). A draft is checked against the same items and
        # joins after the resolution, so it cannot probe an upstream
        # item through an override either.
        access = request.access

        hidden = getattr(access, "hidden", frozenset())

        def readable(item: Item) -> bool:
            # A file of a readable identity that is itself not
            # granted (a duplicate with other labels) stays out.
            if (item.upstream, item.path) in hidden:
                return False
            key = (item.kind or "", item.namespace, item.name or "")
            return access.may("get", *key) or access.may("list", *key)

        def same(item: Item) -> bool:
            # The resolved draft replaced or amended the inherited
            # item of its identity; otherwise that item is left out.
            return (
                draft is not None
                and not resolved
                and draft.identified
                and item.key == draft.key
            )

        kept = [
            item
            for item in items
            if item is not draft
            and item.identified
            and not same(item)
            and readable(item)
        ]
        # Existence only, never a field, of what the principal may
        # not read: a typed reference of a stored item to a served
        # item resolves as without access control (residual N-17),
        # and a Container that holds a readable item is a known
        # namespace (N-32).
        shot = request.state.snapshot
        present = {item.key for item in kept}
        outside = {
            item.key
            for item in (shot.served() if shot is not None else ())
            if item.key not in present
        }
        if draft is not None and draft.identified:
            outside.discard(draft.key)
        phantoms = frozenset(outside)
        namespaces = frozenset(
            key[2]
            for key in outside
            if key[0] == "Container"
            and any(item.namespace == key[2] for item in kept)
        )
        items = _copies(kept) if shared else kept
        if draft is not None:
            items.append(draft)
        if draft is not None and stated is not None and not resolved:
            outcome = overrides.apply(
                draft.kind or "",
                draft.namespace,
                draft.name or "",
                draft.doc or {},
                None,
                (),
            )
            draft.diagnostics += [
                ctx.catalog.make(
                    finding.code,
                    file=draft.path,
                    pointer=finding.pointer,
                    evidence=dict(finding.evidence),
                    **finding.facts,
                )
                for finding in outcome.findings
            ]
    validated = make_engine(ctx, profiles).validate(
        items, phantoms=phantoms, namespaces=namespaces
    )
    if remote:
        # A file that stops itself (wrong location, missing envelope)
        # is served to nobody and judged no other item; it may carry
        # an identity the principal reads through another file, so
        # it is no part of the view.
        items = [item for item in items if item.draft or not item.stop]
    _attribute(items)
    stored = [item for item in items if not item.draft]
    revision.mark_uncommitted(stored, commit, status, known)
    # For a non-local principal the revision is that of the items it
    # may read (verification round 1, V-04).
    rev = revision.revision_object(
        commit, status, stored, (FILE_NAME, LOCK_NAME), known
    )
    limit = ctx.services.keys.max_bytes
    lock_path = paths.join(ctx.root, LOCK_NAME)
    lock = None
    if reader.lstat(lock_path):
        try:
            lock = sha256_digest(
                reader.read_bytes(lock_path, limit, root=ctx.root)
            )
        except OSError:
            # Gone or refused since the check: as if absent; the read
            # of the lock itself reports it.
            lock = None
    config = sha256_digest(ctx.project_bytes or b"")
    snapshot = Snapshot(
        root=ctx.root,
        items=items,
        kinds=validated.kinds,
        registry=validated.registry,
        revision=rev,
        # The generation is that of the whole served state for every
        # caller (frozen formula; recorded residual N-34).
        generation=(
            request.state.generation
            if remote and request.state.generation is not None
            else revision.generation(rev, config, lock, stored)
        ),
        containers=validated.containers,
        diagnostics=notices,
        profiles=profiles,
        upstreams=tuple(
            entry["name"]
            for entry in ctx.project.upstreams
            if isinstance(entry.get("name"), str)
        ),
    )
    if view_key is not None and request.views is not None:
        request.views.put(view_key, snapshot)
    return Opened(snapshot, [], lock_check, fetched_check)
