"""Envelope, Container, reference, relation, and extension validation
(ontology journeys J2, J3, J4, J8, J10; storage journeys 8, 11, 14)."""

from __future__ import annotations

import copy

import pytest

from fakes import repos
from fakes.context import TOML, make_context, services
from fakes.validating import codes, found, snapshot
from processkit.core.validation.schemas import SchemaMapper

B = "https://schemas.projectious.work/processkit/v1/"


def std(**changes):
    return repos.standard(**changes)


@pytest.mark.req("PK-MODEL-010", "PK-MODEL-061")
def test_missing_envelope_fields() -> None:
    for member, pointer in (
        ("spec", "/spec"),
        ("apiVersion", "/apiVersion"),
    ):
        doc = std()
        del doc[member]
        assert found(repos.repo(doc)) == [
            ("ontology.missing-field", "git-branching.json", pointer)
        ]
    doc = std()
    del doc["metadata"]["name"]
    assert (
        "ontology.missing-field",
        "git-branching.json",
        "/metadata/name",
    ) in found(repos.repo(files={"context/standards/git-branching.json": doc}))
    doc = std()
    del doc["kind"]
    assert found(
        repos.repo(files={"context/standards/git-branching.json": doc})
    ) == [("ontology.missing-field", "git-branching.json", "/kind")]


@pytest.mark.req("PK-MODEL-010", "PK-STORE-046")
def test_duplicate_name_and_location_rules() -> None:
    fs = repos.repo(
        std(name="example-rule"), repos.mcp_server("example-server")
    )
    repos.put(fs, "context/standards/renamed.json", std(name="example-rule"))
    repos.put(
        fs,
        "context/standards/example-server.json",
        repos.mcp_server("example-server"),
    )
    assert found(fs) == [
        ("ontology.duplicate-name", "renamed.json", "/metadata/name"),
        ("storage.location-mismatch", "example-server.json", "/kind"),
        ("storage.location-mismatch", "renamed.json", "/metadata/name"),
    ]
    served = [i.path for i in snapshot(fs).served()]
    assert served == [
        "context/mcp-servers/example-server.json",
        "context/standards/example-rule.json",
    ]


@pytest.mark.req("PK-MODEL-012", "PK-MODEL-013", "PK-MODEL-075")
def test_labels_annotations_and_reserved_keys() -> None:
    many = {f"k{i}": "v" for i in range(65)}
    assert codes(repos.repo(std(labels=many))) == ["ontology.label-count"]
    assert codes(repos.repo(std(labels={"-bad": "v"}))) == [
        "ontology.label-key"
    ]
    assert codes(repos.repo(std(labels={"a": "v" * 64}))) == [
        "ontology.label-value"
    ]
    reserved = {"processkit.projectious.work/x": "y", "area": "a"}
    assert found(repos.repo(std(labels=reserved))) == [
        (
            "ontology.reserved-key",
            "git-branching.json",
            "/metadata/labels/processkit.projectious.work~1x",
        )
    ]
    doc = std()
    doc["metadata"]["annotations"] = {"processkit.projectious.work/x": "y"}
    assert codes(repos.repo(doc)) == ["ontology.reserved-key"]
    doc["metadata"]["annotations"] = {
        "v0.processkit.projectious.work/spec/x": "kept",
        "example.com/review-cycle": "yearly",
    }
    assert codes(repos.repo(doc)) == []
    doc["metadata"]["annotations"] = {"k" * 318: "v"}
    assert codes(repos.repo(doc)) == ["ontology.annotation-key"]
    doc["metadata"]["annotations"] = {"k": "v" * 4097}
    assert codes(repos.repo(doc)) == ["ontology.annotation-value"]
    doc["metadata"]["annotations"] = {f"k{i}": "v" for i in range(65)}
    assert codes(repos.repo(doc)) == ["ontology.annotation-count"]


