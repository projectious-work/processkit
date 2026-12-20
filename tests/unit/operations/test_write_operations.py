"""Write operations over fakes (WP-15)."""

from __future__ import annotations

import json

import pytest

from fakes import FakeConfirmer, FakeGit, MemoryFS, repos
from fakes.context import make_context, services
from processkit.core.kernel.result import exit_code
from processkit.core.operations import apply, create, init, validate
from processkit.core.operations import format as format_op
from processkit.core.operations.apply import ApplyRequest
from processkit.core.operations.create import CreateRequest
from processkit.core.operations.format import FormatRequest
from processkit.core.operations.init import InitRequest
from processkit.core.ports import CONFIRMED
from processkit.core.writes.gitignore import BLOCK

S = services()
B = "https://schemas.projectious.work/processkit/v1/"
MODES = ("none", "client", "server")


def codes(done) -> list[str]:
    return [d.code for d in done.diagnostics]


def ctx_of(*docs, git=None, **kwargs):
    fs = repos.repo(*docs, **kwargs)
    return make_context(fs, git), fs


def fresh() -> tuple:
    fs = MemoryFS("/repo")
    fs.put("/repo/README.md", "x\n")
    ctx = make_context(fs)
    del fs.files["/repo/processkit.toml"]
    return ctx, fs


@pytest.mark.req("PK-STORE-060", "PK-CLI-034", "PK-CLI-037", "PK-CLI-038")
def test_init_plans_confirms_and_writes() -> None:
    ctx, fs = fresh()
    dry = init.run(ctx, InitRequest(dry_run="client"))
    S.schemas.validator(B + "cli/plan.schema.json").validate(dry.plan)
    assert [c["path"] for c in dry.plan["changes"]] == [
        ".gitignore",
        "processkit.toml",
    ]
    assert dry.plan["confirmationRequired"] and dry.plan["operation"] == "init"
    assert dry.changes == () and fs.written == [] and dry.data is None
    refused = init.run(ctx, InitRequest())
    assert codes(refused) == ["cli.confirmation-required"] and fs.written == []
    done = init.run(ctx, InitRequest(yes=True))
    assert codes(done) == []
    assert [c["path"] for c in done.changes] == [
        ".gitignore",
        "processkit.toml",
    ]
    assert fs.files["/repo/processkit.toml"] == (
        b'schema-version = 1\n\n[content]\ndirectory = "context"\n'
    )
    assert fs.files["/repo/.gitignore"] == BLOCK and "/repo/context" in fs.dirs
    again = init.run(ctx, InitRequest(yes=True))
    assert codes(again) == ["cli.already-initialized"]
    assert exit_code(again.diagnostics) == 4 and again.changes == ()
    assert again.plan["changes"] == []


@pytest.mark.req("PK-CLI-015", "PK-CLI-037", "PK-CLI-038")
def test_init_keeps_project_lines_and_plans_replace_of_changed_config() -> None:
    ctx, fs = fresh()
    fs.put("/repo/.gitignore", "*.pyc\n")
    init.run(ctx, InitRequest(yes=True))
    assert fs.files["/repo/.gitignore"] == b"*.pyc\n" + BLOCK
    fs.put(
        "/repo/processkit.toml", fs.files["/repo/processkit.toml"] + b"# x\n"
    )
    again = init.run(ctx, InitRequest(yes=True))
    assert [(c["path"], c["action"]) for c in again.plan["changes"]] == [
        ("processkit.toml", "replace")
    ]
    assert codes(again) == ["cli.already-initialized"]
    ctx2, fs2 = fresh()
    fs2.put("/repo/.gitignore", b"a\n" + BLOCK)
    done = init.run(ctx2, InitRequest(yes=True))
    assert [c["path"] for c in done.changes] == ["processkit.toml"]


