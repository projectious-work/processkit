"""content-kinds@v1 journeys 2, 5, 10: processes and decision records."""

from __future__ import annotations

import copy
import json

import helpers_part2 as h
import pytest

PROC = "context/processes/ticket-handling.json"
LINEAR = "context/processes/release-checklist.json"
DEC = "context/decisions/trunk-based.md"


@pytest.fixture
def cat(cli, git, repo):
    """Journey 2 state: the catalog plus the ticket-handling process."""
    h.catalog_repo(cli, git, repo)
    h.write_item(repo, h.ticket_process())
    git.commit_all(repo, "process")
    return repo


def put(repo, doc, body: str = "") -> None:
    h.write_item(repo, doc, body)


def fails(cli, repo, code: str) -> dict:
    result = cli("validate", "-o", "json", cwd=repo)
    return h.validation_failure(result, code)


def passes(cli, repo) -> dict:
    result = cli("validate", "-o", "json", cwd=repo)
    return h.envelope(result, command="validate", rc=0)


def machine(doc: dict) -> dict:
    return doc["spec"]["stateMachine"]


# --- journey 2 -------------------------------------------------------------

@pytest.mark.req("PK-PROC-001", "PK-PROC-002", "PK-PROC-003",
                 "PK-PROC-006", "content-kinds/J2")
def test_worked_example_validates_in_the_repository(cli, cat):
    passes(cli, cat)


@pytest.mark.req("PK-CONT-012", "PK-CONT-022", "PK-CLI-042",
                 "content-kinds/J2")
def test_process_draft_from_stdin(cli, cat):
    doc = h.ticket_process()
    doc["metadata"]["name"] = "draft-process"
    before = h.snapshot(cat)
    result = cli("validate", "ProcessSpecification", "-f", "-", "-o",
                 "json", cwd=cat, stdin=h.canonical(doc))
    env = h.envelope(result, command="validate", rc=0)
    assert env["data"] == {"kind": "ProcessSpecification",
                           "outcome": "valid"}
    machine(doc)["states"].append({"id": "orphan", "title": "Orphan"})
    result = cli("validate", "ProcessSpecification", "-f", "-", "-o",
                 "json", cwd=cat, stdin=h.canonical(doc))
    found = h.validation_failure(
        result, "content-kinds.process-unreachable-state")
    env = h.envelope(result, rc=1)
    assert env["data"] == {"kind": "ProcessSpecification",
                           "outcome": "invalid"}
    assert all(d["file"] == "-" for d in env["diagnostics"]
               if d["severity"] == "error")
    assert found["file"] == "-"
    assert h.snapshot(cat) == before


def _unreachable(doc):
    machine(doc)["states"].append({"id": "orphan", "title": "Orphan"})


def _no_terminal(doc):
    for state in machine(doc)["states"]:
        state.pop("terminal", None)


def _role_tester(doc):
    machine(doc)["transitions"][0]["roles"] = ["Role/tester"]


def _skill_missing(doc):
    machine(doc)["states"][1]["references"] = ["Skill/missing"]


def _terminal_transition(doc):
    machine(doc)["transitions"].append(
        {"from": "closed", "to": "new", "roles": ["Role/triager"]})


def _unknown_state(doc):
    machine(doc)["transitions"][2]["to"] = "done"


def _duplicate_state(doc):
    machine(doc)["states"].insert(
        2, {"id": "triaged", "title": "Triaged again"})


def _unknown_initial(doc):
    machine(doc)["initial"] = "start"


def _duplicate_gate(doc):
    gates = machine(doc)["transitions"][2]["gates"]
    gates.append(copy.deepcopy(gates[0]))


def _duplicate_artifact(doc):
    artifacts = machine(doc)["states"][2]["artifacts"]
    artifacts.append(copy.deepcopy(artifacts[0]))


def _evidence_artifact(doc):
    gate = machine(doc)["transitions"][2]["gates"][0]
    gate["evidence"][0]["artifact"] = "missing"


def _instance_server(doc):
    doc["spec"]["instanceSystem"]["mcpServer"] = "MCPServer/missing"


