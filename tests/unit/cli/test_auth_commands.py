"""``processkit auth whoami`` and ``auth can-i`` through the real
CLI (WP5-13; PK-ACC-027, -037, -042, -047, -048; access-control@v1
journeys 9 and 14; baseline N-23; review F-06, F-21)."""

from __future__ import annotations

import io
import json
import os
from pathlib import Path

import pytest

from fakes import access as fixture
from fakes.context import services
from fakes.server import operator_file, write_repository
from processkit.adapters.identity_os import OsIdentity
from processkit.cli.main import main

S = services()
B = "https://schemas.projectious.work/processkit/v1/"
ENVELOPE = S.schemas.validator(B + "cli/result-envelope.schema.json")
PRINCIPAL = S.schemas.validator(B + "access-control/principal.schema.json")
CAN_I = S.schemas.validator(B + "access-control/can-i-result.schema.json")
RECORD = S.schemas.validator(B + "access-control/access-log-record.schema.json")
ME = OsIdentity().login_name()
LOCAL = {"user": ME, "groups": [], "authenticator": "local"}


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
        return [made["code"] for made in self.json["diagnostics"]]

    @property
    def records(self) -> list[dict]:
        return [
            json.loads(line)
            for line in self.err.splitlines()
            if line.startswith("{")
        ]


def run(*argv: str, cwd: Path) -> Run:
    out, err = io.StringIO(), io.StringIO()
    previous = os.getcwd()
    os.chdir(cwd)
    try:
        code = main(
            list(argv),
            stdin=io.StringIO(""),
            stdout=out,
            stderr=err,
            environ={},
        )
    finally:
        os.chdir(previous)
    return Run(code, out.getvalue(), err.getvalue())


def tree(root: Path) -> dict[str, bytes]:
    return {
        path.relative_to(root).as_posix(): path.read_bytes()
        for path in sorted(root.rglob("*"))
        if path.is_file() and ".git/" not in path.as_posix()
    }


@pytest.fixture()
def working_copy(git_env: Path) -> Path:
    return write_repository(git_env / "repo", *fixture.common_docs())


@pytest.fixture()
def configs(git_env: Path) -> tuple[str, str]:
    without = operator_file(git_env / "without.toml", {})
    granted = operator_file(
        git_env / "with.toml", {"access.impersonators": [ME]}
    )
    return str(without), str(granted)


@pytest.mark.req("PK-ACC-037", "PK-ACC-048")
def test_journey_14_whoami(working_copy, git_env) -> None:
    before = tree(working_copy)
    outside = git_env / "elsewhere"
    outside.mkdir()
    for cwd in (working_copy, outside):
        done = run("auth", "whoami", "-o", "json", cwd=cwd)
        assert done.code == 0 and done.err == ""
        assert done.json["data"] == LOCAL
        PRINCIPAL.validate(done.json["data"])
        assert done.json["diagnostics"] == []
    text = run("auth", "whoami", cwd=outside)
    assert text.code == 0 and f'"user": "{ME}"' in text.out
    assert tree(working_copy) == before and not list(outside.iterdir())
    # The effective user, not the real one (review F-21).
    assert ME == __import__("pwd").getpwuid(os.geteuid()).pw_name


def can_i(config: str, *argv: str, cwd: Path) -> Run:
    return run(
        "auth",
        "can-i",
        *argv,
        "-o",
        "json",
        "--config",
        config,
        "--log-level",
        "error",
        cwd=cwd,
    )


ENG = ("get", "Standard", "eng-std", "-n", "engineering")
ALICE = ("--as", "alice", "--as-group", "engineering@example.com")


