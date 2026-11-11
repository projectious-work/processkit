"""repository-storage@v1 journeys 1, 2, 8, 10, 11, 14: layout, declared
locations, apiVersion, nested repositories, no instance storage."""

from __future__ import annotations

import json
import shutil
import tomllib
from pathlib import Path

import pytest

import helpers_part1 as h

RULE = "context/standards/example-rule.json"


@pytest.fixture
def j1(cli, git, repo):
    return h.journey1(cli, git, repo)


def validate(cli, repo, *args):
    return cli("validate", *args, "-o", "json", cwd=repo)


def standards(cli, repo, *args):
    return cli("get", "Standard", *args, "-o", "json", cwd=repo)


# ---------------------------------------------------------- journey 1 --

@pytest.mark.req("PK-STORE-060", "PK-STORE-042", "PK-STORE-030",
                 "PK-STORE-021", "PK-STORE-057", "PK-PROD-001",
                 "repository-storage/J1")
def test_init_plans_configuration_and_creates_content_directory(
    cli, repo
):
    doc = h.init_repo(cli, repo)
    assert doc["command"] == "init"
    h.assert_schema(doc, "cli", "result-envelope.schema.json")
    plan = doc["plan"]["changes"]
    for entry in plan:
        h.assert_schema(entry, "repository-storage",
                        "file-change.schema.json")
    paths = [e["path"] for e in plan]
    assert paths == sorted(paths)
    assert "processkit.toml" in paths
    # init plans configuration and the ignore-file block only: no item,
    # schema, or template file.
    assert set(paths) <= {"processkit.toml", ".gitignore"}
    toml_entry = next(e for e in plan if e["path"] == "processkit.toml")
    assert toml_entry["action"] == "create"
    assert toml_entry["digest_before"] is None
    assert toml_entry["digest_after"] == h.file_digest(
        repo / "processkit.toml")
    assert doc["changes"] == plan

    config = tomllib.loads((repo / "processkit.toml").read_text("utf-8"))
    assert config["content"]["directory"] == "context"
    assert config["schema-version"] == 1
    assert (repo / "context").is_dir()
    assert set(h.repo_files(repo)) <= {"processkit.toml", ".gitignore"}
    assert h.temp_files(repo) == []


@pytest.mark.req("PK-STORE-002", "PK-STORE-045", "PK-STORE-046",
                 "PK-STORE-030", "PK-STORE-031", "PK-STORE-011",
                 "PK-STORE-053", "PK-STORE-054", "PK-STORE-004",
                 "PK-STORE-010", "PK-STORE-049", "PK-PROD-001",
                 "repository-storage/J1")
def test_journey_1_layout(cli, git, repo):
    h.journey1(cli, git, repo, commit=False)
    h.assert_ok(validate(cli, repo))

    files = h.repo_files(repo)
    # One file per item at its declared location; nothing else, so no
    # schema or template file was copied into the repository.
    assert set(files) == h.J1_FILES

    for path, kind in [
        (RULE, "Standard"),
        ("context/skills/example-skill/skill.json", "Skill"),
        ("context/mcp-servers/example-server.json", "MCPServer"),
    ]:
        text = files[path].decode("utf-8")
        item = json.loads(text)
        assert item["kind"] == kind
        assert item["apiVersion"] == h.API
        stem = path.split("/")[-2 if kind == "Skill" else -1]
        assert item["metadata"]["name"] == stem.removesuffix(".json")
        # written by processkit: deterministic serialization
        assert text == h.dump(item), path

    skill_md = files["context/skills/example-skill/SKILL.md"].decode()
    assert skill_md == h.example("skill.template.md")

    # `.processkit/`, if created, is never proposed for commit.
    changed = h.porcelain(git, repo)
    assert not [p for p in changed if p.startswith(".processkit")]
    if (repo / ".processkit").exists():
        assert (repo / ".processkit").is_dir()

    served = {
        "Standard": ["example-rule"],
        "Skill": ["example-skill"],
        "MCPServer": ["example-server"],
        "DecisionRecord": ["example-decision"],
        "Document": ["guide"],
    }
    for kind, names in served.items():
        result = cli("get", kind, "-o", "json", cwd=repo)
        assert h.list_names(result) == names, kind


@pytest.mark.req("PK-STORE-002", "PK-STORE-045",
                 "repository-storage/J1")
