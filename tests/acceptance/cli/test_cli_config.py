"""cli@v1 journey 8: configuration schema, layers, and redaction."""

from __future__ import annotations

import helpers_part2 as h
import pytest

SECRET = "corp-secret-0042"


def _operator(tmp_path, body: str, name: str = "op.toml"):
    path = tmp_path / name
    path.write_text(body, encoding="utf-8")
    return path


def _value(env: dict, key: str) -> dict:
    found = [v for v in env["data"]["values"] if v["key"] == key]
    assert len(found) == 1, f"{key}: {len(found)} entries"
    return found[0]


def _view(cli, repo, *args, env=None) -> dict:
    result = cli("config", "view", "-o", "json", *args, cwd=repo, env=env)
    envelope = h.envelope(result, command="config view", rc=0)
    h.check_schema(envelope["data"], "cli", "config-report.schema.json")
    return envelope


# --- project configuration (PK-CONFIG-001, -002, -005) --------------------

@pytest.mark.req("PK-CONFIG-001", "PK-CLI-027", "cli/J8")
def test_unknown_project_key_fails(cli, git, repo):
    h.init_repo(cli, git, repo)
    h.add_top_level(repo / "processkit.toml", 'no-such-key = "x"')
    result = cli("validate", "-o", "json", cwd=repo)
    env = h.expect_error(result, "cli.config-unknown-key", 1)
    assert "no-such-key" in result.stderr
    if env is not None:
        found = h.diag(env, "cli.config-unknown-key")
        assert found["category"] == "validation"


@pytest.mark.req("PK-CONFIG-001")
def test_unknown_key_in_a_known_table_fails(cli, git, repo):
    h.init_repo(cli, git, repo)
    h.append_toml(repo / "processkit.toml",
                  '[briefing]\nno-such-key = 1\n')
    result = cli("validate", cwd=repo)
    h.expect_error(result, "cli.config-unknown-key", 1)
    assert "no-such-key" in result.stderr


@pytest.mark.req("PK-CONFIG-002", "cli/J8")
@pytest.mark.parametrize("table", [
    '[auth]\nauthenticators = ["oidc"]\n',
    '[tls]\nprivate-key = "/etc/processkit/tls/server.key"\n',
], ids=["authenticator", "credential"])
def test_forbidden_project_key_fails(cli, git, repo, table):
    h.init_repo(cli, git, repo)
    h.append_toml(repo / "processkit.toml", table)
    result = cli("validate", "-o", "json", cwd=repo)
    h.expect_error(result, "cli.config-forbidden-key", 1)


@pytest.mark.req("PK-CONFIG-005", "cli/J8")
@pytest.mark.parametrize("replacement", ["", "schema-version = 2\n",
                                         'schema-version = "1"\n'],
                         ids=["missing", "2", "string"])
def test_project_schema_version_must_be_1(cli, git, repo, replacement):
    h.init_repo(cli, git, repo)
    toml = repo / "processkit.toml"
    lines = toml.read_text(encoding="utf-8").splitlines(keepends=True)
    kept = [line for line in lines
            if not line.replace(" ", "").startswith("schema-version=")]
    assert len(kept) == len(lines) - 1
    toml.write_text(replacement + "".join(kept), encoding="utf-8")
    result = cli("validate", "-o", "json", cwd=repo)
    h.expect_error(result, "cli.config-version-unsupported", 1)


# --- operator configuration (PK-CONFIG-004) -------------------------------

@pytest.mark.req("PK-CONFIG-003", "PK-CONFIG-004", "PK-CONFIG-007",
                 "cli/J8")
