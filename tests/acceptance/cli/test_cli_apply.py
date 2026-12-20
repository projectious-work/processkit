"""cli@v1 journey 14: declarative changes with ``apply``."""

from __future__ import annotations

import json

import helpers_part2 as h
import pytest

NEW = "context/standards/new-rule.json"
OTHER = "context/standards/other-rule.json"


@pytest.fixture
def drafts(tmp_path):
    """Journey 14 drafts, outside the repository."""
    root = tmp_path / "drafts"
    root.mkdir()
    changed = h.standard("example-rule", owner="A new owner")
    bad = h.standard("bad-rule")
    del bad["spec"]["rules"]
    docs = {
        "new-rule": h.standard("new-rule", title="A new rule"),
        "example-rule": changed,
        "other-rule": h.standard("other-rule"),
        "bad-rule": bad,
    }
    paths = {}
    for name, doc in docs.items():
        paths[name] = root / f"{name}.json"
        paths[name].write_text(h.canonical(doc), encoding="utf-8")
    same = tmp_path / "same"
    same.mkdir()
    (same / "new-rule.json").write_bytes(paths["new-rule"].read_bytes())
    paths["same"] = same
    paths["docs"] = docs
    return paths


@pytest.fixture
def ready(cli, git, repo):
    return h.rule_repo(cli, git, repo)


@pytest.mark.req("PK-CLI-053", "PK-CLI-004", "PK-CLI-014", "PK-PROD-012",
                 "PK-CLI-006", "cli/J14")
def test_apply_creates_an_item_at_its_location(cli, git, ready, drafts):
    state = h.git_state(git, ready)
    result = cli("apply", "-f", str(drafts["new-rule"]), "-o", "json",
                 cwd=ready)
    env = h.envelope(result, command="apply", rc=0)
    assert env["plan"]["operation"] == "apply"
    assert env["plan"]["confirmationRequired"] is False
    assert [(c["path"], c["action"]) for c in env["plan"]["changes"]] == [
        (NEW, "create")]
    written = (ready / NEW).read_bytes()
    assert env["changes"] == [{
        "path": NEW, "action": "create", "digest_before": None,
        "digest_after": h.sha(written)}]
    assert json.loads(written) == drafts["docs"]["new-rule"]
    assert h.git_state(git, ready) == state
    got = h.envelope(cli("get", "standard", "new-rule", "-o", "json",
                         cwd=ready), command="get item", rc=0)["data"]
    assert got["metadata"]["name"] == "new-rule"
    assert got["spec"]["title"] == "A new rule"
    rules = drafts["docs"]["new-rule"]["spec"]["rules"]
    assert [(r["id"], r["level"], r["text"])
            for r in got["spec"]["rules"]] == [
        (r["id"], r["level"], r["text"]) for r in rules]
    assert got["status"]["digest"] == h.sha(written)


@pytest.mark.req("PK-CLI-053", "PK-CLI-014", "PK-CLI-034", "cli/J14")
def test_apply_replacing_needs_confirmation(cli, ready, drafts):
    before = h.snapshot(ready)
    result = cli("apply", "-f", str(drafts["example-rule"]), "-o", "json",
                 cwd=ready)
    env = h.expect_error(result, "cli.confirmation-required", 4)
    assert env is not None
    assert env["plan"]["confirmationRequired"] is True
    assert [(c["path"], c["action"]) for c in env["plan"]["changes"]] == [
        (h.RULE, "replace")]
    assert env["changes"] == []
    assert h.snapshot(ready) == before


@pytest.mark.req("PK-CLI-053", "PK-CLI-014", "cli/J14")
def test_apply_yes_replaces_and_second_apply_plans_nothing(cli, git,
                                                           ready, drafts):
    old = (ready / h.RULE).read_bytes()
    result = cli("apply", "-f", str(drafts["example-rule"]), "--yes",
                 "-o", "json", cwd=ready)
    env = h.envelope(result, command="apply", rc=0)
    new = (ready / h.RULE).read_bytes()
    assert env["changes"] == [{
        "path": h.RULE, "action": "replace",
        "digest_before": h.sha(old), "digest_after": h.sha(new)}]
    assert json.loads(new) == drafts["docs"]["example-rule"]
    git.commit_all(ready, "applied")
    cli("apply", "-f", str(drafts["new-rule"]), cwd=ready)
    git.commit_all(ready, "new-rule")
    before = h.snapshot(ready)
    again = cli("apply", "-f", str(drafts["new-rule"]), "-f",
                str(drafts["example-rule"]), "-o", "json", cwd=ready)
    env = h.envelope(again, command="apply", rc=0)
    assert env["plan"]["changes"] == []
    assert env["plan"]["confirmationRequired"] is False
    assert env["changes"] == []
    assert h.snapshot(ready) == before


@pytest.mark.req("PK-CLI-053", "PK-CLI-027", "cli/J14")
def test_one_invalid_document_blocks_every_write(cli, ready, drafts):
    before = h.snapshot(ready)
    result = cli("apply", "-f", str(drafts["other-rule"]), "-f",
                 str(drafts["bad-rule"]), "--yes", "-o", "json",
                 cwd=ready)
    env = h.envelope(result, command="apply", rc=1)
    assert env["outcome"] == "failed"
    assert env["changes"] == []
    errors = [d for d in env["diagnostics"] if d["severity"] == "error"]
    assert any("bad-rule" in json.dumps(d) for d in errors)
    assert h.snapshot(ready) == before
    assert not (ready / OTHER).exists()


