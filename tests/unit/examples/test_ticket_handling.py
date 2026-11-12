"""The worked example ``examples/ticket-handling`` as a proof of release
journeys 3, 5, and 7 (roadmap PK1-P6).

The example is copied into a temporary Git repository and committed. The
CLI runs in process; the MCP server runs as the real stdio process.
"""

from __future__ import annotations

import io
import json
import os
import shutil
from pathlib import Path
from typing import Any

import pytest

from fakes.gitrepo import git
from fakes.mcpclient import REPO, Client, cli
from processkit.cli.main import main
from processkit.core.kernel import jcs

EXAMPLE = REPO / "examples" / "ticket-handling"
PROCESS = "context/processes/ticket-handling.json"
GROUND_RULES = "context/standards/ticket-ground-rules.json"
HARNESS_FILES = (
    "AGENTS.md", "CLAUDE.md", "GEMINI.md", ".claude", ".agents", ".codex",
    ".cursor", ".mcp.json",
)  # fmt: skip
TRIAGE_TASK = "triage a new ticket"
UNRELATED_TASK = "update the release notes"
ITEMS = [
    ("Standard", "definition-of-done"),
    ("Standard", "ticket-ground-rules"),
    ("Standard", "ticket-triage"),
    ("ProcessSpecification", "ticket-handling"),
    ("Skill", "triage-ticket"),
    ("MCPServer", "issue-tracker"),
    ("DecisionRecord", "closed-tickets-stay-closed"),
    ("Role", "assignee"),
    ("Role", "reporter"),
    ("Role", "reviewer"),
    ("Role", "triager"),
]
WORK_ITEM = {
    "apiVersion": "processkit.projectious.work/v1",
    "kind": "WorkItem",
    "metadata": {"name": "tkt-1", "labels": {"process": "ticket-handling"}},
    "spec": {"title": "Login fails", "state": "new"},
}


class Run:
    def __init__(self, code: int, out: str, err: str) -> None:
        self.code, self.out, self.err = code, out, err

    @property
    def json(self) -> dict:
        return json.loads(self.out)

    @property
    def diagnostics(self) -> list[dict]:
        return self.json["diagnostics"]

    @property
    def codes(self) -> list[str]:
        return [d["code"] for d in self.diagnostics]


def run(*argv: str, cwd: Path, stdin: str = "") -> Run:
    """Run the CLI entry point in process."""
    out, err = io.StringIO(), io.StringIO()
    previous = os.getcwd()
    os.chdir(cwd)
    try:
        code = main(
            list(argv),
            stdin=io.StringIO(stdin),
            stdout=out,
            stderr=err,
            environ={},
        )
    finally:
        os.chdir(previous)
    return Run(code, out.getvalue(), err.getvalue())


def commit(root: Path, message: str = "change") -> None:
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", message)


def read(root: Path, path: str) -> dict:
    return json.loads((root / path).read_text("utf-8"))


def write(root: Path, path: str, document: Any) -> None:
    target = root / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        json.dumps(document, indent=2, sort_keys=True) + "\n", "utf-8"
    )


def machine(root: Path) -> dict:
    return read(root, PROCESS)["spec"]["stateMachine"]


def tree(root: Path) -> dict[str, bytes]:
    return {
        str(path.relative_to(root)): path.read_bytes()
        for path in sorted(root.rglob("*"))
        if path.is_file() and ".git" not in path.relative_to(root).parts
    }


def names(document: dict) -> list[str]:
    return [entry["ref"]["name"] for entry in document["data"]["items"]]


def bases(document: dict, name: str) -> list[tuple[str, str | None]]:
    entry = next(
        e for e in document["data"]["items"] if e["ref"]["name"] == name
    )
    return [(b["type"], b.get("value")) for b in entry["basis"]]


@pytest.fixture()
def example(repo: Path) -> Path:
    """The example, committed in a temporary Git repository."""
    shutil.copytree(EXAMPLE, repo, dirs_exist_ok=True)
    commit(repo, "ticket-handling example")
    return repo


@pytest.fixture()
def client(example: Path):
    made = Client(example, "--stdio", "--log-level", "info")
    yield made
    made.kill()


# --- the example itself ---------------------------------------------------


