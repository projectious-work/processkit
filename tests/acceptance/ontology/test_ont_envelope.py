"""ontology@v1 J3: the common envelope, labels, status, extension maps."""

from __future__ import annotations

import json

import pytest

import helpers_part1 as h

RESERVED = "processkit.projectious.work/x"
GB = "context/standards/git-branching.json"


@pytest.fixture
def gov(cli, git, repo):
    """Governing repository with one valid Standard `git-branching`."""
    h.governing(cli, git, repo)
    h.write_item(repo, h.standard("git-branching"))
    git.commit_all(repo, "add git-branching")
    return repo


def validate(cli, repo):
    return cli("validate", "-o", "json", cwd=repo)


def rewrite(repo, change) -> None:
    """Apply ``change`` to the git-branching item and write it back."""
    item = h.standard("git-branching")
    change(item)
    h.write_json(repo / GB, item)


@pytest.mark.req("PK-MODEL-010", "ontology/J3")
def test_fixture_repository_validates(cli, gov):
    h.assert_ok(validate(cli, gov))


@pytest.mark.req("PK-MODEL-010", "PK-MODEL-061", "ontology/J3")
@pytest.mark.parametrize(
    ("remove", "pointer"),
    [
        (("spec",), "/spec"),
        (("metadata", "name"), "/metadata/name"),
        (("apiVersion",), "/apiVersion"),
        (("kind",), "/kind"),
    ],
)
def test_missing_envelope_field(cli, gov, remove, pointer):
    def change(item):
        target = item
        for key in remove[:-1]:
            target = target[key]
        del target[remove[-1]]

    rewrite(gov, change)
    result = validate(cli, gov)
    h.assert_diag(result, "ontology.missing-field", file=GB,
                  pointer=pointer, category="validation")
    assert h.envelope(result)["outcome"] == "failed"


@pytest.mark.req("PK-MODEL-010", "PK-MODEL-061", "ontology/J3")
def test_duplicate_name_in_one_namespace_fails(cli, gov):
    second = h.write_json(
        gov / "context" / "standards" / "copies" / "git-branching.json",
        h.standard("git-branching"),
    )
    result = validate(cli, gov)
    diag = h.assert_diag(result, "ontology.duplicate-name")
    assert diag.get("file") in (GB, h.rel(gov, second))


@pytest.mark.req("PK-MODEL-010", "PK-MODEL-011", "ontology/J3")
def test_same_name_in_another_container_is_valid(cli, gov):
    h.write_item(gov, h.container("engineering"))
    h.write_json(
        gov / "context" / "standards" / "copies" / "git-branching.json",
        h.standard("git-branching", namespace="engineering"),
    )
    result = validate(cli, gov)
    h.assert_ok(result)
    h.assert_no_diag(result, "ontology.duplicate-name")


@pytest.mark.req("PK-MODEL-010", "PK-MODEL-021", "ontology/J3")
def test_name_is_stable_across_file_moves(cli, gov):
    """J3 step 3: move the file within the standards location."""
    moved = gov / "context" / "standards" / "delivery" / \
        "git-branching.json"
    moved.parent.mkdir(parents=True)
    (gov / GB).rename(moved)
    h.assert_ok(validate(cli, gov))
    result = cli("get", "Standard", "git-branching", "-o", "json",
                 cwd=gov)
    data = h.assert_ok(result)["data"]
    assert data["kind"] == "Standard"
    assert data["metadata"]["name"] == "git-branching"
    assert data["status"]["source"]["path"] == h.rel(gov, moved)


@pytest.mark.req("PK-MODEL-012", "PK-MODEL-061", "ontology/J3")
def test_64_labels_are_valid_and_65_fail(cli, gov):
    def labels(count):
        return {f"key-{i:02d}": "v" for i in range(count)}

    rewrite(gov, lambda item: item["metadata"].update(labels=labels(64)))
    h.assert_ok(validate(cli, gov))
    rewrite(gov, lambda item: item["metadata"].update(labels=labels(65)))
    h.assert_diag(validate(cli, gov), "ontology.label-count", file=GB)


