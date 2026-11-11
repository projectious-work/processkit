"""cli@v1 journeys 12 and 13: type names, namespaces, list options."""

from __future__ import annotations

import helpers_part2 as h
import pytest


def _team_repo(cli, git, repo):
    """Journey 13 state: Standard team-rule in the Container team-a."""
    h.rule_repo(cli, git, repo)
    h.write_item(repo, h.container("team-a"))
    doc = h.standard("team-rule")
    doc["metadata"]["namespace"] = "team-a"
    doc["metadata"]["labels"] = {"area": "team"}
    h.write_item(repo, doc)
    git.commit_all(repo, "team-a")
    return repo


# --- type names (PK-CLI-049, PK-CONT-019) ---------------------------------

@pytest.mark.req("PK-CLI-049", "PK-CONT-019", "PK-CLI-002", "cli/J12")
def test_kind_plural_short_name_in_any_case(cli, git, repo):
    h.rule_repo(cli, git, repo)
    datas = []
    for token in ("Standard", "standards", "STD", "StAnDaRdS"):
        result = cli("get", token, "-o", "json", cwd=repo)
        datas.append(h.envelope(result, command="get", rc=0)["data"])
    assert all(data == datas[0] for data in datas[1:])
    names = [e["ref"]["name"] for e in datas[0]["items"]]
    assert names == ["example-rule"]


@pytest.mark.req("PK-CLI-049", "PK-CONT-019")
@pytest.mark.parametrize("kind,plural,short", h.TYPE_NAMES,
                         ids=[t[0] for t in h.TYPE_NAMES])
def test_every_type_name_of_the_release(cli, git, repo, kind, plural,
                                        short):
    h.rule_repo(cli, git, repo)
    datas = []
    for token in (kind, plural, short, plural.upper()):
        result = cli("get", token, "-o", "json", cwd=repo)
        datas.append(h.envelope(result, command="get", rc=0)["data"])
    assert all(data == datas[0] for data in datas[1:])
    assert all(e["ref"]["kind"] == kind for e in datas[0]["items"])


@pytest.mark.req("PK-CLI-049", "PK-CLI-021", "cli/J12")
def test_single_item_forms_are_equal(cli, git, repo):
    h.rule_repo(cli, git, repo)
    datas = []
    for args in (("standard", "example-rule"), ("std", "example-rule"),
                 ("Standards/example-rule",)):
        result = cli("get", *args, "-o", "json", cwd=repo)
        datas.append(h.envelope(result, command="get item", rc=0)["data"])
    assert datas[0] == datas[1] == datas[2]
    assert datas[0]["metadata"]["name"] == "example-rule"


@pytest.mark.req("PK-CLI-049", "cli/J12")
def test_names_are_case_sensitive(cli, git, repo):
    h.rule_repo(cli, git, repo)
    result = cli("get", "standard", "Example-Rule", "-o", "json",
                 cwd=repo)
    h.expect_error(result, "mcp-context-serving.item-not-found", 2)


@pytest.mark.req("PK-CLI-049", "PK-CONT-019", "cli/J12")
@pytest.mark.parametrize("args", [
    ("get", "widgets"),
    ("get", "widget", "w1"),
    ("create", "widget", "w1"),
    ("describe", "widget", "w1"),
    ("validate", "widgets"),
    ("format", "widgets"),
], ids=lambda a: " ".join(a))
def test_unknown_type_is_a_usage_error(cli, git, repo, args):
    h.rule_repo(cli, git, repo)
    before = h.snapshot(repo)
    result = cli(*args, "-o", "json", cwd=repo)
    env = h.expect_error(result, "content-kinds.unknown-kind", 2)
    if env is not None:
        found = h.diag(env, "content-kinds.unknown-kind")
        assert found["category"] == "usage"
    assert h.snapshot(repo) == before


# --- ontology commands (PK-CLI-049) ---------------------------------------

@pytest.mark.req("PK-CLI-049", "PK-CLI-040", "cli/J12")
def test_explain_accepts_short_name_and_concept_name(cli, git, repo):
    h.rule_repo(cli, git, repo)
    datas = []
    for token in ("std", "Standard", "standards", "STANDARD"):
        result = cli("explain", token, "-o", "json", cwd=repo)
        datas.append(h.envelope(result, command="explain", rc=0)["data"])
    assert all(data == datas[0] for data in datas[1:])
    assert datas[0] is not None


@pytest.mark.req("PK-CLI-049", "cli/J5")
def test_explain_accepts_a_concept_that_is_no_kind(cli, git, repo):
    h.rule_repo(cli, git, repo)
    lower = cli("explain", "policy", "-o", "json", cwd=repo)
    exact = cli("explain", "Policy", "-o", "json", cwd=repo)
    one = h.envelope(lower, command="explain", rc=0)
    two = h.envelope(exact, command="explain", rc=0)
    assert one["data"] == two["data"]


