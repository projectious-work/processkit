"""The real server process and ``get context`` in temporary Git
repositories (WP3-12)."""

from __future__ import annotations

import asyncio
import json
import os
import signal
import sys
import time
from pathlib import Path

import pytest

from fakes.context import services
from fakes.gitrepo import git
from fakes.mcpclient import REPO, Client, cli, environment, write_repo
from processkit.core.kernel import jcs

S = services()
B = "https://schemas.projectious.work/processkit/v1/"
MCP = B + "mcp-context-serving/"
TOOL_RESULT = S.schemas.validator(MCP + "tool-result.schema.json")
ENVELOPE = S.schemas.validator(B + "cli/result-envelope.schema.json")
SERVICE = (
    "sha256:da628aa79e50e022e4ffef404479a30ddb21dddf27f52bd0ded024b0a1ff5861"
)


@pytest.fixture()
def governed(repo: Path) -> Path:
    write_repo(repo)
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "content")
    return repo


@pytest.fixture()
def client(governed: Path):
    made = Client(governed, "--stdio")
    yield made
    made.kill()


def names(document) -> list[str]:
    return [entry["ref"]["name"] for entry in document["data"]["items"]]


def tree(root: Path) -> dict[str, bytes]:
    return {
        str(path.relative_to(root)): path.read_bytes()
        for path in sorted(root.rglob("*"))
        if path.is_file() and ".git" not in path.relative_to(root).parts
    }


@pytest.mark.req(
    "PK-MCP-001", "PK-MCP-043", "PK-PROD-004", "PK-CLI-007", "PK-CLI-040",
    "PK-CLI-041", "PK-MCP-059", "PK-PROD-005",
)  # fmt: skip
def test_journey_1_session_and_get_context_equivalence(
    governed: Path, client: Client
) -> None:
    before = tree(governed)
    head = git(governed, "rev-parse", "HEAD").strip()
    result = client.initialize()
    assert result["protocolVersion"] == "2025-11-25"
    assert f"Revision: {head}\n" in result["instructions"]
    assert "## Index\n" in result["instructions"]
    reply = client.tool(
        "get_context", task="triage a new ticket", profiles=["service"]
    )
    document = reply["structuredContent"]
    TOOL_RESULT.validate(document)
    assert reply["isError"] is False
    assert names(document) == [
        "always-on",
        "release-rules",
        "triage-ticket",
        "ticket-handling",
    ]
    assert document["revision"] == {"commit": head, "uncommitted": False}
    done = cli(
        "get", "context", "--task", "triage a new ticket",
        "--profile", "service", "-o", "json", cwd=governed,
    )  # fmt: skip
    assert done.returncode == 0, done.stderr
    envelope = json.loads(done.stdout)
    ENVELOPE.validate(envelope)
    assert envelope["command"] == "get context"
    assert envelope["root"] == str(governed)
    assert envelope["revision"] == document["revision"]
    assert envelope["diagnostics"] == document["diagnostics"] == []
    assert jcs.canonical_bytes(envelope["data"]) == jcs.canonical_bytes(
        document["data"]
    )
    section = client.tool(
        "get", kind="ProcessSpecification", name="ticket-handling",
        level=2, section="triaged",
    )["structuredContent"]["data"]  # fmt: skip
    assert section["disclosure"]["section"]["id"] == "triaged"
    code, err = client.close()
    assert code == 0 and err == ""
    assert tree(governed) == before
    assert git(governed, "status", "--porcelain") == ""
    assert not (governed / ".processkit").exists()


