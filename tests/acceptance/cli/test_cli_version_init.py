"""cli@v1 journey 1: version report and repository initialization."""

from __future__ import annotations

import os
import shutil
import stat

import helpers_part2 as h
import pytest

VERSION_FIELDS = [
    "release", "sourceCommit", "ontologyVersion", "contentApiVersions",
    "mcpProtocolVersions", "mcpToolContractVersion",
    "resultContractVersion", "lockFormatVersion",
]


def _release(cli, cwd) -> str:
    return h.envelope(cli("version", "-o", "json", cwd=cwd),
                      rc=0)["data"]["release"]


@pytest.mark.req("PK-OUT-005", "PK-OUT-010", "PK-OUT-001", "PK-OUT-006",
                 "PK-CLI-002", "cli/J1")
def test_version_json_reports_every_contract_version(cli, tmp_path):
    result = cli("version", "-o", "json", cwd=tmp_path)
    env = h.envelope(result, command="version", rc=0)
    h.check_schema(env["data"], "cli", "version.schema.json")
    assert sorted(env["data"]) == sorted(VERSION_FIELDS)
    assert env["data"]["resultContractVersion"] == h.ENVELOPE_API
    assert env["root"] is None
    assert env["revision"] is None
    assert env["diagnostics"] == []
    assert "plan" not in env and "changes" not in env


@pytest.mark.req("PK-OUT-010", "cli/J1")
def test_version_text_contains_every_json_value(cli, tmp_path):
    data = h.envelope(cli("version", "-o", "json", cwd=tmp_path))["data"]
    text = cli("version", cwd=tmp_path)
    assert text.returncode == 0
    for field in VERSION_FIELDS:
        value = data[field]
        for item in value if isinstance(value, list) else [value]:
            assert item in text.stdout, field


@pytest.mark.req("PK-CLI-023", "cli/J1")
def test_version_option_prints_exactly_one_line(cli, tmp_path):
    release = _release(cli, tmp_path)
    result = cli("--version", cwd=tmp_path)
    assert result.returncode == 0
    assert result.stdout == f"processkit {release}\n"


@pytest.mark.req("PK-CLI-023", "cli/J10")
def test_short_v_is_not_version(cli, tmp_path):
    release = _release(cli, tmp_path)
    result = cli("-v", cwd=tmp_path)
    assert result.returncode == 2
    assert result.stdout != f"processkit {release}\n"


@pytest.mark.req("PK-CLI-004", "PK-CLI-012", "PK-CLI-031", "PK-CLI-034",
                 "PK-CLI-052", "cli/J1")
def test_init_dry_run_plans_and_writes_nothing(cli, git, repo):
    release = _release(cli, repo)
    before = h.snapshot(repo)
    result = cli("init", "--governing", "--dry-run", "-o", "json",
                 cwd=repo)
    env = h.envelope(result, command="init", rc=0)
    plan = env["plan"]
    assert plan["operation"] == "init"
    assert h.same_path(plan["root"], repo)
    assert h.same_path(env["root"], repo)
    assert plan["release"] == release
    assert plan["confirmationRequired"] is True
    paths = [c["path"] for c in plan["changes"]]
    assert "processkit.toml" in paths
    assert paths == sorted(paths)
    assert all(c["action"] == "create" for c in plan["changes"])
    assert env["changes"] == []
    assert h.snapshot(repo) == before
    assert not (repo / "context").exists()


@pytest.mark.req("PK-CLI-031", "cli/J1")
def test_init_dry_run_text_plan_is_on_stdout(cli, repo):
    result = cli("init", "--governing", "--dry-run", cwd=repo)
    assert result.returncode == 0
    assert "processkit.toml" in result.stdout
    assert not (repo / "processkit.toml").exists()


@pytest.mark.req("PK-CLI-014", "PK-CLI-034", "PK-CLI-032", "cli/J1")
def test_init_without_yes_is_refused(cli, repo):
    before = h.snapshot(repo)
    result = cli("init", "--governing", cwd=repo)
    h.expect_error(result, "cli.confirmation-required", 4)
    assert h.snapshot(repo) == before
    assert not (repo / "context").exists()


