"""``processkit migrate`` (v0-migration@v1 ``migrate_steps``; PK1-P7
plan 4.12). The only module that imports ``core.migration``.

Analysis and planning hold a read-only file system (invariant I-60);
files are created, replaced, and deleted only by the write pipeline."""

from __future__ import annotations

import json
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, replace
from typing import Any

from processkit.core import paths
from processkit.core.config.project import FILE_NAME, LOCK_NAME
from processkit.core.kernel.diagnostics import Diagnostic
from processkit.core.kernel.digest import sha256_digest
from processkit.core.kernel.result import OperationResult
from processkit.core.migration import contentapi, mapping, planner, report
from processkit.core.migration import release as v0release
from processkit.core.migration.model import (
    MAPPING_OF,
    MODE_CONTENT_API,
    MODE_V0,
    SKILL,
    Analysis,
    Converted,
)
from processkit.core.migration.planner import Candidate
from processkit.core.migration.recognize import BAD, Bad, recognize
from processkit.core.migration.targets import Placer
from processkit.core.migration.transforms import Env
from processkit.core.ontology.kinds import MARKDOWN
from processkit.core.ontology.references import is_name
from processkit.core.operations.common import result
from processkit.core.operations.context import Context
from processkit.core.operations.planned import validate_overlay, write
from processkit.core.operations.repository import make_loader
from processkit.core.ports import (
    DIRECTORY,
    FILE,
    LINK,
    GitError,
    UnmergedIndex,
)
from processkit.core.serving.snapshot import ReadOnlyFileSystem
from processkit.core.text.frontmatter import join_json
from processkit.core.text.jsonio import dumps
from processkit.core.writes.pipeline import CLIENT, NONE, present_only
from processkit.core.writes.plan import Plan, build_plan, current_digest

COMMAND = "migrate"
V0 = "v0"
CLEANUP = "context"
PROTECTED = ("context/templates",)
BASE = "https://schemas.projectious.work/processkit/v1/"
SUPPLEMENT = BASE + "v0-migration/v0-supplement.schema.json"
METADATA = BASE + "resource-metadata.schema.json"
NOTHING = "migration.nothing-to-migrate"


@dataclass(frozen=True)
class MigrateRequest:
    from_version: str | None = None
    dry_run: str = NONE
    yes: bool = False


def run(
    ctx: Context,
    request: MigrateRequest,
    versions: Sequence[str] | None = None,
    rewriters: Mapping[str, contentapi.Rewriter] | None = None,
) -> OperationResult:
    """``versions`` and ``rewriters`` are the content API versions and
    their rewriters; the release has one version and no rewriter."""
    assert ctx.root is not None
    reading = replace(ctx, fs=ReadOnlyFileSystem(ctx.fs))
    if request.from_version is None:
        return _content_api(ctx, reading, request, versions, rewriters or {})
    return _from_v0(ctx, reading, request)


# -- reading v0 files without following a link ------------------------


def _reader(
    ctx: Context, digests: dict[str, str]
) -> Callable[[str], bytes | Bad | None]:
    """Bytes of a tracked file; None when it is absent; ``BAD`` when a
    path component is a link or the file is not regular. Every file is
    read once; ``digests`` receives the digest of the bytes read, which
    the plan binds (the analysis and the plan see the same bytes)."""
    root = ctx.root
    assert root is not None
    limit = ctx.settings.limits.file_bytes
    cache: dict[str, bytes | Bad | None] = {}

    def read(path: str) -> bytes | Bad | None:
        if path not in cache:
            cache[path] = once(path)
            if isinstance(cache[path], bytes):
                digests[path] = sha256_digest(cache[path])
        return cache[path]

    def once(path: str) -> bytes | Bad | None:
        current = root
        parts = path.split("/")
        for index, part in enumerate(parts):
            current = paths.join(current, part)
            found = ctx.fs.lstat(current)
            if found is None:
                return None
            wanted = FILE if index == len(parts) - 1 else DIRECTORY
            if found.kind != wanted:
                return BAD
        try:
            return ctx.fs.read_regular(current, limit, root=root)
        except OSError:
            return BAD

    return read


def _empty(mode: str, release: str | None = None) -> dict[str, Any]:
    return report.data(Analysis(mode, release))


