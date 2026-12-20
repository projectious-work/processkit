"""Rule model and decisions (WP5-03; journeys J1, J5, J7, J8, J15 of
access-control@v1 reproduced on the in-memory fixture)."""

from __future__ import annotations

import ast
import random
from pathlib import Path

import pytest

from fakes import access as fixture
from fakes import repos
from fakes.access import ALICE, ANONYMOUS, CI_BOT, NOW, grant, rule
from processkit.core.access import evaluate, model
from processkit.core.ports import Principal

ENG = ("Standard", "engineering", "eng-std")
SECRET = ("Standard", "engineering", "eng-secret")
FIN = ("Standard", "finance", "fin-std")
SRC = Path(__file__).resolve().parents[3] / "src" / "processkit"


def served(fs):
    return fixture.snapshot(fs).served()


def access(fs, principal, time=NOW, imported=()):
    items = served(fs)
    base = model.build(items)
    return evaluate.access_set(base, principal, time, items, imported)


def standards(found) -> set[tuple[str, tuple[str, str, str]]]:
    return {
        (verb, (kind, namespace, name))
        for verb, kind, namespace, name in found.rows()
        if kind == "Standard"
    }


def decision(fs, principal, verb, key, time=NOW):
    snapshot = fixture.snapshot(fs)
    base = model.build(snapshot.served())
    grants = evaluate.grants_of(base, principal, time)
    return evaluate.decide(grants, base, verb, snapshot.find(*key))


@pytest.mark.req("PK-ACC-020", "PK-ACC-021", "PK-PROD-011")
def test_journey_1_two_principals() -> None:
    fs = fixture.common()
    assert standards(access(fs, ALICE)) == {("get", ENG), ("list", ENG)}
    every = {
        (verb, key) for verb in ("get", "list") for key in (ENG, SECRET, FIN)
    }
    assert standards(access(fs, CI_BOT)) == every
    found = decision(fs, ALICE, "get", ENG)
    assert (found.outcome, found.binding, found.role, found.rule) == (
        "allow",
        "Binding/engineering-reads-standards",
        "Role/standards-reader",
        0,
    )
    for key in (SECRET, FIN):
        denied = decision(fs, ALICE, "get", key)
        assert (denied.outcome, denied.binding, denied.rule) == (
            "deny",
            None,
            None,
        )


@pytest.mark.req("PK-ACC-020", "PK-ACC-018")
def test_no_binding_means_deny_and_matching_is_exact() -> None:
    fs = fixture.common()
    for principal in (
        Principal("carol", (), "oidc"),
        Principal("alice", (), "oidc"),
        Principal("alice", ("Engineering@example.com",), "oidc"),
        Principal("alice", ("engineering@example.com ",), "oidc"),
        Principal("engineering@example.com", (), "oidc"),
        ANONYMOUS,
    ):
        assert len(access(fs, principal)) == 0
    # The authenticator is not part of the match.
    other = Principal("bob", ("engineering@example.com",), "x509")
    assert standards(access(fs, other)) == standards(access(fs, ALICE))
    user = fixture.common(
        grant("alice-reads", ("User", "alice"), "ops-reader", "finance")
    )
    assert ("get", FIN) in standards(access(user, ALICE))
    assert ("get", FIN) not in standards(
        access(user, Principal("Alice", ALICE.groups, "oidc"))
    )
    # A group named like the user and a user named like a group grant
    # nothing.
    assert ("get", FIN) not in standards(
        access(user, Principal("bob", ("alice",), "oidc"))
    )


@pytest.mark.req("PK-ACC-012", "PK-ACC-021", "PK-ACC-040")
def test_journey_5_anonymous_gets_only_the_named_item() -> None:
    fs = fixture.common(
        fixture.access_role("public", rule(names=["eng-std"])),
        grant(
            "anonymous-reads",
            ("Group", "system:unauthenticated"),
            "public",
            "company",
        ),
    )
    assert standards(access(fs, ANONYMOUS)) == {("get", ENG), ("list", ENG)}


