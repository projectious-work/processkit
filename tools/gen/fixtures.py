"""Derive a valid and an invalid fixture for a published schema
(PK-TEST-001).

The generated concept and fragment schemas come from one source,
``ontology/source/concepts.json``. Their fixtures come from the same
source: this module builds the smallest instance a schema accepts and
changes it in one place so that the schema rejects it. Nothing is
taken on trust; each fixture is checked with the schema before it is
returned, and a schema for which no fixture can be derived is a
generation failure.

A schema that has reviewed, hand-written fixtures keeps them. Where a
derived instance embeds such a schema by reference, it embeds the
first hand-written valid fixture.
"""

from __future__ import annotations

import copy
from collections.abc import Callable, Mapping
from typing import Any

from jsonschema import Draft202012Validator
from referencing import Registry, Resource
from referencing.jsonschema import DRAFT202012

_ANNOTATIONS = {"$schema", "$id", "$comment", "title", "description", "$defs"}
_DEPTH = 24
# Tried in this order for a string; the first one the schema accepts
# is used. They cover the patterns and formats of the release schemas.
_STRINGS = (
    "example",
    "Example",
    "1.0.0",
    "Standard/example",
    "Role/example",
    "MCPServer/example",
    "Document/example",
    "DecisionRecord/example",
    "DE",
    "text/markdown",
    "sha256:" + "0" * 64,
    "v0.1.0",
    "x",
)
_FORMATS = {
    "date-time": "2026-01-01T00:00:00Z",
    "date": "2026-01-01",
    "uri": "https://example.invalid/item",
}
# Tried in this order as an invalid instance of any schema.
_WRONG = (None, 0, "", [], {}, True)
_ABSENT = object()


def is_container(schema: Mapping[str, Any]) -> bool:
    """Whether a schema only holds definitions: it accepts every
    instance itself, and its ``$defs`` members are what is used."""
    return bool(schema.get("$defs")) and not set(schema) - _ANNOTATIONS


class Underivable(Exception):
    """No fixture could be derived for a schema."""