@pytest.mark.req("PK-MODEL-014", "PK-MODEL-015", "PK-MODEL-063")
def test_status_unknown_fields_and_extension_maps() -> None:
    doc = std()
    doc["status"] = {"digest": "sha256:" + "0" * 64}
    assert found(repos.repo(doc)) == [
        ("ontology.authored-status", "git-branching.json", "/status")
    ]
    assert found(repos.repo(std(foo=1))) == [
        ("ontology.unknown-field", "git-branching.json", "/spec/foo")
    ]
    good = repos.container(
        "engineering", extensions={"example.com/cost-center": "4711"}
    )
    assert codes(repos.repo(good)) == []
    bad = repos.container("engineering", extensions={"title": "x"})
    assert found(repos.repo(bad)) == [
        (
            "ontology.extension-field-not-namespaced",
            "engineering.json",
            "/spec/extensions/title",
        )
    ]
    reserved = repos.container(
        "engineering", extensions={"processkit.projectious.work/x": 1}
    )
    assert codes(repos.repo(reserved)) == ["ontology.reserved-key"]


@pytest.mark.req("PK-MODEL-003", "PK-PROD-020", "PK-STORE-046")
def test_instance_kinds_are_never_content() -> None:
    work = {
        "apiVersion": repos.API,
        "kind": "WorkItem",
        "metadata": {"name": "ticket-42"},
        "spec": {},
    }
    log = dict(work, kind="LogEntry", metadata={"name": "log-1"})
    fs = repos.repo(
        repos.process(),
        files={
            "context/processes/ticket-42.json": work,
            "context/standards/log-1.json": log,
        },
    )
    assert found(fs) == [
        ("ontology.instance-kind", "log-1.json", "/kind"),
        ("ontology.instance-kind", "ticket-42.json", "/kind"),
    ]
    assert [i.name for i in snapshot(fs).served()] == ["example-process"]


@pytest.mark.req("PK-STORE-031", "PK-STORE-061")
def test_api_version_rules() -> None:
    ok, future, none = std(name="a"), std(name="b"), std(name="c")
    future["apiVersion"] = "processkit.projectious.work/v99"
    del none["apiVersion"]
    fs = repos.repo(ok, future, none)
    assert found(fs) == [
        ("ontology.missing-field", "c.json", "/apiVersion"),
        ("storage.unsupported-api-version", "b.json", "/apiVersion"),
    ]
    assert [i.name for i in snapshot(fs).served()] == ["a"]


def j4() -> list[dict]:
    return [
        repos.container("company"),
        repos.container("engineering", "company", discriminator="Team"),
        repos.container("payments", "engineering", discriminator="Project"),
        std(),
        std(name="api-style", namespace="engineering"),
    ]


@pytest.mark.req("PK-MODEL-011", "PK-MODEL-046", "PK-MODEL-064", "PK-MODEL-065")
def test_containers_form_a_tree() -> None:
    assert codes(repos.repo(*j4())) == []
    docs = j4()
    docs[0] = repos.container("company", "payments")
    assert set(codes(repos.repo(*docs))) == {"ontology.container-cycle"}
    docs = j4()
    docs[2] = repos.container("payments", "unknown-unit")
    assert found(repos.repo(*docs)) == [
        ("ontology.unknown-parent", "payments.json", "/spec/parent")
    ]
    assert codes(repos.repo(*j4(), repos.container("root"))) == []
    assert codes(repos.repo(*j4(), repos.container("root", "company"))) == [
        "ontology.root-parent"
    ]
    docs = j4()
    docs[2]["metadata"]["namespace"] = "engineering"
    assert found(repos.repo(*docs)) == [
        (
            "ontology.namespace-not-allowed",
            "payments.json",
            "/metadata/namespace",
        )
    ]
    bad = repos.container("odd", discriminator="Risk")
    assert found(repos.repo(bad)) == [
        ("ontology.schema-violation", "odd.json", "/spec/discriminator")
    ]
    art = repos.container("train", discriminator="ART")
    assert codes(repos.repo(art)) == []


