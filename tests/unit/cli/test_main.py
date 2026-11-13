"""The CLI end to end, in process, against temporary Git repositories
(WP-17; cli journeys 1 to 3 and 6 to 14)."""

from __future__ import annotations

import io
import json
import os
import pty
import signal
from pathlib import Path

import jsonschema
import pytest
import yaml

from fakes import repos
from fakes.context import TOML, make_context, services
from fakes.gitrepo import git
from fakes.validating import codes, found, snapshot
from processkit.cli import main as cli_main
from processkit.cli.main import main
from processkit.core.config.project import load_project
from processkit.core.text.encoding import TextError
from processkit.core.text.yamlsubset import parse_yaml

S = services()
B = "https://schemas.projectious.work/processkit/v1/"
ENVELOPE = S.schemas.validator(B + "cli/result-envelope.schema.json")
ESCAPE = "\x1b"


class Run:
    def __init__(self, code: int, out: str, err: str) -> None:
        self.code, self.out, self.err = code, out, err

    @property
    def json(self) -> dict:
        document = json.loads(self.out)
        ENVELOPE.validate(document)
        return document

    @property
    def codes(self) -> list[str]:
        return [d["code"] for d in self.json["diagnostics"]]


def run(*argv: str, cwd: Path, stdin: str = "", env=None, tty=None) -> Run:
    out, err = io.StringIO(), io.StringIO()
    previous = os.getcwd()
    os.chdir(cwd)
    try:
        code = main(
            list(argv),
            stdin=tty or io.StringIO(stdin),
            stdout=out,
            stderr=err,
            environ=env or {},
        )
    finally:
        os.chdir(previous)
    return Run(code, out.getvalue(), err.getvalue())


def commit(root: Path, message: str = "c") -> None:
    git(root, "add", "-A")
    git(root, "commit", "-q", "--allow-empty", "-m", message)


@pytest.fixture()
def governed(repo: Path) -> Path:
    assert run("init", "--governing", "--yes", cwd=repo).code == 0
    assert run("create", "standard", "example-rule", cwd=repo).code == 0
    commit(repo)
    return repo


def tree(root: Path) -> dict[str, bytes]:
    return {
        str(p.relative_to(root)): p.read_bytes()
        for p in sorted(root.rglob("*"))
        if p.is_file() and ".git/" not in str(p.relative_to(root)) + "/"
    }


@pytest.mark.req("PK-CLI-023", "PK-OUT-005", "PK-OUT-010", "PK-OUT-001")
def test_version_forms(tmp_path: Path) -> None:
    done = run("version", "-o", "json", cwd=tmp_path)
    data = done.json["data"]
    S.schemas.validator(B + "cli/version.schema.json").validate(data)
    assert done.json["command"] == "version" and done.code == 0
    assert done.json["root"] is None and done.json["revision"] is None
    text = run("version", cwd=tmp_path).out
    for value in data.values():
        for part in value if isinstance(value, list) else [value]:
            assert part in text
    plain = run("--version", cwd=tmp_path)
    assert plain.out == f"processkit {data['release']}\n" and plain.code == 0
    assert run("-v", cwd=tmp_path).code == 2


@pytest.mark.req("PK-CLI-004", "PK-CLI-031", "PK-CLI-034", "PK-CLI-006")
def test_journey_1_initialize(repo: Path) -> None:
    before = tree(repo)
    head = git(repo, "rev-parse", "HEAD")
    dry = run("init", "--governing", "--dry-run", "-o", "json", cwd=repo)
    plan = dry.json["plan"]
    assert dry.code == 0 and plan["operation"] == "init"
    assert plan["root"] == str(repo) and dry.json["changes"] == []
    assert plan["release"] == S.release["release"] and tree(repo) == before
    refused = run("init", "--governing", cwd=repo)
    assert refused.code == 4 and "cli.confirmation-required" in refused.err
    assert tree(repo) == before
    done = run("init", "--governing", "--yes", "-o", "json", cwd=repo)
    assert done.code == 0
    assert [c["path"] for c in done.json["changes"]] == [
        ".gitignore",
        "processkit.toml",
    ]
    assert (repo / "context").is_dir()
    assert (repo / ".gitignore").read_text() == (
        "# BEGIN processkit (managed block; do not edit)\n/.processkit/\n"
        "# END processkit\n"
    )
    assert run("validate", "-o", "json", cwd=repo).code == 0
    assert git(repo, "rev-parse", "HEAD") == head
    assert git(repo, "diff", "--cached", "--name-only") == ""
    again = run("init", "--governing", "--yes", "-o", "json", cwd=repo)
    assert again.code == 4 and again.codes == ["cli.already-initialized"]
    assert again.json["outcome"] == "refused"


@pytest.mark.req("PK-CLI-001", "PK-CLI-042", "PK-OUT-002", "PK-OUT-007")
def test_journey_2_draft_validation(governed: Path) -> None:
    draft = json.dumps(repos.standard("draft-rule", foo=1))
    before = tree(governed)
    done = run("validate", "-f", "-", "-o", "json", cwd=governed, stdin=draft)
    assert done.code == 1 and done.json["outcome"] == "failed"
    made = done.json["diagnostics"][0]
    assert made["category"] == "validation" and made["file"] == "-"
    assert made["constraint"].endswith("#/$defs/fullSpec/additionalProperties")
    assert done.json["data"] == {"kind": "Standard", "outcome": "invalid"}
    assert done.err.startswith("error: ontology.unknown-field: ")
    assert done.out.count("\n{") == 0 and tree(governed) == before
    text = run("validate", "-f", "-", cwd=governed, stdin=draft)
    assert text.code == 1 and "ontology.unknown-field" in text.err
    whole = run("validate", "-o", "json", cwd=governed)
    assert whole.json["data"]["items"][0]["ref"] == {
        "kind": "Standard",
        "namespace": "root",
        "name": "example-rule",
    }
    for argv in (
        ("validate", "-f", "context/standards/example-rule.json", "-f", "-"),
        ("validate", "standard", "example-rule", "-f", "context/standards"),
        ("validate", "-f", "-", "-f", "-"),
        ("format", "-f", "-"),
    ):
        assert run(*argv, cwd=governed, stdin=draft).code == 2
    assert tree(governed) == before


@pytest.mark.req("PK-CLI-003", "PK-CLI-027", "PK-CLI-028", "PK-OUT-006")
def test_journey_3_exit_codes(governed: Path, tmp_path: Path) -> None:
    ok = run("get", "standards", "-o", "json", cwd=governed)
    assert ok.code == 0 and ok.json["outcome"] == "succeeded"
    unknown = run("get", "standards", "--no-such-option", cwd=governed)
    assert unknown.code == 2 and "cli.unknown-option" in unknown.err
    missing = run("get", cwd=governed)
    assert missing.code == 2 and missing.err.startswith("Usage: processkit get")
    assert "cli.missing-argument" in missing.err and missing.out == ""
    path = governed / "context/standards/example-rule.json"
    good = path.read_text()
    path.write_text(good.replace('"version": "0.1.0"', '"version": "one"'))
    broken = run("validate", "-o", "json", cwd=governed)
    assert broken.code == 1 and broken.json["outcome"] == "failed"
    both = run("validate", "--no-such-option", cwd=governed)
    assert both.code == 2
    outside = tmp_path / "outside"
    outside.mkdir()
    lost = run("validate", "-o", "json", cwd=outside)
    assert lost.code == 3 and lost.codes == ["cli.root-not-found"]
    assert lost.json["root"] is None and lost.json["outcome"] == "failed"
    path.write_text(json.dumps(json.loads(good), indent=4))
    commit(governed)
    refused = run("format", "-o", "json", cwd=governed)
    assert refused.code == 4 and refused.json["outcome"] == "refused"
    assert refused.codes == ["cli.confirmation-required"]


