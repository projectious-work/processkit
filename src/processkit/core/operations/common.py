"""Helpers shared by the operations."""

from __future__ import annotations

from collections.abc import Callable, Iterable, Sequence
from dataclasses import replace
from typing import Any

from processkit.core.access import declarations
from processkit.core.config.project import FILE_NAME, LOCK_NAME
from processkit.core.inheritance.declarations import typed_name
from processkit.core.kernel.diagnostics import Diagnostic, ordered
from processkit.core.kernel.result import OperationResult
from processkit.core.ontology.kinds import KindInfo, KindTable
from processkit.core.ontology.references import ROOT, is_name, parse_ref
from processkit.core.ontology.registry import Registry
from processkit.core.operations.context import Context
from processkit.core.operations.disclosure import names_item
from processkit.core.ports import AccessSet
from processkit.core.repository.itemset import Item, Snapshot
from processkit.core.repository.revision import read_state
from processkit.core.serving.status import full_status
from processkit.core.validation import hints
from processkit.core.writes.pipeline import Written, blocked_targets
from processkit.core.writes.plan import Plan

WRITING_COMMANDS = frozenset(
    {"init", "create", "apply", "format", "lock", "migrate", "fetch"}
)


def result(
    ctx: Context,
    command: str,
    *,
    data: Any = None,
    diagnostics: Iterable[Diagnostic] = (),
    snapshot: Snapshot | None = None,
    plan: Plan | None = None,
    written: Written | None = None,
    names: Iterable[str] = (),
    text: dict[str, Any] | None = None,
    addressed: tuple[str, str, str] | None = None,
) -> OperationResult:
    """Build the result with diagnostics in the order of I-03.
    ``addressed`` is the identity a single-item command names."""
    found = list(diagnostics)
    signal = None
    changes = () if command in WRITING_COMMANDS else None
    if written is not None:
        found += written.diagnostics
        signal = written.signal
        changes = tuple(change.to_json() for change in written.changes)
    elif plan is not None:
        # Not run through the pipeline: its refusal of a target the
        # plan could not describe is reported all the same (V3-02).
        found += blocked_targets(plan, ctx.fs, ctx.catalog)
    if plan is not None and plan.blocked:
        plan = None  # refused before it is shown
    if snapshot is not None:
        shown = repository_diagnostics(snapshot, command, addressed)
        if is_remote(ctx):
            # A finding of the resolution that names an item is never
            # shown to a non-local principal: the item may be one it
            # cannot read (PK-ACC-023, ``filtering.surfaces``).
            shown = [made for made in shown if not names_item(made)]
        found += shown
    if command == "validate":
        # PK-INH-045 with review F-07: an error in every form of
        # ``validate``, also when no snapshot could be opened.
        found = [
            replace(made, severity="error")
            if made.code == LOCK_OUTDATED
            else made
            for made in found
        ]
    if not is_remote(ctx):
        # PK1-P6 F-04: say what a release schema allows. Shown to the
        # ``local`` principal only (PK1-P8 plan review, finding 11).
        found = hints.explained(found, ctx.services.schemas, ctx.catalog)
    revision = snapshot.revision if snapshot else basic_revision(ctx)
    return OperationResult(
        command=command,
        data=data,
        diagnostics=ordered(ctx.diagnostics, found),
        root=ctx.root,
        revision=revision,
        generation=snapshot.generation if snapshot else None,
        plan=plan.to_json() if plan else None,
        changes=changes,
        names=tuple(names),
        signal=signal,
        text=text or {},
    )


LOCK_OUTDATED = "inheritance.lock-outdated"


SINGLE_ITEM_COMMANDS = frozenset({"get item", "describe"})


