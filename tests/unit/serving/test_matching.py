"""Matching, ordering, assembly, and the exclusion report of
``get_context`` (WP3-04)."""

from __future__ import annotations

import json
import random

import pytest

from fakes import repos, validating
from fakes.context import Serving, make_context, services
from processkit.core.kernel import jcs
from processkit.core.operations import get_context
from processkit.core.operations.get_context import ContextRequest
from processkit.core.serving import matching
from processkit.core.serving.arguments import words

S = services()
B = "https://schemas.projectious.work/processkit/v1/"
CONTEXT = S.schemas.validator(
    B + "mcp-context-serving/context-result.schema.json"
)
SERVICE = (
    "sha256:da628aa79e50e022e4ffef404479a30ddb21dddf27f52bd0ded024b0a1ff5861"
)


def names(data) -> list[str]:
    return [entry["ref"]["name"] for entry in data["items"]]


def excluded(data) -> list[tuple[str, str]]:
    return [(e["ref"]["name"], e["reason"]) for e in data["excluded"]["items"]]


def bases(data) -> dict[str, list[tuple]]:
    return {
        entry["ref"]["name"]: [
            (b["type"], b.get("value")) for b in entry["basis"]
        ]
        for entry in data["items"]
    }


def cli(fs, **given):
    return get_context.run(make_context(fs), ContextRequest(**given))


@pytest.mark.req(
    "PK-MCP-020", "PK-MCP-082", "PK-MCP-083", "PK-MCP-084", "PK-MCP-044",
    "PK-MCP-060", "PK-MCP-087", "PK-MCP-033",
)  # fmt: skip
def test_journey_1_entries_bases_order_and_exclusions() -> None:
    done = cli(
        repos.governed(), task="triage a new ticket", profiles=("service",)
    )
    assert done.diagnostics == () and done.command == "get context"
    data = done.data
    CONTEXT.validate(data)
    assert names(data) == [
        "always-on",
        "release-rules",
        "triage-ticket",
        "ticket-handling",
    ]
    assert bases(data) == {
        "always-on": [("always-on", None), ("profile", "*")],
        "release-rules": [("profile", "service")],
        "triage-ticket": [("profile", "*"), ("trigger", "ticket triage")],
        "ticket-handling": [("trigger", "new ticket")],
    }
    assert excluded(data) == [("doc-style", "profile")]
    assert "pinned" not in data["excluded"]
    assert data["profileFilter"] == ["service"] and data["level"] == 0
    assert "issue-tracker" not in json.dumps(data)
    for entry in data["items"]:
        assert entry["trust"] == "instruction"
        assert entry["item"]["disclosure"] == {"level": 0}
        assert set(entry["status"]) == {
            "validation", "digest", "source", "provenance", "uncommitted",
        }  # fmt: skip
        assert entry["status"]["provenance"]["origin"]["upstream"] is None
        assert entry["uri"] == (
            f"processkit://root/{entry['ref']['kind']}/{entry['ref']['name']}"
        )
    assert done.revision == {"commit": "a" * 40, "uncommitted": False}
    assert done.generation and data["cacheKey"].startswith("sha256:")


@pytest.mark.req("PK-MCP-061", "PK-MCP-082")
def test_level_1_and_no_arguments() -> None:
    fs = repos.governed()
    one = cli(fs, task="triage a new ticket", level=1)
    CONTEXT.validate(one.data)
    by_name = {e["ref"]["name"]: e["item"] for e in one.data["items"]}
    assert by_name["triage-ticket"]["disclosure"]["level"] == 1
    assert "body" in by_name["triage-ticket"]["disclosure"]
    assert "rules" in by_name["always-on"]["spec"]
    bare = cli(fs)
    CONTEXT.validate(bare.data)
    assert names(bare.data) == ["always-on"]
    assert bare.data["profileFilter"] is None
    assert bases(bare.data) == {"always-on": [("always-on", None)]}
    assert bare.data["excluded"] == {"items": []}


@pytest.mark.req("PK-MCP-082", "PK-MCP-084", "PK-CONT-004")
def test_each_basis_alone() -> None:
    fs = repos.governed()
    label = cli(fs, task="support", kinds=("MCPServer",))
    assert bases(label.data) == {"issue-tracker": [("label", "area=support")]}
    assert label.data["items"][0]["trust"] == "reference"
    trigger = cli(fs, task="ISSUE... tracker!", kinds=("mcp",))
    assert bases(trigger.data) == {
        "issue-tracker": [("trigger", "issue tracker")]
    }
    profile = cli(fs, profiles=("documentation",), kinds=("Standard",))
    assert bases(profile.data) == {
        "always-on": [("always-on", None), ("profile", "*")],
        "doc-style": [("profile", "documentation")],
    }
    path = "context/skills/triage-ticket/skill.json"
    for given in ("context/skills/triage-ticket", path, "./context/skills/"):
        found = cli(fs, paths=(given,), kinds=("Skill",))
        assert bases(found.data) == {"triage-ticket": [("path", path)]}
    assert names(cli(fs, paths=("context/skill",)).data) == ["always-on"]
    # A trigger whose words are not all in the task does not match.
    assert names(cli(fs, task="release", kinds=("Standard",)).data) == [
        "always-on"
    ]