@pytest.mark.req("PK-CLI-008", "PK-CLI-010", "PK-CLI-011", "PK-CLI-048")
def test_journey_6_root_selection(governed: Path, git_env: Path) -> None:
    a = governed
    b = git_env / "b"
    b.mkdir()
    git(b, "init", "-q", "-b", "main")
    assert run("init", "--yes", cwd=b).code == 0
    deep = a / "sub" / "deep"
    deep.mkdir(parents=True)
    assert run("validate", "-o", "json", cwd=deep).json["root"] == str(a)
    assert run("validate", "-o", "json", "--root", str(b), cwd=deep).json[
        "root"
    ] == str(b)
    env = {"PROCESSKIT_ROOT": str(b)}
    assert run("validate", "-o", "json", cwd=deep, env=env).json["root"] == str(
        b
    )
    both = run("validate", "-o", "json", "--root", str(a), cwd=deep, env=env)
    assert both.json["root"] == str(a)
    parent = git_env / "parent"
    (parent / "c").mkdir(parents=True)
    (parent / "c" / "processkit.toml").write_text("schema-version = 1\n")
    assert run("validate", "-o", "json", cwd=parent).codes == [
        "cli.root-not-found"
    ]
    normal = run("validate", "--root", "context", "-o", "json", cwd=a)
    assert normal.code == 0 and normal.json["root"] == str(a)
    first = normal.json["diagnostics"][0]
    assert (first["code"], first["severity"]) == ("cli.root-normalized", "info")
    view = run("config", "view", "-o", "json", cwd=deep, env=env)
    assert view.json["root"] == str(b)
    assert view.json["data"]["files"][0]["path"] == str(b / "processkit.toml")
    sub = a / "nested"
    sub.mkdir()
    (sub / "processkit.toml").write_text("schema-version = 1\n")
    nested = run("validate", "-o", "json", "--root", str(sub), cwd=a)
    assert nested.code == 3 and nested.codes == ["storage.not-a-working-copy"]
    plain = git_env / "plain"
    plain.mkdir()
    (plain / "processkit.toml").write_text("schema-version = 1\n")
    assert run("validate", "-o", "json", cwd=plain).codes == [
        "storage.not-a-working-copy"
    ]


def misformat(root: Path) -> Path:
    path = root / "context/standards/example-rule.json"
    path.write_text(json.dumps(json.loads(path.read_text()), indent=4))
    commit(root)
    return path


def terminal(answer: str):
    master, slave = pty.openpty()
    os.write(master, answer.encode())
    return os.fdopen(slave, "r"), master


@pytest.mark.req("PK-CLI-013", "PK-CLI-032", "PK-CLI-033", "PK-CLI-035")
def test_journey_7_confirmation_on_a_terminal(governed: Path) -> None:
    path = misformat(governed)
    before = path.read_bytes()
    dry = run("format", "--dry-run", cwd=governed)
    assert (
        dry.code == 0
        and "replace context/standards/example-rule.json" in dry.out
    )
    plan = run("format", "--dry-run", "-o", "json", cwd=governed).json["plan"]
    assert (
        plan["confirmationRequired"] is True and plan["operation"] == "format"
    )
    assert plan["inputs"][0]["digest"].startswith("sha256:")
    tty, master = terminal("n\n")
    declined = run("format", cwd=governed, tty=tty)
    assert declined.code == 4 and "cli.confirmation-declined" in declined.err
    assert "Apply this plan?" in declined.err and declined.out == ""
    assert "replace context/standards/example-rule.json" in declined.err
    assert path.read_bytes() == before
    tty, master = terminal("")
    os.close(master)
    assert run("format", cwd=governed, tty=tty).code == 4
    tty, master = terminal("yes\n")
    quiet = run("format", "--no-input", cwd=governed, tty=tty)
    assert quiet.code == 4 and "cli.confirmation-required" in quiet.err
    assert "Apply this plan?" not in quiet.err
    tty, master = terminal("YES\n")
    done = run("format", "-o", "json", cwd=governed, tty=tty)
    assert done.code == 0 and "Apply this plan?" in done.err
    assert [c["path"] for c in done.json["changes"]] == [
        "context/standards/example-rule.json"
    ]
    assert path.read_bytes() != before
    assert (
        run("format", "-o", "json", cwd=governed).json["plan"]["changes"] == []
    )


@pytest.mark.req("PK-CLI-013")
def test_stale_plan_while_waiting_for_confirmation(
    governed: Path, monkeypatch
) -> None:
    path = misformat(governed)
    real = cli_main.TerminalConfirmer.confirm

    def edit_then_confirm(self, plan):
        path.write_text(path.read_text() + "\n")
        return real(self, plan)

    monkeypatch.setattr(
        cli_main.TerminalConfirmer, "confirm", edit_then_confirm
    )
    tty, _ = terminal("yes\n")
    edited = None
    stale = run("format", "-o", "json", cwd=governed, tty=tty)
    edited = path.read_bytes()
    assert stale.code == 4 and stale.codes == ["cli.plan-stale"]
    assert stale.json["changes"] == [] and b"\n    " in edited


@pytest.mark.req(
    "PK-CONFIG-001", "PK-CONFIG-003", "PK-CONFIG-004", "PK-OUT-004"
)
def test_journey_8_configuration(governed: Path, tmp_path: Path) -> None:
    toml = governed / "processkit.toml"
    good = toml.read_text()
    for extra, code in (
        ("colour = 1\n", "cli.config-unknown-key"),
        ('listen = "0.0.0.0:1"\n', "cli.config-forbidden-key"),
        ('[auth]\nauthenticators = ["oidc"]\n', "cli.config-forbidden-key"),
    ):
        toml.write_text("schema-version = 1\n" + extra)
        done = run("validate", "-o", "json", cwd=governed)
        assert done.code == 1 and done.codes == [code], extra
    toml.write_text('[content]\ndirectory = "context"\n')
    assert run("validate", "-o", "json", cwd=governed).codes == [
        "cli.config-version-unsupported"
    ]
    toml.write_text(good)
    op = tmp_path / "op.toml"
    op.write_text(
        'schema-version = 1\n[logging]\nlevel = "info"\n'
        '[redaction]\npatterns = ["corp-[0-9]+"]\n'
        '[auth.oidc]\nissuer = "https://corp-0042.example"\n'
        'audience = "https://pk.example/mcp"\n'
    )
    env = {"PROCESSKIT_LOG_LEVEL": "debug"}
    done = run(
        "config",
        "view",
        "-o",
        "json",
        "--config",
        str(op),
        cwd=governed,
        env=env,
    )
    data = done.json["data"]
    S.schemas.validator(B + "cli/config-report.schema.json").validate(data)
    rows = {row["key"]: row for row in data["values"]}
    assert list(rows) == sorted(rows)
    assert (
        rows["logging.level"]["value"],
        rows["logging.level"]["source"],
    ) == (
        "debug",
        "environment",
    )
    assert "corp-0042" not in done.out + done.err
    # PK1-P5 (A5-11): an audience with user information is no longer a
    # valid value; the refusal names the key and never the value.
    bad = tmp_path / "bad.toml"
    bad.write_text(
        "schema-version = 1\n[auth.oidc]\n"
        'audience = "https://user:hunter2@pk.example/mcp"\n'
    )
    refused = run(
        "config", "view", "-o", "json", "--config", str(bad), cwd=governed
    )
    assert refused.codes == ["cli.config-invalid-value"]
    assert "hunter2" not in refused.out + refused.err
    assert rows["auth.oidc.issuer"]["value"] == "[REDACTED]"
    flag = run(
        "config",
        "view",
        "-o",
        "json",
        "--config",
        str(op),
        "--log-level",
        "error",
        cwd=governed,
        env=env,
    )
    level = {r["key"]: r for r in flag.json["data"]["values"]}["logging.level"]
    assert (level["value"], level["source"]) == ("error", "flag")
    assert {"source": "environment", "origin": "PROCESSKIT_LOG_LEVEL"} in level[
        "overridden"
    ]
    none = run("config", "view", "-o", "json", cwd=governed)
    assert none.json["data"]["files"][1] == {
        "layer": "operator",
        "path": None,
        "loaded": False,
    }
    gone = run(
        "config", "view", "-o", "json", "--config", "missing.toml", cwd=governed
    )
    assert gone.code == 3 and gone.codes == ["cli.config-unreadable"]
    op.write_text("schema-version = 1\nnope = 1\n")
    bad = run("config", "view", "-o", "json", "--config", str(op), cwd=governed)
    assert bad.code == 1 and bad.codes == ["cli.config-unknown-key"]
    env = {"PROCESSKIT_NO_SUCH_VARIABLE": "1"}
    warned = run("validate", "-o", "json", cwd=governed, env=env)
    assert warned.code == 0
    assert [(d["code"], d["severity"]) for d in warned.json["diagnostics"]] == [
        ("cli.unknown-environment-variable", "warning")
    ]
    toml.write_text(good + "[limits]\nfile-bytes = 100\n")
    forbidden = run("config", "view", "-o", "json", cwd=governed)
    assert forbidden.code == 1 and forbidden.codes == [
        "cli.config-forbidden-key"
    ]
    assert forbidden.json["data"]["rejected"][0]["key"] == "limits.file-bytes"