def _gate_standard(doc):
    gate = machine(doc)["transitions"][2]["gates"][0]
    gate["validator"]["standard"] = "Standard/missing"


def _waiver_role(doc):
    gate = machine(doc)["transitions"][2]["gates"][0]
    gate["waiver"]["authority"] = ["Role/missing"]


PROCESS_BAD = [
    (_unreachable, "content-kinds.process-unreachable-state", None),
    (_no_terminal, "content-kinds.process-no-terminal-state", None),
    (_role_tester, "ontology.unresolved-reference",
     "/spec/stateMachine/transitions/0/roles/0"),
    (_skill_missing, "ontology.unresolved-reference",
     "/spec/stateMachine/states/1/references/0"),
    (_terminal_transition, "content-kinds.process-terminal-transition",
     None),
    (_unknown_state, "content-kinds.process-unknown-state", None),
    (_duplicate_state, "content-kinds.duplicate-id", None),
    (_unknown_initial, "content-kinds.process-unknown-state", None),
    (_duplicate_gate, "content-kinds.duplicate-id", None),
    (_duplicate_artifact, "content-kinds.duplicate-id", None),
    (_evidence_artifact, "content-kinds.process-unknown-artifact", None),
    (_instance_server, "ontology.unresolved-reference",
     "/spec/instanceSystem/mcpServer"),
    (_gate_standard, "ontology.unresolved-reference",
     "/spec/stateMachine/transitions/2/gates/0/validator/standard"),
    (_waiver_role, "ontology.unresolved-reference",
     "/spec/stateMachine/transitions/2/gates/0/waiver/authority/0"),
]


@pytest.mark.req("PK-PROC-003", "PK-PROC-007", "PK-PROC-009",
                 "PK-PROC-012", "PK-CONT-017", "content-kinds/J2")
@pytest.mark.parametrize("change,code,pointer", PROCESS_BAD,
                         ids=[c[0].__name__.strip("_")
                              for c in PROCESS_BAD])
def test_invalid_process(cli, cat, change, code, pointer):
    doc = h.ticket_process()
    change(doc)
    put(cat, doc)
    found = fails(cli, cat, code)
    assert found["file"] == PROC
    if pointer is not None:
        assert found["pointer"] == pointer


def _required_fields():
    doc = h.schema("content-kinds", "process-specification.schema.json")
    return doc["properties"]["spec"]["required"]


@pytest.mark.req("PK-PROC-001", "PK-CONT-014", "PK-CONT-017")
@pytest.mark.parametrize("field", _required_fields())
def test_each_required_process_field(cli, cat, field):
    doc = h.ticket_process()
    del doc["spec"][field]
    put(cat, doc)
    found = fails(cli, cat, "content-kinds.missing-field")
    assert found["file"] == PROC
    assert found["pointer"].split("/")[-1] == field


@pytest.mark.req("PK-PROC-001")
def test_transition_needs_a_role(cli, cat):
    doc = h.ticket_process()
    del machine(doc)["transitions"][0]["roles"]
    put(cat, doc)
    found = fails(cli, cat, "content-kinds.missing-field")
    assert found["pointer"].startswith(
        "/spec/stateMachine/transitions/0")


@pytest.mark.req("PK-CONT-021", "PK-CONT-014")
def test_process_without_label_and_applicability(cli, cat):
    doc = h.ticket_process()
    del doc["metadata"]["labels"]
    del doc["spec"]["applicability"]
    put(cat, doc)
    fails(cli, cat, "content-kinds.applicability-missing")


@pytest.mark.req("PK-CONT-023")
def test_process_override_effect_must_be_replace(cli, cat):
    doc = h.ticket_process()
    doc["spec"]["overrides"] = {
        "upstream": "company", "name": "ticket-handling",
        "version": "1.0.0", "reason": "Local variant.",
        "effect": "amend"}
    put(cat, doc)
    found = fails(cli, cat, "content-kinds.schema-violation")
    assert found["pointer"].startswith("/spec/overrides")