@pytest.mark.req(
    "PK-ACC-027",
    "PK-ACC-042",
    "PK-ACC-047",
    "PK-ACC-053",
    "PK-ACC-022",
    "PK-ACC-026",
)
def test_journey_9_can_i_and_impersonation(working_copy, configs) -> None:
    without, granted = configs
    before = tree(working_copy)
    # 1: no privilege: environment failure, nothing evaluated.
    denied = can_i(without, *ENG, *ALICE, cwd=working_copy)
    assert denied.code == 3 and denied.codes == ["access.impersonation-denied"]
    assert denied.json["data"] is None
    assert [r["event"] for r in denied.records] == ["access.impersonation"]
    assert denied.records[0]["fields"] == {
        "principal": LOCAL,
        "verb": "impersonate",
        "outcome": "deny",
        "impersonated": {
            "user": "alice",
            "groups": ["engineering@example.com"],
        },
    }
    # 2: with the privilege.
    allowed = can_i(granted, *ENG, *ALICE, cwd=working_copy)
    assert allowed.code == 0 and allowed.codes == []
    data = allowed.json["data"]
    CAN_I.validate(data)
    assert data == {
        "decision": "allow",
        "principal": {"user": "alice", "groups": ["engineering@example.com"]},
        "request": {
            "verb": "get",
            "kind": "Standard",
            "namespace": "engineering",
            "name": "eng-std",
        },
        "grantedBy": {
            "binding": "Binding/engineering-reads-standards",
            "role": "Role/standards-reader",
            "rule": 0,
        },
    }
    assert [r["event"] for r in allowed.records] == [
        "access.impersonation",
        "access.decision",
    ]
    attempt, decision = allowed.records
    assert attempt["fields"]["outcome"] == "allow"
    # Review F-06 (N-33): the decision is for the impersonated
    # principal with authenticator ``local``; the impersonator is the
    # invoking principal.
    assert decision["fields"] == {
        "principal": {
            "user": "alice",
            "groups": ["engineering@example.com"],
            "authenticator": "local",
        },
        "verb": "get",
        "kind": "Standard",
        "namespace": "engineering",
        "name": "eng-std",
        "outcome": "allow",
        "binding": "Binding/engineering-reads-standards",
        "impersonator": LOCAL,
    }
    assert attempt["correlationId"] == decision["correlationId"]
    for record in (*denied.records, *allowed.records):
        RECORD.validate(record)
        assert record["level"] == "info"
    for argv in (
        ("get", "Standard", "eng-secret", "-n", "engineering", *ALICE),
        ("get", "Standard", "fin-std", "-n", "finance", *ALICE),
        ("get", "Standard", "nope", "-n", "engineering", *ALICE),
        ("list", "Standard", "-n", "engineering", "--as", "carol"),
        ("get", "standards", "eng-std", *ALICE),
        ("list", "Standard", "-n", "finance", *ALICE),
    ):
        done = can_i(granted, *argv, cwd=working_copy)
        assert done.code == 0, argv
        CAN_I.validate(done.json["data"])
        assert done.json["data"]["decision"] == "deny"
        assert done.json["data"]["grantedBy"] is None
        assert done.records[-1]["fields"]["outcome"] == "deny"
        assert done.records[-1]["fields"]["binding"] is None
    bob = can_i(
        granted,
        "list",
        "std",
        "-n",
        "engineering",
        "--as",
        "bob",
        "--as-group",
        "engineering@example.com",
        "--as-group",
        "a",
        "--as-group",
        "engineering@example.com",
        cwd=working_copy,
    )
    assert bob.json["data"]["decision"] == "allow"
    assert bob.json["data"]["request"] == {
        "verb": "list",
        "kind": "Standard",
        "namespace": "engineering",
        "name": None,
    }
    assert bob.json["data"]["principal"]["groups"] == [
        "a",
        "engineering@example.com",
    ]
    assert bob.records[-1]["fields"]["name"] is None
    RECORD.validate(bob.records[-1])
    text = run(
        "auth", "can-i", *ENG, *ALICE, "--config", granted, cwd=working_copy
    )
    assert text.out == (
        "allow Binding/engineering-reads-standards "
        "(Role/standards-reader, rule 0)\n"
    )
    assert tree(working_copy) == before


@pytest.mark.req("PK-ACC-047", "PK-ACC-042")
def test_usage_errors_and_the_order_of_the_checks(
    working_copy, configs, git_env
) -> None:
    without, granted = configs
    # 3: no ``--as``, and a verb that is no access verb.
    missing = can_i(granted, "get", "Standard", "eng-std", cwd=working_copy)
    assert missing.code == 2 and missing.codes == ["cli.missing-argument"]
    verb = can_i(
        granted, "delete", "Standard", "eng-std", *ALICE, cwd=working_copy
    )
    assert verb.code == 2 and verb.codes == ["access.unknown-verb"]
    # No record for a usage error; the verb is checked before the
    # privilege, also without it.
    assert missing.records == [] and verb.records == []
    assert can_i(
        without, "impersonate", "Standard", *ALICE, cwd=working_copy
    ).codes == ["access.unknown-verb"]
    # Unknown TYPE and unknown ``-n``: after the privilege, without a
    # decision record.
    kind = can_i(granted, "get", "Widget", "x", *ALICE, cwd=working_copy)
    assert kind.code == 2 and kind.codes == ["content-kinds.unknown-kind"]
    space = can_i(
        granted, "get", "Standard", "x", "-n", "nope", *ALICE, cwd=working_copy
    )
    assert space.code == 2 and space.codes == ["access.unknown-namespace"]
    for done in (kind, space):
        assert [r["event"] for r in done.records] == ["access.impersonation"]
    # Without the privilege the answer is the same inside and outside
    # a repository: nothing is evaluated.
    outside = git_env / "elsewhere"
    outside.mkdir()
    assert can_i(without, *ENG, *ALICE, cwd=outside).codes == [
        "access.impersonation-denied"
    ]
    nowhere = can_i(granted, *ENG, *ALICE, cwd=outside)
    assert nowhere.code == 3 and nowhere.codes == ["cli.root-not-found"]
    assert [r["event"] for r in nowhere.records] == ["access.impersonation"]
    bad = can_i(
        granted, "get", "Standard", "x", "--as", "a\nb", cwd=working_copy
    )
    assert bad.code == 2 and bad.codes == ["cli.invalid-option-value"]


@pytest.mark.req("PK-ACC-026", "PK-ACC-053")
def test_a_record_that_cannot_be_written_fails_the_command(
    working_copy, configs, git_env
) -> None:
    """Baseline N-24: exit code 5, no decision."""
    _, granted = configs
    full = operator_file(
        git_env / "full.toml",
        {
            "access.impersonators": [ME],
            "logging.sink": "file",
            "logging.file": "/dev/full",
        },
    )
    if not Path("/dev/full").exists():
        pytest.skip("no /dev/full on this platform")
    done = run(
        "auth",
        "can-i",
        *ENG,
        *ALICE,
        "-o",
        "json",
        "--config",
        str(full),
        cwd=working_copy,
    )
    assert done.code == 5 and done.codes == ["cli.internal-error"]
    assert done.json["data"] is None
