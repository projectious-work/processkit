"""Inherited items in read operations and in the serving session
(PK-INH-003, -015, -045, -055, -059, -062; PK-MODEL-022, -041, -057,
-066, -074; PK-CLI-005, -042, -043; PK-MCP-030, -032, -042, -089,
-090, -092; PK-STORE-041, -062; PK-SEC-002; journeys 1, 5, 8, 9;
baseline N-01, N-02, N-13 to N-16, N-21, N-26, N-29; review F-06,
F-07, F-13)."""

from __future__ import annotations

import json

import pytest

from fakes import repos
from fakes.context import Serving, make_context, services
from fakes.inheritance import (
    Project,
    Repo,
    company,
    fixture,
    override,
    rule,
    standard,
)
from processkit.core.inheritance.lockfile import Lock, LockEntry, serialize
from processkit.core.kernel import jcs
from processkit.core.kernel.result import exit_code
from processkit.core.kernel.schemas import ID_BASE
from processkit.core.operations import (
    get_context,
    get_item,
    list_items,
    validate,
)
from processkit.core.operations.get_item import GetRequest
from processkit.core.operations.list_items import ListRequest
from processkit.core.operations.validate import ValidateRequest

PROVENANCE = ID_BASE + "inheritance/provenance.schema.json"
STATUS = ID_BASE + "status.schema.json"
LOCK = "/repo/processkit.lock"
AMEND = dict(
    reason="public API must version endpoints",
    ruleLevels=[{"rule": "API-002", "level": "MUST"}],
)


def codes(done) -> list[str]:
    return [made.code for made in done.diagnostics]


def listed(project: Project, ctx=None):
    ctx = ctx or make_context(project.fs)
    return list_items.run(ctx, ListRequest("Standard", None, "root"))


def describe(project: Project, name: str):
    ctx = make_context(project.fs)
    return get_item.describe(ctx, GetRequest("Standard", name))


def get(project: Project, name: str, ctx=None):
    ctx = ctx or make_context(project.fs)
    return get_item.get(ctx, GetRequest("Standard", name))


def check(done) -> list[str]:
    return codes(validate.run(make_context(done.fs), ValidateRequest()))


def valid_provenance(value) -> None:
    schemas = services().schemas
    assert not list(schemas.validator(PROVENANCE).iter_errors(value))


def render(done) -> bytes:
    return jcs.canonical_bytes(
        {
            "data": done.data,
            "diagnostics": [made.to_json() for made in done.diagnostics],
            "revision": done.revision,
            "generation": done.generation,
        }
    )


