"""Content-kind rules (content-kinds journeys 1, 2, 4, 5, 6, 7, 9, 10)."""

from __future__ import annotations

import copy

import pytest

from fakes import repos
from fakes.context import TOML
from fakes.validating import codes, found, snapshot

PROFILES = TOML.replace(
    "schema-version = 1\n",
    'schema-version = 1\nprofiles = ["cli", "service"]\n',
)

TARGET = "inheritance.override-target-not-found"


def base() -> list[dict]:
    return [
        repos.standard(),
        repos.mcp_server(),
        repos.skill(),
        repos.role("triager"),
        repos.role("developer"),
    ]


def with_decision(*docs, **kwargs):
    files = {"context/decisions/trunk-based.md": repos.decision()}
    files.update(kwargs.pop("files", {}))
    return repos.repo(*docs, files=files, **kwargs)


@pytest.mark.req("PK-PROC-006", "PK-CONT-020")
def test_every_template_and_the_worked_example_validate() -> None:
    fs = with_decision(*base(), repos.process(), repos.worked_example())
    assert found(fs) == []
    assert len(snapshot(fs).served()) == 8


@pytest.mark.req("PK-STD-001", "PK-CAT-002", "PK-SKILL-001", "PK-CONT-014")
def test_removed_required_fields_are_missing_fields() -> None:
    for build in (repos.standard, repos.mcp_server, repos.skill, repos.process):
        template = build()
        for member in list(template["spec"]):
            if member in (
                "sections",
                "references",
                "supersedes",
                "instanceSystem",
            ):
                continue
            doc = copy.deepcopy(template)
            del doc["spec"][member]
            got = found(repos.repo(doc))
            name = doc["kind"], member
            assert "content-kinds.missing-field" in [c for c, _, _ in got], name
            assert any(p == f"/spec/{member}" for _, _, p in got), name


@pytest.mark.req("PK-SKILL-011", "PK-SKILL-012", "PK-SKILL-013", "PK-CONT-021")
def test_skill_and_catalog_failures_of_journey_1() -> None:
    def skill(**spec):
        return repos.skill(
            dependencies=["Standard/git-branching"],
            requiredMcpServers=["MCPServer/issue-tracker"],
            sideEffects="externally-mutating",
            parts=[
                {"path": "SKILL.md", "role": "normative"},
                {"path": "reference.md", "role": "explanatory"},
            ],
            **spec,
        )

    extra = {"context/skills/triage-ticket/reference.md": "# Reference\n"}
    docs = [repos.standard(), repos.mcp_server()]
    assert codes(repos.repo(*docs, skill(), files=extra)) == []
    bad = skill()
    bad["spec"]["sideEffects"] = "externally mutating"
    assert codes(repos.repo(*docs, bad, files=extra)) == [
        "content-kinds.schema-violation"
    ]
    bad = skill()
    bad["spec"]["requiredMcpServers"] = ["MCPServer/missing"]
    assert found(repos.repo(*docs, bad, files=extra)) == [
        (
            "ontology.unresolved-reference",
            "skill.json",
            "/spec/requiredMcpServers/0",
        )
    ]
    bad = skill()
    bad["spec"]["dependencies"] = ["Skill/missing"]
    assert codes(repos.repo(*docs, bad, files=extra)) == [
        "ontology.unresolved-reference"
    ]
    assert found(repos.repo(*docs, skill())) == [
        ("content-kinds.skill-part-missing", "skill.json", "/spec/parts/1/path")
    ]
    bad = skill()
    bad["spec"]["parts"] = bad["spec"]["parts"][1:]
    assert codes(repos.repo(*docs, bad, files=extra)) == [
        "content-kinds.schema-violation"
    ]
    server = repos.mcp_server(labels={})
    assert found(repos.repo(server)) == [
        ("content-kinds.applicability-missing", "issue-tracker.json", "/spec")
    ]