@pytest.mark.req("PK-CLI-052")
@pytest.mark.parametrize("mode", MODES)
def test_dry_run_matrix_for_each_writing_command(mode: str) -> None:
    ctx, fs = fresh()
    done = init.run(ctx, InitRequest(dry_run=mode, yes=True))
    assert (fs.written != []) == (mode == "none") and codes(done) == []
    ctx, fs = ctx_of()
    done = create.run(ctx, CreateRequest("standard", "r", dry_run=mode))
    assert (fs.written != []) == (mode == "none") and codes(done) == []
    assert done.names == ("Standard/root/r",) and done.plan["changes"]
    assert (done.changes != ()) == (mode == "none")
    ctx, fs = ctx_of()
    fs.put("/drafts/new.json", repos.dumps(repos.standard("new-rule")))
    done = apply.run(ctx, ApplyRequest(("/drafts/new.json",), dry_run=mode))
    assert (fs.written != []) == (mode == "none") and codes(done) == []
    ctx, fs = ctx_of()
    fs.put("/repo/context/standards/a.json", json.dumps(repos.standard("a")))
    done = format_op.run(ctx, FormatRequest(dry_run=mode, yes=True))
    assert (fs.written != []) == (mode == "none") and codes(done) == []
    assert done.names == ("Standard/root/a",)


@pytest.mark.req("PK-CONT-020")
def test_create_from_each_template() -> None:
    ctx, fs = ctx_of(repos.container("team-a"))
    expected = {
        "standard": ["context/standards/x.json"],
        "ProcessSpecification": ["context/processes/x.json"],
        "sk": ["context/skills/x/SKILL.md", "context/skills/x/skill.json"],
        "mcpservers": ["context/mcp-servers/x.json"],
        "DR": ["context/decisions/x.md"],
    }
    for token, paths in expected.items():
        done = create.run(ctx, CreateRequest(token, "x"))
        assert codes(done) == [], token
        assert [c["path"] for c in done.changes] == paths
        assert all(c["action"] == "create" for c in done.changes)
    made = json.loads(fs.files["/repo/context/standards/x.json"])
    assert (
        made["metadata"]["name"] == "x" and "namespace" not in made["metadata"]
    )
    assert (
        fs.files["/repo/context/standards/x.json"] == repos.dumps(made).encode()
    )
    assert b"name: x\n" in fs.files["/repo/context/skills/x/SKILL.md"]
    record = fs.files["/repo/context/decisions/x.md"].decode()
    assert record == repos.template("decision-record.template.md").replace(
        "name: example-decision", "name: x"
    )
    whole = validate.run(make_context(fs), validate.ValidateRequest())
    assert codes(whole) == [] and len(whole.data["items"]) == 6
    scoped = create.run(ctx, CreateRequest("standard", "team-rule", "team-a"))
    assert scoped.names == ("Standard/team-a/team-rule",)
    made = json.loads(fs.files["/repo/context/standards/team-rule.json"])
    assert made["metadata"]["namespace"] == "team-a"
    create.run(ctx, CreateRequest("dr", "scoped", "team-a"))
    text = fs.files["/repo/context/decisions/scoped.md"].decode()
    assert "  name: scoped\n  namespace: team-a\n" in text
    assert (
        codes(validate.run(make_context(fs), validate.ValidateRequest())) == []
    )


@pytest.mark.req("PK-CONT-020", "PK-STORE-013")
def test_create_failures() -> None:
    ctx, fs = ctx_of(
        repos.standard("taken", owner="Me"), repos.container("team-a")
    )
    cases = (
        (CreateRequest("nosuchkind", "x"), "content-kinds.unknown-kind"),
        (CreateRequest("Document", "x"), "content-kinds.no-template"),
        (CreateRequest("container", "team-b"), "content-kinds.no-template"),
        (CreateRequest("Standard", "Bad_Name"), "content-kinds.invalid-name"),
        (CreateRequest("Standard", "../../escape"), "storage.path-traversal"),
        (CreateRequest("Standard", "a/b"), "content-kinds.invalid-name"),
    )
    for request, code in cases:
        done = create.run(ctx, request)
        assert codes(done) == [code], request
        assert exit_code(done.diagnostics) == 2 and done.plan is None
    lost = create.run(ctx, CreateRequest("Standard", "x", "nowhere"))
    assert codes(lost) == ["ontology.unknown-namespace"]
    other = create.run(ctx, CreateRequest("Standard", "taken", "team-a"))
    assert codes(other) == ["ontology.duplicate-name"]
    assert fs.written == []
    again = create.run(ctx, CreateRequest("Standard", "taken"))
    assert codes(again) == ["cli.confirmation-required"]
    assert again.plan["changes"][0]["action"] == "replace"


