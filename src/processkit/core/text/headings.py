"""Heading index of a Markdown document (PK-DOC-005).

ATX and setext headings as CommonMark 0.31.2 defines them at the top
level of a document; text in code blocks and HTML blocks is skipped.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

_ATX = re.compile(r" {0,3}(#{1,6})(?:[ \t]+(.*?))?[ \t]*$")
_ATX_CLOSE = re.compile(r"(?:^|[ \t]+)#+$")
_SETEXT = re.compile(r" {0,3}(=+|-+)[ \t]*$")
_FENCE = re.compile(r" {0,3}(`{3,}|~{3,})(.*)$")
_BREAK = re.compile(r" {0,3}([-*_])(?:[ \t]*\1){2,}[ \t]*$")
_CONTAINER = re.compile(r" {0,3}(?:>|[-+*][ \t]|\d{1,9}[.)][ \t])")
_HTML_START = (
    (
        re.compile(r" {0,3}<(?:script|pre|style|textarea)(?:[\s>]|$)", re.I),
        re.compile(r"</(?:script|pre|style|textarea)>", re.I),
    ),
    (re.compile(r" {0,3}<!--"), re.compile(r"-->")),
    (re.compile(r" {0,3}<\?"), re.compile(r"\?>")),
    (re.compile(r" {0,3}<![A-Za-z]"), re.compile(r">")),
    (re.compile(r" {0,3}<!\[CDATA\["), re.compile(r"\]\]>")),
)
_HTML_BLOCK = re.compile(
    r" {0,3}</?(?:address|article|aside|base|basefont|blockquote|body|"
    r"caption|center|col|colgroup|dd|details|dialog|dir|div|dl|dt|"
    r"fieldset|figcaption|figure|footer|form|frame|frameset|h[1-6]|head|"
    r"header|hr|html|iframe|legend|li|link|main|menu|menuitem|nav|"
    r"noframes|ol|optgroup|option|p|param|search|section|summary|table|"
    r"tbody|td|tfoot|th|thead|title|tr|track|ul)(?:[\s>]|/>|$)",
    re.I,
)
_HTML_ANY = re.compile(r" {0,3}</?[A-Za-z][A-Za-z0-9-]*(?:\s[^<>]*)?/?>[ \t]*$")


@dataclass(frozen=True)
class Heading:
    """One heading; lines are 0-based, ``end`` is exclusive."""

    id: str
    level: int
    title: str
    start: int
    end: int

    def entry(self) -> dict[str, object]:
        return {"id": self.id, "level": self.level, "title": self.title}


def _plain(text: str) -> str:
    """Remove inline markup from heading text."""
    text = re.sub(r"!\[([^\]]*)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"\[([^\]]*)\]\[[^\]]*\]", r"\1", text)
    text = re.sub(r"<[^<>]+>", "", text)
    text = re.sub(r"`+([^`]*)`+", r"\1", text)
    text = re.sub(r"(\*\*|__)(.+?)\1", r"\2", text)
    text = re.sub(r"(?<![\w\\])([*_])(.+?)\1(?!\w)", r"\2", text)
    text = re.sub(r"\\([!-/:-@\[-`{-~])", r"\1", text)
    return " ".join(text.split())


def _identifier(title: str) -> str:
    kept = "".join(
        char for char in title.lower() if char.isalnum() or char in " -_"
    )
    return kept.replace(" ", "-") or "section"


def _raw_headings(lines: list[str]) -> list[tuple[int, int, str]]:
    found: list[tuple[int, int, str]] = []
    fence: tuple[str, int] | None = None
    html_end: re.Pattern[str] | None = None
    html_blank = False
    paragraph: list[str] = []
    start = 0
    for number, line in enumerate(lines):
        if fence:
            match = _FENCE.match(line)
            if (
                match
                and match.group(1)[0] == fence[0]
                and len(match.group(1)) >= fence[1]
                and not match.group(2).strip()
            ):
                fence = None
            continue
        if html_end is not None:
            if html_end.search(line):
                html_end = None
            continue
        if html_blank:
            if not line.strip():
                html_blank = False
            continue
        if not line.strip():
            paragraph = []
            continue
        setext = _SETEXT.match(line)
        if paragraph and setext:
            level = 1 if setext.group(1)[0] == "=" else 2
            found.append((start, level, " ".join(p.strip() for p in paragraph)))
            paragraph = []
            continue
        if line.startswith(("    ", "\t")) and not paragraph:
            continue
        atx = _ATX.match(line)
        if atx:
            text = _ATX_CLOSE.sub("", atx.group(2) or "")
            found.append((number, len(atx.group(1)), text.strip()))
            paragraph = []
            continue
        opened = _FENCE.match(line)
        if opened and not (
            opened.group(1)[0] == "`" and "`" in opened.group(2)
        ):
            fence = (opened.group(1)[0], len(opened.group(1)))
            paragraph = []
            continue
        html = next((e for s, e in _HTML_START if s.match(line)), None)
        if html is not None:
            paragraph = []
            if not html.search(line):
                html_end = html
            continue
        if _HTML_BLOCK.match(line) or (not paragraph and _HTML_ANY.match(line)):
            paragraph = []
            html_blank = True
            continue
        if _BREAK.match(line) or _CONTAINER.match(line):
            paragraph = []
            continue
        if not paragraph:
            start = number
        paragraph.append(line)
    return found


def heading_index(text: str) -> list[Heading]:
    """Return the headings of ``text`` in document order."""
    lines = text.split("\n")
    raw = _raw_headings(lines)
    total = len(lines)
    if lines and lines[-1] == "":
        total -= 1
    used: dict[str, int] = {}
    out: list[Heading] = []
    for index, (start, level, source) in enumerate(raw):
        title = _plain(source)
        base = _identifier(title)
        count = used.get(base, 0)
        used[base] = count + 1
        end = total
        for later_start, later_level, _ in raw[index + 1 :]:
            if later_level <= level:
                end = later_start
                break
        identifier = base if count == 0 else f"{base}-{count}"
        out.append(Heading(identifier, level, title, start, end))
    return out


def section_body(text: str, heading: Heading) -> str:
    """Markdown from the heading line to the end of its section."""
    lines = text.split("\n")
    body = "\n".join(lines[heading.start : heading.end])
    return (
        body + "\n" if heading.end < len(lines) or text.endswith("\n") else body
    )
