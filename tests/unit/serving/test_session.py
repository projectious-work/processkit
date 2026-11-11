"""The serving session and the result cache (WP3-06)."""

from __future__ import annotations

import hashlib
import json
import threading

import pytest

from fakes import repos
from fakes.context import Serving, services
from processkit.core.kernel import jcs
from processkit.core.kernel.result import OperationResult
from processkit.core.serving.cache import ResultCache

S = services()
HIT = "mcp-context-serving.cache-hit"
MISS = "mcp-context-serving.cache-miss"
RULE = "/repo/context/standards/release-rules.json"
STEP_1 = {"task": "triage a new ticket", "profiles": ["service"], "level": 1}
B = "https://schemas.projectious.work/processkit/v1/"
LOG = S.schemas.validator(B + "cli/log-record.schema.json")


def render(done: OperationResult) -> bytes:
    return jcs.canonical_bytes(
        {
            "revision": done.revision,
            "generation": done.generation,
            "data": done.data,
            "diagnostics": [d.to_json() for d in done.diagnostics],
        }
    )


def edit(fs, old: str, new: str) -> None:
    fs.put(RULE, fs.files[RULE].decode().replace(old, new))


@pytest.mark.req(
    "PK-MCP-031", "PK-MCP-032", "PK-MCP-033", "PK-MCP-086", "PK-MCP-078"
)
def test_journey_2_cache_hit_and_invalidation() -> None:
    fs = repos.governed()
    served = Serving(fs)
    first = served.call("get_context", **STEP_1)
    second = served.call("get_context", **STEP_1)
    third = served.call(
        "get_context",
        task="  Ticket NEW a triage!",
        profiles=["service", "service"],
        level=1,
    )
    assert render(first) == render(second) == render(third)
    key = first.data["cacheKey"]
    assert served.events() == [
        (MISS, {"tool": "get_context", "cacheKey": key}),
        (HIT, {"tool": "get_context", "cacheKey": key}),
        (HIT, {"tool": "get_context", "cacheKey": key}),
    ]
    for record in served.log.records:
        LOG.validate(record)
        assert record["level"] == "info"
        assert "ticket" not in json.dumps(record)
    assert "cache" not in json.dumps(first.data).replace("cacheKey", "")
    # A new session (a restart) gives the same bytes for equal inputs.
    restarted = Serving(repos.governed()).call("get_context", **STEP_1)
    assert render(restarted) == render(first)
    seen = {key}

    def fresh(done) -> None:
        assert done.data["cacheKey"] not in seen
        seen.add(done.data["cacheKey"])
        assert served.events()[-1][0] == MISS

    edit(fs, "How to release.", "How to release well.")
    served.git.commit = "b" * 40
    changed = served.call("get_context", **STEP_1)
    fresh(changed)
    assert changed.revision["commit"] == "b" * 40
    assert "How to release well." in json.dumps(changed.data)
    fs.put("/repo/processkit.lock", "pin one\n")
    locked = served.call("get_context", **STEP_1)
    fresh(locked)
    assert locked.generation != changed.generation
    fresh(served.call("get_context", **{**STEP_1, "level": 0}))
    for given in (
        {**STEP_1, "task": "triage a ticket"},
        {**STEP_1, "profiles": ["documentation"]},
        {**STEP_1, "paths": ["context"]},
        {**STEP_1, "kinds": ["Standard"]},
        {**STEP_1, "excluded": True},
    ):
        fresh(served.call("get_context", **given))
    assert len(served.session.cache) == 7


@pytest.mark.req("PK-MCP-079", "PK-MCP-080", "PK-MCP-056")
def test_the_cache_key_is_recomputed_from_file_digests() -> None:
    fs = repos.governed()
    served = Serving(fs, pinned=("service",))
    done = served.call("get_context", **STEP_1)

    def sha(data: bytes) -> str:
        return "sha256:" + hashlib.sha256(data).hexdigest()

    snapshot = served.request().state.snapshot
    rows = []
    for item in snapshot.served():
        pairs = sorted(
            [path, sha(fs.files["/repo/" + path])] for path in item.file_digests
        )
        digest = sha(jcs.canonical_bytes(pairs))
        rows.append([item.kind, item.namespace, item.name, digest])
    generation = sha(
        jcs.canonical_bytes(
            {
                "revision": {"commit": "a" * 40, "uncommitted": False},
                "configDigest": sha(fs.files["/repo/processkit.toml"]),
                "lockDigest": None,
                "items": sorted(rows),
            }
        )
    )
    assert done.generation == generation
    access = sorted(
        [verb, item.kind, item.namespace, item.name]
        for item in snapshot.served()
        for verb in ("get", "list")
    )
    preimage = {
        "apiVersion": "mcp.processkit.projectious.work/v1",
        "release": S.release["release"],
        "tool": "get_context",
        "arguments": {
            "task": ["a", "new", "ticket", "triage"],
            "profiles": ["service"],
            "level": 1,
            "excluded": False,
            "pinnedProfiles": ["service"],
        },
        "generation": generation,
        "accessSetDigest": sha(jcs.canonical_bytes(access)),
    }
    assert done.data["cacheKey"] == sha(jcs.canonical_bytes(preimage))
    # The access set and the pin are inputs of the key.
    other = Serving(
        repos.governed(), pinned=("service",),
        hidden=(("Role", "root", "triager"),),
    ).call("get_context", **STEP_1)  # fmt: skip
    assert other.data["cacheKey"] != done.data["cacheKey"]
    unpinned = Serving(repos.governed()).call("get_context", **STEP_1)
    assert unpinned.data["cacheKey"] != done.data["cacheKey"]
    fs.put("/repo/processkit.lock", "x\n")
    locked = served.call("get_context", **STEP_1)
    assert locked.generation != generation


