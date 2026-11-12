"""The generated command reference (PK-ARCH-013): one page from the
command table that the parser and ``--help`` use."""

from __future__ import annotations

import json
import re
from pathlib import Path

from processkit.cli import table
from tools.gen import cli

REPO = Path(__file__).resolve().parents[3]
PAGE = REPO / "docs" / "reference" / "cli.md"
RELEASE = json.loads(
    (REPO / "src/processkit/_data/release.json").read_text("utf-8")
)


def page() -> str:
    return PAGE.read_text("utf-8")


def test_the_committed_page_is_the_rendered_table() -> None:
    assert cli.render(REPO / cli.TABLE, RELEASE) == {"cli.md": page()}


def test_the_loaded_table_is_the_table_of_the_program() -> None:
    loaded = cli.load_table(REPO / cli.TABLE)
    assert [c.path for c in loaded.COMMANDS] == [c.path for c in table.COMMANDS]
    assert [o.long for o in loaded.OPTIONS] == [o.long for o in table.OPTIONS]


def test_every_command_has_a_section_with_usage_and_examples() -> None:
    text = page()
    sections = re.findall(r"^### `([^`]+)`$", text, re.M)
    assert sections == [command.path for command in table.COMMANDS]
    for command in table.COMMANDS:
        assert command.usage in text
        assert command.summary in text
        for example in command.examples:
            assert example in text


def test_every_option_of_a_command_is_listed_in_its_section() -> None:
    text = page()
    for command in table.COMMANDS:
        start = text.index(f"### `{command.path}`\n")
        end = text.find("\n### `", start + 1)
        section = text[start : end if end != -1 else len(text)]
        for key in command.options:
            assert table.BY_KEY[key].long in section, (command.path, key)


def test_global_options_and_environment_variables_are_listed() -> None:
    text = page()
    for key in table.GLOBAL:
        assert table.BY_KEY[key].long in text
    for name in table.ENVIRONMENT:
        assert f"`{name}`" in text


def test_every_command_link_resolves_to_a_section() -> None:
    text = page()
    anchors = {
        path.replace(" ", "-")
        for path in re.findall(r"^### `(.+)`$", text, re.M)
    }
    links = set(re.findall(r"\]\(#([a-z-]+)\)", text))
    assert links and links <= anchors