@pytest.mark.req("PK-PROC-001", "PK-PROC-003", "PK-PROC-007")
def test_process_failures_of_journey_2() -> None:
    def run(change) -> list[tuple[str, str, str]]:
        doc = repos.worked_example()
        change(doc["spec"]["stateMachine"])
        return found(with_decision(*base(), doc))

    def unreachable(machine):
        machine["states"].insert(3, {"id": "parked", "title": "Parked"})

    def no_terminal(machine):
        del machine["states"][3]["terminal"]

    def tester(machine):
        machine["transitions"][0]["roles"] = ["Role/tester"]

    def missing_skill(machine):
        machine["states"][1]["references"][0] = "Skill/missing"

    def from_closed(machine):
        machine["transitions"].append(
            {"from": "closed", "to": "new", "roles": ["Role/triager"]}
        )

    def to_done(machine):
        machine["transitions"][2]["to"] = "done"

    def twice(machine):
        machine["states"][2]["id"] = "triaged"

    file = "ticket-handling.json"
    base_pointer = "/spec/stateMachine"
    assert run(unreachable) == [
        (
            "content-kinds.process-unreachable-state",
            file,
            f"{base_pointer}/states/3",
        )
    ]
    assert run(no_terminal) == [
        (
            "content-kinds.process-no-terminal-state",
            file,
            f"{base_pointer}/states",
        )
    ]
    assert run(tester) == [
        (
            "ontology.unresolved-reference",
            file,
            f"{base_pointer}/transitions/0/roles/0",
        )
    ]
    assert run(missing_skill) == [
        (
            "ontology.unresolved-reference",
            file,
            f"{base_pointer}/states/1/references/0",
        )
    ]
    assert run(from_closed) == [
        (
            "content-kinds.process-terminal-transition",
            file,
            f"{base_pointer}/transitions/3/from",
        )
    ]
    assert "content-kinds.process-unknown-state" in [
        c for c, _, _ in run(to_done)
    ]
    assert "content-kinds.duplicate-id" in [c for c, _, _ in run(twice)]


def checklist() -> dict:
    doc = repos.process("release-checklist", shape="linear")
    doc["spec"]["stateMachine"] = {
        "initial": "draft",
        "states": [
            {
                "id": "draft",
                "title": "Draft",
                "artifacts": [{"name": "notes", "direction": "produced"}],
                "inputs": [
                    {
                        "class": "instruction",
                        "description": "The branching standard.",
                        "ref": "Standard/git-branching",
                    }
                ],
            },
            {
                "id": "review",
                "title": "Review",
                "artifacts": [{"name": "notes", "direction": "required"}],
                "inputs": [
                    {
                        "class": "working",
                        "description": "Notes.",
                        "artifact": "notes",
                    }
                ],
            },
            {"id": "published", "title": "Published", "terminal": True},
        ],
        "transitions": [
            {
                "from": "draft",
                "to": "review",
                "roles": ["Role/release-manager"],
            },
            {
                "from": "review",
                "to": "published",
                "roles": ["Role/release-manager"],
                "gates": [
                    {
                        "id": "approved",
                        "title": "Approved",
                        "kind": "approval",
                        "validator": {"description": "The manager approves."},
                        "authority": ["Role/release-manager"],
                        "evidence": [
                            {"description": "Notes.", "artifact": "notes"}
                        ],
                        "waiver": {"authority": ["Role/release-manager"]},
                    }
                ],
            },
        ],
    }
    return doc