def test_example_is_plain_files_without_instances_or_secrets() -> None:
    paths = sorted(
        str(p.relative_to(EXAMPLE)) for p in EXAMPLE.rglob("*") if p.is_file()
    )
    assert not any(part == ".git" for p in paths for part in Path(p).parts)
    assert not any((EXAMPLE / name).exists() for name in HARNESS_FILES)
    content = [p for p in paths if p.startswith("context/")]
    assert content == [
        "context/decisions/closed-tickets-stay-closed.md",
        "context/mcp-servers/issue-tracker.json",
        "context/ontology/roles/assignee.json",
        "context/ontology/roles/reporter.json",
        "context/ontology/roles/reviewer.json",
        "context/ontology/roles/triager.json",
        "context/processes/ticket-handling.json",
        "context/skills/triage-ticket/SKILL.md",
        "context/skills/triage-ticket/references/triage-note.md",
        "context/skills/triage-ticket/skill.json",
        "context/standards/definition-of-done.json",
        "context/standards/ticket-ground-rules.json",
        "context/standards/ticket-triage.json",
    ]
    server = read(EXAMPLE, "context/mcp-servers/issue-tracker.json")["spec"]
    assert server["transport"] == {
        "type": "http",
        "url": "https://tracker.example.invalid/mcp",
    }


@pytest.mark.req(
    "PK-PROC-001", "PK-PROC-002", "PK-PROC-009", "PK-PROC-012",
    "PK-PROC-004",
)  # fmt: skip
def test_process_is_expressed_with_the_ontology() -> None:
    spec = read(EXAMPLE, PROCESS)["spec"]
    states = {s["id"]: s for s in spec["stateMachine"]["states"]}
    moves = spec["stateMachine"]["transitions"]
    assert spec["workItemType"] == "ticket"
    assert spec["instanceSystem"]["mcpServer"] == "MCPServer/issue-tracker"
    assert spec["stateMachine"]["initial"] == "new"
    assert list(states) == [
        "new", "triaged", "in-progress", "in-review", "resolved", "closed",
        "rejected",
    ]  # fmt: skip
    assert [i for i, s in states.items() if s.get("terminal")] == [
        "closed",
        "rejected",
    ]
    edges = {(t["from"], t["to"]) for t in moves}
    assert ("resolved", "in-progress") in edges  # reopen
    assert ("new", "rejected") in edges  # reject
    assert ("in-review", "in-progress") in edges  # changes requested
    declared = {
        p.stem for p in (EXAMPLE / "context/ontology/roles").glob("*.json")
    }
    assert declared == {"reporter", "triager", "assignee", "reviewer"}
    used = {r for t in moves for r in t["roles"]}
    assert used == {f"Role/{name}" for name in declared}
    gates = [g for t in moves for g in t.get("gates", [])]
    assert [g["id"] for g in gates] == [
        "triage-complete",
        "change-ready",
        "review-approved",
        "reporter-confirmation",
    ]
    for gate in gates:
        assert gate["kind"] in ("approval", "check")
        assert gate["validator"]["description"]
        assert gate["authority"] and gate["evidence"]
    waivable = [g["id"] for g in gates if "waiver" in g]
    assert waivable == ["review-approved", "reporter-confirmation"]
    working = [s for s in states.values() if not s.get("terminal")]
    for state in working:
        assert state["intent"]
        classes = {i["class"] for i in state["inputs"]}
        assert classes <= {"instruction", "reference", "working"}
    artifacts = {
        a["name"]
        for s in states.values()
        for a in s.get("artifacts", [])
        if a["direction"] == "produced"
    }
    assert artifacts == {"triage-note", "pull-request", "review-record"}


# --- journey 3: validate, serve per state ----------------------------------


@pytest.mark.req("PK-CONT-010", "PK-PROC-003", "PK-PROC-007")
def test_journey_3_validate_is_clean(example: Path) -> None:
    done = run("validate", "-o", "json", cwd=example)
    assert done.code == 0 and done.err == ""
    document = done.json
    assert document["diagnostics"] == []
    assert document["data"]["outcome"] == "valid"
    found = [
        (i["ref"]["kind"], i["ref"]["name"]) for i in document["data"]["items"]
    ]
    assert found == ITEMS
    for item in document["data"]["items"]:
        assert item["status"]["validation"]["outcome"] == "valid"
        assert item["status"]["uncommitted"] is False
    process = cli("validate", cwd=example)
    assert process.returncode == 0 and process.stderr == ""
    assert process.stdout.splitlines()[-1] == "outcome: valid"
    assert run("format", "--dry-run", cwd=example).out.splitlines()[-1] == (
        "  no changes"
    )