# -- migrate --from v0 --------------------------------------------------


def _from_v0(
    ctx: Context, reading: Context, request: MigrateRequest
) -> OperationResult:
    root = ctx.root
    assert root is not None
    catalog = ctx.catalog
    conflict: Diagnostic | None = None
    try:
        tracked = reading.git.tracked(root, "context/")
    except UnmergedIndex as error:
        # An unfinished merge: the conflicted file is not committed. A
        # client dry run reports that as a warning and goes on with the
        # listing (cli@v1 PK-CLI-036, PK-CLI-052); every other run
        # stops here.
        client = request.dry_run == CLIENT and error.entries is not None
        conflict = catalog.make(
            "storage.target-not-committed",
            file=error.path,
            path=error.path,
            severity="warning" if client else None,
            variant="unmerged",
        )
        if not client:
            return result(
                ctx, COMMAND, data=_empty(MODE_V0), diagnostics=[conflict]
            )
        tracked = error.entries or ()
    except GitError:
        made = catalog.make("storage.not-a-working-copy", root=root)
        return result(ctx, COMMAND, data=_empty(MODE_V0), diagnostics=[made])
    digests: dict[str, str] = {}
    read = _reader(reading, digests)
    listed = {entry.path: entry for entry in tracked}

    # Step 2: the provenance marker, read only when Git tracks it.
    marker_bytes = None
    entry = listed.get(v0release.MARKER)
    if entry is not None and entry.regular:
        found = read(v0release.MARKER)
        if isinstance(found, Bad):
            # The marker is tracked as a file and is none on disk.
            at = reading.fs.lstat(paths.join(root, v0release.MARKER))
            linked = at is None or at.kind in (LINK, FILE)
            made = catalog.make(
                "storage.symlink-escape" if linked else "storage.special-file",
                file=v0release.MARKER,
                path=v0release.MARKER,
                reason="the provenance marker is not read through a link",
                variant=None if linked else "tracked-file",
            )
            return result(
                ctx, COMMAND, data=_empty(MODE_V0), diagnostics=[made]
            )
        marker_bytes = found
    marker = v0release.check(marker_bytes, ctx.settings.limits.file_bytes)
    if marker.code is not None:
        made = catalog.make(
            marker.code,
            file=v0release.MARKER,
            release=marker.shown,
            format="TOML",
            limit="limits.file-bytes",
            maximum=ctx.settings.limits.file_bytes,
        )
        return result(
            ctx,
            COMMAND,
            data=_empty(MODE_V0, marker.release),
            diagnostics=[made],
        )

    # Steps 3 and 4: recognize, map, place, find conflicts.
    known = recognize(
        tracked,
        read,
        lambda directory: (
            reading.fs.lstat(paths.join(root, f"{directory}/skill.json"))
            is not None
        ),
        ctx.settings.limits,
        catalog,
    )
    ctx.log(
        "debug",
        "migration.format-detected",
        "v0 format of the recognized sources",
        fields={"format": v0release.detect(known.sources)},
        operation=COMMAND,
    )
    candidates = _convert(reading, known)
    planner.conflicts(
        candidates,
        listed,
        lambda path: reading.fs.lstat(paths.join(root, path)) is not None,
        catalog,
        lambda target: _obstructed(reading, target),
    )

    # Validation of the unblocked items as validate will see them.
    contents, deletes = planner.plan_content(candidates)
    snapshot, blocking = validate_overlay(reading, contents, deletes)
    found: list[Diagnostic] = list(known.diagnostics)
    if snapshot is None:
        found += blocking
    v1_files: set[str] = set()
    read_inputs: dict[str, str | None] = {}
    if snapshot is not None:
        versions = ctx.services.release["contentApiVersions"]
        for item in snapshot.items:
            if item.upstream is not None:
                continue
            for path in item.file_digests:
                if path not in contents:
                    read_inputs[path] = current_digest(reading.fs, root, path)
            doc = item.doc or {}
            v0_id = isinstance(item.metadata.get("id"), str)
            if doc.get("apiVersion") in versions and not v0_id:
                v1_files |= item.local_paths()
        for candidate in candidates:
            if candidate.blocked:
                continue
            mine = set(candidate.contents)
            errors = [
                made
                for item in snapshot.items
                if item.local_paths() & mine
                for made in item.diagnostics
            ]
            candidate.actions += planner.invalid_actions(
                candidate, errors, catalog
            )
        contents, deletes = planner.plan_content(candidates)
    else:
        contents, deletes = {}, []
    for candidate in candidates:
        found += candidate.actions
    # A tracked file that is gone from the working tree (an applied,
    # uncommitted migration) is not left anywhere.
    present = [
        path
        for path in listed
        if reading.fs.lstat(paths.join(root, path)) is not None
    ]
    found += planner.leftovers(
        present,
        Placer(ctx.services.kinds, ctx.project.content_directory).locations(),
        [*contents, *deletes],
        known.claimed,
        v1_files,
        catalog,
    )
    analysis = Analysis(
        MODE_V0,
        marker.release,
        tuple(_converted(candidate) for candidate in candidates),
        tuple(sorted(known.untouched.items())),
    )
    data = report.data(analysis)
    blocked = any(made.is_error for made in found)

    # Step 5: the plan; nothing to convert ends here.
    inputs: dict[str, str | None] = dict(read_inputs)
    inputs[FILE_NAME] = sha256_digest(ctx.project_bytes or b"")
    inputs[LOCK_NAME] = current_digest(reading.fs, root, LOCK_NAME)
    inputs[v0release.MARKER] = current_digest(
        reading.fs, root, v0release.MARKER
    )
    # Every source is bound with the digest of the bytes the analysis
    # read, so a source that changed since then makes the plan stale.
    known = {
        path: digests[path]
        for candidate in candidates
        for path in candidate.sources
        if path in digests
    }
    plan = build_plan(
        reading.fs,
        operation=COMMAND,
        root=root,
        release=ctx.release,
        contents=contents,
        inputs=inputs,
        always_confirm=True,
        deletes=deletes,
        cleanup=CLEANUP,
        protected=PROTECTED,
        known=known,
    )
    dry = request.dry_run != NONE
    if not candidates and not blocked:
        found.append(catalog.make(NOTHING))
        return result(ctx, COMMAND, data=data, diagnostics=found, plan=plan)
    ctx.confirmer.note(_summary(data), dry)
    if request.dry_run == CLIENT:
        # Step 6: the committed-target check at severity warning.
        written = write(ctx, plan, CLIENT, request.yes)
        if conflict is not None:
            # One diagnostic per file: the check of the pipeline finds
            # a conflicted file again when the plan deletes it.
            written.diagnostics = [
                made
                for made in written.diagnostics
                if (made.code, made.file) != (conflict.code, conflict.file)
            ]
            found.append(conflict)
        return _result(ctx, data, found, plan, written)
    if blocked:
        # Step 7: an open manual action; nothing is checked or written.
        present_only(plan, ctx.confirmer, dry)
        return _result(ctx, data, found, plan, None)
    written = write(ctx, plan, request.dry_run, request.yes)
    return _result(ctx, data, found, plan, written)


