"""access-control@v1 J9 and J14: ``processkit auth can-i`` with
impersonation, and ``processkit auth whoami``."""

from __future__ import annotations

import helpers_access as ha
import helpers_part1 as h1
import helpers_part2 as h2
import pytest

DENIED = "access.impersonation-denied"
READS = {"binding": "Binding/engineering-reads-standards",
         "role": "Role/standards-reader", "rule": 0}
AS_ALICE = ("--as", "alice", "--as-group", ha.ENG_GROUP)
LOCAL = {"user": ha.login(), "groups": [], "authenticator": "local"}


@pytest.fixture
def plain(home):
    """An operator file without ``access.impersonators``."""
    return ha.write_config(home, {"schema-version": 1})


@pytest.fixture
def trusted(home):
    """An operator file that lets the test user impersonate."""
    return ha.write_config(home, {
        "schema-version": 1, "access": {"impersonators": [ha.login()]}})


def can_i(cli, repo, config, *args):
    return cli("auth", "can-i", *args, "-o", "json", "--config",
               str(config), "--log-level", "error", cwd=repo)


def decided(result) -> dict:
    """The data of a run that evaluated: exit code 0, schema-valid."""
    env = h2.envelope(result, rc=0)
    h1.assert_schema(env["data"], ha.SLUG, "can-i-result.schema.json")
    return env["data"]


def records(result, event: str) -> list[dict]:
    return [ha.access_record(r) for r in h2.log_records(result.stderr)
            if r["event"] == event]


@pytest.mark.req("PK-ACC-027", "PK-ACC-042", "PK-ACC-053",
                 "access-control/J9")
def test_can_i_without_the_privilege_evaluates_nothing(cli, fx, plain):
    result = can_i(cli, fx.repo, plain, "get", "Standard", "eng-std",
                   "-n", "engineering", *AS_ALICE)
    env = h2.envelope(result, rc=3)
    found = h2.diag(env, DENIED)
    assert found["severity"] == "error"
    assert found["category"] == "environment"
    assert env["data"] is None
    attempts = records(result, "access.impersonation")
    assert len(attempts) == 1, result.stderr
    assert attempts[0]["fields"] == {
        "principal": LOCAL, "verb": "impersonate", "outcome": "deny",
        "impersonated": {"user": "alice", "groups": [ha.ENG_GROUP]}}
    assert records(result, "access.decision") == []


@pytest.mark.req("PK-ACC-042", "PK-ACC-047")
def test_can_i_without_operator_configuration_is_denied(cli, fx):
    result = cli("auth", "can-i", "get", "Standard", "eng-std", "-n",
                 "engineering", *AS_ALICE, "-o", "json", cwd=fx.repo)
    env = h2.envelope(result, rc=3)
    assert DENIED in h2.codes(env)
    assert env["data"] is None


# J9 step 2: arguments, decision, grantedBy, request name.
RUNS = [
    (("get", "Standard", "eng-std", "-n", "engineering", *AS_ALICE),
     "allow", READS, "eng-std"),
    (("get", "Standard", "eng-secret", "-n", "engineering", *AS_ALICE),
     "deny", None, "eng-secret"),
    (("get", "Standard", "fin-std", "-n", "finance", *AS_ALICE),
     "deny", None, "fin-std"),
    (("get", "Standard", "nope", "-n", "engineering", *AS_ALICE),
     "deny", None, "nope"),
    (("list", "Standard", "-n", "engineering", "--as", "carol"),
     "deny", None, None),
    (("list", "Standard", "-n", "engineering", "--as", "bob",
      "--as-group", ha.ENG_GROUP), "allow", READS, None),
]


@pytest.mark.req("PK-ACC-022", "PK-ACC-026", "PK-ACC-027", "PK-ACC-042",
                 "PK-ACC-047", "PK-ACC-053", "PK-ACC-046",
                 "access-control/J9")
@pytest.mark.parametrize("args,decision,granted,name", RUNS,
                         ids=["eng-std", "eng-secret", "fin-std", "nope",
                              "carol", "bob-in-group"])
def test_can_i_reports_the_decision_and_the_granting_binding(
        cli, git, fx, trusted, args, decision, granted, name):
    before = h1.repo_files(fx.repo)
    result = can_i(cli, fx.repo, trusted, *args)
    data = decided(result)
    user = args[args.index("--as") + 1]
    groups = [ha.ENG_GROUP] if "--as-group" in args else []
    namespace = args[args.index("-n") + 1]
    assert data == {
        "decision": decision,
        "principal": {"user": user, "groups": groups},
        "request": {"verb": args[0], "kind": "Standard",
                    "namespace": namespace, "name": name},
        "grantedBy": granted,
    }
    # J9 step 4: the records are written although the level is error.
    attempts = records(result, "access.impersonation")
    assert len(attempts) == 1, result.stderr
    assert attempts[0]["fields"] == {
        "principal": LOCAL, "verb": "impersonate", "outcome": "allow",
        "impersonated": {"user": user, "groups": groups}}
    found = records(result, "access.decision")
    assert len(found) == 1, result.stderr
    fields = found[0]["fields"]
    assert fields["impersonator"] == LOCAL
    assert fields["principal"]["user"] == user
    assert fields["principal"]["groups"] == groups
    assert {k: fields[k] for k in ("verb", "kind", "namespace", "name",
                                   "outcome", "binding")} == {
        "verb": args[0], "kind": "Standard", "namespace": namespace,
        "name": name, "outcome": decision,
        "binding": granted["binding"] if granted else None}
    events = [r["event"] for r in h2.log_records(result.stderr)]
    assert events.index("access.impersonation") < events.index(
        "access.decision")
    assert h1.repo_files(fx.repo) == before
    assert h1.porcelain(git, fx.repo) == []


