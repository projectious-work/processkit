"""Read operations over fakes (WP-14)."""

from __future__ import annotations

import json
from dataclasses import replace

import pytest

from fakes import repos
from fakes.context import TOML, make_context, services
from processkit.core.kernel.result import exit_code
from processkit.core.operations import (
    config_view,
    get_item,
    ontology,
    unavailable,
    validate,
    version,
)
from processkit.core.operations.get_item import GetRequest
from processkit.core.operations.validate import ValidateRequest

S = services()
B = "https://schemas.projectious.work/processkit/v1/"


def check(name: str, data) -> None:
    S.schemas.validator(B + name).validate(data)


def codes(done) -> list[str]:
    return [d.code for d in done.diagnostics]


def ctx_of(*docs, **kwargs):
    fs = repos.repo(*docs, **kwargs)
    return make_context(fs), fs


@pytest.mark.req("PK-OUT-005", "PK-OUT-010")
def test_version() -> None:
    ctx, _ = ctx_of()
    ctx.root = None
    done = version.run(ctx)
    check("cli/version.schema.json", done.data)
    assert done.root is None and done.revision is None
    assert done.data["ontologyVersion"] == "1.0.0"
    assert done.data["contentApiVersions"] == ["processkit.projectious.work/v1"]
    assert done.data["release"] == "1.0.0-beta.1.dev.0"


@pytest.mark.req("PK-CLI-043", "PK-PROD-012")
def test_validate_repository_type_name_and_files() -> None:
    bad = repos.standard("bad-rule", foo=1)
    ctx, fs = ctx_of(repos.standard("example-rule"), repos.mcp_server(), bad)
    whole = validate.run(ctx, ValidateRequest())
    assert (
        whole.data["outcome"] == "invalid" and exit_code(whole.diagnostics) == 1
    )
    refs = [(r["ref"]["kind"], r["ref"]["name"]) for r in whole.data["items"]]
    assert refs == [
        ("Standard", "bad-rule"),
        ("Standard", "example-rule"),
        ("MCPServer", "issue-tracker"),
    ]
    row = whole.data["items"][1]
    S.schemas.validator(B + "status.schema.json#/$defs/listStatus").validate(
        row["status"]
    )
    assert row["status"]["validation"] == {"outcome": "valid"}
    assert (
        whole.data["items"][0]["status"]["validation"]["outcome"] == "invalid"
    )
    one = validate.run(ctx, ValidateRequest("standard", ("example-rule",)))
    assert one.data == {"outcome": "valid", "items": [row]} and codes(one) == []
    kind = validate.run(ctx, ValidateRequest("mcp"))
    assert [r["ref"]["name"] for r in kind.data["items"]] == ["issue-tracker"]
    missing = validate.run(ctx, ValidateRequest("standard", ("nope",)))
    assert codes(missing) == ["mcp-context-serving.item-not-found"]
    assert exit_code(missing.diagnostics) == 2
    files = validate.run(
        ctx,
        ValidateRequest(
            files=("context/standards/example-rule.json", "context/standards")
        ),
    )
    assert len(files.data["items"]) == 2 and files.data["outcome"] == "invalid"
    single = validate.run(
        ctx, ValidateRequest(files=("context/standards/example-rule.json",))
    )
    assert single.data["outcome"] == "valid" and len(single.data["items"]) == 1
    assert validate.run(ctx, ValidateRequest(files=("context",))).data["items"]
    repos.put(fs, "notes/other.json", repos.standard("other"))
    outside = validate.run(ctx, ValidateRequest(files=("notes/other.json",)))
    assert codes(outside) == ["storage.undeclared-path"]
    assert outside.diagnostics[0].category == "usage"
    assert exit_code(outside.diagnostics) == 2
    assert codes(
        validate.run(ctx, ValidateRequest(files=("/elsewhere/x.json",)))
    ) == ["storage.undeclared-path"]
    assert codes(validate.run(ctx, ValidateRequest("widgets"))) == [
        "content-kinds.unknown-kind"
    ]
    assert whole.data == validate.run(ctx, ValidateRequest()).data