@pytest.mark.req("PK-PROC-005", "PK-CONT-001", "PK-CONT-013", "PK-CONT-015")
def test_journey_3_process_is_served_per_state(example: Path) -> None:
    def get(*argv: str) -> dict:
        done = run(
            "get", "proc", "ticket-handling", *argv, "-o", "json", cwd=example
        )
        assert done.code == 0 and done.err == "", done.err
        assert done.diagnostics == []
        return done.json["data"]

    authored = machine(example)

    summary = get("--level", "0")
    assert summary["disclosure"] == {"level": 0}
    assert set(summary["spec"]) == {
        "title", "summary", "triggers", "applicability", "version",
    }  # fmt: skip

    outline = get("--level", "1")
    assert outline == get()  # level 1 is the default of a single item
    assert outline["disclosure"]["level"] == 1
    assert outline["disclosure"]["index"] == [
        {"id": s["id"], "title": s["title"]} for s in authored["states"]
    ]
    served = outline["spec"]["stateMachine"]
    assert served["initial"] == "new"
    for state in served["states"]:
        assert set(state) == {"id", "title", "terminal"}
    assert [(t["from"], t["to"]) for t in served["transitions"]] == [
        (t["from"], t["to"]) for t in authored["transitions"]
    ]
    for move in served["transitions"]:
        assert set(move) <= {"from", "to", "title", "roles", "gates"}
        for gate in move.get("gates", []):
            assert set(gate) == {"id", "title"}
    text = json.dumps(outline["spec"]) + json.dumps(outline["disclosure"])
    for state in authored["states"]:
        for member in ("intent", "guidance", "description"):
            assert state.get(member, "\x00") not in text

    one = get("--section", "in-review")
    assert one["disclosure"]["level"] == 2
    assert set(one["spec"]) == set(summary["spec"])
    section = one["disclosure"]["section"]
    state = next(s for s in authored["states"] if s["id"] == "in-review")
    leaving = [t for t in authored["transitions"] if t["from"] == "in-review"]
    assert section == {**state, "transitions": leaving}
    assert [t["to"] for t in section["transitions"]] == [
        "in-progress",
        "resolved",
    ]
    gate = section["transitions"][1]["gates"][0]
    assert gate == {
        "id": "review-approved",
        "title": "Review approved",
        "description": "A second person approved the change.",
        "kind": "approval",
        "validator": {
            "description": "A reviewer who did not write the change "
            "approved the pull request (DOD-003).",
            "standard": "Standard/definition-of-done",
        },
        "authority": ["Role/reviewer"],
        "blocking": True,
        "evidence": [
            {
                "artifact": "review-record",
                "description": "Link to the approval on the pull request.",
            }
        ],
        "waiver": {"authority": ["Role/triager"]},
    }
    # Only the one state: the body of no other state is served with it.
    body = json.dumps(one["disclosure"])
    others = [s for s in authored["states"] if s["id"] != "in-review"]
    for other in others:
        for member in ("intent", "guidance", "description"):
            assert other.get(member, "\x00") not in body
    assert "triage-complete" not in body

    for state in authored["states"]:
        got = get("--level", "2", "--section", state["id"])
        assert got["disclosure"]["section"]["id"] == state["id"]

    missing = run(
        "get", "proc", "ticket-handling", "--section", "on-hold", "-o",
        "json", cwd=example,
    )  # fmt: skip
    assert missing.code == 2
    assert missing.codes == ["content-kinds.unknown-section"]
    assert missing.json["data"] is None