@pytest.mark.parametrize(
    ("kind", "name", "path"),
    [
        ("Standard", "example-rule", RULE),
        ("Skill", "example-skill",
         "context/skills/example-skill/skill.json"),
        ("MCPServer", "example-server",
         "context/mcp-servers/example-server.json"),
        ("DecisionRecord", "example-decision",
         "context/decisions/example-decision.md"),
        ("Document", "guide", "context/documents/guide.md"),
    ],
)
def test_each_item_is_attributed_to_its_declared_location(
    cli, j1, kind, name, path
):
    result = cli("get", kind, name, "-o", "json", cwd=j1)
    status = h.assert_ok(result)["data"]["status"]
    assert status["source"]["path"] == path
    if kind != "Document":
        assert status["digest"] == h.file_digest(j1 / path)


@pytest.mark.req("PK-STORE-045", "PK-STORE-002")
@pytest.mark.parametrize(
    ("item", "path"),
    [
        (h.process_spec("ticket-flow"),
         "context/processes/ticket-flow.json"),
        (h.container("engineering"),
         "context/ontology/containers/engineering.json"),
        (h.binding("rule-related", "related-to",
                   "Standard/example-rule", "Skill/example-skill"),
         "context/ontology/bindings/rule-related.json"),
        (h.extension(),
         "context/ontology/extensions/incident-management.json"),
    ],
)
def test_fixed_locations_of_the_other_kinds(cli, j1, item, path):
    assert h.rel(j1, h.item_path(j1, item)) == path
    h.write_item(j1, item)
    h.assert_ok(validate(cli, j1))
    kind = item["kind"]
    name = item["metadata"]["name"]
    result = cli("get", kind, name, "-o", "json", cwd=j1)
    data = h.assert_ok(result)["data"]
    assert data["status"]["source"]["path"] == path


@pytest.mark.req("PK-STORE-045")
def test_configuration_cannot_move_a_kind_location(cli, j1):
    """Locations are fixed; processkit.toml has a closed schema and no
    key that relocates a kind."""
    h.append_toml(j1, '\n[locations]\nStandard = "rules"\n')
    result = validate(cli, j1)
    assert result.returncode == h.EXIT_VALIDATION, h.describe_run(result)
    h.write_json(j1 / "context" / "rules" / "moved.json",
                 h.standard("moved"))
    assert "moved" not in h.served_names(standards(cli, j1))


# ---------------------------------------------------------- journey 2 --

@pytest.mark.req("PK-STORE-002", "repository-storage/J2")
def test_files_outside_declared_locations_are_ignored(cli, j1):
    stray = h.standard("other")
    h.write_json(j1 / "context" / "stray" / "other.json", stray)
    h.write_json(j1 / "notes" / "other.json", stray)
    # not even a broken file outside a declared location is reported
    h.write_text(j1 / "context" / "stray" / "broken.json", "{")

    assert h.list_names(standards(cli, j1)) == ["example-rule"]
    result = validate(cli, j1)
    h.assert_ok(result)
    for diagnostic in h.diagnostics(result):
        assert "stray" not in json.dumps(diagnostic)
        assert "notes/other.json" not in json.dumps(diagnostic)


@pytest.mark.req("PK-STORE-047", "repository-storage/J2")
@pytest.mark.parametrize("command", ["validate", "format"])
def test_path_argument_outside_declared_locations_is_a_usage_error(
    cli, j1, command
):
    h.write_json(j1 / "notes" / "other.json", h.standard("other"))
    before = h.repo_files(j1)
    result = cli(command, "-f", "notes/other.json", "-o", "json", cwd=j1)
    diag = h.assert_diag(result, "storage.undeclared-path",
                         exit_code=h.EXIT_USAGE, category="usage")
    assert "notes/other.json" in json.dumps(diag)
    assert h.repo_files(j1) == before


@pytest.mark.req("PK-STORE-047")
def test_path_argument_inside_a_declared_location_is_read(cli, j1):
    result = validate(cli, j1, "-f", RULE)
    h.assert_ok(result)
    result = validate(cli, j1, "-f", "context/standards")
    h.assert_ok(result)


# ------------------------------------------------ content directory ---

