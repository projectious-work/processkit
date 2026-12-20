"""MCP stdio client and builders for the PK1-P3 acceptance tests.

Black-box only: nothing here imports ``processkit`` or an MCP SDK. The
client starts ``processkit mcp serve --stdio`` with the base command and
the clean environment of the shared harness and speaks newline-delimited
JSON-RPC 2.0 over the pipes (MCP stdio transport). Everything else is
derived from ``docs/specs/mcp-context-serving/v1``.
"""

from __future__ import annotations

import collections
import copy
import hashlib
import json
import queue
import subprocess
import threading
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import helpers_part1 as h1
import helpers_part2 as h2

SLUG = "mcp-context-serving"
TOOL_API = "mcp.processkit.projectious.work/v1"
PROTOCOLS = ["2025-06-18", "2025-11-25"]
TOOLS = ["get_context", "list", "get", "explain", "validate", "ontology"]
KIND_TOKENS = ["Standard", "ProcessSpecification", "Skill", "MCPServer",
               "DecisionRecord", "Document"]
INDEX_KINDS = KIND_TOKENS[:4]
TIERS = ["always-on", "profile", "path", "label", "trigger"]
ANNOTATIONS = {"readOnlyHint": True, "destructiveHint": False,
               "idempotentHint": True, "openWorldHint": False}
DATA_SCHEMAS = {
    "get_context": "context-result.schema.json",
    "list": "list-result.schema.json",
    "explain": "explain-result.schema.json",
    "validate": "validate-result.schema.json",
}
DIGEST = r"^sha256:[0-9a-f]{64}$"

INVALID_ARGUMENT = "mcp-context-serving.invalid-argument"
UNKNOWN_PROFILE = "mcp-context-serving.unknown-profile"
OUTSIDE_PIN = "mcp-context-serving.profiles-outside-pin"
NOT_FOUND = "mcp-context-serving.item-not-found"
CURSOR_INVALID = "mcp-context-serving.cursor-invalid"
CURSOR_STALE = "mcp-context-serving.cursor-stale"
TOO_LARGE = "mcp-context-serving.request-too-large"
UNKNOWN_TOOL = "mcp-context-serving.unknown-tool"
CACHE_HIT = "mcp-context-serving.cache-hit"
CACHE_MISS = "mcp-context-serving.cache-miss"
OVER_BUDGET = "mcp-context-serving.briefing-over-budget"


# --------------------------------------------------------------------------
# RFC 8785 (JSON Canonicalization Scheme)
# --------------------------------------------------------------------------

def jcs(value: Any) -> str:
    """RFC 8785 serialization of a JSON value without fractions."""
    if value is None:
        return "null"
    if value is True:
        return "true"
    if value is False:
        return "false"
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float):
        assert value.is_integer(), f"unexpected fraction {value!r}"
        return str(int(value))
    if isinstance(value, str):
        return json.dumps(value, ensure_ascii=False)
    if isinstance(value, list):
        return "[" + ",".join(jcs(v) for v in value) + "]"
    if isinstance(value, dict):
        keys = sorted(value, key=lambda k: k.encode("utf-16-be"))
        return "{" + ",".join(
            json.dumps(k, ensure_ascii=False) + ":" + jcs(value[k])
            for k in keys) + "}"
    raise TypeError(type(value))


def digest(text: str) -> str:
    return "sha256:" + hashlib.sha256(text.encode("utf-8")).hexdigest()


def pin_reference(profiles) -> str:
    """interfaces.yaml pinning.reference."""
    return digest(jcs(sorted(profiles)))


# --------------------------------------------------------------------------
# Tool calls
# --------------------------------------------------------------------------

