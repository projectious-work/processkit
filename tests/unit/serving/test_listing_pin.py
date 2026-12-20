"""Listing under a pin, resources, prompts, explain, and health
(WP3-05, WP3-08)."""

from __future__ import annotations

import json

import pytest

from fakes import repos
from fakes.context import Serving, services
from processkit.core.kernel import jcs
from processkit.core.operations.resources import Refused

S = services()
B = "https://schemas.projectious.work/processkit/v1/mcp-context-serving/"
LIST = S.schemas.validator(B + "list-result.schema.json")
EXPLAIN = S.schemas.validator(B + "explain-result.schema.json")
HEALTH = S.schemas.validator(B + "health-report.schema.json")
UPSTREAM = (
    '\n[[upstream]]\nname = "company"\n'
    'source = "https://git.example/gov.git"\nref = "main"\n'
)


def names(data) -> list[str]:
    return [entry["ref"]["name"] for entry in data["items"]]


def many(count: int) -> list[dict]:
    return [
        repos.standard(f"rule-{index:03d}", labels={}) for index in range(count)
    ]


def code(done) -> str:
    (made,) = done.diagnostics
    assert done.data is None
    return made.code


@pytest.mark.req("PK-MCP-052", "PK-MCP-072", "PK-MCP-073")
def test_list_under_a_pin() -> None:
    served = Serving(repos.governed(), pinned=("service",))
    plain = served.call("list", kind="Standard")
    LIST.validate(plain.data)
    assert names(plain.data) == ["always-on", "release-rules"]
    pinned = plain.data["excluded"]["pinned"]
    assert pinned["count"] == 1 and pinned["listed"] is False
    assert plain.data["excluded"]["items"] == []
    first = served.call("list", kind="Standard", excluded=True, limit=2)
    LIST.validate(first.data)
    assert names(first.data) == ["always-on"]
    assert first.data["excluded"]["items"] == [
        {
            "ref": {
                "kind": "Standard",
                "namespace": "root",
                "name": "doc-style",
            },
            "reason": "pinned-profile",
        }
    ]
    assert first.data["excluded"]["pinned"]["listed"] is True
    second = served.call(
        "list",
        kind="Standard",
        excluded=True,
        limit=2,
        cursor=first.data["nextCursor"],
    )
    assert names(second.data) == ["release-rules"]
    assert second.data["excluded"]["items"] == []
    assert second.data["excluded"]["pinned"]["count"] == 1
    assert second.data["nextCursor"] is None
    unpinned = Serving(repos.governed()).call("list", kind="Standard")
    assert unpinned.data["excluded"] == {"items": []}
    assert unpinned.data["cacheKey"] != plain.data["cacheKey"]
    hidden = Serving(
        repos.governed(),
        pinned=("service",),
        hidden=(("Standard", "root", "doc-style"),),
    ).call("list", kind="Standard", excluded=True)
    assert hidden.data["excluded"]["pinned"]["count"] == 0
    assert "doc-style" not in json.dumps(hidden.data)


@pytest.mark.req("PK-MCP-049", "PK-MCP-050", "PK-MCP-062", "PK-MCP-063")
def test_journey_7_pagination() -> None:
    fs = repos.governed(*many(247))
    served = Serving(fs)

    def walk(limits):
        pages, cursor, index = [], None, 0
        while True:
            given = {"kind": "Standard"}
            if cursor:
                given["cursor"] = cursor
            limit = limits[min(index, len(limits) - 1)]
            if limit:
                given["limit"] = limit
            done = served.call("list", **given)
            assert done.diagnostics == ()
            LIST.validate(done.data)
            pages.append(done.data)
            cursor = done.data["nextCursor"]
            index += 1
            if cursor is None:
                return pages

    default = walk([None])
    assert [len(p["items"]) for p in default] == [50, 50, 50, 50, 50]
    everything = [n for p in default for n in names(p)]
    assert len(everything) == len(set(everything)) == 250
    assert everything == sorted(everything)
    again = walk([None])
    assert jcs.canonical_bytes(again) == jcs.canonical_bytes(default)
    mixed = walk([7, 9, 7])
    assert [n for p in mixed for n in names(p)] == everything
    assert len(mixed[1]["items"]) == 9 and len(mixed[0]["items"]) == 7
    cursor = default[0]["nextCursor"]
    invalid = "mcp-context-serving.invalid-argument"
    assert code(served.call("list", kind="Standard", limit=0)) == invalid
    assert code(served.call("list", kind="Standard", limit=201)) == invalid
    bad = "mcp-context-serving.cursor-invalid"
    assert code(served.call("list", kind="Skill", cursor=cursor)) == bad
    assert code(served.call("list", kind="Standard", cursor="abc")) == bad
    assert code(served.call("list", kind="Standard", cursor="!" * 600)) == bad
    served.git.commit = "c" * 40
    stale = served.call("list", kind="Standard", cursor=cursor)
    assert code(stale) == "mcp-context-serving.cursor-stale"
    small = Serving(fs, operator={"mcp.list-max-items": 20})
    assert len(small.call("list", kind="Standard").data["items"]) == 20
    assert code(small.call("list", kind="Standard", limit=21)) == invalid


