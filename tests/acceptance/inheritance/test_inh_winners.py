"""Conflicting upstreams and declared winners (inheritance@v1 journey
4), transitive upstreams and diamonds (journey 11), and resolution
across company, team, and project levels."""

from __future__ import annotations

from types import SimpleNamespace

import helpers_inheritance as hi
import helpers_part1 as h1
import helpers_part2 as h2
import pytest

LOGGING = "Standard/logging"
MISSING = "inheritance.winner-missing"


def logging_of(team: str) -> dict:
    return hi.std("logging", "1.0.0", [hi.rule("LOG-001")],
                  summary=f"Logging rules of {team}.")


def served_valid(cli, repo, name: str) -> bool:
    """Whether ``get Standard`` lists a valid item ``name``."""
    result = cli("get", "Standard", "-o", "json", cwd=repo)
    data = h2.envelope(result)["data"] or {"items": []}
    return any(e["ref"]["name"] == name
               and e["status"]["validation"]["outcome"] == "valid"
               for e in data["items"])


@pytest.fixture
def teams(cli, git, tmp_path):
    """Journey 4 preconditions."""
    a = hi.governing(cli, git, tmp_path / "team-a", logging_of("team-a"),
                     hi.std("only-a"))
    b = hi.governing(cli, git, tmp_path / "team-b", logging_of("team-b"))
    tables = [hi.upstream("team-a", a, "main"),
              hi.upstream("team-b", b, "main")]
    repo = hi.project(cli, git, tmp_path / "project", *tables)
    hi.fetch_lock(cli, git, repo)
    return SimpleNamespace(a=a, b=b, repo=repo, tables=tables)


# --- journey 4 -------------------------------------------------------------

@pytest.mark.req("inheritance/J4", "PK-INH-014", "PK-INH-010",
                 "PK-INH-044", "PK-INH-049", "PK-INH-032", "PK-INH-054",
                 "PK-INH-043", "PK-TEST-003")
def test_journey_4_two_upstreams_provide_the_same_item(cli, git, teams):
    repo, tables = teams.repo, teams.tables

    # 1: no winner: resolution fails; neither candidate is served.
    found = hi.fails(hi.validate(cli, repo), MISSING, names="logging")
    assert sorted(found["evidence"]["upstreams"]) == ["team-a", "team-b"]
    assert found["scope"] == "item", found
    assert not served_valid(cli, repo, "logging")
    assert served_valid(cli, repo, "only-a")

    # 2: a declared winner.
    wins_b = hi.winner(LOGGING, "team-b")
    hi.set_tables(repo, *tables, wins_b)
    hi.passes(hi.validate(cli, repo))
    described = hi.describe(cli, repo, "Standard", "logging")
    assert described["status"]["provenance"]["origin"] == hi.location(
        "team-b", teams.b, hi.head(git, teams.b), hi.std_path("logging"))
    assert described["spec"]["summary"] == "Logging rules of team-b."

    # 3: the order of [[upstream]] tables decides nothing.
    locked = hi.lock_bytes(repo)
    hi.set_tables(repo, *reversed(tables), wins_b)
    result = hi.run_lock(cli, repo)
    assert result.returncode == 0, h1.describe_run(result)
    env = h2.envelope(result, command="lock")
    assert env["plan"]["changes"] == [] and env["changes"] == []
    data = hi.lock_data(result)
    assert data == {"upstreams": [], "added": [], "changed": [],
                    "removed": [], "newlyConflicting": []}
    assert hi.lock_bytes(repo) == locked
    hi.passes(hi.validate(cli, repo))
    assert hi.describe(cli, repo, "Standard", "logging") == described

    # 4: a winner that names an undeclared upstream.
    hi.set_tables(repo, *tables, hi.winner(LOGGING, "team-c"))
    found = hi.fails(hi.validate(cli, repo), "inheritance.winner-invalid")
    assert found["scope"] == "configuration", found

    # 5: team-a stops providing the item; the winner becomes unused.
    (teams.a / hi.std_path("logging")).unlink()
    git.commit_all(teams.a, "drop logging")
    hi.fetch(cli, repo)
    hi.set_tables(repo, *tables, wins_b)
    data = hi.lock(cli, repo, "--update", "team-a")
    for member in ("added", "changed", "removed", "newlyConflicting"):
        assert LOGGING not in data[member], (member, data)
    assert [u["name"] for u in data["upstreams"]] == ["team-a"]
    found = hi.warns(hi.validate(cli, repo), "inheritance.winner-unused")
    assert found["scope"] == "configuration", found
    assert served_valid(cli, repo, "logging")


