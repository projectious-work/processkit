"""repository-storage@v1 journey 6: path containment."""

from __future__ import annotations

import os
import unicodedata

import pytest

import helpers_part1 as h

RULE = "context/standards/example-rule.json"
MARKER = "PK-OUTSIDE-MARKER-7f3a91c2"
TRAVERSAL_CODES = {"storage.path-traversal", "content-kinds.invalid-name"}


@pytest.fixture
def j1(cli, git, repo):
    return h.journey1(cli, git, repo)


@pytest.fixture
def outside(tmp_path):
    """A directory outside the repository with a marked Standard."""
    directory = tmp_path / "outside"
    directory.mkdir()
    item = h.standard("link", summary=f"Outside content {MARKER}.")
    h.write_json(directory / "secret.json", item)
    return directory


def validate(cli, repo, *args):
    return cli("validate", *args, "-o", "json", cwd=repo)


def no_marker(result) -> None:
    assert MARKER not in result.stdout
    assert MARKER not in result.stderr


@pytest.mark.req("PK-STORE-013", "PK-STORE-055",
                 "repository-storage/J6", "security/J1")
@pytest.mark.parametrize(
    "name",
    ["../../escape", "../escape", "sub/../../../escape", "/abs/escape",
     "..", "nested/name"],
)
def test_create_rejects_a_name_that_leaves_its_location(
    cli, j1, tmp_path, name
):
    before = h.repo_files(j1)
    siblings = sorted(os.listdir(tmp_path))
    result = cli("create", "Standard", name, "-o", "json", cwd=j1)
    assert result.returncode == h.EXIT_USAGE, h.describe_run(result)
    # repository-storage@v1 J6 names storage.path-traversal;
    # content-kinds@v1 names content-kinds.invalid-name for a NAME
    # outside the name syntax. Both are usage errors.
    found = [d for d in h.diagnostics(result)
             if d["code"] in TRAVERSAL_CODES]
    assert found, h.describe_run(result)
    assert all(d["category"] == "usage" for d in found)
    assert h.envelope(result).get("changes", []) == []
    assert h.repo_files(j1) == before
    assert sorted(os.listdir(tmp_path)) == siblings
    assert not list(tmp_path.parent.glob("escape*"))


@pytest.mark.req("PK-STORE-013", "PK-STORE-055",
                 "repository-storage/J6", "security/J2")
def test_symlink_to_a_file_outside_the_repository(cli, j1, outside):
    link = j1 / "context" / "standards" / "link.json"
    link.symlink_to(outside / "secret.json")
    result = validate(cli, j1)
    h.assert_diag(result, "storage.symlink-escape",
                  file="context/standards/link.json",
                  category="validation")
    no_marker(result)

    listed = cli("get", "Standard", "-o", "json", cwd=j1)
    assert "link" not in h.served_names(listed)
    assert "example-rule" in h.served_names(listed)
    no_marker(listed)
    single = cli("get", "Standard", "link", "-o", "json", cwd=j1)
    assert single.returncode != 0
    no_marker(single)


@pytest.mark.req("PK-STORE-013", "PK-STORE-055",
                 "repository-storage/J6")
def test_symlink_to_a_file_outside_the_content_directory(cli, j1):
    """The root of item paths is the content directory."""
    h.write_json(j1 / "fixtures" / "link.json",
                 h.standard("link", summary=f"Fixture {MARKER}."))
    link = j1 / "context" / "standards" / "link.json"
    link.symlink_to(j1 / "fixtures" / "link.json")
    result = validate(cli, j1)
    h.assert_diag(result, "storage.symlink-escape",
                  file="context/standards/link.json")
    no_marker(result)


@pytest.mark.req("PK-STORE-013", "PK-STORE-055",
                 "repository-storage/J6")
@pytest.mark.parametrize("relative", [True, False])
def test_symlink_to_a_regular_file_inside_the_root_is_allowed(
    cli, j1, relative
):
    link = j1 / "context" / "standards" / "link.json"
    link.symlink_to("example-rule.json" if relative else j1 / RULE)
    result = validate(cli, j1)
    for code in ("storage.symlink-escape", "storage.path-traversal",
                 "storage.special-file", "storage.case-collision"):
        h.assert_no_diag(result, code)
    # its name check: the stem `link` is not `example-rule`
    h.assert_diag(result, "storage.location-mismatch",
                  file="context/standards/link.json")


@pytest.mark.req("PK-STORE-013", "PK-STORE-055",
                 "repository-storage/J6")
