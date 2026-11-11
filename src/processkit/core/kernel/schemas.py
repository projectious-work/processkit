"""The packaged JSON Schemas: validators and keyword locations.

Every ``$ref`` resolves inside the store; nothing is fetched (I-12).
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterable, Mapping
from datetime import date, datetime
from typing import Any
from urllib.parse import urldefrag, urljoin, urlsplit

from jsonschema import Draft202012Validator, FormatChecker
from referencing import Registry, Resource
from referencing.jsonschema import DRAFT202012

ID_BASE = "https://schemas.projectious.work/processkit/v1/"
_DATE_TIME = re.compile(
    r"(\d{4}-\d{2}-\d{2})[Tt](\d{2}):(\d{2}):(\d{2})(\.\d+)?"
    r"([Zz]|[+-]\d{2}:\d{2})\Z"
)
_FORMATS = FormatChecker(formats=())


@_FORMATS.checks("date")
def _is_date(value: object) -> bool:
    if not isinstance(value, str):
        return True
    try:
        return bool(re.fullmatch(r"\d{4}-\d{2}-\d{2}", value)) and bool(
            date.fromisoformat(value)
        )
    except ValueError:
        return False


@_FORMATS.checks("date-time")
def _is_date_time(value: object) -> bool:
    if not isinstance(value, str):
        return True
    match = _DATE_TIME.match(value)
    if not match:
        return False
    try:
        date.fromisoformat(match.group(1))
    except ValueError:
        return False
    hour, minute, second = (int(match.group(i)) for i in (2, 3, 4))
    return hour < 24 and minute < 60 and second <= 60


@_FORMATS.checks("uri")
def _is_uri(value: object) -> bool:
    if not isinstance(value, str):
        return True
    if not re.match(r"[A-Za-z][A-Za-z0-9+.-]*:", value):
        return False
    if re.search(r"[\s<>\"{}|\\^`]", value):
        return False
    try:
        urlsplit(value)
    except ValueError:
        return False
    return True


def parse_date_time(value: str) -> datetime | None:
    """Parse an RFC 3339 timestamp; None when it is not one."""
    if not _is_date_time(value):
        return None
    text = value.upper().replace("Z", "+00:00")
    match = re.match(r"(.*?)(\.\d+)?([+-]\d{2}:\d{2})\Z", text)
    try:
        return datetime.fromisoformat(match.group(1) + match.group(3))
    except (ValueError, AttributeError):
        return None


def pointer_escape(part: object) -> str:
    return str(part).replace("~", "~0").replace("/", "~1")


def to_pointer(parts: Iterable[object]) -> str:
    """RFC 6901 pointer of a path."""
    return "".join("/" + pointer_escape(part) for part in parts)


class SchemaStore:
    """Schemas by ``$id`` with cached validators."""

    def __init__(self, documents: Mapping[str, Mapping[str, Any]]) -> None:
        self._documents = dict(documents)
        self._registry = Registry().with_resources(
            (identifier, Resource(contents=schema, specification=DRAFT202012))
            for identifier, schema in self._documents.items()
        )
        self._validators: dict[str, Draft202012Validator] = {}

    def extended(self, schemas: Iterable[Mapping[str, Any]]) -> SchemaStore:
        """Return a store with further schemas (extension kinds)."""
        documents = dict(self._documents)
        for schema in schemas:
            documents[schema["$id"]] = schema
        return SchemaStore(documents)

    def ids(self) -> list[str]:
        return sorted(self._documents)

    def schema(self, identifier: str) -> Mapping[str, Any]:
        return self._documents[identifier]

    def validator(self, identifier: str) -> Draft202012Validator:
        """Validator of a whole schema or of ``<id>#<pointer>``."""
        found = self._validators.get(identifier)
        if found is None:
            url, fragment = urldefrag(identifier)
            schema: Any = self._documents[url]
            if fragment:
                schema = {"$ref": identifier}
            found = Draft202012Validator(
                schema, registry=self._registry, format_checker=_FORMATS
            )
            self._validators[identifier] = found
        return found

    def _lookup(self, base: str, ref: str) -> tuple[str, list[str], Any]:
        url, fragment = urldefrag(urljoin(base, ref))
        node: Any = self._documents[url]
        parts = [
            part.replace("~1", "/").replace("~0", "~")
            for part in fragment.split("/")[1:]
        ]
        for part in parts:
            node = node[int(part)] if isinstance(node, list) else node[part]
        return url, parts, node

    def walk(
        self, identifier: str, path: Iterable[object]
    ) -> tuple[str, list[str], Any]:
        """Follow a schema path, switching the base at every ``$ref``.

        Returns the resource id, the pointer parts inside it, and the
        schema node the path ends at.
        """
        base, fragment = urldefrag(identifier)
        base, parts, node = self._lookup(base, "#" + fragment)
        for part in path:
            if part in ("$ref", "if") and isinstance(node, dict):
                if part == "$ref" and "$ref" in node:
                    base, parts, node = self._lookup(base, node["$ref"])
                continue
            while (
                isinstance(node, dict) and part not in node and "$ref" in node
            ):
                base, parts, node = self._lookup(base, node["$ref"])
            node = node[part]
            parts = [*parts, str(part)]
        return base, parts, node

    def location(self, identifier: str, path: Iterable[object]) -> str:
        """Absolute keyword location ``<$id>#<pointer>`` (PK-CONT-017)."""
        base, parts, _ = self.walk(identifier, path)
        return base + "#" + to_pointer(parts)

    def deref(self, base: str, node: Any) -> tuple[str, Any]:
        """Resolve a chain of plain ``$ref`` nodes."""
        while isinstance(node, dict) and "$ref" in node:
            base, _, node = self._lookup(base, node["$ref"])
        return base, node


def load_store(release: Any) -> SchemaStore:
    """Build the store from the release data port."""
    documents = {}
    for name in release.names("schemas"):
        schema = json.loads(release.read(name))
        documents[schema["$id"]] = schema
    return SchemaStore(documents)