@pytest.mark.req("PK-INH-049", "PK-INH-054")
def test_invalid_winners(cli, teams):
    repo, tables = teams.repo, teams.tables
    cases = {
        "two winners for one item": [hi.winner(LOGGING, "team-a"),
                                     hi.winner(LOGGING, "team-b")],
        "the same winner twice": [hi.winner(LOGGING, "team-b")] * 2,
        "upstream does not provide the item": [
            hi.winner(LOGGING, "team-b"),
            hi.winner("Standard/only-a", "team-b")],
    }
    for label, winners in cases.items():
        hi.set_tables(repo, *tables, *winners)
        result = hi.validate(cli, repo)
        assert hi.fails(result, "inheritance.winner-invalid"), label


@pytest.mark.req("PK-INH-049")
def test_winner_for_an_item_of_one_upstream_is_unused(cli, teams):
    repo, tables = teams.repo, teams.tables
    hi.set_tables(repo, *tables, hi.winner(LOGGING, "team-b"),
                  hi.winner("Standard/only-a", "team-a"))
    hi.warns(hi.validate(cli, repo), "inheritance.winner-unused")


@pytest.mark.req("PK-INH-049", "PK-INH-032")
@pytest.mark.parametrize("table", [
    '[[winner]]\nitem = "Standard/logging"\n',
    '[[winner]]\nupstream = "team-b"\n',
    '[[winner]]\nitem = "logging"\nupstream = "team-b"\n',
    '[[winner]]\nitem = "Standard/logging"\nupstream = "Team_B"\n',
    '[[winner]]\nitem = "Standard/logging"\nupstream = "team-b"\n'
    'reason = "extra"\n',
], ids=["no-upstream", "no-item", "untyped-item", "bad-upstream-name",
        "unknown-key"])
def test_winner_table_violating_the_schema(cli, teams, table):
    hi.set_tables(teams.repo, *teams.tables, table)
    result = hi.validate(cli, teams.repo)
    env = h2.envelope(result, rc=1)
    codes = h2.codes(env)
    # An unknown key is a closed-schema violation (cli@v1 PK-CONFIG-001).
    assert ("cli.config-invalid-value" in codes
            or "cli.config-unknown-key" in codes), codes


@pytest.mark.req("PK-INH-050", "PK-INH-014", "PK-INH-055")
def test_override_names_the_upstream_that_wins(cli, git, teams):
    repo = teams.repo
    hi.set_tables(repo, *teams.tables, hi.winner(LOGGING, "team-b"))
    local = hi.std("logging", "5.0.0", summary="Project logging rules.")
    hi.write(repo, hi.replacing(local, "team-a", "1.0.0"))
    hi.fails(hi.validate(cli, repo),
             "inheritance.override-target-not-found")
    hi.write(repo, hi.replacing(local, "team-b", "1.0.0"))
    hi.passes(hi.validate(cli, repo))
    prov = hi.describe(cli, repo, "Standard", "logging")["status"][
        "provenance"]
    assert prov["origin"]["upstream"] == "team-b"
    assert [(o["upstream"], o["effect"], o["declaredAt"]["upstream"])
            for o in prov["overrides"]] == [("team-b", "replace", None)]


@pytest.mark.req("PK-INH-014", "PK-INH-011")
def test_local_item_does_not_settle_two_upstreams(cli, teams):
    """A local item without an override is no winner declaration."""
    hi.write(teams.repo, hi.std("logging", "5.0.0"))
    result = hi.validate(cli, teams.repo)
    env = h2.envelope(result, rc=1)
    assert {MISSING, "inheritance.conflict"} & set(h2.codes(env))