@pytest.mark.req("PK-MCP-034")
def test_near_miss_words_match_nothing() -> None:
    fs = repos.governed()
    for task in (
        "tickets",  # stem
        "ticketing triaged",  # inflection
        "tick",  # substring
        "issue trackers",  # plural
        "bug",  # synonym
        "supports",  # label near miss
        "newticket",  # joined
    ):
        assert names(cli(fs, task=task).data) == ["always-on"], task


@pytest.mark.req("PK-MCP-083", "PK-MCP-031")
def test_order_by_tier_kind_namespace_and_name() -> None:
    docs = [
        repos.standard("zeta", labels={}, triggers=["alpha beta"]),
        repos.standard("alpha", labels={"topic": "alpha"}, triggers=["nope x"]),
        repos.skill("mid", labels={}, triggers=["alpha"]),
        repos.mcp_server("early", labels={"topic": "alpha"}, triggers=["q r"]),
        repos.container("team"),
        repos.standard(
            "b-rule", namespace="team", labels={}, triggers=["alpha"]
        ),
        repos.standard(
            "a-rule", labels={}, triggers=["alpha"],
            applicability={"profiles": ["service"]},
        ),
    ]  # fmt: skip
    for doc in docs:
        doc["spec"].setdefault("applicability", {"profiles": ["*"]})
    docs[4]["spec"].pop("applicability")
    fs = repos.repo(*docs, toml=repos.GOVERNED_TOML)
    path = "context/standards/zeta.json"
    done = cli(fs, task="alpha beta", profiles=("service",), paths=(path,))
    assert done.diagnostics == ()
    got = bases(done.data)
    # profile tier first (kind order, then namespace, then name)
    assert names(done.data) == [
        "a-rule", "alpha", "zeta", "b-rule", "mid", "early",
    ]  # fmt: skip
    assert got["zeta"] == [
        ("profile", "*"),
        ("path", path),
        ("trigger", "alpha beta"),
    ]
    assert got["a-rule"] == [("profile", "service"), ("trigger", "alpha")]
    assert got["early"] == [("profile", "*"), ("label", "topic=alpha")]
    plain = cli(fs, task="alpha beta", paths=(path,))
    assert names(plain.data) == [
        "zeta",
        "alpha",
        "early",
        "a-rule",
        "b-rule",
        "mid",
    ]


def test_non_ascii_names_order_by_code_point() -> None:
    snapshot = validating.snapshot(repos.governed())
    items = [i for i in snapshot.served() if i.kind == "Standard"]
    found = matching.select(
        items, (), (), words("ticket release checklist"), ()
    )
    assert [m.item.name for m in found.entries] == [
        "always-on", "doc-style", "release-rules",
    ]  # fmt: skip
    key = matching.order_key
    basis = (matching.Basis("label", "k=v"),)
    first, second = items[0], items[1]
    assert (key(first, basis) < key(second, basis)) == (
        first.name < second.name
    )
    assert "é" > "z" and words("É") == {"é"}


@pytest.mark.req(
    "PK-MCP-052", "PK-MCP-072", "PK-MCP-073", "PK-MCP-076", "PK-MCP-056"
)
def test_journey_8_step_3_under_a_pin() -> None:
    served = Serving(repos.governed(), pinned=("service",))
    plain = served.call("get_context", task="triage a new ticket")
    CONTEXT.validate(plain.data)
    assert "doc-style" not in names(plain.data)
    assert plain.data["excluded"] == {
        "items": [],
        "pinned": {"count": 1, "reference": SERVICE, "listed": False},
    }
    assert plain.data["profileFilter"] == ["service"]
    listed = served.call("get_context", task="ticket", excluded=True)
    CONTEXT.validate(listed.data)
    assert excluded(listed.data) == [("doc-style", "pinned-profile")]
    assert listed.data["excluded"]["pinned"] == {
        "count": 1, "reference": SERVICE, "listed": True,
    }  # fmt: skip
    outside = served.call("get_context", profiles=["documentation"])
    assert [d.code for d in outside.diagnostics] == [
        "mcp-context-serving.profiles-outside-pin"
    ]
    warning = outside.diagnostics[0]
    assert warning.severity == "warning"
    assert warning.evidence == {"profiles": ["documentation"]}
    assert outside.data["profileFilter"] == []
    assert all(
        kind != "profile" for found in bases(outside.data).values()
        for kind, _ in found
    )  # fmt: skip
    assert outside.data["excluded"]["pinned"]["count"] == 1
    unpinned = Serving(repos.governed()).call(
        "get_context", task="triage a new ticket"
    )
    assert unpinned.data["cacheKey"] != plain.data["cacheKey"]
    assert "pinned" not in unpinned.data["excluded"]
    # N-04: the caller's own filter also leaves doc-style out.
    both = served.call("get_context", task="ticket", profiles=["service"])
    assert excluded(both.data) == [("doc-style", "profile")]
    assert both.data["excluded"]["pinned"]["count"] == 0