@pytest.mark.req("PK-MODEL-047", "PK-MODEL-048")
def test_duplicate_container_and_unknown_namespace() -> None:
    fs = repos.repo(*j4())
    repos.put(
        fs,
        "context/ontology/containers/second.json",
        repos.container("engineering"),
    )
    assert "ontology.duplicate-container" in codes(fs)
    docs = j4()
    docs[4]["metadata"]["namespace"] = "nowhere"
    fs = repos.repo(*docs)
    assert found(fs) == [
        ("ontology.unknown-namespace", "api-style.json", "/metadata/namespace")
    ]
    names = [i.name for i in snapshot(fs).served() if i.kind == "Standard"]
    assert names == ["git-branching"]


@pytest.mark.req("PK-MODEL-021", "PK-MODEL-023", "PK-MODEL-071", "PK-STD-003")
def test_references_resolve_or_stay_visible() -> None:
    refs = [
        {"title": "a", "ref": "Standard/git-branching"},
        {"title": "b", "ref": "Container/engineering"},
        {"title": "c", "ref": "Standard/engineering/api-style"},
        {"title": "d", "url": "https://example.com/x"},
    ]
    fs = repos.repo(*j4(), std(name="local", references=refs))
    assert codes(fs) == []
    item = snapshot(fs).find("Standard", "root", "local")
    assert item.references == [
        {
            "pointer": "/spec/references/0/ref",
            "ref": "Standard/git-branching",
            "resolved": True,
        },
        {
            "pointer": "/spec/references/1/ref",
            "ref": "Container/engineering",
            "resolved": True,
        },
        {
            "pointer": "/spec/references/2/ref",
            "ref": "Standard/engineering/api-style",
            "resolved": True,
        },
    ]
    path = [{"title": "a", "ref": "standards/git-branching.json"}]
    assert found(repos.repo(std(references=path))) == [
        (
            "ontology.invalid-reference",
            "git-branching.json",
            "/spec/references/0/ref",
        )
    ]
    missing = [{"title": "a", "ref": "Standard/does-not-exist"}]
    fs = repos.repo(
        std(references=missing, supersedes=["old"], decisions=["x/y"])
    )
    assert found(fs) == [
        (
            "ontology.unresolved-reference",
            "git-branching.json",
            "/spec/decisions/0",
        ),
        (
            "ontology.unresolved-reference",
            "git-branching.json",
            "/spec/references/0/ref",
        ),
        (
            "ontology.unresolved-reference",
            "git-branching.json",
            "/spec/supersedes/0",
        ),
    ]
    item = snapshot(fs).find("Standard", "root", "git-branching")
    assert [r["resolved"] for r in item.references] == [False, False, False]
    assert item.references[2]["ref"] == "Standard/old"
    assert item.references[0]["ref"] == "DecisionRecord/x/y"


def standards_j5() -> list[dict]:
    return [std(name="a"), std(name="b"), std(name="c"), *j4()[:3]]


