"""Inherited content for reads: the lock state, the locked commits of
the local cache, and the effective item set (PK-INH-002, -003, -045;
PK-CLI-005; plan section 4.14; baseline N-01, N-02, N-11, N-35).

No function here can reach a Git source: content comes only from
``UpstreamCache.record`` for a source, commit, and digest that the
lock in use names (invariants I-25, I-26)."""

from __future__ import annotations

import errno
from dataclasses import dataclass, field

from processkit.core import paths
from processkit.core.config.keys import KeyCatalog
from processkit.core.config.project import (
    FILE_NAME,
    LOCK_NAME,
    ProjectConfig,
    load_project,
)
from processkit.core.inheritance import (
    access_import,
    declarations,
    lockfile,
    resolve,
)
from processkit.core.inheritance.digest import content_digest
from processkit.core.inheritance.lockfile import Lock, LockEntry, LockError
from processkit.core.inheritance.resolve import Effective, RepoInput, Upstream
from processkit.core.inheritance.tree import ROOT, TreeReader
from processkit.core.kernel.diagnostics import Diagnostic, DiagnosticCatalog
from processkit.core.kernel.limits import Limits
from processkit.core.kernel.schemas import SchemaStore
from processkit.core.ontology.kinds import KindTable
from processkit.core.ports import (
    FAILED,
    PASSED,
    CheckOutcome,
    CommitRecord,
    FileSystem,
    LinkRefused,
    NotRegularFile,
    UpstreamCache,
)
from processkit.core.repository.itemset import Item
from processkit.core.repository.loader import Loader

NOT_FETCHED = "cli.upstream-not-fetched"
OUTDATED = "inheritance.lock-outdated"
ABSENT = "absent"
MISSING_CONFIG = "cli.root-not-found"


@dataclass(frozen=True)
class Env:
    """Release tables and limits that resolution needs."""

    catalog: DiagnosticCatalog
    limits: Limits
    schemas: SchemaStore
    keys: KeyCatalog
    kinds: KindTable
    extension_location: str
    imports: tuple[object, ...] = ()


@dataclass
class LockRead:
    """The lock file as read: ``state`` is one of ``lockfile.NONE``,
    ``VALID``, ``OUTDATED``, ``BROKEN`` (baseline N-01)."""

    state: str
    lock: Lock | None = None
    data: bytes | None = None
    diagnostics: list[Diagnostic] = field(default_factory=list)


@dataclass
class Resolution:
    """What a read gets. With ``blocking`` nothing is served."""

    items: list[Item]
    state: str = lockfile.NONE
    lock: Lock | None = None
    diagnostics: list[Diagnostic] = field(default_factory=list)
    blocking: list[Diagnostic] = field(default_factory=list)
    profiles: tuple[str, ...] = ()
    effective: Effective | None = None

    @property
    def lock_check(self) -> CheckOutcome:
        """The health check ``lock`` (baseline N-02)."""
        if self.state in (lockfile.NONE, lockfile.VALID):
            return CheckOutcome(PASSED)
        first = self.diagnostics[0].code if self.diagnostics else OUTDATED
        return CheckOutcome(FAILED, first)

    @property
    def fetched_check(self) -> CheckOutcome:
        """The health check ``upstreams-fetched``."""
        if self.blocking:
            return CheckOutcome(FAILED, NOT_FETCHED)
        return CheckOutcome(PASSED)


def lock_error(catalog: DiagnosticCatalog, error: LockError) -> Diagnostic:
    """Exactly one diagnostic for an unusable serving lock (F-08)."""
    if error.code == lockfile.INVALID:
        return catalog.make(
            error.code,
            file=LOCK_NAME,
            pointer=error.pointer or None,
            evidence=error.evidence,
            reason=error.reason,
        )
    return catalog.make(
        error.code, file=LOCK_NAME, evidence=error.evidence, **error.facts
    )


def outdated(catalog: DiagnosticCatalog) -> Diagnostic:
    return catalog.make(OUTDATED, file=LOCK_NAME)


def declared_map(project: ProjectConfig) -> dict[str, tuple[str, str]]:
    return {
        decl.name: (decl.source, decl.ref)
        for decl in declarations.upstreams(project)
    }


