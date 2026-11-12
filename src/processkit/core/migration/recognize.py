"""Recognition of v0 sources among the tracked files (PK-MIG-002,
-008, -010, -011; PK1-P7 plan 4.5 with readings E-01, E-02, E-05,
N-10, N-13, N-20, N-24, N-28 and review findings 6 and 7)."""

from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import dataclass, field

from processkit.core import paths
from processkit.core.kernel.diagnostics import Diagnostic, DiagnosticCatalog
from processkit.core.kernel.limits import Limits
from processkit.core.migration import v0reader
from processkit.core.migration.model import (
    ARTIFACT,
    DECISION,
    PROCESS,
    SKILL,
    Unreadable,
    V0File,
    V0Source,
)
from processkit.core.migration.release import ALLOWED_API
from processkit.core.ports import TrackedFile

ROOT = "context/"
TEMPLATES = "context/templates/"
SKILLS = "context/skills/"
SKILL_MD = "SKILL.md"
# v0 type -> directory (``v0_sources.converted``).
DIRECTORIES = {
    DECISION: "context/decisions/",
    PROCESS: "context/processes/",
    ARTIFACT: "context/artifacts/",
}
SOURCE_DIRECTORIES = (*DIRECTORIES.values(), SKILLS)


class Bad:
    """A tracked file that is no regular file on disk, or that cannot
    be opened without following a link (review finding 7)."""


BAD = Bad()
Read = Callable[[str], "bytes | Bad | None"]


@dataclass
class Recognition:
    """``actions`` maps the path of a source to its manual actions;
    ``diagnostics`` are those without a recognized source; ``claimed``
    holds every path that belongs to a source, an unreadable source,
    or a v1 Skill directory."""

    sources: list[V0Source] = field(default_factory=list)
    actions: dict[str, list[Diagnostic]] = field(default_factory=dict)
    diagnostics: list[Diagnostic] = field(default_factory=list)
    untouched: dict[str, int] = field(default_factory=dict)
    claimed: set[str] = field(default_factory=set)


def _string(value: object) -> bool:
    return isinstance(value, str) and value != ""


def _matches(kind: str, front: dict) -> bool:
    """The front-matter rule of one converted type."""
    metadata = front.get("metadata")
    if not isinstance(metadata, dict) or not _string(metadata.get("id")):
        return False
    if front.get("kind") != kind:
        return False
    if kind == ARTIFACT:
        spec = front.get("spec")
        return (
            isinstance(spec, dict) and spec.get("kind") == "process-definition"
        )
    return True