@pytest.mark.req("PK-MODEL-020", "PK-MODEL-070")
def test_relations_as_bindings() -> None:
    base = standards_j5()
    ok = repos.binding("dep", "dependency", "Standard/a", "Standard/b")
    assert codes(repos.repo(*base, ok)) == []
    unknown = repos.binding("dep", "depends-on", "Standard/a", "Standard/b")
    assert codes(repos.repo(*base, unknown)) == [
        "ontology.unknown-relation-type"
    ]
    tree = repos.binding(
        "tree", "hierarchy", "Container/payments", "Container/company"
    )
    assert set(codes(repos.repo(*base, tree))) == {"ontology.relation-endpoint"}
    own1 = repos.binding(
        "own1", "ownership-link", "Standard/a", "Container/company"
    )
    own2 = repos.binding(
        "own2", "ownership-link", "Standard/a", "Container/engineering"
    )
    assert codes(repos.repo(*base, own1)) == []
    assert codes(repos.repo(*base, own1, own2)) == [
        "ontology.relation-cardinality",
        "ontology.relation-cardinality",
    ]
    scoped = repos.binding(
        "rel",
        "related-to",
        "Standard/a",
        "Standard/b",
        scope="Container/engineering",
    )
    assert found(repos.repo(*base, scoped)) == [
        ("ontology.relation-endpoint", "rel.json", "/spec/scope")
    ]
    grant = repos.binding(
        "grant",
        "grants-role",
        {"principal": "User", "name": "alice"},
        "Role/reader",
        scope="Container/root",
    )
    assert codes(repos.repo(*base, repos.role("reader"), grant)) == []
    wrong = repos.binding(
        "grant",
        "grants-role",
        "Standard/a",
        "Role/reader",
        scope="Container/root",
    )
    assert codes(repos.repo(*base, repos.role("reader"), wrong)) == [
        "ontology.relation-endpoint"
    ]
    late = copy.deepcopy(ok)
    late["spec"]["validity"] = {
        "from": "2026-02-01T00:00:00Z",
        "until": "2026-01-01T00:00:00Z",
    }
    assert codes(repos.repo(*base, late)) == ["access.invalid-validity"]
    lost = repos.binding("dep", "dependency", "Standard/a", "Standard/zzz")
    assert found(repos.repo(*base, lost)) == [
        ("ontology.unresolved-reference", "dep.json", "/spec/target")
    ]


def extension(name="incident-management", **spec) -> dict:
    body = {
        "namespace": "example.com",
        "namespaceOwner": "Platform team",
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
        "relationTypes": [
            {
                "name": "escalates-to",
                "direction": "directed",
                "subject": ["*"],
                "target": ["Role"],
                "cardinality": "many-to-many",
                "inverse": "escalated-from",
                "scope": False,
            }
        ],
    }
    body.update(spec)
    return {
        "apiVersion": repos.API,
        "kind": "OntologyExtension",
        "metadata": {"name": name},
        "spec": body,
    }


def runbook(**changes) -> dict:
    kind = {
        "kind": "Runbook",
        "plural": "runbooks",
        "shortName": "rb",
        "concept": "Specification",
        "schema": {
            "type": "object",
            "additionalProperties": False,
            "required": ["title"],
            "properties": {"title": {"type": "string"}},
        },
    }
    kind.update(changes)
    return {k: v for k, v in kind.items() if v is not None}


@pytest.mark.req("PK-MODEL-040", "PK-MODEL-041", "PK-MODEL-072", "PK-MODEL-073")
def test_extensions() -> None:
    fs = repos.repo(extension())
    shot = snapshot(fs)
    assert codes(fs) == []
    entry = shot.registry.concept("incident")
    assert entry["namespace"] == "example.com"
    assert entry["namespaceOwner"] == "Platform team"
    assert entry["extension"] == "OntologyExtension/incident-management"
    assert (
        shot.registry.relation_type("escalates-to")["namespace"]
        == "example.com"
    )
    services().schemas.validator(B + "ontology-registry.schema.json").validate(
        shot.registry.document
    )
    assert len(shot.registry.document["concepts"]) == 91
    doc = extension()
    del doc["spec"]["namespaceOwner"]
    assert codes(repos.repo(doc)) == ["ontology.extension-missing-owner"]
    doc = extension()
    doc["spec"]["concepts"].append(
        dict(doc["spec"]["concepts"][0], name="Container")
    )
    assert "ontology.extension-redefines-concept" in codes(repos.repo(doc))
    assert codes(
        repos.repo(extension(namespace="processkit.projectious.work"))
    ) == ["ontology.reserved-key"]
    other = extension("other")
    del other["spec"]["relationTypes"]
    assert set(codes(repos.repo(extension(), other))) == {
        "ontology.extension-duplicate-name"
    }
    doc = extension()
    doc["metadata"]["namespace"] = "root"
    assert codes(repos.repo(doc)) == ["ontology.namespace-not-allowed"]
    work = {
        "apiVersion": repos.API,
        "kind": "Incident",
        "metadata": {"name": "i1"},
        "spec": {},
    }
    fs = repos.repo(extension(), files={"context/standards/i1.json": work})
    assert codes(fs) == ["ontology.instance-kind"]


