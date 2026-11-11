"""repository-storage@v1 journeys 7, 9, 12: write plans, confirmation,
committed targets, the Git boundary, and revision attribution."""

from __future__ import annotations

import pytest

import helpers_part1 as h

RULE = "context/standards/example-rule.json"
A = "context/standards/a.json"


@pytest.fixture
def j1(cli, git, repo):
    return h.journey1(cli, git, repo)


@pytest.fixture
def unformatted(cli, git, j1):
    """Journey 7 precondition: one committed item that is not in
    deterministic serialization."""
    (j1 / RULE).write_text(h.messy(h.standard("example-rule")), "utf-8")
    git.commit_all(j1, "hand edit")
    return j1


def fmt(cli, repo, *args):
    return cli("format", *args, "-o", "json", cwd=repo)


# ---------------------------------------------------------- journey 7 --

@pytest.mark.req("PK-STORE-021", "PK-STORE-057",
                 "repository-storage/J7")
@pytest.mark.parametrize("flag", ["--dry-run", "--dry-run=client"])
def test_dry_run_states_the_plan_and_writes_nothing(
    cli, git, unformatted, flag
):
    before = h.repo_files(unformatted)
    doc = h.assert_ok(fmt(cli, unformatted, flag))
    changes = doc["plan"]["changes"]
    assert [(c["path"], c["action"]) for c in changes] == \
        [(RULE, "replace")]
    h.assert_schema(changes[0], "repository-storage",
                    "file-change.schema.json")
    assert changes[0]["digest_before"] == h.sha256(before[RULE])
    assert changes[0]["digest_after"] == h.sha256(
        h.dump(h.standard("example-rule")).encode("utf-8"))
    assert doc["changes"] == []
    assert h.repo_files(unformatted) == before
    assert h.porcelain(git, unformatted) == []
    assert h.temp_files(unformatted) == []


@pytest.mark.req("PK-STORE-022", "repository-storage/J7")
def test_overwrite_without_confirmation_is_refused(
    cli, git, unformatted
):
    before = h.repo_files(unformatted)
    result = fmt(cli, unformatted)
    h.assert_diag(result, "cli.confirmation-required",
                  exit_code=h.EXIT_REFUSED, category="refused")
    doc = h.envelope(result)
    assert doc["outcome"] == "refused"
    assert doc["changes"] == []
    assert [c["path"] for c in doc["plan"]["changes"]] == [RULE]
    assert h.repo_files(unformatted) == before
    assert h.porcelain(git, unformatted) == []

    # the same without -o json (text mode) and with --no-input
    result = cli("format", "--no-input", cwd=unformatted)
    assert result.returncode == h.EXIT_REFUSED, h.describe_run(result)
    assert h.repo_files(unformatted) == before


@pytest.mark.req("PK-STORE-021", "PK-STORE-022", "PK-STORE-057",
                 "repository-storage/J7")
def test_confirmed_format_reports_exactly_the_changed_files(
    cli, git, unformatted
):
    doc = h.assert_ok(fmt(cli, unformatted, "--yes"))
    assert doc["plan"]["confirmationRequired"] is True
    assert doc["changes"] == doc["plan"]["changes"]
    assert [c["path"] for c in doc["changes"]] == [RULE]
    assert doc["changes"][0]["digest_after"] == \
        h.file_digest(unformatted / RULE)
    assert h.porcelain(git, unformatted) == [RULE]
    assert h.temp_files(unformatted) == []


@pytest.mark.req("PK-STORE-022", "PK-STORE-021",
                 "repository-storage/J7")
def test_init_again_is_refused_and_changes_nothing(cli, git, j1):
    """Journey 7 step 4: a second `init` without `--yes`."""
    before = h.repo_files(j1)
    result = cli("init", "--governing", "-o", "json", cwd=j1)
    assert result.returncode == h.EXIT_REFUSED, h.describe_run(result)
    doc = h.envelope(result)
    assert doc["outcome"] == "refused"
    assert doc.get("changes", []) == []
    assert h.repo_files(j1) == before
    assert h.porcelain(git, j1) == []


