"""The user guide under ``docs/guide`` against the program.

The commands of the quick start and of the release journeys 1, 2, 3, 5,
and 7 run here, and every code and key line that the pages quote must
occur both in the page and in the real output. The CLI runs in process;
the MCP server runs as the real stdio process. This is source-tree
evidence: it does not replace a run from release artifacts.
"""

from __future__ import annotations

import io
import json
import os
import re
import shutil
from pathlib import Path

import pytest

from fakes.gitrepo import git
from fakes.mcpclient import REPO, Client
from processkit.cli.main import main

GUIDE = REPO / "docs" / "guide"
README = REPO / "README.md"
EXAMPLE = REPO / "examples" / "ticket-handling"
PROCESS = "context/processes/ticket-handling.json"
TASK = "write a commit message"
TRIAGE = "triage a new ticket"
HARNESS_FILES = ("AGENTS.md", "CLAUDE.md", ".claude", ".codex", ".mcp.json")


class Run:
    def __init__(self, code: int, out: str, err: str) -> None:
        self.code, self.out, self.err = code, out, err

    @property
    def lines(self) -> list[str]:
        return self.out.splitlines()

    @property
    def json(self) -> dict:
        return json.loads(self.out)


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


def page(name: str) -> str:
    return (GUIDE / name).read_text("utf-8")


def section(text: str, heading: str) -> str:
    """The part of a page from the heading that starts with ``heading``
    to the next heading of the same or a higher level. Lines inside
    code fences are not headings."""
    depth = len(heading.split(" ", 1)[0])
    kept: list[str] = []
    fenced = False
    for line in text.splitlines(keepends=True):
        if line.startswith("```"):
            fenced = not fenced
        marks = len(line) - len(line.lstrip("#"))
        is_heading = not fenced and 0 < marks and line[marks : marks + 1] == " "
        if kept and is_heading and marks <= depth:
            break
        if kept or (is_heading and line.startswith(heading)):
            kept.append(line)
    assert kept, f"no section starts with {heading!r}"
    return "".join(kept)


def fences(text: str, language: str) -> list[str]:
    """The bodies of the fenced blocks of one language."""
    return re.findall(rf"^```{language}\n(.*?)^```$", text, re.M | re.S)


def quoted(text: str, *lines: str) -> None:
    """Every line is quoted on the page."""
    for line in lines:
        assert line in text, f"the page does not quote: {line!r}"


def shown(text: str, output: str, *lines: str) -> None:
    """Every line is quoted on the page and occurs in the output."""
    quoted(text, *lines)
    for line in lines:
        assert line in output, f"the output lacks: {line!r}"


def commit(root: Path, message: str = "change") -> None:
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", message)


def tree(root: Path) -> dict[str, bytes]:
    return {
        str(path.relative_to(root)): path.read_bytes()
        for path in sorted(root.rglob("*"))
        if path.is_file() and ".git" not in path.relative_to(root).parts
    }


def rows(document: dict) -> list[tuple[str, str, list[str]]]:
    """(reference, trust, bases) of the entries of a context result."""
    out = []
    for entry in document["data"]["items"]:
        ref = entry["ref"]
        bases = [
            " ".join(filter(None, (b["type"], b.get("value"))))
            for b in entry["basis"]
        ]
        name = f"{ref['kind']}/{ref['namespace']}/{ref['name']}"
        out.append((name, entry["trust"], bases))
    return out


@pytest.fixture()
def empty(git_env: Path) -> Path:
    """An empty Git repository, as the quick start begins."""
    root = git_env / "demo"
    root.mkdir()
    git(root, "init", "-q", "-b", "main")
    return root


@pytest.fixture()
def started(empty: Path) -> Path:
    """The repository at the end of step 3 of the quick start."""
    assert run("init", "--governing", "--yes", cwd=empty).code == 0
    assert run("create", "standard", "commit-messages", cwd=empty).code == 0
    document = next(
        block
        for block in fences(page("quick-start.md"), "json")
        if '"commit-messages"' in block and '"rules"' in block
    )
    target = empty / "context" / "standards" / "commit-messages.json"
    target.write_text(document, encoding="utf-8")
    commit(empty, "Add the commit-messages standard")
    return empty


@pytest.fixture()
def example(git_env: Path) -> Path:
    """The worked example, committed in a repository of its own."""
    root = git_env / "ticket-handling"
    shutil.copytree(EXAMPLE, root)
    git(root, "init", "-q", "-b", "main")
    commit(root, "ticket-handling example")
    return root