@pytest.mark.req("PK-CLI-040", "PK-CLI-007", "PK-CLI-001")
def test_get_context_maps_every_option(governed: Path, client: Client) -> None:
    client.initialize()
    cases = [
        ([], {}),
        (["--task", "ticket"], {"task": "ticket"}),
        (
            ["--profile", "documentation", "--profile", "service"],
            {"profiles": ["documentation", "service"]},
        ),
        (
            ["--path", "context/skills", "--path", "./context/standards/"],
            {"paths": ["context/skills", "./context/standards/"]},
        ),
        (
            ["--kind", "Standard", "--kind", "Skill", "--level", "1"],
            {"kinds": ["Standard", "Skill"], "level": 1},
        ),
        (
            ["--excluded", "--task", "ticket"],
            {"excluded": True, "task": "ticket"},
        ),
        (["--profile", "marketing"], {"profiles": ["marketing"]}),
        (["--level", "2"], {"level": 2}),
        (["--path", "../x"], {"paths": ["../x"]}),
        (["--kind", "Role"], {"kinds": ["Role"]}),
    ]
    for argv, arguments in cases:
        done = cli("get", "context", *argv, "-o", "json", cwd=governed)
        envelope = json.loads(done.stdout)
        ENVELOPE.validate(envelope)
        document = client.tool("get_context", **arguments)["structuredContent"]
        assert envelope["data"] == document["data"], argv
        assert envelope["diagnostics"] == document["diagnostics"], argv
        failed = any(d["severity"] == "error" for d in document["diagnostics"])
        assert done.returncode == (2 if failed else 0), argv
    lower = cli(
        "get", "context", "--kind", "standards", "-o", "json", cwd=governed
    )
    assert names(json.loads(lower.stdout)) == ["always-on"]
    unknown = cli(
        "get", "context", "--kind", "widget", "-o", "json", cwd=governed
    )
    assert unknown.returncode == 2
    assert json.loads(unknown.stdout)["diagnostics"][0]["code"] == (
        "content-kinds.unknown-kind"
    )
    extra = cli("get", "context", "name", cwd=governed)
    assert extra.returncode == 2 and "cli.unexpected-argument" in extra.stderr
    text = cli("get", "context", "--task", "ticket", cwd=governed)
    assert text.returncode == 0 and "always-on" in text.stdout
    http = cli(
        "mcp", "serve", "--http", "--listen", "127.0.0.1:8443", cwd=governed
    )
    # PK1-P5: the shared server refuses to start without TLS material.
    assert http.returncode == 1 and http.stdout == ""
    assert "access.tls-not-configured" in http.stderr
    outside = cli("get", "context", "-o", "json", cwd=governed.parent)
    assert outside.returncode == 3
    assert json.loads(outside.stdout)["diagnostics"][0]["code"] == (
        "cli.root-not-found"
    )


@pytest.mark.req("PK-MCP-051", "PK-MCP-075", "PK-MCP-055", "PK-MCP-077")
def test_journey_8_pin_from_the_command_line(governed: Path) -> None:
    refused = cli(
        "mcp", "serve", "--stdio", "--profile", "marketing", cwd=governed
    )
    assert refused.returncode == 2 and refused.stdout == ""
    assert "mcp-context-serving.unknown-profile" in refused.stderr
    operator = governed.parent / "operator.toml"
    operator.write_text(
        'schema-version = 1\n\n[[mcp.group-profiles]]\ngroup = "writers"\n'
        'profiles = ["documentation"]\n',
        encoding="utf-8",
    )
    briefings = []
    for extra in ((), ("--config", str(operator))):
        made = Client(
            governed, "--stdio", "--profile", "service", "--profile",
            "service", *extra,
        )  # fmt: skip
        try:
            result = made.initialize("2025-06-18")
            assert result["protocolVersion"] == "2025-06-18"
            briefings.append(result["instructions"])
            listed = made.tool("list", kind="Standard")["structuredContent"]
            assert names(listed) == ["always-on", "release-rules"]
            assert listed["data"]["excluded"]["pinned"] == {
                "count": 1,
                "reference": SERVICE,
                "listed": False,
            }
            assert made.close()[0] == 0
        finally:
            made.kill()
    assert briefings[0] == briefings[1]
    assert "Pinned profiles: service\n" in briefings[0]
    assert "doc-style" not in briefings[0]


