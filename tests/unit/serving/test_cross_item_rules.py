"""Every rule of the validation engine that judges one item by
another, checked for a non-local principal (security verification
round 1, V-02 to V-05; PK-PROD-011, PK-ACC-023).

One differential case per rule: two repositories that differ only in
an item the principal may not read, where under the validation of
the whole repository that item changes a finding, the validity, or
the kind of an item the principal may read. For the principal the
view of the repository and every result are the same bytes."""

from __future__ import annotations

import copy
from typing import Any

import pytest
from serving.test_enforcement import attempt, masked, render

from fakes import MemoryFS, repos
from fakes import access as fixture
from fakes.access import Shared, grant, rule
from fakes.context import make_context
from fakes.inheritance import Project, company
from processkit.core.kernel import jcs
from processkit.core.operations.repository import open_snapshot
from processkit.core.ports import Principal

RITA = Principal("rita", ("readers",), "oidc")
WIDE = [
    "Standard",
    "Skill",
    "Container",
    "OntologyExtension",
    "Binding",
    "DecisionRecord",
    "MCPServer",
    "Document",
    "Widget",
    "Gadget",
]
SOURCES = (
    '\n[[document-sources]]\npattern = "handbook/*.md"\nnamespace = "root"\n'
    'labels = { sensitivity = "internal" }\n'
    'triggers = ["Onboarding a new team member"]\n'
    '\n[[document-sources]]\npattern = "vault/*.md"\nnamespace = "root"\n'
    'labels = { sensitivity = "confidential" }\n'
    'triggers = ["Onboarding a new team member"]\n'
)
PAGE = "---\nsummary: How we onboard.\n---\n# Onboarding\n\nText.\n"


def labelled(doc: dict, sensitivity: str) -> dict:
    doc = copy.deepcopy(doc)
    doc["metadata"].setdefault("labels", {})["sensitivity"] = sensitivity
    return doc


def secret(doc: dict) -> dict:
    """An item RITA may not read."""
    return labelled(doc, "confidential")


def shown(doc: dict) -> dict:
    """An item RITA may read."""
    return labelled(doc, "internal")


def world(*docs: dict, files: dict[str, Any] | None = None) -> MemoryFS:
    """Containers, and one Role that lets the group ``readers`` read
    every item that is not labelled confidential."""
    return repos.repo(
        repos.container("company"),
        repos.container("engineering", "company"),
        repos.container("finance", "company"),
        fixture.access_role(
            "wide-reader",
            rule(WIDE, selector="sensitivity notin (confidential)"),
        ),
        grant("readers-read", ("Group", "readers"), "wide-reader", "root"),
        *docs,
        toml=repos.TOML + SOURCES,
        files=files,
    )


def extension(name: str, **spec: Any) -> dict:
    body = {
        "namespace": f"{name}.example.com",
        "namespaceOwner": "Platform team",
        "concepts": [],
        "contentKinds": [],
    }
    body.update(spec)
    return {
        "apiVersion": repos.API,
        "kind": "OntologyExtension",
        "metadata": {"name": name},
        "spec": {key: value for key, value in body.items() if value != []},
    }


def concept(name: str) -> dict:
    return {
        "name": name,
        "class": "C",
        "side": "instance",
        "description": "An unplanned interruption of a service.",
        "parts": ["WorkItem", "Service"],
        "schema": {"type": "object"},
    }


def content_kind(kind: str, short: str, schema: dict | None = None) -> dict:
    return {
        "kind": kind,
        "plural": kind.lower() + "s",
        "shortName": short,
        "concept": "Specification",
        "schema": schema or {"type": "object"},
    }