@pytest.mark.req("PK-CLI-042", "PK-CONT-012", "PK-CONT-022")
def test_validate_draft() -> None:
    ctx, fs = ctx_of(repos.standard("example-rule"))
    draft = repos.standard("draft-rule", foo=1)
    done = validate.run(ctx, ValidateRequest(draft=repos.dumps(draft).encode()))
    check("mcp-context-serving/validate-result.schema.json", done.data)
    assert done.data == {"kind": "Standard", "outcome": "invalid"}
    assert [(d.code, d.file, d.pointer) for d in done.diagnostics] == [
        ("ontology.unknown-field", "-", "/spec/foo")
    ]
    assert done.diagnostics[0].constraint.endswith("additionalProperties")
    assert fs.written == []
    nameless = dict(draft)
    del nameless["kind"]
    typed = validate.run(
        ctx, ValidateRequest("standard", draft=repos.dumps(nameless).encode())
    )
    assert typed.data == done.data
    assert [d.to_json() for d in typed.diagnostics] == [
        d.to_json() for d in done.diagnostics
    ]
    untyped = validate.run(
        ctx, ValidateRequest(draft=repos.dumps(nameless).encode())
    )
    assert untyped.data is None and codes(untyped) == ["ontology.missing-field"]
    assert exit_code(untyped.diagnostics) == 1
    good = validate.run(
        ctx, ValidateRequest(draft=repos.dumps(repos.standard("x")).encode())
    )
    assert good.data == {"kind": "Standard", "outcome": "valid"} and not codes(
        good
    )
    edit = validate.run(
        ctx,
        ValidateRequest(
            draft=repos.dumps(repos.standard("example-rule")).encode()
        ),
    )
    assert codes(edit) == []
    work = {
        "apiVersion": repos.API,
        "kind": "WorkItem",
        "metadata": {"name": "t"},
        "spec": {},
    }
    assert codes(
        validate.run(ctx, ValidateRequest(draft=json.dumps(work).encode()))
    ) == ["ontology.instance-kind"]
    skill = repos.skill(
        parts=[
            {"path": "SKILL.md", "role": "normative"},
            {"path": "missing.md", "role": "explanatory"},
        ]
    )
    assert (
        codes(
            validate.run(
                ctx, ValidateRequest("skill", draft=repos.dumps(skill).encode())
            )
        )
        == []
    )
    record = validate.run(
        ctx, ValidateRequest("dr", draft=repos.decision().encode())
    )
    assert record.data == {"kind": "DecisionRecord", "outcome": "valid"}
    refs = repos.standard(
        "y", references=[{"title": "t", "ref": "Standard/none"}]
    )
    assert codes(
        validate.run(ctx, ValidateRequest(draft=repos.dumps(refs).encode()))
    ) == ["ontology.unresolved-reference"]
    huge = validate.run(ctx, ValidateRequest("std", draft=b" " * (1048577)))
    assert codes(huge) == ["security.limit-exceeded"]
    assert huge.diagnostics[0].file == "-"
    broken = validate.run(ctx, ValidateRequest(draft=b'{"kind": '))
    assert codes(broken) == ["security.malformed-input"] and broken.data is None


@pytest.mark.req("PK-CLI-040", "PK-MODEL-062")
def test_get_levels_and_arguments() -> None:
    ctx, _ = ctx_of(
        repos.standard("example-rule"),
        repos.container("team-a"),
        repos.standard("team-rule", namespace="team-a"),
    )
    default = get_item.get(ctx, GetRequest("standard", "example-rule"))
    assert (
        default.data["disclosure"]["level"] == 1
        and default.command == "get item"
    )
    check("status.schema.json", default.data["status"])
    assert default.names == ("Standard/root/example-rule",)
    section = get_item.get(
        ctx, GetRequest("std", "example-rule", section="details")
    )
    assert section.data["disclosure"]["level"] == 2
    assert section.data["disclosure"]["section"]["id"] == "details"
    zero = get_item.get(ctx, GetRequest("Standards", "example-rule", level=0))
    assert "rules" not in zero.data["spec"]
    for request in (
        GetRequest("std", "example-rule", level=2),
        GetRequest("std", "example-rule", level=0, section="details"),
        GetRequest("std", "example-rule", level=1, section="details"),
        GetRequest("std", "example-rule", level=3),
    ):
        done = get_item.get(ctx, request)
        assert codes(done) == ["mcp-context-serving.invalid-argument"]
        assert exit_code(done.diagnostics) == 2 and done.data is None
    lost = get_item.get(ctx, GetRequest("std", "example-rule", section="nope"))
    assert codes(lost) == ["content-kinds.unknown-section"]
    assert exit_code(lost.diagnostics) == 2
    for request in (
        GetRequest("std", "Example-Rule"),
        GetRequest("std", "team-rule"),
        GetRequest("std", "example-rule", namespace="team-a"),
    ):
        assert codes(get_item.get(ctx, request)) == [
            "mcp-context-serving.item-not-found"
        ]
    scoped = get_item.get(
        ctx, GetRequest("std", "team-rule", namespace="team-a")
    )
    assert scoped.data["metadata"]["namespace"] == "team-a"
    assert codes(get_item.get(ctx, GetRequest("widget", "x"))) == [
        "content-kinds.unknown-kind"
    ]