@pytest.mark.req("PK-STD-002", "PK-SKILL-002", "PK-DEC-005", "PK-CAT-001")
def test_other_kinds_are_served_by_level(example: Path) -> None:
    def data(*argv: str, command: str = "get") -> dict:
        done = run(command, *argv, "-o", "json", cwd=example)
        assert done.code == 0 and done.diagnostics == [], done.err
        return done.json["data"]

    matrix = data("std", "ticket-triage", "--section", "priority-matrix")
    assert matrix["disclosure"]["section"]["body"].startswith("| Severity |")
    assert "rules" not in matrix["spec"]
    skill = data("skill", "triage-ticket")
    assert skill["disclosure"]["body"].lstrip().startswith("# Triage a ticket")
    assert skill["disclosure"]["index"] == [
        {"path": "references/triage-note.md", "script": False}
    ]
    assert skill["spec"]["requiredMcpServers"] == ["MCPServer/issue-tracker"]
    note = data("dr", "closed-tickets-stay-closed", "--section", "notes")
    assert "TKT-004" in note["disclosure"]["section"]["body"]
    server = data("mcp", "issue-tracker")
    assert server["spec"]["authentication"]["mode"] == "oauth"
    described = data("proc", "ticket-handling", command="describe")
    references = described["item"]["status"]["references"]
    assert references and all(r["resolved"] for r in references)
    assert {
        "pointer": "/spec/decisions/0",
        "ref": "DecisionRecord/closed-tickets-stay-closed",
        "resolved": True,
    } in references


# --- journey 5: stdio, no instruction or skill files -----------------------


@pytest.mark.req(
    "PK-PROD-008", "PK-MCP-010", "PK-STD-005", "PK-MCP-082", "PK-MCP-084",
    "PK-PROC-005",
)  # fmt: skip
def test_journey_5_stdio_briefing_and_get_context(
    example: Path, client: Client
) -> None:
    assert not any((example / name).exists() for name in HARNESS_FILES)
    before = tree(example)
    head = git(example, "rev-parse", "HEAD").strip()

    result = client.initialize()
    briefing = result["instructions"]
    assert briefing.startswith("# processkit briefing\n")
    assert f"Revision: {head}\n" in briefing
    ground = read(example, GROUND_RULES)["spec"]
    assert ground["alwaysOn"] is True
    always = "\n".join(
        [
            "## Always-on rules",
            "",
            "### Ticket ground rules (Standard/root/ticket-ground-rules 1.0.0)",
            *(
                f"- {r['id']} {r['level']}: {r['text']}"
                for r in ground["rules"]
            ),
            "",
            "## Index",
        ]
    )
    assert always in briefing
    for line in (
        "- Standard/root/ticket-triage: Ticket triage - ",
        "- ProcessSpecification/root/ticket-handling: Ticket handling - ",
        "- Skill/root/triage-ticket: Triage a ticket - ",
        "- MCPServer/root/issue-tracker: Issue tracker - ",
    ):
        assert line in briefing
    # Rules that are not always on stay out of the briefing.
    assert "TRI-001" not in briefing and "DOD-001" not in briefing
    assert "Call get_context at the start of every task" in briefing

    triage = client.tool("get_context", task=TRIAGE_TASK)
    assert triage["isError"] is False
    document = triage["structuredContent"]
    assert document["diagnostics"] == []
    assert document["revision"] == {"commit": head, "uncommitted": False}
    assert names(document) == [
        "ticket-ground-rules",
        "ticket-triage",
        "ticket-handling",
        "triage-ticket",
        "issue-tracker",
    ]
    assert bases(document, "ticket-ground-rules") == [
        ("always-on", None),
        ("trigger", "ticket"),
    ]
    assert bases(document, "ticket-triage") == [("trigger", "triage ticket")]
    assert bases(document, "triage-ticket") == [("trigger", "triage ticket")]
    assert ("trigger", "triage ticket") in bases(document, "ticket-handling")
    for entry in document["data"]["items"]:
        assert entry["status"]["validation"]["outcome"] == "valid"
        assert entry["item"]["disclosure"] == {"level": 0}

    # The CLI returns the same data as the tool.
    same = run("get", "context", "--task", TRIAGE_TASK, "-o", "json",
               cwd=example)  # fmt: skip
    assert same.code == 0
    assert jcs.canonical_bytes(same.json["data"]) == jcs.canonical_bytes(
        document["data"]
    )

    # Level 1 is the working content: rules, outline, skill instructions.
    working = client.tool("get_context", task=TRIAGE_TASK, level=1)
    items = {
        e["ref"]["name"]: e["item"]
        for e in working["structuredContent"]["data"]["items"]
    }
    assert [r["id"] for r in items["ticket-triage"]["spec"]["rules"]] == [
        f"TRI-00{n}" for n in range(1, 7)
    ]
    assert "1. Read the ticket" in items["triage-ticket"]["disclosure"]["body"]
    outline = items["ticket-handling"]["spec"]["stateMachine"]
    assert [s["id"] for s in outline["states"]][:2] == ["new", "triaged"]

    # One state in full, over MCP, equals the CLI result.
    over_mcp = client.tool(
        "get", kind="ProcessSpecification", name="ticket-handling",
        level=2, section="new",
    )["structuredContent"]["data"]  # fmt: skip
    section = over_mcp["disclosure"]["section"]
    assert section["id"] == "new"
    assert [t["to"] for t in section["transitions"]] == ["triaged", "rejected"]
    assert section["transitions"][0]["gates"][0]["id"] == "triage-complete"
    over_cli = run(
        "get", "proc", "ticket-handling", "--section", "new", "-o", "json",
        cwd=example,
    ).json["data"]  # fmt: skip
    assert jcs.canonical_bytes(over_cli) == jcs.canonical_bytes(over_mcp)

    # An unrelated task gets the always-on rules and nothing else.
    unrelated = client.tool("get_context", task=UNRELATED_TASK)
    other = unrelated["structuredContent"]
    assert names(other) == ["ticket-ground-rules"]
    assert bases(other, "ticket-ground-rules") == [("always-on", None)]
    assert "triage-ticket" not in json.dumps(other["data"])

    # A profile filter keeps the support-only skill out for engineering.
    filtered = client.tool(
        "get_context", task=TRIAGE_TASK, profiles=["engineering"]
    )["structuredContent"]
    assert "triage-ticket" not in names(filtered)
    assert "definition-of-done" in names(filtered)
    excluded = filtered["data"]["excluded"]["items"]
    assert sorted(e["ref"]["name"] for e in excluded) == [
        "ticket-triage",
        "triage-ticket",
    ]

    code, _ = client.close()
    assert code == 0
    for line in client.lines:
        assert json.loads(line)["jsonrpc"] == "2.0"
    # The server is read-only: it left no file behind.
    assert tree(example) == before
    assert git(example, "status", "--porcelain") == ""


