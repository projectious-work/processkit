"""cli@v1 journey 2: authoring, validation input, and item selection."""

from __future__ import annotations

import json

import helpers_part2 as h
import pytest


def _bad_draft() -> dict:
    """A draft Standard with a schema violation (level is no enum)."""
    doc = h.standard("draft-rule")
    doc["spec"]["rules"][0]["level"] = "ALWAYS"
    return doc


def _write_bad(repo, doc) -> None:
    doc["spec"]["version"] = "one"
    h.write_item(repo, doc)


# --- journey 2 -------------------------------------------------------------

@pytest.mark.req("PK-PROD-012", "PK-CLI-004", "PK-CLI-014", "cli/J2")
def test_create_then_edit_then_validate(cli, git, repo):
    h.init_repo(cli, git, repo)
    result = cli("create", "standard", "example-rule", "-o", "json",
                 cwd=repo)
    env = h.envelope(result, command="create", rc=0)
    assert [c["path"] for c in env["changes"]] == [h.RULE]
    assert env["plan"]["confirmationRequired"] is False
    path = repo / h.RULE
    doc = json.loads(path.read_text(encoding="utf-8"))
    doc["spec"]["rules"].append(
        {"id": "EX-002", "level": "SHOULD", "text": "Added by hand."})
    path.write_text(json.dumps(doc, indent=1) + "\n", encoding="utf-8")
    whole = cli("validate", "-o", "json", cwd=repo)
    h.envelope(whole, command="validate", rc=0)
    assert "example-rule" in whole.stdout
    one = cli("validate", "standard", "example-rule", "-o", "json",
              cwd=repo)
    h.envelope(one, command="validate", rc=0)


@pytest.mark.req("PK-PROD-012", "PK-CLI-042", "PK-CLI-002", "PK-CLI-003",
                 "PK-OUT-001", "PK-OUT-002", "PK-OUT-007", "PK-CONT-012",
                 "PK-CONT-022", "cli/J2")
def test_invalid_draft_from_stdin_fails_and_writes_nothing(cli, git, repo):
    h.rule_repo(cli, git, repo)
    before = h.snapshot(repo)
    result = cli("validate", "-f", "-", "-o", "json", cwd=repo,
                 stdin=h.canonical(_bad_draft()))
    env = h.envelope(result, command="validate", rc=1)
    assert env["outcome"] == "failed"
    h.check_schema(env["data"], "mcp-context-serving",
                   "validate-result.schema.json")
    assert env["data"] == {"kind": "Standard", "outcome": "invalid"}
    errors = [d for d in env["diagnostics"] if d["severity"] == "error"]
    assert errors
    for found in errors:
        assert found["category"] == "validation"
        assert found["file"] == "-"
        assert found.get("constraint")
        assert found["code"] in result.stderr
        assert found["severity"] in result.stderr
        assert found["message"] in result.stderr
    assert any(d.get("pointer") == "/spec/rules/0/level" for d in errors)
    assert h.snapshot(repo) == before


@pytest.mark.req("PK-CLI-002", "PK-OUT-007", "cli/J2")
def test_text_diagnostics_of_a_draft_are_in_the_envelope(cli, git, repo):
    h.rule_repo(cli, git, repo)
    draft = h.canonical(_bad_draft())
    env = h.envelope(cli("validate", "-f", "-", "-o", "json", cwd=repo,
                         stdin=draft), rc=1)
    text = cli("validate", "-f", "-", cwd=repo, stdin=draft)
    assert text.returncode == 1
    for code in h.codes(env):
        assert code in text.stderr


@pytest.mark.req("PK-PROD-012", "PK-CONT-012", "PK-CLI-042", "cli/J2")
def test_valid_draft_from_stdin(cli, git, repo):
    h.rule_repo(cli, git, repo)
    before = h.snapshot(repo)
    result = cli("validate", "-f", "-", "-o", "json", cwd=repo,
                 stdin=h.canonical(h.standard("draft-rule")))
    env = h.envelope(result, command="validate", rc=0)
    assert env["data"] == {"kind": "Standard", "outcome": "valid"}
    assert h.snapshot(repo) == before


@pytest.mark.req("PK-CLI-042", "cli/J2")
def test_type_names_the_kind_of_a_draft_without_kind(cli, git, repo):
    h.rule_repo(cli, git, repo)
    draft = _bad_draft()
    with_kind = h.envelope(cli("validate", "-f", "-", "-o", "json",
                               cwd=repo, stdin=h.canonical(draft)), rc=1)
    del draft["kind"]
    text = h.canonical(draft)
    typed = h.envelope(cli("validate", "standard", "-f", "-", "-o",
                           "json", cwd=repo, stdin=text), rc=1)
    assert typed["data"] == with_kind["data"]
    assert "/spec/rules/0/level" in [
        d.get("pointer") for d in typed["diagnostics"]]
    untyped = cli("validate", "-f", "-", "-o", "json", cwd=repo,
                  stdin=text)
    assert untyped.returncode == 1
    h.envelope(untyped, command="validate", rc=1)


@pytest.mark.req("PK-CLI-042", "PK-CLI-043", "PK-CLI-054", "cli/J2")
@pytest.mark.parametrize("args", [
    ("validate", "-f", h.RULE, "-f", "-"),
    ("validate", "standard", "example-rule", "-f", h.RULE),
    ("validate", "standard", "example-rule", "-f", "-"),
    ("validate", "standard", "-f", h.RULE),
    ("validate", "-f", "-", "-f", "-"),
    ("format", "standard", "-f", h.RULE),
    ("format", "standard", "example-rule", "-f", h.RULE),
], ids=lambda a: " ".join(a))
def test_conflicting_selection_is_a_usage_error(cli, git, repo, args):
    h.rule_repo(cli, git, repo)
    h.misformat(repo / h.RULE)
    git.commit_all(repo, "mis-format")
    before = h.snapshot(repo)
    result = cli(*args, cwd=repo,
                 stdin=h.canonical(h.standard("draft-rule")))
    h.expect_error(result, "cli.conflicting-options", 2)
    assert h.snapshot(repo) == before