@pytest.mark.req("PK-SEC-020", "PK-SEC-021", "PK-SEC-022")
def test_limits_from_operator_configuration(
    governed: Path, tmp_path: Path
) -> None:
    op = tmp_path / "op.toml"
    for value in (0, 16777217):
        op.write_text(f"schema-version = 1\n[limits]\nfile-bytes = {value}\n")
        done = run(
            "config", "view", "-o", "json", "--config", str(op), cwd=governed
        )
        assert done.code == 1 and done.codes == ["cli.config-invalid-value"]
    big = repos.standard("big")
    big["metadata"]["annotations"] = {f"k{i}": "v" * 4000 for i in range(60)}
    big["spec"]["sections"] = [
        {"id": f"s{i}", "title": "T", "body": "x" * 200000} for i in range(10)
    ]
    path = governed / "context/standards/big.json"
    path.write_text(json.dumps(big))
    assert path.stat().st_size > 2 * 1048576
    over = run("validate", "-f", str(path), "-o", "json", cwd=governed)
    assert over.code == 1 and over.codes == ["security.limit-exceeded"]
    made = over.json["diagnostics"][0]
    assert made["evidence"] == {
        "limit": "limits.file-bytes",
        "maximum": 1048576,
    }
    assert (
        len(json.dumps(made).encode()) <= 4096
        and "xxxxxxxxxxxxxxxx" not in over.out
    )
    op.write_text("schema-version = 1\n[limits]\nfile-bytes = 4194304\n")
    raised = run(
        "validate",
        "-f",
        str(path),
        "-o",
        "json",
        "--config",
        str(op),
        cwd=governed,
    )
    assert "security.limit-exceeded" not in raised.codes
    op.write_text("schema-version = 1\n[limits\n")
    broken = run("validate", "-o", "json", "--config", str(op), cwd=governed)
    assert broken.code == 1 and broken.codes == ["security.malformed-input"]


@pytest.mark.req("PK-OUT-003", "PK-OUT-008", "PK-OUT-009")
def test_journey_9_streams_and_logs(governed: Path, tmp_path: Path) -> None:
    env = {"PROCESSKIT_NO_SUCH_VARIABLE": "1"}
    done = run("validate", "-o", "json", cwd=governed, env=env)
    record_schema = S.schemas.validator(B + "cli/log-record.schema.json")
    lines = [line for line in done.err.splitlines() if line.startswith("{")]
    assert len(lines) == 1
    record = json.loads(lines[0])
    record_schema.validate(record)
    assert record["level"] == "warning"
    assert record["event"] == "cli.unknown-environment-variable"
    assert done.out.count('"apiVersion"') == 1
    verbose = run(
        "validate", "-o", "json", "--log-level", "debug", cwd=governed, env=env
    )
    levels = [
        json.loads(line)["level"]
        for line in verbose.err.splitlines()
        if line.startswith("{")
    ]
    assert levels == ["debug", "warning", "debug"]
    log_file = tmp_path / "pk.log"
    op = tmp_path / "op.toml"
    op.write_text(
        f'schema-version = 1\n[logging]\nsink = "file"\nfile = "{log_file}"\n'
    )
    filed = run(
        "validate", "-o", "json", "--config", str(op), cwd=governed, env=env
    )
    assert filed.code == 0 and "{" not in filed.err
    for line in log_file.read_text().splitlines():
        record_schema.validate(json.loads(line))
    op.write_text(
        'schema-version = 1\n[logging]\nsink = "file"\n'
        f'file = "{tmp_path}/missing/pk.log"\n'
    )
    failed = run("validate", "-o", "json", "--config", str(op), cwd=governed)
    assert failed.code == 3 and failed.codes == ["cli.log-sink-unavailable"]


@pytest.mark.req("PK-CLI-026", "PK-CLI-030", "PK-CLI-055")
def test_journey_10_conventions(
    governed: Path, tmp_path: Path, monkeypatch
) -> None:
    for argv in (
        ("--help",),
        ("get", "--help"),
        ("get", "standard", "x", "--no-such-option", "--help"),
    ):
        page = run(*argv, cwd=governed)
        assert page.code == 0 and page.out.startswith("Examples:\n")
    envelopes = [
        run(*argv, cwd=governed).json
        for argv in (
            ("get", "standard", "-o", "json", "example-rule"),
            ("get", "-o", "json", "--", "standard", "example-rule"),
            ("get", "standard/example-rule", "-o", "json"),
        )
    ]
    assert envelopes[0] == envelopes[1] == envelopes[2]
    lock = run("lock", "example", cwd=governed)
    assert lock.code == 2 and "cli.unexpected-argument" in lock.err
    for argv, env in (
        (("get", "standards"), {}),
        (("get", "standards"), {"NO_COLOR": "1"}),
        (("get", "standards", "--no-color"), {}),
        (("get", "standards", "-o", "wide"), {}),
    ):
        shown = run(*argv, cwd=governed, env=env)
        assert shown.code == 0 and ESCAPE not in shown.out + shown.err
        assert "example-rule" in shown.out
    serve = run("mcp", "serve", "--stdio", "-o", "json", cwd=governed)
    assert serve.code == 2 and serve.out == ""
    assert "cli.option-not-applicable" in serve.err
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    marker = tmp_path / "marker"
    plugin = bin_dir / "processkit-foo"
    plugin.write_text(f"#!/bin/sh\ntouch {marker}\n")
    plugin.chmod(0o755)
    monkeypatch.setenv("PATH", f"{bin_dir}:{os.environ['PATH']}")
    foo = run("foo", "-o", "json", cwd=governed)
    assert foo.code == 2 and foo.out == "" and "cli.unknown-command" in foo.err
    assert not marker.exists()


@pytest.mark.req("PK-OUT-001", "PK-CLI-050")
def test_usage_errors_write_one_envelope_when_json_was_requested(
    governed: Path,
) -> None:
    done = run(
        "get", "standards", "--no-such-option", "-o", "json", cwd=governed
    )
    assert done.code == 2 and done.codes == ["cli.unknown-option"]
    assert done.json["command"] == "get" and done.json["outcome"] == "failed"
    assert done.json["root"] is None and done.json["revision"] is None
    as_yaml = run("create", "standard", "-o", "yaml", cwd=governed)
    assert yaml.safe_load(as_yaml.out)["diagnostics"][0]["code"] == (
        "cli.missing-argument"
    )
    for argv in (
        ("get", "standards", "-o", "xml"),
        ("get", "standards", "-A", "-n", "team-a"),
        ("get", "context", "-o", "name"),
        ("validate", "-o", "name"),
        ("version", "-o", "name"),
    ):
        failed = run(*argv, cwd=governed)
        assert failed.code == 2 and failed.out == "", argv


@pytest.mark.req("PK-CLI-036", "PK-CLI-052")
def test_journey_11_committed_targets(governed: Path) -> None:
    path = misformat(governed)
    path.write_text(path.read_text() + " ")
    before = path.read_bytes()
    refused = run("format", "--yes", "-o", "json", cwd=governed)
    assert refused.code == 4 and refused.json["outcome"] == "refused"
    made = refused.json["diagnostics"][0]
    assert made["code"] == "storage.target-not-committed"
    assert made["nextAction"] == "commit-or-stash" and made["fix"]
    client = run("format", "--dry-run=client", "-o", "json", cwd=governed)
    bare = run("format", "--dry-run", "-o", "json", cwd=governed)
    assert client.code == 0 and client.json["plan"] == bare.json["plan"]
    assert client.json["diagnostics"][0]["severity"] == "warning"
    assert client.json["changes"] == []
    server = run(
        "format", "--dry-run=server", "--yes", "-o", "json", cwd=governed
    )
    assert (
        server.code == 4
        and server.json["diagnostics"][0]["severity"] == "error"
    )
    assert "plan" in server.json and server.json["changes"] == []
    git(governed, "add", "-A")
    assert run("format", "--yes", "-o", "json", cwd=governed).code == 4
    assert path.read_bytes() == before
    commit(governed)
    tty, _ = terminal("yes\n")
    clean = run(
        "format", "--dry-run=server", "-o", "json", cwd=governed, tty=tty
    )
    assert clean.code == 0 and clean.codes == [] and clean.json["changes"] == []
    assert "Apply this plan?" not in clean.err and path.read_bytes() == before
    done = run("format", "--dry-run=none", "--yes", "-o", "json", cwd=governed)
    assert [c["path"] for c in done.json["changes"]] == [
        "context/standards/example-rule.json"
    ]
    assert not list(governed.rglob(".*processkit-tmp-*"))