@dataclass(frozen=True)
class ToolCall:
    """One ``tools/call`` exchange."""

    tool: str
    arguments: dict
    response: dict

    @property
    def result(self) -> dict:
        assert "error" not in self.response, self.response
        return self.response["result"]

    @property
    def doc(self) -> dict:
        """The structured result (tool-result.schema.json)."""
        return self.result["structuredContent"]

    @property
    def text(self) -> str:
        return self.result["content"][0]["text"]

    @property
    def is_error(self) -> bool:
        return self.result.get("isError", False)

    @property
    def data(self) -> Any:
        return self.doc["data"]

    @property
    def diagnostics(self) -> list[dict]:
        return self.doc["diagnostics"]

    @property
    def codes(self) -> list[str]:
        return [d["code"] for d in self.diagnostics]

    @property
    def raw(self) -> str:
        """The whole MCP result, for byte comparisons."""
        return jcs(self.result)

    def diag(self, code: str) -> dict:
        found = [d for d in self.diagnostics if d["code"] == code]
        assert found, f"no {code} in {self.codes}"
        return found[0]


def check_call(call: ToolCall) -> ToolCall:
    """The result contract of every tool (PK-MCP-058, PK-MCP-059,
    PK-MCP-085)."""
    result = call.result
    doc = result["structuredContent"]
    h1.assert_schema(doc, SLUG, "tool-result.schema.json")
    assert doc["apiVersion"] == TOOL_API
    assert doc["tool"] == call.tool
    content = result["content"]
    assert len(content) == 1, content
    assert content[0]["type"] == "text"
    assert content[0]["text"] == jcs(doc), "text is not the RFC 8785 form"
    failed = any(d["severity"] == "error" for d in doc["diagnostics"])
    assert result.get("isError", False) is failed, (
        result.get("isError"), doc["diagnostics"])
    for diagnostic in doc["diagnostics"]:
        assert len(jcs(diagnostic).encode("utf-8")) <= 4096
    data = doc["data"]
    if data is None:
        return call
    if call.tool in DATA_SCHEMAS:
        h1.assert_schema(data, SLUG, DATA_SCHEMAS[call.tool])
    if call.tool == "get":
        h1.assert_schema(data["status"], "ontology", "status.schema.json")
    if call.tool == "explain":
        h1.assert_schema(data["item"]["status"], "ontology",
                         "status.schema.json")
    return call


# --------------------------------------------------------------------------
# The stdio client
# --------------------------------------------------------------------------