@pytest.mark.req("PK-INH-015", "PK-INH-055", "PK-SEC-002", "PK-INH-010")
def test_journey_1_steps_6_to_9_get_validate_describe() -> None:
    project, base, middle = fixture()
    done = listed(project)
    assert codes(done) == []
    rows = {row["ref"]["name"]: row for row in done.data["items"]}
    assert sorted(rows) == [
        "api-design",
        "code-review",
        "release-notes",
        "secure-coding",
    ]
    for name, row in rows.items():
        origin = row["status"]["provenance"]["origin"]
        expected = "platform" if name[0] in "ar" else "platform/company"
        assert origin["upstream"] == expected
        valid_provenance(row["status"]["provenance"])
        assert row["status"]["uncommitted"] is False
        assert row["status"]["validation"]["outcome"] == "valid"
        assert row["trust"] == "instruction"
    single = get(project, "api-design")
    assert single.data["spec"]["version"] == "2.0.0"
    assert single.data["status"]["source"]["path"] == (
        "context/standards/api-design.json"
    )
    # step 7: a local amend override; validation succeeds
    project.add(override("api-design", "platform", "2.0.0", **AMEND))
    done = validate.run(make_context(project.fs), ValidateRequest())
    assert codes(done) == [] and done.data["outcome"] == "valid"
    assert [row["ref"]["name"] for row in done.data["items"]] == sorted(rows)
    # step 8
    done = describe(project, "api-design")
    item = done.data["item"]
    status = item["status"]
    assert not list(services().schemas.validator(STATUS).iter_errors(status))
    assert status["provenance"]["origin"] == {
        "upstream": "platform",
        "source": middle.source,
        "commit": middle.resolve("main"),
        "path": "context/standards/api-design.json",
    }
    assert status["provenance"]["overrides"] == [
        {
            "declaredAt": {
                "upstream": None,
                "source": None,
                "commit": "a" * 40,
                "path": "context/standards/api-design.json",
            },
            "upstream": "platform",
            "name": "api-design",
            "version": "2.0.0",
            "reason": "public API must version endpoints",
            "effect": "amend",
            "stale": False,
        }
    ]
    assert status["provenance"]["restricted"] is False
    assert item["spec"]["version"] == "2.0.0"
    served = get(project, "api-design").data
    assert [(r["id"], r["level"]) for r in served["spec"]["rules"]] == [
        ("API-001", "MUST"),
        ("API-002", "MUST"),
    ]
    secure = describe(project, "secure-coding").data["item"]["status"]
    assert secure["provenance"]["origin"]["upstream"] == "platform/company"
    assert secure["provenance"]["origin"]["commit"] == base.resolve("v1.0.0")
    assert secure["provenance"]["overrides"] == []
    # step 9: byte-identical
    for name in ("api-design", "secure-coding"):
        assert render(describe(project, name)) == render(
            describe(project, name)
        )
    assert render(listed(project)) == render(listed(project))


@pytest.mark.req("PK-INH-045", "PK-CLI-005", "PK-CLI-043")
def test_journey_9_lock_states_in_commands() -> None:
    project, base, middle = fixture()
    tools = Repo("tools")
    tools.commit("refs/tags/v1")
    declared = [*project.settings["upstreams"], ("tools", tools.source, "v1")]
    project.configure(upstreams=declared)
    # step 2: outdated: an error in validate, a warning elsewhere
    done = validate.run(make_context(project.fs), ValidateRequest())
    assert codes(done) == ["inheritance.lock-outdated"]
    assert done.diagnostics[0].severity == "error"
    assert done.diagnostics[0].fix == (
        "Run processkit fetch, then processkit lock."
    )
    assert done.diagnostics[0].next_action == "run-fetch"
    assert exit_code(done.diagnostics) == 1
    assert done.data["outcome"] == "invalid" and len(done.data["items"]) == 4
    done = listed(project)
    assert codes(done) == ["inheritance.lock-outdated"]
    assert done.diagnostics[0].severity == "warning"
    assert exit_code(done.diagnostics) == 0 and len(done.data["items"]) == 4
    # the same in every form of validate, also for a draft (F-07)
    draft = json.dumps(standard("draft-rule", rules=[rule("DRA-001")])).encode()
    done = validate.run(make_context(project.fs), ValidateRequest(draft=draft))
    assert codes(done) == ["inheritance.lock-outdated"]
    assert done.diagnostics[0].severity == "error"
    # step 4: an invalid lock
    project.fs.put(LOCK, '{"kind": "Lock", "upstreams": []}')
    project.add(standard("local-rule", rules=[rule("LOC-001")]))
    done = validate.run(make_context(project.fs), ValidateRequest())
    assert codes(done) == ["inheritance.lock-invalid"]
    assert done.diagnostics[0].file == "processkit.lock"
    done = listed(project)
    assert codes(done) == ["inheritance.lock-invalid"]
    assert exit_code(done.diagnostics) == 1
    assert [row["ref"]["name"] for row in done.data["items"]] == ["local-rule"]
    # not fetched: data is null, an environment failure with the fix
    project.use(("platform", middle, "main"))
    project.cache.wipe()
    for done in (listed(project), get(project, "api-design")):
        assert set(codes(done)) == {"cli.upstream-not-fetched"}
        assert done.data is None and exit_code(done.diagnostics) == 3
        assert done.diagnostics[0].fix == "Run processkit fetch."