@pytest.mark.req("PK-STORE-022")
def test_creating_a_new_file_needs_no_confirmation(cli, git, j1):
    doc = h.assert_ok(cli("create", "Standard", "new-rule", "-o", "json",
                          cwd=j1))
    path = "context/standards/new-rule.json"
    assert doc["plan"]["confirmationRequired"] is False
    expected = [{"path": path, "action": "create",
                 "digest_before": None,
                 "digest_after": h.file_digest(j1 / path)}]
    assert doc["plan"]["changes"] == expected
    assert doc["changes"] == expected
    assert h.porcelain(git, j1) == [path]


@pytest.mark.req("PK-STORE-021", "PK-STORE-057")
def test_multi_file_plan_is_sorted_by_path(cli, git, j1):
    doc = h.assert_ok(cli("create", "Skill", "second-skill", "-o",
                          "json", cwd=j1))
    paths = [c["path"] for c in doc["plan"]["changes"]]
    assert paths == [
        "context/skills/second-skill/SKILL.md",
        "context/skills/second-skill/skill.json",
    ]
    assert paths == sorted(paths)
    assert doc["changes"] == doc["plan"]["changes"]
    for entry in doc["changes"]:
        h.assert_schema(entry, "repository-storage",
                        "file-change.schema.json")
        assert entry["action"] == "create"
        assert entry["digest_after"] == h.file_digest(
            j1 / entry["path"])
    assert h.porcelain(git, j1) == paths


# --------------------------------------------------------- journey 12 --

@pytest.fixture
def j12(cli, git, j1):
    """Journey 12 preconditions."""
    h.write_text(j1 / A, h.messy(h.standard("a")))
    h.write_text(j1 / "notes.txt", "committed notes\n")
    git.commit_all(j1, "standard a and notes")
    h.write_text(j1 / "notes.txt", "uncommitted notes\n")
    h.write_text(j1 / "scratch.txt", "untracked\n")
    return j1


def edit_a(repo) -> bytes:
    item = h.standard("a", summary="Edited by hand.")
    data = h.messy(item).encode("utf-8")
    (repo / A).write_bytes(data)
    return data


@pytest.mark.req("PK-STORE-056", "PK-STORE-021",
                 "repository-storage/J12")
def test_uncommitted_files_that_are_not_targets_do_not_matter(
    cli, git, j12
):
    doc = h.assert_ok(fmt(cli, j12, "--yes"))
    assert [c["path"] for c in doc["changes"]] == [A]
    assert (j12 / A).read_text("utf-8") == h.dump(h.standard("a"))
    assert (j12 / "notes.txt").read_text() == "uncommitted notes\n"
    assert (j12 / "scratch.txt").read_text() == "untracked\n"
    assert h.porcelain(git, j12) == [A, "notes.txt", "scratch.txt"]


@pytest.mark.req("PK-STORE-056", "PK-STORE-021",
                 "repository-storage/J12")
@pytest.mark.parametrize("staged", [False, True])
def test_target_with_an_uncommitted_change_is_refused(
    cli, git, j12, staged
):
    edit_a(j12)
    if staged:
        git("add", A, cwd=j12)
    before = h.repo_files(j12)
    index = git("ls-files", "--stage", cwd=j12)

    result = fmt(cli, j12, "--yes")
    h.assert_diag(result, "storage.target-not-committed",
                  exit_code=h.EXIT_REFUSED, file=A, category="refused")
    doc = h.envelope(result)
    assert doc["outcome"] == "refused"
    assert doc["changes"] == []
    assert h.repo_files(j12) == before
    assert git("ls-files", "--stage", cwd=j12) == index