@pytest.mark.req("PK-STORE-042", "repository-storage/J10")
@pytest.mark.parametrize(
    "value",
    ["", "/abs/context", "../context", "a/../context", "..", ".",
     "./", ".git", ".git/context", ".processkit",
     ".processkit/context"],
)
def test_invalid_content_directory(cli, j1, value):
    h.set_content_directory(j1, value)
    result = validate(cli, j1)
    h.assert_diag(result, "storage.invalid-content-directory",
                  exit_code=h.EXIT_USAGE, category="usage")
    result = standards(cli, j1)
    h.assert_diag(result, "storage.invalid-content-directory",
                  exit_code=h.EXIT_USAGE)
    assert h.served_names(result) == []


@pytest.mark.req("PK-STORE-042", "PK-STORE-002")
def test_configured_content_directory_is_the_only_one_read(cli, j1):
    h.set_content_directory(j1, "governance/content")
    h.write_item(j1, h.standard("relocated"),
                 content="governance/content")
    # processkit moves no content; the old location is no longer read
    assert h.list_names(standards(cli, j1)) == ["relocated"]
    status = h.assert_ok(cli(
        "get", "Standard", "relocated", "-o", "json", cwd=j1
    ))["data"]["status"]
    assert status["source"]["path"] == \
        "governance/content/standards/relocated.json"
    assert (j1 / RULE).exists()


@pytest.mark.req("PK-STORE-042")
def test_content_directory_defaults_to_context(cli, j1):
    path = j1 / "processkit.toml"
    lines = [
        line for line in path.read_text("utf-8").splitlines()
        if not line.strip().startswith("directory")
    ]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    assert "directory" not in tomllib.loads(
        path.read_text("utf-8")).get("content", {})
    assert h.list_names(standards(cli, j1)) == ["example-rule"]


# --------------------------------------------------------- journey 10 --

def nested_repo(git, path, with_dir: bool = True, store=None):
    """A directory that is the top level of a nested repository."""
    path.mkdir(parents=True, exist_ok=True)
    if with_dir:
        git("init", "-q", "-b", "main", cwd=path)
        assert (path / ".git").is_dir()
    else:  # a `.git` file, as in a submodule or linked worktree
        store.mkdir(exist_ok=True)
        git("init", "-q", "-b", "main",
            f"--separate-git-dir={store / path.name}", cwd=path)
        assert (path / ".git").is_file()
    return path


@pytest.mark.req("PK-STORE-001", "PK-STORE-044",
                 "repository-storage/J10")
@pytest.mark.parametrize("with_dir", [True, False])
def test_nested_repositories_in_a_location_are_not_read(
    cli, git, j1, with_dir, tmp_path
):
    store = tmp_path / "gitdirs"
    vendor = nested_repo(git, j1 / "context" / "standards" / "vendor-x",
                         with_dir, store)
    h.write_json(vendor / "vendored.json", h.standard("vendored"))
    h.write_text(vendor / "broken.json", "{")
    sub = nested_repo(git, j1 / "sub", with_dir, store)
    h.write_json(sub / "context" / "standards" / "inner.json",
                 h.standard("inner"))

    assert h.list_names(standards(cli, j1)) == ["example-rule"]
    result = validate(cli, j1)
    h.assert_ok(result)
    for name in h.files_named(result):
        assert "vendor-x" not in name
        assert not name.startswith("sub/")


@pytest.mark.req("PK-STORE-001", "repository-storage/J10")
def test_nested_repository_is_its_own_root(cli, git, j1):
    sub = git.init(j1 / "sub")
    # An explicit --root: without it the outer repository, the nearest
    # ancestor with processkit.toml, would be selected (PK-CLI-008).
    h.assert_ok(cli("init", "--governing", "--yes", "-o", "json",
                    "--root", str(sub), cwd=j1))
    assert (sub / "processkit.toml").is_file()
    h.write_item(sub, h.standard("inner"))

    result = cli("get", "Standard", "-o", "json", "--root", "sub",
                 cwd=j1)
    assert h.list_names(result) == ["inner"]
    assert Path(h.envelope(result)["root"]).resolve() == sub.resolve()
    assert h.list_names(standards(cli, j1)) == ["example-rule"]


@pytest.mark.req("PK-STORE-044", "PK-STORE-042",
                 "repository-storage/J10")
@pytest.mark.parametrize("with_dir", [True, False])
def test_content_directory_inside_a_nested_repository_fails(
    cli, git, j1, with_dir, tmp_path
):
    sub = nested_repo(git, j1 / "sub", with_dir, tmp_path / "gitdirs")
    h.write_json(sub / "context" / "standards" / "inner.json",
                 h.standard("inner"))
    h.set_content_directory(j1, "sub/context")
    result = validate(cli, j1)
    h.assert_diag(result, "storage.invalid-content-directory",
                  exit_code=h.EXIT_USAGE, category="usage")
    assert "inner" not in h.served_names(standards(cli, j1))