# --- journey 10: gates and linear processes --------------------------------

def linear() -> dict:
    return {
        "apiVersion": h.API,
        "kind": "ProcessSpecification",
        "metadata": {"name": "release-checklist",
                     "labels": {"area": "release"}},
        "spec": {
            "title": "Release checklist",
            "version": "1.0.0",
            "status": "active",
            "owner": "Release managers",
            "summary": "The ordered steps of a release.",
            "triggers": ["Publishing a release"],
            "workItemType": "release",
            "shape": "linear",
            "stateMachine": {
                "initial": "draft",
                "states": [
                    {"id": "draft", "title": "Draft",
                     "artifacts": [{"name": "notes",
                                    "direction": "produced"}],
                     "inputs": [{"class": "instruction",
                                 "description": "The branching rules.",
                                 "ref": "Standard/git-branching"}]},
                    {"id": "review", "title": "Review",
                     "guidance": "GUIDANCE-MARKER check the notes.",
                     "inputs": [{"class": "working",
                                 "description": "The release notes.",
                                 "artifact": "notes"}]},
                    {"id": "published", "title": "Published",
                     "terminal": True},
                ],
                "transitions": [
                    {"from": "draft", "to": "review",
                     "roles": ["Role/release-manager"]},
                    {"from": "review", "to": "published",
                     "roles": ["Role/release-manager"],
                     "gates": [{
                         "id": "release-approved",
                         "title": "Release approved",
                         "kind": "approval",
                         "validator": {
                             "description": "The manager approves."},
                         "authority": ["Role/release-manager"],
                         "evidence": [{
                             "description": "The reviewed notes.",
                             "artifact": "notes"}],
                         "waiver": {
                             "authority": ["Role/release-manager"]},
                     }]},
                ],
            },
        },
    }


@pytest.fixture
def lin(cli, git, cat):
    h.write_item(cat, h.role("release-manager"))
    h.write_item(cat, linear())
    git.commit_all(cat, "linear")
    return cat


@pytest.mark.req("PK-PROC-009", "PK-PROC-011", "PK-PROC-012",
                 "content-kinds/J10")
def test_linear_process_with_gate_validates(cli, lin):
    passes(cli, lin)


def _shortcut(doc):
    machine(doc)["transitions"].append(
        {"from": "draft", "to": "published",
         "roles": ["Role/release-manager"]})


def _input_artifact(doc):
    machine(doc)["states"][1]["inputs"][0]["artifact"] = "missing"


def _authority(doc):
    gate = machine(doc)["transitions"][1]["gates"][0]
    gate["authority"] = ["Role/missing"]


def _no_validator(doc):
    del machine(doc)["transitions"][1]["gates"][0]["validator"]


def _initial_not_first(doc):
    machine(doc)["initial"] = "review"


def _backwards(doc):
    states = machine(doc)["states"]
    states[0], states[1] = states[1], states[0]


def _gate_kind(doc):
    machine(doc)["transitions"][1]["gates"][0]["kind"] = "vote"


def _input_class(doc):
    machine(doc)["states"][0]["inputs"][0]["class"] = "context"


def _input_ref_and_artifact(doc):
    machine(doc)["states"][1]["inputs"][0]["ref"] = (
        "Standard/git-branching")


def _input_ref_missing(doc):
    machine(doc)["states"][0]["inputs"][0]["ref"] = "Standard/missing"


LINEAR_BAD = [
    (_shortcut, "content-kinds.process-not-linear"),
    (_input_artifact, "content-kinds.process-unknown-artifact"),
    (_authority, "ontology.unresolved-reference"),
    (_no_validator, "content-kinds.missing-field"),
    (_initial_not_first, "content-kinds.process-not-linear"),
    (_backwards, "content-kinds.process-not-linear"),
    (_gate_kind, "content-kinds.schema-violation"),
    (_input_class, "content-kinds.schema-violation"),
    (_input_ref_and_artifact, "content-kinds.schema-violation"),
    (_input_ref_missing, "ontology.unresolved-reference"),
]