@pytest.mark.req("PK-MCP-021", "PK-CONT-019", "PK-MODEL-045")
def test_tool_arguments_are_exact_and_selectors_shared() -> None:
    served = Serving(repos.governed())
    assert code(served.call("list", kind="standards")) == (
        "content-kinds.unknown-kind"
    )
    assert code(served.call("get", kind="standard", name="always-on")) == (
        "content-kinds.unknown-kind"
    )
    assert code(served.call("get", kind="Standard", name="Bad Name")) == (
        "mcp-context-serving.item-not-found"
    )
    assert code(
        served.call("get", kind="Standard", name="always-on", namespace="No")
    ) == ("mcp-context-serving.item-not-found")
    assert code(served.call("list", kind="Standard", selector="a==")) == (
        "ontology.invalid-selector"
    )
    picked = served.call(
        "list", kind="ProcessSpecification", selector="area=support"
    )
    assert names(picked.data) == ["ticket-handling"]
    assert names(served.call("list", kind="Standard", namespace="x").data) == []
    assert code(served.call("ontology", concept="policy")) == (
        "ontology.unknown-concept"
    )
    assert served.call("ontology", concept="Policy").data["name"] == "Policy"
    assert "concepts" in served.call("ontology").data
    level = served.call("get", kind="Standard", name="always-on", level=3)
    assert code(level) == "mcp-context-serving.invalid-argument"
    assert level.diagnostics[0].next_action == "fix-invocation"
    section = served.call(
        "get", kind="Standard", name="always-on", level=0, section="x"
    )
    assert code(section) == "mcp-context-serving.invalid-argument"


@pytest.mark.req("PK-MCP-065")
def test_explain_within_pin() -> None:
    fs = repos.governed()
    unpinned = Serving(fs).call(
        "explain", kind="Standard", name="release-rules"
    )
    EXPLAIN.validate(unpinned.data)
    assert unpinned.data["applicability"] == {
        "alwaysOn": False,
        "profiles": ["service"],
        "labels": {},
        "triggers": ["release checklist"],
        "withinPin": None,
    }
    assert "references" in unpinned.data["item"]["status"]
    pinned = Serving(fs, pinned=("service",))
    inside = pinned.call("explain", kind="Standard", name="release-rules")
    outside = pinned.call("explain", kind="Standard", name="doc-style")
    assert inside.data["applicability"]["withinPin"] is True
    assert outside.data["applicability"]["withinPin"] is False
    always = pinned.call("explain", kind="Standard", name="always-on")
    assert always.data["applicability"]["alwaysOn"] is True


@pytest.mark.req("PK-MCP-023", "PK-MCP-067")
def test_resources() -> None:
    served = Serving(repos.governed())
    session = served.session
    rows, following = session.resources_list(served.request())
    assert following is None
    assert [row["uri"] for row in rows] == [
        "processkit:health",
        "processkit://root/Standard/always-on",
        "processkit://root/Standard/doc-style",
        "processkit://root/Standard/release-rules",
        "processkit://root/ProcessSpecification/ticket-handling",
        "processkit://root/Skill/triage-ticket",
        "processkit://root/MCPServer/issue-tracker",
        "processkit://root/Role/triager",
    ]
    rule = rows[3]
    assert rule == {
        "uri": "processkit://root/Standard/release-rules",
        "name": "Standard/root/release-rules",
        "title": "Release rules",
        "description": "How to release.",
        "mimeType": "application/json",
    }
    text = session.resource_read(served.request(), rule["uri"])
    got = served.call("get", kind="Standard", name="release-rules", level=1)
    assert text.encode() == jcs.canonical_bytes(got.data)
    assert json.loads(text)["disclosure"]["level"] == 1
    pinned = Serving(repos.governed(), pinned=("service",))
    uris = [
        r["uri"] for r in pinned.session.resources_list(pinned.request())[0]
    ]
    assert "processkit://root/Standard/doc-style" not in uris
    # A pin limits listing, not reading.
    assert pinned.session.resource_read(
        pinned.request(), "processkit://root/Standard/doc-style"
    )