# --- quick start -----------------------------------------------------------


def test_quick_start_steps_1_to_4(empty: Path) -> None:
    text = page("quick-start.md")
    dry = run("init", "--governing", "--dry-run", cwd=empty)
    assert dry.code == 0 and tree(empty) == {}
    shown(text, dry.out, "  create .gitignore", "  create processkit.toml")
    done = run("init", "--governing", "--yes", cwd=empty)
    assert done.code == 0
    shown(text, done.out, "create .gitignore", "create processkit.toml")
    assert "Plan for init in" in done.err and "Plan for init in" in text
    toml = (empty / "processkit.toml").read_text("utf-8")
    assert "schema-version = 1" in toml and '"context"' in toml
    assert "/.processkit/" in (empty / ".gitignore").read_text("utf-8")

    made = run("create", "standard", "commit-messages", cwd=empty)
    assert made.code == 0
    shown(text, made.out, "create context/standards/commit-messages.json")
    assert run("validate", cwd=empty).code == 0  # the template is valid

    document = next(
        block for block in fences(text, "json") if '"rules"' in block
    )
    path = empty / "context" / "standards" / "commit-messages.json"
    path.write_text(document, encoding="utf-8")
    valid = run("validate", cwd=empty)
    assert valid.code == 0 and valid.err == ""
    shown(
        text,
        valid.out,
        "valid Standard/root/commit-messages",
        "outcome: valid",
    )
    # The page shows the item in the deterministic serialization.
    assert run("format", "--dry-run", cwd=empty).out.endswith("no changes\n")

    commit(empty, "Add the commit-messages standard")
    listed = run("get", "standards", cwd=empty)
    shown(
        text,
        listed.out,
        "NAME             NAMESPACE  KIND      VALID  TITLE",
        "commit-messages  root       Standard  valid  Commit messages",
    )
    context = run("get", "context", "--task", TASK, cwd=empty)
    shown(
        text,
        context.out,
        "commit-messages  root       Standard  instruction  "
        "trigger commit, trigger commit message",
    )
    other = run("get", "context", "--task", "update the roadmap", cwd=empty)
    assert other.code == 0
    assert other.lines == ["NAME  NAMESPACE  KIND  TRUST  BASIS"]
    quoted(text, other.lines[0], 'get context --task "update the roadmap"')


def test_quick_start_step_5_serves_the_standard_over_stdio(
    started: Path,
) -> None:
    text = section(page("quick-start.md"), "## 5. Serve it over stdio")
    requests = [
        line.strip().rstrip("\\").strip().strip("'")
        for line in fences(text, "sh")[0].splitlines()
        if line.strip().startswith("'{")
    ]
    assert [json.loads(r)["method"] for r in requests] == [
        "initialize",
        "tools/call",
    ]
    client = Client(started, "--stdio")
    try:
        for request in requests:
            client.send(request.encode())
        first, second = client.read(), client.read()
        code, err = client.close()
    finally:
        client.kill()
    assert code == 0 and err == ""
    briefing = first["result"]["instructions"]
    shown(
        text,
        briefing,
        "# processkit briefing",
        "## Always-on rules\n\n(none)",
        "- Standard/root/commit-messages: Commit messages - How to write "
        "commit messages in this organization.",
        "Call get_context at the start of every task",
    )
    result = second["result"]
    assert result["isError"] is False
    assert set(result) == {"content", "structuredContent", "isError"}
    document = result["structuredContent"]
    outline = json.loads(next(b for b in fences(text, "json") if '"tool"' in b))
    for member in ("apiVersion", "tool", "diagnostics"):
        assert document[member] == outline[member]
    assert set(document) == set(outline)
    assert set(document["data"]) == set(outline["data"])
    assert document["data"]["level"] == outline["data"]["level"] == 0
    assert document["revision"]["uncommitted"] is False
    entry, expected = document["data"]["items"][0], outline["data"]["items"][0]
    for member in ("ref", "uri", "trust", "basis"):
        assert entry[member] == expected[member]
    assert {"item", "status"} <= set(entry)


# --- journey 1 -------------------------------------------------------------