@pytest.mark.req("PK-MODEL-012", "PK-MODEL-061", "ontology/J3")
@pytest.mark.parametrize(
    "key",
    [
        "-leading-dash",
        "trailing-dash-",
        "has space",
        "Example.COM/name",          # prefix must be lowercase DNS
        "example.com/",              # empty name part
        "a" * 64,                    # name part longer than 63
        "two/slashes/name",
    ],
)
def test_invalid_label_key(cli, gov, key):
    rewrite(gov, lambda item: item["metadata"].update(
        labels={"area": "delivery", key: "v"}))
    h.assert_diag(validate(cli, gov), "ontology.label-key", file=GB)


@pytest.mark.req("PK-MODEL-012", "ontology/J3")
@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("area", ""),                       # empty value is allowed
        ("a" * 63, "v" * 63),               # longest name and value
        ("example.com/review_cycle.v2", "A-b_c.D"),
        ("x", "1"),
    ],
)
def test_valid_label_boundaries(cli, gov, key, value):
    rewrite(gov, lambda item: item["metadata"].update(
        labels={"team": "core", key: value}))
    h.assert_ok(validate(cli, gov))


@pytest.mark.req("PK-MODEL-012", "PK-MODEL-061", "ontology/J3")
@pytest.mark.parametrize(
    "value", ["v" * 64, "has space", "-dash", "dot.", "é"]
)
def test_invalid_label_value(cli, gov, value):
    rewrite(gov, lambda item: item["metadata"].update(
        labels={"area": value}))
    h.assert_diag(validate(cli, gov), "ontology.label-value", file=GB)


@pytest.mark.req("PK-MODEL-012", "PK-MODEL-061")
def test_annotation_bounds(cli, gov):
    def set_annotations(value):
        rewrite(gov, lambda item: item["metadata"].update(
            annotations=value))

    set_annotations({f"example.com/k{i}": "v" for i in range(64)})
    h.assert_ok(validate(cli, gov))
    set_annotations({"k" * 317: "v" * 4096, "free form key": "x"})
    h.assert_ok(validate(cli, gov))

    set_annotations({f"example.com/k{i}": "v" for i in range(65)})
    h.assert_diag(validate(cli, gov), "ontology.annotation-count",
                  file=GB)
    set_annotations({"k" * 318: "v"})
    h.assert_diag(validate(cli, gov), "ontology.annotation-key", file=GB)
    set_annotations({"example.com/note": "v" * 4097})
    h.assert_diag(validate(cli, gov), "ontology.annotation-value",
                  file=GB)


@pytest.mark.req("PK-MODEL-013", "PK-MODEL-061", "ontology/J3")
@pytest.mark.parametrize("member", ["labels", "annotations"])
def test_reserved_key_prefix_is_rejected(cli, gov, member):
    def change(item):
        item["metadata"].setdefault(member, {})[RESERVED] = "y"

    rewrite(gov, change)
    h.assert_diag(validate(cli, gov), "ontology.reserved-key", file=GB)


@pytest.mark.req("PK-MODEL-075", "PK-MODEL-013")
@pytest.mark.parametrize("member", ["labels", "annotations"])
def test_subdomain_of_reserved_prefix_is_not_reserved(cli, gov, member):
    def change(item):
        key = "v0.processkit.projectious.work/pointer"
        item["metadata"].setdefault(member, {})[key] = "y"

    rewrite(gov, change)
    result = validate(cli, gov)
    h.assert_ok(result)
    h.assert_no_diag(result, "ontology.reserved-key")


@pytest.mark.req("PK-MODEL-014", "PK-MODEL-061", "ontology/J3")
def test_authored_status_is_rejected(cli, gov):
    def change(item):
        item["status"] = {"digest": "sha256:" + "0" * 64}

    rewrite(gov, change)
    h.assert_diag(validate(cli, gov), "ontology.authored-status",
                  file=GB)


@pytest.mark.req("PK-MODEL-014", "PK-MODEL-062", "ontology/J3")
def test_describe_reports_derived_status(cli, gov):
    result = cli("describe", "Standard", "git-branching", "-o", "json",
                 cwd=gov)
    doc = h.assert_ok(result)
    assert doc["command"] == "describe"
    item = doc["data"]["item"]
    assert item["kind"] == "Standard"
    assert item["metadata"]["name"] == "git-branching"
    status = item["status"]
    h.assert_schema(status, "ontology", "status.schema.json")
    assert status["validation"]["outcome"] == "valid"
    assert status["digest"] == h.file_digest(gov / GB)
    assert status["source"]["path"] == GB


