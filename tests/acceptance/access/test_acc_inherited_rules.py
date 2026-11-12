"""inheritance@v1 journey 8 steps 1 to 4: upstream access rules grant
nothing downstream unless the operator imports them, and a restricted
inherited item needs both the upstream and the downstream rules."""

from __future__ import annotations

import helpers_access as ha
import helpers_inheritance as hi
import helpers_part1 as h1
import pytest

MISSING = "never-existed"
RUNBOOK = "incident-runbook"
OPEN = ["api-design", "code-review", "secure-coding"]
IMPORT = {"inheritance": {"import-access-rules": ["company"]}}
TASK = "Working on incident runbook"


def runbook() -> dict:
    doc = hi.std(RUNBOOK)
    doc["metadata"]["labels"]["sensitivity"] = "restricted"
    return doc


@pytest.fixture
def platform(cli, git, tmp_path):
    """Journey 8: ``company`` restricts ``incident-runbook`` and grants
    ``carol`` everything else and ``alice`` the runbook; ``platform``
    inherits ``company`` and grants ``alice`` and ``bob`` everything.

    The journey lets carol read "all items" upstream and calls
    ``security-team`` "the only rule that allows reading
    incident-runbook"; carol's Role therefore excludes the runbook by a
    selector.
    """
    company = git.init(tmp_path / "company")
    h1.init_repo(cli, company, "--governing")
    hi.write(
        company, hi.secure_coding(), hi.std("code-review"), runbook(),
        ha.role("company-reader", ha.rule(
            ["Standard"], selector="sensitivity notin (restricted)")),
        ha.grant("carol-reads-company", ha.user("carol"),
                 "company-reader"),
        ha.role("security-team", ha.rule(["Standard"], names=[RUNBOOK])),
        ha.grant("alice-on-security-team", ha.user("alice"),
                 "security-team"))
    hi.set_tables(company, hi.restricted(f"Standard/{RUNBOOK}"))
    git.commit_all(company, "company content")
    hi.tag(git, company, "v1.0.0")

    repo = hi.governing(cli, git, tmp_path / "platform")
    hi.set_tables(repo, hi.upstream("company", company, "v1.0.0"))
    hi.fetch_lock(cli, git, repo, commit_lock=False)
    hi.write(
        repo, hi.api_design(),
        ha.role("platform-reader", ha.rule(["Standard"])),
        ha.grant("alice-reads-platform", ha.user("alice"),
                 "platform-reader"),
        ha.grant("bob-reads-platform", ha.user("bob"),
                 "platform-reader"))
    git.commit_all(repo, "platform content and lock")
    return repo


def without_runbook(client) -> None:
    """The runbook is absent from every result, and a direct get equals
    one of a missing item."""
    listed = client.ok("list", kind="Standard")
    context = client.ok("get_context", task=TASK)
    for call in (listed, context):
        ha.absent(call.raw, RUNBOOK, "Incident runbook")
    ha.not_found_twin(client.get(RUNBOOK, "root"),
                      client.get(MISSING, "root"), RUNBOOK, MISSING)


@pytest.mark.req("PK-INH-030", "PK-INH-031", "PK-INH-061", "PK-ACC-020",
                 "inheritance/J8")
def test_upstream_rules_grant_nothing_without_import(cli, platform,
                                                     config, issuer):
    """Step 1."""
    with ha.serve(cli, platform, config) as server:
        carol = ha.oidc(server, issuer, "carol")
        assert carol.listed() == []
        assert carol.context(task=TASK) == []
        assert not carol.has("secure-coding", "root")
        for name in ("alice", "bob"):
            client = ha.oidc(server, issuer, name)
            assert client.listed() == OPEN
            assert client.has("secure-coding", "root")
            without_runbook(client)


@pytest.mark.req("PK-INH-031", "PK-INH-059", "PK-INH-060", "PK-INH-061",
                 "inheritance/J8")
def test_imported_rules_add_grants_and_unlock_restricted_items(
        cli, platform, config, issuer):
    """Step 2."""
    with ha.serve(cli, platform, ha.merged(config, IMPORT)) as server:
        alice = ha.oidc(server, issuer, "alice")
        assert alice.listed() == sorted([*OPEN, RUNBOOK])
        assert alice.has(RUNBOOK, "root")
        assert RUNBOOK in alice.context(task=TASK)
        bob = ha.oidc(server, issuer, "bob")
        assert bob.listed() == OPEN
        without_runbook(bob)
        # PK-INH-060: the imported Binding grants downstream.
        carol = ha.oidc(server, issuer, "carol")
        seen = carol.listed()
        assert {"code-review", "secure-coding"} <= set(seen)
        without_runbook(carol)


@pytest.mark.req("PK-INH-031", "PK-INH-060", "inheritance/J8")
def test_restricted_item_needs_upstream_and_downstream_rules(
        cli, git, platform, config, issuer):
    """Step 3: alice loses her downstream grant."""
    (platform / "context/ontology/bindings/alice-reads-platform.json"
     ).unlink()
    git.commit_all(platform, "remove alice's downstream grant")
    with ha.serve(cli, platform, ha.merged(config, IMPORT)) as server:
        without_runbook(ha.oidc(server, issuer, "alice"))
        assert ha.oidc(server, issuer, "bob").listed() == OPEN


@pytest.mark.req("PK-INH-059", "inheritance/J8")
def test_unknown_imported_upstream_is_a_warning(cli, platform, config,
                                                issuer):
    """Step 4."""
    doc = ha.merged(config, {"inheritance": {
        "import-access-rules": ["company", "unknown"]}})
    with ha.serve(cli, platform, doc) as server:
        assert "inheritance.import-unknown-upstream" in server.stderr
        alice = ha.oidc(server, issuer, "alice")
        assert alice.listed() == sorted([*OPEN, RUNBOOK])
        without_runbook(ha.oidc(server, issuer, "bob"))
    only = ha.merged(config, {"inheritance": {
        "import-access-rules": ["unknown"]}})
    with ha.serve(cli, platform, only) as server:
        assert "inheritance.import-unknown-upstream" in server.stderr
        assert ha.oidc(server, issuer, "carol").listed() == []
        without_runbook(ha.oidc(server, issuer, "alice"))