class Server:
    """``processkit mcp serve --stdio`` as a child process."""

    def __init__(self, cli, repo: Path, *options: str,
                 env: dict[str, str] | None = None) -> None:
        harness = h2._harness(cli)
        self.proc = subprocess.Popen(
            [*harness["_base_command"](), "mcp", "serve", "--stdio",
             *options],
            cwd=str(repo), stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            env=harness["clean_env"](cli.home, env))
        self._lines: queue.Queue = queue.Queue()
        self._err: list[bytes] = []
        self._threads = [
            threading.Thread(target=self._pump_out, daemon=True),
            threading.Thread(target=self._pump_err, daemon=True),
        ]
        for thread in self._threads:
            thread.start()
        self._next_id = 0
        self.unsolicited: list[dict] = []
        self.init: dict | None = None
        self.closed = False

    # -- plumbing ----------------------------------------------------------

    def _pump_out(self) -> None:
        try:
            for line in self.proc.stdout:
                self._lines.put(line)
        except (OSError, ValueError):
            pass
        self._lines.put(None)

    def _pump_err(self) -> None:
        try:
            for chunk in iter(lambda: self.proc.stderr.read(65536), b""):
                self._err.append(chunk)
        except (OSError, ValueError):
            pass

    @property
    def stderr(self) -> str:
        return b"".join(self._err).decode("utf-8", "replace")

    def log_records(self) -> list[dict]:
        """Operational log records on standard error (after close)."""
        return h2.log_records(self.stderr)

    def send_raw(self, data: bytes, timeout: float = 60) -> None:
        """Write bytes to the server's standard input."""
        failure: list[BaseException] = []

        def work() -> None:
            try:
                self.proc.stdin.write(data)
                self.proc.stdin.flush()
            except (OSError, ValueError) as exc:
                failure.append(exc)

        thread = threading.Thread(target=work, daemon=True)
        thread.start()
        thread.join(timeout)
        assert not thread.is_alive(), (
            f"the server did not read {len(data)} bytes of input in "
            f"{timeout} s")
        assert not failure, f"write failed: {failure}; {self.stderr[-800:]}"

    def send(self, message: dict) -> None:
        text = json.dumps(message, ensure_ascii=False,
                          separators=(",", ":"))
        self.send_raw(text.encode("utf-8") + b"\n")

    def read(self, timeout: float = 60) -> dict:
        """The next message on standard output.

        Standard output carries MCP protocol only (cli@v1 streams): every
        line must be one JSON-RPC message.
        """
        try:
            line = self._lines.get(timeout=timeout)
        except queue.Empty:
            raise AssertionError(
                f"no message within {timeout} s; stderr: "
                f"{self.stderr[-800:]}") from None
        if line is None:
            self._lines.put(None)
            raise AssertionError(
                "the server closed standard output (exit "
                f"{self.proc.poll()}); stderr: {self.stderr[-800:]}")
        assert line.endswith(b"\n"), line[-80:]
        message = json.loads(line.decode("utf-8"))
        assert isinstance(message, dict), message
        assert message.get("jsonrpc") == "2.0", message
        return message

    def new_id(self) -> int:
        self._next_id += 1
        return self._next_id

    def wait_for(self, request_id, timeout: float = 60) -> dict:
        """The response with ``request_id``; other messages are kept."""
        while True:
            message = self.read(timeout)
            if "method" not in message and message.get("id") == request_id:
                return message
            self.unsolicited.append(message)

    def request(self, method: str, params: dict | None = None, *,
                request_id=None, timeout: float = 60) -> dict:
        """Send one request and return its whole response."""
        if request_id is None:
            request_id = self.new_id()
        message = {"jsonrpc": "2.0", "id": request_id, "method": method}
        if params is not None:
            message["params"] = params
        self.send(message)
        return self.wait_for(request_id, timeout)

    def result(self, method: str, params: dict | None = None,
               **kwargs) -> dict:
        response = self.request(method, params, **kwargs)
        assert "error" not in response, response
        return response["result"]

    def notify(self, method: str, params: dict | None = None) -> None:
        message = {"jsonrpc": "2.0", "method": method}
        if params is not None:
            message["params"] = params
        self.send(message)

    # -- MCP ---------------------------------------------------------------

    def initialize(self, version: str = PROTOCOLS[-1]) -> dict:
        self.init = self.result("initialize", {
            "protocolVersion": version,
            "capabilities": {},
            "clientInfo": {"name": "acceptance-client", "version": "0"},
        })
        self.notify("notifications/initialized")
        return self.init

    @property
    def instructions(self) -> str:
        """The level-0 briefing (initialize result ``instructions``)."""
        assert self.init is not None
        return self.init["instructions"]

    def call(self, tool: str, **arguments) -> ToolCall:
        """``tools/call`` without any check of the answer."""
        response = self.request(
            "tools/call", {"name": tool, "arguments": arguments})
        return ToolCall(tool, arguments, response)

    def tool(self, tool: str, **arguments) -> ToolCall:
        """``tools/call``; the answer meets the tool result contract."""
        return check_call(self.call(tool, **arguments))

    def ok(self, tool: str, **arguments) -> ToolCall:
        """A tool call without error diagnostics."""
        call = self.tool(tool, **arguments)
        assert not call.is_error, call.diagnostics
        assert call.data is not None
        return call

    def fail(self, tool: str, code: str, **arguments) -> dict:
        """A failed tool call; returns the diagnostic with ``code``.

        Tool failures are tool results with ``isError`` true, not
        JSON-RPC errors (interfaces.yaml tool_results.argument_errors).
        """
        call = self.tool(tool, **arguments)
        assert call.is_error is True, call.doc
        found = call.diag(code)
        assert found["severity"] == "error", found
        assert call.data is None, call.data
        return found

    def tools(self) -> list[dict]:
        return self.result("tools/list")["tools"]

    def resources(self) -> list[dict]:
        """Every resource, following cursors."""
        found: list[dict] = []
        cursor = None
        for _ in range(200):
            params = {} if cursor is None else {"cursor": cursor}
            page = self.result("resources/list", params)
            found.extend(page["resources"])
            cursor = page.get("nextCursor")
            if not cursor:
                return found
        raise AssertionError("resources/list does not end")

    def read_resource(self, uri: str) -> dict:
        """The one content item of a resource."""
        contents = self.result("resources/read", {"uri": uri})["contents"]
        assert len(contents) == 1, contents
        assert contents[0]["uri"] == uri
        assert contents[0]["mimeType"] == "application/json"
        return contents[0]

    def health(self) -> dict:
        report = json.loads(self.read_resource("processkit:health")["text"])
        h1.assert_schema(report, SLUG, "health-report.schema.json")
        return report

    # -- teardown ----------------------------------------------------------

    def close(self, timeout: float = 15) -> int:
        """End of input; the foreground server exits (PK-MCP-043)."""
        if self.closed:
            return self.proc.returncode
        self.closed = True
        try:
            self.proc.stdin.close()
        except OSError:
            pass
        clean = True
        try:
            self.proc.wait(timeout)
        except subprocess.TimeoutExpired:
            clean = False
            self.proc.kill()
            self.proc.wait(10)
        for thread in self._threads:
            thread.join(5)
        self.exited_on_eof = clean
        return self.proc.returncode

    def kill(self) -> None:
        if self.proc.poll() is None:
            self.proc.kill()
        self.close()

    def __enter__(self) -> "Server":
        return self

    def __exit__(self, *exc) -> None:
        if not self.closed:
            self.kill()