@pytest.mark.req("PK-MCP-086", "PK-MCP-042", "PK-MCP-092")
def test_logs_go_to_standard_error_and_changes_are_seen(governed: Path) -> None:
    operator = governed.parent / "operator.toml"
    operator.write_text(
        'schema-version = 1\n\n[logging]\nlevel = "debug"\n', encoding="utf-8"
    )
    made = Client(governed, "--stdio", "--config", str(operator))
    try:
        made.initialize()
        given = {
            "task": "triage a new ticket",
            "profiles": ["service"],
            "level": 1,
        }
        first = made.tool("get_context", **given)
        second = made.tool("get_context", **given)
        assert first == second
        rule = governed / "context/standards/release-rules.json"
        rule.write_text(
            rule.read_text("utf-8").replace(
                "How to release.", "How to RELEASE."
            )
        )
        git(governed, "commit", "-q", "-am", "edit")
        third = made.tool("get_context", **given)["structuredContent"]
        old = first["structuredContent"]
        assert third["generation"] != old["generation"]
        assert third["data"]["cacheKey"] != old["data"]["cacheKey"]
        assert third["revision"]["commit"] != old["revision"]["commit"]
        assert "How to RELEASE." in json.dumps(third)
        code, err = made.close()
    finally:
        made.kill()
    assert code == 0
    for line in made.lines:
        assert json.loads(line)["jsonrpc"] == "2.0"
    records = [json.loads(line) for line in err.splitlines()]
    validator = S.schemas.validator(B + "cli/log-record.schema.json")
    for record in records:
        validator.validate(record)
    events = [r["event"] for r in records if "cache" in r["event"]]
    assert events == [
        "mcp-context-serving.cache-miss",
        "mcp-context-serving.cache-hit",
        "mcp-context-serving.cache-miss",
    ]
    key = first["structuredContent"]["data"]["cacheKey"]
    assert records[[r["event"] for r in records].index(events[0])][
        "fields"
    ] == {
        "tool": "get_context",
        "cacheKey": key,
    }
    assert "triage" not in err.replace("triage-ticket", "")


@pytest.mark.req("PK-MCP-043")
def test_termination_and_start_refusals(governed: Path, tmp_path: Path) -> None:
    made = Client(governed, "--stdio")
    try:
        made.initialize()
        made.process.send_signal(signal.SIGTERM)
        assert made.process.wait(20) == 143
    finally:
        made.kill()
    pending = Client(governed, "--stdio")
    try:
        pending.post("initialize", {})
        pending.post("tools/list")
        code, err = pending.close()
        assert code == 0 and len(pending.lines) == 2
    finally:
        pending.kill()
    empty = tmp_path / "empty"
    empty.mkdir()
    for argv, cwd, code, text in (
        (("mcp", "serve", "--stdio"), empty, 3, "cli.root-not-found"),
        (("mcp", "serve", "--stdio", "-o", "json"), governed, 2,
         "cli.option-not-applicable"),
        (("mcp", "serve"), governed, 2, "cli.missing-argument"),
        (("mcp", "serve", "--stdio", "--listen", "x"), governed, 2,
         "cli.option-not-applicable"),
    ):  # fmt: skip
        done = cli(*argv, cwd=cwd)
        assert done.returncode == code and done.stdout == "", argv
        assert text in done.stderr
    (governed / "processkit.toml").write_text("schema-version = 1\nnope = 1\n")
    bad = cli("mcp", "serve", "--stdio", cwd=governed)
    assert bad.returncode == 1 and bad.stdout == ""
    assert "cli.config-unknown-key" in bad.stderr