def read_lock(
    env: Env, fs: FileSystem, root: str, project: ProjectConfig
) -> LockRead:
    """Read ``processkit.lock`` and decide its state for reads."""
    path = paths.join(root, LOCK_NAME)
    declared = declared_map(project)
    if fs.lstat(path) is None:
        if not declared:
            return LockRead(lockfile.NONE)
        return LockRead(lockfile.OUTDATED, diagnostics=[outdated(env.catalog)])
    try:
        data = fs.read_bytes(path, env.limits.file_bytes, root=root)
    except LinkRefused:
        made = env.catalog.make(
            "storage.symlink-escape",
            file=LOCK_NAME,
            path=LOCK_NAME,
            reason="its target is outside its root",
        )
        return LockRead(lockfile.BROKEN, diagnostics=[made])
    except NotRegularFile as error:
        if error.errno == errno.EISDIR:
            # A directory is no special file (``paths.rejected``).
            made = env.catalog.make(
                "cli.io-error",
                file=LOCK_NAME,
                path=LOCK_NAME,
                reason="IsADirectoryError",
            )
        else:
            # A FIFO, socket, or device (PK-STORE-013; PK1-P8
            # verification round 3, V3-04).
            made = env.catalog.make(
                "storage.special-file", file=LOCK_NAME, path=LOCK_NAME
            )
        return LockRead(lockfile.BROKEN, diagnostics=[made])
    except OSError as error:
        made = env.catalog.make(
            "cli.io-error",
            file=LOCK_NAME,
            path=LOCK_NAME,
            reason=type(error).__name__,
        )
        return LockRead(lockfile.BROKEN, diagnostics=[made])
    try:
        lock = lockfile.parse(data, env.limits, env.schemas)
    except LockError as error:
        made = lock_error(env.catalog, error)
        return LockRead(lockfile.BROKEN, data=data, diagnostics=[made])
    if lockfile.matches(lock, declared):
        state = lockfile.VALID if lock.entries else lockfile.NONE
        return LockRead(state, lock, data)
    return LockRead(lockfile.OUTDATED, lock, data, [outdated(env.catalog)])


def usable(cache: UpstreamCache, entry: LockEntry) -> CommitRecord | None:
    """The stored commit of an entry, only when the digest recorded
    for it equals the entry's digest and the stored manifest still
    gives that digest (PK-INH-037, baseline N-07)."""
    record = cache.record(entry.source, entry.commit)
    if record is None or record.digest != entry.digest:
        return None
    if content_digest(record.entries) != record.digest:
        return None
    return record


class Trees:
    """Loads locked upstream repositories from the cache."""

    def __init__(self, env: Env, cache: UpstreamCache) -> None:
        self.env = env
        self.cache = cache
        self.readers: list[tuple[LockEntry, TreeReader]] = []
        self.missing: list[LockEntry] = []

    def reader(self, entry: LockEntry) -> TreeReader | None:
        record = usable(self.cache, entry)
        if record is None:
            self.missing.append(entry)
            return None
        tree = TreeReader(record, self.cache)
        self.readers.append((entry, tree))
        return tree

    def damaged(self) -> list[LockEntry]:
        return [entry for entry, tree in self.readers if tree.damaged]

    def read(self, tree: TreeReader, name: str, limit: int) -> bytes | None:
        """A file of the tree root; None when absent. An oversized
        file is returned oversized, so the parser reports it."""
        path = f"{ROOT}/{name}"
        if tree.stat(path) is None:
            return None
        try:
            return tree.read_bytes(path, limit)
        except OSError:
            return None

    def own_lock(
        self, tree: TreeReader, project: ProjectConfig
    ) -> tuple[Lock | None, str | None, str | None]:
        """An upstream's own lock, or the reason it cannot be used
        (PK-INH-041, baseline N-11) with the parser code, if any."""
        env = self.env
        declared = declared_map(project)
        data = self.read(tree, LOCK_NAME, env.limits.file_bytes)
        if data is None:
            return None, (ABSENT if declared else None), None
        try:
            lock = lockfile.parse(data, env.limits, env.schemas)
        except LockError as error:
            if error.code == lockfile.INVALID:
                return None, error.reason, None
            return None, lockfile.SCHEMA_REASON, error.code
        if not lockfile.matches(lock, declared):
            return None, "outdated", None
        return lock, None, None

    def upstream(self, entry: LockEntry) -> Upstream | None:
        """Configuration, own lock, and local items of a locked entry;
        None when its commit is not usable from the cache."""
        tree = self.reader(entry)
        if tree is None:
            return None
        env = self.env
        data = self.read(tree, FILE_NAME, env.keys.max_bytes)
        if data is None:
            return Upstream(failure=MISSING_CONFIG)
        project, found = load_project(data, env.keys, env.schemas, env.catalog)
        if not project.loaded:
            # Unparsable or of an unsupported version (review F-17);
            # every other finding changes nothing downstream.
            code = found[0].code if found else "cli.config-invalid-value"
            return Upstream(failure=code)
        lock, problem, code = self.own_lock(tree, project)
        loader = Loader(
            tree,
            ROOT,
            project.content_directory,
            env.limits,
            env.catalog,
            env.kinds,
            env.extension_location,
        )
        items = loader.load(project.document_sources)
        repo = RepoInput(project, items, entry.commit)
        return Upstream(repo, None, problem, code, lock)