@pytest.mark.req("PK-INH-010", "PK-INH-014", "PK-INH-032")
def test_upstream_order_changes_no_served_result(cli, git, tmp_path):
    """interfaces.yaml resolution.order_independence."""
    a = hi.governing(cli, git, tmp_path / "team-a", logging_of("team-a"))
    b = hi.governing(cli, git, tmp_path / "team-b", logging_of("team-b"))
    served = []
    for index, order in enumerate([("team-a", "team-b"),
                                   ("team-b", "team-a")]):
        sources = {"team-a": a, "team-b": b}
        tables = [hi.upstream(n, sources[n], "main") for n in order]
        repo = hi.project(cli, git, tmp_path / f"project-{index}",
                          *tables, hi.winner(LOGGING, "team-a"))
        hi.fetch_lock(cli, git, repo)
        hi.passes(hi.validate(cli, repo))
        entry = hi.listing(cli, repo)["logging"]
        served.append((entry["item"], entry["status"],
                       hi.lock_bytes(repo)))
    assert served[0] == served[1]
    assert served[0][1]["provenance"]["origin"]["upstream"] == "team-a"


# --- journey 11 ------------------------------------------------------------

@pytest.fixture
def diamond(cli, git, tmp_path):
    """Journey 11 preconditions, before step 1."""
    w = hi.world(cli, git, tmp_path, locked=False)
    security = hi.governing(cli, git, tmp_path / "security",
                            hi.std("threat-model"))
    hi.set_tables(security, hi.upstream("company", w.company, "v1.0.0"))
    hi.fetch_lock(cli, git, security)
    tables = [hi.upstream("platform", w.platform, "main"),
              hi.upstream("security", security, "main")]
    repo = hi.project(cli, git, tmp_path / "project", *tables)
    return SimpleNamespace(w=w, security=security, repo=repo,
                           tables=tables)


@pytest.mark.req("inheritance/J11", "PK-INH-041", "PK-INH-046",
                 "PK-INH-047", "PK-INH-010", "PK-INH-014", "PK-INH-040",
                 "PK-INH-043", "PK-TEST-003")
def test_journey_11_transitive_upstreams_and_diamonds(cli, git, diamond):
    repo, w, security = diamond.repo, diamond.w, diamond.security
    v1 = hi.head(git, w.company, "v1.0.0")

    # 1: a diamond reaching one commit twice is one item.
    hi.fetch_lock(cli, git, repo)
    locked = hi.entries(repo)
    assert list(locked) == ["platform", "platform/company", "security",
                            "security/company"]
    assert locked["platform/company"]["commit"] == v1
    assert locked["security/company"]["commit"] == v1
    # Transitive entries are copied from the upstream's own lock.
    for name, upstream_repo in (("platform", w.platform),
                                ("security", security)):
        own = hi.entries(upstream_repo)["company"]
        assert locked[f"{name}/company"] == dict(
            own, name=f"{name}/company")
    hi.passes(hi.validate(cli, repo))
    assert served_valid(cli, repo, "code-review")
    assert sorted(hi.listing(cli, repo)) == sorted(
        [*hi.FOUR, "threat-model"])

    # 2: the two paths now reach company at two commits.
    hi.write(w.company, hi.std("code-review", "1.1.0"))
    git.commit_all(w.company, "code-review 1.1.0")
    v11 = hi.tag(git, w.company, "v1.1.0")
    hi.set_tables(security, hi.upstream("company", w.company, "v1.1.0"))
    git.commit_all(security, "company at v1.1.0")
    hi.fetch_lock(cli, git, security)
    hi.fetch(cli, repo)
    data = hi.lock(cli, repo, "--update", "security")
    git.commit_all(repo, "update security")
    assert {u["name"] for u in data["upstreams"]} == {
        "security", "security/company"}
    assert set(data["newlyConflicting"]) == {
        "Standard/code-review", "Standard/secure-coding"}
    assert hi.entries(repo)["security/company"]["commit"] == v11
    assert hi.entries(repo)["platform/company"]["commit"] == v1
    result = hi.validate(cli, repo)
    hi.fails(result, MISSING, names="code-review")
    hi.fails(result, MISSING, names="secure-coding")
    found = hi.fails(result, MISSING, names="code-review")
    assert sorted(found["evidence"]["upstreams"]) == ["platform",
                                                      "security"]

    # 3: a winner for one of the two items.
    hi.set_tables(repo, *diamond.tables,
                  hi.winner("Standard/code-review", "security"))
    result = hi.validate(cli, repo)
    env = h2.envelope(result, rc=1)
    assert not hi.of_item(env["diagnostics"], MISSING, "code-review")
    assert hi.of_item(env["diagnostics"], MISSING, "secure-coding")
    described = hi.describe(cli, repo, "Standard", "code-review")
    assert described["status"]["provenance"]["origin"] == hi.location(
        "security/company", w.company, v11, hi.std_path("code-review"))
    assert described["status"]["validation"]["outcome"] == "valid"
    assert described["spec"]["version"] == "1.1.0"