def serve(cli, repo: Path, *options: str,
          env: dict[str, str] | None = None,
          version: str = PROTOCOLS[-1], pin=()) -> Server:
    """A started and initialized server (use as a context manager)."""
    args = list(options)
    for profile in pin:
        args += ["--profile", profile]
    server = Server(cli, repo, *args, env=env)
    try:
        server.initialize(version)
    except BaseException:
        server.kill()
        raise
    return server


def briefing(cli, repo: Path, **kwargs) -> str:
    """The instructions of one fresh connection."""
    with serve(cli, repo, **kwargs) as server:
        return server.instructions


def debug_env(home: Path, body: str = "") -> dict[str, str]:
    """Environment naming an operator file with debug logging."""
    path = h1.operator_config(
        home, '[logging]\nlevel = "debug"\n' + body, "operator-mcp.toml")
    return {"PROCESSKIT_CONFIG": str(path)}


def operator_env(home: Path, body: str) -> dict[str, str]:
    path = h1.operator_config(home, body, "operator-mcp.toml")
    return {"PROCESSKIT_CONFIG": str(path)}


# --------------------------------------------------------------------------
# CLI equivalence (cli@v1 PK-CLI-001, PK-CLI-040)
# --------------------------------------------------------------------------

def cli_env(result) -> dict:
    """The envelope of a ``-o json`` run, valid against its schema."""
    doc = json.loads(result.stdout)
    h1.assert_schema(doc, "cli", "result-envelope.schema.json")
    return doc


def assert_equivalent(result, call: ToolCall,
                      command: str | None = None) -> dict:
    """CLI ``data`` and ``diagnostics`` equal the tool's."""
    env = cli_env(result)
    assert jcs(env["data"]) == jcs(call.data), (
        f"{result.args}: CLI data differs from {call.tool}")
    assert env["diagnostics"] == call.diagnostics, (
        env["diagnostics"], call.diagnostics)
    assert env["revision"] == call.doc["revision"]
    if command is not None:
        assert env["command"] == command
    derived = h2.expected_exit(env["diagnostics"])
    assert result.returncode == derived, (result.returncode, derived)
    return env