# --- journey 7: cache hit, byte-identical output, invalidation --------------


@pytest.mark.req("PK-MCP-032", "PK-MCP-033", "PK-MCP-086", "PK-MCP-012")
def test_journey_7_cache_hit_and_invalidation(
    example: Path, client: Client
) -> None:
    first_briefing = client.initialize()["instructions"]
    given = {"task": TRIAGE_TASK, "level": 1}
    first = client.tool("get_context", **given)
    second = client.tool("get_context", **given)
    # Byte-identical: the serialized text block and the structured result.
    assert first["content"][0]["text"].encode() == (
        second["content"][0]["text"].encode()
    )
    assert jcs.canonical_bytes(first) == jcs.canonical_bytes(second)
    old = first["structuredContent"]
    assert (
        second["structuredContent"]["data"]["cacheKey"]
        == (old["data"]["cacheKey"])
    )

    # Change one input: one rule text of one Standard, then commit.
    path = "context/standards/ticket-triage.json"
    standard = read(example, path)
    before = standard["spec"]["rules"][0]["text"]
    after = "Triage every new ticket within four working hours."
    assert before != after
    standard["spec"]["rules"][0]["text"] = after
    write(example, path, standard)
    commit(example, "tighten the triage deadline")

    third = client.tool("get_context", **given)["structuredContent"]
    assert third["generation"] != old["generation"]
    assert third["data"]["cacheKey"] != old["data"]["cacheKey"]
    assert third["revision"]["commit"] != old["revision"]["commit"]
    assert after in json.dumps(third) and before not in json.dumps(third)
    assert before in json.dumps(old)
    fourth = client.tool("get_context", **given)["structuredContent"]
    assert jcs.canonical_bytes(fourth) == jcs.canonical_bytes(third)

    code, err = client.close()
    assert code == 0
    records = [json.loads(line) for line in err.splitlines()]
    cache = [
        (r["event"].rsplit(".", 1)[-1], r["fields"]["cacheKey"])
        for r in records
        if "cache" in r["event"]
    ]
    assert cache == [
        ("cache-miss", old["data"]["cacheKey"]),
        ("cache-hit", old["data"]["cacheKey"]),
        ("cache-miss", third["data"]["cacheKey"]),
        ("cache-hit", third["data"]["cacheKey"]),
    ]

    # A new connection on the changed revision: the briefing differs in
    # the commit only, and the same request gives the same bytes.
    again = Client(example, "--stdio")
    try:
        briefing = again.initialize()["instructions"]
        repeat = again.tool("get_context", **given)["structuredContent"]
    finally:
        again.kill()
    head = git(example, "rev-parse", "HEAD").strip()
    assert briefing == first_briefing.replace(old["revision"]["commit"], head)
    assert jcs.canonical_bytes(repeat) == jcs.canonical_bytes(third)


