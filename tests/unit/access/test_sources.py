"""Rule sources with inheritance (WP5-03; PK-INH-030, -031, -060,
-061; inheritance@v1 journey 8 steps 1 to 3; baseline N-22, N-37)."""

from __future__ import annotations

import pytest

from fakes import access as fixture
from fakes import repos
from fakes.access import NOW, grant, rule
from fakes.context import make_context
from fakes.inheritance import Project, Repo, override, standard
from fakes.inheritance import rule as std_rule
from processkit.core.access import evaluate, model
from processkit.core.operations.repository import open_snapshot
from processkit.core.ports import Principal

ALICE = Principal("alice", (), "oidc")
BOB = Principal("bob", (), "oidc")
CAROL = Principal("carol", (), "oidc")
RUNBOOK = "incident-runbook"


def company() -> Repo:
    repo = Repo("company")
    repo.add(
        standard("secure-coding", rules=[std_rule("SEC-001")]),
        standard("code-review", rules=[std_rule("REV-001")]),
        standard(RUNBOOK, rules=[std_rule("INC-001")]),
        fixture.access_role(
            "company-reader", rule(names=["secure-coding", "code-review"])
        ),
        grant("carol-reads", ("User", "carol"), "company-reader", "root"),
        fixture.access_role("security-team", rule(names=[RUNBOOK])),
        grant("alice-secures", ("User", "alice"), "security-team", "root"),
    )
    repo.configure(restricted=[f"Standard/{RUNBOOK}"])
    repo.commit("refs/tags/v1.0.0")
    return repo


def platform(*more: dict, alice: bool = True) -> Project:
    project = Project().store(base := company())
    project.use(("company", base, "v1.0.0"))
    project.add(
        standard("api-design", rules=[std_rule("API-001")]),
        fixture.access_role("platform-reader", rule()),
        grant("bob-reads", ("User", "bob"), "platform-reader", "root"),
        *more,
    )
    if alice:
        project.add(
            grant("alice-reads", ("User", "alice"), "platform-reader", "root")
        )
    return project


def names(project: Project, principal: Principal, imported=()) -> set[str]:
    opened = open_snapshot(make_context(project.fs))
    assert opened.snapshot is not None, opened.diagnostics
    items = opened.snapshot.served()
    base = model.build(items)
    found = evaluate.access_set(base, principal, NOW, items, imported)
    listed = {row[3] for row in found.rows() if row[0] == "list"}
    got = {row[3] for row in found.rows() if row[0] == "get"}
    assert listed == got
    return {name for name in got}


EVERY = {"secure-coding", "code-review", "api-design"}


@pytest.mark.req("PK-INH-030", "PK-INH-031", "PK-INH-060", "PK-INH-061")
def test_journey_8_steps_1_to_3() -> None:
    project = platform()
    # 1: upstream rules grant nothing downstream; the restricted item
    # is absent for everyone.
    assert names(project, CAROL) == set()
    assert names(project, ALICE) == EVERY
    assert names(project, BOB) == EVERY
    # 2: with the import both rule sets must allow the restricted item.
    imported = ("company",)
    assert names(project, ALICE, imported) == EVERY | {RUNBOOK}
    assert names(project, BOB, imported) == EVERY
    assert names(project, CAROL, imported) == {"secure-coding", "code-review"}
    # 3: without the downstream grant the upstream allow is not enough.
    without = platform(alice=False)
    assert names(without, ALICE, imported) == set()
    # A name that is no lock entry imports nothing.
    assert names(project, CAROL, ("unknown",)) == set()


@pytest.mark.req("PK-INH-031", "PK-ACC-053")
def test_the_record_names_the_served_repositorys_binding() -> None:
    project = platform()
    opened = open_snapshot(make_context(project.fs))
    items = opened.snapshot.served()
    found = evaluate.access_set(
        model.build(items), ALICE, NOW, items, ("company",)
    )
    assert (
        found.binding("get", "Standard", "root", RUNBOOK)
        == "Binding/alice-reads"
    )


@pytest.mark.req("PK-INH-030", "PK-INH-060")
def test_a_grant_needs_binding_and_role_of_one_repository() -> None:
    """Baseline N-22: a downstream Binding cannot borrow an upstream
    Role, and an overridden upstream Role is no rule of any source."""
    borrowed = platform(
        grant("carol-borrows", ("User", "carol"), "security-team", "root"),
        grant("carol-local", ("User", "carol"), "company-reader", "root"),
    )
    assert names(borrowed, CAROL) == set()
    assert names(borrowed, CAROL, ("company",)) == {
        "secure-coding",
        "code-review",
    }
    replaced = fixture.access_role("company-reader", rule())
    replaced["spec"]["overrides"] = override(
        "company-reader", "company", "1.0.0", effect="replace"
    )["spec"]["overrides"]
    changed = platform(replaced)
    opened = open_snapshot(make_context(changed.fs))
    assert opened.snapshot is not None
    assert names(changed, CAROL, ("company",)) == set()


@pytest.mark.req("PK-INH-030", "PK-INH-060")
def test_an_imported_binding_is_scoped_in_the_effective_tree() -> None:
    """Review F-20 (N-37): the scope of an upstream Binding resolves
    in the Container tree of the served snapshot."""
    base = Repo("company")
    base.add(
        repos.container("guild"),
        standard("guild-rule", rules=[std_rule("G-001")], namespace="guild"),
        fixture.access_role("guild-reader", rule()),
        grant("carol-guild", ("User", "carol"), "guild-reader", "guild"),
    )
    base.commit("refs/tags/v1.0.0")
    project = Project().store(base).use(("company", base, "v1.0.0"))
    project.add(
        repos.container("teams"),
        standard("team-rule", rules=[std_rule("T-001")], namespace="teams"),
    )
    assert names(project, CAROL, ("company",)) == {"guild-rule"}
    assert names(project, CAROL) == set()


@pytest.mark.req("PK-INH-059")
def test_transitive_entry_names() -> None:
    base = company()
    middle = Repo("platform")
    middle.configure(upstreams=[("company", base.source, "v1.0.0")])
    middle.lock(base.entry("company", "v1.0.0"))
    middle.add(
        standard("api-design", rules=[std_rule("API-001")]),
        fixture.access_role("mid-reader", rule()),
        grant("alice-mid", ("User", "alice"), "mid-reader", "root"),
    )
    middle.commit()
    project = Project().store(base, middle).use(("platform", middle, "main"))
    project.add(
        fixture.access_role("leaf-reader", rule()),
        grant("alice-leaf", ("User", "alice"), "leaf-reader", "root"),
    )
    assert names(project, ALICE) == EVERY
    assert names(project, ALICE, ("platform",)) == EVERY
    assert names(project, ALICE, ("platform/company",)) == EVERY | {RUNBOOK}
    assert names(project, CAROL, ("platform/company",)) == {
        "secure-coding",
        "code-review",
    }
    assert names(project, CAROL, ("company",)) == set()