def test_defaults_without_operator_configuration(cli, git, repo, home):
    h.init_repo(cli, git, repo)
    implicit = home / ".config" / "processkit"
    implicit.mkdir(parents=True)
    for name in ("config.toml", "processkit.toml", "operator.toml"):
        (implicit / name).write_text(
            'schema-version = 1\n[logging]\nlevel = "debug"\n',
            encoding="utf-8")
    env = _view(cli, repo)
    files = {f["layer"]: f for f in env["data"]["files"]}
    assert [f["layer"] for f in env["data"]["files"]] == [
        "project", "operator"]
    assert files["project"]["loaded"] is True
    assert h.same_path(files["project"]["path"],
                       repo / "processkit.toml")
    assert files["operator"] == {
        "layer": "operator", "path": None, "loaded": False}
    keys = [v["key"] for v in env["data"]["values"]]
    assert keys == sorted(keys)
    assert len(keys) == len(set(keys))
    for key, value in (("logging.level", "warning"),
                       ("logging.sink", "stderr"),
                       ("redaction.patterns", [])):
        entry = _value(env, key)
        assert entry["value"] == value
        assert entry["source"] == "default"
        assert entry["origin"] is None
        assert entry["redacted"] is False
    directory = _value(env, "content.directory")
    assert directory["value"] == "context"
    assert directory["source"] == "project"
    assert env["data"]["rejected"] == []


@pytest.mark.req("PK-CONFIG-003", "PK-CONFIG-006", "PK-CONFIG-007",
                 "PK-OUT-008", "cli/J8")
def test_layers_and_overridden_sources(cli, git, repo, tmp_path):
    h.init_repo(cli, git, repo)
    op = _operator(tmp_path, 'schema-version = 1\n\n[logging]\n'
                             'level = "info"\n')
    env = _view(cli, repo, "--config", str(op))
    files = {f["layer"]: f for f in env["data"]["files"]}
    assert files["operator"]["loaded"] is True
    assert h.same_path(files["operator"]["path"], op)
    level = _value(env, "logging.level")
    assert (level["value"], level["source"]) == ("info", "operator")
    assert h.same_path(level["origin"], op)

    environment = {"PROCESSKIT_LOG_LEVEL": "debug"}
    env = _view(cli, repo, "--config", str(op), env=environment)
    level = _value(env, "logging.level")
    assert level["value"] == "debug"
    assert level["source"] == "environment"
    assert level["origin"] == "PROCESSKIT_LOG_LEVEL"

    env = _view(cli, repo, "--config", str(op), "--log-level", "error",
                env=environment)
    level = _value(env, "logging.level")
    assert level["value"] == "error"
    assert level["source"] == "flag"
    assert level["origin"] == "--log-level"
    assert {"source": "environment",
            "origin": "PROCESSKIT_LOG_LEVEL"} in level["overridden"]
    keys = [v["key"] for v in env["data"]["values"]]
    assert keys == sorted(keys) and len(keys) == len(set(keys))


@pytest.mark.req("PK-CONFIG-003", "PK-OUT-004", "PK-OUT-009", "cli/J8")
def test_config_view_redacts_pattern_matches(cli, git, repo, tmp_path):
    h.init_repo(cli, git, repo)
    log_file = tmp_path / f"{SECRET}.log"
    op = _operator(
        tmp_path,
        'schema-version = 1\n\n[logging]\nsink = "file"\n'
        f'file = "{log_file}"\n\n[redaction]\n'
        'patterns = ["corp-secret-[0-9]+"]\n')
    for output in (("-o", "json"), ("-o", "yaml"), ()):
        result = cli("config", "view", *output, "--config", str(op),
                     cwd=repo)
        assert result.returncode == 0, result.stderr
        assert SECRET not in result.stdout
        assert SECRET not in result.stderr
        assert "[REDACTED]" in result.stdout
    env = _view(cli, repo, "--config", str(op))
    entry = _value(env, "logging.file")
    assert entry["redacted"] is True
    assert entry["source"] == "operator"
    assert entry["value"] == "[REDACTED]"


@pytest.mark.req("PK-CONFIG-004", "PK-CLI-027", "cli/J8")
@pytest.mark.parametrize("via", ["option", "environment"])
def test_missing_operator_file_is_an_environment_failure(cli, git, repo,
                                                         tmp_path, via):
    h.init_repo(cli, git, repo)
    missing = str(tmp_path / "missing.toml")
    if via == "option":
        result = cli("config", "view", "-o", "json", "--config", missing,
                     cwd=repo)
    else:
        result = cli("config", "view", "-o", "json", cwd=repo,
                     env={"PROCESSKIT_CONFIG": missing})
    h.expect_error(result, "cli.config-unreadable", 3)