def repository_diagnostics(
    snapshot: Snapshot,
    command: str,
    addressed: tuple[str, str, str] | None = None,
) -> list[Diagnostic]:
    """Findings of the resolution that no served item carries.

    Repository-scoped findings (the lock, the upstreams, the winners
    and lists of the configuration) are reported by every command; in
    ``validate`` an outdated lock is an error (PK-INH-045, F-07).

    An item-scoped finding (``inheritance.winner-missing``) belongs to
    the identity in its evidence (integration loop 1, IL4-06):
    ``validate`` reports it as an error; a single-item command reports
    it only when it addresses that identity; a command that returns
    many items reports it as a warning, so that the item is not left
    out silently and one unresolved identity does not fail the
    command."""
    wanted = typed_name(addressed) if addressed else None
    served = addressed is not None and snapshot.find(*addressed) is not None
    out = []
    for made in snapshot.diagnostics:
        concerns = (made.evidence or {}).get("item")
        if command == "validate" or not _item_scoped(made):
            out.append(made)
        elif command in SINGLE_ITEM_COMMANDS:
            if concerns != wanted:
                continue
            # The addressed identity: an error when the finding leaves
            # it unserved, a warning when another upstream provides it.
            out.append(replace(made, severity="warning") if served else made)
        else:
            out.append(replace(made, severity="warning"))
    return out


LOCAL = "local"
EXTENSION = "OntologyExtension"
# The verb of ``get``, ``explain``, ``resources/read``, ``prompts/get``
# and of the OntologyExtension lookup behind ``ontology``.
GET = declarations.operation("get").verb or ""


def is_remote(ctx: Context) -> bool:
    """Whether the request acts for a non-local principal: only then
    Roles and Bindings decide and unreadable items must not be
    observable (PK-ACC-046, PK-PROD-011)."""
    return ctx.request is not None and not ctx.request.local


def verb_of(operation: str) -> str:
    """The verb an operation requires, from the one registry
    (PK-ACC-045; delta review DR-03). An operation without a verb
    reads no stored item and must not ask for one."""
    verb = declarations.operation(operation).verb
    if verb is None:
        raise KeyError(operation)
    return verb


def decide(
    ctx: Context, verb: str, kind: str, namespace: str, name: str
) -> None:
    """Note one access decision of the request for the audit log
    (PK-ACC-053); nothing for the ``local`` principal."""
    request = ctx.request
    if request is not None and request.decisions is not None:
        request.decisions.decide(verb, kind, namespace, name)


def decide_candidates(
    ctx: Context,
    snapshot: Snapshot,
    verb: str,
    kinds: Sequence[str] | None = None,
    namespace: str | None = None,
    only: Callable[[Item], bool] | None = None,
) -> None:
    """Note the decision for every candidate of an operation: every
    served item of its kinds and namespace scope, before selector,
    profiles, pin, matching, and paging (baseline N-16). The
    candidates are those of the whole served state, also where
    ``snapshot`` is the view of a non-local principal, so a denied
    candidate is recorded."""
    request = ctx.request
    if request is None or request.decisions is None:
        return
    snapshot = request.state.snapshot or snapshot
    for item in snapshot.served():
        if kinds is not None and item.kind not in kinds:
            continue
        if namespace is not None and item.namespace != namespace:
            continue
        if only is not None and not only(item):
            continue
        request.decisions.decide(
            verb, item.kind or "", item.namespace, item.name or ""
        )