def test_journey_1_initialize_an_empty_governing_repository(
    empty: Path,
) -> None:
    text = section(page("journeys.md"), "## 1. Install a release and")
    version = run("version", cwd=empty)
    assert version.code == 0
    for key in ("release: ", "sourceCommit: "):
        assert key in version.out and key in text
    done = run("init", "--governing", "--yes", cwd=empty)
    assert done.code == 0
    shown(text, done.out, "create .gitignore", "create processkit.toml")
    block = (empty / ".gitignore").read_text("utf-8")
    shown(
        text,
        block,
        "# BEGIN processkit (managed block; do not edit)",
        "/.processkit/",
        "# END processkit",
    )
    assert (empty / "context").is_dir()
    valid = run("validate", cwd=empty)
    assert valid.code == 0 and valid.out == "outcome: valid\n"
    again = run("init", "--governing", "--yes", cwd=empty)
    assert again.code == 4
    shown(text, again.err, "cli.already-initialized")


def test_journey_1_both_init_forms_write_the_same_files(
    git_env: Path,
) -> None:
    quoted(page("journeys.md"), "write the same two files")
    trees = []
    for flag in ("--governing", "--project"):
        root = git_env / flag.strip("-")
        root.mkdir()
        git(root, "init", "-q", "-b", "main")
        assert run("init", flag, "--yes", cwd=root).code == 0
        trees.append(tree(root))
    assert trees[0] == trees[1] and len(trees[0]) == 2


# --- journey 2 -------------------------------------------------------------


def test_journey_2_create_from_templates_and_validate(empty: Path) -> None:
    text = section(page("journeys.md"), "## 2. Create a Standard, a Skill,")
    assert run("init", "--governing", "--yes", cwd=empty).code == 0
    commands = [
        line.split()[1:]
        for line in fences(text, "sh")[0].splitlines()
        if line.startswith("processkit create ")
    ]
    assert len(commands) == 3
    created = ""
    for argv in commands:
        done = run(*argv, cwd=empty)
        assert done.code == 0, done.err
        created += done.out
    shown(
        text,
        created,
        "create context/standards/git-branching.json",
        "create context/skills/triage-ticket/SKILL.md",
        "create context/skills/triage-ticket/skill.json",
        "create context/mcp-servers/issue-tracker.json",
    )
    valid = run("validate", cwd=empty)
    assert valid.code == 0 and valid.err == ""
    shown(
        text,
        valid.out,
        "valid Standard/root/git-branching\n"
        "valid Skill/root/triage-ticket\n"
        "valid MCPServer/root/issue-tracker\n"
        "outcome: valid",
    )
    for kind in ("proc", "dr"):
        assert run("create", kind, f"an-{kind}", cwd=empty).code == 0
    for kind in ("role", "container", "binding"):
        refused = run("create", kind, "a-name", cwd=empty)
        assert refused.code == 2
        shown(text, refused.err, "content-kinds.no-template")


# --- journey 3 -------------------------------------------------------------


def test_journey_3_validate_and_serve_the_process_per_state(
    example: Path,
) -> None:
    text = section(page("journeys.md"), "## 3. Define a ticket-handling")
    valid = run("validate", cwd=example)
    assert valid.code == 0 and valid.err == ""
    expected = next(b for b in fences(text, "text") if "outcome: valid" in b)
    assert valid.out == expected

    listed = run("get", "processspecifications", cwd=example)
    shown(
        text,
        listed.out,
        "ticket-handling  root       ProcessSpecification  valid  "
        "Ticket handling",
    )
    for argv in (
        ("get", "proc", "ticket-handling", "--level", "0"),
        ("get", "proc", "ticket-handling"),
    ):
        assert " ".join(("processkit", *argv)) in text
        assert run(*argv, cwd=example).code == 0
    state = run(
        "get", "proc", "ticket-handling", "--section", "new", cwd=example
    )
    assert state.code == 0
    quoted_lines = [
        line
        for line in next(
            b for b in fences(text, "text") if '"level": 2' in b
        ).splitlines()
        if line.strip() != "..."
    ]
    for line in quoted_lines:
        assert line in state.lines, line
    document = run(
        "get", "proc", "ticket-handling", "--section", "new", "-o", "json",
        cwd=example,
    ).json["data"]  # fmt: skip
    chosen = document["disclosure"]["section"]
    assert chosen["id"] == "new"
    assert {t["from"] for t in chosen["transitions"]} == {"new"}
    machine = json.loads((example / PROCESS).read_text("utf-8"))["spec"][
        "stateMachine"
    ]
    for other in machine["states"]:
        if other["id"] != "new":
            for member in ("intent", "description", "guidance"):
                assert other.get(member, "\0") not in state.out
    assert len(document["status"]["references"]) == 36
    quoted(text, "(36 entries here)")