@pytest.mark.req("PK-MCP-045", "PK-MCP-054", "PK-MCP-091", "PK-ACC-023")
def test_a_hidden_item_is_absent_everywhere() -> None:
    hidden = (("Standard", "root", "doc-style"),)
    without = repos.repo(
        *[
            d
            for d in repos.governed_docs()
            if d["metadata"]["name"] != "doc-style"
        ],
        toml=repos.GOVERNED_TOML,
    )
    for pinned in ((), ("service",), ("documentation",)):
        for given in (
            {"task": "ticket", "profiles": ["service"]},
            {"task": "ticket", "excluded": True},
            {"profiles": ["documentation"], "level": 1},
        ):
            restricted = Serving(repos.governed(), pinned=pinned, hidden=hidden)
            got = restricted.call("get_context", **given)
            want = Serving(without, pinned=pinned).call("get_context", **given)
            assert "doc-style" not in json.dumps(got.data)
            got.data.pop("cacheKey"), want.data.pop("cacheKey")
            assert jcs.canonical_bytes(got.data) == jcs.canonical_bytes(
                want.data
            )
            assert [d.to_json() for d in got.diagnostics] == [
                d.to_json() for d in want.diagnostics
            ]
    # The verb of get_context is get: list alone does not make readable.
    only_list = Serving(
        repos.governed(), hidden=(("get", "Standard", "root", "doc-style"),)
    )
    assert "doc-style" not in json.dumps(
        only_list.call("get_context", task="ticket", profiles=["service"]).data
    )


@pytest.mark.req("PK-MCP-075", "PK-MCP-082", "PK-CONT-019", "PK-MCP-085")
def test_argument_failures_and_codes() -> None:
    fs = repos.governed()
    served = Serving(fs)

    def code(done) -> list[str]:
        assert done.data is None and done.generation
        return [d.code for d in done.diagnostics]

    unknown = served.call("get_context", profiles=["marketing", "service"])
    assert code(unknown) == ["mcp-context-serving.unknown-profile"]
    assert unknown.diagnostics[0].evidence == {"profile": "marketing"}
    assert code(served.call("get_context", profiles=["Bad Name"])) == [
        "mcp-context-serving.unknown-profile"
    ]
    for given in (
        {"kinds": ["Role"]},
        {"kinds": ["standard"]},
        {"level": 2},
        {"paths": ["../x"]},
        {"task": 5},
        {"nope": 1},
    ):
        done = served.call("get_context", **given)
        assert code(done) == ["mcp-context-serving.invalid-argument"], given
        assert done.diagnostics[0].evidence == {"argument": next(iter(given))}
    # The CLI resolves --kind like a TYPE operand (baseline N-27).
    assert names(cli(fs, kinds=("standards", "STD")).data) == ["always-on"]
    assert code(cli(fs, kinds=("widget",))) == ["content-kinds.unknown-kind"]
    assert code(cli(fs, kinds=("role",))) == [
        "mcp-context-serving.invalid-argument"
    ]
    assert code(cli(fs, profiles=("marketing",))) == [
        "mcp-context-serving.unknown-profile"
    ]


@pytest.mark.req("PK-MCP-031", "PK-PROD-007")
def test_identical_bytes_over_shuffled_input_and_repeats() -> None:
    docs = repos.governed_docs()
    want = None
    for seed in range(6):
        random.Random(seed).shuffle(docs)
        fs = repos.repo(*docs, toml=repos.GOVERNED_TOML)
        for _ in range(2):
            done = cli(fs, task="triage a new ticket support", level=1)
            got = jcs.canonical_bytes(done.data)
            want = want or got
            assert got == want


def test_invalid_items_are_reference_entries_without_diagnostics() -> None:
    broken = repos.standard("broken", labels={"topic": "ticket"})
    del broken["spec"]["title"]
    done = cli(repos.governed(broken), task="ticket", profiles=("service",))
    assert done.diagnostics == ()
    entry = next(e for e in done.data["items"] if e["ref"]["name"] == "broken")
    assert entry["trust"] == "reference"
    assert entry["status"]["validation"] == {"outcome": "invalid"}
    assert entry["basis"] == [{"type": "label", "value": "topic=ticket"}]
    assert "spec" not in entry["item"]
    CONTEXT.validate(done.data)