@pytest.mark.req("PK-MCP-067", "PK-ACC-023")
def test_resource_failures_are_identical_for_missing_and_hidden() -> None:
    hidden = Serving(
        repos.governed(), hidden=(("Standard", "root", "doc-style"),)
    )
    plain = Serving(repos.governed())

    def refusal(served, uri) -> dict:
        with pytest.raises(Refused) as caught:
            served.session.resource_read(served.request(), uri)
        return caught.value.diagnostic.to_json()

    target = "processkit://root/Standard/doc-style"
    missing = refusal(plain, "processkit://root/Standard/no-such")
    assert missing["code"] == "mcp-context-serving.item-not-found"
    forbidden = refusal(hidden, target)
    assert forbidden == {
        **missing,
        "message": missing["message"].replace("no-such", "doc-style"),
    }
    for uri in (
        "processkit://root/standard/always-on",
        "processkit://root/Standard/always-on/extra",
        "processkit://root/Standard/always%2Don",
        "processkit://root/Standard/always-on?x=1",
        "processkit://root/Standard/../always-on",
        "processkit://root/Widget/always-on",
        "processkit:other",
        "https://example.invalid/x",
        "",
        5,
        None,
        "processkit://root/Standard/" + "a" * 5000,
    ):
        made = refusal(plain, uri)
        assert made["code"] == "mcp-context-serving.item-not-found", uri
        assert len(json.dumps(made)) < 600
    rows, _ = hidden.session.resources_list(hidden.request())
    assert target not in [row["uri"] for row in rows]


@pytest.mark.req("PK-MCP-063", "PK-MCP-067")
def test_resource_and_prompt_pages() -> None:
    served = Serving(repos.governed(*many(120)))
    session = served.session
    seen, cursor, pages = [], None, 0
    while True:
        rows, cursor = session.resources_list(served.request(), cursor)
        if pages == 0:
            # The health resource counts against its page (IL3-06).
            assert rows[0]["uri"] == "processkit:health" and len(rows) == 50
        seen += [row["uri"] for row in rows]
        pages += 1
        if cursor is None:
            break
    assert pages == 3 and len(seen) == len(set(seen)) == 128
    first, token = session.resources_list(served.request())
    for bad in ("abc", 5, "!"):
        with pytest.raises(Refused) as caught:
            session.resources_list(served.request(), bad)
        assert caught.value.diagnostic.code == (
            "mcp-context-serving.cursor-invalid"
        )
    with pytest.raises(Refused) as caught:
        session.prompts_list(served.request(), token)
    assert caught.value.diagnostic.code == "mcp-context-serving.cursor-invalid"
    served.git.commit = "d" * 40
    with pytest.raises(Refused) as caught:
        session.resources_list(served.request(), token)
    assert caught.value.diagnostic.code == "mcp-context-serving.cursor-stale"


@pytest.mark.req("PK-MCP-068")
def test_prompts() -> None:
    team = repos.skill("deploy", namespace="team", labels={})
    served = Serving(repos.governed(repos.container("team"), team))
    session = served.session
    rows, following = session.prompts_list(served.request())
    assert following is None
    assert rows == [
        {
            "name": "ProcessSpecification/ticket-handling",
            "arguments": [],
            "description": "How tickets are handled.",
        },
        {
            "name": "Skill/triage-ticket",
            "arguments": [],
            "description": "Sort a ticket.",
        },
        {
            "name": "Skill/team/deploy",
            "arguments": [],
            "description": team["spec"]["summary"],
        },
    ]
    description, text = session.prompt_get(
        served.request(), "Skill/triage-ticket"
    )
    assert description == "Sort a ticket."
    assert text == session.resource_read(
        served.request(), "processkit://root/Skill/triage-ticket"
    )
    _, deep = session.prompt_get(served.request(), "Skill/team/deploy")
    assert json.loads(deep)["metadata"]["namespace"] == "team"
    for name in (
        "Standard/always-on",
        "Skill/missing",
        "Skill/root/triage-ticket",
        "skill/triage-ticket",
        "Skill",
        7,
    ):
        with pytest.raises(Refused) as caught:
            session.prompt_get(served.request(), name)
        assert caught.value.diagnostic.code == (
            "mcp-context-serving.item-not-found"
        )
    pinned = Serving(
        repos.governed(
            repos.skill(
                "docs-only",
                labels={},
                applicability={"profiles": ["documentation"]},
            )
        ),
        pinned=("service",),
    )
    listed = [
        p["name"] for p in pinned.session.prompts_list(pinned.request())[0]
    ]
    assert listed == [
        "ProcessSpecification/ticket-handling",
        "Skill/triage-ticket",
    ]