@pytest.mark.req("PK-CLI-053")
def test_apply_creates_replaces_and_never_deletes() -> None:
    ctx, fs = ctx_of(repos.standard("example-rule"))
    new = repos.standard("new-rule")
    changed = repos.standard("example-rule", owner="Someone else")
    bad = repos.standard("bad-rule", foo=1)
    fs.put("/drafts/new-rule.json", json.dumps(new))
    fs.put("/drafts/example-rule.json", repos.dumps(changed))
    fs.put("/drafts/other-rule.json", repos.dumps(repos.standard("other-rule")))
    fs.put("/drafts/bad-rule.json", repos.dumps(bad))
    fs.put("/same/new-rule.json", json.dumps(new))
    done = apply.run(ctx, ApplyRequest(("/drafts/new-rule.json",)))
    assert codes(done) == [] and done.command == "apply" and done.data is None
    assert [(c["path"], c["action"]) for c in done.changes] == [
        ("context/standards/new-rule.json", "create")
    ]
    target = "/repo/context/standards/new-rule.json"
    assert fs.files[target] == repos.dumps(new).encode()
    refused = apply.run(ctx, ApplyRequest(("/drafts/example-rule.json",)))
    assert codes(refused) == ["cli.confirmation-required"]
    assert refused.plan["changes"][0]["action"] == "replace"
    ctx.confirmer = FakeConfirmer(CONFIRMED)
    replaced = apply.run(
        ctx, ApplyRequest(("/drafts/example-rule.json",), yes=True)
    )
    assert [c["path"] for c in replaced.changes] == [
        "context/standards/example-rule.json"
    ]
    before = dict(fs.files)
    nothing = apply.run(
        ctx,
        ApplyRequest(("/drafts/new-rule.json", "/drafts/example-rule.json")),
    )
    assert nothing.plan["changes"] == [] and nothing.changes == ()
    assert codes(nothing) == [] and fs.files == before
    failed = apply.run(
        ctx,
        ApplyRequest(
            ("/drafts/other-rule.json", "/drafts/bad-rule.json"), yes=True
        ),
    )
    assert codes(failed) == ["ontology.unknown-field"] and failed.plan is None
    assert "bad-rule" in failed.diagnostics[0].file
    assert exit_code(failed.diagnostics) == 1 and fs.files == before
    same = apply.run(ctx, ApplyRequest(("/same",), yes=True))
    assert same.plan["changes"] == [] and fs.files == before
    piped = apply.run(
        ctx, ApplyRequest(draft=fs.files["/drafts/other-rule.json"], yes=True)
    )
    assert piped.names == ("Standard/root/other-rule",)
    assert "/repo/context/standards/other-rule.json" in fs.files
    missing = apply.run(ctx, ApplyRequest(("/drafts/none.json",)))
    assert codes(missing) == ["cli.io-error"]


@pytest.mark.req("PK-CLI-053")
def test_apply_documents_of_other_shapes() -> None:
    ctx, fs = ctx_of(
        repos.container("team-a"), repos.standard("mine", "team-a")
    )
    fs.put("/d/dr.md", repos.decision())
    fs.put("/d/readme.md", "# no front matter\n")
    fs.put("/d/skill/skill.json", repos.dumps(repos.skill("s1")))
    fs.put("/d/skill/SKILL.md", "---\nname: s1\n---\nBody\n")
    fs.put("/d/skill/notes.md", "---\nx: 1\n---\n")
    done = apply.run(ctx, ApplyRequest(("/d",)))
    assert codes(done) == []
    assert [c["path"] for c in done.changes] == [
        "context/decisions/trunk-based.md",
        "context/skills/s1/SKILL.md",
        "context/skills/s1/skill.json",
    ]
    assert done.names == ("DecisionRecord/root/trunk-based", "Skill/root/s1")
    for doc, code in (
        ({"metadata": {"name": "x"}}, "ontology.missing-field"),
        (
            {"kind": "Widget", "metadata": {"name": "x"}},
            "content-kinds.unknown-kind",
        ),
        (
            {"kind": "WorkItem", "metadata": {"name": "x"}},
            "ontology.instance-kind",
        ),
        (repos.standard("mine"), "ontology.duplicate-name"),
    ):
        got = apply.run(ctx, ApplyRequest(draft=json.dumps(doc).encode()))
        assert codes(got) == [code] and got.plan is None