@pytest.mark.req("PK-INH-016", "PK-INH-053", "PK-INH-011", "PK-CONT-018")
def test_journey_5_step_5_stale_and_conflict_in_validate() -> None:
    """N-13: what is served for a conflict and for a stale override."""
    project, base, middle = fixture()
    project.add(
        override("api-design", "platform", "1.9.0", **AMEND),
        standard("code-review", rules=[rule("LOC-001")]),
    )
    done = validate.run(make_context(project.fs), ValidateRequest())
    assert sorted(codes(done)) == [
        "inheritance.conflict",
        "inheritance.override-stale",
    ]
    assert exit_code(done.diagnostics) == 1
    stale = [d for d in done.diagnostics if d.code.endswith("stale")][0]
    assert stale.evidence == {
        "overrideVersion": "1.9.0",
        "upstreamVersion": "2.0.0",
    }
    assert stale.file == "context/standards/api-design.json"
    served = get(project, "api-design").data
    status = served["status"]
    # the stale override still applies; the item keeps its content
    assert status["validation"]["outcome"] == "valid"
    assert [d["code"] for d in status["validation"]["diagnostics"]] == [
        "inheritance.override-stale"
    ]
    assert status["provenance"]["overrides"][0]["stale"] is True
    assert served["spec"]["rules"][1]["level"] == "MUST"
    conflict = get(project, "code-review").data
    assert conflict["status"]["validation"]["outcome"] == "invalid"
    assert "spec" not in conflict
    assert conflict["status"]["provenance"]["origin"]["upstream"] is None


@pytest.mark.req("PK-MODEL-022", "PK-MODEL-066", "PK-MCP-090", "PK-CONT-021")
def test_references_containers_and_profiles_reach_inherited_items() -> None:
    base = company()
    base.add(repos.container("security"))
    base.add(
        standard(
            "hardening",
            rules=[rule("HAR-001")],
            applicability={"profiles": ["backend"]},
        )
    )
    base.configure(profiles=["backend"])
    base.commit("refs/tags/v1.0.0")
    project = Project().store(base).use(("company", base, "v1.0.0"))
    project.add(
        standard(
            "local-rule",
            namespace="security",
            rules=[rule("LOC-001")],
            references=[
                {"title": "Base", "ref": "Standard/secure-coding"},
                {"title": "Gone", "ref": "Standard/absent"},
            ],
        ),
        standard("sibling", rules=[rule("SIB-001")]),
        standard(
            "pointer",
            rules=[rule("POI-001")],
            references=[{"title": "Sibling", "ref": "Standard/sibling"}],
            applicability={"profiles": ["backend", "unknown-profile"]},
        ),
    )
    done = validate.run(make_context(project.fs), ValidateRequest())
    assert sorted(codes(done)) == [
        "content-kinds.undeclared-profile",
        "ontology.unresolved-reference",
    ]
    ctx = make_context(project.fs)
    local = get_item.get(ctx, GetRequest("Standard", "local-rule", "security"))
    references = local.data["status"]["references"]
    assert references[0]["resolved"] is True
    assert references[0]["origin"]["upstream"] == "company"
    assert references[0]["origin"]["path"].endswith("secure-coding.json")
    assert references[1] == {
        "pointer": "/spec/references/1/ref",
        "ref": "Standard/absent",
        "resolved": False,
    }
    pointer = get(project, "pointer").data["status"]["references"]
    assert "origin" not in pointer[0]  # a local target has no origin
    # a local Container named like an inherited one is a conflict
    project.add(repos.container("security"))
    assert "inheritance.conflict" in codes(
        validate.run(make_context(project.fs), ValidateRequest())
    )