class Deriver:
    """Builds fixtures for the schemas of one registry."""

    def __init__(
        self,
        resources: Mapping[str, dict],
        reviewed: Callable[[str], Any] | None = None,
    ) -> None:
        """``resources`` maps a schema ``$id`` to its document.
        ``reviewed`` returns the hand-written valid fixture of a schema
        by ``$id``, or raises ``KeyError``."""
        self._registry = Registry().with_resources(
            (
                uri,
                Resource.from_contents(doc, default_specification=DRAFT202012),
            )
            for uri, doc in resources.items()
        )
        self._reviewed = reviewed

    def validator(self, schema: Any) -> Draft202012Validator:
        return Draft202012Validator(schema, registry=self._registry)

    def fixtures(self, uri: str) -> tuple[Any, Any]:
        """The valid and the invalid fixture of the schema ``uri``,
        which may name a definition (``<id>#/$defs/<name>``)."""
        found = self._registry.resolver().lookup(uri)
        schema = found.contents
        valid = self._sample(schema, found.resolver, 0)
        # By reference, so that references inside a definition resolve
        # against the schema that holds it.
        check = self.validator({"$ref": uri})
        if valid is _ABSENT or not check.is_valid(valid):
            raise Underivable(uri)
        for candidate in (*self._broken(schema, valid), *_WRONG):
            if not check.is_valid(candidate):
                return valid, candidate
        raise Underivable(uri)

    # -- the invalid side ----------------------------------------------

    def _broken(self, schema: Any, valid: Any) -> list[Any]:
        """Instances one change away from the valid one, the most
        telling change first: a missing required member, an undeclared
        member, a value outside a fixed set."""
        out: list[Any] = []
        if isinstance(valid, dict):
            for name in sorted(valid):
                less = copy.deepcopy(valid)
                del less[name]
                out.append(less)
            more = copy.deepcopy(valid)
            more["undeclaredMember"] = True
            out.append(more)
        elif isinstance(valid, str):
            out.append(valid + " (not a listed value)")
        elif isinstance(valid, list):
            out.append([*valid, None])
        return out

    # -- the valid side ------------------------------------------------

    def _sample(self, schema: Any, resolver: Any, depth: int) -> Any:
        """The smallest instance of ``schema``, or ``_ABSENT``."""
        if depth > _DEPTH:
            raise Underivable("the schemas refer to each other without end")
        if schema is True or schema == {}:
            return "example"
        if not isinstance(schema, dict):
            return _ABSENT
        if "const" in schema:
            return copy.deepcopy(schema["const"])
        if "enum" in schema:
            return copy.deepcopy(schema["enum"][0])
        value: Any = _ABSENT
        if "$ref" in schema:
            value = self._referenced(schema["$ref"], resolver, depth)
        for part in schema.get("allOf", ()):
            value = _merge(value, self._sample(part, resolver, depth + 1))
        for key in ("oneOf", "anyOf"):
            if key in schema:
                value = _merge(
                    value, self._choice(schema[key], resolver, depth)
                )
        own = self._own(schema, resolver, depth, value)
        value = _merge(value, own)
        if isinstance(value, dict):
            value = self._conditions(schema, resolver, depth, value)
        return value

    def _referenced(self, ref: str, resolver: Any, depth: int) -> Any:
        found = resolver.lookup(ref)
        target = found.contents
        if self._reviewed is not None and isinstance(target, dict):
            try:
                return copy.deepcopy(self._reviewed(target.get("$id", "")))
            except KeyError:
                pass
        return self._sample(target, found.resolver, depth + 1)

    def _choice(self, branches: list, resolver: Any, depth: int) -> Any:
        """The first branch that yields an instance the branch accepts."""
        for branch in branches:
            try:
                made = self._sample(branch, resolver, depth + 1)
            except Underivable:
                continue
            if made is not _ABSENT:
                return made
        return _ABSENT

    def _own(self, schema: dict, resolver: Any, depth: int, base: Any) -> Any:
        kind = schema.get("type")
        if isinstance(kind, list):
            kind = next((k for k in kind if k != "null"), "null")
        if kind is None:
            if "properties" in schema or "required" in schema:
                kind = "object"
            elif "items" in schema:
                kind = "array"
            elif base is not _ABSENT:
                return _ABSENT
            elif any(key in schema for key in ("pattern", "minLength")):
                kind = "string"
            else:
                return _ABSENT
        if kind == "object":
            return self._object(schema, resolver, depth)
        if kind == "array":
            count = schema.get("minItems", 0)
            if not count:
                return []
            item = self._sample(schema.get("items", True), resolver, depth + 1)
            if item is _ABSENT:
                raise Underivable("an array item cannot be derived")
            return [copy.deepcopy(item) for _ in range(count)]
        if kind == "string":
            check = self.validator(_local(schema))
            if "format" in schema:
                # The format is the product's to check; a fixed example
                # of each known format is used.
                text = _FORMATS.get(schema["format"])
                if text is None or not check.is_valid(text):
                    raise Underivable(f"no example of {schema['format']}")
                return text
            for text in _STRINGS:
                for candidate in (text, text.lower()):
                    if check.is_valid(candidate):
                        return candidate
            raise Underivable(f"no example matches {schema.get('pattern')}")
        if kind in ("integer", "number"):
            if "minimum" in schema:
                return schema["minimum"]
            if "exclusiveMinimum" in schema:
                return schema["exclusiveMinimum"] + 1
            if "maximum" in schema:
                return schema["maximum"]
            return 0
        if kind == "boolean":
            return True
        return None

    def _object(self, schema: dict, resolver: Any, depth: int) -> dict:
        properties = schema.get("properties", {})
        names = list(schema.get("required", ()))
        wanted = schema.get("minProperties", 0)
        for name in sorted(properties):
            if len(names) >= wanted:
                break
            if name not in names:
                names.append(name)
        out: dict[str, Any] = {}
        for name in names:
            made = self._sample(properties.get(name, True), resolver, depth + 1)
            if made is _ABSENT:
                raise Underivable(f"the member {name} cannot be derived")
            out[name] = made
        return out

    def _conditions(
        self, schema: dict, resolver: Any, depth: int, value: dict
    ) -> dict:
        """Members that other members make necessary. A condition may
        name a member without describing it; the description of the
        schema that holds the condition then applies."""
        known = schema.get("properties", {})

        def more(branch: Any) -> Any:
            if isinstance(branch, dict):
                described = {**known, **branch.get("properties", {})}
                branch = {**branch, "properties": described}
            return self._sample(branch, resolver, depth + 1)

        if "if" in schema:
            holds = self.validator(schema["if"]).is_valid(value)
            branch = schema.get("then" if holds else "else")
            if branch is not None:
                value = _merge(more(branch), value)
        for name, dependent in schema.get("dependentSchemas", {}).items():
            if name in value:
                value = _merge(more(dependent), value)
        for name, needed in schema.get("dependentRequired", {}).items():
            if name in value:
                value = _merge(more({"required": list(needed)}), value)
        return value


def _local(schema: dict) -> dict:
    """The keywords of a string schema that need no other schema."""
    keys = ("type", "pattern", "minLength", "maxLength", "format")
    return {key: schema[key] for key in keys if key in schema}


def _merge(base: Any, more: Any) -> Any:
    """Combine two partial instances; members of ``more`` are added to
    an object, any other later value replaces the earlier one."""
    if more is _ABSENT:
        return base
    if isinstance(base, dict) and isinstance(more, dict):
        out = dict(base)
        for name, item in more.items():
            out[name] = _merge(out.get(name, _ABSENT), item)
        return out
    return more