@pytest.mark.req("PK-ACC-018", "PK-ACC-025", "PK-ACC-041", "PK-ACC-054")
def test_journey_7_invalid_access_content_grants_nothing() -> None:
    baseline = standards(access(fixture.common(), ALICE))
    alice = {"principal": "User", "name": "alice"}
    additions = [
        repos.binding(
            "b1",
            "grants-role",
            alice,
            "Role/unknown",
            scope="Container/company",
        ),
        repos.binding(
            "b2",
            "grants-role",
            alice,
            "Role/ops-reader",
            scope="Container/unknown",
        ),
        repos.binding(
            "b3",
            "grants-role",
            "Actor/alice",
            "Role/ops-reader",
            scope="Container/company",
        ),
        repos.binding("b4", "grants-role", alice, "Role/ops-reader"),
        grant(
            "b5",
            ("User", "alice"),
            "ops-reader",
            "company",
            validity={
                "from": "2026-01-01T00:00:00Z",
                "until": "2026-01-01T00:00:00Z",
            },
        ),
    ]
    for document in additions:
        assert standards(access(fixture.common(document), ALICE)) == baseline
    broken = fixture.access_role("ops-reader", rule(fixture.KINDS))
    del broken["spec"]["responsibilities"]
    bound = grant("b6", ("User", "alice"), "ops-reader", "company")
    fs = fixture.common(bound, replace={"ops-reader": broken})
    assert standards(access(fs, ALICE)) == baseline
    assert len(access(fs, CI_BOT)) == 0
    # One invalid selector disables only its own rule.
    mixed = fixture.access_role(
        "mixed",
        rule(selector="sensitivity in ("),
        rule(verbs=["get"], names=["fin-std"]),
    )
    fs = fixture.common(
        mixed, grant("b7", ("User", "alice"), "mixed", "company")
    )
    assert standards(access(fs, ALICE)) == baseline | {("get", FIN)}
    found = decision(fs, ALICE, "get", FIN)
    assert (found.binding, found.role, found.rule) == (
        "Binding/b7",
        "Role/mixed",
        1,
    )
    # A typed reference as subject is no principal: an item named like
    # the user is no proof of identity.
    fs = fixture.common(
        repos.binding(
            "b8",
            "grants-role",
            "Role/standards-reader",
            "Role/ops-reader",
            scope="Container/company",
        )
    )
    assert standards(access(fs, ALICE)) == baseline


@pytest.mark.req("PK-ACC-021", "PK-ACC-041", "PK-ACC-043")
def test_journey_8_scope_validity_and_request_time() -> None:
    getter = fixture.access_role("getter", rule(verbs=["get"]))

    def bound(scope: str, **spec):
        return fixture.common(
            getter, grant("temp", ("User", "alice"), "getter", scope, **spec)
        )

    until = {"until": "2026-11-11T00:02:00Z"}
    fs = bound("company", validity=until)
    assert ("get", FIN) in standards(access(fs, ALICE, NOW))
    assert ("get", FIN) in standards(access(fs, ALICE, NOW + 119.999))
    # ``until`` is exclusive at the boundary second.
    assert ("get", FIN) not in standards(access(fs, ALICE, NOW + 120))
    first = access(fs, ALICE, NOW)
    assert first.digest == access(fs, ALICE, NOW + 30).digest
    assert first.digest != access(fs, ALICE, NOW + 120).digest
    # A sibling scope does not reach ``finance``; the root does.
    assert ("get", FIN) not in standards(access(bound("engineering"), ALICE))
    assert ("get", FIN) in standards(access(bound("root"), ALICE))
    assert ("get", FIN) in standards(access(bound("finance"), ALICE))
    # ``from`` is inclusive; offsets and fractions are honoured.
    fs = bound("root", validity={"from": "2026-11-11T01:01:00+01:00"})
    assert ("get", FIN) not in standards(access(fs, ALICE, NOW + 59.999))
    assert ("get", FIN) in standards(access(fs, ALICE, NOW + 60))
    fs = bound("root", validity={"from": "2026-11-11T00:00:00.5Z"})
    assert ("get", FIN) not in standards(access(fs, ALICE, NOW + 0.25))
    assert ("get", FIN) in standards(access(fs, ALICE, NOW + 0.5))


@pytest.mark.req("PK-ACC-021")
def test_scope_covers_descendants_only_and_containers_are_in_root() -> None:
    reader = fixture.access_role("tree", rule(["Container", "Standard"]))

    def scoped(scope: str):
        fs = fixture.common(
            reader, grant("tree", ("User", "dora"), "tree", scope)
        )
        dora = Principal("dora", (), "oidc")
        return {
            (kind, namespace, name)
            for verb, kind, namespace, name in access(fs, dora).rows()
            if verb == "get" and kind in ("Container", "Standard")
        }

    containers = {
        ("Container", "root", name)
        for name in ("company", "engineering", "finance")
    }
    assert scoped("root") == containers | {ENG, SECRET, FIN}
    # A Container item lives in the root Container, also ``company``
    # itself: a Binding scoped to ``company`` does not reach it.
    assert scoped("company") == {ENG, SECRET, FIN}
    assert scoped("engineering") == {ENG, SECRET}
    assert scoped("finance") == {FIN}