@pytest.mark.req("PK-CLI-049")
def test_explain_unknown_concept(cli, git, repo):
    h.rule_repo(cli, git, repo)
    result = cli("explain", "nosuchconcept", "-o", "json", cwd=repo)
    h.expect_error(result, "ontology.unknown-concept", 2)


@pytest.mark.req("PK-CLI-002", "PK-CLI-040", "PK-PROD-005")
def test_api_resources_lists_the_registry(cli, git, repo):
    h.rule_repo(cli, git, repo)
    result = cli("api-resources", "-o", "json", cwd=repo)
    env = h.envelope(result, command="api-resources", rc=0)
    h.check_schema(env["data"], "ontology",
                   "ontology-registry.schema.json")
    # The concepts are the 90 inventory concepts (ontology@v1 J1); the
    # content kind Standard is a composition over Policy, not a concept.
    names = {c["name"] for c in env["data"]["concepts"]}
    assert "Policy" in names
    text = cli("api-resources", cwd=repo)
    assert text.returncode == 0
    for token in ("Policy", "standards", "std"):
        assert token in text.stdout


# --- describe --------------------------------------------------------------

@pytest.mark.req("PK-CLI-002", "PK-CLI-040", "PK-PROD-005")
def test_describe_reports_status_and_applicability(cli, git, repo):
    h.rule_repo(cli, git, repo)
    result = cli("describe", "standard", "example-rule", "-o", "json",
                 cwd=repo)
    env = h.envelope(result, command="describe", rc=0)
    data = env["data"]
    h.check_schema(data, "mcp-context-serving",
                   "explain-result.schema.json")
    h.check_schema(data["item"]["status"], "ontology",
                   "status.schema.json")
    source = (repo / h.RULE).read_bytes()
    assert data["item"]["status"]["digest"] == h.sha(source)
    assert data["item"]["status"]["source"]["path"] == h.RULE
    assert data["item"]["status"]["validation"]["outcome"] == "valid"
    assert data["applicability"]["alwaysOn"] is False
    assert data["applicability"]["profiles"] == ["*"]
    assert data["applicability"]["labels"] == {
        "area": "replace-with-area"}
    assert data["applicability"]["withinPin"] is None


@pytest.mark.req("PK-CLI-049", "PK-CLI-051")
def test_describe_unknown_item(cli, git, repo):
    h.rule_repo(cli, git, repo)
    result = cli("describe", "standard", "missing", "-o", "json",
                 cwd=repo)
    h.expect_error(result, "mcp-context-serving.item-not-found", 2)


# --- list options ----------------------------------------------------------

@pytest.mark.req("PK-CLI-002", "PK-CLI-040", "PK-OUT-001")
def test_list_data_has_the_list_result_shape(cli, git, repo):
    h.rule_repo(cli, git, repo)
    result = cli("get", "standards", "-o", "json", cwd=repo)
    env = h.envelope(result, command="get", rc=0)
    h.check_schema(env["data"], "mcp-context-serving",
                   "list-result.schema.json")
    entry = env["data"]["items"][0]
    assert entry["ref"] == {"kind": "Standard", "namespace": "root",
                            "name": "example-rule"}
    assert entry["uri"] == "processkit://root/Standard/example-rule"
    assert env["data"]["nextCursor"] is None
    assert env["revision"]["uncommitted"] is False


@pytest.mark.req("PK-CLI-040", "cli/J5")
def test_limit_and_cursor_page_through_the_list(cli, git, repo):
    h.rule_repo(cli, git, repo)
    h.write_item(repo, h.standard("second-rule"))
    git.commit_all(repo, "second")
    first = h.envelope(cli("get", "standards", "--limit", "1", "-o",
                           "json", cwd=repo), command="get", rc=0)
    names = [e["ref"]["name"] for e in first["data"]["items"]]
    assert names == ["example-rule"]
    cursor = first["data"]["nextCursor"]
    assert cursor is not None
    second = h.envelope(cli("get", "standards", "--limit", "1",
                            "--cursor", cursor, "-o", "json", cwd=repo),
                        command="get", rc=0)
    names = [e["ref"]["name"] for e in second["data"]["items"]]
    assert names == ["second-rule"]
    assert second["data"]["nextCursor"] is None


@pytest.mark.req("PK-CLI-049", "PK-CLI-040")
@pytest.mark.parametrize("option", ["-l", "--selector"])
def test_selector_filters_the_list(cli, git, repo, option):
    _team_repo(cli, git, repo)
    result = cli("get", "standards", "-A", option, "area=team", "-o",
                 "name", cwd=repo)
    assert result.returncode == 0
    assert result.stdout == "Standard/team-a/team-rule\n"
    result = cli("get", "standards", "-A", option, "area!=team", "-o",
                 "name", cwd=repo)
    assert result.returncode == 0
    assert result.stdout == "Standard/root/example-rule\n"


# --- namespaces (PK-CLI-051; journey 13) ----------------------------------