@pytest.mark.req("PK-STORE-050", "PK-STORE-010")
def test_format_rewrites_deterministically() -> None:
    ctx, fs = ctx_of()
    doc = repos.standard("example-rule", summary="é/", x=1)
    raw = json.dumps(doc, indent=4).replace('"x": 1', '"x": 1e2')
    fs.put(
        "/repo/context/standards/example-rule.json", raw.replace("\n", "\r\n")
    )
    record = repos.decision().replace("\n", "\r\n")
    fs.put("/repo/context/decisions/trunk-based.md", record + "\r\n\r\n")
    yaml_record = repos.template("decision-record.template.md").replace(
        "name: example-decision", "name: yaml-one"
    )
    fs.put("/repo/context/decisions/yaml-one.md", yaml_record)
    fs.put("/repo/context/standards/broken.json", '{"a": 1, "a": 2}')
    fs.put(
        "/repo/context/standards/clean.json",
        repos.dumps(repos.standard("clean")),
    )
    dry = format_op.run(ctx, FormatRequest(dry_run="client"))
    assert [(c["path"], c["action"]) for c in dry.plan["changes"]] == [
        ("context/decisions/trunk-based.md", "replace"),
        ("context/standards/example-rule.json", "replace"),
    ]
    assert codes(dry) == ["storage.duplicate-key"] and fs.written == []
    refused = format_op.run(ctx, FormatRequest())
    assert "cli.confirmation-required" in codes(refused) and fs.written == []
    done = format_op.run(ctx, FormatRequest(yes=True))
    assert [c["path"] for c in done.changes] == [
        "context/decisions/trunk-based.md",
        "context/standards/example-rule.json",
    ]
    text = fs.files["/repo/context/standards/example-rule.json"].decode()
    doc["spec"]["x"] = 100.0
    assert text == repos.dumps(doc) and '"x": 100.0' in text and "é/" in text
    assert fs.files["/repo/context/decisions/trunk-based.md"] == (
        repos.decision().encode()
    )
    assert (
        fs.files["/repo/context/decisions/yaml-one.md"] == yaml_record.encode()
    )
    assert (
        fs.files["/repo/context/standards/broken.json"] == b'{"a": 1, "a": 2}'
    )
    again = format_op.run(ctx, FormatRequest(yes=True))
    assert again.plan["changes"] == [] and again.changes == ()


@pytest.mark.req("PK-CLI-043", "PK-STORE-056", "PK-STORE-013")
def test_format_selection_and_refusals() -> None:
    git = FakeGit()
    ctx, fs = ctx_of(repos.container("team-a"), git=git)
    for name in ("a", "b"):
        fs.put(
            f"/repo/context/standards/{name}.json",
            json.dumps(repos.standard(name)),
        )
    one = format_op.run(
        ctx, FormatRequest("standard", ("a",), dry_run="client")
    )
    assert [c["path"] for c in one.plan["changes"]] == [
        "context/standards/a.json"
    ]
    by_file = format_op.run(
        ctx,
        FormatRequest(files=("context/standards/b.json",), dry_run="client"),
    )
    assert [c["path"] for c in by_file.plan["changes"]] == [
        "context/standards/b.json"
    ]
    outside = format_op.run(ctx, FormatRequest(files=("notes/x.json",)))
    assert codes(outside) == ["storage.undeclared-path"]
    git.unstaged.add("context/standards/a.json")
    refused = format_op.run(ctx, FormatRequest(yes=True))
    assert codes(refused) == ["storage.target-not-committed"]
    assert refused.diagnostics[0].file == "context/standards/a.json"
    assert fs.written == [] and exit_code(refused.diagnostics) == 4
    warned = format_op.run(ctx, FormatRequest(dry_run="client"))
    assert [(d.code, d.severity) for d in warned.diagnostics] == [
        ("storage.target-not-committed", "warning")
    ]
    git.unstaged.clear()
    fs.put("/repo/fixtures/rule.json", json.dumps(repos.standard("linked")))
    fs.link("/repo/context/standards/linked.json", "/repo/fixtures/rule.json")
    linked = format_op.run(
        ctx, FormatRequest(files=("context/standards/linked.json",), yes=True)
    )
    assert codes(linked) == ["storage.symlink-escape"] and fs.written == []
    assert linked.changes == ()
