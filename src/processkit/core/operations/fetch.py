"""``processkit fetch``: the only operation that reaches a Git source
(PK-INH-003, -004, -036, -037, -039; PK-CLI-052; PK-SEC-005; plan
section 4.12). It writes only the local cache, never a repository
file, and it is the only caller of ``UpstreamFetcher`` and of the
write side of ``UpstreamCache`` (invariants I-25, I-32)."""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Any

from processkit.core.config.project import FILE_NAME, LOCK_NAME
from processkit.core.inheritance import declarations, lockfile, refs, service
from processkit.core.inheritance.digest import (
    HashedStream,
    blob_sha256,
    content_digest,
)
from processkit.core.inheritance.fetchplan import (
    FAILED,
    FETCHED,
    MAX_BLOB_BYTES,
    MAX_COMMIT_BYTES,
    MAX_PATH_BYTES,
    MAX_TREE_ENTRIES,
    PRESENT,
    Need,
    Needs,
)
from processkit.core.inheritance.lockfile import Lock, LockEntry
from processkit.core.kernel.diagnostics import Diagnostic
from processkit.core.kernel.digest import sha256_digest
from processkit.core.kernel.result import OperationResult
from processkit.core.kernel.sources import display
from processkit.core.operations.common import result
from processkit.core.operations.context import Context
from processkit.core.operations.repository import inheritance_env
from processkit.core.ports import (
    MISSING,
    TOO_LARGE,
    UNREACHABLE,
    CommitRecord,
    FetchFailure,
    TreeEntry,
    UpstreamCache,
    UpstreamFetcher,
)
from processkit.core.writes.pipeline import CLIENT, NONE
from processkit.core.writes.plan import build_plan

COMMAND = "fetch"
CACHE = "cache-directory"
INTERRUPTED = "interrupted"
CACHE_FIX = (
    "Make .processkit and the directories below it real directories "
    "inside the repository (remove the link), then run processkit fetch."
)


def _by_name(entry: LockEntry) -> str:
    return entry.name


@dataclass(frozen=True)
class FetchRequest:
    dry_run: str = NONE
    yes: bool = False


class _Interrupted(Exception):
    def __init__(self, signal: int) -> None:
        super().__init__(signal)
        self.signal = signal