@pytest.mark.req("PK-CONFIG-004", "PK-CONFIG-006")
def test_config_option_wins_over_environment(cli, git, repo, tmp_path):
    h.init_repo(cli, git, repo)
    op = _operator(tmp_path, 'schema-version = 1\n\n[logging]\n'
                             'level = "error"\n')
    env = _view(cli, repo, "--config", str(op),
                env={"PROCESSKIT_CONFIG": str(tmp_path / "missing.toml")})
    assert _value(env, "logging.level")["value"] == "error"
    env = _view(cli, repo, env={"PROCESSKIT_CONFIG": str(op)})
    level = _value(env, "logging.level")
    assert (level["value"], level["source"]) == ("error", "operator")


@pytest.mark.req("PK-CONFIG-001", "PK-CLI-027", "cli/J8")
def test_unknown_operator_key_fails(cli, git, repo, tmp_path):
    h.init_repo(cli, git, repo)
    op = _operator(tmp_path, 'schema-version = 1\nno-such-key = true\n')
    result = cli("config", "view", "--config", str(op), cwd=repo)
    h.expect_error(result, "cli.config-unknown-key", 1)
    assert "no-such-key" in result.stderr


@pytest.mark.req("PK-CONFIG-005")
@pytest.mark.parametrize("body", [
    '[logging]\nlevel = "info"\n',
    'schema-version = 2\n',
], ids=["missing", "2"])
def test_operator_schema_version_must_be_1(cli, git, repo, tmp_path,
                                           body):
    h.init_repo(cli, git, repo)
    op = _operator(tmp_path, body)
    result = cli("validate", "--config", str(op), "-o", "json", cwd=repo)
    h.expect_error(result, "cli.config-version-unsupported", 1)


@pytest.mark.req("PK-CONFIG-001", "PK-OUT-008")
@pytest.mark.parametrize("body", [
    '[logging]\nlevel = "loud"\n',
    '[logging]\nsink = "syslog"\n',
    '[redaction]\npatterns = "not-a-list"\n',
], ids=["level", "sink", "patterns"])
def test_invalid_operator_value_fails(cli, git, repo, tmp_path, body):
    h.init_repo(cli, git, repo)
    op = _operator(tmp_path, "schema-version = 1\n\n" + body)
    result = cli("validate", "--config", str(op), "-o", "json", cwd=repo)
    h.expect_error(result, "cli.config-invalid-value", 1)


@pytest.mark.req("PK-OUT-008")
def test_invalid_log_level_option_is_a_usage_error(cli, git, repo):
    h.init_repo(cli, git, repo)
    result = cli("validate", "--log-level", "loud", cwd=repo)
    h.expect_error(result, "cli.invalid-option-value", 2)


@pytest.mark.req("PK-CONFIG-008", "cli/J8")
def test_unknown_environment_variable_is_a_warning(cli, git, repo):
    h.init_repo(cli, git, repo)
    result = cli("validate", "-o", "json", cwd=repo,
                 env={"PROCESSKIT_NO_SUCH_VARIABLE": "1"})
    env = h.envelope(result, command="validate", rc=0)
    found = h.diag(env, "cli.unknown-environment-variable")
    assert found["severity"] == "warning"
    assert "cli.unknown-environment-variable" in result.stderr
    assert "PROCESSKIT_NO_SUCH_VARIABLE" in result.stderr


@pytest.mark.req("PK-CONFIG-006")
def test_an_option_affects_only_its_invocation(cli, git, repo):
    h.init_repo(cli, git, repo)
    before = h.snapshot(repo)
    env = _view(cli, repo, "--log-level", "debug")
    assert _value(env, "logging.level")["value"] == "debug"
    env = _view(cli, repo)
    assert _value(env, "logging.level")["source"] == "default"
    assert h.snapshot(repo) == before