@pytest.mark.req("PK-CLI-049", "PK-CLI-050", "PK-CLI-002")
def test_journey_12_type_names_and_outputs(governed: Path) -> None:
    lists = [
        run("get", token, "-o", "json", cwd=governed).json
        for token in ("Standard", "standards", "STD", "StAnDaRdS")
    ]
    assert (
        all(doc == lists[0] for doc in lists) and lists[0]["command"] == "get"
    )
    S.schemas.validator(
        B + "mcp-context-serving/list-result.schema.json"
    ).validate(lists[0]["data"])
    S.schemas.validator(B + "revision.schema.json").validate(
        lists[0]["revision"]
    )
    assert lists[0]["revision"]["uncommitted"] is False
    items = [
        run("get", *argv, "-o", "json", cwd=governed).json
        for argv in (
            ("standard", "example-rule"),
            ("std", "example-rule"),
            ("Standards/example-rule",),
        )
    ]
    assert (
        items[0] == items[1] == items[2] and items[0]["command"] == "get item"
    )
    wrong = run("get", "standard", "Example-Rule", "-o", "json", cwd=governed)
    assert wrong.code == 2 and wrong.codes == [
        "mcp-context-serving.item-not-found"
    ]
    for argv in (("get", "widgets"), ("create", "widget", "w1")):
        done = run(*argv, "-o", "json", cwd=governed)
        assert done.code == 2 and done.codes == ["content-kinds.unknown-kind"]
    short = run("explain", "std", "-o", "json", cwd=governed).json
    assert (
        short["data"]
        == run("explain", "Standard", "-o", "json", cwd=governed).json["data"]
    )
    assert short["command"] == "explain" and short["data"]["name"] == "Policy"
    as_yaml = run("get", "standards", "-o", "yaml", cwd=governed)
    assert as_yaml.code == 0 and yaml.safe_load(as_yaml.out) == lists[0]
    names = run("get", "standards", "-o", "name", cwd=governed)
    assert names.out == "Standard/root/example-rule\n"
    item = run("get", "standard", "example-rule", "-o", "name", cwd=governed)
    assert item.out == "Standard/root/example-rule\n"
    listed = run("api-resources", "-o", "json", cwd=governed).json["data"]
    assert len(listed["concepts"]) == 90
    described = run(
        "describe", "std", "example-rule", "-o", "json", cwd=governed
    )
    S.schemas.validator(
        B + "mcp-context-serving/explain-result.schema.json"
    ).validate(described.json["data"])
    for argv in (
        ("describe", "std", "example-rule"),
        ("api-resources",),
        ("explain", "Container"),
        ("config", "view"),
        ("validate",),
        ("get", "std", "example-rule"),
    ):
        shown = run(*argv, cwd=governed)
        assert shown.code == 0 and shown.out and shown.err == ""


@pytest.mark.req("PK-CLI-051")
def test_journey_13_namespaces(governed: Path) -> None:
    refused = run("create", "container", "team-a", "--yes", cwd=governed)
    assert refused.code == 2 and "content-kinds.no-template" in refused.err
    box = governed / "context/ontology/containers/team-a.json"
    box.parent.mkdir(parents=True)
    box.write_text(repos.dumps(repos.container("team-a")))
    made = run(
        "create",
        "standard",
        "team-rule",
        "-n",
        "team-a",
        "--yes",
        "-o",
        "name",
        cwd=governed,
    )
    assert made.code == 0 and made.out == "Standard/team-a/team-rule\n"
    commit(governed)
    assert run("get", "standards", "-o", "name", cwd=governed).out == (
        "Standard/root/example-rule\n"
    )
    for flag in ("-n", "--namespace"):
        scoped = run(
            "get", "standards", flag, "team-a", "-o", "name", cwd=governed
        )
        assert scoped.out == "Standard/team-a/team-rule\n"
    every = run(
        "get", "standards", "--all-namespaces", "-o", "name", cwd=governed
    )
    assert (
        every.out == "Standard/root/example-rule\nStandard/team-a/team-rule\n"
    )
    assert (
        len(
            run("get", "standards", "-A", "-o", "json", cwd=governed).json[
                "data"
            ]["items"]
        )
        == 2
    )
    lost = run("get", "standard", "team-rule", "-o", "json", cwd=governed)
    assert lost.code == 2 and lost.codes == [
        "mcp-context-serving.item-not-found"
    ]
    assert (
        run(
            "get",
            "standard",
            "team-rule",
            "-n",
            "team-a",
            "-o",
            "json",
            cwd=governed,
        ).code
        == 0
    )
    both = run("get", "standards", "-A", "-n", "team-a", cwd=governed)
    assert (
        both.code == 2
        and both.out == ""
        and "cli.conflicting-options" in both.err
    )


@pytest.mark.req("PK-CLI-053", "PK-CLI-054")
def test_journey_14_apply(governed: Path, tmp_path: Path) -> None:
    drafts = tmp_path / "drafts"
    drafts.mkdir()
    (drafts / "new-rule.json").write_text(
        json.dumps(repos.standard("new-rule"))
    )
    (drafts / "example-rule.json").write_text(
        json.dumps(repos.standard("example-rule", owner="Other"))
    )
    (drafts / "bad-rule.json").write_text(
        json.dumps(repos.standard("bad", foo=1))
    )
    first = run(
        "apply", "-f", str(drafts / "new-rule.json"), "-o", "json", cwd=governed
    )
    assert first.code == 0 and first.json["command"] == "apply"
    assert [
        (c["action"], c["path"]) for c in first.json["plan"]["changes"]
    ] == [("create", "context/standards/new-rule.json")]
    got = run("get", "standard", "new-rule", "-o", "json", cwd=governed)
    assert got.json["data"]["metadata"]["name"] == "new-rule"
    assert got.json["data"]["status"]["uncommitted"] is True
    assert got.json["revision"]["uncommitted"] is True
    commit(governed)
    before = tree(governed)
    refused = run(
        "apply",
        "-f",
        str(drafts / "example-rule.json"),
        "-o",
        "json",
        cwd=governed,
    )
    assert refused.code == 4 and refused.codes == ["cli.confirmation-required"]
    failed = run(
        "apply", "-f", str(drafts), "--yes", "-o", "json", cwd=governed
    )
    assert failed.code == 1 and failed.json["outcome"] == "failed"
    assert (
        "bad" in failed.json["diagnostics"][0]["file"]
        and tree(governed) == before
    )
    piped = run(
        "apply",
        "-f",
        "-",
        "--yes",
        "-o",
        "name",
        cwd=governed,
        stdin=json.dumps(repos.standard("other-rule")),
    )
    assert piped.code == 0 and piped.out == "Standard/root/other-rule\n"


@pytest.mark.req("PK-CLI-027", "PK-CLI-029")
def test_injected_defect_and_interrupt(governed: Path, monkeypatch) -> None:
    def defect(ctx, request):
        raise RuntimeError("Bearer abcdefghijklmnopqrstuvwxyz")

    monkeypatch.setattr(cli_main.list_items, "run", defect)
    done = run("get", "standards", "-o", "json", cwd=governed)
    assert done.code == 5 and done.codes == ["cli.internal-error"]
    assert "Traceback" not in done.out + done.err
    assert "abcdefghij" not in done.out + done.err

    def interrupted(ctx, request):
        raise KeyboardInterrupt

    monkeypatch.setattr(cli_main.list_items, "run", interrupted)
    stopped = run("get", "standards", "-o", "json", cwd=governed)
    assert stopped.code == 130 and stopped.json["outcome"] == "cancelled"
    assert stopped.codes == ["cli.interrupted"]


@pytest.mark.req("PK-STORE-041", "PK-STORE-062")
def test_repository_without_commit(git_env: Path) -> None:
    fresh = git_env / "fresh"
    fresh.mkdir()
    git(fresh, "init", "-q", "-b", "main")
    assert run("init", "--governing", "--yes", cwd=fresh).code == 0
    assert run("create", "Standard", "first", cwd=fresh).code == 0
    listed = run("get", "Standard", "-o", "json", cwd=fresh).json
    assert listed["revision"] == {"commit": None, "uncommitted": True}
    assert listed["data"]["items"][0]["status"]["uncommitted"] is True
    jsonschema.Draft202012Validator.check_schema({})


# -- regression tests for the findings of integration loop 1 ----------


