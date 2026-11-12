"""Requirements earlier phases handed over because they need upstreams:
ontology@v1 PK-MODEL-022, PK-MODEL-066, PK-MODEL-074 (journeys J4 step
12, J6 step 1, J8 steps 6 and 7), security@v1 journey 2 (upstream
part), PK-SEC-001 and PK-SEC-002 for upstream content, and the
provenance of every item the CLI and the stdio MCP server serve."""

from __future__ import annotations

import json

import helpers_inheritance as hi
import helpers_mcp as hm
import helpers_part1 as h1
import helpers_part2 as h2
import pytest

MARKER = "OUTSIDE-UPSTREAM-MARKER-7f3a"
DECISION = "context/decisions/adopt-github-flow.md"


def downstream(cli, git, tmp_path, upstream_repo):
    repo = hi.project(cli, git, tmp_path / "project",
                      hi.upstream("company", upstream_repo, "main"))
    hi.fetch_lock(cli, git, repo)
    return repo


def referring(name: str, *refs: str) -> dict:
    return hi.std(name, references=[
        {"title": f"Reference {i}", "ref": ref}
        for i, ref in enumerate(refs)])


# --- ontology J4 step 12: upstream Containers are known --------------------

@pytest.fixture
def org(cli, git, tmp_path):
    """The Containers of ontology@v1 journey J4 in an upstream."""
    company = hi.governing(
        cli, git, tmp_path / "company",
        h1.container("company"),
        h1.container("engineering", parent="company",
                     discriminator="Team"),
        h1.container("payments", parent="engineering",
                     discriminator="Project"),
        h1.standard("api-style", namespace="engineering"))
    return company, downstream(cli, git, tmp_path, company)


@pytest.mark.req("ontology/J4", "PK-MODEL-066", "PK-INH-046",
                 "PK-INH-015")
def test_inherited_containers_are_known_namespaces_and_parents(
        cli, git, org):
    company, repo = org
    hi.write(repo, h1.standard("local-style", namespace="engineering"),
             h1.container("squad", parent="payments"))
    hi.passes(hi.validate(cli, repo))
    listed = hi.listing(cli, repo, "Standard", "-n", "engineering")
    assert sorted(listed) == ["api-style", "local-style"]
    assert listed["api-style"]["status"]["provenance"]["origin"] == (
        hi.location("company", company, hi.head(git, company),
                    hi.std_path("api-style")))
    assert listed["local-style"]["status"]["provenance"]["origin"][
        "upstream"] is None
    described = hi.describe(cli, repo, "Container", "payments")
    assert described["status"]["provenance"]["origin"]["upstream"] == (
        "company")


@pytest.mark.req("PK-MODEL-066", "PK-INH-011")
def test_unknown_namespace_still_fails_with_inherited_containers(
        cli, org):
    _company, repo = org
    hi.write(repo, h1.standard("local-style", namespace="nowhere"))
    hi.fails(hi.validate(cli, repo), "ontology.unknown-namespace")
    hi.write(repo, h1.standard("local-style", namespace="engineering"),
             h1.container("squad", parent="unknown-unit"))
    hi.fails(hi.validate(cli, repo), "ontology.unknown-parent")


@pytest.mark.req("PK-MODEL-066", "PK-INH-011", "PK-INH-050")
def test_local_container_named_like_an_inherited_one_is_a_conflict(
        cli, org):
    """PK-MODEL-066: handled as PK-INH-011 defines, not as
    ontology.duplicate-container (PK-MODEL-047 applies to the
    Containers one repository declares itself)."""
    _company, repo = org
    hi.write(repo, h1.container("engineering", discriminator="Team"))
    hi.fails(hi.validate(cli, repo), "inheritance.conflict",
             names="engineering")


# --- ontology J6 step 1: references to inherited items ---------------------

@pytest.fixture
def refs(cli, git, tmp_path):
    company = hi.governing(cli, git, tmp_path / "company",
                           hi.std("git-branching"))
    h1.write_text(company / DECISION,
                  h1.decision_yaml("adopt-github-flow"))
    git.commit_all(company, "decision")
    repo = downstream(cli, git, tmp_path, company)
    hi.write(repo, h1.container("engineering"))
    return company, repo


@pytest.mark.req("ontology/J6", "PK-MODEL-022", "PK-MODEL-021",
                 "PK-INH-055", "PK-INH-015")