@pytest.mark.req("PK-CLI-034", "PK-CLI-031", "PK-OUT-006", "cli/J1")
def test_init_refusal_envelope(cli, repo):
    result = cli("init", "--governing", "-o", "json", cwd=repo)
    env = h.envelope(result, command="init", rc=4)
    found = h.diag(env, "cli.confirmation-required")
    assert found["severity"] == "error"
    assert found["category"] == "refused"
    assert found.get("nextAction") == "confirm"
    assert env["outcome"] == "refused"
    assert env["changes"] == []
    assert env["plan"]["operation"] == "init"


@pytest.mark.req("PK-CLI-004", "PK-CLI-031", "PK-CLI-037", "PK-CLI-008",
                 "PK-PROD-005", "PK-OUT-006", "cli/J1")
def test_init_yes_creates_exactly_the_reported_files(cli, git, repo):
    before = h.snapshot(repo)
    result = cli("init", "--governing", "--yes", "-o", "json", cwd=repo)
    env = h.envelope(result, command="init", rc=0)
    after = h.snapshot(repo)
    assert (repo / "processkit.toml").is_file()
    assert (repo / "context").is_dir()
    assert after[".gitignore"].decode().endswith(h.GITIGNORE_BLOCK)
    created = sorted(set(after) - set(before))
    assert [c["path"] for c in env["changes"]] == created
    assert [c["path"] for c in env["plan"]["changes"]] == created
    for change in env["changes"]:
        assert change["action"] == "create"
        assert change["digest_before"] is None
        assert change["digest_after"] == h.sha(after[change["path"]])
    assert {k: v for k, v in after.items() if k in before} == before
    git("check-ignore", "-q", ".processkit/cache", cwd=repo)


@pytest.mark.req("PK-CLI-031", "PK-OUT-002", "cli/J1")
def test_init_real_run_prints_text_plan_on_stderr(cli, repo):
    result = cli("init", "--governing", "--yes", cwd=repo)
    assert result.returncode == 0
    assert "processkit.toml" in result.stderr


@pytest.mark.req("PK-PROD-005", "cli/J1")
def test_validate_succeeds_after_init(cli, git, repo):
    h.init_repo(cli, git, repo)
    result = cli("validate", "-o", "json", cwd=repo)
    env = h.envelope(result, command="validate", rc=0)
    assert h.same_path(env["root"], repo)


@pytest.mark.req("PK-CLI-006", "cli/J1")
def test_init_changes_no_git_state(cli, git, repo):
    state = h.git_state(git, repo)
    assert cli("init", "--governing", "--yes", cwd=repo).returncode == 0
    assert cli("validate", cwd=repo).returncode == 0
    assert h.git_state(git, repo) == state
    assert git("diff", "--cached", "--name-only", cwd=repo) == ""
    assert git("branch", "--list", cwd=repo).split() == ["*", "main"]


@pytest.mark.req("PK-CLI-017", "cli/J1")
def test_journey_needs_no_shell_or_writable_home(cli, git, repo, home,
                                                 tmp_path):
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    os.symlink(shutil.which("git"), bin_dir / "git")
    home.chmod(stat.S_IRUSR | stat.S_IXUSR)
    env = {"PATH": str(bin_dir)}
    try:
        steps = [
            ("version", "-o", "json"),
            ("init", "--governing", "--yes", "-o", "json"),
            ("validate", "-o", "json"),
        ]
        for args in steps:
            result = cli(*args, cwd=repo, env=env)
            h.envelope(result, rc=0)
    finally:
        home.chmod(stat.S_IRWXU)
    assert h.snapshot(home) == {}


@pytest.mark.req("PK-CLI-038", "cli/J6")
@pytest.mark.parametrize("flags", [(), ("--project",)])
def test_init_defaults_to_a_project_repository(cli, repo, flags):
    result = cli("init", *flags, "--yes", "-o", "json", cwd=repo)
    env = h.envelope(result, command="init", rc=0)
    assert h.same_path(env["root"], repo)
    assert (repo / "processkit.toml").is_file()
    assert (repo / "context").is_dir()


@pytest.mark.req("PK-CLI-038")
def test_init_governing_and_project_conflict(cli, repo):
    before = h.snapshot(repo)
    result = cli("init", "--governing", "--project", "--yes", cwd=repo)
    h.expect_error(result, "cli.conflicting-options", 2)
    assert h.snapshot(repo) == before


@pytest.mark.req("PK-CLI-038", "PK-CLI-008")
def test_init_uses_the_current_directory_as_is(cli, repo):
    sub = repo / "sub"
    sub.mkdir()
    before = h.snapshot(repo)
    result = cli("init", "--yes", cwd=sub)
    h.expect_error(result, "storage.not-a-working-copy", 3)
    assert h.snapshot(repo) == before