@pytest.mark.req("PK-STORE-044")
def test_content_directory_that_is_a_nested_repository_fails(
    cli, git, j1
):
    nested_repo(git, j1 / "context")
    result = validate(cli, j1)
    h.assert_diag(result, "storage.invalid-content-directory",
                  exit_code=h.EXIT_USAGE)


@pytest.mark.req("PK-STORE-043", "PK-STORE-001",
                 "repository-storage/J10")
def test_root_that_is_a_subdirectory_of_a_working_copy_fails(cli, j1):
    part = j1 / "part"
    part.mkdir()
    (part / "processkit.toml").write_bytes(
        (j1 / "processkit.toml").read_bytes())
    (part / "context").mkdir()
    result = cli("validate", "-o", "json", "--root", str(part), cwd=j1)
    h.assert_diag(result, "storage.not-a-working-copy",
                  exit_code=h.EXIT_ENVIRONMENT, category="environment")
    result = cli("validate", "-o", "json", cwd=part)
    h.assert_diag(result, "storage.not-a-working-copy",
                  exit_code=h.EXIT_ENVIRONMENT)


@pytest.mark.req("PK-STORE-043", "repository-storage/J10")
def test_root_outside_any_working_copy_fails(
    cli, j1, tmp_path_factory
):
    plain = tmp_path_factory.mktemp("no-git")
    (plain / "processkit.toml").write_bytes(
        (j1 / "processkit.toml").read_bytes())
    (plain / "context").mkdir()
    result = cli("validate", "-o", "json", cwd=plain)
    h.assert_diag(result, "storage.not-a-working-copy",
                  exit_code=h.EXIT_ENVIRONMENT, category="environment")


@pytest.mark.req("PK-STORE-043", "PK-STORE-060")
def test_init_requires_the_top_level_of_a_working_copy(cli, repo):
    part = repo / "part"
    part.mkdir()
    result = cli("init", "--governing", "--yes", "-o", "json", cwd=part)
    h.assert_diag(result, "storage.not-a-working-copy",
                  exit_code=h.EXIT_ENVIRONMENT)
    assert h.repo_files(repo) == {}


# ---------------------------------------------------------- journey 8 --

@pytest.mark.req("PK-STORE-031", "PK-STORE-061",
                 "repository-storage/J8")
def test_version_reports_the_supported_content_api_versions(
    cli, tmp_path
):
    data = h.assert_ok(cli("version", "-o", "json", cwd=tmp_path))[
        "data"]
    assert data["contentApiVersions"] == [h.API]


@pytest.mark.req("PK-STORE-031", "PK-STORE-061",
                 "repository-storage/J8")
def test_api_version_decides_validation_and_serving(cli, j1):
    h.write_item(j1, h.standard("current"))
    future = h.standard("future")
    future["apiVersion"] = "processkit.projectious.work/v99"
    future_path = h.write_item(j1, future)
    missing = h.standard("undeclared")
    del missing["apiVersion"]
    missing_path = h.write_item(j1, missing)

    result = validate(cli, j1)
    h.assert_diag(result, "storage.unsupported-api-version",
                  file=h.rel(j1, future_path), category="validation")
    h.assert_diag(result, "ontology.missing-field",
                  file=h.rel(j1, missing_path), pointer="/apiVersion")
    assert h.rel(j1, h.item_path(j1, h.standard("current"))) \
        not in h.files_named(result)

    names = h.served_names(standards(cli, j1))
    assert "current" in names
    assert "example-rule" in names
    assert "future" not in names
    assert "undeclared" not in names


@pytest.mark.req("PK-STORE-061")
@pytest.mark.parametrize(
    "api_version",
    ["processkit.projectious.work/v2", "processkit.projectious.work/v0",
     "v1", "example.com/v1"],
)
def test_unsupported_api_version_in_a_draft(cli, j1, api_version):
    draft = h.standard("draft")
    draft["apiVersion"] = api_version
    result = cli("validate", "-f", "-", "-o", "json", cwd=j1,
                 stdin=json.dumps(draft))
    h.assert_diag(result, "storage.unsupported-api-version", file="-")


# --------------------------------------------------------- journey 14 --