def test_journey_3_rejects_a_broken_process_and_a_stored_ticket(
    example: Path,
) -> None:
    text = section(page("journeys.md"), "## 3. Define a ticket-handling")
    path = example / PROCESS
    document = json.loads(path.read_text("utf-8"))
    document["spec"]["stateMachine"]["transitions"][0]["to"] = "accepted"
    path.write_text(json.dumps(document, indent=2, sort_keys=True) + "\n")
    broken = run("validate", cwd=example)
    assert broken.code == 1
    shown(
        text,
        broken.err,
        "content-kinds.process-unknown-state",
        "  at: context/processes/ticket-handling.json "
        "/spec/stateMachine/transitions/0/to",
        "  constraint: PK-PROC-007",
    )
    git(example, "checkout", "-q", ".")
    ticket = {
        "apiVersion": "processkit.projectious.work/v1",
        "kind": "WorkItem",
        "metadata": {"name": "tkt-1"},
        "spec": {"title": "Login fails"},
    }
    (example / "context/processes/tkt-1.json").write_text(json.dumps(ticket))
    stored = run("validate", cwd=example)
    assert stored.code == 1
    shown(text, stored.err, "ontology.instance-kind")
    in_place = run("validate", cwd=EXAMPLE)
    assert in_place.code == 3
    shown(text, in_place.err, "storage.not-a-working-copy")


# --- journey 5 -------------------------------------------------------------


def test_journey_5_stdio_briefing_and_context_without_harness_files(
    example: Path,
) -> None:
    text = section(page("journeys.md"), "## 5. Connect a harness over stdio")
    assert not any((example / name).exists() for name in HARNESS_FILES)
    before = tree(example)
    client = Client(example, "--stdio")
    try:
        briefing = client.initialize()["instructions"]
        triage = client.tool("get_context", task=TRIAGE)
        unrelated = client.tool("get_context", task="update the release notes")
        state = client.tool(
            "get",
            kind="ProcessSpecification",
            name="ticket-handling",
            level=2,
            section="new",
        )
        code, _ = client.close()
    finally:
        client.kill()
    assert code == 0
    assert tree(example) == before
    assert git(example, "status", "--porcelain") == ""

    assert len(briefing.encode()) == 2130
    quoted(text, "(2130 bytes;")
    rules = [line for line in briefing.splitlines() if line.startswith("- TKT")]
    assert len(rules) == 5
    shown(text, briefing, *rules)
    shown(
        text,
        briefing,
        "### Ticket ground rules (Standard/root/ticket-ground-rules 1.0.0)",
        "## Start of a task",
    )
    for line in briefing.splitlines():
        if line.startswith("- ") and not line.startswith("- TKT"):
            head = line.split(" - ", 1)[0]  # reference and title
            assert f"{head} - ..." in text, head

    assert triage["isError"] is False and unrelated["isError"] is False
    cli = run("get", "context", "--task", TRIAGE, cwd=example)
    table = next(
        b for b in fences(text, "text") if "triage-ticket        root" in b
    )
    assert cli.out == table
    document = run(
        "get", "context", "--task", TRIAGE, "-o", "json", cwd=example
    )
    served = triage["structuredContent"]
    assert served["data"] == document.json["data"]  # CLI and MCP agree
    assert rows(served) == [
        (
            "Standard/root/ticket-ground-rules",
            "instruction",
            ["always-on", "trigger ticket"],
        ),
        (
            "Standard/root/ticket-triage",
            "instruction",
            ["trigger triage ticket"],
        ),
        (
            "ProcessSpecification/root/ticket-handling",
            "instruction",
            ["trigger ticket", "trigger triage ticket"],
        ),
        ("Skill/root/triage-ticket", "instruction", ["trigger triage ticket"]),
        ("MCPServer/root/issue-tracker", "reference", ["trigger ticket"]),
    ]
    assert rows(unrelated["structuredContent"]) == [
        ("Standard/root/ticket-ground-rules", "instruction", ["always-on"])
    ]
    only = run(
        "get", "context", "--task", "update the release notes", cwd=example
    )
    assert only.out == next(
        b
        for b in fences(text, "text")
        if b.count("\n") == 2 and "always-on\n" in b
    )
    chosen = state["structuredContent"]["data"]["disclosure"]["section"]
    assert sorted(t["to"] for t in chosen["transitions"]) == [
        "rejected",
        "triaged",
    ]
    quoted(text, "(to `triaged` and to `rejected`)")