LOCK_FAULTS = ["absent", "unsupported-version", "schema", "outdated"]


def loose_repo(cli, git, base, company, fault: str):
    """A governing repository whose own lock is ``fault``."""
    loose = hi.governing(cli, git, base / "loose", hi.std("loose-rule"))
    hi.set_tables(loose, hi.upstream("company", company, "v1.0.0"))
    git.commit_all(loose, "declare company")
    if fault == "absent":
        return loose
    hi.fetch_lock(cli, git, loose)
    if fault == "unsupported-version":
        hi.edit_lock(loose, lambda doc: doc.update(
            apiVersion="lock.processkit.projectious.work/v2"))
    elif fault == "schema":
        hi.edit_lock(loose, lambda doc: doc["upstreams"][0].pop("digest"))
    elif fault == "outdated":
        hi.set_tables(loose, hi.upstream("company", company, "main"))
    git.commit_all(loose, f"lock {fault}")
    return loose


@pytest.mark.req("inheritance/J11", "PK-INH-041", "PK-INH-039",
                 "PK-INH-054")
@pytest.mark.parametrize("fault", LOCK_FAULTS)
def test_upstream_whose_own_lock_is_invalid(cli, git, tmp_path, fault):
    """Journey 11 step 4, for every reason of interfaces.yaml errors."""
    company = hi.company_repo(cli, git, tmp_path)
    loose = loose_repo(cli, git, tmp_path, company, fault)
    repo = hi.project(cli, git, tmp_path / "project",
                      hi.upstream("company", company, "v1.0.0"),
                      hi.upstream("loose", loose, "main"))
    files = h1.repo_files(repo)
    result = hi.run_fetch(cli, repo)
    env = h2.envelope(result, command="fetch")
    found = [d for d in env["diagnostics"]
             if d["code"] == "inheritance.upstream-lock-invalid"]
    assert found, h1.describe_run(result)
    assert found[0]["evidence"]["reason"] == fault, found[0]
    assert found[0]["scope"] == "upstream", found[0]
    assert found[0]["category"] == "validation", found[0]
    assert hi.mentions(found[0], "loose")
    # Every other upstream is still fetched (PK-INH-039).
    data = hi.fetch_data(result)
    v1 = hi.head(git, company, "v1.0.0")
    assert [c["result"] for c in data["commits"]
            if c["commit"] == v1 and "company" in c["for"]] == ["fetched"]
    assert h1.repo_files(repo) == files


@pytest.mark.req("inheritance/J11", "PK-INH-048", "PK-INH-046",
                 "PK-INH-054")
def test_error_inside_an_upstream_makes_that_upstream_invalid(
        cli, git, diamond):
    """Journey 11 step 5."""
    repo, w = diamond.repo, diamond.w
    hi.fetch_lock(cli, git, repo)
    hi.passes(hi.validate(cli, repo))
    hi.write(w.platform, hi.std("code-review", "7.0.0"))
    git.commit_all(w.platform, "colliding code-review")
    hi.fetch(cli, repo)
    hi.lock(cli, repo, "--update", "platform")
    found = hi.fails(hi.validate(cli, repo),
                     "inheritance.upstream-invalid", names="platform")
    assert found["evidence"]["code"] == "inheritance.conflict", found
    assert found["scope"] == "upstream", found
    # The items the upstream diagnostic concerns are not served from it;
    # its other items still are.
    listed = cli("get", "Standard", "-o", "json", cwd=repo)
    data = h2.envelope(listed)["data"] or {"items": []}
    for entry in data["items"]:
        origin = entry["status"]["provenance"]["origin"]
        if entry["ref"]["name"] == "code-review":
            assert origin["upstream"] != "platform", origin
            assert entry["item"].get("spec", {}).get(
                "version") != "7.0.0"
    assert served_valid(cli, repo, "api-design")


# --- company, team, project ------------------------------------------------

@pytest.mark.req("PK-INH-046", "PK-INH-015", "PK-INH-055", "PK-INH-051",
                 "PK-PROD-009", "PK-TEST-003")