def inheriting(namespace: str, broken: bool = False) -> MemoryFS:
    """A project with a readable extension that inherits an
    unreadable extension of ``namespace`` from an upstream; with
    ``broken`` the upstream holds an invalid unreadable Standard."""
    base = company()
    hidden = secret(repos.standard("upstream-secret"))
    if broken:
        del hidden["spec"]["title"]
    base.add(hidden)
    base.add(
        secret(
            extension(
                "alpha", namespace=namespace, concepts=[concept("Outage")]
            )
        )
    )
    base.commit("refs/tags/v1.0.0")
    project = Project().store(base).use(("company", base, "v1.0.0"))
    project.add(
        repos.container("company"),
        fixture.access_role(
            "wide-reader",
            rule(WIDE, selector="sensitivity notin (confidential)"),
        ),
        grant("readers-read", ("Group", "readers"), "wide-reader", "root"),
        zeta(),
    )
    repos.put(project.fs, G_PATH, gadget("company"))
    return project.fs


def decision(name: str, sensitivity: str, **spec: Any) -> str:
    text = repos.decision(name, **spec)
    return text.replace(
        '"area": "delivery"',
        f'"area": "delivery", "sensitivity": "{sensitivity}"',
    )


def owner(name: str, target: str) -> dict:
    return repos.binding(
        name, "ownership-link", "Standard/finance/plan", f"Container/{target}"
    )


WIDGET = {
    "apiVersion": repos.API,
    "kind": "Widget",
    "metadata": {
        "name": "w-1",
        "namespace": "engineering",
        "labels": {"sensitivity": "internal"},
    },
    "spec": {},
}
W_PATH = "context/extensions/Widget/w-1.json"
G_PATH = "context/extensions/Gadget/g-1.json"


def gadget(namespace: str = "engineering") -> dict:
    """A readable item of the extension kind ``Gadget``."""
    return {
        "apiVersion": repos.API,
        "kind": "Gadget",
        "metadata": {
            "name": "g-1",
            "namespace": namespace,
            "labels": {"sensitivity": "internal"},
        },
        "spec": {},
    }


def zeta(**spec: Any) -> dict:
    """A readable extension that adds the kind ``Gadget``."""
    spec.setdefault("concepts", [concept("Incident")])
    spec.setdefault("contentKinds", [content_kind("Gadget", "gdg")])
    return shown(extension("zeta", **spec))


SIZED = {"type": "object", "required": ["size"]}
PLAN = shown(repos.standard("plan", "finance"))
GATEWAY = shown(
    repos.mcp_server(
        "gateway", "engineering", role="gateway", upstreams=["hidden"]
    )
)
REFERRING = shown(
    repos.standard(
        "referring",
        "engineering",
        references=[{"ref": "Standard/engineering/hidden", "title": "H"}],
    )
)
HIDDEN = secret(repos.standard("hidden", "engineering"))
BROKEN = copy.deepcopy(HIDDEN)
del BROKEN["spec"]["title"]
BROKEN["spec"]["summary"] = "Other words entirely."