@pytest.mark.req("PK-STORE-056", "repository-storage/J12")
def test_dry_run_reports_an_uncommitted_target_as_a_warning(cli, j12):
    edit_a(j12)
    before = h.repo_files(j12)
    result = fmt(cli, j12, "--dry-run")
    h.assert_diag(result, "storage.target-not-committed",
                  exit_code=h.EXIT_OK, file=A, severity="warning")
    doc = h.envelope(result)
    assert doc["changes"] == []
    assert [c["path"] for c in doc["plan"]["changes"]] == [A]
    assert h.repo_files(j12) == before


@pytest.mark.req("PK-STORE-056", "repository-storage/J12")
def test_untracked_and_ignored_targets_are_refused(cli, git, j12):
    git("checkout", "-q", "--", "notes.txt", cwd=j12)
    (j12 / "scratch.txt").unlink()
    ignore = j12 / ".gitignore"
    ignore.write_text(
        ignore.read_text("utf-8") + "context/standards/c.json\n",
        "utf-8")
    h.assert_ok(fmt(cli, j12, "--yes"))
    git.commit_all(j12, "formatted, c ignored")

    b = "context/standards/b.json"
    c = "context/standards/c.json"
    h.write_text(j12 / b, h.messy(h.standard("b")))
    h.write_text(j12 / c, h.messy(h.standard("c")))
    before = h.repo_files(j12)

    result = fmt(cli, j12, "--yes")
    for path in (b, c):
        h.assert_diag(result, "storage.target-not-committed",
                      exit_code=h.EXIT_REFUSED, file=path,
                      category="refused")
    assert h.envelope(result)["changes"] == []
    assert h.repo_files(j12) == before


@pytest.mark.req("PK-STORE-056", "repository-storage/J12")
def test_no_option_bypasses_the_check_and_no_backup_is_made(
    cli, git, j12
):
    edit_a(j12)
    before = h.snapshot(j12, skip=(".git",))
    for extra in (("--yes", "--no-input"), ("--yes", "--force"),
                  ("--force",)):
        result = cli("format", *extra, "-o", "json", cwd=j12)
        assert result.returncode in (h.EXIT_REFUSED, h.EXIT_USAGE), \
            h.describe_run(result)
        cache_free = {k: v for k, v in h.snapshot(
            j12, skip=(".git",)).items()
            if not k.startswith(".processkit/")}
        assert cache_free == {k: v for k, v in before.items()
                              if not k.startswith(".processkit/")}
    assert git("stash", "list", cwd=j12) == ""


# ---------------------------------------------------------- journey 9 --

@pytest.mark.req("PK-STORE-040", "PK-PROD-001",
                 "repository-storage/J9")
def test_no_command_changes_git_state(cli, git, unformatted, tmp_path):
    repo = unformatted
    draft = h.write_json(tmp_path / "drafts" / "applied.json",
                         h.standard("applied"))
    state = h.git_state(git, repo)
    commands = [
        ("init", "--governing"),                  # refused
        ("create", "Standard", "created"),
        ("apply", "-f", str(draft)),
        ("format", "--dry-run"),
        ("format", "--yes"),
        ("validate",),
        ("get", "Standard"),
        ("get", "Standard", "example-rule"),
        ("describe", "Standard", "example-rule"),
        ("api-resources",),
        ("explain", "Container"),
        ("config", "view"),
        ("version",),
    ]
    for command in commands:
        result = cli(*command, "-o", "json", cwd=repo)
        assert result.returncode in (h.EXIT_OK, h.EXIT_REFUSED), \
            h.describe_run(result)
        assert h.git_state(git, repo) == state, command
    # only working-tree files changed, as reported
    assert h.porcelain(git, repo) == [
        "context/standards/applied.json",
        "context/standards/created.json",
        RULE,
    ]


@pytest.mark.req("PK-STORE-041", "PK-STORE-062",
                 "repository-storage/J9")