# --------------------------------------------------------------------------
# Result access
# --------------------------------------------------------------------------

def ref(kind: str, name: str, namespace: str = "root") -> dict:
    return {"kind": kind, "namespace": namespace, "name": name}


def names(entries: list[dict]) -> list[str]:
    return [e["ref"]["name"] for e in entries]


def entry(data: dict, name: str) -> dict:
    found = [e for e in data["items"] if e["ref"]["name"] == name]
    assert len(found) == 1, (name, names(data["items"]))
    return found[0]


def basis(item: dict) -> list[tuple]:
    return [(b["type"], b.get("value")) for b in item["basis"]]


def list_status(status: dict) -> dict:
    """The ``listStatus`` reduction of a full status."""
    return {
        "validation": {"outcome": status["validation"]["outcome"]},
        "digest": status["digest"],
        "source": status["source"],
        "provenance": status["provenance"],
        "uncommitted": status["uncommitted"],
    }


def check_entry(server: Server, item: dict, level: int = 0) -> None:
    """One entry of get_context or list (PK-MCP-060, PK-MCP-087,
    security@v1 PK-SEC-002): identity, URI, trust class, the served item
    of ``get`` at the level without status, and the reduced status."""
    kind = item["ref"]["kind"]
    namespace = item["ref"]["namespace"]
    name = item["ref"]["name"]
    assert item["uri"] == f"processkit://{namespace}/{kind}/{name}"
    single = server.ok("get", kind=kind, name=name, namespace=namespace,
                       level=level).data
    served = {k: v for k, v in single.items() if k != "status"}
    assert item["item"] == served
    assert "status" not in item["item"]
    assert item["item"]["kind"] == kind
    assert item["item"]["disclosure"]["level"] == level
    assert item["status"] == list_status(single["status"])
    assert "origin" in item["status"]["provenance"]
    valid = item["status"]["validation"]["outcome"] == "valid"
    instruction = valid and kind in ("Standard", "ProcessSpecification",
                                     "Skill")
    assert item["trust"] == ("instruction" if instruction else "reference")


def all_pages(server: Server, **arguments) -> list[ToolCall]:
    """Every page of ``list``, following ``nextCursor``."""
    pages = [server.ok("list", **arguments)]
    while pages[-1].data["nextCursor"] is not None:
        assert len(pages) < 500
        pages.append(server.ok(
            "list", **{**arguments, "cursor": pages[-1].data["nextCursor"]}))
    return pages


# --------------------------------------------------------------------------
# Synthetic content: the governed project of the journeys
# --------------------------------------------------------------------------

PROFILES = ("service", "documentation")
RULE_1 = "ALWAYS-RULE-ONE commit messages follow the convention."
RULE_2 = "ALWAYS-RULE-TWO keep changes small."
TASK = "triage a new ticket"


def standard(name: str, *, profiles, triggers, labels, rules=None,
             sections=None, **spec) -> dict:
    doc = h2.standard(name)
    doc["metadata"]["labels"] = dict(labels)
    prefix = "".join(p[0] for p in name.split("-")).upper()
    doc["spec"].update({
        "title": name.replace("-", " ").capitalize(),
        "version": "1.0.0",
        "status": "active",
        "owner": "Synthetic owner",
        "summary": f"Synthetic summary of {name}.",
        "triggers": list(triggers),
        "applicability": {"profiles": list(profiles)},
        "rules": rules if rules is not None else [
            {"id": f"{prefix}-001", "level": "MUST",
             "text": f"RULE-TEXT-{name} is binding."}],
        "sections": sections if sections is not None else [],
    })
    doc["spec"].update(spec)
    return doc


def always_on(**spec) -> dict:
    values = {
        "alwaysOn": True,
        "rules": [{"id": "AO-001", "level": "MUST", "text": RULE_1},
                  {"id": "AO-002", "level": "SHOULD", "text": RULE_2}],
    }
    values.update(spec)
    return standard(
        "always-on", profiles=["*"],
        triggers=["Working anywhere inside this repository"],
        labels={"area": "governance"}, **values)