def cases() -> dict[str, tuple[MemoryFS, MemoryFS, str | None]]:
    """Per rule: the repository, the repository with the difference
    in an unreadable item, and the finding that the difference makes
    under the validation of the whole second repository (None where
    it removes a finding instead)."""
    twin = secret(repos.standard("plan", "engineering"))
    second = secret(repos.container("teams", "finance"))
    return {
        # R1 ontology.duplicate-name
        "R01-duplicate-name": (
            world(PLAN),
            world(PLAN, files={"context/standards/renamed.json": twin}),
            "ontology.duplicate-name",
        ),
        # R2 ontology.duplicate-container
        "R02-duplicate-container": (
            world(shown(repos.container("teams", "company"))),
            world(
                shown(repos.container("teams", "company")),
                files={"context/ontology/containers/second.json": second},
            ),
            "ontology.duplicate-container",
        ),
        # R4 ontology.unknown-parent (the parent is a typed reference:
        # its existence is the recorded residual N-17, its fields are
        # not observable).
        "R04-unknown-parent": (
            world(
                shown(repos.container("team-a", "dept")),
                secret(repos.container("dept", "company")),
            ),
            world(
                shown(repos.container("team-a", "dept")),
                secret(repos.container("dept", "nowhere")),
            ),
            "ontology.unknown-parent",
        ),
        # R5 ontology.container-cycle (finding V-03)
        "R05-container-cycle": (
            world(
                shown(repos.container("team-a", "dept")),
                secret(repos.container("dept", "company")),
            ),
            world(
                shown(repos.container("team-a", "dept")),
                secret(repos.container("dept", "team-a")),
            ),
            "ontology.container-cycle",
        ),
        # R6 ontology.unknown-namespace (N-32: the Container of a
        # readable item is a known namespace, whatever its fields)
        "R06-unknown-namespace": (
            world(
                shown(repos.standard("in-vault", "vault")),
                secret(repos.container("vault", "company")),
            ),
            world(
                shown(repos.standard("in-vault", "vault")),
                secret(repos.container("vault", "vault")),
            ),
            "ontology.container-cycle",
        ),
        # R7 ontology.unresolved-reference and the reference entry
        "R07-reference-target-fields": (
            world(REFERRING, HIDDEN),
            world(REFERRING, BROKEN),
            "content-kinds.missing-field",
        ),
        # R8 ontology.relation-cardinality
        "R08-relation-cardinality": (
            world(PLAN, shown(owner("plan-owner", "finance"))),
            world(
                PLAN,
                shown(owner("plan-owner", "finance")),
                secret(owner("other-owner", "engineering")),
            ),
            "ontology.relation-cardinality",
        ),
        # R9 ontology.extension-duplicate-name (finding V-02; W-01:
        # the readable extension is invalid in the whole state, and
        # with it the kind of a readable item)
        "R09-extension-duplicate-name": (
            world(
                zeta(),
                secret(extension("alpha", concepts=[concept("Outage")])),
                files={G_PATH: gadget()},
            ),
            world(
                zeta(),
                secret(extension("alpha", concepts=[concept("Incident")])),
                files={G_PATH: gadget()},
            ),
            "ontology.extension-duplicate-name",
        ),
        # R10 ontology.extension-type-name-taken (finding V-02; the
        # reproduction of W-01: an unreadable extension adds the kind
        # of a readable item again)
        "R10-extension-type-name-taken": (
            world(zeta(), files={G_PATH: gadget()}),
            world(
                zeta(),
                secret(
                    extension(
                        "alpha", contentKinds=[content_kind("Gadget", "gd")]
                    )
                ),
                files={G_PATH: gadget()},
            ),
            "ontology.extension-type-name-taken",
        ),
        # R11 ontology.extension-namespace-taken
        "R11-extension-namespace-taken": (
            inheriting("other.example.com"),
            inheriting("zeta.example.com"),
            "ontology.extension-namespace-taken",
        ),
        # ontology.instance-kind through the registry: an unreadable
        # extension adds an instance concept named like the kind
        "W01-instance-concept-named-like-a-kind": (
            world(
                zeta(),
                secret(extension("alpha", concepts=[concept("Outage")])),
                files={G_PATH: gadget()},
            ),
            world(
                zeta(),
                secret(extension("alpha", concepts=[concept("Gadget")])),
                files={G_PATH: gadget()},
            ),
            None,
        ),
        # R3 content-kinds.document-name-collision: two files of one
        # identity, one of them not readable
        "R03-document-name-collision": (
            world(files={"handbook/onboarding.md": PAGE}),
            world(
                files={
                    "handbook/onboarding.md": PAGE,
                    "vault/onboarding.md": PAGE.replace("Text.", "Secret."),
                }
            ),
            "content-kinds.document-name-collision",
        ),
        # Inheritance: an invalid unreadable item of an upstream
        "W01-invalid-unreadable-upstream-item": (
            inheriting("other.example.com"),
            inheriting("other.example.com", broken=True),
            None,
        ),
        # R12 the effective kind table and registry: an item of a
        # kind of an unreadable extension
        "R12-kind-of-an-unreadable-extension": (
            world(
                secret(
                    extension(
                        "alpha", contentKinds=[content_kind("Widget", "wdg")]
                    )
                ),
                files={W_PATH: WIDGET},
            ),
            world(
                secret(
                    extension(
                        "alpha",
                        contentKinds=[content_kind("Widget", "wdg", SIZED)],
                    )
                ),
                files={W_PATH: WIDGET},
            ),
            "ontology.missing-field",
        ),
        # R13 content-kinds.upstream-not-catalogued
        "R13-upstream-not-catalogued": (
            world(GATEWAY),
            world(GATEWAY, secret(repos.mcp_server("hidden", "engineering"))),
            None,
        ),
        # R14 content-kinds.supersession-missing
        "R14-supersession-missing": (
            world(
                files={
                    "context/decisions/old.md": decision(
                        "old", "internal", status="superseded"
                    )
                }
            ),
            world(
                files={
                    "context/decisions/old.md": decision(
                        "old", "internal", status="superseded"
                    ),
                    "context/decisions/new.md": decision(
                        "new",
                        "confidential",
                        supersedes=["DecisionRecord/old"],
                    ),
                }
            ),
            None,
        ),
        # R14 content-kinds.supersession-status
        "R14-supersession-status": (
            world(
                files={
                    "context/decisions/new.md": decision(
                        "new", "internal", supersedes=["DecisionRecord/old"]
                    ),
                    "context/decisions/old.md": decision(
                        "old", "confidential", status="superseded"
                    ),
                }
            ),
            world(
                files={
                    "context/decisions/new.md": decision(
                        "new", "internal", supersedes=["DecisionRecord/old"]
                    ),
                    "context/decisions/old.md": decision("old", "confidential"),
                }
            ),
            "content-kinds.supersession-status",
        ),
    }


