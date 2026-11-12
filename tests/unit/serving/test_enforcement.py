"""Enforcement points with the real evaluator (WP5-07; plan section
4.9; PK-PROD-011, PK-ACC-017, -023, -024, -049; PK-MCP-044, -045,
-054, -091; review F-04, F-05, F-07, F-10).

Fixture: the common fixture of access-control@v1 ``journeys.md``."""

from __future__ import annotations

import base64
import copy
import json
from typing import Any

import pytest

from fakes import access as fixture
from fakes import repos
from fakes.access import ALICE, CI_BOT, Shared, grant, rule
from fakes.context import services
from processkit.core.kernel import jcs
from processkit.core.kernel.result import OperationResult
from processkit.core.operations.resources import Refused
from processkit.core.ports import Principal

S = services()
ENG = {"kind": "Standard", "namespace": "engineering", "name": "eng-std"}
SECRET = {**ENG, "name": "eng-secret"}
FIN = {"kind": "Standard", "namespace": "finance", "name": "fin-std"}
URI = "processkit://{namespace}/{kind}/{name}"
NOT_FOUND = "mcp-context-serving.item-not-found"


def render(done: Any) -> bytes:
    """Canonical bytes of a result of any surface."""
    if isinstance(done, OperationResult):
        done = {
            "revision": done.revision,
            "generation": done.generation,
            "data": done.data,
            "diagnostics": [made.to_json() for made in done.diagnostics],
        }
    return jcs.canonical_bytes(done)


def position(cursor: str) -> int:
    padded = cursor + "=" * (-len(cursor) % 4)
    return json.loads(base64.urlsafe_b64decode(padded))[2]


def masked(done: Any) -> bytes:
    """A result without the members that follow the generation: the
    generation, the cache key, and the cursor (its decoded position
    stays). Review F-04: nothing else is excluded from comparison."""
    if isinstance(done, OperationResult):
        data = copy.deepcopy(done.data)
        if isinstance(data, dict):
            if "cacheKey" in data:
                data["cacheKey"] = "K"
            if data.get("nextCursor"):
                data["nextCursor"] = position(data["nextCursor"])
        done = {
            "revision": done.revision,
            "data": data,
            "diagnostics": [made.to_json() for made in done.diagnostics],
        }
    elif isinstance(done, tuple) and len(done) == 2:
        rows, cursor = done
        if isinstance(cursor, str):
            done = (rows, position(cursor))
    return jcs.canonical_bytes(done)


def attempt(shared: Shared, principal: Principal, step: tuple) -> Any:
    try:
        return shared.run(principal, step)
    except Refused as refused:
        return {"refused": refused.diagnostic.to_json()}


DRAFT = repos.dumps(
    fixture.standard(
        "draft-std",
        "engineering",
        "internal",
        references=[{"ref": "Standard/engineering/eng-secret", "title": "S"}],
    )
)
SURFACES: list[tuple] = [
    ("call", "list", {"kind": "Standard"}),
    ("call", "list", {"kind": "Standard", "limit": 1}),
    ("call", "list", {"kind": "Standard", "namespace": "engineering"}),
    ("call", "list", {"kind": "Standard", "namespace": "finance"}),
    ("call", "list", {"kind": "Standard", "namespace": "nope"}),
    (
        "call",
        "list",
        {"kind": "Standard", "selector": "sensitivity=confidential"},
    ),
    ("call", "list", {"kind": "Standard", "selector": "sensitivity=nothing"}),
    ("call", "list", {"kind": "Standard", "excluded": True}),
    ("call", "list", {"kind": "Skill"}),
    ("call", "list", {"kind": "Container"}),
    ("call", "list", {"kind": "Role"}),
    ("call", "list", {"kind": "Binding"}),
    ("call", "list", {"kind": "Widget"}),
    ("call", "get", ENG),
    ("call", "get", {**ENG, "level": 0}),
    ("call", "get", SECRET),
    ("call", "get", FIN),
    ("call", "get", {**ENG, "name": "aa-secret"}),
    ("call", "get", {**ENG, "name": "nope"}),
    ("call", "get", {"kind": "Container", "name": "finance"}),
    (
        "call",
        "get",
        {"kind": "Widget", "name": "w-1", "namespace": "engineering"},
    ),
    ("call", "explain", ENG),
    ("call", "explain", SECRET),
    ("call", "get_context", {}),
    ("call", "get_context", {"task": "title secret confidential", "level": 1}),
    ("call", "get_context", {"kinds": ["Standard"], "excluded": True}),
    ("call", "ontology", {}),
    ("call", "ontology", {"concept": "Incident"}),
    ("call", "ontology", {"concept": "Standard"}),
    ("call", "validate", {"kind": "Standard", "content": DRAFT}),
    ("briefing",),
    ("resources_list", None),
    ("resource_read", URI.format(**ENG)),
    ("resource_read", URI.format(**SECRET)),
    ("resource_read", URI.format(**FIN)),
    ("resource_read", "processkit://engineering/Widget/w-1"),
    ("resource_read", "processkit:health"),
    ("prompts_list", None),
    ("prompt_get", "Skill/engineering/secret-skill"),
    ("prompt_get", "Skill/engineering/nope"),
]