def _obstructed(ctx: Context, target: str) -> bool:
    """Whether the real run could not create ``target``: an entry on
    its parent path is no directory, or a directory on it (the skill
    directory included) is a nested repository."""
    root = ctx.root
    assert root is not None
    current = root
    for part in target.split("/")[:-1]:
        current = paths.join(current, part)
        found = ctx.fs.lstat(current)
        if found is None:
            return False
        if found.kind != DIRECTORY:
            return True
        if ctx.fs.lstat(current + "/.git") is not None:
            return True
    return False


def _result(ctx, data, found, plan: Plan, written) -> OperationResult:
    return result(
        ctx, COMMAND, data=data, diagnostics=found, plan=plan, written=written
    )


def _convert(ctx: Context, known) -> list[Candidate]:
    """Map every recognized source and place its target files."""
    services = ctx.services
    table = json.loads(services.data.read("v0-mapping.json"))
    placer = Placer(services.kinds, ctx.project.content_directory)
    supplement = services.schemas.validator(SUPPLEMENT)
    limits = mapping.AnnotationLimits.from_schema(
        services.schemas.schema(METADATA)
    )
    metadata = services.schemas.validator(METADATA)

    def labels_valid(value: Any) -> bool:
        return metadata.is_valid({"name": "x", "labels": value})

    def convert(source, env: Env) -> mapping.Draft:
        rules = dict(table["mappings"][MAPPING_OF[source.kind]])
        rules["annotationPrefix"] = table["annotationPrefix"]
        return mapping.convert(
            source,
            rules,
            env,
            supplement.is_valid,
            ctx.catalog,
            placer.skill_file,
            limits,
        )

    # The v1 names of the decision records, for ``supersedes``.
    names: dict[str, str] = {}
    for source in known.sources:
        if MAPPING_OF[source.kind] == "DecisionRecord":
            name = convert(source, Env({}, labels_valid)).name
            if is_name(name):
                names[source.id] = name
    env = Env(names, labels_valid)
    out = []
    for source in known.sources:
        draft = convert(source, env)
        candidate = Candidate(draft)
        candidate.actions += known.actions.get(source.path, [])
        candidate.actions += draft.actions
        files = source.files if source.kind == SKILL else ()
        placed = placer.contents(
            draft.target_kind, draft.name, draft.document, draft.body, files
        )
        if placed is None:
            candidate.actions.append(planner.unnamed(candidate, ctx.catalog))
        else:
            candidate.contents = placed
        out.append(candidate)
    return out