@pytest.mark.req("PK-CLI-031", "PK-OUT-006")
def test_il1_01_changes_on_every_writing_envelope(
    governed: Path, tmp_path
) -> None:
    good = tmp_path / "good.json"
    bad = tmp_path / "bad.json"
    good.write_text(json.dumps(repos.standard("good")))
    bad.write_text(json.dumps(repos.standard("bad", foo=1)))
    for argv in (
        ("apply", "-f", str(good), "-f", str(bad), "--yes"),
        ("apply", "-f", str(bad), "--dry-run"),
        ("apply", "-f", str(bad), "--dry-run=server"),
        ("create", "widget", "x"),
        ("create", "standard"),
        ("format", "--no-such-option"),
        ("format", "widgets"),
        ("init", "--governing", "--project"),
        ("lock", "upstream-without-update"),
        ("lock", "--update", "undeclared"),
        ("fetch", "operand"),
        ("migrate", "--from", "v1"),
    ):
        done = run(*argv, "-o", "json", cwd=governed)
        assert done.code != 0 and done.json["changes"] == [], argv
        assert "plan" not in done.json, argv
    for argv in (("validate",), ("get", "standards"), ("version",)):
        assert "changes" not in run(*argv, "-o", "json", cwd=governed).json
    outside = run("format", "-o", "json", cwd=tmp_path)
    assert (
        outside.codes == ["cli.root-not-found"]
        and outside.json["changes"] == []
    )


@pytest.mark.req("PK-CLI-029")
@pytest.mark.parametrize(
    ("number", "code"), [(signal.SIGINT, 130), (signal.SIGTERM, 143)]
)
def test_il1_01_interrupt_at_the_prompt_keeps_the_plan(
    governed: Path, monkeypatch, number: int, code: int
) -> None:
    path = misformat(governed)
    before = path.read_bytes()

    def readline_interrupted(self, plan):
        self._signals.pending = int(number)
        raise KeyboardInterrupt

    monkeypatch.setattr(
        cli_main.TerminalConfirmer, "confirm", readline_interrupted
    )
    tty, _ = terminal("")
    done = run("format", "-o", "json", cwd=governed, tty=tty)
    assert done.code == code and done.json["outcome"] == "cancelled"
    assert done.codes == ["cli.interrupted"] and done.json["changes"] == []
    assert done.json["plan"]["changes"][0]["path"].endswith("example-rule.json")
    assert done.json["diagnostics"][0]["category"] == "cancelled"
    assert path.read_bytes() == before


@pytest.mark.req("PK-MODEL-061", "PK-MODEL-064")
def test_il1_06_missing_container_members_are_missing_fields() -> None:
    for member in ("title", "owner", "lifecycle"):
        doc = repos.container("unit")
        del doc["spec"][member]
        assert found(repos.repo(doc)) == [
            ("ontology.missing-field", "unit.json", f"/spec/{member}")
        ]
    odd = repos.container("unit", discriminator="Risk")
    assert codes(repos.repo(odd)) == ["ontology.schema-violation"]


@pytest.mark.req("PK-STORE-052")
def test_il1_07_document_end_marker_in_front_matter() -> None:
    record = repos.template("decision-record.template.md").replace(
        "name: example-decision", "name: marked"
    )
    marked = record.replace("spec:\n", "...\nspec:\n", 1)
    fs = repos.repo(
        repos.standard(), files={"context/decisions/marked.md": marked}
    )
    assert found(fs) == [("storage.unsafe-yaml", "marked.md", "")]
    assert [i.name for i in snapshot(fs).served()] == ["git-branching"]
    for text in (
        "a: 1\n...\nb: 2\n",
        "a: 1\n--- \nb: 2\n",
        "...\n",
        "a: 1\n... # x\n",
    ):
        with pytest.raises(TextError) as caught:
            parse_yaml(text, make_context().settings.limits)
        assert caught.value.code == "storage.unsafe-yaml", text
    with pytest.raises(TextError) as caught:
        parse_yaml("a: [1\n", make_context().settings.limits)
    assert caught.value.code == "security.malformed-input"
    assert parse_yaml(
        "a: |\n  ...\n  ---\nb: x...\n", make_context().settings.limits
    )


@pytest.mark.req("PK-STORE-048")
@pytest.mark.parametrize(
    ("data", "code"),
    [
        (b"\xef\xbb\xbf" + TOML.encode(), "storage.invalid-encoding"),
        (TOML.encode() + b"# caf\xe9\n", "storage.invalid-encoding"),
        (TOML.replace("\n", "\r\n").encode(), "storage.invalid-line-ending"),
        (TOML.encode() + b"[content\n", "security.malformed-input"),
    ],
)
def test_il1_08_text_rules_for_the_project_file(data: bytes, code: str) -> None:
    _, made = load_project(data, S.keys, S.schemas, S.catalog)
    assert [(d.code, d.category, d.file) for d in made] == [
        (code, "validation", "processkit.toml")
    ]


@pytest.mark.req("PK-STORE-048")
def test_il1_08_through_the_cli(governed: Path) -> None:
    toml = governed / "processkit.toml"
    toml.write_bytes(toml.read_bytes().replace(b"\n", b"\r\n"))
    done = run("validate", "-o", "json", cwd=governed)
    assert done.code == 1 and done.codes == ["storage.invalid-line-ending"]
    assert done.json["revision"]["uncommitted"] is True


@pytest.mark.req("PK-STORE-013", "PK-STORE-055")
def test_il1_10_link_that_leaves_the_content_directory(governed: Path) -> None:
    fixtures = governed / "fixtures"
    fixtures.mkdir()
    marker = "MARKER-OWNER-123"
    (fixtures / "link.json").write_text(
        repos.dumps(repos.standard("link", owner=marker))
    )
    (governed / "context/standards/link.json").symlink_to(
        fixtures / "link.json"
    )
    (governed / "context/standards/inner.json").symlink_to(
        governed / "context/standards/example-rule.json"
    )
    done = run("validate", "-o", "json", cwd=governed)
    made = {d["file"]: d for d in done.json["diagnostics"]}
    escape = made["context/standards/link.json"]
    assert done.code == 1 and escape["code"] == "storage.symlink-escape"
    assert (
        escape["category"] == "validation" and marker not in done.out + done.err
    )
    assert (
        made["context/standards/inner.json"]["code"]
        == "storage.location-mismatch"
    )
    names = run("get", "standards", "-o", "name", cwd=governed).out
    assert names == "Standard/root/example-rule\n"


@pytest.mark.req("PK-STORE-041", "PK-STORE-062", "PK-OUT-001")
def test_il1_11_revision_whenever_a_root_is_selected(governed: Path) -> None:
    head = git(governed, "rev-parse", "HEAD").strip()
    clean = {"commit": head, "uncommitted": False}
    view = run("config", "view", "-o", "json", cwd=governed).json
    assert view["root"] == str(governed) and view["revision"] == clean
    refused = run("init", "--yes", "-o", "json", cwd=governed).json
    assert refused["revision"] == clean and refused["changes"] == []
    assert run("version", "-o", "json", cwd=governed).json["root"] is None
    toml = governed / "processkit.toml"
    toml.write_text(toml.read_text() + "colour = 1\n")
    broken = run("validate", "-o", "json", cwd=governed).json
    assert broken["revision"] == {"commit": head, "uncommitted": True}
    for argv in (("config", "view"), ("get", "widgets"), ("explain", "Nope")):
        document = run(*argv, "-o", "json", cwd=governed).json
        assert (document["root"] is None) == (document["revision"] is None), (
            argv
        )


# -- regression tests for the findings of verification round 1 ---------


def all_files(root: Path) -> set[str]:
    return {str(p) for p in root.rglob("*") if p.is_file() or p.is_symlink()}


@pytest.mark.req("PK-STORE-013", "PK-STORE-055", "PK-STORE-001", "PK-SEC-001")
def test_v1_01_directory_links_are_reported_and_never_entered(
    governed: Path, tmp_path: Path
) -> None:
    outside = tmp_path / "outside"
    (outside / "skill").mkdir(parents=True)
    (outside / "leak.json").write_text(repos.dumps(repos.process("leak")))
    (outside / "skill" / "skill.json").write_text(
        repos.dumps(repos.skill("skill"))
    )
    (governed / "context/processes").symlink_to(outside)
    (governed / "context/skills").mkdir()
    (governed / "context/skills/skill").symlink_to(outside / "skill")
    real = governed / "context/skills/real"
    real.mkdir()
    (real / "skill.json").write_text(repos.dumps(repos.skill("real")))
    (real / "SKILL.md").write_text("Body\n")
    (real / "refs").symlink_to(outside)
    commit(governed)
    before = all_files(outside)
    created = run("create", "proc", "x", "--yes", "-o", "json", cwd=governed)
    assert created.code in (1, 2) and "storage.symlink-escape" in created.codes
    assert created.json["changes"] == [] and all_files(outside) == before
    done = run("validate", "-o", "json", cwd=governed)
    made = {d["file"]: d["code"] for d in done.json["diagnostics"]}
    assert made["context/processes"] == "storage.symlink-escape"
    assert made["context/skills/skill"] == "storage.symlink-escape"
    assert made["context/skills/real/refs"] == "storage.symlink-escape"
    assert done.code == 1 and "leak" not in done.out
    listed = run("get", "proc", "-o", "name", cwd=governed)
    assert listed.out == ""
    applied = run(
        "apply",
        "-f",
        "-",
        "--yes",
        "-o",
        "json",
        cwd=governed,
        stdin=json.dumps(repos.process("y")),
    )
    assert applied.code != 0 and all_files(outside) == before