@pytest.mark.req("PK-MODEL-041", "PK-MODEL-057", "PK-MODEL-074")
def test_inherited_extensions() -> None:
    extension = {
        "apiVersion": repos.API,
        "kind": "OntologyExtension",
        "metadata": {"name": "incident-management"},
        "spec": {
            "namespace": "example.com",
            "namespaceOwner": "Platform team",
            "concepts": [
                {
                    "name": "Incident",
                    "class": "C",
                    "side": "instance",
                    "description": "An unplanned interruption.",
                    "parts": ["WorkItem", "Service"],
                    "schema": {"type": "object"},
                }
            ],
        },
    }
    base = company()
    base.add(extension)
    base.commit("refs/tags/v1.0.0")
    project = Project().store(base).use(("company", base, "v1.0.0"))
    ctx = make_context(project.fs)
    from processkit.core.operations import ontology

    assert validate.run(ctx, ValidateRequest()).diagnostics == ()
    explained = ontology.explain(make_context(project.fs), "Incident")
    assert explained.data["namespace"] == "example.com"
    own = json.loads(json.dumps(extension))
    own["metadata"]["name"] = "other-extension"
    own["spec"]["concepts"][0]["name"] = "Outage"
    project.add(own)
    done = validate.run(make_context(project.fs), ValidateRequest())
    assert codes(done) == ["ontology.extension-namespace-taken"]
    assert done.diagnostics[0].file.endswith("other-extension.json")


@pytest.mark.req("PK-INH-048", "PK-SEC-001", "PK-SEC-021")
def test_findings_inside_an_upstream_copy_name_the_upstream() -> None:
    """N-14, I-35; PK-TEST-007 inside an upstream copy."""
    base = company()
    broken = standard("broken", rules=[rule("BRO-001")])
    del broken["spec"]["title"]
    base.add(broken)
    base.files["context/standards/huge.json"] = "x" * 1_100_000
    base.files["context/standards/bad.json"] = "{not json"
    base.files["context/standards/deep.json"] = "[" * 200 + "]" * 200
    base.files["context/standards/leak.json"] = (
        "symlink",
        b"../../../etc/hosts",
    )
    base.commit("refs/tags/v1.0.0")
    project = Project().store(base).use(("company", base, "v1.0.0"))
    done = validate.run(make_context(project.fs), ValidateRequest())
    found = {made.file.rsplit("/", 1)[-1]: made for made in done.diagnostics}
    assert {name: made.code for name, made in found.items()} == {
        "broken.json": "content-kinds.missing-field",
        "huge.json": "security.limit-exceeded",
        "bad.json": "security.malformed-input",
        "deep.json": "security.limit-exceeded",
        "leak.json": "storage.symlink-escape",
    }
    for made in done.diagnostics:
        assert made.evidence["upstream"] == "company"
        assert made.file.startswith("context/standards/")
    served = get(project, "broken").data
    assert served["status"]["validation"]["outcome"] == "invalid"
    assert "spec" not in served
    assert served["status"]["provenance"]["origin"]["upstream"] == "company"
    # a file selection of the serving repository selects no upstream file
    ctx = make_context(project.fs)
    project.add(standard("local-rule", rules=[rule("LOC-001")]))
    done = validate.run(ctx, ValidateRequest(files=("context/standards",)))
    assert [row["ref"]["name"] for row in done.data["items"]] == ["local-rule"]


@pytest.mark.req("PK-CLI-042")
def test_a_draft_takes_part_in_the_override_rules() -> None:
    """Baseline N-21."""
    project, base, middle = fixture()
    files = dict(project.fs.files)

    def draft(doc) -> list[str]:
        data = json.dumps(doc).encode()
        done = validate.run(
            make_context(project.fs), ValidateRequest(draft=data)
        )
        return codes(done)

    assert draft(standard("code-review", rules=[rule("DRA-001")])) == [
        "inheritance.conflict"
    ]
    assert draft(override("api-design", "platform", "2.0.0", **AMEND)) == []
    assert draft(override("api-design", "platform", "1.0.0", **AMEND)) == [
        "inheritance.override-stale"
    ]
    assert draft(
        override(
            "secure-coding",
            "platform",
            "1.0.0",
            ruleLevels=[{"rule": "SEC-002", "level": "MAY"}],
        )
    ) == ["inheritance.override-final-rule"]
    assert draft(standard("new-rule", rules=[rule("NEW-001")])) == []
    assert project.fs.files == files and project.fs.written == []