def release_rules(**spec) -> dict:
    values = {
        "version": "1.2.0",
        "rules": [{"id": "RR-001", "level": "MUST",
                   "text": "RELEASE-RULE tag every release.",
                   "section": "tagging"}],
        "sections": [
            {"id": "tagging", "title": "Tagging",
             "body": "SECTION-BODY-TAGGING how to tag."},
            {"id": "signing", "title": "Signing",
             "body": "SECTION-BODY-SIGNING how to sign."}],
    }
    values.update(spec)
    return standard(
        "release-rules", profiles=["service"],
        triggers=["release checklist"], labels={"area": "delivery"},
        **values)


def doc_style(**spec) -> dict:
    return standard("doc-style", profiles=["documentation"],
                    triggers=["ticket"], labels={"area": "docs"}, **spec)


def ticket_handling() -> dict:
    doc = h2.process("ticket-handling")
    doc["metadata"]["labels"] = {"area": "support"}
    doc["spec"].update({
        "title": "Ticket handling",
        "version": "1.0.0",
        "status": "active",
        "owner": "Synthetic owner",
        "summary": "How a ticket moves from intake to done.",
        "triggers": ["new ticket"],
        "workItemType": "ticket",
        "stateMachine": {
            "initial": "new",
            "states": [
                {"id": "new", "title": "New"},
                {"id": "triaged", "title": "Triaged",
                 "guidance": "GUIDANCE-TRIAGED reproduce the problem."},
                {"id": "done", "title": "Done", "terminal": True},
            ],
            "transitions": [
                {"from": "new", "to": "triaged",
                 "roles": ["Role/triager"]},
                {"from": "triaged", "to": "done",
                 "roles": ["Role/triager"]},
            ],
        },
    })
    doc["spec"].pop("applicability", None)
    return doc


def triage_ticket(name: str = "triage-ticket", **spec) -> dict:
    doc = h2.skill(name)
    doc["metadata"]["labels"] = {"area": "intake"}
    doc["spec"].update({
        "title": "Triage a ticket",
        "version": "1.0.0",
        "summary": "Assess a ticket and set its priority.",
        "triggers": ["ticket triage"],
        "applicability": {"profiles": ["*"]},
    })
    doc["spec"].update(spec)
    return doc


def issue_tracker(**spec) -> dict:
    doc = h2.mcp_server("issue-tracker")
    doc["metadata"]["labels"] = {"area": "support"}
    doc["spec"].update({
        "title": "Issue tracker",
        "summary": "The catalogued tracker that holds the tickets.",
        "owner": "Synthetic owner",
        "status": "active",
        "triggers": ["issue tracker"],
    })
    doc["spec"].pop("applicability", None)
    doc["spec"].update(spec)
    return doc


def governed_items() -> list[dict]:
    """The six items of the shared fixture, in index order."""
    return [always_on(), doc_style(), release_rules(), ticket_handling(),
            triage_ticket(), issue_tracker()]


def write_items(repo: Path, docs) -> None:
    for doc in docs:
        h2.write_item(repo, doc)


def governed(cli, git, repo: Path, *, extra=(), commit: bool = True,
             profiles=PROFILES) -> Path:
    """The shared fixture "governed project" of the journeys.

    Interim reading: arranged with ``processkit init --governing --yes``
    plus file writes; no upstream, so nothing is locked or fetched.
    """
    h2.init_repo(cli, git, repo, profiles=profiles, commit=False)
    write_items(repo, governed_items())
    h2.write_item(repo, h2.role("triager"))
    write_items(repo, extra)
    if commit:
        git.commit_all(repo, "governed project")
    return repo


def head(git, repo: Path) -> str:
    return git("rev-parse", "HEAD", cwd=repo).strip()


