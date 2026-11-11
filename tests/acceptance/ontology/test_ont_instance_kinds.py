"""ontology@v1 J2: instance concepts are vocabulary, never content."""

from __future__ import annotations

import json

import pytest

import helpers_part1 as h


@pytest.fixture
def gov(cli, git, repo):
    return h.governing(cli, git, repo)


def instance_item(kind: str, name: str = "ticket-42") -> dict:
    return {
        "apiVersion": h.API,
        "kind": kind,
        "metadata": {"name": name, "labels": {"area": "delivery"}},
        "spec": {"title": "Synthetic instance"},
    }


@pytest.mark.req("PK-MODEL-003", "PK-MODEL-061", "PK-PROD-003",
                 "ontology/J2")
@pytest.mark.parametrize(
    "kind",
    ["WorkItem", "Event", "LogEntry", "Outcome", "Risk", "TeamMember"],
)
def test_draft_of_an_instance_kind_fails_and_writes_nothing(
    cli, gov, kind
):
    before = h.repo_files(gov)
    draft = json.dumps(instance_item(kind))
    result = cli("validate", "-f", "-", "-o", "json", cwd=gov,
                 stdin=draft)
    diag = h.assert_diag(result, "ontology.instance-kind",
                         category="validation")
    assert diag.get("file") == "-"
    assert h.envelope(result)["outcome"] == "failed"
    assert h.repo_files(gov) == before


@pytest.mark.req("PK-MODEL-003", "PK-MODEL-061", "PK-PROD-003",
                 "ontology/J2")
def test_instance_file_in_content_directory_is_not_served(cli, gov):
    h.write_item(gov, h.standard("git-branching"))
    h.write_item(gov, h.process_spec("ticket-handling"))
    path = h.write_json(
        gov / "context" / "processes" / "ticket-42.json",
        instance_item("WorkItem"),
    )
    result = cli("validate", "-o", "json", cwd=gov)
    h.assert_diag(result, "ontology.instance-kind",
                  file=h.rel(gov, path))

    # `get WorkItem -A` serves no WorkItem item (J2 step 3). The journey
    # does not say whether TYPE WorkItem is accepted, so both a failure
    # and an empty list satisfy it.
    result = cli("get", "WorkItem", "-A", "-o", "json", cwd=gov)
    assert h.served_names(result) == []

    result = cli("get", "ProcessSpecification", "-A", "-o", "json",
                 cwd=gov)
    names = h.served_names(result)
    assert "ticket-42" not in names
    assert "ticket-handling" in names


@pytest.mark.req("PK-MODEL-003", "PK-PROD-003", "ontology/J2")
def test_definition_may_name_instance_concepts_as_vocabulary(cli, gov):
    process = h.process_spec("work-item-flow", workItemType="work-item")
    state = process["spec"]["stateMachine"]["states"][0]
    state["description"] = (
        "A WorkItem ends here. Each change is an Event and the result "
        "is recorded as an Outcome in the tracker."
    )
    h.write_item(gov, process)
    h.assert_ok(cli("validate", "-o", "json", cwd=gov))
    result = cli("get", "ProcessSpecification", "-o", "json", cwd=gov)
    entries = h.list_entries(result)
    assert [e["ref"]["name"] for e in entries] == ["work-item-flow"]
    assert entries[0]["status"]["validation"]["outcome"] == "valid"