HEALTH_STEP = ("resource_read", "processkit:health")
EXTENSION = {
    "apiVersion": repos.API,
    "kind": "OntologyExtension",
    "metadata": {"name": "widgets"},
    "spec": {
        "namespace": "example.com",
        "namespaceOwner": "Example",
        "concepts": [
            {
                "name": "Incident",
                "class": "C",
                "side": "instance",
                "description": "An unplanned interruption of a service.",
                "parts": ["WorkItem", "Service"],
                "schema": {"type": "object"},
            }
        ],
        "contentKinds": [
            {
                "kind": "Widget",
                "plural": "widgets",
                "shortName": "wdg",
                "concept": "Specification",
                "schema": {"type": "object"},
            }
        ],
    },
}


def variants() -> dict[str, Any]:
    """Snapshots that differ from the common fixture only in items
    principal A cannot read."""
    secret = fixture.standard("eng-secret", "engineering", "confidential")
    changed = copy.deepcopy(secret)
    changed["spec"]["title"] = "Another secret title"
    changed["spec"]["summary"] = "Entirely different words."
    changed["metadata"]["labels"]["area"] = "zzz"
    invalid = copy.deepcopy(secret)
    del invalid["spec"]["title"]
    fin = fixture.standard("fin-std", "finance", None)
    fin["spec"]["title"] = "Finance, rewritten"
    fin["metadata"]["labels"] = {"sensitivity": "confidential", "team": "f"}
    return {
        "content": fixture.common(replace={"eng-secret": changed}),
        "invalid": fixture.common(replace={"eng-secret": invalid}),
        "sorts-first": fixture.common(
            fixture.standard("aa-secret", "engineering", "confidential"),
            fixture.standard("aa-fin", "finance", "internal"),
        ),
        "other-target": fixture.common(replace={"fin-std": fin}),
        "other-kinds": fixture.common(
            repos.skill(
                "secret-skill",
                "engineering",
                {"sensitivity": "confidential"},
                title="Secret skill",
            ),
            repos.mcp_server("eng-server", "engineering", {}),
            repos.process("fin-process", "finance", {}),
            repos.container("legal", "company"),
            fixture.standard("legal-std", "legal", "internal"),
        ),
        "rules-of-others": fixture.common(
            fixture.access_role("auditor", rule(fixture.KINDS)),
            grant("auditor-reads", ("User", "zed"), "auditor", "root"),
            grant("zed-eng", ("Group", "zeds"), "standards-reader", "finance"),
        ),
    }


@pytest.mark.req("PK-PROD-011", "PK-ACC-023", "PK-ACC-024", "PK-TEST-006")
@pytest.mark.parametrize("name", sorted(variants()))
def test_differential_oracle(name: str) -> None:
    """Review F-04, mask-free oracle: two snapshots that differ only
    in unreadable items give byte-identical results for the same
    principal, apart from the generation and what embeds it."""
    base = Shared(fixture.common())
    other = Shared(variants()[name])
    first = base.call(ALICE, "list", kind="Standard")
    second = other.call(ALICE, "list", kind="Standard")
    assert first.generation != second.generation, "the snapshots are equal"
    for step in SURFACES:
        if step == HEALTH_STEP:
            # Recorded residual (review F-10, N-34): the health state
            # is that of the whole served set for every caller, so an
            # invalid unreadable item degrades it.
            continue
        expected = masked(attempt(base, ALICE, step))
        found = masked(attempt(other, ALICE, step))
        assert found == expected, step
        # A second, warm request gives the same bytes again.
        assert masked(attempt(other, ALICE, step)) == expected, step