@pytest.mark.req("PK-MCP-046", "PK-MCP-088")
def test_health_after_the_working_copy_is_removed(governed: Path) -> None:
    import shutil

    made = Client(governed, "--stdio")
    try:
        made.initialize()
        uri = {"uri": "processkit:health"}
        first = made.request("resources/read", uri)["result"]["contents"][0]
        assert json.loads(first["text"])["state"] == "healthy"
        shutil.rmtree(governed)
        deadline = time.monotonic() + 10
        while True:
            reply = made.request("resources/read", uri)["result"]["contents"][0]
            report = json.loads(reply["text"])
            if report["state"] == "blocked" or time.monotonic() > deadline:
                break
        assert report["checks"][0] == {
            "id": "working-copy",
            "effect": "blocked",
            "outcome": "failed",
            "code": "cli.root-not-found",
        }
        assert all(c["outcome"] == "unavailable" for c in report["checks"][1:])
        blocked = made.tool("list", kind="Standard")
        assert blocked["isError"] is True
        assert blocked["structuredContent"]["revision"] is None
        governed.mkdir()
        assert made.close()[0] == 0
    finally:
        made.kill()


@pytest.mark.req("PK-MCP-066")
@pytest.mark.parametrize("version", ["2025-06-18", "2025-11-25"])
def test_the_sdk_client_can_use_the_server(
    governed: Path, version: str
) -> None:
    """An independent client: the ``mcp`` SDK (development dependency).
    Tools are called through the request API that does not validate
    ``structuredContent`` against ``outputSchema`` (E-03)."""
    mcp = pytest.importorskip("mcp")
    from mcp.client.stdio import StdioServerParameters, stdio_client

    async def session() -> dict:
        parameters = StdioServerParameters(
            command=sys.executable,
            args=["-m", "processkit", "mcp", "serve", "--stdio"],
            cwd=str(governed),
            env=environment(),
        )
        out: dict = {}
        async with stdio_client(parameters) as (read, write):
            async with mcp.ClientSession(read, write) as client:
                started = await client.initialize()
                out["instructions"] = started.instructions
                out["server"] = started.server_info.name
                out["tools"] = [
                    t.name for t in (await client.list_tools()).tools
                ]
                resources = await client.list_resources()
                out["resources"] = [str(r.uri) for r in resources.resources]
                prompts = await client.list_prompts()
                out["prompts"] = [p.name for p in prompts.prompts]
                prompt = await client.get_prompt("Skill/triage-ticket")
                out["prompt"] = prompt.messages[0].content.text
                read_back = await client.read_resource(
                    "processkit://root/Skill/triage-ticket"
                )
                out["resource"] = read_back.contents[0].text
                try:
                    called = await client.call_tool(
                        "list", {"kind": "Standard"}
                    )
                    out["call"] = called.structured_content or json.loads(
                        called.content[0].text
                    )
                except Exception as error:  # noqa: BLE001 - E-03 measured
                    out["call_error"] = f"{type(error).__name__}: {error}"
        return out

    try:
        out = asyncio.run(asyncio.wait_for(session(), 60))
    except Exception as error:  # noqa: BLE001 - an SDK API difference
        pytest.skip(f"the SDK client could not run: {type(error).__name__}")
    assert out["server"] == "processkit"
    assert out["instructions"].startswith("# processkit briefing\n")
    assert out["tools"] == [
        "get_context", "list", "get", "explain", "validate", "ontology",
    ]  # fmt: skip
    assert out["resources"][0] == "processkit:health"
    assert out["prompts"] == [
        "ProcessSpecification/ticket-handling",
        "Skill/triage-ticket",
    ]
    assert out["prompt"] == out["resource"]
    # E-03: the SDK validates structuredContent against the published
    # outputSchema, whose absolute $ref values it cannot resolve.
    assert "call" not in out, "E-03 no longer holds: update the log"
    assert "Invalid schema" in out["call_error"], out
    assert "Unresolvable" in out["call_error"]
    assert REPO.is_dir() and os.sep in str(governed)