@pytest.mark.req("PK-MODEL-014")
def test_describe() -> None:
    ctx, fs = ctx_of(repos.standard("git-branching", alwaysOn=True))
    done = get_item.describe(ctx, GetRequest("Standard", "git-branching"))
    check("mcp-context-serving/explain-result.schema.json", done.data)
    status = done.data["item"]["status"]
    check("status.schema.json", status)
    data = fs.files["/repo/context/standards/git-branching.json"]
    import hashlib

    assert status["digest"] == "sha256:" + hashlib.sha256(data).hexdigest()
    assert status["source"]["path"] == "context/standards/git-branching.json"
    assert status["validation"]["outcome"] == "valid"
    assert done.data["applicability"] == {
        "alwaysOn": True,
        "profiles": ["*"],
        "labels": {"area": "replace-with-area"},
        "triggers": done.data["item"]["spec"]["triggers"],
        "withinPin": None,
    }
    assert done.data["item"]["disclosure"] == {"level": 0}


@pytest.mark.req("PK-MODEL-057", "PK-CLI-049")
def test_api_resources_and_explain() -> None:
    ctx, _ = ctx_of()
    listed = ontology.api_resources(ctx)
    check("ontology-registry.schema.json", listed.data)
    assert len(listed.data["concepts"]) == 90
    assert len(listed.data["relationTypes"]) == 8
    names = [c["name"] for c in listed.data["concepts"]]
    assert names == sorted(names)
    container = ontology.explain(ctx, "container").data
    assert (container["side"], container["schema"]["form"]) == (
        "definition",
        "closed-schema",
    )
    work = ontology.explain(ctx, "WorkItem").data
    assert (work["side"], work["schema"]["form"]) == (
        "instance",
        "vocabulary-fragment",
    )
    policy = ontology.explain(ctx, "Policy").data
    for token in ("std", "Standard", "standards", "STD"):
        assert ontology.explain(ctx, token).data == policy
    assert ontology.explain(ctx, "mcp").data["name"] == "Service"
    lost = ontology.explain(ctx, "NoSuchConcept")
    assert codes(lost) == ["ontology.unknown-concept"]
    assert exit_code(lost.diagnostics) == 2


@pytest.mark.req("PK-CONFIG-007")
def test_config_view_and_stubs() -> None:
    ctx, _ = ctx_of(toml=TOML + 'profiles = ["cli"]\n')
    done = config_view.run(ctx)
    check("cli/config-report.schema.json", done.data)
    assert done.data["files"] == [
        {"layer": "project", "path": "/repo/processkit.toml", "loaded": True},
        {"layer": "operator", "path": None, "loaded": False},
    ]
    # Every command is implemented: no stub is left. The interim
    # mechanism is exercised with a release table that names one.
    assert unavailable.later_phase_commands(ctx) == {}
    release = {**ctx.services.release, "laterPhaseCommands": {"later": "PK9"}}
    ctx.services = replace(ctx.services, release=release)
    stub = unavailable.run(ctx, "later")
    assert codes(stub) == ["cli.command-unavailable"]
    assert exit_code(stub.diagnostics) == 3 and stub.data is None


@pytest.mark.req("PK-CLI-005")
def test_declared_upstream_without_fetch_is_an_environment_failure() -> None:
    from fakes.inheritance import fixture

    project, _, _ = fixture()
    project.cache.wipe()
    ctx = make_context(project.fs)
    done = validate.run(ctx, ValidateRequest())
    assert codes(done) == ["cli.upstream-not-fetched"]
    assert done.data is None and exit_code(done.diagnostics) == 3
    project, base, _ = fixture()
    project.cache.forget(base.source, base.resolve("v1.0.0"))
    done = validate.run(make_context(project.fs), ValidateRequest())
    assert codes(done) == ["cli.upstream-not-fetched"]
    made = done.diagnostics[0]
    assert made.next_action == "run-fetch"
    assert "platform/company" in made.message
    assert made.evidence == {"upstream": "platform/company"}
    assert made.fix == "Run processkit fetch."
    assert exit_code(done.diagnostics) == 3