def _converted(candidate: Candidate) -> Converted:
    draft = candidate.draft
    name = draft.name if isinstance(draft.name, str) else None
    return Converted(
        draft.source,
        draft.target_kind,
        name,
        dict(candidate.contents),
        tuple(draft.entries),
        tuple(candidate.actions),
    )


def _summary(data: Mapping[str, Any]) -> list[str]:
    """Review lines shown with the plan, before any prompt: one line
    per source, then the untouched counts."""
    release = data["source"]["v0Release"]
    lines = [
        "Migration from v0"
        + (f" (release {release}):" if release else " (no provenance marker):")
    ]
    for item in data["items"]:
        source = f"{item['sourceKind']} {item['sourceId']}"
        if item["status"] == "blocked":
            lines.append(f"  blocked {source} (manual action required)")
        else:
            target = f"{item['targetKind']}/{item['targetName']}"
            lines.append(f"  convert {source} -> {target}")
    counts = ", ".join(
        f"{entry['kind']} {entry['count']}" for entry in data["untouched"]
    )
    lines.append(f"Untouched v0 items: {counts or 'none'}")
    return lines


# -- migrate without --from --------------------------------------------


def _content_api(
    ctx: Context,
    reading: Context,
    request: MigrateRequest,
    versions: Sequence[str] | None,
    rewriters: Mapping[str, contentapi.Rewriter],
) -> OperationResult:
    """Rewrite items of an older supported content API version. Only
    each item's ``apiVersion`` is judged; validation reports nothing
    here (reading N-16)."""
    root = ctx.root
    assert root is not None
    versions = versions or ctx.services.release["contentApiVersions"]
    items = {
        item.path: item
        for item in make_loader(reading).load(ctx.project.document_sources)
        if item.doc is not None and item.source is None
    }
    documents = {path: item.doc for path, item in items.items()}
    changed = contentapi.plan(documents, versions, rewriters)
    contents: dict[str, bytes] = {}
    for path, document in changed.items():
        item = items[path]
        info = ctx.services.kinds.get(item.location_kind or "")
        if info is not None and info.format == MARKDOWN:
            text = join_json(document, item.body or "")
        else:
            text = dumps(document)
        contents[path] = text.encode("utf-8")
    data = _empty(MODE_CONTENT_API)
    plan = build_plan(
        reading.fs,
        operation=COMMAND,
        root=root,
        release=ctx.release,
        contents=contents,
        inputs={FILE_NAME: sha256_digest(ctx.project_bytes or b"")},
        always_confirm=True,
    )
    if not plan.changes:
        made = ctx.catalog.make(NOTHING)
        return result(ctx, COMMAND, data=data, diagnostics=[made], plan=plan)
    written = write(ctx, plan, request.dry_run, request.yes)
    return _result(ctx, data, [], plan, written)