# --- journey 7 -------------------------------------------------------------


def test_journey_7_cache_hit_and_invalidation(started: Path) -> None:
    text = section(page("journeys.md"), "## 7. Repeat a request and")
    old = "Write every commit message as a Conventional Commit."
    new = (
        "Write every commit message as a Conventional Commit in the "
        "imperative mood."
    )
    quoted(text, old, new)
    arguments = {"task": TASK, "level": 1}
    client = Client(started, "--stdio", "--log-level", "info")
    try:
        client.initialize()
        results = [client.tool("get_context", **arguments) for _ in range(2)]
        path = started / "context" / "standards" / "commit-messages.json"
        path.write_text(path.read_text("utf-8").replace(old, new), "utf-8")
        commit(started, "Tighten CM-001")
        results.append(client.tool("get_context", **arguments))
        code, err = client.close()
    finally:
        client.kill()
    assert code == 0
    first, second, third = (r["structuredContent"] for r in results)
    assert results[0] == results[1]
    raw = [line.split(b'"result"', 1)[1] for line in client.lines[1:4]]
    assert raw[0] == raw[1] != raw[2]  # byte-identical, then different
    for member in ("generation", "revision"):
        assert first[member] == second[member] != third[member]
    keys = [d["data"]["cacheKey"] for d in (first, second, third)]
    assert keys[0] == keys[1] != keys[2]

    def rule(document: dict) -> str:
        return document["data"]["items"][0]["item"]["spec"]["rules"][0]["text"]

    assert (rule(first), rule(second), rule(third)) == (old, old, new)
    records = [json.loads(line) for line in err.splitlines() if line[:1] == "{"]
    events = [
        (r["event"], r["fields"]["cacheKey"])
        for r in records
        if r["event"].startswith("mcp-context-serving.cache-")
    ]
    assert events == [
        ("mcp-context-serving.cache-miss", keys[0]),
        ("mcp-context-serving.cache-hit", keys[0]),
        ("mcp-context-serving.cache-miss", keys[2]),
    ]
    quoted(
        text,
        '"event": "mcp-context-serving.cache-miss"',
        '"event": "mcp-context-serving.cache-hit"',
        '"message": "get_context answered from the cache"',
        '"message": "get_context answered by assembly"',
    )
    messages = {r["message"] for r in records}
    assert "get_context answered from the cache" in messages
    assert "get_context answered by assembly" in messages
    # A new process computes the same key for the same input.
    cli = run("get", "context", "--task", TASK, "--level", "1", "-o", "json",
              cwd=started)  # fmt: skip
    assert cli.json["data"]["cacheKey"] == keys[2]
    quoted(text, "computes the same key")


def test_journey_7_shell_form_of_the_page(started: Path) -> None:
    text = section(page("journeys.md"), "## 7. Repeat a request and")
    script = next(b for b in fences(text, "sh") if "REQUEST=" in b)
    template = re.search(r"REQUEST='(.*)\\n'", script).group(1)
    first = re.search(r"printf '%s\\n' '(.*)'", script).group(1)
    assert json.loads(first)["method"] == "initialize"
    client = Client(started, "--stdio", "--log-level", "info")
    try:
        client.send(first.encode())
        client.read()
        for number in (1, 2):
            client.send((template % number).encode())
            client.read()
        code, err = client.close()
    finally:
        client.kill()
    assert code == 0
    events = [
        json.loads(line)["event"].rsplit(".", 1)[1]
        for line in err.splitlines()
        if line[:1] == "{"
    ]
    assert events == ["cache-miss", "cache-hit"]


# --- known limitations that the pages state --------------------------------