@pytest.mark.req("PK-PROD-011", "PK-ACC-023", "PK-TEST-006")
def test_differential_oracle_with_an_unreadable_extension() -> None:
    """Baseline N-19: an OntologyExtension the principal may not get,
    and an item of its kind, change nothing."""
    widget = {
        "apiVersion": repos.API,
        "kind": "Widget",
        "metadata": {"name": "w-1", "namespace": "engineering"},
        "spec": {},
    }
    plain = fixture.common()
    extended = fixture.common(
        EXTENSION,
        files={"context/extensions/Widget/w-1.json": widget},
    )
    assert fixture.snapshot(extended).find("Widget", "engineering", "w-1")
    base, other = Shared(plain), Shared(extended)
    for step in SURFACES:
        assert masked(attempt(other, ALICE, step)) == masked(
            attempt(base, ALICE, step)
        ), step
    # A principal that may get the extension and the item sees both.
    reader = fixture.access_role(
        "widget-reader", rule(["OntologyExtension", "Widget"])
    )
    visible = fixture.common(
        EXTENSION,
        reader,
        grant("dora-widgets", ("User", "dora"), "widget-reader", "root"),
        files={"context/extensions/Widget/w-1.json": widget},
    )
    dora = Principal("dora", (), "oidc")
    shared = Shared(visible)
    listed = shared.call(dora, "list", kind="Widget", namespace="engineering")
    assert [row["ref"]["name"] for row in listed.data["items"]] == ["w-1"]
    explained = shared.call(dora, "ontology", concept="Incident")
    assert explained.data["extension"] == "OntologyExtension/widgets"
    unknown = shared.call(ALICE, "ontology", concept="Incident")
    assert [made.code for made in unknown.diagnostics] == [
        "ontology.unknown-concept"
    ]
    hidden = shared.call(ALICE, "list", kind="Widget")
    assert [made.code for made in hidden.diagnostics] == [
        "content-kinds.unknown-kind"
    ]
    concepts = shared.call(ALICE, "ontology").data["concepts"]
    assert "Incident" not in {entry["name"] for entry in concepts}
    seen = shared.call(dora, "ontology").data["concepts"]
    assert "Incident" in {entry["name"] for entry in seen}
    rows, _ = shared.run(ALICE, ("resources_list", None))
    assert all("Widget" not in row["uri"] for row in rows)


@pytest.mark.req("PK-PROD-011", "PK-ACC-023", "PK-MCP-041", "PK-TEST-006")
def test_warm_cache_isolation_of_two_principals() -> None:
    """Review F-07: two principals with different access sets
    alternate the same requests against a warm cache; each result
    equals the cold result of that principal."""
    cold = {
        principal.user: [
            render(attempt(Shared(fixture.common()), principal, step))
            for step in SURFACES
        ]
        for principal in (ALICE, CI_BOT)
    }
    assert cold["alice"] != cold["ci-bot"]
    warm = Shared(fixture.common())
    for _ in range(3):
        for index, step in enumerate(SURFACES):
            for principal in (ALICE, CI_BOT, ALICE):
                found = render(attempt(warm, principal, step))
                assert found == cold[principal.user][index], (step, principal)
    assert len(warm.session.cache) > 0
    assert warm.policy.builds == 1


@pytest.mark.req("PK-PROD-011", "PK-ACC-023", "PK-MCP-045")
def test_reduced_repository_oracle() -> None:
    """Review F-04, defined oracle: principal A's results equal those
    of a repository without the items A cannot read with the verb of
    the operation, Containers, Roles, and Bindings kept. Excluded from
    comparison: the generation, the cache key, and the cursor string
    (the decoded position is compared). The reference of baseline N-17
    is left out of this fixture and checked on its own below."""
    eng = fixture.standard("eng-std", "engineering", "internal")
    full = fixture.common(
        fixture.standard("aa-secret", "engineering", "confidential"),
        replace={"eng-std": eng},
    )
    reduced = repos.repo(
        *(doc for doc in fixture.common_docs() if doc["kind"] != "Standard"),
        eng,
    )
    whole, part = Shared(full), Shared(reduced)
    for step in SURFACES:
        if step[0] == "call" and step[1] == "validate":
            continue
        assert masked(attempt(whole, ALICE, step)) == masked(
            attempt(part, ALICE, step)
        ), step