# -- health (WP3-08) --------------------------------------------------


def outcomes(report) -> list[tuple]:
    return [(c["id"], c["outcome"], c.get("code")) for c in report["checks"]]


def health(served) -> dict:
    report = served.session.health(served.request())
    HEALTH.validate(report)
    assert [c["id"] for c in report["checks"]] == [
        "working-copy",
        "project-configuration",
        "lock",
        "upstreams-fetched",
        "content",
    ]
    assert [c["effect"] for c in report["checks"]] == ["blocked"] * 4 + [
        "degraded"
    ]
    return report


@pytest.mark.req("PK-MCP-046", "PK-MCP-047", "PK-MCP-088", "PK-MCP-089")
def test_journey_10_health_variants() -> None:
    healthy = health(Serving(repos.governed()))
    assert healthy["state"] == "healthy"
    assert all(c["outcome"] == "passed" for c in healthy["checks"])
    # (b) a locked upstream that is not in the local cache.
    from fakes.inheritance import company, toml
    from processkit.core.inheritance.lockfile import Lock, serialize

    base = company()
    unfetched = repos.governed(
        toml=toml(upstreams=[("company", base.source, "v1.0.0")])
    )
    lock = Lock.of([base.entry("company", "v1.0.0")])
    unfetched.put("/repo/processkit.lock", serialize(lock))
    upstream = health(Serving(unfetched))
    assert upstream["state"] == "blocked"
    assert outcomes(upstream)[2:] == [
        ("lock", "passed", None),
        ("upstreams-fetched", "failed", "cli.upstream-not-fetched"),
        ("content", "unavailable", None),
    ]
    # (c) the working copy is removed after start.
    served = Serving(repos.governed())
    health(served)
    served.git.top = None
    gone = health(served)
    assert gone["state"] == "blocked"
    assert outcomes(gone) == [
        ("working-copy", "failed", "storage.not-a-working-copy"),
        ("project-configuration", "unavailable", None),
        ("lock", "unavailable", None),
        ("upstreams-fetched", "unavailable", None),
        ("content", "unavailable", None),
    ]
    blocked = served.call("get_context", task="ticket")
    assert blocked.data is None and blocked.generation is None
    assert blocked.revision is None
    assert [d.code for d in blocked.diagnostics] == [
        "storage.not-a-working-copy"
    ]
    assert served.session.resources_list(served.request())[0] == [
        {
            "uri": "processkit:health",
            "name": "health",
            "title": "Server health",
            "description": "Health state and checks of this server.",
            "mimeType": "application/json",
        }
    ]
    # (d) one invalid Standard.
    broken = repos.standard("secret-marker-item", labels={})
    del broken["spec"]["title"]
    degraded = health(Serving(repos.governed(broken, *many(31))))
    assert degraded["state"] == "degraded"
    assert outcomes(degraded)[-1][:2] == ("content", "failed")
    assert outcomes(degraded)[-1][2].count(".") == 1
    text = json.dumps(degraded)
    assert "secret-marker-item" not in text and "rule-0" not in text
    assert "38" not in text and "37" not in text and "31" not in text


@pytest.mark.req("PK-MCP-047", "PK-MCP-089")
def test_each_blocking_check_and_the_lock_file() -> None:
    fs = repos.governed()
    fs.put("/repo/processkit.toml", "schema-version = 1\nnope = 1\n")
    config = health(Serving(fs))
    assert config["state"] == "blocked"
    assert outcomes(config)[:3] == [
        ("working-copy", "passed", None),
        ("project-configuration", "failed", "cli.config-unknown-key"),
        ("lock", "unavailable", None),
    ]
    # Before PK1-P4 a lock file is not evaluated (amendment F-14).
    locked = repos.governed()
    from processkit.core.inheritance.lockfile import Lock, serialize

    locked.put("/repo/processkit.lock", serialize(Lock()))
    lock = health(Serving(locked))
    assert lock["state"] == "healthy"
    # Since PK1-P4 the lock is evaluated: a file that is not a lock
    # fails the check, and the checks after it are unavailable.
    locked.put("/repo/processkit.lock", "{}\n")
    served = Serving(locked)
    unknown = health(served)
    assert unknown["state"] == "blocked"
    assert outcomes(unknown)[2:] == [
        ("lock", "failed", "inheritance.lock-invalid"),
        ("upstreams-fetched", "unavailable", None),
        ("content", "unavailable", None),
    ]
    text = served.session.resource_read(served.request(), "processkit:health")
    assert json.loads(text) == unknown
    assert text.encode() == jcs.canonical_bytes(unknown)