@pytest.mark.req("PK-ACC-047", "PK-ACC-042", "access-control/J9")
def test_can_i_usage_errors(cli, fx, trusted):
    missing = can_i(cli, fx.repo, trusted, "get", "Standard", "eng-std")
    h2.expect_error(missing, "cli.missing-argument", 2)
    verb = can_i(cli, fx.repo, trusted, "delete", "Standard", "eng-std",
                 "--as", "alice")
    h2.expect_error(verb, "access.unknown-verb", 2)
    impersonate = can_i(cli, fx.repo, trusted, "impersonate", "Standard",
                        "--as", "alice")
    h2.expect_error(impersonate, "access.unknown-verb", 2)
    namespace = can_i(cli, fx.repo, trusted, "get", "Standard", "eng-std",
                      "-n", "nowhere", "--as", "alice")
    h2.expect_error(namespace, "access.unknown-namespace", 2)
    kind = can_i(cli, fx.repo, trusted, "get", "Gizmo", "eng-std",
                 "--as", "alice")
    h2.expect_error(kind, "content-kinds.unknown-kind", 2)


@pytest.mark.req("PK-ACC-047")
@pytest.mark.parametrize("type_name", ["standards", "std", "STANDARD",
                                       "Standard"])
def test_can_i_resolves_type_names_and_defaults_to_root(
        cli, fx, trusted, type_name):
    """TYPE as in cli@v1 PK-CLI-049; ``-n`` defaults to ``root``, where
    no Binding of the fixture is scoped."""
    result = can_i(cli, fx.repo, trusted, "list", type_name, *AS_ALICE)
    data = decided(result)
    assert data["request"] == {"verb": "list", "kind": "Standard",
                               "namespace": "root", "name": None}
    assert data["decision"] == "deny" and data["grantedBy"] is None


@pytest.mark.req("PK-ACC-021", "PK-ACC-047", "PK-ACC-053")
def test_can_i_follows_scope_validity_and_binding_order(cli, git, fx,
                                                        trusted):
    """Ancestor scope; the first granting Binding by code-point order of
    its typed reference; an expired Binding grants nothing at the
    invocation's clock reading."""
    args = ("get", "Standard", "fin-std", "-n", "finance", "--as", "x",
            "--as-group", "ops")
    data = decided(can_i(cli, fx.repo, trusted, *args))
    assert data["decision"] == "allow"
    assert data["grantedBy"] == {"binding": "Binding/ops-reads-all",
                                 "role": "Role/ops-reader", "rule": 0}
    fx.add(ha.grant("aaa-ops-too", ha.group("ops"), "ops-reader",
                    "root"),
           ha.grant("zzz-ops-too", ha.group("ops"), "ops-reader",
                    "finance"),
           ha.role("std-reader", ha.rule(["Skill"]),
                   ha.rule(["Standard"], ("get",))),
           ha.grant("was-valid", ha.user("old"), "std-reader", "root",
                    until="2002-01-01T00:00:00Z"),
           ha.grant("still-valid", ha.user("new"), "std-reader", "root",
                    until=ha.FAR_FUTURE))
    git.commit_all(fx.repo, "more bindings")
    data = decided(can_i(cli, fx.repo, trusted, *args))
    assert data["grantedBy"]["binding"] == "Binding/aaa-ops-too"
    old = decided(can_i(cli, fx.repo, trusted, "get", "Standard",
                        "fin-std", "-n", "finance", "--as", "old"))
    assert old["decision"] == "deny" and old["grantedBy"] is None
    new = decided(can_i(cli, fx.repo, trusted, "get", "Standard",
                        "fin-std", "-n", "finance", "--as", "new"))
    assert new["grantedBy"] == {"binding": "Binding/still-valid",
                                "role": "Role/std-reader", "rule": 1}
    listing = decided(can_i(cli, fx.repo, trusted, "list", "Standard",
                            "-n", "finance", "--as", "new"))
    assert listing["decision"] == "deny"


@pytest.mark.req("PK-ACC-037", "PK-ACC-048", "PK-ACC-010", "PK-CLI-041",
                 "access-control/J14")
def test_whoami_reports_the_local_principal(cli, git, fx, home,
                                            tmp_path):
    outside = tmp_path / "plain"
    outside.mkdir()
    for cwd in (fx.repo, outside):
        before = (h1.snapshot(cwd), h1.snapshot(home, skip=()))
        result = cli("auth", "whoami", "-o", "json", cwd=cwd)
        env = h2.envelope(result, rc=0)
        h1.assert_schema(env["data"], ha.SLUG, "principal.schema.json")
        assert env["data"] == LOCAL
        assert env["diagnostics"] == []
        assert (h1.snapshot(cwd), h1.snapshot(home, skip=())) == before
    assert h1.porcelain(git, fx.repo) == []