class _Fetch:
    def __init__(
        self,
        ctx: Context,
        request: FetchRequest,
        fetcher: UpstreamFetcher,
        cache: UpstreamCache,
    ) -> None:
        self.ctx = ctx
        self.env = inheritance_env(ctx)
        self.fetcher = fetcher
        self.cache = cache
        self.live = request.dry_run != CLIENT
        self.writes = request.dry_run == NONE
        self.needs = Needs()
        self.found: list[Diagnostic] = []
        self.unusable: FetchFailure | None = None
        # Commits that could not be read at their source.
        self.unread: set[tuple[str, str]] = set()
        self.reported: set[tuple[str, str]] = set()

    # -- diagnostics -------------------------------------------------
    def report(
        self, code: str, upstream: str, evidence: dict[str, Any], **facts: Any
    ) -> None:
        self.found.append(
            self.ctx.catalog.make(
                code,
                evidence={"upstream": upstream, **evidence},
                upstream=upstream,
                **facts,
            )
        )

    def failed(self, upstream: str, failure: FetchFailure, **facts: Any):
        """One diagnostic for one failure; never output of Git. A Git
        process that was stopped for a signal ends the run as
        interrupted (PK-CLI-029; verification round 2, V2-02)."""
        if failure.kind == MISSING:
            what = "ref" if "ref" in facts else "commit"
            evidence = {what: facts[what]} if what in facts else {}
            self.report(
                "inheritance.upstream-missing", upstream, evidence, what=what
            )
        elif failure.kind == TOO_LARGE:
            self.found.append(
                self.ctx.catalog.make(
                    "security.limit-exceeded",
                    evidence={"upstream": upstream, "limit": failure.reason},
                    limit=failure.reason,
                    maximum="its release constant",
                )
            )
        else:
            reason = failure.reason or "unreachable"
            self.report(
                "inheritance.upstream-unreachable",
                upstream,
                {"reason": reason},
                reason=reason,
            )
            if reason == CACHE:
                # The source was never contacted: the fix is about
                # the local cache directory, not the network.
                self.found[-1] = replace(self.found[-1], fix=CACHE_FIX)
            if reason == INTERRUPTED:
                self.check_interrupt()

    def check_interrupt(self) -> None:
        signal = self.ctx.interrupt.requested()
        if signal is not None:
            raise _Interrupted(signal)

    # -- steps -------------------------------------------------------
    def resolve(self, decl: declarations.UpstreamDecl) -> str | None:
        """The commit of a declared ref at its source (PK-INH-035)."""
        if refs.classify(decl.ref) == refs.COMMIT:
            return decl.ref
        names = refs.wanted(decl.ref)
        missing = FetchFailure(MISSING, "ref")
        if not names:
            # Not a reference name: missing, and no process is started.
            self.failed(decl.name, missing, ref=decl.ref)
            return None
        if self.unusable is not None:
            self.failed(decl.name, self.unusable)
            return None
        shown = display(decl.source)
        self.ctx.confirmer.note([f"fetch: listing refs of {shown}"])
        try:
            listed = self.fetcher.list_refs(decl.source, names)
        except FetchFailure as failure:
            self.failed(decl.name, failure, ref=decl.ref)
            return None
        commit = refs.resolve(decl.ref, listed)
        if commit is None:
            self.failed(decl.name, missing, ref=decl.ref)
        return commit

    def stored(self, need: Need) -> CommitRecord | None:
        """A cached commit whose manifest and blobs still verify
        (baseline N-07); a damaged one is removed."""
        record = self.cache.record(need.source, need.commit)
        if record is None:
            return None
        fine = content_digest(record.entries) == record.digest
        if fine and self.writes:
            for entry in record.entries:
                if not entry.stored:
                    continue
                try:
                    data = self.cache.blob(entry.sha256, MAX_BLOB_BYTES)
                except OSError:
                    fine = False
                    break
                if blob_sha256(data) != entry.sha256:
                    fine = False
                    break
        if not fine:
            if self.writes and self.unusable is None:
                self.drop(need)
            return None
        return record

    def export(self, need: Need):
        """Copy a commit out of Git into a staged cache entry and
        compute its content digest; raises ``FetchFailure``."""
        cache = self.cache
        self.check_interrupt()
        staged = cache.stage(need.source, need.commit)
        entries: list[TreeEntry] = []
        blobs: dict[int, str] = {}
        total = 0
        try:
            with self.fetcher.export(need.source, need.commit) as exported:
                for path, kind, size, chunks in exported:
                    if len(entries) >= MAX_TREE_ENTRIES:
                        raise FetchFailure(TOO_LARGE, "upstream-tree-entries")
                    if len(path) > MAX_PATH_BYTES:
                        raise FetchFailure(TOO_LARGE, "upstream-path-bytes")
                    stream = HashedStream(chunks)
                    keep = size <= MAX_BLOB_BYTES
                    if keep:
                        # No cache file is started after a signal,
                        # also when Git ended without seeing it.
                        self.check_interrupt()
                        number = staged.add(stream)
                    else:
                        stream.drain()
                    total += stream.size
                    if total > MAX_COMMIT_BYTES:
                        raise FetchFailure(TOO_LARGE, "upstream-commit-bytes")
                    if keep:
                        blobs[number] = stream.sha256
                    entries.append(
                        TreeEntry(path, kind, stream.sha256, stream.size, keep)
                    )
        except BaseException:
            staged.discard()
            raise
        fmt = "sha256" if len(need.commit) == 64 else "sha1"
        record = CommitRecord(
            need.commit, fmt, content_digest(entries), tuple(entries)
        )
        return record, staged, blobs

    def obtain(self, need: Need) -> CommitRecord | None:
        """Make one needed commit available; set ``need.result`` and
        ``need.actual``. Digests are judged in ``finish``, when every
        entry that needs the commit is known."""
        self.check_interrupt()
        first = sorted(need.names)[0]
        record = self.stored(need)
        if record is not None:
            need.actual = record.digest
            need.result = PRESENT
            return record
        if not self.writes:
            return None  # a dry run lists only what is in the cache
        need.result = FAILED
        if self.unusable is not None:
            self.unread.add((need.source, need.commit))
            self.failed(first, self.unusable)
            return None
        self.ctx.confirmer.note([f"fetch: reading {display(need.source)}"])
        try:
            record, staged, blobs = self.export(need)
        except FetchFailure as failure:
            self.unread.add((need.source, need.commit))
            self.failed(first, failure, commit=need.commit)
            return None
        except OSError:
            self.unread.add((need.source, need.commit))
            self.failed(first, FetchFailure(UNREACHABLE, CACHE))
            return None
        need.actual = record.digest
        if not need.keeps(record.digest):
            staged.discard()  # PK-INH-037: the commit is not kept
            return None
        try:
            self.check_interrupt()
        except _Interrupted:
            staged.discard()
            raise
        try:
            staged.seal(record, blobs)
        except OSError:
            need.actual = None
            self.failed(first, FetchFailure(UNREACHABLE, CACHE))
            return None
        need.result = FETCHED
        return record

    def finish(self) -> None:
        """Compare every named digest with the computed one. The
        digest of the serving lock is never replaced by one that an
        upstream's own lock names (PK-INH-004, PK-INH-037): an entry
        of the serving lock that names another digest fails the commit
        for that entry; a commit that matches no named digest is not
        kept (baseline N-08)."""
        for need in self.needs.all():
            if need.actual is None:
                continue
            for name in need.mismatched(need.actual):
                self.report(
                    "inheritance.digest-mismatch",
                    name,
                    {"expected": need.named()[name], "actual": need.actual},
                )
            kept = need.keeps(need.actual)
            if not kept and self.writes and need.result != FAILED:
                self.drop(need)
            if not kept or need.fails(need.actual):
                need.result = FAILED if self.writes else None

    def drop(self, need: Need) -> None:
        self.check_interrupt()
        try:
            self.cache.drop(need.source, need.commit)
        except OSError:
            pass

    def expand(
        self, name: str, need: Need, serving: Lock, expected=None
    ) -> None:
        """Follow the declarations of a stored commit: add the commits
        that its own lock names for the upstreams it declares, and the
        entries of the serving lock for those declarations, then do the
        same for each of them (PK-INH-036, PK-INH-041).

        Only declared upstreams are followed (PK-INH-046): a lock
        entry that no repository on its path declares is never
        fetched and its source is never contacted. ``expected`` are
        the entries that the lock one level up names below this
        entry; when they differ from this commit's own lock, that
        lock is outdated."""
        record = (
            self.obtain(need)
            if need.result is None
            else self.cache.record(need.source, need.commit)
        )
        if record is None or need.result == FAILED:
            return
        project, lock, problem, code = service.inspect(
            self.env, self.cache, record
        )
        top = name.split("/")[0]
        own = lock.entries if lock is not None else ()
        if expected is not None and (
            problem is not None
            or sorted(expected, key=_by_name) != sorted(own, key=_by_name)
        ):
            self.invalid(top, "outdated")
            lock = None
        elif problem is not None:
            self.invalid(name, problem, code)
        declared = service.declared_map(project)
        children: dict[str, list[tuple[LockEntry, bool]]] = {}
        for entry in lock.direct() if lock is not None else ():
            children.setdefault(entry.name, []).append((entry, False))
        for entry in serving.below(name):
            if "/" in entry.name:
                continue
            if declared.get(entry.name) == (entry.source, entry.ref):
                children.setdefault(entry.name, []).append((entry, True))
        for short in sorted(children):
            child = f"{name}/{short}"
            for entry, locked in children[short]:
                found = self.needs.add(
                    entry.source,
                    entry.commit,
                    child,
                    entry.digest if locked else None,
                    None if locked else entry.digest,
                )
                if found is None:
                    self.invalid(top, lockfile.SCHEMA_REASON)
                    continue
                below = None if locked or lock is None else lock.below(short)
                self.expand(child, found, serving, below)

    def invalid(self, name: str, reason: str, code: str | None = None):
        key = (name, reason)
        if key in self.reported:
            return
        self.reported.add(key)
        evidence = {"reason": reason}
        if code:
            evidence["code"] = code
        self.report(
            "inheritance.upstream-lock-invalid", name, evidence, reason=reason
        )

    def run(self) -> dict[str, Any]:
        ctx = self.ctx
        env = self.env
        assert ctx.root is not None
        declared = declarations.upstreams(ctx.project)
        read = service.read_lock(env, ctx.fs, ctx.root, ctx.project)
        if read.state == lockfile.BROKEN:
            # Reported; the declared upstreams are still fetched.
            self.found += read.diagnostics
        serving = read.lock or Lock()
        if self.writes:
            self.check_interrupt()
            try:
                self.cache.clean()
            except OSError:
                # A cache directory that is a link or cannot be used
                # is an environment failure of every upstream (F-06).
                self.unusable = FetchFailure(UNREACHABLE, CACHE)
        if self.live and declared and self.unusable is None:
            try:
                self.fetcher.probe()
            except FetchFailure as failure:
                self.unusable = failure
        rows = []
        resolved: dict[str, str] = {}
        first: list[tuple[str, Need]] = []
        for decl in declared:
            self.check_interrupt()
            commit = self.resolve(decl) if self.live else None
            rows.append(
                {
                    "upstream": decl.name,
                    "source": display(decl.source),
                    "ref": decl.ref,
                    "commit": commit,
                }
            )
            if commit is not None:
                resolved[decl.name] = commit
                need = self.needs.add(decl.source, commit, decl.name)
                first.append((decl.name, need))
        for entry in serving.direct():
            need = self.needs.add(
                entry.source, entry.commit, entry.name, entry.digest
            )
            first.append((entry.name, need))
        for name, need in sorted(first, key=lambda pair: pair[0]):
            self.expand(name, need, serving)
        # PK-INH-036: every commit that the serving lock names is
        # stored, each verified against the serving lock's digest for
        # its entry, also below an entry that failed. Storing is not
        # following: such a commit is not expanded, and reads use it
        # only where the repository on its path declares it.
        for entry in serving.entries:
            self.needs.add(entry.source, entry.commit, entry.name, entry.digest)
        for need in self.needs.pending():
            self.obtain(need)
        self.finish()
        if self.writes and self.unusable is None:
            for decl in declared:
                commit = resolved.get(decl.name)
                if commit and self.cache.record(decl.source, commit):
                    # A resolution is stored only with its commit (N-06).
                    self.check_interrupt()
                    try:
                        self.cache.put_resolution(decl.source, decl.ref, commit)
                    except OSError:
                        self.failed(decl.name, FetchFailure(UNREACHABLE, CACHE))
        for row, decl in zip(rows, declared, strict=True):
            # A commit-ID ref resolves only when the source has that
            # commit (PK-INH-035, PK-INH-036): null when it could not
            # be read there (integration loop 1, IL4-02).
            by_id = row["ref"] == row["commit"]
            if by_id and (decl.source, row["commit"]) in self.unread:
                row["commit"] = None
        only = None if self.writes else (PRESENT,)
        return {"refs": rows, "commits": self.needs.rows(only)}