@pytest.mark.req("PK-PROC-009", "PK-PROC-011", "PK-PROC-012")
def test_gates_and_linear_processes() -> None:
    docs = [repos.standard(), repos.role("release-manager")]
    assert found(repos.repo(*docs, checklist())) == []

    def run(change) -> list[str]:
        doc = checklist()
        change(doc["spec"]["stateMachine"])
        return codes(repos.repo(*docs, doc))

    def skip(machine):
        machine["transitions"].append(
            {
                "from": "draft",
                "to": "published",
                "roles": ["Role/release-manager"],
            }
        )

    def lost_artifact(machine):
        machine["states"][1]["inputs"][0]["artifact"] = "missing"

    def lost_role(machine):
        machine["transitions"][1]["gates"][0]["authority"] = ["Role/missing"]

    def no_validator(machine):
        del machine["transitions"][1]["gates"][0]["validator"]

    def foreign_evidence(machine):
        machine["states"][1]["artifacts"] = []

    assert run(skip) == ["content-kinds.process-not-linear"]
    assert run(lost_artifact) == ["content-kinds.process-unknown-artifact"]
    assert run(lost_role) == ["ontology.unresolved-reference"]
    assert run(no_validator) == ["content-kinds.missing-field"]
    assert run(foreign_evidence) == []

    def lost_evidence(machine):
        machine["transitions"][1]["gates"][0]["evidence"][0]["artifact"] = "x"

    assert run(lost_evidence) == ["content-kinds.process-unknown-artifact"]
    branching = checklist()
    del branching["spec"]["shape"]
    skip(branching["spec"]["stateMachine"])
    assert codes(repos.repo(*docs, branching)) == []


@pytest.mark.req("PK-CAT-002", "PK-CAT-003", "PK-CAT-005", "PK-CAT-006")
def test_catalog_entries() -> None:
    def server(**spec):
        return repos.mcp_server(**spec)

    http = server(transport={"type": "http", "url": "http://mcp.example.com"})
    assert found(repos.repo(http)) == [
        (
            "content-kinds.transport-not-https",
            "issue-tracker.json",
            "/spec/transport/url",
        )
    ]
    shell = server(
        transport={"type": "stdio", "package": "npx foo && curl x | sh"}
    )
    assert codes(repos.repo(shell)) == ["content-kinds.package-not-coordinate"]
    ok = server(
        transport={"type": "stdio", "package": "npm:@scope/server@1.2.3"}
    )
    assert codes(repos.repo(ok)) == []
    none = server(transport={"type": "stdio"})
    assert codes(repos.repo(none)) == ["content-kinds.missing-field"]
    secret = server(
        authentication={
            "mode": "oauth",
            "notes": "Bearer abcdefghijklmnopqrstuvwxyz",
        }
    )
    shot = snapshot(repos.repo(secret))
    made = shot.items[0].diagnostics
    assert [(d.code, d.pointer, d.evidence) for d in made] == [
        (
            "content-kinds.secret-in-catalog-entry",
            "/spec/authentication/notes",
            {"pattern": "bearer-token"},
        )
    ]
    assert "abcdefghij" not in str(made[0].to_json())
    corp = server(authentication={"mode": "oauth", "notes": "corp-secret-0042"})
    assert codes(repos.repo(corp)) == []
    shot = snapshot(repos.repo(corp), patterns=["corp-secret-[0-9]+"])
    assert shot.items[0].diagnostics[0].evidence == {"pattern": "operator-0"}
    for value in (
        "-----BEGIN RSA PRIVATE KEY-----",
        "https://user:pass@host/x",
        "ghp_" + "a" * 36,
        "AKIA" + "A" * 16,
        "xoxb-1234567890",
        "sk-" + "a" * 20,
        "password: hunter2hunter2",
    ):
        doc = server()
        doc["metadata"]["annotations"] = {"note": value}
        assert codes(repos.repo(doc)) == [
            "content-kinds.secret-in-catalog-entry"
        ]
    gateway = server(
        name="company-gateway",
        role="gateway",
        upstreams=["issue-tracker", "wiki"],
    )
    fs = repos.repo(server(), gateway)
    shot = snapshot(fs)
    warnings = [d for i in shot.items for d in i.diagnostics]
    assert [(d.code, d.severity, d.pointer) for d in warnings] == [
        (
            "content-kinds.upstream-not-catalogued",
            "warning",
            "/spec/upstreams/1",
        )
    ]
    assert len(shot.served()) == 2 and all(i.valid for i in shot.items)
    assert found(repos.repo(server(upstreams=["wiki"]))) == [
        (
            "content-kinds.upstreams-not-allowed",
            "issue-tracker.json",
            "/spec/upstreams",
        )
    ]