@pytest.mark.req("PK-INH-061", "PK-INH-062", "PK-INH-059")
def test_journey_8_restricted_items_and_the_import_list() -> None:
    base = company()
    base.add(standard("incident-runbook", rules=[rule("INC-001")]))
    base.configure(restricted=["Standard/incident-runbook"])
    base.commit("refs/tags/v1.0.0")
    project = Project().store(base).use(("company", base, "v1.0.0"))
    served = get(project, "incident-runbook")
    provenance = served.data["status"]["provenance"]
    assert provenance["restricted"] is True
    assert provenance["restrictedBy"] == "company"
    valid_provenance(provenance)
    assert "spec" in served.data  # served to the local principal
    serving = Serving(project.fs)
    tool = serving.call("get", kind="Standard", name="incident-runbook")
    assert tool.data["status"]["provenance"] == provenance
    # the operator's import list is checked against the lock (N-27)
    serving = Serving(
        project.fs,
        operator={"inheritance.import-access-rules": ["company", "unknown"]},
    )
    done = serving.call("list", kind="Standard")
    assert codes(done) == ["inheritance.import-unknown-upstream"]
    assert done.diagnostics[0].severity == "warning"
    assert done.diagnostics[0].evidence["upstream"] == "unknown"
    assert len(done.data["items"]) == 3


@pytest.mark.req("PK-MCP-030", "PK-PROD-006", "PK-SEC-002", "PK-CLI-007")
def test_cli_and_mcp_serve_the_same_inherited_items() -> None:
    """PK-TEST-005 with inherited, overridden, and restricted items."""
    project, base, middle = fixture()
    project.add(override("api-design", "platform", "2.0.0", **AMEND))
    serving = Serving(project.fs)
    pairs = [
        (serving.call("list", kind="Standard"), listed(project)),
        (
            serving.call("get", kind="Standard", name="api-design"),
            get(project, "api-design"),
        ),
        (
            serving.call("explain", kind="Standard", name="secure-coding"),
            describe(project, "secure-coding"),
        ),
        (
            serving.call("get_context", task="design an API", level=1),
            get_context.run(
                make_context(project.fs),
                get_context.ContextRequest("design an API", level=1),
            ),
        ),
    ]
    for tool, command in pairs:
        # The cache key binds the access set, which the fakes differ in.
        mine = {k: v for k, v in tool.data.items() if k != "cacheKey"}
        theirs = {k: v for k, v in command.data.items() if k != "cacheKey"}
        assert jcs.canonical_bytes(mine) == jcs.canonical_bytes(theirs)
        assert [d.to_json() for d in tool.diagnostics] == [
            d.to_json() for d in command.diagnostics
        ]
        assert tool.generation == command.generation
    context = pairs[3][0].data
    for entry in [*pairs[0][0].data["items"], *context["items"]]:
        assert entry["ref"]["kind"] == "Standard"
        valid_provenance(entry["status"]["provenance"])
        assert entry["status"]["provenance"]["origin"]["upstream"]
    # an inherited or overridden item never matches by path (N-29)
    by_path = serving.call(
        "get_context", paths=["context/standards/api-design.json"]
    )
    assert by_path.data["items"] == []