ZETA = ("OntologyExtension", "root", "zeta")
G_1 = ("Gadget", "engineering", "g-1")
INHERITED = [
    ZETA,
    ("Gadget", "company", "g-1"),
    ("Standard", "root", "secure-coding"),
    ("Standard", "root", "code-review"),
]
# Per case: readable items that must be served in both repositories
# (verification round 2, W-01: a readable item must not disappear).
PRESENT: dict[str, list[tuple[str, str, str]]] = {
    "R01-duplicate-name": [("Standard", "finance", "plan")],
    "R02-duplicate-container": [("Container", "root", "teams")],
    "R03-document-name-collision": [("Document", "root", "onboarding")],
    "R04-unknown-parent": [("Container", "root", "team-a")],
    "R05-container-cycle": [("Container", "root", "team-a")],
    "R06-unknown-namespace": [("Standard", "vault", "in-vault")],
    "R07-reference-target-fields": [("Standard", "engineering", "referring")],
    "R08-relation-cardinality": [
        ("Binding", "root", "plan-owner"),
        ("Standard", "finance", "plan"),
    ],
    "R09-extension-duplicate-name": [ZETA, G_1],
    "R10-extension-type-name-taken": [ZETA, G_1],
    "R11-extension-namespace-taken": INHERITED,
    "W01-instance-concept-named-like-a-kind": [ZETA, G_1],
    "W01-invalid-unreadable-upstream-item": INHERITED,
    # The item's kind comes from an extension the principal may not
    # read: the kind is unknown to it in both repositories.
    "R12-kind-of-an-unreadable-extension": [],
    "R13-upstream-not-catalogued": [("MCPServer", "engineering", "gateway")],
    "R14-supersession-missing": [("DecisionRecord", "root", "old")],
    "R14-supersession-status": [("DecisionRecord", "root", "new")],
}