@pytest.mark.req("PK-PROD-011", "PK-ACC-021", "PK-ACC-023", "PK-ACC-024")
def test_journey_1_two_principals_get_filtered_results() -> None:
    shared = Shared(fixture.common())

    def names(done) -> list[str]:
        return [row["ref"]["name"] for row in done.data["items"]]

    for tool in ("list", "get_context"):
        arguments = {"kind": "Standard"} if tool == "list" else {}
        assert names(shared.call(ALICE, tool, **arguments)) == ["eng-std"]
        assert names(shared.call(CI_BOT, tool, **arguments)) == [
            "eng-secret",
            "eng-std",
            "fin-std",
        ]
    listed = shared.call(ALICE, "list", kind="Standard")
    assert listed.data["nextCursor"] is None
    assert "secret" not in render(listed).decode()
    got = shared.call(ALICE, "get", **ENG)
    assert got.data["status"]["references"] == [
        {
            "pointer": "/spec/references/0/ref",
            "ref": "Standard/finance/fin-std",
            "resolved": False,
        }
    ]
    assert got.data["status"]["validation"]["outcome"] == "valid"
    assert "Title of fin-std" not in render(got).decode()
    resolved = shared.call(CI_BOT, "get", **ENG)
    assert resolved.data["status"]["references"][0]["resolved"] is True
    assert resolved.revision == got.revision
    for key in (SECRET, FIN):
        assert shared.call(CI_BOT, "get", **key).data is not None
    briefing = shared.run(ALICE, ("briefing",))
    assert "eng-std" in briefing and "secret" not in briefing
    assert "fin-std" not in briefing
    wide = shared.run(CI_BOT, ("briefing",))
    assert "eng-secret" in wide and "fin-std" in wide


@pytest.mark.req("PK-ACC-023", "PK-ACC-049")
def test_a_forbidden_get_equals_a_missing_get_apart_from_the_name() -> None:
    shared = Shared(fixture.common())

    def swap(done, name: str) -> bytes:
        return render(done).replace(name.encode(), b"NAME")

    missing = shared.call(ALICE, "get", **{**ENG, "name": "nope-nope"})
    forbidden = shared.call(ALICE, "get", **SECRET)
    assert [made.code for made in forbidden.diagnostics] == [NOT_FOUND]
    assert swap(forbidden, "eng-secret") == swap(missing, "nope-nope")
    for tool, more in (("get", {"level": 2, "section": "x"}), ("explain", {})):
        a = shared.call(ALICE, tool, **{**SECRET, **more})
        b = shared.call(ALICE, tool, **{**ENG, "name": "nope-nope", **more})
        assert swap(a, "eng-secret") == swap(b, "nope-nope")
    other = shared.call(ALICE, "get", **FIN)
    gone = shared.call(ALICE, "get", **{**FIN, "name": "nope-nope"})
    assert swap(other, "fin-std") == swap(gone, "nope-nope")

    def refused(uri: str) -> dict:
        with pytest.raises(Refused) as caught:
            shared.run(ALICE, ("resource_read", uri))
        return caught.value.diagnostic.to_json()

    a = json.dumps(refused(URI.format(**SECRET)))
    b = json.dumps(refused(URI.format(**{**ENG, "name": "nope-nope"})))
    assert a.replace("eng-secret", "NAME") == b.replace("nope-nope", "NAME")


@pytest.mark.req("PK-ACC-023")
def test_journey_6_pages_counts_and_selectors() -> None:
    fs = fixture.common(
        fixture.standard("aa-secret", "engineering", "confidential"),
        fixture.standard("bb-std", "engineering", "internal"),
    )
    shared = Shared(fs)
    first = shared.call(ALICE, "list", kind="Standard", limit=1)
    assert [row["ref"]["name"] for row in first.data["items"]] == ["bb-std"]
    cursor = first.data["nextCursor"]
    assert position(cursor) == 1
    second = shared.call(ALICE, "list", kind="Standard", limit=1, cursor=cursor)
    assert [row["ref"]["name"] for row in second.data["items"]] == ["eng-std"]
    assert second.data["nextCursor"] is None
    # A cursor belongs to one access set: another principal's cursor
    # and a forged position are invalid, never stale.
    theirs = shared.call(CI_BOT, "list", kind="Standard", limit=1)
    for bad in (theirs.data["nextCursor"], cursor[:-2] + "AA"):
        refused = shared.call(
            ALICE, "list", kind="Standard", limit=1, cursor=bad
        )
        assert [made.code for made in refused.diagnostics] == [
            "mcp-context-serving.cursor-invalid"
        ]
    only_forbidden = shared.call(
        ALICE, "list", kind="Standard", selector="sensitivity=confidential"
    )
    nothing = shared.call(
        ALICE, "list", kind="Standard", selector="sensitivity=absent"
    )
    assert only_forbidden.data["items"] == nothing.data["items"] == []

    def without_key(done) -> dict:
        return {k: v for k, v in done.data.items() if k != "cacheKey"}

    assert without_key(only_forbidden) == without_key(nothing)


