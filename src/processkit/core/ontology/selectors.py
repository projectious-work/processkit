"""Label selectors: one grammar for CLI, MCP, and Role rules
(PK-MODEL-044, -045, -067, -068, -069)."""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass

MAX_LENGTH = 4096
_KEY_CHARS = re.compile(r"[A-Za-z0-9._/-]*")
_VALUE_CHARS = re.compile(r"[A-Za-z0-9._-]*")
_KEY = re.compile(
    r"([a-z0-9]([-a-z0-9]*[a-z0-9])?(\.[a-z0-9]([-a-z0-9]*[a-z0-9])?)*/)?"
    r"[A-Za-z0-9]([-A-Za-z0-9_.]{0,61}[A-Za-z0-9])?\Z"
)
_VALUE = re.compile(r"[A-Za-z0-9]([-A-Za-z0-9_.]{0,61}[A-Za-z0-9])?\Z")
KEY_MAX = 317


class SelectorError(Exception):
    """An invalid selector; ``offset`` counts Unicode code points."""

    def __init__(self, offset: int) -> None:
        super().__init__(f"invalid selector at offset {offset}")
        self.offset = offset


@dataclass(frozen=True)
class Requirement:
    """One requirement; ``operator`` is =, !=, in, notin, exists, or !."""

    key: str
    operator: str
    values: tuple[str, ...] = ()

    def matches(self, labels: Mapping[str, str]) -> bool:
        present = self.key in labels
        value = labels.get(self.key)
        if self.operator == "exists":
            return present
        if self.operator == "!":
            return not present
        if self.operator in ("=", "in"):
            return present and value in self.values
        return not present or value not in self.values


@dataclass(frozen=True)
class Selector:
    """A parsed selector: the logical AND of its requirements."""

    requirements: tuple[Requirement, ...]

    def matches(self, labels: Mapping[str, str]) -> bool:
        """Match ``metadata.labels`` only; never annotations."""
        return all(item.matches(labels) for item in self.requirements)


class _Parser:
    def __init__(self, text: str) -> None:
        self.text = text
        self.pos = 0

    def peek(self, count: int = 1) -> str:
        return self.text[self.pos : self.pos + count]

    def spaces(self) -> int:
        start = self.pos
        while self.peek() == " ":
            self.pos += 1
        return self.pos - start

    def key(self) -> str:
        start = self.pos
        token = _KEY_CHARS.match(self.text, start).group()
        if not token:
            raise SelectorError(start)
        if len(token) > KEY_MAX or not _KEY.match(token):
            raise SelectorError(start)
        self.pos += len(token)
        return token

    def value(self, required: bool) -> str:
        start = self.pos
        token = _VALUE_CHARS.match(self.text, start).group()
        if not token:
            if required:
                raise SelectorError(start)
            return ""
        if not _VALUE.match(token):
            raise SelectorError(start)
        self.pos += len(token)
        return token

    def value_set(self) -> tuple[str, ...]:
        if self.peek() != "(":
            raise SelectorError(self.pos)
        self.pos += 1
        values = []
        while True:
            self.spaces()
            values.append(self.value(True))
            self.spaces()
            if self.peek() == ",":
                self.pos += 1
                continue
            if self.peek() == ")":
                self.pos += 1
                return tuple(values)
            raise SelectorError(self.pos)

    def requirement(self) -> Requirement:
        if self.peek() == "!":
            self.pos += 1
            self.spaces()
            return Requirement(self.key(), "!")
        key = self.key()
        mark = self.pos
        gap = self.spaces()
        if self.peek(2) == "!=":
            self.pos += 2
            self.spaces()
            return Requirement(key, "!=", (self.value(False),))
        if self.peek() == "=":
            self.pos += 1
            self.spaces()
            return Requirement(key, "=", (self.value(False),))
        if gap:
            word = _VALUE_CHARS.match(self.text, self.pos).group()
            if word in ("in", "notin"):
                self.pos += len(word)
                self.spaces()
                return Requirement(key, word, self.value_set())
        self.pos = mark
        return Requirement(key, "exists")

    def parse(self) -> Selector:
        self.spaces()
        if self.pos == len(self.text):
            return Selector(())
        items = [self.requirement()]
        while True:
            self.spaces()
            if self.pos == len(self.text):
                return Selector(tuple(items))
            if self.peek() != ",":
                raise SelectorError(self.pos)
            self.pos += 1
            self.spaces()
            items.append(self.requirement())


def parse_selector(text: str) -> Selector:
    """Parse a selector or raise ``SelectorError`` with the offset."""
    if len(text) > MAX_LENGTH:
        raise SelectorError(MAX_LENGTH)
    return _Parser(text).parse()