def test_references_to_inherited_items_resolve_through_the_lock(
        cli, git, refs):
    company, repo = refs
    targets = ["Standard/git-branching",
               "DecisionRecord/adopt-github-flow",
               "Container/engineering"]
    hi.write(repo, referring("local-style", *targets))
    hi.passes(hi.validate(cli, repo))
    commit_id = hi.entries(repo)["company"]["commit"]
    status = hi.describe(cli, repo, "Standard", "local-style")["status"]
    assert status["references"] == [
        {"pointer": "/spec/references/0/ref", "ref": targets[0],
         "resolved": True, "origin": hi.location(
             "company", company, commit_id,
             hi.std_path("git-branching"))},
        {"pointer": "/spec/references/1/ref", "ref": targets[1],
         "resolved": True, "origin": hi.location(
             "company", company, commit_id, DECISION)},
        # A local target carries no origin (status.schema.json).
        {"pointer": "/spec/references/2/ref", "ref": targets[2],
         "resolved": True},
    ]
    # The origin of a reference is the target's provenance.origin.
    target = hi.describe(cli, repo, "Standard", "git-branching")
    assert target["status"]["provenance"]["origin"] == (
        status["references"][0]["origin"])
    # The same status over MCP.
    with hm.serve(cli, repo) as server:
        got = server.ok("get", kind="Standard", name="local-style",
                        level=1).data
        assert got["status"]["references"] == status["references"]


@pytest.mark.req("PK-MODEL-022", "PK-MODEL-023", "PK-INH-002")
def test_reference_resolves_only_against_the_locked_revision(
        cli, git, refs):
    """An item added upstream after the lock is not a reference target
    until fetch and lock run."""
    company, repo = refs
    hi.write(company, hi.std("later-rule"))
    git.commit_all(company, "later rule")
    hi.fetch(cli, repo)
    hi.write(repo, referring("local-style", "Standard/later-rule"))
    hi.fails(hi.validate(cli, repo), "ontology.unresolved-reference")
    hi.lock(cli, repo, "--update")
    hi.passes(hi.validate(cli, repo))
    status = hi.describe(cli, repo, "Standard", "local-style")["status"]
    assert status["references"][0]["origin"]["commit"] == hi.head(
        git, company)


@pytest.mark.req("PK-MODEL-022", "PK-INH-055")
def test_reference_to_a_transitively_inherited_item(cli, git, tmp_path):
    w = hi.world(cli, git, tmp_path)
    hi.write(w.payments, referring("local-style",
                                   "Standard/secure-coding"))
    hi.passes(hi.validate(cli, w.payments))
    status = hi.describe(cli, w.payments, "Standard",
                         "local-style")["status"]
    assert status["references"][0]["origin"] == hi.location(
        "platform/company", w.company,
        hi.head(git, w.company, "v1.0.0"),
        hi.std_path("secure-coding"))


# --- ontology J8 steps 6 and 7: inherited extensions -----------------------

@pytest.fixture
def ext(cli, git, tmp_path):
    company = hi.governing(cli, git, tmp_path / "company",
                           h1.extension())
    return company, downstream(cli, git, tmp_path, company)


@pytest.mark.req("ontology/J8", "PK-MODEL-057", "PK-MODEL-040",
                 "PK-INH-015", "PK-INH-055")
def test_inherited_extension_is_listed_with_upstream_provenance(
        cli, git, ext):
    """Journey J8 step 6."""
    company, repo = ext
    hi.passes(hi.validate(cli, repo))
    result = cli("explain", "Incident", "-o", "json", cwd=repo)
    entry = h2.envelope(result, command="explain", rc=0)["data"]
    assert entry["name"] == "Incident"
    assert entry["namespace"] == "example.com"
    assert entry["extension"] == "OntologyExtension/incident-management"
    described = hi.describe(cli, repo, "OntologyExtension",
                            "incident-management")
    assert described["status"]["provenance"] == {
        "origin": hi.location(
            "company", company, hi.head(git, company),
            "context/ontology/extensions/incident-management.json"),
        "overrides": [], "restricted": False}


@pytest.mark.req("ontology/J8", "PK-MODEL-074", "PK-INH-046")
def test_local_extension_cannot_declare_an_inherited_namespace(cli, ext):
    """Journey J8 step 7."""
    _company, repo = ext
    local = h1.extension("local-incidents")
    assert local["spec"]["namespace"] == "example.com"
    local["spec"]["concepts"][0]["name"] = "Outage"
    hi.write(repo, local)
    hi.fails(hi.validate(cli, repo),
             "ontology.extension-namespace-taken")
    # Another namespace is fine.
    local["spec"]["namespace"] = "example.org"
    hi.write(repo, local)
    hi.passes(hi.validate(cli, repo))


@pytest.mark.req("PK-MODEL-073", "PK-MODEL-041", "PK-INH-046")
def test_local_extension_cannot_add_a_name_an_inherited_one_adds(
        cli, ext):
    """PK-MODEL-073: two extensions in the effective item set add the
    same name."""
    _company, repo = ext
    local = h1.extension("local-incidents")
    local["spec"]["namespace"] = "example.org"
    assert local["spec"]["concepts"][0]["name"] == "Incident"
    hi.write(repo, local)
    hi.fails(hi.validate(cli, repo), "ontology.extension-duplicate-name")