def run(
    ctx: Context,
    request: FetchRequest,
    fetcher: UpstreamFetcher,
    cache: UpstreamCache,
) -> OperationResult:
    """Fetch the declared and locked upstreams into the local cache."""
    assert ctx.root is not None
    work = _Fetch(ctx, request, fetcher, cache)
    lock_now = None
    lock_path = f"{ctx.root}/{LOCK_NAME}"
    if ctx.fs.lstat(lock_path) is not None:
        try:
            lock_now = sha256_digest(
                ctx.fs.read_bytes(
                    lock_path, ctx.settings.limits.file_bytes, root=ctx.root
                )
            )
        except OSError:
            lock_now = None
    plan = build_plan(
        ctx.fs,
        operation=COMMAND,
        root=ctx.root,
        release=ctx.release,
        contents={},
        inputs={
            FILE_NAME: sha256_digest(ctx.project_bytes or b""),
            LOCK_NAME: lock_now,
        },
    )
    signal = None
    data = None
    try:
        data = work.run()
    except _Interrupted as stopped:
        signal = stopped.signal
        work.found.append(ctx.catalog.make("cli.interrupted", signal=signal))
    made = result(ctx, COMMAND, data=data, diagnostics=work.found, plan=plan)
    return replace(made, signal=signal) if signal is not None else made
