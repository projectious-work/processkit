"""Helpers for the part-2 acceptance tests (content-kinds@v1, cli@v1).

Black-box only: nothing here imports ``processkit``. The module adds what
the shared harness (``conftest.py``) does not provide: schema checks
against the frozen specifications, repository builders with synthetic
content, byte snapshots, and a pseudo-terminal runner for interactive
confirmation, coloured output, and signals.
"""

from __future__ import annotations

import copy
import hashlib
import json
import os
import pty
import re
import signal
import subprocess
import threading
import time
from dataclasses import dataclass
from pathlib import Path

import jsonschema
import yaml
from referencing import Registry, Resource

REPO_ROOT = Path(__file__).resolve().parents[2]
SPEC = REPO_ROOT / "docs" / "specs"
CK = SPEC / "content-kinds" / "v1"
EXAMPLES = CK / "examples"
API = "processkit.projectious.work/v1"
ENVELOPE_API = "cli.processkit.projectious.work/v1"
SCHEMA_BASE = "https://schemas.projectious.work/processkit/v1/"

GITIGNORE_BLOCK = (
    "# BEGIN processkit (managed block; do not edit)\n"
    "/.processkit/\n"
    "# END processkit\n"
)

# cli@v1 interfaces.yaml `type_names`: kind, plural, short name.
TYPE_NAMES = [
    ("Standard", "standards", "std"),
    ("ProcessSpecification", "processspecifications", "proc"),
    ("Skill", "skills", "sk"),
    ("MCPServer", "mcpservers", "mcp"),
    ("DecisionRecord", "decisionrecords", "dr"),
    ("Document", "documents", "doc"),
    ("Container", "containers", "ctr"),
    ("Role", "roles", "rl"),
    ("Binding", "bindings", "bd"),
    ("OntologyExtension", "ontologyextensions", "ext"),
]

# cli@v1 PK-CLI-027 / PK-CLI-028.
EXIT_BY_CATEGORY = {
    "internal": 5,
    "usage": 2,
    "environment": 3,
    "refused": 4,
    "validation": 1,
}
PRIORITY = ["cancelled", "internal", "usage", "environment", "refused",
            "validation"]


# --------------------------------------------------------------------------
# Schemas
# --------------------------------------------------------------------------

def _load_schemas() -> tuple[Registry, dict[tuple[str, str], dict]]:
    registry = Registry()
    by_name: dict[tuple[str, str], dict] = {}
    for path in sorted(SPEC.glob("*/v1/schemas/*.json")):
        doc = json.loads(path.read_text(encoding="utf-8"))
        registry = registry.with_resource(
            doc["$id"], Resource.from_contents(doc))
        by_name[(path.parts[-4], path.name)] = doc
    return registry, by_name


_REGISTRY, _SCHEMAS = _load_schemas()


def schema(slug: str, name: str) -> dict:
    """The frozen schema ``spec/<slug>/v1/schemas/<name>``."""
    return _SCHEMAS[(slug, name)]


def check_schema(instance: object, slug: str, name: str) -> None:
    """Fail unless ``instance`` is valid against the named schema."""
    validator = jsonschema.Draft202012Validator(
        schema(slug, name), registry=_REGISTRY,
        format_checker=jsonschema.FormatChecker())
    errors = sorted(validator.iter_errors(instance), key=str)
    assert not errors, "\n".join(
        f"{slug}/{name}: {e.json_path}: {e.message}" for e in errors[:10])


# --------------------------------------------------------------------------
# Envelope and diagnostics
# --------------------------------------------------------------------------

def expected_exit(diagnostics: list[dict]) -> int | None:
    """Exit code PK-CLI-028 derives from diagnostics (None: cancelled)."""
    cats = {d["category"] for d in diagnostics if d["severity"] == "error"}
    for cat in PRIORITY:
        if cat in cats:
            return EXIT_BY_CATEGORY.get(cat)
    return 0


