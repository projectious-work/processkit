"""cli@v1 journey 9: output streams, logs, and redaction."""

from __future__ import annotations

import json

import helpers_part2 as h
import pytest

BEARER = "Bearer " + "abcdefghijklmnopqrstuvwxyz" + "0123456789"
CERT_BODY = "MIIBszCCAVmgAwIBAgIUSyntheticCertificateBodyForTests0042"
CERT = ("-----BEGIN CERTIFICATE-----\n" + CERT_BODY
        + "\n-----END CERTIFICATE-----")
SECRET = "corp-secret-0042"
LEVELS = ["debug", "info", "warning", "error"]


def _operator(tmp_path, body: str = ""):
    path = tmp_path / "op.toml"
    path.write_text(
        'schema-version = 1\n\n[redaction]\n'
        'patterns = ["corp-secret-[0-9]+"]\n' + body, encoding="utf-8")
    return path


def _check_records(records: list[dict]) -> None:
    for record in records:
        h.check_schema(record, "cli", "log-record.schema.json")
    assert len({r["correlationId"] for r in records}) <= 1


@pytest.mark.req("PK-OUT-001", "PK-OUT-002", "PK-OUT-006", "cli/J9")
def test_stdout_holds_exactly_one_envelope(cli, git, repo):
    h.rule_repo(cli, git, repo)
    result = cli("get", "standards", "-o", "json", cwd=repo)
    env = h.envelope(result, command="get", rc=0)
    assert sorted(env) == sorted([
        "apiVersion", "kind", "command", "outcome", "root", "revision",
        "data", "diagnostics"])
    assert env["diagnostics"] == []
    for line in result.stderr.splitlines():
        if line.strip():
            _check_records(h.log_records(line))
            assert h.log_records(line), line


@pytest.mark.req("PK-OUT-003", "PK-OUT-008", "cli/J9")
@pytest.mark.parametrize("via", ["option", "environment", "operator"])
def test_log_records_are_json_lines_at_the_selected_level(
        cli, git, repo, tmp_path, via):
    h.rule_repo(cli, git, repo)
    args, env = ["validate", "-o", "json"], None
    if via == "option":
        args += ["--log-level", "debug"]
    elif via == "environment":
        env = {"PROCESSKIT_LOG_LEVEL": "debug"}
    else:
        op = _operator(tmp_path, '\n[logging]\nlevel = "debug"\n')
        args += ["--config", str(op)]
    result = cli(*args, cwd=repo, env=env)
    h.envelope(result, command="validate", rc=0)
    _check_records(h.log_records(result.stderr))
    assert not h.log_records(result.stdout)


@pytest.mark.req("PK-OUT-003", "PK-OUT-008", "cli/J9")
@pytest.mark.parametrize("level", [None, "warning", "error"])
def test_records_below_the_level_do_not_appear(cli, git, repo, level):
    h.rule_repo(cli, git, repo)
    args = ["validate", "-o", "json"]
    if level:
        args += ["--log-level", level]
    result = cli(*args, cwd=repo,
                 env={"PROCESSKIT_NO_SUCH_VARIABLE": "1"})
    h.envelope(result, command="validate", rc=0)
    records = h.log_records(result.stderr)
    _check_records(records)
    floor = LEVELS.index(level or "warning")
    assert all(LEVELS.index(r["level"]) >= floor for r in records)


@pytest.mark.req("PK-OUT-008", "PK-CONFIG-006")
def test_log_level_option_wins_over_environment(cli, git, repo):
    h.rule_repo(cli, git, repo)
    result = cli("validate", "-o", "json", "--log-level", "error",
                 cwd=repo, env={"PROCESSKIT_LOG_LEVEL": "debug"})
    h.envelope(result, command="validate", rc=0)
    records = h.log_records(result.stderr)
    assert all(r["level"] == "error" for r in records)


@pytest.mark.req("PK-OUT-004", "PK-OUT-009", "cli/J9")
@pytest.mark.parametrize("secret,needle", [
    (BEARER, BEARER.split(" ", 1)[1]),
    (CERT, CERT_BODY),
    (SECRET, SECRET),
], ids=["bearer", "certificate", "operator-pattern"])
@pytest.mark.parametrize("output", [(), ("-o", "json"), ("-o", "yaml")],
                         ids=["text", "json", "yaml"])
def test_secrets_never_reach_output_or_logs(cli, git, repo, tmp_path,
                                            secret, needle, output):
    h.rule_repo(cli, git, repo)
    log_file = tmp_path / "processkit.log"
    op = _operator(tmp_path, '\n[logging]\nlevel = "debug"\n'
                             f'sink = "file"\nfile = "{log_file}"\n')
    doc = h.standard("leaky-rule")
    doc["spec"]["status"] = secret
    doc["spec"]["version"] = secret
    doc["spec"]["rules"][0]["level"] = secret
    h.write_item(repo, doc)
    runs = [
        ("validate",),
        ("validate", "-f", "-"),
        ("get", "standards"),
        ("get", "standard", "leaky-rule"),
        ("describe", "standard", "leaky-rule"),
    ]
    for args in runs:
        result = cli(*args, *output, "--config", str(op), cwd=repo,
                     stdin=h.canonical(doc))
        assert needle not in result.stdout, args
        assert needle not in result.stderr, args
    if log_file.exists():
        assert needle not in log_file.read_text(encoding="utf-8")
    failed = cli("validate", "-o", "json", "--config", str(op), cwd=repo)
    assert failed.returncode == 1


@pytest.mark.req("PK-OUT-008", "PK-OUT-003", "cli/J9")
def test_file_sink_receives_the_records(cli, git, repo, tmp_path):
    h.rule_repo(cli, git, repo)
    log_file = tmp_path / "logs" / "processkit.log"
    log_file.parent.mkdir()
    log_file.write_text("", encoding="utf-8")
    op = _operator(tmp_path, '\n[logging]\nlevel = "debug"\n'
                             f'sink = "file"\nfile = "{log_file}"\n')
    result = cli("validate", "-o", "json", "--config", str(op), cwd=repo,
                 env={"PROCESSKIT_NO_SUCH_VARIABLE": "1"})
    h.envelope(result, command="validate", rc=0)
    assert h.log_records(result.stderr) == []
    lines = log_file.read_text(encoding="utf-8").splitlines()
    records = [json.loads(line) for line in lines]
    _check_records(records)


@pytest.mark.req("PK-OUT-008", "PK-CLI-027", "cli/J9")
def test_unavailable_file_sink_is_an_environment_failure(cli, git, repo,
                                                         tmp_path):
    h.rule_repo(cli, git, repo)
    blocker = tmp_path / "not-a-directory"
    blocker.write_text("", encoding="utf-8")
    op = _operator(tmp_path, '\n[logging]\nsink = "file"\n'
                             f'file = "{blocker / "processkit.log"}"\n')
    result = cli("validate", "-o", "json", "--config", str(op), cwd=repo)
    h.expect_error(result, "cli.log-sink-unavailable", 3)