def test_named_pipe_in_a_location_is_a_special_file(cli, j1):
    if not hasattr(os, "mkfifo"):
        pytest.skip("platform has no named pipes")
    pipe = j1 / "context" / "standards" / "pipe.json"
    os.mkfifo(pipe)
    result = cli("validate", "-o", "json", cwd=j1, timeout=30)
    h.assert_diag(result, "storage.special-file",
                  file="context/standards/pipe.json",
                  category="validation")
    names = h.served_names(cli("get", "Standard", "-o", "json", cwd=j1,
                               timeout=30))
    assert "example-rule" in names
    assert "pipe" not in names


def create_both(directory, first: str, second: str) -> bool:
    """Create two files; False when the filesystem folds the names."""
    (directory / first).write_text(h.dump(h.standard("case")), "utf-8")
    (directory / second).write_text(h.dump(h.standard("case")), "utf-8")
    return {first, second} <= set(os.listdir(directory))


@pytest.mark.req("PK-STORE-013", "PK-STORE-055",
                 "repository-storage/J6")
def test_case_collision_is_reported_for_both_paths(cli, j1):
    standards = j1 / "context" / "standards"
    if not create_both(standards, "Case.json", "case.json"):
        pytest.skip("case-insensitive filesystem")
    result = validate(cli, j1)
    for name in ("Case.json", "case.json"):
        h.assert_diag(result, "storage.case-collision",
                      file=f"context/standards/{name}",
                      category="validation")
    h.assert_no_diag(result, "storage.case-collision", file=RULE)


@pytest.mark.req("PK-STORE-055")
def test_collision_after_unicode_normalization(cli, j1):
    """Equal after NFC and full case folding: `é` composed and
    decomposed, and `ß` against `SS`."""
    standards = j1 / "context" / "standards"
    composed = unicodedata.normalize("NFC", "café.json")
    decomposed = unicodedata.normalize("NFD", "café.json")
    assert composed != decomposed
    if not create_both(standards, composed, decomposed):
        pytest.skip("filesystem normalizes Unicode names")
    result = validate(cli, j1)
    found = {d.get("file")
             for d in h.diagnostics(result, "storage.case-collision")}
    assert found == {f"context/standards/{composed}",
                     f"context/standards/{decomposed}"}


@pytest.mark.req("PK-STORE-055")
def test_collision_after_full_case_folding(cli, j1):
    standards = j1 / "context" / "standards"
    if not create_both(standards, "straße.json", "STRASSE.json"):
        pytest.skip("filesystem folds these names")
    result = validate(cli, j1)
    found = {d.get("file")
             for d in h.diagnostics(result, "storage.case-collision")}
    assert found == {"context/standards/straße.json",
                     "context/standards/STRASSE.json"}


@pytest.mark.req("PK-STORE-013", "PK-STORE-055", "PK-STORE-022",
                 "repository-storage/J6")
def test_format_never_writes_through_a_symbolic_link(cli, git, j1):
    target = j1 / "fixtures" / "rule.json"
    unformatted = h.messy(h.standard("example-rule"))
    h.write_text(target, unformatted)
    link = j1 / RULE
    link.unlink()
    link.symlink_to(target)
    git.commit_all(j1, "rule as a link")

    result = cli("format", "--yes", "-o", "json", cwd=j1)
    assert result.returncode != 0, h.describe_run(result)
    assert [d for d in h.diagnostics(result, "storage.symlink-escape")
            if d.get("file") == RULE], h.describe_run(result)
    assert link.is_symlink()
    assert link.readlink() == target
    assert target.read_text("utf-8") == unformatted
    assert h.envelope(result).get("changes", []) == []


@pytest.mark.req("PK-STORE-013", "PK-STORE-055", "PK-STORE-047",
                 "security/J1")
@pytest.mark.parametrize("form", ["relative", "absolute"])
def test_path_argument_outside_the_repository_is_not_read(
    cli, j1, outside, form
):
    path = outside / "secret.json"
    argument = (os.path.relpath(path, j1) if form == "relative"
                else str(path))
    for command in ("validate", "format"):
        result = cli(command, "-f", argument, "-o", "json", cwd=j1)
        assert result.returncode == h.EXIT_USAGE, h.describe_run(result)
        no_marker(result)
    assert path.read_text("utf-8") == h.dump(
        h.standard("link", summary=f"Outside content {MARKER}."))


@pytest.mark.req("PK-STORE-013", "PK-STORE-055")
def test_symlinked_directory_that_leaves_the_root_is_not_read(
    cli, j1, outside
):
    (j1 / "context" / "standards" / "vendor").symlink_to(
        outside, target_is_directory=True)
    result = validate(cli, j1)
    no_marker(result)
    listed = cli("get", "Standard", "-o", "json", cwd=j1)
    no_marker(listed)
    assert "link" not in h.served_names(listed)