@pytest.mark.req("PK-ACC-040", "PK-ACC-045")
def test_journey_15_rule_narrowing_and_verbs() -> None:
    lister = fixture.access_role(
        "lister", rule(verbs=["list"], names=["eng-std", "fin-std"])
    )
    getter = fixture.access_role(
        "getter", rule(verbs=["get"], selector="sensitivity=confidential")
    )
    fs = fixture.common(
        lister,
        getter,
        grant("a-lists", ("User", "alice"), "lister", "company"),
        grant("a-gets", ("User", "alice"), "getter", "engineering"),
        replace={
            "standards-reader": fixture.access_role("standards-reader"),
        },
    )
    assert standards(access(fs, ALICE)) == {
        ("list", ENG),
        ("list", FIN),
        ("get", SECRET),
    }
    both = fixture.access_role(
        "both", rule(names=["eng-secret", "fin-std"], selector="sensitivity")
    )
    fs = fixture.common(both, grant("b", ("User", "carol"), "both", "root"))
    carol = Principal("carol", (), "oidc")
    assert standards(access(fs, carol)) == {("get", SECRET), ("list", SECRET)}


@pytest.mark.req("PK-ACC-053")
def test_several_granting_bindings_give_the_first_by_code_point() -> None:
    fs = fixture.common(
        grant("zz-first", ("User", "alice"), "ops-reader", "root"),
        grant(
            "Engineering".lower() + "-a",
            ("User", "alice"),
            "ops-reader",
            "root",
        ),
    )
    found = decision(fs, ALICE, "get", ENG)
    assert found.binding == "Binding/engineering-a"
    assert access(fs, ALICE).binding("get", *ENG) == "Binding/engineering-a"
    assert access(fs, ALICE).binding("get", *SECRET) == "Binding/engineering-a"
    assert access(fs, ALICE).binding("get", "Standard", "x", "nope") is None


@pytest.mark.req("PK-ACC-040")
def test_capabilities_and_role_namespace_change_nothing() -> None:
    plain = standards(access(fixture.common(), CI_BOT))
    capable = fixture.access_role(
        "ops-reader",
        rule(fixture.KINDS),
        capabilities=["Skill/triage-ticket", "Capability/none"],
    )
    fs = fixture.common(replace={"ops-reader": capable})
    assert standards(access(fs, CI_BOT)) == plain


@pytest.mark.req("PK-ACC-047")
def test_decide_kind_ignores_names_and_selector() -> None:
    snapshot = fixture.snapshot(fixture.common())
    base = model.build(snapshot.served())
    grants = evaluate.grants_of(base, ALICE, NOW)
    allowed = evaluate.decide_kind(
        grants, base, "list", "Standard", "engineering"
    )
    assert (allowed.outcome, allowed.binding, allowed.rule) == (
        "allow",
        "Binding/engineering-reads-standards",
        0,
    )
    for verb, kind, namespace in (
        ("list", "Standard", "finance"),
        ("list", "MCPServer", "engineering"),
        ("delete", "Standard", "engineering"),
        ("list", "Standard", "company"),
    ):
        found = evaluate.decide_kind(grants, base, verb, kind, namespace)
        assert found.outcome == "deny"
    assert base.known("finance") and not base.known("nope")


@pytest.mark.req("PK-ACC-020")
def test_adding_a_grant_never_removes_an_entry() -> None:
    """Property: rules are additive (no deny rule)."""
    generator = random.Random(5)
    names = ["eng-std", "eng-secret", "fin-std"]
    scopes = ["root", "company", "engineering", "finance"]
    subjects = [("User", "alice"), ("Group", "engineering@example.com")]
    documents: list[dict] = []
    previous = set(access(fixture.common(), ALICE).rows())
    for index in range(12):
        made = rule(
            verbs=generator.sample(["get", "list"], generator.randint(1, 2)),
            names=generator.sample(names, generator.randint(1, 3)),
        )
        if generator.random() < 0.5:
            made["selector"] = generator.choice(
                ["sensitivity", "!sensitivity", "sensitivity=internal"]
            )
        documents.append(fixture.access_role(f"r{index}", made))
        documents.append(
            grant(
                f"g{index}",
                generator.choice(subjects),
                f"r{index}",
                generator.choice(scopes),
            )
        )
        current = set(access(fixture.common(*documents), ALICE).rows())
        assert previous <= current
        previous = current


@pytest.mark.req("PK-ACC-043", "PK-MCP-080")
def test_the_access_core_reads_no_clock() -> None:
    for path in (SRC / "core" / "access").rglob("*.py"):
        tree = ast.parse(path.read_text("utf-8"))
        names = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                names.update(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                names.add(node.module)
        assert not names & {"time", "datetime"}, path
        assert "now(" not in path.read_text("utf-8"), path