def tables(ctx: Context, snapshot: Snapshot) -> tuple[KindTable, Registry]:
    """The kind table and the registry of the request. For a
    non-local principal ``snapshot`` is its view, and the tables hold
    the release entries and the entries of the OntologyExtensions of
    the view the principal may ``get``; a kind of another extension
    is an unknown kind (baseline N-19). The lookup is no operation on
    an item and writes no decision record (verification round 1,
    V-05; baseline N-38)."""
    if not is_remote(ctx):
        return snapshot.kinds, snapshot.registry
    if ctx.visible is not None and ctx.visible[0] is snapshot:
        return ctx.visible[1], ctx.visible[2]
    access = access_of(ctx, snapshot)
    readable = {
        item.name
        for item in snapshot.served()
        if item.kind == EXTENSION
        and access.may(GET, EXTENSION, item.namespace, item.name or "")
    }
    kinds = KindTable(
        [
            info
            for info in snapshot.kinds.kinds
            if not getattr(info, "extension", None)
            or info.extension in readable
        ],
        snapshot.kinds.reserved,
    )
    wanted = {f"{EXTENSION}/{name}" for name in readable}
    document = dict(snapshot.registry.document)
    for member in ("concepts", "relationTypes"):
        document[member] = [
            entry
            for entry in document[member]
            if "extension" not in entry or entry["extension"] in wanted
        ]
    registry = Registry(document)
    ctx.visible = (snapshot, kinds, registry)
    return kinds, registry


def reference_target(
    snapshot: Snapshot, text: Any
) -> tuple[str, str, str] | None:
    """The identity a typed reference names (PK-MODEL-071)."""
    ref = parse_ref(text)
    if ref is None:
        return None
    info = snapshot.kinds.get(ref.kind)
    if info is not None and not info.namespaced:
        return (ref.kind, ROOT, ref.name)
    return (ref.kind, ref.namespace or ROOT, ref.name)


def item_status(ctx: Context, snapshot: Snapshot, item: Item) -> dict[str, Any]:
    """The full status of a single-item result. For a non-local
    principal a reference to an item it may not ``get`` is unresolved
    and carries nothing of the target (PK-ACC-024, baseline N-17), and
    a diagnostic that names another file or item is reduced to its
    code (baseline N-18)."""
    status = full_status(item, snapshot.revision["commit"])
    if not is_remote(ctx):
        return status
    access = access_of(ctx, snapshot)
    references = []
    for entry in status["references"]:
        target = reference_target(snapshot, entry.get("ref"))
        if entry.get("resolved") and target is not None:
            verb = verb_of("reference resolution")
            decide(ctx, verb, *target)
            if access.may(verb, *target):
                references.append(entry)
                continue
        references.append(
            {
                "pointer": entry.get("pointer"),
                "ref": entry.get("ref"),
                "resolved": False,
            }
        )
    status["references"] = references
    own = {item.path, *item.file_digests}
    own.update(path for path, _ in item.override_files)
    if item.amended_by is not None:
        own.add(item.amended_by.path)
        own.update(item.amended_by.file_digests)
    typed = {item.typed_name()}
    ordered_found = sorted(item.diagnostics, key=lambda made: made.sort_key())
    shown = []
    for made in ordered_found:
        named = (made.evidence or {}).get("item")
        foreign = (made.file is not None and made.file not in own) or (
            isinstance(named, str)
            and named not in typed
            and reference_target(snapshot, named) != item.key
        )
        if foreign:
            bare = ctx.catalog.make(
                made.code, severity=made.severity, category=made.category
            )
            shown.append(bare.to_json())
        else:
            shown.append(made.to_json())
    status["validation"]["diagnostics"] = shown
    return status


def _item_scoped(made: Diagnostic) -> bool:
    """A finding that concerns one item identity: scope ``item``, or
    ``inheritance.upstream-invalid`` that names the item an upstream
    error concerns (verification round 1, O-3)."""
    if made.scope == "item":
        return True
    named = (made.evidence or {}).get("item")
    return made.code == "inheritance.upstream-invalid" and bool(named)


def access_of(ctx: Context, snapshot: Snapshot) -> AccessSet:
    """The access set of the request (one per request, PK-MCP-080)."""
    if ctx.request is not None:
        return ctx.request.access
    return ctx.access.access_set(ctx.principal, snapshot.served())


def pinned_of(ctx: Context) -> tuple[str, ...]:
    """The sorted pinned profiles of the request; empty for the CLI."""
    return tuple(ctx.request.pinned) if ctx.request is not None else ()