@pytest.mark.req("PK-PROC-009", "PK-PROC-011", "PK-PROC-012",
                 "PK-CONT-017", "content-kinds/J10")
@pytest.mark.parametrize("change,code", LINEAR_BAD,
                         ids=[c[0].__name__.strip("_")
                              for c in LINEAR_BAD])
def test_invalid_linear_process(cli, lin, change, code):
    doc = linear()
    change(doc)
    put(lin, doc)
    found = fails(cli, lin, code)
    assert found["file"] == LINEAR


@pytest.mark.req("PK-PROC-011")
def test_the_same_shortcut_is_fine_in_a_state_machine(cli, lin):
    doc = linear()
    _shortcut(doc)
    doc["spec"]["shape"] = "state-machine"
    put(lin, doc)
    passes(cli, lin)


@pytest.mark.req("PK-PROC-005", "PK-PROC-009", "PK-PROC-010",
                 "content-kinds/J10")
def test_review_section_carries_the_full_gate(cli, lin):
    result = cli("get", "proc", "release-checklist", "--section",
                 "review", "-o", "json", cwd=lin)
    env = h.envelope(result, command="get item", rc=0)
    section = env["data"]["disclosure"]["section"]
    assert section["id"] == "review"
    assert "GUIDANCE-MARKER" in section["guidance"]
    assert [(t["from"], t["to"]) for t in section["transitions"]] == [
        ("review", "published")]
    gate = section["transitions"][0]["gates"][0]
    authored = machine(linear())["transitions"][1]["gates"][0]
    for key, value in authored.items():
        assert gate[key] == value, key
    assert gate["blocking"] is True
    assert "outcome" not in gate


# --- journey 5: decision records --------------------------------------------

BODY = "\nNOTES-MARKER The team discussed this at the offsite.\n"


@pytest.fixture
def dec(cli, git, cat):
    put(cat, h.decision("trunk-based"), BODY)
    git.commit_all(cat, "decision")
    return cat


def _dec_required():
    doc = h.schema("content-kinds", "decision-record.schema.json")
    return doc["properties"]["spec"]["required"]


@pytest.mark.req("PK-DEC-001", "PK-DEC-005", "PK-PROD-010",
                 "content-kinds/J5")
def test_filled_in_decision_validates(cli, dec):
    passes(cli, dec)


@pytest.mark.req("PK-DEC-001", "PK-DEC-005", "PK-CONT-014",
                 "PK-CONT-017", "content-kinds/J5")
@pytest.mark.parametrize("field", _dec_required())
def test_each_required_decision_field(cli, dec, field):
    doc = h.decision("trunk-based")
    del doc["spec"][field]
    put(dec, doc, BODY)
    found = fails(cli, dec, "content-kinds.missing-field")
    assert found["file"] == DEC
    assert found["pointer"].split("/")[-1] == field


@pytest.mark.req("PK-DEC-001", "PK-DEC-005", "PK-CONT-014",
                 "content-kinds/J5")
@pytest.mark.parametrize("field,value", [
    ("status", "approved"),
    ("date", "08.11.2026"),
    ("date", "2026-13-01"),
    ("date", "2026-11-08T10:00:00Z"),
    ("deciders", []),
    ("summary", "s" * 601),
    ("triggers", []),
    ("context", ""),
])
def test_invalid_decision_values(cli, dec, field, value):
    doc = h.decision("trunk-based")
    doc["spec"][field] = value
    put(dec, doc, BODY)
    found = fails(cli, dec, "content-kinds.schema-violation")
    assert found["file"] == DEC
    assert found["pointer"].startswith(f"/spec/{field}")