# --- security journey 2: symlink escape in an upstream ---------------------

@pytest.mark.req("security/J2", "PK-SEC-001", "PK-INH-038",
                 "PK-STORE-013")
def test_symlink_in_an_upstream_exposes_nothing_outside_it(
        cli, git, tmp_path):
    """The upstream's content directory holds symbolic links to files
    outside the upstream; one target is itself a valid Standard."""
    outside = tmp_path / "outside.txt"
    outside.write_text(f"{MARKER}\n", encoding="utf-8")
    leaked = hi.std("leaked", summary=f"{MARKER} must never be served.")
    outside_item = tmp_path / "outside-leaked.json"
    outside_item.write_text(h1.dump(leaked), encoding="utf-8")

    company = hi.governing(cli, git, tmp_path / "company",
                           hi.std("code-review"), hm.triage_ticket())
    standards = company / "context" / "standards"
    (standards / "leaked.json").symlink_to(outside_item)
    (standards / "relative.json").symlink_to(
        "../../../outside-leaked.json")
    (company / "context" / "skills" / "triage-ticket"
     / "notes.md").symlink_to(outside)
    commit_id = hi.commit(git, company, "escaping links")
    assert git("ls-tree", "-r", commit_id, cwd=company).count(
        "120000") == 3

    repo = hi.project(cli, git, tmp_path / "project",
                      hi.upstream("company", company, "main"))
    runs = [cli("fetch", "-o", "json", cwd=repo),
            cli("lock", "--yes", "-o", "json", cwd=repo)]
    assert runs[0].returncode == 0, h1.describe_run(runs[0])
    assert runs[1].returncode == 0, h1.describe_run(runs[1])
    # The digest treats a link as its target path, never its content.
    assert hi.entries(repo)["company"]["digest"] == hi.content_digest(
        git, company, commit_id)
    debug = {"PROCESSKIT_LOG_LEVEL": "debug"}
    runs += [
        cli("validate", "-o", "json", cwd=repo, env=debug),
        cli("validate", cwd=repo, env=debug),
        cli("get", "Standard", "-o", "json", cwd=repo, env=debug),
        cli("get", "Standard", "leaked", "--level", "1", "-o", "json",
            cwd=repo, env=debug),
        cli("get", "Standard", "relative", "--level", "1", "-o", "json",
            cwd=repo, env=debug),
        cli("get", "Skill", "-o", "json", cwd=repo, env=debug),
        cli("get", "Skill", "triage-ticket", "--level", "2", "--section",
            "notes.md", "-o", "json", cwd=repo, env=debug),
        cli("get", "context", "--task", "working on leaked", "--level",
            "1", "-o", "json", cwd=repo, env=debug),
        cli("describe", "Standard", "leaked", "-o", "json", cwd=repo,
            env=debug),
    ]
    for run in runs:
        assert MARKER not in run.stdout, run.args
        assert MARKER not in run.stderr, run.args
    # The fetched copy did not follow the links either.
    for path, data in hi.cache(repo).items():
        if isinstance(data, bytes):
            assert MARKER.encode() not in data, path
    with hm.serve(cli, repo) as server:
        for call in (
                server.call("list", kind="Standard"),
                server.call("get", kind="Standard", name="leaked",
                            level=1),
                server.call("get", kind="Skill", name="triage-ticket",
                            level=2, section="notes.md"),
                server.call("get_context", task="working on leaked",
                            level=1)):
            assert MARKER not in json.dumps(call.response)
        assert MARKER not in server.instructions
    # The valid upstream item is still served.
    listed = h2.envelope(runs[4])["data"] or {"items": []}
    assert "code-review" in [e["ref"]["name"] for e in listed["items"]]


# --- PK-SEC-002 / PK-INH-015: provenance on every served item --------------

@pytest.fixture
def mixed(cli, git, tmp_path):
    """Inherited items of several kinds, an override, and local items."""
    company = hi.governing(
        cli, git, tmp_path / "company", hi.std("code-review"),
        hi.std("secure-coding"), hm.ticket_handling(),
        h2.role("triager"), hm.triage_ticket(), hm.issue_tracker())
    repo = downstream(cli, git, tmp_path, company)
    hi.write(repo, hi.std("local-rule"),
             hi.amend("code-review", "company", "1.0.0",
                      add_rules=[hi.rule("LOC-001", "MAY")]))
    git.commit_all(repo, "local content")
    return company, repo


KINDS = [("Standard", "secure-coding"), ("Standard", "code-review"),
         ("ProcessSpecification", "ticket-handling"),
         ("Skill", "triage-ticket"), ("MCPServer", "issue-tracker"),
         ("Role", "triager")]