@pytest.mark.req("PK-MCP-089", "PK-MCP-047", "PK-INH-045")
def test_health_reports_the_lock_while_reads_keep_serving() -> None:
    """N-02 with F-06: ``blocked`` is a reported state."""
    project, base, middle = fixture()
    serving = Serving(project.fs)

    def outcomes():
        report = serving.session.health(serving.request())
        rows = [
            (c["id"], c["outcome"], c.get("code")) for c in report["checks"]
        ]
        return report["state"], rows[2:]

    assert outcomes() == (
        "healthy",
        [
            ("lock", "passed", None),
            ("upstreams-fetched", "passed", None),
            ("content", "passed", None),
        ],
    )
    project.configure()  # no declaration, a lock with entries
    state, rows = outcomes()
    assert state == "blocked"
    assert rows[0] == ("lock", "failed", "inheritance.lock-outdated")
    assert rows[1] == ("upstreams-fetched", "unavailable", None)
    done = serving.call("get_context", task="design an API", level=0)
    assert codes(done) == ["inheritance.lock-outdated"]
    assert done.diagnostics[0].severity == "warning"
    assert done.data is not None and done.generation
    assert len(serving.call("list", kind="Standard").data["items"]) == 4
    tool = serving.call(
        "validate",
        kind="Standard",
        content=json.dumps(standard("draft", rules=[rule("DRA-001")])),
    )
    assert [d.severity for d in tool.diagnostics] == ["error"]  # F-07
    project.fs.put(LOCK, "{}")
    state, rows = outcomes()
    assert (state, rows[0]) == (
        "blocked",
        ("lock", "failed", "inheritance.lock-invalid"),
    )
    done = serving.call("list", kind="Standard")
    assert codes(done) == ["inheritance.lock-invalid"]
    assert done.data["items"] == []
    project.use(("platform", middle, "main"))
    project.cache.forget(base.source, base.resolve("v1.0.0"))
    state, rows = outcomes()
    assert state == "blocked" and rows == [
        ("lock", "passed", None),
        ("upstreams-fetched", "failed", "cli.upstream-not-fetched"),
        ("content", "unavailable", None),
    ]
    done = serving.call("list", kind="Standard")
    assert codes(done) == ["cli.upstream-not-fetched"]
    assert done.data is None
    report = json.dumps(serving.session.health(serving.request()))
    assert "platform" not in report and "company" not in report


@pytest.mark.req("PK-MCP-042", "PK-MCP-092", "PK-MCP-032", "PK-STORE-003")
def test_the_lock_and_the_cache_are_inputs_of_the_generation() -> None:
    """PK-TEST-004: every input change is seen (mcp journey 9)."""
    project, base, middle = fixture()
    serving = Serving(project.fs)
    first = serving.call("list", kind="Standard")
    loads = serving.manager.loads
    assert serving.call("list", kind="Standard").generation == first.generation
    assert serving.manager.loads == loads  # nothing changed: no load
    # a rebuilt cache with equal content gives the equal generation
    files = {
        path: data
        for path, data in project.fs.files.items()
        if "/.processkit/" in path
    }
    project.cache.wipe()
    gone = serving.call("list", kind="Standard")
    assert gone.data is None and gone.generation is None
    project.store(base, middle)
    assert {
        p: d for p, d in project.fs.files.items() if "/.processkit/" in p
    } == files
    again = serving.call("list", kind="Standard")
    assert again.generation == first.generation
    assert render(again) == render(first)
    # the lock moves to a commit with other content
    middle.add(standard("observability", rules=[rule("OBS-001")]))
    middle.commit()
    project.store(middle).use(("platform", middle, "main"))
    moved = serving.call("list", kind="Standard")
    assert moved.generation != first.generation
    assert len(moved.data["items"]) == 5
    # a commit with equal item bytes: the lock digest still changes
    middle.files["README.md"] = "not an item\n"
    middle.commit()
    project.store(middle).use(("platform", middle, "main"))
    readme = serving.call("list", kind="Standard")
    assert readme.generation != moved.generation
    assert readme.data == moved.data or len(readme.data["items"]) == 5
    # an override is added; a manifest is replaced
    project.add(override("api-design", "platform", "2.0.0", **AMEND))
    amended = serving.call("list", kind="Standard")
    assert amended.generation != readme.generation
    entry = project.entries[0]
    from processkit.adapters import upstream_cache_fs as layout

    manifest = f"/repo/{layout.manifest_path(entry.source, entry.commit)}"
    project.fs.put(manifest, project.fs.files[manifest] + b"{}\n")
    damaged = serving.call("list", kind="Standard")
    assert codes(damaged) == ["cli.upstream-not-fetched"]