def test_overrides_at_two_levels_are_applied_and_recorded_in_order(
        cli, git, tmp_path):
    """company provides code-review; platform amends it; the project
    amends the result. Provenance lists both overrides, nearest to the
    origin first."""
    w = hi.world(cli, git, tmp_path, locked=False)
    team_override = hi.amend(
        "code-review", "company", "1.0.0", reason="team practice",
        add_rules=[hi.rule("PLAT-001", "SHOULD")])
    hi.write(w.platform, team_override)
    team_commit = hi.commit(git, w.platform, "team override")
    pay = w.payments
    hi.fetch_lock(cli, git, pay)
    v1 = hi.head(git, w.company, "v1.0.0")
    path = hi.std_path("code-review")

    # The project sees the team's amended item, provided by platform.
    served = hi.item(cli, pay, "Standard", "code-review")
    assert hi.rules(served) == [("GEN-001", "MUST"),
                                ("PLAT-001", "SHOULD")]
    team_entry = {
        "declaredAt": hi.location("platform", w.platform, team_commit,
                                  path),
        "upstream": "company", "name": "code-review", "version": "1.0.0",
        "reason": "team practice", "effect": "amend", "stale": False}
    assert served["status"]["provenance"] == {
        "origin": hi.location("platform/company", w.company, v1, path),
        "overrides": [team_entry], "restricted": False}

    # The project amends the amended item.
    hi.write(pay, hi.amend(
        "code-review", "platform", "1.0.0", reason="project practice",
        rule_levels=[hi.level("PLAT-001", "MUST")],
        add_rules=[hi.rule("PROJ-001", "MAY")]))
    hi.passes(hi.validate(cli, pay))
    served = hi.item(cli, pay, "Standard", "code-review")
    assert hi.rules(served) == [("GEN-001", "MUST"), ("PLAT-001", "MUST"),
                                ("PROJ-001", "MAY")]
    assert served["spec"]["version"] == "1.0.0"
    prov = served["status"]["provenance"]
    assert prov["origin"] == hi.location(
        "platform/company", w.company, v1, path)
    assert prov["overrides"] == [team_entry, {
        "declaredAt": hi.location(None, None, hi.head(git, pay), path),
        "upstream": "platform", "name": "code-review",
        "version": "1.0.0", "reason": "project practice",
        "effect": "amend", "stale": False}]


@pytest.mark.req("PK-INH-046", "PK-INH-049", "PK-INH-047")
def test_winner_declared_by_an_upstream_applies_downstream(
        cli, git, teams, tmp_path):
    """PK-INH-046: an upstream's effective item set is resolved with
    that upstream's own processkit.toml (its winners)."""
    middle = hi.governing(cli, git, tmp_path / "middle")
    hi.set_tables(middle, *teams.tables, hi.winner(LOGGING, "team-b"))
    hi.fetch_lock(cli, git, middle)
    hi.passes(hi.validate(cli, middle))
    repo = hi.project(cli, git, tmp_path / "leaf",
                      hi.upstream("middle", middle, "main"))
    hi.fetch_lock(cli, git, repo)
    assert list(hi.entries(repo)) == ["middle", "middle/team-a",
                                      "middle/team-b"]
    hi.passes(hi.validate(cli, repo))
    described = hi.describe(cli, repo, "Standard", "logging")
    assert described["status"]["provenance"]["origin"] == hi.location(
        "middle/team-b", teams.b, hi.head(git, teams.b),
        hi.std_path("logging"))
    assert described["spec"]["summary"] == "Logging rules of team-b."


@pytest.mark.req("PK-INH-010", "PK-INH-046")
def test_resolution_is_deterministic_for_a_revision_and_lock(
        cli, git, tmp_path):
    """Two clones of one revision with one lock serve the same items."""
    w = hi.world(cli, git, tmp_path)
    clone = tmp_path / "clone"
    git("clone", "-q", str(w.payments), str(clone), cwd=tmp_path)
    hi.fetch(cli, clone)
    outputs = []
    for repo in (w.payments, clone):
        entries = hi.listing(cli, repo)
        outputs.append({name: (e["item"], e["status"])
                        for name, e in entries.items()})
        assert hi.lock_bytes(repo) == hi.lock_bytes(w.payments)
    assert outputs[0] == outputs[1]
    assert sorted(outputs[0]) == sorted(hi.FOUR)