def envelope(result, *, command: str | None = None,
             rc: int | None = None) -> dict:
    """Parse and check the one result envelope on standard output.

    Checks the envelope schema, the shape of revision, plan, and change
    entries, the exit code derived from the diagnostics (PK-CLI-028),
    and the outcome that belongs to the exit code (PK-OUT-006).
    """
    env = json.loads(result.stdout)
    check_schema(env, "cli", "result-envelope.schema.json")
    assert env["apiVersion"] == ENVELOPE_API
    assert env["kind"] == "Result"
    if env["revision"] is not None:
        check_schema(env["revision"], "repository-storage",
                     "revision.schema.json")
    for entry in env.get("changes", []):
        check_schema(entry, "repository-storage",
                     "file-change.schema.json")
    for entry in env.get("plan", {}).get("changes", []):
        check_schema(entry, "repository-storage",
                     "file-change.schema.json")
    derived = expected_exit(env["diagnostics"])
    if derived is not None:
        assert result.returncode == derived, (
            f"exit {result.returncode}, diagnostics imply {derived}: "
            f"{env['diagnostics']}")
    if result.returncode == 0:
        assert env["outcome"] == "succeeded"
    elif result.returncode == 4:
        assert env["outcome"] == "refused"
    elif result.returncode in (130, 143):
        assert env["outcome"] == "cancelled"
    elif result.returncode in (3, 5):
        assert env["outcome"] in ("failed", "partial")
    else:
        assert env["outcome"] == "failed"
    if command is not None:
        assert env["command"] == command
    if rc is not None:
        assert result.returncode == rc, result.stderr
    return env


def codes(env: dict) -> list[str]:
    """Diagnostic codes of an envelope, in order."""
    return [d["code"] for d in env["diagnostics"]]


def diag(env: dict, code: str) -> dict:
    """The first diagnostic with ``code``; fails when there is none."""
    found = [d for d in env["diagnostics"] if d["code"] == code]
    assert found, f"no {code} in {codes(env)}"
    return found[0]


def expect_error(result, code: str, rc: int) -> dict | None:
    """Check a failing run: exit code, and the code as text on stderr.

    PK-OUT-007 puts every diagnostic on standard error as text, with or
    without ``-o``. When standard output carries an envelope, it is
    checked too and returned.
    """
    assert result.returncode == rc, (
        f"exit {result.returncode}, expected {rc}\n{result.stderr}")
    assert code in result.stderr, result.stderr
    if result.stdout.lstrip().startswith("{"):
        env = envelope(result, rc=rc)
        assert code in codes(env), codes(env)
        return env
    return None


def validation_failure(result, code: str) -> dict:
    """content-kinds journeys: "fails validation with C".

    Exit code 1 and at least one diagnostic with code C whose file,
    pointer, and constraint are set (PK-CONT-017). Needs ``-o json``.
    """
    env = envelope(result, rc=1)
    found = diag(env, code)
    assert found["severity"] == "error"
    assert found["category"] == "validation"
    for member in ("file", "pointer", "constraint"):
        assert member in found, f"{code} lacks {member}: {found}"
    return found


def log_records(text: str) -> list[dict]:
    """JSON-object lines that look like operational log records."""
    records = []
    for line in text.splitlines():
        if not line.startswith("{"):
            continue
        try:
            doc = json.loads(line)
        except ValueError:
            continue
        if isinstance(doc, dict) and "event" in doc and "level" in doc:
            records.append(doc)
    return records


class _Yaml12Loader(yaml.SafeLoader):
    """PyYAML restricted to the YAML 1.2 core schema scalars.

    PyYAML resolves YAML 1.1 scalars (dates, yes/no) that YAML 1.2 reads
    as strings; ``-o yaml`` is a YAML 1.2 document (PK-CLI-050).
    """


_Yaml12Loader.yaml_implicit_resolvers = {}
_Yaml12Loader.add_implicit_resolver(
    "tag:yaml.org,2002:null",
    re.compile(r"^(?:~|null|Null|NULL|)$"), ["~", "n", "N", ""])
_Yaml12Loader.add_implicit_resolver(
    "tag:yaml.org,2002:bool",
    re.compile(r"^(?:true|True|TRUE|false|False|FALSE)$"), list("tTfF"))
_Yaml12Loader.add_implicit_resolver(
    "tag:yaml.org,2002:int",
    re.compile(r"^(?:[-+]?[0-9]+|0o[0-7]+|0x[0-9a-fA-F]+)$"),
    list("-+0123456789"))
_Yaml12Loader.add_implicit_resolver(
    "tag:yaml.org,2002:float",
    re.compile(r"^(?:[-+]?(?:\.[0-9]+|[0-9]+(?:\.[0-9]*)?)"
               r"(?:[eE][-+]?[0-9]+)?|[-+]?\.(?:inf|Inf|INF)"
               r"|\.(?:nan|NaN|NAN))$"),
    list("-+0123456789."))


def yaml12_load_all(text: str) -> list:
    """Every document of a YAML 1.2 (core schema) stream."""
    return list(yaml.load_all(text, Loader=_Yaml12Loader))


# --------------------------------------------------------------------------
# Files, digests, snapshots
# --------------------------------------------------------------------------