@pytest.mark.parametrize(
    "command",
    [
        ("validate",),
        ("get", "Standard"),
        ("get", "Standard", "example-rule"),
        ("describe", "Standard", "example-rule"),
        ("api-resources",),
        ("config", "view"),
    ],
)
def test_results_are_attributed_to_the_head_commit(
    cli, git, j1, command
):
    head = git("rev-parse", "HEAD", cwd=j1).strip()
    doc = h.assert_ok(cli(*command, "-o", "json", cwd=j1))
    h.assert_schema(doc["revision"], "repository-storage",
                    "revision.schema.json")
    assert doc["revision"] == {"commit": head, "uncommitted": False}


@pytest.mark.req("PK-STORE-041", "PK-STORE-062",
                 "repository-storage/J9")
@pytest.mark.parametrize("change", ["unstaged", "staged"])
def test_edited_item_is_marked_uncommitted(cli, git, j1, change):
    h.write_item(j1, h.standard("steady"))
    git.commit_all(j1, "second standard")
    head = git("rev-parse", "HEAD", cwd=j1).strip()
    h.write_item(j1, h.standard("example-rule", summary="Edited."))
    if change == "staged":
        git("add", RULE, cwd=j1)

    single = h.assert_ok(cli("get", "Standard", "example-rule", "-o",
                             "json", cwd=j1))
    assert single["data"]["status"]["uncommitted"] is True
    assert single["revision"] == {"commit": head, "uncommitted": True}

    listed = h.assert_ok(cli("get", "Standard", "-o", "json", cwd=j1))
    flags = {e["ref"]["name"]: e["status"]["uncommitted"]
             for e in listed["data"]["items"]}
    assert flags == {"example-rule": True, "steady": False}
    assert listed["revision"] == {"commit": head, "uncommitted": True}

    other = h.assert_ok(cli("get", "Standard", "steady", "-o", "json",
                            cwd=j1))
    assert other["data"]["status"]["uncommitted"] is False


@pytest.mark.req("PK-STORE-062")
def test_untracked_item_is_marked_uncommitted(cli, j1):
    h.write_item(j1, h.standard("fresh"))
    listed = h.assert_ok(cli("get", "Standard", "-o", "json", cwd=j1))
    flags = {e["ref"]["name"]: e["status"]["uncommitted"]
             for e in listed["data"]["items"]}
    assert flags == {"example-rule": False, "fresh": True}
    assert listed["revision"]["uncommitted"] is True


@pytest.mark.req("PK-STORE-062")
def test_any_changed_skill_file_marks_the_skill_uncommitted(cli, j1):
    h.write_text(j1 / "context/skills/example-skill/extra.md",
                 "# Extra\n")
    data = h.assert_ok(cli("get", "Skill", "example-skill", "-o",
                           "json", cwd=j1))["data"]
    assert data["status"]["uncommitted"] is True


@pytest.mark.req("PK-STORE-062")
def test_changed_configuration_marks_the_result_uncommitted(cli, j1):
    h.append_toml(j1, "# a comment\n")
    listed = h.assert_ok(cli("get", "Standard", "-o", "json", cwd=j1))
    assert [e["status"]["uncommitted"]
            for e in listed["data"]["items"]] == [False]
    assert listed["revision"]["uncommitted"] is True


@pytest.mark.req("PK-STORE-041", "PK-STORE-062", "PK-STORE-056",
                 "repository-storage/J9")
def test_repository_without_a_commit(cli, git, tmp_path):
    fresh = tmp_path / "fresh"
    fresh.mkdir()
    git("init", "-q", "-b", "main", cwd=fresh)
    h.init_repo(cli, fresh)
    h.assert_ok(cli("create", "Standard", "first", "-o", "json",
                    cwd=fresh))
    listed = h.assert_ok(cli("get", "Standard", "-o", "json", cwd=fresh))
    h.assert_schema(listed["revision"], "repository-storage",
                    "revision.schema.json")
    assert listed["revision"] == {"commit": None, "uncommitted": True}
    entries = listed["data"]["items"]
    assert [e["ref"]["name"] for e in entries] == ["first"]
    assert entries[0]["status"]["uncommitted"] is True
    # processkit made no commit
    assert git("for-each-ref", cwd=fresh) == ""
