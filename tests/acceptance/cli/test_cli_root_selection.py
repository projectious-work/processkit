"""cli@v1 journey 6: repository root selection."""

from __future__ import annotations

import helpers_part2 as h
import pytest


@pytest.fixture
def world(cli, git, tmp_path):
    """Repositories a/ and b/, parent/c/, empty/, and fresh/."""
    dirs = {}
    for name in ("a", "b"):
        path = git.init(tmp_path / name)
        h.init_repo(cli, git, path, commit=False)
        h.add_top_level(path / "processkit.toml",
                        f'profiles = ["only-in-{name}"]')
        h.write_item(path, h.standard(f"rule-of-{name}"))
        git.commit_all(path, "content")
        dirs[name] = path
    (dirs["a"] / "sub" / "deep").mkdir(parents=True)
    dirs["deep"] = dirs["a"] / "sub" / "deep"
    dirs["parent"] = tmp_path / "parent"
    dirs["parent"].mkdir()
    dirs["c"] = git.init(dirs["parent"] / "c")
    h.init_repo(cli, git, dirs["c"])
    dirs["empty"] = git.init(tmp_path / "empty")
    dirs["fresh"] = git.init(tmp_path / "fresh")
    return dirs


def _root(result) -> str:
    return h.envelope(result, command="validate", rc=0)["root"]


@pytest.mark.req("PK-CLI-008", "cli/J6")
def test_nearest_ancestor_with_processkit_toml(cli, world):
    result = cli("validate", "-o", "json", cwd=world["deep"])
    assert h.same_path(_root(result), world["a"])
    assert "rule-of-b" not in result.stdout


@pytest.mark.req("PK-CLI-008", "cli/J6")
def test_root_option_wins_over_discovery(cli, world):
    result = cli("validate", "-o", "json", "--root", str(world["b"]),
                 cwd=world["deep"])
    assert h.same_path(_root(result), world["b"])


@pytest.mark.req("PK-CLI-008", "PK-CONFIG-006", "cli/J6")
def test_environment_root_then_option_precedence(cli, world):
    env = {"PROCESSKIT_ROOT": str(world["b"])}
    result = cli("validate", "-o", "json", cwd=world["deep"], env=env)
    assert h.same_path(_root(result), world["b"])
    result = cli("validate", "-o", "json", "--root", str(world["a"]),
                 cwd=world["deep"], env=env)
    assert h.same_path(_root(result), world["a"])


@pytest.mark.req("PK-CLI-008", "PK-CLI-009", "PK-CLI-048", "cli/J6")
def test_descendant_repository_is_not_selected(cli, world):
    result = cli("validate", cwd=world["parent"])
    h.expect_error(result, "cli.root-not-found", 3)
    result = cli("validate", "-o", "json", cwd=world["parent"])
    env = h.expect_error(result, "cli.root-not-found", 3)
    assert env is not None
    assert env["outcome"] == "failed"
    assert env["root"] is None
    assert env["revision"] is None
    assert h.diag(env, "cli.root-not-found")["category"] == "environment"


@pytest.mark.req("PK-CLI-010", "PK-CLI-048", "cli/J6")
@pytest.mark.parametrize("via", ["option", "environment"])
def test_content_directory_is_normalized_to_root(cli, world, via):
    content = str(world["a"] / "context")
    if via == "option":
        result = cli("validate", "--root", content, "-o", "json",
                     cwd=world["a"])
    else:
        result = cli("validate", "-o", "json", cwd=world["a"],
                     env={"PROCESSKIT_ROOT": content})
    env = h.envelope(result, command="validate", rc=0)
    first = env["diagnostics"][0]
    assert first["code"] == "cli.root-normalized"
    assert first["severity"] == "info"
    assert h.same_path(env["root"], world["a"])
    assert "cli.root-normalized" in result.stderr


@pytest.mark.req("PK-CLI-048")
def test_other_directory_without_toml_is_root_not_found(cli, world):
    result = cli("validate", "--root", str(world["a"] / "sub"),
                 "-o", "json", cwd=world["a"])
    h.expect_error(result, "cli.root-not-found", 3)
    result = cli("validate", "-o", "json", cwd=world["a"],
                 env={"PROCESSKIT_ROOT": str(world["empty"])})
    h.expect_error(result, "cli.root-not-found", 3)


@pytest.mark.req("PK-CLI-008", "PK-CLI-038", "cli/J6")
def test_no_root_fails_except_for_init(cli, world):
    result = cli("get", "standards", cwd=world["empty"])
    h.expect_error(result, "cli.root-not-found", 3)
    result = cli("init", "--yes", "-o", "json", cwd=world["empty"])
    env = h.envelope(result, command="init", rc=0)
    assert h.same_path(env["root"], world["empty"])
    assert (world["empty"] / "processkit.toml").is_file()
    assert (world["empty"] / "context").is_dir()


@pytest.mark.req("PK-CLI-011", "PK-CLI-008", "cli/J6")
def test_config_view_reports_only_the_selected_root(cli, world):
    result = cli("config", "view", "-o", "json", cwd=world["deep"],
                 env={"PROCESSKIT_ROOT": str(world["b"])})
    env = h.envelope(result, command="config view", rc=0)
    assert h.same_path(env["root"], world["b"])
    project = [f for f in env["data"]["files"] if f["layer"] == "project"]
    assert len(project) == 1 and project[0]["loaded"] is True
    assert h.same_path(project[0]["path"],
                       world["b"] / "processkit.toml")
    assert "only-in-b" in result.stdout
    assert "only-in-a" not in result.stdout


@pytest.mark.req("PK-CLI-038", "cli/J6")
def test_init_in_initialized_root_is_refused(cli, world):
    before = h.snapshot(world["a"])
    result = cli("init", "--governing", "--yes", cwd=world["a"])
    h.expect_error(result, "cli.already-initialized", 4)
    assert h.snapshot(world["a"]) == before


@pytest.mark.req("PK-CLI-003", "PK-CLI-008", "PK-CLI-027", "cli/J3")
@pytest.mark.parametrize("args", [
    ("validate",),
    ("get", "standards"),
    ("get", "standard", "example-rule"),
    ("describe", "standard", "example-rule"),
    ("format", "--dry-run"),
    ("create", "standard", "example-rule"),
])
def test_repository_commands_fail_outside_a_repository(cli, tmp_path,
                                                       args):
    outside = tmp_path / "outside"
    outside.mkdir()
    result = cli(*args, "-o", "json", cwd=outside)
    env = h.expect_error(result, "cli.root-not-found", 3)
    assert env is not None and env["outcome"] == "failed"
    assert h.snapshot(outside) == {}