def basic_revision(ctx: Context) -> dict[str, Any] | None:
    """Revision of the selected root when no snapshot was opened.

    Without loaded items, every uncommitted path below the content
    directory counts, besides ``processkit.toml`` and
    ``processkit.lock``. For a non-local principal only these two
    files count: it reads no item of a state that is not served, so
    no file of an item may show (verification round 1, V-04).
    """
    if ctx.root is None:
        return None
    commit, status, known = read_state(ctx.git, ctx.root)
    dirty = status.all_paths()
    content = ctx.project.content_directory + "/"
    remote = is_remote(ctx)
    uncommitted = (
        commit is None
        or not known
        or any(
            path in (FILE_NAME, LOCK_NAME)
            or (not remote and path.startswith(content))
            for path in dirty
        )
    )
    return {"commit": commit, "uncommitted": uncommitted}


class Cancelled(Exception):
    """The request was cancelled or timed out; its work stops."""


def check_cancelled(ctx: Context) -> None:
    """Stop the work of a serving request whose cancel flag is set
    (PK-MCP-040). The CLI handles its own signals and is not checked."""
    if ctx.request is not None and ctx.interrupt.requested() is not None:
        raise Cancelled


CACHE_HIT = "mcp-context-serving.cache-hit"
CACHE_MISS = "mcp-context-serving.cache-miss"


def cached(
    ctx: Context,
    tool: str,
    key: str,
    build: Callable[[], OperationResult],
) -> OperationResult:
    """Answer from the result cache of the session, or assemble and
    store. The cache state goes to the log, never into the result
    (PK-MCP-086)."""
    cache = ctx.cache
    source = ctx.request.state.source_digest if ctx.request else ""
    found = cache.get(key, source) if cache is not None else None
    event = CACHE_HIT if found is not None else CACHE_MISS
    ctx.log(
        "info",
        event,
        f"{tool} answered {'from the cache' if found else 'by assembly'}",
        fields={"tool": tool, "cacheKey": key},
        operation=tool,
    )
    if found is not None:
        return found
    check_cancelled(ctx)
    made = build()
    check_cancelled(ctx)
    if cache is not None:
        cache.put(key, source, made)
    return made


def resolve_kind(
    ctx: Context, snapshot: Snapshot, token: str, exact: bool = False
) -> tuple[KindInfo | None, list[Diagnostic]]:
    """Resolve a TYPE operand (PK-CLI-049), or with ``exact`` the
    case-sensitive ``kind`` argument of a tool (PK-CONT-019)."""
    kinds, _ = tables(ctx, snapshot)
    info = kinds.get(token) if exact else kinds.resolve(token)
    if info is None:
        return None, [
            ctx.catalog.make("content-kinds.unknown-kind", kind=token)
        ]
    return info, []


def not_found(ctx: Context, kind: str, namespace: str, name: str) -> Diagnostic:
    return ctx.catalog.make(
        "mcp-context-serving.item-not-found",
        kind=kind,
        namespace=namespace,
        name=name,
    )


def invalid_argument(ctx: Context, argument: str, reason: str) -> Diagnostic:
    return ctx.catalog.make(
        "mcp-context-serving.invalid-argument",
        evidence={"argument": argument},
        argument=argument,
        reason=reason,
    )


def find_item(
    ctx: Context, snapshot: Snapshot, kind: str, namespace: str, name: str
) -> Item | None:
    """Find a served item the principal may get. The key is looked up
    in the access set first and nothing else depends on whether the
    item exists, so a forbidden item and a missing item take the same
    path (PK-ACC-023, PK-ACC-049; invariant I-41)."""
    access = access_of(ctx, snapshot)
    if is_name(namespace) and is_name(name):
        decide(ctx, GET, kind, namespace, name)
    if not access.may(GET, kind, namespace, name):
        return None
    return snapshot.find(kind, namespace, name)