def sha(data: bytes) -> str:
    """Digest in the contract's format: ``sha256:<64 hex>``."""
    return "sha256:" + hashlib.sha256(data).hexdigest()


def canonical(doc: object) -> str:
    """repository-storage@v1 deterministic JSON serialization."""
    return json.dumps(doc, ensure_ascii=False, indent=2,
                      sort_keys=True) + "\n"


def snapshot(root: Path) -> dict[str, bytes]:
    """Every file below ``root`` except ``.git/``, as path -> bytes."""
    out: dict[str, bytes] = {}
    for path in sorted(root.rglob("*")):
        rel = path.relative_to(root).as_posix()
        if rel == ".git" or rel.startswith(".git/"):
            continue
        if path.is_symlink():
            out[rel] = b"symlink:" + os.readlink(path).encode()
        elif path.is_file():
            out[rel] = path.read_bytes()
    return out


def git_state(git, repo: Path) -> dict[str, object]:
    """What PK-CLI-006 says no command changes."""
    return {
        "head": git("rev-parse", "HEAD", cwd=repo),
        "refs": git("for-each-ref", cwd=repo),
        "index": git("ls-files", "--stage", cwd=repo),
        "remotes": git("remote", "-v", cwd=repo),
        "config": (repo / ".git" / "config").read_bytes(),
    }


def same_path(reported: str, expected: Path) -> bool:
    """Compare a reported absolute path with an expected directory."""
    return os.path.realpath(reported) == os.path.realpath(expected)


# --------------------------------------------------------------------------
# processkit.toml editing (test setup only)
# --------------------------------------------------------------------------

def add_top_level(toml: Path, line: str) -> None:
    """Insert a top-level key line before the first table header."""
    lines = toml.read_text(encoding="utf-8").splitlines()
    index = next((i for i, text in enumerate(lines)
                  if text.lstrip().startswith("[")), len(lines))
    lines.insert(index, line)
    toml.write_text("\n".join(lines) + "\n", encoding="utf-8")


def append_toml(toml: Path, text: str) -> None:
    """Append tables to a TOML file."""
    old = toml.read_text(encoding="utf-8")
    if not old.endswith("\n"):
        old += "\n"
    toml.write_text(old + text, encoding="utf-8")


# --------------------------------------------------------------------------
# Synthetic content
# --------------------------------------------------------------------------

def template(name: str) -> dict:
    """A published JSON template or example of content-kinds@v1."""
    return json.loads((EXAMPLES / name).read_text(encoding="utf-8"))


def _named(doc: dict, name: str, spec: dict) -> dict:
    doc = copy.deepcopy(doc)
    doc["metadata"]["name"] = name
    doc["spec"].update(spec)
    return doc


def standard(name: str = "example-rule", **spec) -> dict:
    return _named(template("standard.template.json"), name, spec)


def mcp_server(name: str = "issue-tracker", **spec) -> dict:
    return _named(template("mcp-server.template.json"), name, spec)


def skill(name: str = "triage-ticket", **spec) -> dict:
    return _named(template("skill.template.json"), name, spec)


def process(name: str = "example-process", **spec) -> dict:
    return _named(template("process-specification.template.json"), name,
                  spec)


def ticket_process(**spec) -> dict:
    """The worked ticket-handling example, without ``decisions``.

    The published example names the DecisionRecord ``trunk-based``,
    which content-kinds journey 2 does not create; journey 5 adds it.
    """
    doc = template("process-specification.example.json")
    del doc["spec"]["decisions"]
    doc["spec"].update(spec)
    return doc


def role(name: str) -> dict:
    return {
        "apiVersion": API,
        "kind": "Role",
        "metadata": {"name": name, "labels": {"area": "delivery"}},
        "spec": {"responsibilities": [f"Acts as {name}."]},
    }


def container(name: str) -> dict:
    return {
        "apiVersion": API,
        "kind": "Container",
        "metadata": {"name": name, "labels": {"area": "delivery"}},
        "spec": {"title": f"Team {name}", "owner": "Engineering leads",
                 "lifecycle": "active"},
    }


def decision(name: str = "trunk-based", **spec) -> dict:
    doc = {
        "apiVersion": API,
        "kind": "DecisionRecord",
        "metadata": {"name": name, "labels": {"area": "delivery"}},
        "spec": {
            "title": "Trunk-based development",
            "status": "accepted",
            "date": "2026-11-08",
            "deciders": ["Engineering leads"],
            "summary": "We develop on short-lived branches off main.",
            "triggers": ["Choosing a branching model"],
            "context": "CONTEXT-MARKER long-lived branches caused pain.",
            "decision": "Use short-lived branches.",
            "consequences": "Merges are small.",
            "alternatives": [
                {"title": "Git flow", "reason": "ALT-MARKER too heavy."},
                {"title": "No branches", "reason": "No review."},
            ],
        },
    }
    doc["spec"].update(spec)
    return doc