def assert_served(shared: Shared, key: tuple[str, str, str]) -> None:
    """The item is in LIST, GET, and the resources."""
    kind, namespace, name = key
    got = shared.call(RITA, "get", kind=kind, namespace=namespace, name=name)
    assert got.data is not None, (key, got.diagnostics)
    assert got.data["status"]["validation"]["outcome"] == "valid", key
    listed = shared.call(RITA, "list", kind=kind, limit=200)
    refs = [
        (row["ref"]["kind"], row["ref"]["namespace"], row["ref"]["name"])
        for row in listed.data["items"]
    ]
    assert key in refs, (key, listed.diagnostics)
    rows, _ = shared.run(RITA, ("resources_list", None))
    assert uri(*key) in [row["uri"] for row in rows], key
    assert uri(*key) and shared.run(RITA, ("resource_read", uri(*key)))


def codes(fs: MemoryFS) -> list[str]:
    """Findings under the validation of the whole repository."""
    shot = fixture.snapshot(fs)
    return sorted(made.code for made in shot.all_diagnostics())


def view(shared: Shared, principal: Principal) -> bytes:
    """Everything of the snapshot a request of the principal reads."""
    rc = shared.request(principal)
    shot = open_snapshot(shared.serving.backend.context(rc)).snapshot
    assert shot is not None
    return jcs.canonical_bytes(
        {
            "revision": shot.revision,
            "items": [
                {
                    "path": item.path,
                    "name": item.typed_name() if item.identified else None,
                    "unserved": item.unserved,
                    "valid": item.valid,
                    "uncommitted": item.uncommitted,
                    "references": item.references,
                    "diagnostics": [
                        made.to_json()
                        for made in sorted(
                            item.diagnostics, key=lambda made: made.sort_key()
                        )
                    ],
                }
                for item in shot.items
            ],
            "kinds": sorted(info.kind for info in shot.kinds.kinds),
            "registry": shot.registry.document,
            "containers": sorted(shot.containers),
            "diagnostics": [made.to_json() for made in shot.diagnostics],
        }
    )


def uri(kind: str, namespace: str, name: str) -> str:
    return f"processkit://{namespace}/{kind}/{name}"


def surfaces(fs: MemoryFS) -> list[tuple]:
    """Every surface, for every identified item of the repository
    (readable or not) and for every kind."""
    steps: list[tuple] = [
        ("call", "get_context", {}),
        ("call", "get_context", {"excluded": True, "level": 1}),
        ("call", "ontology", {}),
        ("call", "ontology", {"concept": "Incident"}),
        ("briefing",),
        ("resources_list", None),
        ("prompts_list", None),
    ]
    for kind in [*WIDE, "Gadget", "Role"]:
        steps.append(("call", "list", {"kind": kind}))
        steps.append(("call", "list", {"kind": kind, "excluded": True}))
    for item in fixture.snapshot(fs).items:
        if not item.identified:
            continue
        key = {"kind": item.kind, "namespace": item.namespace}
        key["name"] = item.name
        steps.append(("call", "get", key))
        steps.append(("call", "explain", key))
        steps.append(("resource_read", uri(*item.key)))
        draft = copy.deepcopy(item.doc) if item.location_kind else None
        if draft and item.kind != "Document" and "metadata" in draft:
            draft["metadata"]["name"] = "a-draft"
            steps.append(
                (
                    "call",
                    "validate",
                    {"kind": item.kind, "content": repos.dumps(draft)},
                )
            )
    return steps


@pytest.mark.req("PK-PROD-011", "PK-ACC-023", "PK-ACC-024", "PK-TEST-006")
@pytest.mark.parametrize("name", sorted(cases()))
def test_one_differential_case_per_cross_item_rule(name: str) -> None:
    plain, changed, code = cases()[name]
    # The case is real: validated as a whole, the two repositories
    # differ in a finding.
    before, after = codes(plain), codes(changed)
    assert before != after, "the unreadable item changes no finding"
    if code is not None:
        assert code in after and code not in before
    base, other = Shared(plain), Shared(changed)
    for key in PRESENT[name]:
        assert_served(base, key)
        assert_served(other, key)
    assert view(other, RITA) == view(base, RITA)
    # Twice: the second request reads the cached view.
    assert view(other, RITA) == view(base, RITA)
    for step in [*surfaces(plain), *surfaces(changed)]:
        expected = masked(attempt(base, RITA, step))
        assert masked(attempt(other, RITA, step)) == expected, step
        assert masked(attempt(other, RITA, step)) == expected, step
    # The health resource carries no code of a finding outside the
    # view; its state is the recorded residual N-34.
    for shared in (base, other):
        report = shared.run(RITA, ("resource_read", "processkit:health"))
        local = fixture.snapshot(shared.fs)
        mine = {
            made.code
            for made in local.all_diagnostics()
            if made.is_error and made.code == code
        }
        assert not any(found in report for found in mine), report