def recognize(
    tracked: Iterable[TrackedFile],
    read: Read,
    is_v1_skill: Callable[[str], bool],
    limits: Limits,
    catalog: DiagnosticCatalog,
) -> Recognition:
    """Classify every tracked file below ``context/``."""
    found = Recognition()
    entries = [
        entry
        for entry in tracked
        if entry.path.startswith(ROOT) and not entry.path.startswith(TEMPLATES)
    ]
    claimed_dirs: list[str] = []

    def inside(path: str) -> bool:
        return any(path.startswith(d + "/") for d in claimed_dirs)

    def unreadable(path: str, code: str, evidence: dict) -> None:
        source = path.startswith(SOURCE_DIRECTORIES)
        found.diagnostics.append(
            catalog.make(
                "migration.unreadable-source"
                if source
                else "migration.unreadable-file",
                file=path,
                evidence=evidence or None,
                path=path,
                reason=v0reader.reason(code),
            )
        )
        if source:
            found.claimed.add(path)

    def unsupported(path: str, pointer: str | None, why: str) -> Diagnostic:
        return catalog.make(
            "migration.unsupported-source",
            file=path,
            pointer=pointer,
            path=path,
            reason=why,
        )

    def load(path: str) -> V0File | Unreadable | None:
        data = read(path)
        if data is None:
            return None
        if isinstance(data, Bad):
            return Unreadable(path, "storage.special-file", {})
        return v0reader.read(path, data, limits)

    # Skills first, in path order (E-02 b, N-24).
    for entry in entries:
        path = entry.path
        if not path.startswith(SKILLS) or not path.endswith("/" + SKILL_MD):
            continue
        if not entry.regular or not paths.is_utf8(path) or inside(path):
            continue
        directory = paths.parent(path)
        members = [
            other for other in entries if other.path.startswith(directory + "/")
        ]
        if is_v1_skill(directory):
            # E-01: a directory with skill.json is a v1 Skill.
            claimed_dirs.append(directory)
            found.claimed.update(other.path for other in members)
            continue
        loaded = load(path)
        if isinstance(loaded, Unreadable):
            claimed_dirs.append(directory)
            found.claimed.update(other.path for other in members)
            unreadable(path, loaded.code, dict(loaded.evidence))
            continue
        if loaded is None:
            continue
        metadata = loaded.front.get("metadata")
        block = (
            metadata.get("processkit") if isinstance(metadata, dict) else None
        )
        if not isinstance(block, dict) or not _string(block.get("id")):
            continue
        claimed_dirs.append(directory)
        found.claimed.update(other.path for other in members)
        actions: list[Diagnostic] = []
        files: list[tuple[str, bytes]] = []
        for other in members:
            if other.path == path:
                continue
            relative = other.path[len(directory) + 1 :]
            data = None
            if other.regular and paths.is_utf8(other.path):
                data = read(other.path)
                if data is None:
                    continue
            if data is None or isinstance(data, Bad):
                actions.append(
                    unsupported(
                        path,
                        None,
                        "the skill directory holds a link, a special "
                        "file, or a name that is not UTF-8",
                    )
                )
            elif len(data) > limits.file_bytes:
                actions.append(
                    catalog.make(
                        "migration.converted-item-invalid",
                        file=path,
                        constraint="security.limit-exceeded",
                        path=path,
                        reason="a file of the skill exceeds limits.file-bytes",
                    )
                )
            else:
                files.append((relative, data))
        if block.get("apiVersion") not in ALLOWED_API:
            actions.append(
                unsupported(
                    path,
                    "/metadata/processkit/apiVersion",
                    "the apiVersion is not processkit.projectious.work/v1 "
                    "or v2",
                )
            )
        raw = read(path)
        files.append((SKILL_MD, raw if isinstance(raw, bytes) else b""))
        found.sources.append(
            V0Source(
                SKILL,
                block["id"],
                path,
                loaded.front,
                loaded.body,
                directory,
                tuple(sorted(files)),
                loaded.inexact,
            )
        )
        if actions:
            found.actions[path] = actions

    # Every other file (E-02 a and c).
    for entry in entries:
        path = entry.path
        if path in found.claimed or inside(path):
            continue
        if not entry.regular or not paths.is_utf8(path):
            continue
        loaded = load(path)
        if loaded is None:
            continue
        if isinstance(loaded, Unreadable):
            unreadable(path, loaded.code, dict(loaded.evidence))
            continue
        front = loaded.front
        kind = next(
            (
                kind
                for kind, directory in DIRECTORIES.items()
                if path.startswith(directory)
                and path.endswith(".md")
                and _matches(kind, front)
            ),
            None,
        )
        if kind is not None:
            found.claimed.add(path)
            found.sources.append(
                V0Source(
                    kind,
                    front["metadata"]["id"],
                    path,
                    front,
                    loaded.body,
                    inexact=loaded.inexact,
                )
            )
            if front.get("apiVersion") not in ALLOWED_API:
                found.actions[path] = [
                    unsupported(
                        path,
                        "/apiVersion",
                        "the apiVersion is not "
                        "processkit.projectious.work/v1 or v2",
                    )
                ]
            continue
        metadata = front.get("metadata")
        if (
            isinstance(metadata, dict)
            and _string(metadata.get("id"))
            and _string(front.get("kind"))
        ):
            name = front["kind"]
            found.untouched[name] = found.untouched.get(name, 0) + 1
    found.sources.sort(key=lambda source: source.paths[0])
    return found