@pytest.mark.req("PK-PROD-011", "PK-ACC-023")
def test_an_unreadable_namespace_equals_a_missing_one() -> None:
    """Review F-05 (N-32): for A, ``finance`` behaves exactly like a
    namespace that does not exist."""
    shared = Shared(fixture.common())

    def swap(done, name: str) -> bytes:
        return masked(done).replace(name.encode(), b"NS")

    for arguments in ({}, {"limit": 1}, {"selector": "sensitivity"}):
        finance = shared.call(
            ALICE, "list", kind="Standard", namespace="finance", **arguments
        )
        nope = shared.call(
            ALICE, "list", kind="Standard", namespace="nope", **arguments
        )
        assert finance.data["items"] == []
        assert swap(finance, "finance") == swap(nope, "nope")
    got = shared.call(
        ALICE, "get", kind="Standard", name="x", namespace="finance"
    )
    gone = shared.call(
        ALICE, "get", kind="Standard", name="x", namespace="nope"
    )
    assert swap(got, "finance") == swap(gone, "nope")
    container = shared.call(ALICE, "get", kind="Container", name="finance")
    absent = shared.call(ALICE, "get", kind="Container", name="nope")
    assert swap(container, "finance") == swap(absent, "nope")


@pytest.mark.req("PK-MCP-044", "PK-MCP-045", "PK-MCP-091")
def test_mcp_journey_6_excluded_items_respect_access() -> None:
    reader = fixture.access_role("all-standards", rule())
    narrow = fixture.access_role("one-standard", rule(names=["release-rules"]))
    fs = repos.governed(
        reader,
        narrow,
        grant("a-reads", ("User", "a"), "all-standards", "root"),
        grant("b-reads", ("User", "b"), "one-standard", "root"),
    )
    a, b = Principal("a", (), "oidc"), Principal("b", (), "oidc")
    shared = Shared(fs)
    arguments = {"task": "ticket", "profiles": ["service"]}
    for_a = shared.call(a, "get_context", **arguments)
    assert {
        (row["ref"]["name"], row["reason"])
        for row in for_a.data["excluded"]["items"]
    } == {("doc-style", "profile")}
    for_b = shared.call(b, "get_context", **arguments)
    listed = shared.call(b, "list", kind="Standard")
    assert "doc-style" not in render(for_b).decode() + render(listed).decode()
    without = repos.governed(
        reader,
        narrow,
        grant("a-reads", ("User", "a"), "all-standards", "root"),
        grant("b-reads", ("User", "b"), "one-standard", "root"),
    )
    without.remove("/repo/context/standards/doc-style.json")
    reduced = Shared(without)
    assert masked(reduced.call(b, "get_context", **arguments)) == masked(for_b)
    assert masked(reduced.call(b, "list", kind="Standard")) == masked(listed)


@pytest.mark.req("PK-MCP-054")
def test_mcp_journey_8_step_4_pins_apply_after_access() -> None:
    """D may read everything except ``release-rules``; with the pin
    ``service`` it does not receive it and the pinned count does not
    include it."""
    reader = fixture.access_role(
        "not-release",
        rule(names=["always-on", "doc-style"]),
    )
    fs = repos.governed(
        reader, grant("d-reads", ("User", "d"), "not-release", "root")
    )
    d = Principal("d", (), "oidc")
    shared = Shared(fs, pinned=("service",))
    listed = shared.call(d, "list", kind="Standard")
    assert [row["ref"]["name"] for row in listed.data["items"]] == ["always-on"]
    # ``doc-style`` is readable and outside the pin: it is the one
    # pin-excluded item. ``release-rules`` is not counted.
    assert listed.data["excluded"]["pinned"]["count"] == 1
    assert "release-rules" not in render(listed).decode()
    everything = shared.call(d, "list", kind="Standard", excluded=True)
    assert [
        row["ref"]["name"] for row in everything.data["excluded"]["items"]
    ] == ["doc-style"]