@pytest.mark.req("PK-PROD-011", "PK-ACC-023")
def test_the_cases_judge_readable_items() -> None:
    """The principal reads the item that the unreadable one would
    change, and reads it unchanged."""
    plain, changed, _ = cases()["R09-extension-duplicate-name"]
    shared = Shared(changed)
    got = shared.call(RITA, "get", kind="OntologyExtension", name="zeta")
    assert got.data["status"]["validation"] == {
        "outcome": "valid",
        "diagnostics": [],
    }
    seen = shared.call(RITA, "ontology", concept="Incident")
    assert seen.data["extension"] == "OntologyExtension/zeta"
    # Finding V-03: a readable Container whose unreadable parent
    # closes a cycle.
    plain, changed, _ = cases()["R05-container-cycle"]
    shared = Shared(changed)
    got = shared.call(RITA, "get", kind="Container", name="team-a")
    assert got.data["status"]["validation"]["outcome"] == "valid"
    assert b"container-cycle" not in render(got)
    listed = shared.call(RITA, "list", kind="Container")
    names = [row["ref"]["name"] for row in listed.data["items"]]
    assert "team-a" in names and "dept" not in names
    # The local principal sees the findings of the whole repository.
    assert "ontology.container-cycle" in codes(changed)


def dirty(shared: Shared, *paths: str) -> Shared:
    shared.serving.git.unstaged.update(paths)
    return shared


def revisions(shared: Shared, principal: Principal) -> set[bool]:
    """``revision.uncommitted`` of every tool, and of the briefing."""
    found = set()
    for tool, arguments in (
        ("list", {"kind": "Standard"}),
        ("get", {"kind": "Standard", "namespace": "finance", "name": "plan"}),
        ("explain", {"kind": "Standard", "namespace": "finance", "name": "x"}),
        ("get_context", {}),
        ("ontology", {}),
        (
            "validate",
            {"kind": "Standard", "content": repos.dumps(PLAN)},
        ),
    ):
        done = shared.call(principal, tool, **arguments)
        found.add(done.revision["uncommitted"])
    text = shared.run(principal, ("briefing",))
    line = next(row for row in text.splitlines() if row.startswith("Revision"))
    found.add("(uncommitted)" in line)
    return found


@pytest.mark.req("PK-PROD-011", "PK-ACC-023", "PK-MCP-069")
def test_v_04_uncommitted_is_that_of_the_readable_items() -> None:
    def served() -> Shared:
        return Shared(world(PLAN, HIDDEN))

    assert revisions(served(), RITA) == {False}
    hidden = "context/standards/hidden.json"
    # An uncommitted file of an unreadable item shows in no tool and
    # not in the briefing.
    assert revisions(dirty(served(), hidden), RITA) == {False}
    assert view(dirty(served(), hidden), RITA) == view(served(), RITA)
    # An uncommitted file of a readable item, and the root files,
    # show in every tool alike.
    assert revisions(dirty(served(), "context/standards/plan.json"), RITA) == {
        True
    }
    assert revisions(dirty(served(), "processkit.toml"), RITA) == {True}
    # The local principal sees the state of the whole repository.
    shared = dirty(served(), hidden)
    whole = open_snapshot(make_context(shared.fs, shared.serving.git))
    assert whole.snapshot.revision["uncommitted"] is True


