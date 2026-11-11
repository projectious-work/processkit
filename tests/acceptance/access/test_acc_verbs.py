"""access-control@v1 J15 (rule narrowing and operation verbs) and
ontology@v1 J7 (visibility only through labels and access control)."""

from __future__ import annotations

import helpers_access as ha
import helpers_mcp as hm
import helpers_part1 as h1
import helpers_part2 as h2
import pytest

MISSING = "never-existed"
URI = "processkit://{}/Standard/{}"


@pytest.fixture
def narrowed(cli, git, fx, config):
    """J15: ``lister`` (list, by name, under ``company``) and ``getter``
    (get, by selector, under ``engineering``), both bound to A."""
    fx.remove("standards-reader", "engineering-reads-standards")
    fx.add(
        ha.role("lister", ha.rule(["Standard"], ("list",),
                                  names=["eng-std", "fin-std"])),
        ha.grant("alice-lists", ha.user("alice"), "lister", "company"),
        ha.role("getter", ha.rule(["Standard"], ("get",),
                                  selector="sensitivity=confidential")),
        ha.grant("alice-gets", ha.user("alice"), "getter",
                 "engineering"))
    git.commit_all(fx.repo, "lister and getter")
    with ha.serve(cli, fx.repo, config) as found:
        yield found


@pytest.mark.req("PK-ACC-021", "PK-ACC-022", "PK-ACC-040", "PK-ACC-045",
                 "access-control/J15")
def test_list_operations_need_the_list_verb(narrowed, issuer):
    a = ha.alice(narrowed, issuer)
    assert a.listed() == ["eng-std", "fin-std"]
    assert [r["uri"] for r in a.resources()] == [
        URI.format("engineering", "eng-std"),
        URI.format("finance", "fin-std")]


@pytest.mark.req("PK-ACC-021", "PK-ACC-022", "PK-ACC-040", "PK-ACC-045",
                 "PK-ACC-023", "access-control/J15")
def test_get_operations_need_the_get_verb(narrowed, issuer, fx):
    a = ha.alice(narrowed, issuer)
    assert a.has("eng-secret", "engineering")
    ha.not_found_twin(a.get("eng-std", "engineering"),
                      a.get(MISSING, "engineering"), "eng-std", MISSING)
    ha.not_found_twin(a.get("fin-std", "finance"),
                      a.get(MISSING, "finance"), "fin-std", MISSING)
    assert a.context() == ["eng-secret"]
    content = a.read_resource(URI.format("engineering", "eng-secret"))
    assert content["mimeType"] == "application/json"
    got = a.ok("get", kind="Standard", name="eng-secret",
               namespace="engineering", level=1)
    assert content["text"] == hm.jcs(got.data)
    explained = a.ok("explain", kind="Standard", name="eng-secret",
                     namespace="engineering")
    assert explained.data["item"]["metadata"]["name"] == "eng-secret"
    assert a.tool("explain", kind="Standard", name="eng-std",
                  namespace="engineering").codes == [hm.NOT_FOUND]


@pytest.mark.req("PK-ACC-045", "PK-ACC-023", "access-control/J15")
def test_briefing_rules_need_get_and_the_index_needs_list(
        narrowed, issuer, fx, git):
    """operation_declarations: the briefing index lists what the
    principal may list; the always-on rules are those of Standards it
    may get."""
    text = ha.alice(narrowed, issuer).instructions
    assert hm.lines(text) == hm.full_lines(
        hm.head(git, fx.repo), fx.standards("eng-secret"),
        fx.standards("eng-std", "fin-std"))


@pytest.mark.req("PK-ACC-022", "PK-ACC-040", "PK-ACC-045")
def test_rules_name_their_kinds_without_wildcards(cli, git, fx, config,
                                                  issuer):
    """A rule for Standards grants nothing on other kinds, and the
    health resource needs no verb."""
    skill = h2.skill("triage-ticket")
    skill["metadata"]["namespace"] = "engineering"
    skill["metadata"]["labels"] = {"sensitivity": "internal"}
    fx.add(skill,
           ha.role("only-standards", ha.rule(["Standard"])),
           ha.grant("dora-reads", ha.user("dora"), "only-standards",
                    "root"))
    git.commit_all(fx.repo, "a skill")
    with ha.serve(cli, fx.repo, config) as server:
        dora = ha.oidc(server, issuer, "dora")
        assert dora.listed() == ha.ALL_STANDARDS
        assert dora.listed("Skill") == []
        assert not dora.has("triage-ticket", "engineering", "Skill")
        assert dora.health()["state"] == "healthy"
        assert ha.alice(server, issuer).listed("Skill") == [
            "triage-ticket"]
        nobody = ha.oidc(server, issuer, "nobody")
        assert nobody.health()["state"] == "healthy"
        assert nobody.ok("ontology").data is not None


# ----------------------------------------------------- ontology J7 -----

@pytest.fixture
def labelled(cli, git, repo):
    """ontology@v1 J7: Standards a, b, c of J5, two Roles, each granted
    at ``Container/root``."""
    h2.init_repo(cli, git, repo, commit=False)
    world = ha.Fixture(repo)
    world.add(
        ha.std("a", sensitivity="internal"),
        ha.std("b", sensitivity="confidential", area="security"),
        ha.std("c"),
        ha.role("reader-all", ha.rule(["Standard"])),
        ha.role("reader-internal", ha.rule(
            ["Standard"], selector="sensitivity notin (confidential)")),
        ha.grant("all-for-ann", ha.user("ann"), "reader-all", "root"),
        ha.grant("internal-for-ian", ha.user("ian"), "reader-internal",
                 "root"))
    git.commit_all(repo, "ontology J7")
    return world


@pytest.mark.req("PK-MODEL-050", "PK-MODEL-012", "PK-ACC-021",
                 "PK-ACC-027", "ontology/J7")
def test_visibility_follows_labels_and_access_rules_only(
        cli, labelled, config, issuer, home):
    with ha.serve(cli, labelled.repo, config) as server:
        assert ha.oidc(server, issuer, "ann").listed() == ["a", "b", "c"]
        assert ha.oidc(server, issuer, "ian").listed() == ["a", "c"]
        assert ha.oidc(server, issuer, "eve").listed() == []
    trusted = ha.write_config(home, {
        "schema-version": 1, "access": {"impersonators": [ha.login()]}})
    expected = {
        "ann": ("allow", {"binding": "Binding/all-for-ann",
                          "role": "Role/reader-all", "rule": 0}),
        "ian": ("deny", None),
    }
    for user, (decision, granted) in expected.items():
        result = cli("auth", "can-i", "list", "Standard", "b", "--as",
                     user, "-o", "json", "--config", str(trusted),
                     cwd=labelled.repo)
        data = h2.envelope(result, rc=0)["data"]
        h1.assert_schema(data, ha.SLUG, "can-i-result.schema.json")
        assert data["decision"] == decision
        assert data["grantedBy"] == granted
    result = cli("auth", "can-i", "list", "Standard", "a", "--as", "ian",
                 "-o", "json", "--config", str(trusted),
                 cwd=labelled.repo)
    assert h2.envelope(result, rc=0)["data"]["grantedBy"] == {
        "binding": "Binding/internal-for-ian",
        "role": "Role/reader-internal", "rule": 0}