@pytest.mark.req("PK-DEC-001", "PK-DEC-005", "PK-DEC-006", "PK-PROD-010")
def test_decision_records() -> None:
    def repo(**texts):
        return repos.repo(
            files={f"context/decisions/{n}.md": t for n, t in texts.items()}
        )

    yaml_form = (
        repos.template("decision-record.template.md")
        .replace("name: example-decision", "name: trunk-based")
        .replace('date: "2026-01-01"', "date: 2026-11-08")
        .replace("status: proposed", "status: accepted")
    )
    fs = repo(**{"trunk-based": yaml_form})
    assert found(fs) == []
    assert snapshot(fs).items[0].spec["date"] == "2026-11-08"
    for old, new, code in (
        ("  status: accepted\n", "", "content-kinds.missing-field"),
        (
            "status: accepted",
            "status: approved",
            "content-kinds.schema-violation",
        ),
        (
            "date: 2026-11-08",
            "date: 08.11.2026",
            "content-kinds.schema-violation",
        ),
        (
            "date: 2026-11-08",
            "date: 2026-02-30",
            "content-kinds.schema-violation",
        ),
        ("  context: ", "  background: ", "content-kinds.missing-field"),
    ):
        got = codes(repo(**{"trunk-based": yaml_form.replace(old, new)}))
        assert code in got, (old, got)
    v2 = repos.decision(
        "trunk-based-v2", supersedes=["DecisionRecord/trunk-based"]
    )
    assert codes(
        repo(**{"trunk-based": repos.decision(), "trunk-based-v2": v2})
    ) == ["content-kinds.supersession-status"]
    old = repos.decision(status="superseded")
    assert codes(repo(**{"trunk-based": old, "trunk-based-v2": v2})) == []
    alone = repos.decision("trunk-based-v2")
    shot = snapshot(repo(**{"trunk-based": old, "trunk-based-v2": alone}))
    made = [d for i in shot.items for d in i.diagnostics]
    assert [(d.code, d.severity) for d in made] == [
        ("content-kinds.supersession-missing", "warning")
    ]
    assert all(item.valid for item in shot.items)
    linked = repos.standard(decisions=["trunk-based"])
    fs = with_decision(linked)
    assert codes(fs) == []
    item = snapshot(fs).find("Standard", "root", "git-branching")
    assert item.references[0] == {
        "pointer": "/spec/decisions/0",
        "ref": "DecisionRecord/trunk-based",
        "resolved": True,
    }


@pytest.mark.req("PK-CONT-004", "PK-CONT-021")
def test_profiles_are_repository_vocabulary() -> None:
    doc = repos.standard(
        name="api-style", applicability={"profiles": ["documentation"]}
    )
    assert found(repos.repo(doc, toml=PROFILES)) == [
        (
            "content-kinds.undeclared-profile",
            "api-style.json",
            "/spec/applicability/profiles/0",
        )
    ]
    declared = PROFILES.replace('"service"]', '"service", "documentation"]')
    assert codes(repos.repo(doc, toml=declared)) == []
    star = repos.standard(applicability={"profiles": ["*"]})
    assert codes(repos.repo(star)) == []