@pytest.mark.req("PK-CLI-054", "cli/J2")
@pytest.mark.parametrize("args", [
    ("format", "-f", "-"),
    ("format", "--filename", "-", "--yes"),
])
def test_stdin_file_only_for_validate_and_apply(cli, git, repo, args):
    h.rule_repo(cli, git, repo)
    before = h.snapshot(repo)
    result = cli(*args, cwd=repo,
                 stdin=h.canonical(h.standard("draft-rule")))
    h.expect_error(result, "cli.option-not-applicable", 2)
    assert h.snapshot(repo) == before


@pytest.mark.req("PK-CLI-043", "PK-CLI-054", "cli/J2")
def test_file_and_directory_arguments(cli, git, repo):
    h.rule_repo(cli, git, repo)
    result = cli("validate", "-f", h.RULE, "-f", "context/standards",
                 "-o", "json", cwd=repo)
    h.envelope(result, command="validate", rc=0)
    assert "example-rule" in result.stdout
    result = cli("validate", "--filename", h.RULE, "-o", "json", cwd=repo)
    h.envelope(result, command="validate", rc=0)


# --- selection (PK-CLI-043) -----------------------------------------------

def _mixed_repo(cli, git, repo):
    """A valid Standard, an invalid Standard, an invalid MCPServer."""
    h.rule_repo(cli, git, repo)
    _write_bad(repo, h.standard("bad-rule"))
    server = h.mcp_server("bad-server")
    del server["spec"]["owner"]
    h.write_item(repo, server)
    git.commit_all(repo, "mixed")
    return repo


@pytest.mark.req("PK-CLI-043", "PK-CONT-010")
def test_whole_repository_validation_reports_every_item(cli, git, repo):
    _mixed_repo(cli, git, repo)
    before = h.snapshot(repo)
    state = h.git_state(git, repo)
    result = cli("validate", "-o", "json", cwd=repo)
    env = h.envelope(result, command="validate", rc=1)
    files = {d.get("file") for d in env["diagnostics"]
             if d["severity"] == "error"}
    assert files == {"context/standards/bad-rule.json",
                     "context/mcp-servers/bad-server.json"}
    assert h.snapshot(repo) == before
    assert h.git_state(git, repo) == state


@pytest.mark.req("PK-CLI-043")
def test_type_limits_validation_to_one_kind(cli, git, repo):
    _mixed_repo(cli, git, repo)
    result = cli("validate", "mcpservers", "-o", "json", cwd=repo)
    env = h.envelope(result, command="validate", rc=1)
    files = {d.get("file") for d in env["diagnostics"]
             if d["severity"] == "error"}
    assert files == {"context/mcp-servers/bad-server.json"}
    result = cli("validate", "skills", "-o", "json", cwd=repo)
    h.envelope(result, command="validate", rc=0)


@pytest.mark.req("PK-CLI-043")
def test_names_limit_validation_to_the_named_items(cli, git, repo):
    _mixed_repo(cli, git, repo)
    result = cli("validate", "standard", "example-rule", "-o", "json",
                 cwd=repo)
    h.envelope(result, command="validate", rc=0)
    result = cli("validate", "standard", "bad-rule", "-o", "json",
                 cwd=repo)
    h.envelope(result, command="validate", rc=1)
    result = cli("validate", "standard", "example-rule", "bad-rule",
                 "-o", "json", cwd=repo)
    h.envelope(result, command="validate", rc=1)


@pytest.mark.req("PK-CLI-043")
def test_file_arguments_limit_validation(cli, git, repo):
    _mixed_repo(cli, git, repo)
    result = cli("validate", "-f", h.RULE, "-o", "json", cwd=repo)
    h.envelope(result, command="validate", rc=0)
    result = cli("validate", "-f", "context/standards", "-o", "json",
                 cwd=repo)
    env = h.envelope(result, command="validate", rc=1)
    files = {d.get("file") for d in env["diagnostics"]
             if d["severity"] == "error"}
    assert files == {"context/standards/bad-rule.json"}


@pytest.mark.req("PK-CLI-043", "PK-CLI-050")
def test_format_selects_items_like_validate(cli, git, repo):
    h.rule_repo(cli, git, repo)
    server = h.write_item(repo, h.mcp_server("issue-tracker"))
    other = h.write_item(repo, h.standard("other-rule"))
    for path in (repo / h.RULE, server, other):
        h.misformat(path)
    git.commit_all(repo, "mis-format")
    before = h.snapshot(repo)

    def names(*args):
        result = cli("format", *args, "--dry-run", "-o", "name", cwd=repo)
        assert result.returncode == 0, result.stderr
        return sorted(result.stdout.splitlines())

    assert names() == [
        "MCPServer/root/issue-tracker", "Standard/root/example-rule",
        "Standard/root/other-rule"]
    assert names("standards") == [
        "Standard/root/example-rule", "Standard/root/other-rule"]
    assert names("standard", "other-rule") == ["Standard/root/other-rule"]
    assert names("-f", h.RULE) == ["Standard/root/example-rule"]
    assert names("-f", "context/mcp-servers") == [
        "MCPServer/root/issue-tracker"]
    assert h.snapshot(repo) == before