@pytest.mark.req("PK-STORE-046", "repository-storage/J14")
def test_location_rules(cli, j1):
    renamed = j1 / "context" / "standards" / "renamed.json"
    renamed.write_bytes((j1 / RULE).read_bytes())
    misplaced = j1 / "context" / "standards" / "example-server.json"
    misplaced.write_bytes(
        (j1 / "context" / "mcp-servers" / "example-server.json")
        .read_bytes())

    result = validate(cli, j1)
    for path in (renamed, misplaced):
        h.assert_diag(result, "storage.location-mismatch",
                      file=h.rel(j1, path), category="validation")
    h.assert_no_diag(result, "storage.location-mismatch", file=RULE)

    names = h.served_names(standards(cli, j1))
    assert names == ["example-rule"]
    status = h.envelope(cli(
        "get", "Standard", "example-rule", "-o", "json", cwd=j1
    ))["data"]["status"]
    assert status["source"]["path"] == RULE
    servers = cli("get", "MCPServer", "-o", "json", cwd=j1)
    assert h.served_names(servers) == ["example-server"]


@pytest.mark.req("PK-STORE-046")
def test_skill_directory_name_must_equal_the_name(cli, j1):
    source = j1 / "context" / "skills" / "example-skill"
    target = j1 / "context" / "skills" / "renamed-skill"
    source.rename(target)
    result = validate(cli, j1)
    found = h.diagnostics(result, "storage.location-mismatch")
    assert result.returncode == h.EXIT_VALIDATION
    assert [d for d in found if d.get("file", "").startswith(
        "context/skills/renamed-skill")], h.describe_run(result)
    assert h.served_names(cli("get", "Skill", "-o", "json", cwd=j1)) \
        == []


# --------------------------------------------------------- journey 11 --

@pytest.mark.req("PK-PROD-020", "PK-STORE-046",
                 "repository-storage/J11")
def test_instance_files_are_never_served(cli, j1):
    process = h.process_spec("ticket-flow")
    process["spec"]["stateMachine"]["states"][0]["description"] = (
        "The WorkItem is closed; an Event and a LogEntry are kept in "
        "the tracker."
    )
    h.write_item(j1, process)
    h.assert_ok(validate(cli, j1))

    def instance(kind, name):
        return {"apiVersion": h.API, "kind": kind,
                "metadata": {"name": name,
                             "labels": {"area": "delivery"}},
                "spec": {"title": "Synthetic instance"}}

    ticket = h.write_json(j1 / "context/processes/ticket-42.json",
                          instance("WorkItem", "ticket-42"))
    log = h.write_json(j1 / "context/standards/log-1.json",
                       instance("LogEntry", "log-1"))
    result = validate(cli, j1)
    for path in (ticket, log):
        h.assert_diag(result, "ontology.instance-kind",
                      file=h.rel(j1, path))
        h.assert_no_diag(result, "storage.location-mismatch",
                         file=h.rel(j1, path))

    assert "log-1" not in h.served_names(standards(cli, j1))
    processes = cli("get", "ProcessSpecification", "-o", "json", cwd=j1)
    names = h.served_names(processes)
    assert "ticket-42" not in names
    assert "ticket-flow" in names


@pytest.mark.req("PK-PROD-020", "PK-STORE-003", "PK-STORE-004",
                 "repository-storage/J11", "repository-storage/J3")
def test_read_commands_store_nothing_in_the_repository(cli, git, j1):
    before = h.repo_files(j1)
    commands = [
        ("validate",),
        ("get", "Standard"),
        ("get", "Standard", "example-rule"),
        ("get", "Skill", "example-skill"),
        ("describe", "Standard", "example-rule"),
        ("api-resources",),
        ("explain", "WorkItem"),
        ("config", "view"),
        ("version",),
    ]
    outputs = []
    for command in commands:
        result = cli(*command, "-o", "json", cwd=j1)
        h.assert_ok(result)
        outputs.append(result.stdout)
    assert h.repo_files(j1) == before
    assert h.porcelain(git, j1) == []
    assert h.temp_files(j1) == []

    # The cache is disposable: deleting it changes no result.
    cache = j1 / ".processkit"
    if cache.exists():
        shutil.rmtree(cache)
    again = [cli(*c, "-o", "json", cwd=j1).stdout for c in commands]
    assert again == outputs
    assert h.repo_files(j1) == before
    assert h.porcelain(git, j1) == []