@pytest.mark.req("PK-STORE-042", "PK-STORE-044", "PK-STORE-055")
def test_v1_01_content_directory_must_stay_in_the_working_copy(
    repo: Path, tmp_path: Path
) -> None:
    outside = tmp_path / "elsewhere"
    outside.mkdir()
    toml = repo / "processkit.toml"
    git_files = all_files(repo / ".git")
    for target, directory in (
        (repo / ".git", "linked"),
        (outside, "linked"),
        (None, ".GIT"),
        (None, ".Processkit/cache"),
    ):
        link = repo / "linked"
        if link.is_symlink():
            link.unlink()
        if target is not None:
            link.symlink_to(target)
        toml.write_text(
            f'schema-version = 1\n[content]\ndirectory = "{directory}"\n'
        )
        for argv in (("validate",), ("create", "standard", "x", "--yes")):
            done = run(*argv, "-o", "json", cwd=repo)
            assert done.codes == ["storage.invalid-content-directory"], (
                directory
            )
            assert done.code == 2
        assert all_files(outside) == set()
        assert all_files(repo / ".git") == git_files
    if (repo / "linked").is_symlink():
        (repo / "linked").unlink()
    nested = repo / "sub"
    (nested / "context").mkdir(parents=True)
    (nested / ".git").write_text("gitdir: elsewhere\n")
    toml.write_text(
        'schema-version = 1\n[content]\ndirectory = "sub/context"\n'
    )
    inside = run("validate", "-o", "json", cwd=repo)
    assert inside.code == 2
    assert inside.codes == ["storage.invalid-content-directory"]


@pytest.mark.req("PK-STORE-001", "PK-STORE-044")
def test_v1_06_no_write_into_a_nested_repository(governed: Path) -> None:
    vendor = governed / "context/skills/vendor"
    vendor.mkdir(parents=True)
    (vendor / ".git").write_text("gitdir: x\n")
    before = all_files(governed)
    done = run("create", "skill", "vendor", "--yes", "-o", "json", cwd=governed)
    assert done.code == 2 and set(done.codes) == {"storage.undeclared-path"}
    assert done.json["diagnostics"][0]["category"] == "usage"
    assert done.json["changes"] == [] and all_files(governed) == before


@pytest.mark.req("PK-STORE-056", "PK-CLI-036", "PK-STORE-062")
def test_v1_02_unknown_git_state_fails_closed(governed: Path) -> None:
    path = misformat(governed)
    path.write_text(path.read_text() + " ")
    before = path.read_bytes()
    (governed / ".git" / "index").write_bytes(b"not an index")
    for argv in (
        ("format", "--yes"),
        ("create", "standard", "example-rule", "--yes"),
    ):
        done = run(*argv, "-o", "json", cwd=governed)
        assert done.code != 0 and done.json["changes"] == [], argv
        assert "storage.target-not-committed" in done.codes
        assert path.read_bytes() == before
    listed = run("get", "standards", "-o", "json", cwd=governed).json
    assert listed["revision"]["uncommitted"] is True
    assert listed["data"]["items"][0]["status"]["uncommitted"] is True
    assert (
        run("config", "view", "-o", "json", cwd=governed).json["revision"][
            "uncommitted"
        ]
        is True
    )


HOSTILE = {
    "huge": '{"n": ' + "9" * 5000 + "}",
    "surrogate": '{"s": "\\ud800"}',
    "range": '{"n": 1e999}',
    "nan": '{"n": NaN}',
    "infinity": '{"n": -Infinity}',
}


@pytest.mark.req("PK-SEC-004", "PK-SEC-021", "PK-SEC-022", "PK-STORE-050")
def test_v1_03_valid_but_hostile_json_values(governed: Path) -> None:
    for name, body in HOSTILE.items():
        (governed / f"context/standards/{name}.json").write_text(body)
    commit(governed)
    before = tree(governed)
    done = run("validate", "-o", "json", cwd=governed)
    assert done.code == 1 and "Traceback" not in done.err
    made = [d for d in done.json["diagnostics"]]
    assert sorted(d["file"].rsplit("/", 1)[1] for d in made) == sorted(
        f"{name}.json" for name in HOSTILE
    )
    for item in made:
        assert item["code"] == "security.malformed-input"
        assert item["category"] == "validation"
        assert (
            item["evidence"]["format"] == "json" and "JSON" in item["message"]
        )
        assert "9999" not in json.dumps(item) and len(json.dumps(item)) <= 4096
    positions = {d["file"].rsplit("/", 1)[1]: d["evidence"] for d in made}
    for name in ("nan", "infinity", "huge", "range"):
        assert positions[f"{name}.json"]["line"] == 1
        assert positions[f"{name}.json"]["column"] == 7
    assert run("get", "standards", "-o", "name", cwd=governed).out == (
        "Standard/root/example-rule\n"
    )
    formatted = run("format", "--yes", "-o", "json", cwd=governed)
    assert formatted.code == 1 and formatted.json["changes"] == []
    assert len(formatted.json["diagnostics"]) == len(HOSTILE)
    assert tree(governed) == before
    for body in HOSTILE.values():
        draft = run(
            "validate", "std", "-f", "-", "-o", "json", cwd=governed, stdin=body
        )
        assert draft.code == 1 and draft.codes == ["security.malformed-input"]


@pytest.mark.req("PK-SEC-004", "PK-SEC-021")
def test_v1_03_hostile_yaml_and_toml_values(governed: Path) -> None:
    for scalar in ("9" * 5000, "1e999", ".inf", ".nan"):
        record = repos.template("decision-record.template.md").replace(
            "  alternatives: []", f"  alternatives: {scalar}"
        )
        done = run(
            "validate",
            "dr",
            "-f",
            "-",
            "-o",
            "json",
            cwd=governed,
            stdin=record,
        )
        assert done.code == 1 and done.codes == ["security.malformed-input"], (
            scalar
        )
    toml = governed / "processkit.toml"
    toml.write_text(toml.read_text() + "big = " + "9" * 5000 + "\n")
    broken = run("validate", "-o", "json", cwd=governed)
    assert broken.code == 1 and "Traceback" not in broken.err


@pytest.mark.req("PK-OUT-001", "PK-CLI-027")
def test_v1_03_internal_error_keeps_root_revision_and_changes(
    governed: Path, monkeypatch
) -> None:
    def defect(ctx, request):
        raise RuntimeError("boom")

    head = git(governed, "rev-parse", "HEAD").strip()
    monkeypatch.setattr(cli_main.format_operation, "run", defect)
    done = run("format", "--yes", "-o", "json", cwd=governed)
    assert done.code == 5 and done.codes == ["cli.internal-error"]
    assert done.json["root"] == str(governed) and done.json["changes"] == []
    assert done.json["revision"] == {"commit": head, "uncommitted": False}


@pytest.mark.req("PK-CLI-026", "PK-SEC-001")
def test_v1_04_no_control_characters_in_text_output(governed: Path) -> None:
    hostile = "\x1b[31mred\x07\x9b2J\r"
    rule = repos.standard("colour", title="T \x1b[31m title \x9b")
    (governed / "context/standards/colour.json").write_text(json.dumps(rule))

    def clean(text: str) -> bool:
        return not any(
            (ord(c) < 0x20 and c not in "\n\t") or 0x7F <= ord(c) < 0xA0
            for c in text
        )

    for argv in (
        ("get", "standards"),
        ("get", "standards", "-o", "wide"),
        ("get", "standard", "colour"),
        ("describe", "standard", "colour"),
        ("get", "standard", hostile),
        ("get", hostile),
        (hostile,),
        ("get", "standards", f"--{hostile}"),
        ("create", "standard", hostile),
        ("validate", "-f", hostile),
        ("get", "standards", "-l", hostile),
        ("get", "standards", "-o", "name", "-n", hostile),
        ("format", "--dry-run"),
    ):
        done = run(*argv, cwd=governed, env={"NO_COLOR": "1"})
        assert clean(done.out) and clean(done.err), argv
    shown = run("get", "standard", hostile, cwd=governed)
    assert "\\x1b[31mred\\x07\\x9b2J\\x0d" in shown.err
    as_json = run("get", "standards", "-o", "json", cwd=governed).json
    titles = [i["item"]["spec"]["title"] for i in as_json["data"]["items"]]
    assert "T \x1b[31m title \x9b" in titles