@pytest.mark.req("PK-MCP-030", "PK-MCP-080")
def test_one_access_set_per_request_and_closed_inputs() -> None:
    cases = [
        ("get_context", {"task": "ticket", "profiles": ["service"]}),
        ("list", {"kind": "Standard"}),
        ("get", {"kind": "Standard", "name": "always-on"}),
        ("explain", {"kind": "Skill", "name": "triage-ticket"}),
        ("validate", {"kind": "Standard", "content": "{}"}),
        ("ontology", {}),
        ("ontology", {"concept": "Policy"}),
        ("get", {"kind": "Standard", "name": "missing"}),
    ]
    enabled = Serving(repos.governed())
    disabled = Serving(repos.governed(), cache=ResultCache(enabled=False))
    for tool, given in cases:
        before = enabled.access.calls
        one = enabled.call(tool, **given)
        assert enabled.access.calls == before + 1, tool
        two = enabled.call(tool, **given)
        off = disabled.call(tool, **given)
        again = disabled.call(tool, **given)
        assert render(one) == render(two) == render(off) == render(again), tool
    events = [event for event, _ in enabled.events()]
    assert events == [MISS, HIT, MISS, HIT]
    assert [e for e, _ in disabled.events()] == [MISS] * 4
    assert len(disabled.session.cache) == 0
    # The clock is no input: a year later nothing changes.
    late = Serving(repos.governed())
    late.base.clock.now_utc = lambda: "2027-11-11T00:00:00.000000Z"
    for tool, given in cases:
        assert render(late.call(tool, **given)) == render(
            enabled.call(tool, **given)
        )
    assert [p.to_json() for p in enabled.access.principals[:1]] == [
        {"user": "tester", "groups": [], "authenticator": "local"}
    ]


@pytest.mark.req("PK-MCP-032", "PK-ARCH-014")
def test_cache_bounds_and_generations() -> None:
    def value(size: int) -> OperationResult:
        return OperationResult("get", data={"x": "y" * size}, generation="g")

    cache = ResultCache(max_entries=3, max_bytes=1000)
    cache.retain("g", "s")
    for name in "abc":
        cache.put(name, "s", value(10))
    assert cache.get("a", "s") is not None
    cache.put("d", "s", value(10))
    assert cache.get("b", "s") is None and len(cache) == 3
    cache.put("big", "s", value(900))
    assert cache.size <= 1000 and cache.get("big", "s") is not None
    cache.put("huge", "s", value(2000))
    assert cache.get("huge", "s") is None
    assert cache.get("big", "other") is None
    cache.put("stale", "other", value(1))
    assert cache.get("stale", "other") is None
    cache.retain("g", "s")
    assert len(cache) > 0
    cache.retain("g2", "s")
    assert len(cache) == 0 and cache.size == 0
    served = Serving(repos.governed())
    served.call("list", kind="Standard")
    assert len(served.session.cache) == 1
    served.probe.touched[RULE] = 1
    served.call("list", kind="Standard")
    assert [e for e, _ in served.events()] == [MISS, HIT]
    served.git.commit = "e" * 40
    served.request()
    assert len(served.session.cache) == 0
    assert not served.fs.written
    assert "/repo/.processkit" not in served.fs.dirs


@pytest.mark.req("PK-MCP-041", "PK-MCP-031")
def test_concurrent_equal_calls_give_equal_bytes() -> None:
    served = Serving(repos.governed())
    out: list[bytes] = []
    lock = threading.Lock()

    def work(index: int) -> None:
        rc = served.session.request(served.principal, f"c-{index}", None)
        made = render(served.session.call(rc, "get_context", dict(STEP_1)))
        with lock:
            out.append(made)

    threads = [threading.Thread(target=work, args=(i,)) for i in range(8)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(10)
    assert len(out) == 8 and len(set(out)) == 1
    assert served.manager.loads == 1
    ids = {record["correlationId"] for record in served.log.records}
    assert ids == {f"c-{i}" for i in range(8)}


def test_a_defect_inside_a_tool_is_a_tool_result() -> None:
    served = Serving(repos.governed())

    def broken(*args, **kwargs):
        raise RuntimeError("secret detail")

    served.backend._schemas = {"get": None}
    done = served.call("get", kind="Standard", name="always-on")
    assert [d.code for d in done.diagnostics] == ["cli.internal-error"]
    assert "secret" not in done.diagnostics[0].message
    assert done.data is None
