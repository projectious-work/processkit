"""Loads item files from the declared locations only (PK-STORE-002,
-044 to -046, -054; invariants I-07, I-08)."""

from __future__ import annotations

from collections.abc import Callable, Iterable
from typing import Any

from processkit.core import paths
from processkit.core.config.project import DocumentSource
from processkit.core.kernel.diagnostics import Diagnostic, DiagnosticCatalog
from processkit.core.kernel.digest import sha256_digest
from processkit.core.kernel.limits import Limits
from processkit.core.ontology.kinds import (
    DIRECTORY_LAYOUT,
    MARKDOWN,
    KindInfo,
    KindTable,
)
from processkit.core.ontology.references import is_name
from processkit.core.ports import (
    DIRECTORY,
    FILE,
    LINK,
    FileSystem,
    LinkRefused,
    NotRegularFile,
)
from processkit.core.repository.itemset import Item
from processkit.core.text import frontmatter
from processkit.core.text.encoding import TextError, decode_text
from processkit.core.text.headings import heading_index
from processkit.core.text.jsonio import parse_json

SKILL_JSON = "skill.json"
SKILL_MD = "SKILL.md"
_SKIP_DIRS = (".git", ".processkit")


class Loader:
    """Reads one repository through the filesystem port."""

    def __init__(
        self,
        fs: FileSystem,
        root: str,
        content_directory: str,
        limits: Limits,
        catalog: DiagnosticCatalog,
        kinds: KindTable,
        extension_location: str = "extensions",
    ) -> None:
        self.fs = fs
        self.root = root
        self.content = content_directory
        self.limits = limits
        self.catalog = catalog
        self.kinds = kinds
        self.extension_location = extension_location

    # -- paths -------------------------------------------------------
    def absolute(self, relative: str) -> str:
        return paths.join(self.root, relative)

    def location_dirs(self) -> dict[str, KindInfo | None]:
        """Declared location directory -> kind (None: extension base)."""
        out: dict[str, KindInfo | None] = {}
        for info in self.kinds.kinds:
            if info.location and info.extension is None:
                out[f"{self.content}/{info.location}"] = info
        out[f"{self.content}/{self.extension_location}"] = None
        return out

    def is_nested_repository(self, relative: str) -> bool:
        return self.fs.lstat(self.absolute(relative) + "/.git") is not None

    def check_file(
        self, relative: str, document: bool = False
    ) -> Diagnostic | None:
        """Apply the read rules of I-07 to one path; None when readable.

        The root of item paths is the content directory; the root of
        document source matches is the repository root (``paths.roots``).
        """
        boundary = self.root if document else self.absolute(self.content)
        found = self.fs.lstat(self.absolute(relative))
        if found is None:
            return self.catalog.make(
                "cli.io-error", file=relative, path=relative, reason="missing"
            )
        if found.kind == LINK:
            target = self.fs.real_path(self.absolute(relative))
            if not paths.is_inside(target, boundary):
                return self.catalog.make(
                    "storage.symlink-escape",
                    file=relative,
                    path=relative,
                    reason="its target is outside its root",
                )
            found = self.fs.stat(self.absolute(relative))
            if found is not None and found.kind == DIRECTORY:
                return self.catalog.make(
                    "storage.symlink-escape",
                    file=relative,
                    path=relative,
                    reason="a link to a directory is not entered",
                )
            if found is None or found.kind != FILE:
                return self.catalog.make(
                    "storage.special-file", file=relative, path=relative
                )
        elif found.kind != FILE:
            return self.catalog.make(
                "storage.special-file", file=relative, path=relative
            )
        return None

    def read(
        self, relative: str, document: bool = False
    ) -> tuple[bytes | None, Diagnostic | None]:
        """Read one file under the size limit."""
        problem = self.check_file(relative, document)
        if problem:
            return None, problem
        limit = self.limits.file_bytes
        boundary = self.root if document else self.absolute(self.content)
        try:
            # Opened by the walk from the root, so a link that replaced
            # the checked file or one of its directories after the
            # check is not followed out of the boundary (PK-STORE-013;
            # PK1-P8 round 2, V2-01). The refusals are those of the
            # check for the same state.
            data = self.fs.read_bytes(
                self.absolute(relative), limit, root=self.root, within=boundary
            )
        except LinkRefused:
            return None, self.catalog.make(
                "storage.symlink-escape",
                file=relative,
                path=relative,
                reason="its target is outside its root",
            )
        except NotRegularFile:
            return None, self.catalog.make(
                "storage.special-file", file=relative, path=relative
            )
        except OSError as error:
            return None, self.catalog.make(
                "cli.io-error",
                file=relative,
                path=relative,
                reason=type(error).__name__,
            )
        if len(data) > limit:
            return None, self.catalog.make(
                "security.limit-exceeded",
                file=relative,
                evidence={"limit": "limits.file-bytes", "maximum": limit},
                limit="limits.file-bytes",
                maximum=limit,
            )
        return data, None

    def _text_error(self, relative: str, error: TextError) -> Diagnostic:
        return self.catalog.make(
            error.code, file=relative, evidence=error.evidence, **error.facts
        )

    # -- single files ------------------------------------------------
    def parse_document(
        self, text: str, markdown: bool
    ) -> tuple[dict[str, Any] | None, str | None]:
        """Parse an item document; raises ``TextError``."""
        if markdown:
            meta, parts = frontmatter.parse(text, self.limits)
            return (meta if meta is not None else {}), parts.body
        value = parse_json(text, self.limits)
        if not isinstance(value, dict):
            raise TextError(
                "security.malformed-input",
                evidence={"format": "json"},
                format="JSON object",
            )
        return value, None

    def load_file(
        self, relative: str, info: KindInfo | None, kind: str
    ) -> Item:
        """Load one JSON or Markdown item file."""
        data, problem = self.read(relative)
        if data is None:
            return Item(
                relative, sha256_digest(b""), kind, diagnostics=[problem]
            )
        item = Item(relative, sha256_digest(data), kind)
        item.file_digests[relative] = item.digest
        try:
            text = decode_text(data)
            markdown = bool(info and info.format == MARKDOWN)
            item.doc, item.body = self.parse_document(text, markdown)
        except TextError as error:
            item.diagnostics.append(self._text_error(relative, error))
        return item

    def load_skill(self, directory: str, info: KindInfo) -> Item | None:
        """Load a Skill: the directory that holds ``skill.json``."""
        envelope = f"{directory}/{SKILL_JSON}"
        if self.fs.lstat(self.absolute(envelope)) is None:
            return None
        item = self.load_file(envelope, info, info.kind)
        for relative in self._walk_files(directory):
            inner = relative[len(directory) + 1 :]
            if inner == SKILL_JSON:
                continue
            if not paths.is_utf8(relative):
                shown = paths.printable(relative)
                item.diagnostics.append(
                    self.catalog.make("storage.invalid-encoding", file=shown)
                )
                continue
            data, problem = self.read(relative)
            if data is None:
                item.diagnostics.append(problem)
                continue
            item.files[inner] = data
            item.file_digests[relative] = sha256_digest(data)
        if SKILL_MD in item.files:
            self._check_skill_body(item, f"{directory}/{SKILL_MD}")
        return item

    def _check_skill_body(self, item: Item, relative: str) -> None:
        try:
            text = decode_text(item.files[SKILL_MD])
            meta, parts = frontmatter.parse(text, self.limits)
        except TextError as error:
            item.diagnostics.append(self._text_error(relative, error))
            return
        item.body = parts.body
        declared = (meta or {}).get("name")
        if meta is not None and "name" in meta and declared != item.name:
            item.diagnostics.append(
                self.catalog.make(
                    "storage.location-mismatch",
                    file=relative,
                    pointer="/name",
                    constraint="PK-STORE-054",
                    reason="the SKILL.md front matter name differs from "
                    "metadata.name",
                )
            )
            item.unserved = True

    def _walk_files(self, directory: str) -> list[str]:
        """Every non-directory entry below ``directory``, sorted."""
        out: list[str] = []
        try:
            names = self.fs.list_dir(self.absolute(directory), root=self.root)
        except OSError:
            return out
        for name in names:
            relative = f"{directory}/{name}"
            found = self.fs.lstat(self.absolute(relative))
            if found is None:
                continue
            if found.kind == DIRECTORY:
                if name in _SKIP_DIRS or self.is_nested_repository(relative):
                    continue
                out += self._walk_files(relative)
            else:
                out.append(relative)
        return out

    def load_document(self, relative: str, source: DocumentSource) -> Item:
        """Build a Document from a matched Markdown file."""
        data, problem = self.read(relative, True)
        if data is None:
            return Item(
                relative, sha256_digest(b""), "Document", diagnostics=[problem]
            )
        item = Item(relative, sha256_digest(data), "Document", source=source)
        item.file_digests[relative] = item.digest
        try:
            text = decode_text(data)
            meta, parts = frontmatter.parse(text, self.limits)
        except TextError as error:
            item.diagnostics.append(self._text_error(relative, error))
            return item
        front = meta or {}
        item.front = front
        item.body = parts.body
        stem = relative.rsplit("/", 1)[-1].removesuffix(".md")
        name = front.get("name", stem)
        title = front.get("title")
        if not isinstance(title, str):
            first = next(
                (h for h in heading_index(parts.body) if h.level == 1), None
            )
            title = first.title if first and first.title else name
        spec: dict[str, Any] = {"title": title}
        summary = front.get("summary", source.summary)
        triggers = front.get(
            "triggers", list(source.triggers) if source.triggers else None
        )
        if summary is not None:
            spec["summary"] = summary
        if triggers is not None:
            spec["triggers"] = triggers
        item.doc = {
            "kind": "Document",
            "metadata": {
                "name": name,
                "namespace": source.namespace,
                "labels": dict(source.labels),
            },
            "spec": spec,
        }
        return item

    # -- the whole repository ----------------------------------------
    def load(self, sources: Iterable[DocumentSource]) -> list[Item]:
        """Load every item of the declared locations, sorted by path."""
        candidates: list[tuple[str, Callable[[], Item | None]]] = []
        specials: list[Item] = []
        locations = sorted(self.location_dirs().items())
        linked = self.linked_component(self.content)
        if linked is not None:
            specials.append(self._link_item(linked, None))
            locations = []
        for directory, info in locations:
            if info is None:
                for name in self._subdirectories(directory, specials):
                    self._scan(
                        f"{directory}/{name}", None, name, candidates, specials
                    )
            else:
                self._scan(directory, info, info.kind, candidates, specials)
        claimed = {path for path, _ in candidates}
        items = specials + self._documents(tuple(sources), candidates, claimed)
        by_key: dict[str, list[str]] = {}
        for path, _ in candidates:
            by_key.setdefault(paths.collision_key(path), []).append(path)
        for path, load in candidates:
            group = by_key[paths.collision_key(path)]
            if len(group) > 1:
                other = next(p for p in group if p != path)
                made = self.catalog.make(
                    "storage.case-collision", file=path, path=path, other=other
                )
                items.append(
                    Item(path, sha256_digest(b""), None, diagnostics=[made])
                )
                continue
            loaded = load()
            if loaded is not None:
                items.append(loaded)
        return sorted(items, key=lambda item: item.path)

    def _subdirectories(
        self, directory: str, specials: list[Item]
    ) -> list[str]:
        if self.linked_component(directory) is not None:
            return []
        try:
            names = self.fs.list_dir(self.absolute(directory), root=self.root)
        except OSError:
            return []
        out = []
        for name in names:
            relative = f"{directory}/{name}"
            found = self.fs.lstat(self.absolute(relative))
            if found is None:
                continue
            if not paths.is_utf8(name):
                specials.append(self._name_item(relative, None))
            elif found.kind == LINK:
                target = self.fs.stat(self.absolute(relative))
                if target is not None and target.kind == DIRECTORY:
                    specials.append(self._link_item(relative, name))
            elif found.kind == DIRECTORY and not self.is_nested_repository(
                relative
            ):
                out.append(name)
        return out

    def linked_component(self, relative: str) -> str | None:
        """First component of a path below the root that is a link."""
        current = ""
        for part in relative.split("/"):
            current = f"{current}/{part}" if current else part
            found = self.fs.lstat(self.absolute(current))
            if found is None:
                return None
            if found.kind == LINK:
                return current
        return None

    def _name_item(self, relative: str, kind: str | None) -> Item:
        """One diagnostic for a file whose name is not valid UTF-8."""
        shown = paths.printable(relative)
        made = self.catalog.make("storage.invalid-encoding", file=shown)
        return Item(shown, sha256_digest(b""), kind, diagnostics=[made])

    def _link_item(self, relative: str, kind: str | None) -> Item:
        made = self.catalog.make(
            "storage.symlink-escape",
            file=relative,
            path=relative,
            reason="a link to a directory is not entered",
        )
        return Item(relative, sha256_digest(b""), kind, diagnostics=[made])

    def _scan(self, directory, info, kind, candidates, specials) -> None:
        linked = self.linked_component(directory)
        if linked is not None:
            specials.append(self._link_item(linked, kind))
            return
        found = self.fs.lstat(self.absolute(directory))
        if found is None or found.kind != DIRECTORY:
            return
        if self.is_nested_repository(directory):
            return
        try:
            names = self.fs.list_dir(self.absolute(directory), root=self.root)
        except OSError:
            return
        suffix = info.extension_suffix if info else ".json"
        for name in names:
            relative = f"{directory}/{name}"
            entry = self.fs.lstat(self.absolute(relative))
            if entry is None or name.startswith("."):
                continue
            if not paths.is_utf8(name):
                specials.append(self._name_item(relative, kind))
                continue
            if entry.kind == LINK:
                target = self.fs.stat(self.absolute(relative))
                if target is not None and target.kind == DIRECTORY:
                    specials.append(self._link_item(relative, kind))
                    continue
            if info is not None and info.layout == DIRECTORY_LAYOUT:
                if entry.kind == DIRECTORY and not self.is_nested_repository(
                    relative
                ):
                    candidates.append(
                        (
                            f"{relative}/{SKILL_JSON}",
                            lambda r=relative, i=info: self.load_skill(r, i),
                        )
                    )
                continue
            if entry.kind == DIRECTORY:
                continue
            if entry.kind not in (FILE, LINK):
                specials.append(
                    Item(
                        relative,
                        sha256_digest(b""),
                        kind,
                        diagnostics=[
                            self.catalog.make(
                                "storage.special-file",
                                file=relative,
                                path=relative,
                            )
                        ],
                    )
                )
                continue
            if name.endswith(suffix):
                candidates.append(
                    (
                        relative,
                        lambda r=relative, i=info, k=kind: self.load_file(
                            r, i, k
                        ),
                    )
                )

    def _documents(self, sources, candidates, claimed) -> list[Item]:
        if not sources:
            return []
        excluded = tuple(self.location_dirs())
        matched: dict[str, list[DocumentSource]] = {}
        seen_dirs: set[str] = set()
        for source in sources:
            start = paths.pattern_prefix(source.pattern)
            for relative in self._walk_documents(start, excluded, seen_dirs):
                if paths.match_pattern(source.pattern, relative):
                    matched.setdefault(relative, []).append(source)
            seen_dirs.clear()
        out: list[Item] = []
        for relative, found in sorted(matched.items()):
            if not paths.is_utf8(relative):
                out.append(self._name_item(relative, "Document"))
                continue
            if len(found) > 1:
                made = self.catalog.make(
                    "content-kinds.document-source-overlap",
                    file=relative,
                    constraint="PK-DOC-003",
                )
                out.append(
                    Item(
                        relative,
                        sha256_digest(b""),
                        "Document",
                        diagnostics=[made],
                    )
                )
                continue
            candidates.append(
                (
                    relative,
                    lambda r=relative, s=found[0]: self.load_document(r, s),
                )
            )
        return out

    def _walk_documents(self, directory, excluded, seen) -> list[str]:
        out: list[str] = []
        if directory in seen:
            return out
        seen.add(directory)
        absolute = self.absolute(directory) if directory else self.root
        found = self.fs.lstat(absolute)
        if found is None or found.kind != DIRECTORY:
            return out
        if directory and self.is_nested_repository(directory):
            return out
        try:
            names = self.fs.list_dir(absolute, root=self.root)
        except OSError:
            return out
        for name in names:
            relative = f"{directory}/{name}" if directory else name
            entry = self.fs.lstat(self.absolute(relative))
            if entry is None:
                continue
            if entry.kind == DIRECTORY:
                if name in _SKIP_DIRS or relative in excluded:
                    continue
                out += self._walk_documents(relative, excluded, seen)
            elif name.endswith(".md") and entry.kind in (FILE, LINK):
                out.append(relative)
        return out


def document_name_valid(item: Item) -> bool:
    """Whether a Document's name matches the name syntax."""
    return is_name(item.metadata.get("name"))