@pytest.mark.req("PK-CLI-053", "PK-CLI-052")
@pytest.mark.parametrize("flag", ["--dry-run", "--dry-run=server"])
def test_apply_validates_documents_in_every_mode(cli, ready, drafts,
                                                 flag):
    before = h.snapshot(ready)
    result = cli("apply", "-f", str(drafts["bad-rule"]), flag, "-o",
                 "json", cwd=ready)
    env = h.envelope(result, command="apply", rc=1)
    assert env["changes"] == []
    assert h.snapshot(ready) == before


@pytest.mark.req("PK-CLI-053", "cli/J14")
def test_apply_directory_never_deletes(cli, git, ready, drafts):
    cli("apply", "-f", str(drafts["new-rule"]), cwd=ready)
    git.commit_all(ready, "new-rule")
    before = h.snapshot(ready)
    result = cli("apply", "-f", str(drafts["same"]), "--yes", "-o",
                 "json", cwd=ready)
    env = h.envelope(result, command="apply", rc=0)
    assert env["plan"]["changes"] == []
    assert env["changes"] == []
    assert h.snapshot(ready) == before
    assert (ready / h.RULE).is_file()


@pytest.mark.req("PK-CLI-053", "PK-CLI-054")
def test_apply_reads_every_item_file_below_a_directory(cli, ready,
                                                       drafts, tmp_path):
    both = tmp_path / "both"
    (both / "nested").mkdir(parents=True)
    (both / "new-rule.json").write_bytes(drafts["new-rule"].read_bytes())
    (both / "nested" / "other-rule.json").write_bytes(
        drafts["other-rule"].read_bytes())
    result = cli("apply", "--filename", str(both), "-o", "json",
                 cwd=ready)
    env = h.envelope(result, command="apply", rc=0)
    assert [c["path"] for c in env["changes"]] == [NEW, OTHER]
    assert all(c["action"] == "create" for c in env["changes"])


@pytest.mark.req("PK-CLI-053", "PK-CLI-050", "PK-CLI-054", "cli/J14")
def test_apply_from_stdin_with_name_output(cli, ready, drafts):
    result = cli("apply", "-f", "-", "--yes", "-o", "name", cwd=ready,
                 stdin=drafts["other-rule"].read_text(encoding="utf-8"))
    assert result.returncode == 0, result.stderr
    assert result.stdout == "Standard/root/other-rule\n"
    assert json.loads((ready / OTHER).read_text(encoding="utf-8")) == (
        drafts["docs"]["other-rule"])


@pytest.mark.req("PK-CLI-050", "PK-CLI-052")
def test_name_output_of_a_dry_run_lists_what_would_be_written(
        cli, ready, drafts):
    before = h.snapshot(ready)
    result = cli("apply", "-f", str(drafts["new-rule"]), "-f",
                 str(drafts["other-rule"]), "--dry-run", "-o", "name",
                 cwd=ready)
    assert result.returncode == 0, result.stderr
    assert sorted(result.stdout.splitlines()) == [
        "Standard/root/new-rule", "Standard/root/other-rule"]
    result = cli("create", "standard", "third-rule", "--dry-run", "-o",
                 "name", cwd=ready)
    assert result.returncode == 0, result.stderr
    assert result.stdout == "Standard/root/third-rule\n"
    assert h.snapshot(ready) == before


@pytest.mark.req("PK-CLI-054", "cli/J14")
def test_apply_stdin_at_most_once(cli, ready, drafts):
    before = h.snapshot(ready)
    result = cli("apply", "-f", "-", "-f", "-", "--yes", cwd=ready,
                 stdin=drafts["other-rule"].read_text(encoding="utf-8"))
    h.expect_error(result, "cli.conflicting-options", 2)
    assert result.stdout == ""
    assert h.snapshot(ready) == before


@pytest.mark.req("PK-CLI-053")
def test_apply_without_filename_is_a_usage_error(cli, ready):
    before = h.snapshot(ready)
    result = cli("apply", "--yes", cwd=ready)
    assert result.returncode == 2
    assert h.snapshot(ready) == before


@pytest.mark.req("PK-CLI-053", "PK-CLI-051")
def test_apply_takes_the_namespace_from_the_document(cli, git, ready,
                                                     tmp_path):
    h.write_item(ready, h.container("team-a"))
    git.commit_all(ready, "team-a")
    doc = h.standard("team-rule")
    doc["metadata"]["namespace"] = "team-a"
    draft = tmp_path / "team-rule.json"
    draft.write_text(h.canonical(doc), encoding="utf-8")
    result = cli("apply", "-f", str(draft), "-o", "name", cwd=ready)
    assert result.returncode == 0, result.stderr
    assert result.stdout == "Standard/team-a/team-rule\n"
    assert (ready / "context/standards/team-rule.json").is_file()


@pytest.mark.req("PK-CLI-036", "PK-CLI-053")
def test_apply_refuses_an_uncommitted_target(cli, ready, drafts):
    h.misformat(ready / h.RULE)
    before = h.snapshot(ready)
    result = cli("apply", "-f", str(drafts["example-rule"]), "--yes",
                 "-o", "json", cwd=ready)
    env = h.expect_error(result, "storage.target-not-committed", 4)
    assert env is not None and env["changes"] == []
    assert h.snapshot(ready) == before