@pytest.mark.req("PK-MODEL-076", "PK-CLI-049")
def test_extension_content_kinds() -> None:
    item = {
        "apiVersion": repos.API,
        "kind": "Runbook",
        "metadata": {"name": "restart", "labels": {"a": "b"}},
        "spec": {"title": "Restart"},
    }
    files = {"context/extensions/Runbook/restart.json": item}
    fs = repos.repo(extension(contentKinds=[runbook()]), files=files)
    shot = snapshot(fs)
    assert codes(fs) == []
    for token in ("Runbook", "runbooks", "RB", "rb"):
        assert shot.kinds.resolve(token).kind == "Runbook"
    assert shot.find("Runbook", "root", "restart") is not None
    bad = dict(item, spec={"title": 1, "x": 2})
    fs = repos.repo(
        extension(contentKinds=[runbook()]),
        files={"context/extensions/Runbook/restart.json": bad},
    )
    assert sorted(set(codes(fs))) == [
        "ontology.schema-violation",
        "ontology.unknown-field",
    ]
    assert codes(
        repos.repo(extension(contentKinds=[runbook(shortName=None)]))
    ) == ["ontology.extension-invalid"]
    for change in ({"shortName": "standard"}, {"plural": "context"}):
        fs = repos.repo(extension(contentKinds=[runbook(**change)]))
        assert codes(fs) == ["ontology.extension-type-name-taken"], change
    second = extension(
        "second",
        namespace="other.example",
        contentKinds=[
            runbook(kind="Playbook", plural="playbooks", shortName="pb")
        ],
    )
    del second["spec"]["concepts"], second["spec"]["relationTypes"]
    first = extension(contentKinds=[runbook(shortName="playbooks")])
    assert set(codes(repos.repo(first, second))) == {
        "ontology.extension-type-name-taken"
    }
    remote = runbook(schema={"$ref": "https://example.com/x.json"})
    assert codes(repos.repo(extension(contentKinds=[remote]))) == [
        "ontology.extension-invalid"
    ]
    orphan = repos.repo(files=files)
    assert codes(orphan) == ["storage.location-mismatch"]


@pytest.mark.req("PK-CONT-017")
def test_constraint_is_the_absolute_keyword_location() -> None:
    mapper = SchemaMapper(services().schemas, services().catalog)
    doc = std(title="")
    doc["metadata"]["name"] = "Bad"
    doc["spec"]["rules"][0]["level"] = "MAYBE"
    del doc["spec"]["owner"]
    got = {
        d.pointer: (d.code, d.constraint)
        for d in mapper.check(B + "standard.schema.json", doc, "f", "Standard")
    }
    assert got == {
        "/metadata/name": (
            "ontology.schema-violation",
            B + "resource-metadata.schema.json#/properties/name/pattern",
        ),
        "/spec/title": (
            "content-kinds.schema-violation",
            B + "content-common.schema.json#/$defs/title/minLength",
        ),
        "/spec/rules/0/level": (
            "content-kinds.schema-violation",
            B + "standard.schema.json#/$defs/level/enum",
        ),
        "/spec/owner": (
            "content-kinds.missing-field",
            B + "standard.schema.json#/$defs/fullSpec/required",
        ),
    }


@pytest.mark.req("PK-CONFIG-001")
def test_context_carries_configuration_diagnostics() -> None:
    fs = repos.repo(toml=TOML + "colour = 1\n")
    assert [d.code for d in make_context(fs).config_diagnostics] == [
        "cli.config-unknown-key"
    ]