def inspect(
    env: Env, cache: UpstreamCache, record: CommitRecord
) -> tuple[ProjectConfig, Lock | None, str | None, str | None]:
    """The configuration and the own lock of a stored commit, or the
    reason the lock cannot be used, with the parser code if any. Used
    by ``fetch`` and ``lock``; it loads no item."""
    trees = Trees(env, cache)
    tree = TreeReader(record, cache)
    data = trees.read(tree, FILE_NAME, env.keys.max_bytes)
    project = ProjectConfig()
    if data is not None:
        project, _ = load_project(data, env.keys, env.schemas, env.catalog)
    return (project, *trees.own_lock(tree, project))


def not_fetched(catalog: DiagnosticCatalog, name: str) -> Diagnostic:
    return catalog.make(NOT_FETCHED, evidence={"upstream": name}, upstream=name)


def effective_set(
    env: Env,
    cache: UpstreamCache,
    lock: Lock,
    project: ProjectConfig,
    items: list[Item],
    commit: str | None,
) -> tuple[Effective, list[str]]:
    """Resolve with ``lock`` as it is (review F-05). Returns the
    effective set and the names of entries whose commit is not usable
    from the cache; their items are absent from the set."""
    trees = Trees(env, cache)
    names: dict[tuple[str, str, str], list[str]] = {}
    for entry in lock.entries:
        key = (entry.source, entry.commit, entry.digest)
        names.setdefault(key, []).append(entry.name)
    made = resolve.resolve(
        RepoInput(project, items, commit),
        lock.entries,
        trees.upstream,
        env.catalog,
    )
    missing: set[str] = set()
    for entry in [*trees.missing, *trees.damaged()]:
        missing.update(names[(entry.source, entry.commit, entry.digest)])
    # Only entries that the resolution asked for can be missing: an
    # entry that no upstream on its path declares is never read
    # (verification round 1, F-02), and what lies below a missing
    # entry is not known to be needed.
    return made, sorted(missing)


def resolve_reads(
    env: Env,
    fs: FileSystem,
    cache: UpstreamCache,
    root: str,
    project: ProjectConfig,
    items: list[Item],
    commit: str | None,
) -> Resolution:
    """The item set a read operation serves (baseline N-01)."""
    read = read_lock(env, fs, root, project)
    out = Resolution(
        items,
        read.state,
        read.lock,
        list(read.diagnostics),
        profiles=tuple(project.profiles),
    )
    out.diagnostics += access_import.unknown(
        env.imports, read.lock, env.catalog
    )
    lock = read.lock
    if lock is None and read.state == lockfile.NONE:
        lock = Lock()
    if lock is None:
        # A lock that cannot be used, or none although upstreams are
        # declared: local items only; the override and conflict rules
        # are not evaluated.
        return out
    made, missing = effective_set(env, cache, lock, project, items, commit)
    if missing:
        out.blocking = [not_fetched(env.catalog, name) for name in missing]
        return out
    out.effective = made
    out.items = made.items
    own = tuple(project.profiles)
    out.profiles = (*own, *sorted(made.profiles - set(own)))
    out.diagnostics += made.diagnostics
    if made.lock_mismatch and out.state != lockfile.OUTDATED:
        out.state = lockfile.OUTDATED
        out.diagnostics.insert(0, outdated(env.catalog))
    return out