@pytest.mark.req("PK-ACC-023", "PK-PROD-011")
def test_validate_drafts_see_readable_items_only() -> None:
    """Review F-08: a draft is checked against the items the principal
    may get; an unreadable item is no reference target, no duplicate,
    and no Container."""
    shared = Shared(fixture.common())

    def draft(principal, document):
        done = shared.call(
            principal,
            "validate",
            kind=document["kind"],
            content=repos.dumps(document),
        )
        return done, sorted(made.code for made in done.diagnostics)

    def standard(name, namespace="engineering", target=None):
        references = [{"ref": target, "title": "T"}] if target else []
        return fixture.standard(
            name, namespace, "internal", references=references
        )

    readable = standard("d1", target="Standard/engineering/eng-std")
    forbidden = standard("d2", target="Standard/engineering/eng-secret")
    missing = standard("d2", target="Standard/engineering/nope-nope")
    # A reads Standards of ``engineering`` but not the Container item:
    # the namespace of a readable item is known all the same (N-32).
    assert draft(ALICE, readable)[1] == []
    a, a_codes = draft(ALICE, forbidden)
    b, b_codes = draft(ALICE, missing)
    assert a_codes == b_codes == ["ontology.unresolved-reference"]
    assert render(a).replace(b"eng-secret", b"X") == render(b).replace(
        b"nope-nope", b"X"
    )
    assert draft(CI_BOT, forbidden)[1] == []
    # A draft named like an unreadable item: no duplicate-name oracle.
    same = fixture.standard("eng-secret", "engineering", "internal")
    fresh = fixture.standard("brand-new", "engineering", "internal")
    assert render(draft(ALICE, same)[0]) == render(draft(ALICE, fresh)[0])
    # A namespace whose Container the principal may not get is unknown.
    hidden = fixture.standard("d3", "finance", "internal")
    nowhere = fixture.standard("d3", "nope", "internal")
    assert draft(ALICE, hidden)[1] == draft(ALICE, nowhere)[1]
    assert draft(ALICE, hidden)[1] == ["ontology.unknown-namespace"]
    # A Binding draft scoped to an unreadable Container.
    for scope_name in ("finance", "nope"):
        document = grant("d4", ("User", "x"), "standards-reader", scope_name)
        codes = draft(ALICE, document)[1]
        assert codes == [
            "ontology.unresolved-reference",
            "ontology.unresolved-reference",
        ], scope_name


@pytest.mark.req("PK-ACC-033", "PK-MCP-088")
def test_health_reports_the_global_state_and_no_foreign_code() -> None:
    """Review F-10 (N-34)."""
    invalid = fixture.standard("eng-secret", "engineering", "confidential")
    del invalid["spec"]["title"]
    shared = Shared(fixture.common(replace={"eng-secret": invalid}))
    assert shared.session.state() == "degraded"

    def content(principal) -> dict:
        report = shared.session.health(shared.request(principal))
        assert report["state"] == "degraded"
        return [row for row in report["checks"] if row["id"] == "content"][0]

    assert content(ALICE) == {
        "id": "content",
        "effect": "degraded",
        "outcome": "failed",
    }
    code = content(CI_BOT)["code"]
    assert code.endswith("missing-field")
    text = shared.run(ALICE, ("resource_read", "processkit:health"))
    assert code not in text and "eng-secret" not in text
    report = json.loads(text)
    S.schemas.validator(
        "https://schemas.projectious.work/processkit/v1/"
        "mcp-context-serving/health-report.schema.json"
    ).validate(report)
    healthy = Shared(fixture.common())
    assert healthy.session.state() == "healthy"


@pytest.mark.req("PK-ACC-023")
def test_no_diagnostic_names_an_invalid_forbidden_item() -> None:
    invalid = fixture.standard("eng-secret", "engineering", "confidential")
    invalid["spec"]["rules"] = "not a list"
    shared = Shared(fixture.common(replace={"eng-secret": invalid}))
    for step in SURFACES:
        found = render(attempt(shared, ALICE, step)).decode()
        if "eng-secret" in json.dumps(step):
            found = found.replace("eng-secret", "")
        assert "eng-secret" not in found, step
        assert "schema-violation" not in found, step
        assert "/spec/rules" not in found, step
    seen = shared.call(CI_BOT, "get", **SECRET).data["status"]["validation"]
    assert seen["outcome"] == "invalid"
    assert seen["diagnostics"][0]["pointer"] == "/spec/rules"