# --- negative proofs --------------------------------------------------------


def invalid(root: Path) -> Run:
    done = run("validate", "-o", "json", cwd=root)
    assert done.code == 1
    assert done.json["data"]["outcome"] == "invalid"
    return done


def where(done: Run) -> list[tuple[str, str, str, str]]:
    return [
        (d["code"], d["file"], d["pointer"], d["constraint"])
        for d in done.diagnostics
    ]


@pytest.mark.req("PK-PROC-007")
def test_broken_transition_to_an_undeclared_state(example: Path) -> None:
    document = read(example, PROCESS)
    document["spec"]["stateMachine"]["transitions"][0]["to"] = "accepted"
    write(example, PROCESS, document)
    commit(example)
    assert where(invalid(example)) == [
        (
            "content-kinds.process-unknown-state",
            PROCESS,
            "/spec/stateMachine/transitions/0/to",
            "PK-PROC-007",
        )
    ]


@pytest.mark.req("PK-PROC-012")
def test_broken_gate_evidence_artifact_no_state_declares(
    example: Path,
) -> None:
    document = read(example, PROCESS)
    moves = document["spec"]["stateMachine"]["transitions"]
    gate = next(t for t in moves if t["to"] == "resolved")["gates"][0]
    gate["evidence"][0]["artifact"] = "test-report"
    write(example, PROCESS, document)
    commit(example)
    assert where(invalid(example)) == [
        (
            "content-kinds.process-unknown-artifact",
            PROCESS,
            "/spec/stateMachine/transitions/5/gates/0/evidence/0/artifact",
            "PK-PROC-012",
        )
    ]


@pytest.mark.req("PK-PROC-003", "PK-CONT-011", "PK-CONT-018")
def test_broken_reference_to_a_missing_role(example: Path) -> None:
    git(example, "rm", "-q", "context/ontology/roles/reviewer.json")
    commit(example)
    done = invalid(example)
    assert where(done) == [
        (
            "ontology.unresolved-reference",
            PROCESS,
            f"/spec/stateMachine/transitions/{pointer}",
            "PK-MODEL-023",
        )
        for pointer in ("4/roles/0", "5/gates/0/authority/0", "5/roles/0")
    ]
    outcomes = {
        i["ref"]["name"]: i["status"]["validation"]["outcome"]
        for i in done.json["data"]["items"]
    }
    assert outcomes.pop("ticket-handling") == "invalid"
    assert set(outcomes.values()) == {"valid"}

    # The invalid process is not served as valid; the rest stays available.
    got = run("get", "proc", "ticket-handling", "-o", "json", cwd=example)
    served = got.json["data"]
    assert "spec" not in served
    assert served["status"]["validation"]["outcome"] == "invalid"
    made = Client(example, "--stdio")
    try:
        made.initialize()
        context = made.tool("get_context", task=TRIAGE_TASK, level=1)
        document = context["structuredContent"]
        # An invalid item is matched by its labels only (its spec is not
        # trusted): the label process=ticket-handling matches this task.
        labelled = made.tool(
            "get_context", task="ticket handling: " + TRIAGE_TASK, level=1
        )["structuredContent"]
    finally:
        made.kill()
    assert "stateMachine" not in json.dumps(document["data"])
    assert "stateMachine" not in json.dumps(labelled["data"])
    broken = next(
        e for e in labelled["data"]["items"]
        if e["ref"]["name"] == "ticket-handling"
    )  # fmt: skip
    assert "spec" not in broken["item"]
    assert broken["status"]["validation"]["outcome"] == "invalid"
    assert broken["trust"] == "reference"
    entries = {e["ref"]["name"]: e for e in document["data"]["items"]}
    assert entries["triage-ticket"]["status"]["validation"]["outcome"] == (
        "valid"
    )
    assert "rules" in entries["ticket-triage"]["item"]["spec"]