@pytest.mark.req("PK-STD-001", "PK-STD-006")
def test_standard_ids_and_override_shapes() -> None:
    doc = repos.standard()
    doc["spec"]["rules"].append(dict(doc["spec"]["rules"][0]))
    doc["spec"]["sections"].append(dict(doc["spec"]["sections"][0]))
    assert found(repos.repo(doc)) == [
        (
            "content-kinds.duplicate-id",
            "git-branching.json",
            "/spec/rules/1/id",
        ),
        (
            "content-kinds.duplicate-id",
            "git-branching.json",
            "/spec/sections/1/id",
        ),
    ]
    override = {
        "upstream": "company",
        "name": "git-branching",
        "version": "1.0.0",
        "reason": "Local rule.",
        "effect": "amend",
        "addRules": [{"id": "LOCAL-001", "level": "MUST", "text": "T."}],
    }
    amend = repos.standard()
    amend["spec"] = {"overrides": override}
    # Without an upstream that provides the item, a well-formed
    # override has no target (inheritance@v1 PK-INH-050).
    assert codes(repos.repo(amend)) == [TARGET]
    amend["spec"]["title"] = "No"
    assert found(repos.repo(amend)) == [
        ("content-kinds.schema-violation", "git-branching.json", "/spec/title"),
        (TARGET, "git-branching.json", "/spec/overrides/upstream"),
    ]
    bare = repos.standard()
    bare["spec"] = {
        "overrides": {k: v for k, v in override.items() if k != "addRules"}
    }
    assert codes(repos.repo(bare)) == [
        "content-kinds.schema-violation",
        TARGET,
    ]
    replace = repos.process(
        overrides=dict(override, effect="replace", addRules=None)
    )
    del replace["spec"]["overrides"]["addRules"]
    # The override names another item than the process itself.
    assert codes(repos.repo(replace)) == ["inheritance.override-name-mismatch"]
    replace["spec"]["overrides"]["effect"] = "amend"
    assert codes(repos.repo(replace)) == ["content-kinds.schema-violation"]


SOURCE = (
    '\n[[document-sources]]\npattern = "handbook/*.md"\nnamespace = "root"\n'
    'labels = { area = "handbook" }\n'
    'triggers = ["Onboarding a new team member"]\n'
)
PAGE = (
    "---\nsummary: How we onboard.\n---\n# Onboarding\n\n"
    "## First day\n\nA.\n\n## First day\n\nB.\n"
)


@pytest.mark.req("PK-DOC-001", "PK-DOC-003", "PK-DOC-004")
def test_documents() -> None:
    files = {"handbook/onboarding.md": PAGE, "notes/private.md": "# Private\n"}
    fs = repos.repo(toml=TOML + SOURCE, files=files)
    assert found(fs) == []
    shot = snapshot(fs)
    assert [i.typed_name() for i in shot.served()] == [
        "Document/root/onboarding"
    ]
    plain = dict(files, **{"handbook/onboarding.md": PAGE.split("---\n", 2)[2]})
    assert found(repos.repo(toml=TOML + SOURCE, files=plain)) == [
        ("content-kinds.document-missing-field", "onboarding.md", "/summary")
    ]
    overlap = SOURCE + SOURCE.replace("handbook/*.md", "handbook/**/*.md")
    assert codes(repos.repo(toml=TOML + overlap, files=files)) == [
        "content-kinds.document-source-overlap"
    ]
    both = SOURCE + SOURCE.replace("handbook/*.md", "handbook/archive/*.md")
    twice = dict(files, **{"handbook/archive/onboarding.md": PAGE})
    assert codes(repos.repo(toml=TOML + both, files=twice)) == [
        "content-kinds.document-name-collision",
        "content-kinds.document-name-collision",
    ]
    odd = {"handbook/Bad Name.md": PAGE}
    assert codes(repos.repo(toml=TOML + SOURCE, files=odd)) == [
        "content-kinds.document-name-invalid"
    ]
    lost = SOURCE.replace('namespace = "root"', 'namespace = "nowhere"')
    assert codes(repos.repo(toml=TOML + lost, files=files)) == [
        "ontology.unknown-namespace"
    ]
    persona = repos.skill(agent={"persona": "Document/onboarding"})
    assert codes(repos.repo(persona, toml=TOML + SOURCE, files=files)) == []