@pytest.mark.req("PK-CLI-012", "PK-CLI-013")
def test_v1_05_plans_bind_configuration_sources_and_validation_inputs(
    governed: Path, tmp_path: Path, monkeypatch
) -> None:
    created = run(
        "create", "standard", "bound", "--dry-run", "-o", "json", cwd=governed
    ).json
    paths_bound = [i["path"] for i in created["plan"]["inputs"]]
    assert "processkit.toml" in paths_bound
    assert "context/standards/example-rule.json" in paths_bound
    assert paths_bound == sorted(paths_bound)
    source = tmp_path / "draft.json"
    source.write_text(json.dumps(repos.standard("example-rule", owner="New")))
    applied = run(
        "apply", "-f", str(source), "--dry-run", "-o", "json", cwd=governed
    ).json
    bound = {i["path"]: i["digest"] for i in applied["plan"]["inputs"]}
    assert str(source) in bound and "processkit.toml" in bound
    S.schemas.validator(B + "cli/plan.schema.json").validate(applied["plan"])
    real = cli_main.TerminalConfirmer.confirm
    for victim in (source, governed / "processkit.toml"):
        original = victim.read_bytes()

        def edit_then_confirm(self, plan, victim=victim, original=original):
            victim.write_bytes(original + b"\n")
            return real(self, plan)

        monkeypatch.setattr(
            cli_main.TerminalConfirmer, "confirm", edit_then_confirm
        )
        tty, _ = terminal("yes\n")
        target = governed / "context/standards/example-rule.json"
        before = target.read_bytes()
        stale = run(
            "apply", "-f", str(source), "-o", "json", cwd=governed, tty=tty
        )
        assert stale.code == 4 and stale.codes == ["cli.plan-stale"], victim
        assert stale.json["changes"] == [] and target.read_bytes() == before
        victim.write_bytes(original)


@pytest.mark.req("PK-CLI-033")
def test_v1_08_hang_up_at_the_prompt_declines(governed: Path) -> None:
    path = misformat(governed)
    before = path.read_bytes()

    class HungUp(io.StringIO):
        def isatty(self) -> bool:
            return True

        def readline(self, *args) -> str:
            raise OSError(5, "Input/output error")

    done = run("format", "-o", "json", cwd=governed, tty=HungUp())
    assert done.code == 4 and done.codes == ["cli.confirmation-declined"]
    assert done.json["outcome"] == "refused" and path.read_bytes() == before


# -- regression tests for the findings of verification round 2 ---------


@pytest.mark.req("PK-STORE-013", "PK-CLI-013", "PK-CLI-035")
def test_r01_link_created_while_the_prompt_waits(
    governed: Path, tmp_path: Path, monkeypatch
) -> None:
    outside = tmp_path / "outside"
    outside.mkdir()
    drafts = tmp_path / "drafts"
    drafts.mkdir()
    (drafts / "a.json").write_text(
        json.dumps(repos.standard("example-rule", owner="Changed"))
    )
    (drafts / "b.json").write_text(json.dumps(repos.process("new-process")))
    location = governed / "context/processes"
    assert not location.exists()
    real = cli_main.TerminalConfirmer.confirm

    def link_then_confirm(self, plan):
        location.symlink_to(outside)
        return real(self, plan)

    monkeypatch.setattr(
        cli_main.TerminalConfirmer, "confirm", link_then_confirm
    )
    before = (governed / "context/standards/example-rule.json").read_bytes()
    tty, _ = terminal("yes\n")
    done = run("apply", "-f", str(drafts), "-o", "json", cwd=governed, tty=tty)
    assert done.code != 0 and done.json["changes"] == []
    assert set(done.codes) <= {"storage.symlink-escape", "cli.plan-stale"}
    assert "storage.symlink-escape" in done.codes
    assert list(outside.iterdir()) == []
    assert (
        governed / "context/standards/example-rule.json"
    ).read_bytes() == before


@pytest.mark.req("PK-STORE-013", "PK-STORE-020")
def test_r01_the_write_itself_follows_no_link(tmp_path: Path) -> None:
    from processkit.adapters.fs_local import LocalFileSystem
    from processkit.core.ports import AtomicReplaceError

    fs = LocalFileSystem()
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "victim.json").write_text("keep")
    (tmp_path / "dir").symlink_to(outside)
    with pytest.raises(OSError):
        fs.write_atomic(str(tmp_path / "dir" / "new.json"), b"x")
    (tmp_path / "real").mkdir()
    (tmp_path / "real" / "link.json").symlink_to(outside / "victim.json")
    with pytest.raises(AtomicReplaceError):
        fs.write_atomic(str(tmp_path / "real" / "link.json"), b"x")
    assert (outside / "victim.json").read_text() == "keep"
    assert sorted(p.name for p in outside.iterdir()) == ["victim.json"]
    assert sorted(p.name for p in (tmp_path / "real").iterdir()) == [
        "link.json"
    ]


@pytest.mark.req("PK-STORE-013", "PK-STORE-055", "PK-CLI-013")
def test_fu01_an_ancestor_swapped_at_the_write_is_not_followed(
    governed: Path, tmp_path: Path, monkeypatch
) -> None:
    """PK1-P2 closure, residual risk: the destination directory is
    checked, then an ancestor above it becomes a link."""
    from processkit.adapters.fs_local import LocalFileSystem

    outside = tmp_path / "outside"
    (outside / "processes").mkdir(parents=True)
    (governed / "context/processes").mkdir()
    real = LocalFileSystem.write_atomic

    def swap_then_write(self, path, data, **kwargs):
        if not (governed / "context").is_symlink():
            (governed / "context").rename(governed / "context.real")
            (governed / "context").symlink_to(outside)
        return real(self, path, data, **kwargs)

    monkeypatch.setattr(LocalFileSystem, "write_atomic", swap_then_write)
    done = run("create", "proc", "p", "--yes", "-o", "json", cwd=governed)
    assert done.codes == ["storage.write-failed"] and done.code == 3
    assert done.json["outcome"] == "failed" and done.json["changes"] == []
    assert [p.name for p in outside.rglob("*")] == ["processes"]
    assert list((governed / "context.real/processes").iterdir()) == []


def _unreadable_links(monkeypatch, times: int | None) -> list[str]:
    """Make reading a link fail, as it does when a racing writer has
    replaced the link since it was seen; ``times`` None: always."""
    real = os.readlink
    failed: list[str] = []

    def readlink(path, *args, **kwargs):
        if times is None or len(failed) < times:
            failed.append(os.fspath(path))
            raise FileNotFoundError(path)
        return real(path, *args, **kwargs)

    monkeypatch.setattr(os, "readlink", readlink)
    return failed


@pytest.mark.req("PK-STORE-013", "PK-CLI-045", "PK-SEC-001")
@pytest.mark.parametrize("times", [1, 3, None])
def test_an_item_link_that_cannot_be_resolved_is_never_read(
    governed: Path, tmp_path: Path, monkeypatch, times
) -> None:
    """A link in the content directory leads to a file outside the
    repository. While the link is examined, reading its target fails
    (a racing writer; once, three times, or always). On CPython 3.13
    and 3.14 ``os.path.realpath`` then answers the path of the link
    itself, which lies inside the content directory, and the file
    outside was read and served as an item. On every interpreter the
    link is refused now."""
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "leaked.json").write_text(
        repos.dumps(repos.standard("leaked")), encoding="utf-8"
    )
    link = governed / "context/standards/leaked.json"
    link.symlink_to(outside / "leaked.json")
    failed = _unreadable_links(monkeypatch, times)
    done = run("validate", "-o", "json", cwd=governed)
    assert failed and set(failed) == {str(link)}
    made = {d["file"]: d["code"] for d in done.json["diagnostics"]}
    assert made == {"context/standards/leaked.json": "storage.symlink-escape"}
    assert done.code == 1
    failed.clear()
    listed = run("get", "standards", "-o", "json", cwd=governed)
    assert "leaked" not in listed.out


