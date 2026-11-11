"""Argument check and normalization (WP3-03; baseline E-01)."""

from __future__ import annotations

import pytest

from fakes.context import services
from processkit.core.serving import arguments
from processkit.core.serving.arguments import (
    ArgumentError,
    check,
    normalize_context,
    words,
)

S = services()
INPUTS = S.schemas.schema(
    "https://schemas.projectious.work/processkit/v1/"
    "mcp-context-serving/tool-inputs.schema.json"
)["$defs"]


def failure(tool: str, given) -> str:
    with pytest.raises(ArgumentError) as caught:
        check(tool, given, INPUTS[tool])
    return caught.value.argument


@pytest.mark.req("PK-MCP-078")
def test_words_and_equal_normalization() -> None:
    assert words("  Ticket NEW a triage!") == words("triage a new ticket")
    assert words("Straße STRASSE") == {"strasse"}
    assert words("été x2 a-b_c") == {"été", "x2", "a", "b", "c"}
    assert words("!!! ...") == frozenset()
    one = normalize_context(
        task="  Ticket NEW a triage!",
        profiles=["service", "service"],
        level=1,
    )
    two = normalize_context(
        task="triage a new ticket", profiles=["service"], level=1
    )
    assert one == two
    assert one.document(()) == {
        "task": ["a", "new", "ticket", "triage"],
        "profiles": ["service"],
        "level": 1,
        "excluded": False,
        "pinnedProfiles": [],
    }


@pytest.mark.req("PK-MCP-078", "PK-MCP-056", "PK-MCP-061")
def test_defaults_omissions_and_order() -> None:
    empty = normalize_context()
    assert empty.document(["b", "a"]) == {
        "level": 0,
        "excluded": False,
        "pinnedProfiles": ["a", "b"],
    }
    assert normalize_context(task="!!", profiles=[], paths=[], kinds=[]) == (
        empty
    )
    assert empty.requested_kinds == arguments.CONTEXT_KINDS
    made = normalize_context(
        profiles=["b", "a", "b"],
        paths=["./src//app/", "docs/./x", "src/app"],
        kinds=["Skill", "Standard", "Skill"],
        excluded=True,
    )
    assert made.profiles == ("a", "b")
    assert made.paths == ("docs/x", "src/app")
    assert made.kinds == ("Standard", "Skill") and made.excluded is True


@pytest.mark.req("PK-MCP-078", "PK-MCP-082", "PK-MCP-061")
@pytest.mark.parametrize(
    ("given", "argument"),
    [
        ({"paths": ["/abs"]}, "paths"),
        ({"paths": ["a\\b"]}, "paths"),
        ({"paths": ["a\0b"]}, "paths"),
        ({"paths": ["a/../b"]}, "paths"),
        ({"paths": ["./"]}, "paths"),
        ({"paths": [""]}, "paths"),
        ({"paths": ["x" * 1025]}, "paths"),
        ({"paths": ["p"] * 65}, "paths"),
        ({"profiles": ["p"] * 65}, "profiles"),
        ({"task": "x" * 4097}, "task"),
        ({"kinds": ["Role"]}, "kinds"),
        ({"kinds": ["standard"]}, "kinds"),
        ({"level": 2}, "level"),
        ({"level": True}, "level"),
    ],
)
def test_normalization_failures(given, argument) -> None:
    with pytest.raises(ArgumentError) as caught:
        normalize_context(**given)
    assert caught.value.argument == argument
    assert normalize_context(task="x" * 4096).task == ("x" * 4096,)


@pytest.mark.req("PK-MCP-085")
def test_structural_check_of_every_tool() -> None:
    check("get_context", {}, INPUTS["get_context"])
    check(
        "get_context",
        {
            "task": "t",
            "profiles": ["Bad Name"],
            "paths": ["a"],
            "kinds": ["Role"],
            "level": 7,
            "excluded": False,
        },
        INPUTS["get_context"],
    )
    check(
        "list", {"kind": "standard", "cursor": "!!", "limit": 0}, INPUTS["list"]
    )
    check("get", {"kind": "X", "name": "Bad Name", "level": 9}, INPUTS["get"])
    check("ontology", {}, INPUTS["ontology"])
    assert failure("get_context", {"tasks": "x"}) == "tasks"
    assert failure("get_context", {"task": 5}) == "task"
    assert failure("get_context", {"profiles": "service"}) == "profiles"
    assert failure("get_context", {"profiles": [1]}) == "profiles"
    assert failure("get_context", {"kinds": [None]}) == "kinds"
    assert failure("get_context", {"level": "1"}) == "level"
    assert failure("get_context", {"level": 1.0}) == "level"
    assert failure("get_context", {"excluded": 1}) == "excluded"
    assert failure("get_context", []) == "arguments"
    assert failure("get_context", None) == "arguments"
    assert failure("list", {}) == "kind"
    assert failure("list", {"kind": 5}) == "kind"
    assert failure("list", {"kind": "Standard", "limit": "5"}) == "limit"
    assert failure("list", {"kind": "Standard", "limit": True}) == "limit"
    assert failure("list", {"kind": "Standard", "cursor": 5}) == "cursor"
    assert failure("get", {"kind": "Standard"}) == "name"
    assert failure("get", {"kind": "Standard", "name": 5}) == "name"
    assert failure("get", {"kind": "S", "name": "n", "level": "x"}) == "level"
    assert failure("get", {"kind": "S", "name": "n", "x" * 100: 1}) == "?"
    assert failure("explain", {"kind": "S", "name": "n", "level": 1}) == "level"
    assert failure("validate", {"kind": "Standard"}) == "content"
    assert failure("validate", {"kind": "S", "content": {}}) == "content"
    assert failure("ontology", {"concept": 5}) == "concept"