@pytest.mark.req("PK-CLI-051", "PK-CLI-050", "PK-CONT-020", "cli/J13")
def test_journey_13_create_in_a_namespace(cli, git, repo):
    h.rule_repo(cli, git, repo)
    # Interim reading E-01: no Container template is published, so the
    # Container of step 1 is arranged with a file write.
    path = h.write_item(repo, h.container("team-a"))
    assert path == repo / "context/ontology/containers/team-a.json"
    second = cli("create", "standard", "team-rule", "-n", "team-a",
                 "--yes", "-o", "json", cwd=repo)
    env = h.envelope(second, command="create", rc=0)
    assert [c["path"] for c in env["changes"]] == [
        "context/standards/team-rule.json"]
    git.commit_all(repo, "team-a")
    data = h.envelope(cli("get", "standard", "team-rule", "-n", "team-a",
                          "-o", "json", cwd=repo), rc=0)["data"]
    assert data["metadata"]["namespace"] == "team-a"
    result = cli("get", "standards", "-A", "-o", "name", cwd=repo)
    assert result.stdout.splitlines() == [
        "Standard/root/example-rule", "Standard/team-a/team-rule"]


@pytest.mark.req("PK-CONT-020")
def test_create_container_has_no_template(cli, git, repo):
    """Interim reading E-01: ontology@v1 publishes no Container
    template."""
    h.rule_repo(cli, git, repo)
    result = cli("create", "container", "team-a", "--yes", "-o", "json",
                 cwd=repo)
    h.expect_error(result, "content-kinds.no-template", 2)
    assert not (repo / "context/ontology/containers/team-a.json").exists()


@pytest.mark.req("PK-CLI-051", "PK-CLI-050", "cli/J13")
def test_default_namespace_is_the_root_container(cli, git, repo):
    _team_repo(cli, git, repo)
    result = cli("get", "standards", "-o", "name", cwd=repo)
    assert result.returncode == 0
    assert result.stdout == "Standard/root/example-rule\n"


@pytest.mark.req("PK-CLI-051", "cli/J13")
@pytest.mark.parametrize("option", ["-n", "--namespace"])
def test_namespace_option_selects_one_namespace(cli, git, repo, option):
    _team_repo(cli, git, repo)
    result = cli("get", "standards", option, "team-a", "-o", "name",
                 cwd=repo)
    assert result.returncode == 0
    assert result.stdout == "Standard/team-a/team-rule\n"


@pytest.mark.req("PK-CLI-051", "PK-CLI-050", "cli/J13")
@pytest.mark.parametrize("option", ["-A", "--all-namespaces"])
def test_all_namespaces(cli, git, repo, option):
    _team_repo(cli, git, repo)
    result = cli("get", "standards", option, "-o", "name", cwd=repo)
    assert result.returncode == 0
    assert result.stdout.splitlines() == [
        "Standard/root/example-rule", "Standard/team-a/team-rule"]
    env = h.envelope(cli("get", "standards", option, "-o", "json",
                         cwd=repo), command="get", rc=0)
    refs = [(e["ref"]["namespace"], e["ref"]["name"])
            for e in env["data"]["items"]]
    assert refs == [("root", "example-rule"), ("team-a", "team-rule")]


@pytest.mark.req("PK-CLI-051", "cli/J13")
def test_single_item_needs_its_namespace(cli, git, repo):
    _team_repo(cli, git, repo)
    result = cli("get", "standard", "team-rule", "-o", "json", cwd=repo)
    h.expect_error(result, "mcp-context-serving.item-not-found", 2)
    result = cli("get", "standard", "team-rule", "-n", "team-a", "-o",
                 "json", cwd=repo)
    env = h.envelope(result, command="get item", rc=0)
    assert env["data"]["metadata"]["namespace"] == "team-a"
    result = cli("describe", "standard", "team-rule", "-n", "team-a",
                 "-o", "json", cwd=repo)
    h.envelope(result, command="describe", rc=0)
    result = cli("validate", "standard", "team-rule", "-n", "team-a",
                 "-o", "json", cwd=repo)
    h.envelope(result, command="validate", rc=0)


@pytest.mark.req("PK-CLI-051", "cli/J13")
def test_all_namespaces_conflicts_with_namespace(cli, git, repo):
    _team_repo(cli, git, repo)
    result = cli("get", "standards", "-A", "-n", "team-a", cwd=repo)
    h.expect_error(result, "cli.conflicting-options", 2)
    assert result.stdout == ""


@pytest.mark.req("PK-CLI-051")
@pytest.mark.parametrize("args", [
    ("get", "standard", "example-rule", "-A"),
    ("describe", "standard", "example-rule", "-A"),
    ("validate", "-A"),
    ("format", "-A", "--dry-run"),
    ("create", "standard", "x-rule", "-A", "--dry-run"),
], ids=lambda a: " ".join(a))
def test_all_namespaces_only_for_get_type(cli, git, repo, args):
    _team_repo(cli, git, repo)
    before = h.snapshot(repo)
    result = cli(*args, cwd=repo)
    h.expect_error(result, "cli.option-not-applicable", 2)
    assert h.snapshot(repo) == before