def set_budget(repo: Path, value: int) -> None:
    """Set ``briefing.budget-bytes`` in processkit.toml."""
    path = repo / "processkit.toml"
    text = path.read_text(encoding="utf-8")
    marker = "\n[briefing]\n"
    if marker in text:
        text = text.split(marker)[0]
    if not text.endswith("\n"):
        text += "\n"
    path.write_text(f"{text}{marker}budget-bytes = {value}\n",
                    encoding="utf-8")


# --------------------------------------------------------------------------
# The briefing text form (interfaces.yaml briefing.format)
# --------------------------------------------------------------------------

START = [
    "## Start of a task",
    "Call get_context at the start of every task, with the task",
    "description and, when known, profiles and paths. Use get to load more",
    "detail one level at a time.",
]
FALLBACK_LINE = ("The always-on rules and the index exceed the briefing "
                 "budget.")


def lines(text: str) -> list[str]:
    """The non-empty lines of a briefing."""
    return [line for line in text.split("\n") if line != ""]


def check_briefing_text(text: str) -> None:
    """UTF-8, LF line endings, one LF at the end."""
    assert isinstance(text, str)
    assert "\r" not in text
    assert text.endswith("\n") and not text.endswith("\n\n")
    assert text.startswith("# processkit briefing\n")


def _namespace(doc: dict) -> str:
    return doc["metadata"].get("namespace", "root")


def _index_order(docs) -> list[dict]:
    return sorted(docs, key=lambda d: (INDEX_KINDS.index(d["kind"]),
                                       _namespace(d),
                                       d["metadata"]["name"]))


def _head_lines(revision: str, pinned) -> list[str]:
    out = ["# processkit briefing", f"Revision: {revision}"]
    if pinned:
        out.append("Pinned profiles: " + ", ".join(sorted(pinned)))
    return out


def rule_lines(standards) -> list[str]:
    out = ["## Always-on rules"]
    ordered = sorted(standards, key=lambda d: (_namespace(d),
                                               d["metadata"]["name"]))
    for doc in ordered:
        spec = doc["spec"]
        out.append(
            f"### {spec['title']} (Standard/{_namespace(doc)}/"
            f"{doc['metadata']['name']} {spec['version']})")
        for rule in spec["rules"]:
            out.append(f"- {rule['id']} {rule['level']}: {rule['text']}")
    if not ordered:
        out.append("(none)")
    return out


def index_line(doc: dict) -> str:
    return (f"- {doc['kind']}/{_namespace(doc)}/{doc['metadata']['name']}"
            f": {doc['spec']['title']} - {doc['spec']['summary']}")


def full_lines(revision: str, standards, index, pinned=()) -> list[str]:
    """Non-empty lines of the full form."""
    out = _head_lines(revision, pinned) + rule_lines(standards)
    out.append("## Index")
    ordered = _index_order(index)
    out += [index_line(doc) for doc in ordered] or ["(none)"]
    return out + START


def summarized_lines(revision: str, standards, index,
                     pinned=()) -> list[str]:
    """Non-empty lines of the summarized form."""
    out = _head_lines(revision, pinned) + rule_lines(standards)
    out.append("## Index (summarized)")
    for kind in INDEX_KINDS:
        docs = [d for d in index if d["kind"] == kind]
        if not docs:
            continue
        out.append(f"- {kind}: {len(docs)} items")
        counts: collections.Counter = collections.Counter()
        unlabelled = 0
        for doc in docs:
            labels = doc["metadata"].get("labels") or {}
            counts.update(labels.items())
            unlabelled += not labels
        for key, value in sorted(counts):
            out.append(f"  - {key}={value}: {counts[(key, value)]}")
        if unlabelled:
            out.append(f"  - (no labels): {unlabelled}")
    out.append("Use list and get_context to find items.")
    return out + START


def fallback_lines(revision: str, pinned=()) -> list[str]:
    return _head_lines(revision, pinned) + [FALLBACK_LINE] + START


def clone(value: Any) -> Any:
    return copy.deepcopy(value)