@pytest.mark.req("PK-DEC-005")
def test_yaml_front_matter_and_unquoted_date(cli, dec):
    text = (
        "---\n"
        f"apiVersion: {h.API}\n"
        "kind: DecisionRecord\n"
        "metadata:\n"
        "  name: yaml-decision\n"
        "  labels:\n"
        "    area: delivery\n"
        "spec:\n"
        "  title: A decision in YAML\n"
        "  status: proposed\n"
        "  date: 2026-11-08\n"
        "  deciders:\n"
        "    - Engineering leads\n"
        "  summary: Front matter may be YAML.\n"
        "  triggers:\n"
        "    - Writing a decision record\n"
        "  context: We write decisions by hand.\n"
        "  decision: YAML is allowed.\n"
        "  consequences: Dates stay strings.\n"
        "---\n"
        "\nBody.\n")
    path = dec / "context/decisions/yaml-decision.md"
    path.write_text(text, encoding="utf-8")
    passes(cli, dec)
    result = cli("get", "dr", "yaml-decision", "--level", "0", "-o",
                 "json", cwd=dec)
    env = h.envelope(result, command="get item", rc=0)
    assert env["data"]["spec"]["date"] == "2026-11-08"
    path.write_text(text.replace("2026-11-08", "08.11.2026"),
                    encoding="utf-8")
    found = fails(cli, dec, "content-kinds.schema-violation")
    assert found["pointer"] == "/spec/date"


@pytest.mark.req("PK-DEC-002", "PK-PROD-010", "PK-STD-003",
                 "content-kinds/J5")
def test_standards_and_processes_reference_decisions(cli, dec):
    put(dec, h.git_branching(decisions=["trunk-based"]))
    put(dec, h.ticket_process(decisions=["trunk-based"]))
    passes(cli, dec)
    for args in (("standard", "git-branching"),
                 ("proc", "ticket-handling")):
        result = cli("get", *args, "--level", "1", "-o", "json", cwd=dec)
        data = h.envelope(result, command="get item", rc=0)["data"]
        assert data["spec"]["decisions"] == ["trunk-based"]
        resolved = [r for r in data["status"]["references"]
                    if r["pointer"] == "/spec/decisions/0"]
        assert len(resolved) == 1
        assert resolved[0]["resolved"] is True


@pytest.mark.req("PK-DEC-003", "PK-DEC-006", "content-kinds/J5")
def test_supersession(cli, dec):
    newer = h.decision("trunk-based-v2",
                       supersedes=["DecisionRecord/trunk-based"])
    put(dec, newer)
    fails(cli, dec, "content-kinds.supersession-status")
    put(dec, h.decision("trunk-based", status="superseded"), BODY)
    env = passes(cli, dec)
    assert "content-kinds.supersession-missing" not in h.codes(env)
    del newer["spec"]["supersedes"]
    put(dec, newer)
    env = passes(cli, dec)
    found = h.diag(env, "content-kinds.supersession-missing")
    assert found["severity"] == "warning"
    assert "trunk-based" in json.dumps(found)


@pytest.mark.req("PK-DEC-006", "PK-STD-003")
def test_supersedes_must_resolve(cli, dec):
    put(dec, h.decision("trunk-based-v2",
                        supersedes=["DecisionRecord/missing"]))
    found = fails(cli, dec, "ontology.unresolved-reference")
    assert found["pointer"] == "/spec/supersedes/0"


@pytest.mark.req("PK-DEC-004", "PK-PROD-010", "content-kinds/J5")
def test_no_command_writes_a_decision_record(cli, git, dec, tmp_path):
    draft = tmp_path / "other.json"
    draft.write_text(h.canonical(h.standard("applied-rule")),
                     encoding="utf-8")

    def decisions():
        return {k: v for k, v in h.snapshot(dec).items()
                if k.startswith("context/decisions/")}

    before = decisions()
    runs = [
        ("init", "--dry-run"),
        ("create", "Standard", "other"),
        ("create", "ProcessSpecification", "other-process"),
        ("apply", "-f", str(draft)),
        ("format", "--dry-run"),
        ("validate",),
        ("get", "decisionrecords"),
        ("get", "dr", "trunk-based"),
        ("get", "standard", "git-branching"),
        ("describe", "dr", "trunk-based"),
        ("api-resources",),
        ("explain", "dr"),
        ("config", "view"),
        ("version",),
    ]
    for args in runs:
        cli(*args, cwd=dec)
    assert decisions() == before