LOCATIONS = {
    "Standard": "standards/{n}.json",
    "ProcessSpecification": "processes/{n}.json",
    "MCPServer": "mcp-servers/{n}.json",
    "Skill": "skills/{n}/skill.json",
    "DecisionRecord": "decisions/{n}.md",
    "Role": "ontology/roles/{n}.json",
    "Container": "ontology/containers/{n}.json",
}


def rel_path(doc: dict, content_dir: str = "context") -> str:
    """Declared location of an item (repository-storage@v1)."""
    return content_dir + "/" + LOCATIONS[doc["kind"]].format(
        n=doc["metadata"]["name"])


def skill_md(name: str) -> str:
    """The SKILL.md template with its front matter name replaced."""
    text = (EXAMPLES / "skill.template.md").read_text(encoding="utf-8")
    return text.replace("name: example-skill", f"name: {name}", 1)


def decision_text(doc: dict, body: str = "") -> str:
    """A DecisionRecord file with JSON front matter."""
    return "---json\n" + canonical(doc) + "---\n" + body


def write_item(repo: Path, doc: dict, body: str = "") -> Path:
    """Write an item to its declared location in canonical form."""
    path = repo / rel_path(doc)
    path.parent.mkdir(parents=True, exist_ok=True)
    if doc["kind"] == "DecisionRecord":
        path.write_text(decision_text(doc, body), encoding="utf-8")
        return path
    path.write_text(canonical(doc), encoding="utf-8")
    if doc["kind"] == "Skill":
        body_file = path.parent / "SKILL.md"
        if not body_file.exists():
            body_file.write_text(skill_md(doc["metadata"]["name"]),
                                 encoding="utf-8")
    return path


def misformat(path: Path) -> bytes:
    """Rewrite a JSON file with the same value in another layout."""
    doc = json.loads(path.read_text(encoding="utf-8"))
    text = json.dumps(doc, indent=4, sort_keys=False) + "\n\n"
    assert text != canonical(doc)
    path.write_text(text, encoding="utf-8")
    return text.encode()


# --------------------------------------------------------------------------
# Repository builders
# --------------------------------------------------------------------------

def init_repo(cli, git, repo: Path, *, profiles=(), commit=True) -> Path:
    """``processkit init --governing --yes`` in an empty working copy."""
    result = cli("init", "--governing", "--yes", cwd=repo)
    assert result.returncode == 0, result.stderr
    if profiles:
        add_top_level(repo / "processkit.toml",
                      "profiles = " + json.dumps(list(profiles)))
    if commit:
        git.commit_all(repo, "init")
    return repo


def rule_repo(cli, git, repo: Path, *, profiles=()) -> Path:
    """cli journey 2 state: an initialized repository with one Standard.

    ``context/standards/example-rule.json`` is valid, canonical, and
    committed.
    """
    init_repo(cli, git, repo, profiles=profiles, commit=False)
    write_item(repo, standard("example-rule"))
    git.commit_all(repo, "example-rule")
    return repo


RULE = "context/standards/example-rule.json"


def catalog_repo(cli, git, repo: Path) -> Path:
    """content-kinds journey 1 state after step 3, committed.

    Profiles ``cli`` and ``service``; Standard ``git-branching`` with two
    rules and two sections; MCPServer ``issue-tracker``; Skill
    ``triage-ticket`` with ``reference.md``; Roles ``triager`` and
    ``developer``.
    """
    init_repo(cli, git, repo, profiles=("cli", "service"), commit=False)
    write_item(repo, git_branching())
    write_item(repo, mcp_server("issue-tracker"))
    path = write_item(repo, triage_skill())
    (path.parent / "reference.md").write_text(
        "# Reference\n\nREFERENCE-MARKER details.\n", encoding="utf-8")
    write_item(repo, role("triager"))
    write_item(repo, role("developer"))
    git.commit_all(repo, "catalog")
    return repo