@pytest.mark.req("PK-CLI-038", "cli/J6")
def test_init_twice_is_refused(cli, git, repo):
    h.init_repo(cli, git, repo)
    before = h.snapshot(repo)
    result = cli("init", "--governing", "--yes", "-o", "json", cwd=repo)
    env = h.expect_error(result, "cli.already-initialized", 4)
    assert env is not None and env["outcome"] == "refused"
    assert env["changes"] == []
    assert h.snapshot(repo) == before


@pytest.mark.req("PK-CLI-008")
def test_init_root_option_names_the_directory(cli, git, tmp_path):
    fresh = git.init(tmp_path / "fresh")
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    result = cli("init", "--yes", "--root", str(fresh), "-o", "json",
                 cwd=elsewhere)
    env = h.envelope(result, command="init", rc=0)
    assert h.same_path(env["root"], fresh)
    assert (fresh / "processkit.toml").is_file()
    assert h.snapshot(elsewhere) == {}


# --- .gitignore block (PK-CLI-015, PK-CLI-037; journey 7 step 7) ----------

PROJECT_LINES = "# project\nnode_modules/\n*.log\n"


@pytest.mark.req("PK-CLI-015", "PK-CLI-037", "cli/J7")
def test_init_appends_block_to_committed_gitignore(cli, git, repo):
    (repo / ".gitignore").write_text(PROJECT_LINES, encoding="utf-8")
    git.commit_all(repo, "ignore")
    result = cli("init", "--yes", "-o", "json", cwd=repo)
    env = h.envelope(result, command="init", rc=0)
    planned = {c["path"]: c for c in env["plan"]["changes"]}
    assert planned[".gitignore"]["action"] == "replace"
    assert planned[".gitignore"]["digest_before"] == h.sha(
        PROJECT_LINES.encode())
    text = (repo / ".gitignore").read_text(encoding="utf-8")
    assert text.endswith(h.GITIGNORE_BLOCK)
    outside = text[:-len(h.GITIGNORE_BLOCK)]
    assert outside.startswith(PROJECT_LINES)
    assert outside[len(PROJECT_LINES):].strip() == ""
    assert ".gitignore" in [c["path"] for c in env["changes"]]


@pytest.mark.req("PK-CLI-037", "PK-CLI-015", "cli/J1")
def test_init_creates_gitignore_when_absent(cli, git, repo):
    result = cli("init", "--yes", "-o", "json", cwd=repo)
    env = h.envelope(result, command="init", rc=0)
    planned = {c["path"]: c for c in env["plan"]["changes"]}
    assert planned[".gitignore"]["action"] == "create"
    text = (repo / ".gitignore").read_text(encoding="utf-8")
    assert text.endswith(h.GITIGNORE_BLOCK)
    assert text.count("# BEGIN processkit") == 1


@pytest.mark.req("PK-CLI-015", "PK-CLI-037", "cli/J7")
@pytest.mark.parametrize("content", [
    PROJECT_LINES + h.GITIGNORE_BLOCK,
    PROJECT_LINES + h.GITIGNORE_BLOCK + "dist/\n",
], ids=["block-at-end", "block-in-the-middle"])
def test_init_keeps_gitignore_with_block_byte_identical(cli, git, repo,
                                                        content):
    (repo / ".gitignore").write_text(content, encoding="utf-8")
    git.commit_all(repo, "ignore")
    result = cli("init", "--yes", "-o", "json", cwd=repo)
    env = h.envelope(result, command="init", rc=0)
    assert (repo / ".gitignore").read_bytes() == content.encode()
    assert ".gitignore" not in [c["path"] for c in env["changes"]]
    assert ".gitignore" not in [c["path"] for c in env["plan"]["changes"]]


@pytest.mark.req("PK-CLI-036", "PK-CLI-015")
def test_init_refuses_uncommitted_gitignore(cli, git, repo):
    (repo / ".gitignore").write_text(PROJECT_LINES, encoding="utf-8")
    before = h.snapshot(repo)
    result = cli("init", "--yes", "-o", "json", cwd=repo)
    env = h.expect_error(result, "storage.target-not-committed", 4)
    assert env is not None and env["changes"] == []
    assert h.snapshot(repo) == before