def test_authoring_sentence_triggers_validate_and_do_not_match(
    example: Path,
) -> None:
    text = section(page("authoring.md"), "## Triggers are word sets")
    triggers = [
        "Working on a ticket from the issue tracker",
        "Triaging or closing a ticket",
    ]
    quoted(text, *(f'`"{trigger}"`' for trigger in triggers))
    path = example / PROCESS
    document = json.loads(path.read_text("utf-8"))
    document["spec"]["triggers"] = triggers
    path.write_text(json.dumps(document, indent=2, sort_keys=True) + "\n")
    assert run("validate", cwd=example).code == 0

    def context(task: str) -> Run:
        quoted(text, f'--task "{task}"')
        return run(
            "get", "context", "--task", task, "--kind",
            "ProcessSpecification", cwd=example,
        )  # fmt: skip

    for task in ("triage a new ticket", "close the ticket"):
        assert context(task).lines == ["NAME  NAMESPACE  KIND  TRUST  BASIS"]
    matched = context("I am working on a ticket from the issue tracker")
    shown(
        text,
        matched.out,
        "ticket-handling  root       ProcessSpecification  instruction  "
        "trigger Working on a ticket from the issue tracker",
    )
    plural = run(
        "get", "context", "--task", "working on tickets from the issue tracker",
        "--kind", "ProcessSpecification", cwd=example,
    )  # fmt: skip
    assert len(plural.lines) == 1  # no stemming
    quoted(text, "`ticket` does not match `tickets`")


def test_authoring_paths_and_templates_behave_as_the_page_says(
    example: Path,
) -> None:
    text = page("authoring.md")
    stray = example / "context" / "workitems" / "tkt-1.json"
    stray.parent.mkdir()
    stray.write_text('{"kind": "WorkItem"}\n', encoding="utf-8")
    silent = run("validate", cwd=example)
    assert silent.code == 0 and silent.err == ""
    named = run("validate", "-f", "context/workitems/tkt-1.json", cwd=example)
    assert named.code == 2
    shown(text, named.err, "storage.undeclared-path")
    shutil.rmtree(stray.parent)

    as_kind = run(
        "validate", "context/standards/ticket-triage.json", cwd=example
    )
    assert as_kind.code == 2
    shown(text, as_kind.err, "content-kinds.unknown-kind")
    by_file = run(
        "validate", "-f", "context/standards/ticket-triage.json", cwd=example
    )
    assert by_file.code == 0

    refused = run("create", "role", "triager", cwd=example)
    assert refused.code == 2
    shown(text, refused.err, "content-kinds.no-template")
    role = next(b for b in fences(text, "json") if '"kind": "Role"' in b)
    target = example / "context" / "ontology" / "roles" / "reviewer.json"
    target.write_text(role, encoding="utf-8")
    hand = run("validate", "role", "reviewer", cwd=example)
    assert hand.code == 0
    shown(text, hand.out, "valid Role/root/reviewer")

    missing = run("create", "standard", "a-rule", "-n", "nowhere", cwd=example)
    assert missing.code == 1
    shown(text, missing.err, "ontology.unknown-namespace")

    draft = json.loads(
        (example / "context/standards/ticket-triage.json").read_text("utf-8")
    )
    draft["spec"]["rules"][0]["level"] = "ALWAYS"
    wrong = run("validate", "-f", "-", cwd=example, stdin=json.dumps(draft))
    assert wrong.code == 1
    shown(
        text,
        wrong.err,
        "content-kinds.schema-violation",
        "standard.schema.json#/$defs/level/enum",
    )


def test_authoring_hand_written_access_content_is_valid(empty: Path) -> None:
    text = section(page("authoring.md"), "## Roles, Containers, and Bindings")
    assert run("init", "--governing", "--yes", cwd=empty).code == 0
    blocks = fences(text, "json")
    container = next(b for b in blocks if '"kind": "Container"' in b)
    binding = next(b for b in blocks if '"kind": "Binding"' in b)
    rules = next(b for b in blocks if b.startswith('"access"'))
    role = {
        "apiVersion": "processkit.projectious.work/v1",
        "kind": "Role",
        "metadata": {"name": "standards-reader"},
        "spec": {
            "responsibilities": ["Reads the Standards of a Container."],
            **json.loads("{" + rules + "}"),
        },
    }
    base = empty / "context" / "ontology"
    for directory, name, body in (
        ("containers", "engineering", container),
        ("bindings", "engineering-reads-standards", binding),
        ("roles", "standards-reader", json.dumps(role, indent=2)),
    ):
        (base / directory).mkdir(parents=True)
        (base / directory / f"{name}.json").write_text(body, encoding="utf-8")
    valid = run("validate", cwd=empty)
    assert valid.code == 0, valid.err
    assert valid.lines == [
        "valid Container/root/engineering",
        "valid Role/root/standards-reader",
        "valid Binding/root/engineering-reads-standards",
        "outcome: valid",
    ]