@pytest.mark.req("PK-STORE-013", "PK-CLI-045")
def test_a_content_directory_link_that_cannot_be_resolved_is_outside(
    governed: Path, tmp_path: Path, monkeypatch
) -> None:
    """The same for the content directory: the diagnostic is the one
    for a directory outside the working copy on every interpreter
    (3.13 and 3.14 went on and refused the link later, with another
    code and exit code)."""
    outside = tmp_path / "outside"
    (governed / "context").rename(outside)
    (governed / "context").symlink_to(outside)
    _unreadable_links(monkeypatch, None)
    done = run("validate", "-o", "json", cwd=governed)
    assert done.codes == ["storage.invalid-content-directory"]
    assert done.code == 2


@pytest.mark.req("PK-STORE-013", "PK-CLI-045")
def test_links_that_lead_nowhere_are_refused_by_every_reader(
    governed: Path, tmp_path: Path
) -> None:
    """Links without a target that can be reached (to themselves, to a
    missing path) keep their place in the resolved path; each reader
    refuses them with the code it has for a link. Pinned because the
    resolution no longer comes from the standard library."""
    standards = governed / "context/standards"
    (standards / "loop.json").symlink_to("loop.json")
    (standards / "dangling.json").symlink_to(tmp_path / "nowhere.json")
    done = run("validate", "-o", "json", cwd=governed)
    made = {d["file"]: d["code"] for d in done.json["diagnostics"]}
    assert made == {
        "context/standards/loop.json": "storage.special-file",
        "context/standards/dangling.json": "storage.symlink-escape",
    }
    chosen = run(
        "validate",
        "-f",
        "context/standards/loop.json",
        "-o",
        "json",
        cwd=governed,
    )
    assert chosen.codes == ["storage.special-file"] and chosen.code == 1
    (tmp_path / "rootloop").symlink_to("rootloop")
    named = run(
        "--root",
        str(tmp_path / "rootloop"),
        "validate",
        "-o",
        "json",
        cwd=tmp_path,
    )
    assert named.codes == ["cli.root-not-found"] and named.code == 3
    (tmp_path / "floop.json").symlink_to("floop.json")
    away = run(
        "validate",
        "-f",
        str(tmp_path / "floop.json"),
        "-o",
        "json",
        cwd=governed,
    )
    assert away.codes == ["storage.undeclared-path"] and away.code == 2
    for name in ("loop.json", "dangling.json"):
        (standards / name).unlink()
    (governed / "context").rename(governed / "content.real")
    (governed / "context").symlink_to("context")
    looped = run("validate", "-o", "json", cwd=governed)
    assert looped.codes == ["storage.symlink-escape"] and looped.code == 1
    (governed / "context").unlink()
    (governed / "context").symlink_to(tmp_path / "nowhere")
    dangling = run("validate", "-o", "json", cwd=governed)
    assert dangling.codes == ["storage.invalid-content-directory"]
    assert dangling.code == 2


BAD = b"caf\xe9"


@pytest.mark.req("PK-SEC-004", "PK-CLI-027", "PK-OUT-001")
def test_r02_file_names_that_are_not_utf8(governed: Path) -> None:
    toml = governed / "processkit.toml"
    toml.write_text(
        toml.read_text() + '\n[[document-sources]]\npattern = "handbook/*.md"\n'
        'namespace = "root"\n'
        'labels = { area = "x" }\nsummary = "S"\ntriggers = ["T"]\n'
    )
    root = os.fsencode(governed)
    body = repos.dumps(repos.standard("hidden")).encode()
    with open(root + b"/context/standards/" + BAD + b".json", "wb") as handle:
        handle.write(body)
    os.makedirs(root + b"/context/skills/" + BAD)
    os.makedirs(root + b"/context/skills/ok")
    (governed / "context/skills/ok/skill.json").write_text(
        repos.dumps(repos.skill("ok"))
    )
    (governed / "context/skills/ok/SKILL.md").write_text("Body\n")
    with open(root + b"/context/skills/ok/" + BAD + b".txt", "wb") as handle:
        handle.write(b"x")
    os.makedirs(root + b"/handbook")
    with open(root + b"/handbook/" + BAD + b".md", "wb") as handle:
        handle.write(b"# T\n")
    (governed / "handbook/fine.md").write_text("# Fine\n")
    done = run("validate", "-o", "json", cwd=governed)
    assert done.code == 1 and "Traceback" not in done.err
    made = done.json["diagnostics"]
    assert {d["code"] for d in made} == {"storage.invalid-encoding"}
    assert sorted(d["file"] for d in made) == [
        "context/skills/caf\\xe9",
        "context/skills/ok/caf\\xe9.txt",
        "context/standards/caf\\xe9.json",
        "handbook/caf\\xe9.md",
    ]
    assert all(d["category"] == "validation" for d in made)
    assert "hidden" not in done.out
    for argv in (
        ("get", "standards", "-o", "json"),
        ("get", "doc", "-o", "json"),
        ("get", "skills", "-o", "json"),
        ("config", "view", "-o", "json"),
        ("api-resources", "-o", "json"),
        ("format", "--dry-run", "-o", "json"),
        ("create", "standard", "more", "--dry-run", "-o", "json"),
    ):
        other = run(*argv, cwd=governed)
        assert other.code in (0, 1) and other.json["kind"] == "Result", argv
    names = run("get", "standards", "-o", "name", cwd=governed).out
    assert names == "Standard/root/example-rule\n"
    assert run("get", "doc", "-o", "name", cwd=governed).out == (
        "Document/root/fine\n"
    )
    text = run("validate", cwd=governed)
    assert text.code == 1 and "caf\\xe9" in text.err


@pytest.mark.req("PK-CLI-027", "PK-CLI-028", "PK-CLI-055", "PK-OUT-001")
def test_r02_arguments_that_are_not_utf8(governed: Path) -> None:
    bad = os.fsdecode(BAD)
    cases = (
        ((bad,), "cli.unknown-command", None),
        ((bad, "-o", "json"), "cli.unknown-command", None),
        (("get", bad, "-o", "json"), "cli.unexpected-argument", "get"),
        (
            ("get", "standard", bad, "-o", "json"),
            "cli.unexpected-argument",
            "get item",
        ),
        (
            ("get", "standards", "-l", bad, "-o", "json"),
            "cli.invalid-option-value",
            "get",
        ),
        (
            ("validate", "-f", bad, "-o", "yaml"),
            "cli.invalid-option-value",
            "validate",
        ),
        (
            ("validate", f"--root={bad}", "-o", "json"),
            "cli.invalid-option-value",
            "validate",
        ),
        (
            ("create", "standard", bad, "-o", "json"),
            "cli.unexpected-argument",
            "create",
        ),
        (
            ("get", "standards", f"--{bad}", "-o", "json"),
            "cli.unknown-option",
            "get",
        ),
        (
            ("get", "-o", "json", "--", "standard", bad),
            "cli.unexpected-argument",
            "get item",
        ),
    )
    for argv, code, command in cases:
        done = run(*argv, cwd=governed)
        assert done.code == 2 and "Traceback" not in done.err, argv
        assert code in done.err, argv
        if command is None:
            assert done.out == ""
        else:
            document = yaml.safe_load(done.out)
            ENVELOPE.validate(document)
            assert document["command"] == command
            assert [d["code"] for d in document["diagnostics"]] == [code]
    env = {"PROCESSKIT_ROOT": bad}
    rooted = run("validate", "-o", "json", cwd=governed, env=env)
    assert rooted.code == 2 and rooted.codes == ["cli.invalid-option-value"]
    odd = run(
        "validate", "-o", "json", cwd=governed, env={f"PROCESSKIT_{bad}": "1"}
    )
    assert odd.code == 0 and odd.codes == ["cli.unknown-environment-variable"]


@pytest.mark.req("PK-CLI-012", "PK-CLI-013")
def test_r03_format_binds_the_project_file(governed: Path, monkeypatch) -> None:
    path = misformat(governed)
    before = path.read_bytes()
    plan = run("format", "--dry-run", "-o", "json", cwd=governed).json["plan"]
    assert "processkit.toml" in [i["path"] for i in plan["inputs"]]
    toml = governed / "processkit.toml"
    real = cli_main.TerminalConfirmer.confirm

    def edit_then_confirm(self, plan):
        toml.write_text(toml.read_text() + "# edited\n")
        return real(self, plan)

    monkeypatch.setattr(
        cli_main.TerminalConfirmer, "confirm", edit_then_confirm
    )
    tty, _ = terminal("yes\n")
    stale = run("format", "-o", "json", cwd=governed, tty=tty)
    assert stale.code == 4 and stale.codes == ["cli.plan-stale"]
    assert path.read_bytes() == before