# Kinds whose disclosure levels content-kinds@v1 defines.
LEVELLED = ("Standard", "ProcessSpecification", "Skill", "MCPServer")


@pytest.mark.req("PK-INH-015", "PK-INH-055", "PK-INH-011", "PK-SEC-002",
                 "PK-PROD-009", "PK-CLI-040", "PK-STORE-062",
                 "PK-CONT-003")
def test_every_served_item_carries_its_provenance(cli, git, mixed):
    company, repo = mixed
    commit_id = hi.head(git, company)
    head = hi.head(git, repo)
    hi.passes(hi.validate(cli, repo))
    for kind, name in KINDS:
        listed = hi.listing(cli, repo, kind)[name]
        described = hi.describe(cli, repo, kind, name)
        prov = described["status"]["provenance"]
        assert listed["status"]["provenance"] == prov, (kind, name)
        if kind in LEVELLED:
            single = hi.item(cli, repo, kind, name)
            assert single["status"]["provenance"] == prov, (kind, name)
        origin = prov["origin"]
        assert (origin["upstream"], origin["source"],
                origin["commit"]) == ("company", str(company),
                                      commit_id), (kind, name)
        assert (company / origin["path"]).is_file(), origin
        assert listed["ref"] == hm.ref(kind, name)
        if name != "code-review":
            # repository-storage@v1 revision: upstream items are never
            # uncommitted; they are attributed through the lock.
            assert listed["status"]["uncommitted"] is False
            source = (company / origin["path"]).read_bytes()
            assert listed["status"]["digest"] == h2.sha(source)
            assert listed["status"]["source"]["path"] == origin["path"]
    local = hi.item(cli, repo, "Standard", "local-rule")
    assert local["status"]["provenance"] == {
        "origin": hi.location(None, None, head,
                              hi.std_path("local-rule")),
        "overrides": [], "restricted": False}
    amended = hi.item(cli, repo, "Standard", "code-review")
    assert [o["declaredAt"] for o in
            amended["status"]["provenance"]["overrides"]] == [
        hi.location(None, None, head, hi.std_path("code-review"))]


@pytest.mark.req("PK-INH-015", "PK-INH-055", "PK-SEC-002", "PK-CLI-040",
                 "PK-CLI-001", "PK-MODEL-022")
def test_mcp_results_equal_the_cli_for_inherited_items(cli, mixed):
    """interfaces.yaml results.provenance applies_to: every served item
    (CLI and MCP); the CLI data equals the tool data (cli@v1
    PK-CLI-040)."""
    _company, repo = mixed

    def run(*args):
        return cli(*args, "-o", "json", cwd=repo)

    with hm.serve(cli, repo) as server:
        for kind, name in KINDS:
            # Without -n the CLI passes the root Container's namespace
            # (cli@v1 PK-CLI-051, mcp_mapping).
            hm.assert_equivalent(
                run("get", kind),
                server.tool("list", kind=kind, namespace="root"), "get")
            if kind in LEVELLED:
                hm.assert_equivalent(
                    run("get", kind, name, "--level", "1"),
                    server.tool("get", kind=kind, name=name, level=1),
                    "get item")
            hm.assert_equivalent(
                run("describe", kind, name),
                server.tool("explain", kind=kind, name=name), "describe")
        context = server.ok("get_context", task="working on code review",
                            level=1)
        hm.assert_equivalent(
            run("get", "context", "--task", "working on code review",
                "--level", "1"), context, "get context")
        assert context.data["items"], "nothing matched"
        for entry in context.data["items"]:
            prov = hi.provenance(entry["status"])
            single = server.ok(
                "get", kind=entry["ref"]["kind"],
                name=entry["ref"]["name"], level=1).data
            assert single["status"]["provenance"] == prov
        review = hm.entry(context.data, "code-review")
        assert review["status"]["provenance"]["origin"]["upstream"] == (
            "company")
        assert [o["effect"] for o in
                review["status"]["provenance"]["overrides"]] == ["amend"]
        assert review["trust"] == "instruction"
        assert [r["id"] for r in review["item"]["spec"]["rules"]] == [
            "GEN-001", "LOC-001"]


@pytest.mark.req("PK-INH-015", "PK-MCP-042", "PK-SEC-002")
def test_briefing_and_resources_serve_inherited_items(cli, mixed):
    """Inherited items are part of the effective item set the stdio
    server indexes and offers as resources."""
    _company, repo = mixed
    with hm.serve(cli, repo) as server:
        assert "secure-coding" in server.instructions
        uris = {r["uri"] for r in server.resources()}
        assert "processkit://root/Standard/secure-coding" in uris
        assert "processkit://root/Standard/local-rule" in uris
