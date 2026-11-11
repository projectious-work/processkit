"""The lock ``processkit.lock``: model, bounded reader, canonical
writer, and the matching rule (PK-INH-040, PK-INH-041, PK-INH-045)."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Any

from processkit.core.kernel.limits import Limits
from processkit.core.kernel.schemas import ID_BASE, SchemaStore, to_pointer
from processkit.core.kernel.sources import source_problem, valid_ref_name
from processkit.core.text.encoding import TextError, decode_text, limit_error
from processkit.core.text.jsonio import dumps, parse_json

API_VERSION = "lock.processkit.projectious.work/v1"
SCHEMA = ID_BASE + "inheritance/lock.schema.json"
MAX_ENTRIES = 1024
MAX_SEGMENTS = 16
INVALID = "inheritance.lock-invalid"
SCHEMA_REASON = "schema"
VERSION_REASON = "unsupported-version"

# States of the lock for reads (baseline N-01).
NONE = "none"
VALID = "valid"
OUTDATED = "outdated"
BROKEN = "invalid"


@dataclass(frozen=True)
class LockEntry:
    """One locked upstream; ``name`` is the lock entry name."""

    name: str
    source: str
    ref: str
    commit: str
    digest: str

    def to_json(self) -> dict[str, str]:
        return {
            "name": self.name,
            "source": self.source,
            "ref": self.ref,
            "commit": self.commit,
            "digest": self.digest,
        }

    def renamed(self, name: str) -> LockEntry:
        return LockEntry(name, self.source, self.ref, self.commit, self.digest)


@dataclass(frozen=True)
class Lock:
    """Entries sorted by name in Unicode code point order."""

    entries: tuple[LockEntry, ...] = ()

    @classmethod
    def of(cls, entries: Iterable[LockEntry]) -> Lock:
        return cls(tuple(sorted(entries, key=lambda entry: entry.name)))

    def direct(self) -> tuple[LockEntry, ...]:
        """Entries of declared upstreams: names without ``/``."""
        return tuple(e for e in self.entries if "/" not in e.name)

    def below(self, name: str) -> tuple[LockEntry, ...]:
        """Entries under ``name/``, with that prefix removed."""
        prefix = name + "/"
        return tuple(
            entry.renamed(entry.name[len(prefix) :])
            for entry in self.entries
            if entry.name.startswith(prefix)
        )

    def get(self, name: str) -> LockEntry | None:
        for entry in self.entries:
            if entry.name == name:
                return entry
        return None


class LockError(Exception):
    """Why bytes are not a usable lock: exactly one finding (review
    F-08). ``code`` is a parser code of security@v1 or ``INVALID``."""

    def __init__(
        self,
        code: str,
        reason: str,
        evidence: Mapping[str, Any] | None = None,
        pointer: str | None = None,
        facts: Mapping[str, Any] | None = None,
    ) -> None:
        super().__init__(code)
        self.code = code
        self.reason = reason
        self.evidence = dict(evidence or {})
        self.pointer = pointer
        self.facts = dict(facts or {})


def _invalid(reason: str, pointer: str | None = None) -> LockError:
    return LockError(INVALID, reason, {"reason": reason}, pointer)


def parse(data: bytes, limits: Limits, schemas: SchemaStore) -> Lock:
    """Read a lock under the parser limits; raise ``LockError``.

    A source or ref that a declaration may not hold makes the lock
    invalid (baseline N-33); such a value is never echoed."""
    try:
        if len(data) > limits.file_bytes:
            raise limit_error("limits.file-bytes", limits.file_bytes)
        value = parse_json(decode_text(data), limits)
    except TextError as error:
        raise LockError(
            error.code, error.code, error.evidence, facts=error.facts
        ) from None
    if not isinstance(value, dict):
        raise _invalid(SCHEMA_REASON, "")
    version = value.get("apiVersion")
    if isinstance(version, str) and version != API_VERSION:
        raise _invalid(VERSION_REASON, "/apiVersion")
    for error in schemas.validator(SCHEMA).iter_errors(value):
        raise _invalid(SCHEMA_REASON, to_pointer(error.absolute_path))
    entries = [LockEntry(**entry) for entry in value["upstreams"]]
    if len(entries) > MAX_ENTRIES:
        raise _invalid(SCHEMA_REASON, "/upstreams")
    seen: set[str] = set()
    for index, entry in enumerate(entries):
        pointer = f"/upstreams/{index}"
        if entry.name in seen or entry.name.count("/") >= MAX_SEGMENTS:
            raise _invalid(SCHEMA_REASON, pointer + "/name")
        seen.add(entry.name)
        if source_problem(entry.source) is not None:
            raise _invalid(SCHEMA_REASON, pointer + "/source")
        if not valid_ref_name(entry.ref):
            raise _invalid(SCHEMA_REASON, pointer + "/ref")
    return Lock.of(entries)


def serialize(lock: Lock) -> bytes:
    """The canonical bytes of a lock (PK-STORE-049)."""
    document = {
        "apiVersion": API_VERSION,
        "kind": "Lock",
        "upstreams": [entry.to_json() for entry in lock.entries],
    }
    return dumps(document).encode("utf-8")


def matches(lock: Lock, declared: Mapping[str, tuple[str, str]]) -> bool:
    """Exactly one direct entry with the same name, source, and ref
    for every declaration, and no other direct entry (PK-INH-045)."""
    direct = {e.name: (e.source, e.ref) for e in lock.direct()}
    return direct == dict(declared)