@pytest.mark.req("PK-ACC-053", "PK-ACC-054")
def test_v_05_the_kind_table_writes_no_decision_record() -> None:
    """``validate``, a ``get`` with an invalid name, and a ``get`` or
    ``list`` of an unknown kind decide nothing about a stored item
    (baseline N-16, N-38)."""
    fs = world(
        PLAN,
        secret(extension("alpha", contentKinds=[content_kind("Widget", "w")])),
        shown(extension("zeta", concepts=[concept("Incident")])),
    )
    for tool, arguments in (
        ("validate", {"kind": "Standard", "content": repos.dumps(PLAN)}),
        ("validate", {"kind": "Widget", "content": "{}"}),
        ("get", {"kind": "Standard", "namespace": "finance", "name": "No!"}),
        ("get", {"kind": "Nothing", "namespace": "finance", "name": "plan"}),
        ("get", {"kind": "Widget", "namespace": "finance", "name": "plan"}),
        ("list", {"kind": "Nothing"}),
        ("list", {"kind": "Widget"}),
    ):
        shared = Shared(fs)
        rc = shared.request(RITA)
        shared.session.call(rc, tool, dict(arguments))
        shared.session.flush(rc, tool)
        assert shared.audit.decisions() == [], (tool, arguments)
    # A ``get`` of a known kind writes exactly its own record.
    shared = Shared(fs)
    rc = shared.request(RITA)
    shared.session.call(
        rc, "get", {"kind": "Standard", "namespace": "finance", "name": "plan"}
    )
    shared.session.flush(rc, "get")
    assert shared.audit.decisions() == [
        ("get", "Standard", "finance", "plan", "allow", "Binding/readers-read")
    ]
    # ``ontology`` has no verb: it writes no record (N-38), and it
    # shows the entries of the readable extension only.
    shared = Shared(fs)
    rc = shared.request(RITA)
    done = shared.session.call(rc, "ontology", {"concept": "Incident"})
    assert done.data["extension"] == "OntologyExtension/zeta"
    shared.session.flush(rc, "ontology")
    assert shared.audit.decisions() == []
    assert "Widget" not in {
        row["kind"]
        for row in shared.call(RITA, "ontology").data.get("contentKinds", [])
    }


@pytest.mark.req("PK-MCP-041", "PK-MCP-080", "PK-ACC-044")
def test_one_view_per_served_state_and_access_set() -> None:
    fs = world(PLAN, HIDDEN)
    shared = Shared(fs)
    views = shared.session.views
    other = Principal("ravi", ("readers",), "x509")
    for principal in (RITA, RITA, other):
        shared.call(principal, "list", kind="Standard")
        shared.run(principal, ("briefing",))
    # Equal access sets share the view; it is built once.
    assert views.builds == 1
    nobody = Principal("nobody", (), "oidc")
    assert shared.call(nobody, "list", kind="Standard").data["items"] == []
    assert views.builds == 2
    # A changed repository is a new state: the old view is not read.
    repos.add(fs, shown(repos.standard("later", "finance")))
    listed = shared.call(RITA, "list", kind="Standard")
    names = [row["ref"]["name"] for row in listed.data["items"]]
    assert names == ["later", "plan"]
    assert views.builds == 3


@pytest.mark.req("PK-PROD-011", "PK-ACC-023")
def test_v_04_a_state_without_a_snapshot_counts_the_root_files_only() -> None:
    from processkit.core.operations.common import basic_revision

    def revision(principal_is_remote: bool, *paths: str) -> bool:
        shared = dirty(Shared(world(PLAN, HIDDEN)), *paths)
        if not principal_is_remote:
            ctx = make_context(shared.fs, shared.serving.git)
            return basic_revision(ctx)["uncommitted"]
        rc = shared.request(RITA)
        ctx = shared.serving.backend.context(rc)
        return basic_revision(ctx)["uncommitted"]

    hidden = "context/standards/hidden.json"
    assert revision(True) is False
    assert revision(True, hidden) is False
    assert revision(True, "processkit.lock") is True
    assert revision(False, hidden) is True