def instance_free(example: Path, marker: str = "tkt-1") -> None:
    """No surface of the CLI or the server shows the stored instance."""
    for argv in (
        ("get", "proc", "-o", "json"),
        ("get", "context", "--task", "ticket login fails tkt-1", "-o", "json"),
        ("get", "context", "--level", "1", "--task", "ticket", "-o", "json"),
    ):
        done = run(*argv, cwd=example)
        assert done.code == 0, done.err
        assert marker not in json.dumps(done.json["data"])
    kind = run("get", "workitem", "tkt-1", "-o", "json", cwd=example)
    assert kind.code == 2 and kind.codes == ["content-kinds.unknown-kind"]
    made = Client(example, "--stdio")
    try:
        briefing = made.initialize()["instructions"]
        listed = made.tool("list", kind="ProcessSpecification")
        refused = made.tool("list", kind="WorkItem")
        absent = made.tool("get", kind="ProcessSpecification", name="tkt-1")
        context = made.tool("get_context", task="ticket login fails tkt-1")
        resources = made.request("resources/list")["result"]["resources"]
        prompts = made.request("prompts/list")["result"]["prompts"]
        tools = made.request("tools/list")["result"]["tools"]
    finally:
        made.kill()
    assert marker not in briefing
    assert names(listed["structuredContent"]) == ["ticket-handling"]
    assert refused["isError"] is True
    assert [d["code"] for d in refused["structuredContent"]["diagnostics"]] == [
        "content-kinds.unknown-kind"
    ]
    assert absent["isError"] is True
    assert [d["code"] for d in absent["structuredContent"]["diagnostics"]] == [
        "mcp-context-serving.item-not-found"
    ]
    assert marker not in json.dumps(context["structuredContent"]["data"])
    assert marker not in json.dumps(resources) + json.dumps(prompts)
    # No tool creates, advances, or records a ticket or a gate outcome.
    assert [t["name"] for t in tools] == [
        "get_context", "list", "get", "explain", "validate", "ontology",
    ]  # fmt: skip


@pytest.mark.req("PK-MODEL-003", "PK-PROC-004", "PK-PROD-020", "PK-PROD-021")
def test_instance_stored_as_content_is_rejected_and_never_served(
    example: Path,
) -> None:
    # A ticket at a declared location: rejected, the rest stays valid.
    path = "context/processes/tkt-1.json"
    write(example, path, WORK_ITEM)
    commit(example)
    done = invalid(example)
    assert where(done) == [
        ("ontology.instance-kind", path, "/kind", "PK-MODEL-003")
    ]
    # The validation report names the rejected file; every item is valid.
    outcomes = {
        (i["ref"]["kind"], i["ref"]["name"]): i["status"]["validation"][
            "outcome"
        ]
        for i in done.json["data"]["items"]
    }
    assert outcomes.pop(("WorkItem", "tkt-1")) == "invalid"
    assert outcomes == dict.fromkeys(ITEMS, "valid")
    instance_free(example)

    # The same draft, passed as input: rejected, nothing is written.
    before = tree(example)
    draft = run(
        "validate", "-f", "-", "-o", "json", cwd=example,
        stdin=json.dumps(WORK_ITEM),
    )  # fmt: skip
    assert draft.code == 1 and draft.codes == ["ontology.instance-kind"]
    assert tree(example) == before


@pytest.mark.req("PK-STORE-002", "PK-STORE-047", "PK-PROC-004")
def test_instance_outside_the_declared_locations_is_never_read(
    example: Path,
) -> None:
    # processkit does not scan undeclared paths: the file is no content.
    path = "context/workitems/tkt-1.json"
    write(example, path, WORK_ITEM)
    commit(example)
    whole = run("validate", "-o", "json", cwd=example)
    assert whole.code == 0 and whole.diagnostics == []
    assert [
        (i["ref"]["kind"], i["ref"]["name"])
        for i in whole.json["data"]["items"]
    ] == ITEMS
    named = run("validate", "-f", path, "-o", "json", cwd=example)
    assert named.code == 2 and named.codes == ["storage.undeclared-path"]
    instance_free(example)