@pytest.mark.req("PK-MODEL-062", "PK-MODEL-014", "ontology/J3")
def test_single_item_result_has_full_status(cli, gov):
    result = cli("get", "Standard", "git-branching", "-o", "json",
                 cwd=gov)
    doc = h.assert_ok(result)
    assert doc["command"] == "get item"
    status = doc["data"]["status"]
    h.assert_schema(status, "ontology", "status.schema.json")
    assert status["validation"]["outcome"] == "valid"
    assert isinstance(status["validation"]["diagnostics"], list)
    assert status["digest"] == h.file_digest(gov / GB)
    assert status["source"]["path"] == GB
    assert status["references"] == []


@pytest.mark.req("PK-MODEL-062")
def test_list_entries_have_reduced_status(cli, gov):
    """PK-MODEL-062 (changed by owner decision 2026-11-11): list entries
    carry `$defs/listStatus`, without diagnostics or references."""
    result = cli("get", "Standard", "-o", "json", cwd=gov)
    entries = h.list_entries(result)
    assert [e["ref"]["name"] for e in entries] == ["git-branching"]
    status = entries[0]["status"]
    h.assert_schema(status, "ontology", "status.schema.json",
                    "/$defs/listStatus")
    assert "references" not in status
    assert "diagnostics" not in status["validation"]
    assert status["digest"] == h.file_digest(gov / GB)
    assert status["source"]["path"] == GB
    assert "status" not in entries[0]["item"]


@pytest.mark.req("PK-MODEL-015", "PK-MODEL-061", "ontology/J3")
@pytest.mark.parametrize(
    ("path", "pointer"),
    [
        (("spec", "foo"), "/spec/foo"),
        (("metadata", "foo"), "/metadata/foo"),
        (("foo",), "/foo"),
    ],
)
def test_unknown_field_without_extension_map(cli, gov, path, pointer):
    def change(item):
        target = item
        for key in path[:-1]:
            target = target[key]
        target[path[-1]] = "bar"

    rewrite(gov, change)
    h.assert_diag(validate(cli, gov), "ontology.unknown-field", file=GB,
                  pointer=pointer)


@pytest.mark.req("PK-MODEL-015", "PK-MODEL-063", "ontology/J3")
def test_extension_map_requires_namespaced_keys(cli, gov):
    path = h.write_item(gov, h.container(
        "engineering", extensions={"example.com/cost-center": "4711"}))
    h.assert_ok(validate(cli, gov))

    h.write_item(gov, h.container(
        "engineering", extensions={"title": "4711"}))
    h.assert_diag(validate(cli, gov),
                  "ontology.extension-field-not-namespaced",
                  file=h.rel(gov, path))


@pytest.mark.req("PK-MODEL-013", "PK-MODEL-063")
def test_extension_map_key_must_not_use_reserved_prefix(cli, gov):
    path = h.write_item(gov, h.container(
        "engineering", extensions={RESERVED: "4711"}))
    h.assert_diag(validate(cli, gov), "ontology.reserved-key",
                  file=h.rel(gov, path))


@pytest.mark.req("PK-MODEL-010", "PK-MODEL-061")
@pytest.mark.parametrize(
    "name", ["Bad-Name", "bad_name", "9lives", "double--dash",
             "a" * 81]
)
def test_invalid_metadata_name_in_a_draft(cli, gov, name):
    before = h.repo_files(gov)
    draft = json.dumps(h.standard(name))
    result = cli("validate", "-f", "-", "-o", "json", cwd=gov,
                 stdin=draft)
    h.assert_diag(result, "ontology.schema-violation", file="-",
                  pointer="/metadata/name")
    assert h.repo_files(gov) == before


@pytest.mark.req("PK-MODEL-010", "PK-MODEL-061", "ontology/J3")
def test_draft_reports_the_same_envelope_codes_as_a_file(cli, gov):
    draft = h.standard("draft-only")
    del draft["spec"]
    result = cli("validate", "-f", "-", "-o", "json", cwd=gov,
                 stdin=json.dumps(draft))
    h.assert_diag(result, "ontology.missing-field", file="-",
                  pointer="/spec")