def git_branching(**spec) -> dict:
    doc = standard(
        "git-branching",
        title="Git branching",
        rules=[
            {"id": "GB-001", "level": "MUST",
             "text": "RULE-MARKER-1 branch from main.",
             "section": "branches"},
            {"id": "GB-002", "level": "SHOULD",
             "text": "RULE-MARKER-2 keep branches short-lived.",
             "section": "merging"},
        ],
        sections=[
            {"id": "branches", "title": "Branches",
             "body": "SECTION-MARKER-1 how to name branches."},
            {"id": "merging", "title": "Merging",
             "body": "SECTION-MARKER-2 how to merge."},
        ],
    )
    doc["spec"].update(spec)
    return doc


def triage_skill(**spec) -> dict:
    doc = skill(
        "triage-ticket",
        sideEffects="externally-mutating",
        dependencies=["Standard/git-branching"],
        requiredMcpServers=["MCPServer/issue-tracker"],
        inputs=[{"name": "ticket", "description": "The ticket id.",
                 "required": True}],
        outputs=[{"name": "priority", "description": "The priority."}],
        safetyConstraints=["Never close a ticket without a comment."],
        parts=[{"path": "SKILL.md", "role": "normative"},
               {"path": "reference.md", "role": "explanatory"}],
    )
    doc["spec"].update(spec)
    return doc


# --------------------------------------------------------------------------
# Pseudo-terminal runner
# --------------------------------------------------------------------------

@dataclass(frozen=True)
class PtyResult:
    """Outcome of one CLI run with standard input on a terminal."""

    returncode: int
    stdout: str
    stderr: str
    timed_out: bool
    acted: bool


def _harness(cli) -> dict:
    """Module globals of the shared harness, taken from the fixture."""
    return type(cli).__call__.__globals__


def run_pty(cli, *args: str, cwd: Path, answer: str | None = None,
            eof: bool = False, send_signal: int | None = None,
            before_answer=None, env: dict[str, str] | None = None,
            tty_stdout: bool = False, quiet: float = 1.5,
            timeout: float = 60) -> PtyResult:
    """Run the CLI with standard input on a pseudo-terminal.

    The driver waits until the process has written to standard error and
    then stayed silent for ``quiet`` seconds (it waits for an answer),
    calls ``before_answer``, and then types ``answer`` and Enter, sends
    end of input, or delivers ``send_signal``. With none of the three,
    it only waits for the exit. ``tty_stdout`` also puts standard output
    on a pseudo-terminal.
    """
    harness = _harness(cli)
    master, slave = pty.openpty()
    out_master = out_slave = None
    if tty_stdout:
        out_master, out_slave = pty.openpty()
    proc = subprocess.Popen(
        [*harness["_base_command"](), *args],
        cwd=str(cwd), stdin=slave,
        stdout=out_slave if tty_stdout else subprocess.PIPE,
        stderr=subprocess.PIPE,
        env=harness["clean_env"](cli.home, env),
        start_new_session=True)
    os.close(slave)
    if out_slave is not None:
        os.close(out_slave)
    chunks: dict[str, list[bytes]] = {"out": [], "err": []}
    last = {"err": 0.0}

    def pump(fd: int, key: str) -> None:
        while True:
            try:
                data = os.read(fd, 65536)
            except OSError:
                break
            if not data:
                break
            chunks[key].append(data)
            last[key] = time.monotonic()

    threads = [threading.Thread(
        target=pump, args=(proc.stderr.fileno(), "err"), daemon=True)]
    out_fd = out_master if tty_stdout else proc.stdout.fileno()
    threads.append(threading.Thread(
        target=pump, args=(out_fd, "out"), daemon=True))
    for thread in threads:
        thread.start()

    wants_action = (answer is not None or eof or send_signal is not None
                    or before_answer is not None)
    start = time.monotonic()
    acted = False
    timed_out = False
    while proc.poll() is None:
        now = time.monotonic()
        if now - start > timeout:
            timed_out = True
            proc.kill()
            break
        waiting = (chunks["err"] and now - last["err"] >= quiet) or (
            now - start >= 20)
        if wants_action and not acted and waiting:
            acted = True
            if before_answer is not None:
                before_answer()
            if send_signal is not None:
                proc.send_signal(send_signal)
            elif eof:
                os.write(master, b"\x04")
            elif answer is not None:
                os.write(master, answer.encode() + b"\n")
        time.sleep(0.05)
    proc.wait()
    for thread in threads:
        thread.join(timeout=5)
    os.close(master)
    if out_master is not None:
        os.close(out_master)
    return PtyResult(
        proc.returncode,
        b"".join(chunks["out"]).decode("utf-8", "replace"),
        b"".join(chunks["err"]).decode("utf-8", "replace"),
        timed_out, acted)


SIGINT = signal.SIGINT
SIGTERM = signal.SIGTERM