def test_an_invalid_item_leaves_the_context_and_shows_in_health(
    example: Path,
) -> None:
    text = section(page("authoring.md"), "### What an invalid item does")
    (example / "context/ontology/roles/reviewer.json").unlink()
    commit(example, "remove the reviewer Role")
    invalid = run("validate", cwd=example)
    assert invalid.code == 1
    assert invalid.err.count("ontology.unresolved-reference") == 3
    assert "invalid ProcessSpecification/root/ticket-handling" in invalid.out
    quoted(text, "three references", "four entries instead of five")
    client = Client(example, "--stdio")
    try:
        briefing = client.initialize()["instructions"]
        context = client.tool("get_context", task=TRIAGE)
        health = client.request("resources/read", {"uri": "processkit:health"})
        code, _ = client.close()
    finally:
        client.kill()
    assert code == 0
    assert "ProcessSpecification" not in briefing
    document = context["structuredContent"]
    assert context["isError"] is False and document["diagnostics"] == []
    assert len(document["data"]["items"]) == 4
    report = json.loads(health["result"]["contents"][0]["text"])
    assert report == json.loads(
        next(b for b in fences(text, "json") if '"checks"' in b)
    )
    by_label = run("get", "context", "--task", "ticket handling", cwd=example)
    assert (
        "ticket-handling             root       ProcessSpecification  "
        "reference" in by_label.out
    )


def test_install_page_matches_the_program(empty: Path) -> None:
    text = page("install.md")
    version = run("version", cwd=empty)
    keys = [line.split(":")[0] for line in version.lines if ": " in line]
    block = next(b for b in fences(text, "text") if b.startswith("release:"))
    assert [line.split(":")[0] for line in block.splitlines()] == keys[:8]
    # A source tree has no build stamp; the page says what that looks like.
    shown(
        text,
        version.out,
        "note: unstamped source tree; sourceCommit is a placeholder",
    )
    data = REPO / "src" / "processkit" / "_data"
    where = section(text, "## Where the release data is")
    listed = re.search(r"It holds (.*?)\.\n", where, re.S).group(1)
    for name in re.findall(r"`([^`]+)`", listed):
        assert (data / name.rstrip("/")).exists(), name


# --- repository landing page ------------------------------------------------


def test_readme_states_the_support_status_before_anything_else() -> None:
    text = README.read_text("utf-8")
    note = text.index("**Status and support**")
    assert note < text.index("## What it is") < text.index("## Install")
    status = text[note : text.index("## What it is")]
    for fact in (
        "**v0.x is the supported, stable release line.**",
        "`lts/v0`",
        "**v1 is a prerelease under development**",
        "**Nothing of v1 is published**",
    ):
        assert fact in " ".join(status.replace(">", " ").split()), fact
    order = [
        "## What it is",
        "## Install",
        "## Quick start",
        "## Workflows",
        "## Compatibility and limitations",
        "## Version lines",
        "## Documentation map",
        "## Development",
        "## Support and security",
    ]
    positions = [text.index(heading) for heading in order]
    assert positions == sorted(positions)
    for name in ("SECURITY.md", "MAINTENANCE.md"):
        policy = (REPO / name).read_text("utf-8")
        assert "`lts/v0`" in policy and "upported" in policy
        assert "nothing is published" in policy.lower().replace("\n", " ")


def test_readme_quick_start_and_transcript_are_real(empty: Path) -> None:
    text = README.read_text("utf-8")
    quick = section(text, "## Quick start")
    commands = [
        line.split()[1:]
        for line in fences(quick, "sh")[0].splitlines()
        if line.startswith("processkit ")
    ]
    assert [argv[0] for argv in commands] == [
        "init",
        "create",
        "validate",
        "get",
    ]
    output = ""
    for argv in commands:
        done = run(*argv, cwd=empty)
        assert done.code == 0, done.err
        output += done.out
    expected = fences(quick, "text")[0]
    assert output.endswith(expected)
    version = run("version", cwd=empty)
    install = section(text, "## Install")
    for key in ("release: ", "sourceCommit: "):
        assert key in version.out and key in install
    # The transcript under "What it looks like" is the quick start page.
    transcript = fences(section(text, "## What it looks like"), "text")[0]
    guide = page("quick-start.md")
    for line in transcript.splitlines():
        if line and not line.startswith("$ "):
            assert line in guide, line
        elif line:
            assert line[2:] in guide, line