@pytest.mark.req("PK-STORE-041", "PK-STORE-062")
def test_uncommitted_state_of_inherited_and_overridden_items() -> None:
    """N-16 with F-13."""
    from fakes import FakeGit

    project, base, middle = fixture()
    project.add(
        override("api-design", "platform", "2.0.0", **AMEND),
        standard("local-rule", rules=[rule("LOC-001")]),
    )
    git = FakeGit()
    done = listed(project, make_context(project.fs, git))
    assert done.revision["uncommitted"] is False
    assert not any(r["status"]["uncommitted"] for r in done.data["items"])
    clean = done.generation
    git.unstaged.add("context/standards/api-design.json")
    done = listed(project, make_context(project.fs, git))
    states = {
        r["ref"]["name"]: r["status"]["uncommitted"] for r in done.data["items"]
    }
    assert states == {
        "api-design": True,
        "code-review": False,
        "local-rule": False,
        "release-notes": False,
        "secure-coding": False,
    }
    assert done.revision["uncommitted"] is True
    assert done.generation != clean
    git.unstaged.clear()
    git.untracked.add("processkit.lock")
    done = listed(project, make_context(project.fs, git))
    assert done.revision["uncommitted"] is True
    assert not any(r["status"]["uncommitted"] for r in done.data["items"])
    # before the first commit inherited items are still committed
    done = listed(project, make_context(project.fs, FakeGit(commit=None)))
    states = {
        r["ref"]["name"]: r["status"]["uncommitted"] for r in done.data["items"]
    }
    assert states["secure-coding"] is False and states["local-rule"] is True
    status = get(project, "api-design").data["status"]
    assert status["source"]["path"] == "context/standards/api-design.json"
    upstream_file = middle.commits[middle.resolve("main")][
        "context/standards/api-design.json"
    ]
    import hashlib

    assert status["digest"] == (
        "sha256:" + hashlib.sha256(upstream_file.encode()).hexdigest()
    )


@pytest.mark.req("PK-MCP-090")
def test_profiles_of_upstreams_are_known_only_when_fetched() -> None:
    """Baseline N-26."""
    base = company()
    base.configure(profiles=["backend"])
    base.commit("refs/tags/v1.0.0")
    project = (
        Project().store(base).use(("company", base, "v1.0.0"), profiles=["cli"])
    )
    serving = Serving(project.fs)
    state = serving.manager.current()
    assert state.known_profiles == ("cli", "backend")
    done = serving.call("get_context", profiles=["backend"])
    assert codes(done) == []
    done = serving.call("get_context", profiles=["nope"])
    assert codes(done) == ["mcp-context-serving.unknown-profile"]
    project.cache.wipe()
    assert serving.manager.current().known_profiles == ("cli",)


@pytest.mark.req("PK-INH-003", "PK-INH-021", "PK-SEC-005")
def test_reads_never_write_and_never_reach_a_fetcher() -> None:
    """Journey 7 on fakes: a read-only cache, no fetcher anywhere."""
    project, base, middle = fixture()
    project.add(override("api-design", "platform", "2.0.0", **AMEND))
    before = dict(project.fs.files)
    ctx = make_context(project.fs)
    cache = ctx.upstreams.cache(project.fs, "/repo")
    for call in (
        cache.clean,
        lambda: cache.stage("/x", "a" * 40),
        lambda: cache.put_resolution("/x", "main", "a" * 40),
        lambda: cache.drop("/x", "a" * 40),
    ):
        with pytest.raises(PermissionError):
            call()
    serving = Serving(project.fs)
    for tool, arguments in (
        ("get_context", {"task": "anything"}),
        ("list", {"kind": "Standard"}),
        ("explain", {"kind": "Standard", "name": "api-design"}),
    ):
        assert serving.call(tool, **arguments).data is not None
    validate.run(make_context(project.fs), ValidateRequest())
    assert project.fs.files == before and project.fs.written == []
    entry = LockEntry("x", "/x", "main", "a" * 40, "sha256:" + "0" * 64)
    assert serialize(Lock.of([entry]))  # the lock model has no I/O
