"""Helpers for the PK1-P4 acceptance tests (inheritance@v1).

Everything here is derived from the frozen specifications under
``spec/`` (``docs/specs/inheritance/v1`` first); nothing imports
``processkit``. Upstream sources are temporary local Git repositories
named by absolute path (or ``file://`` URL); no test uses the network.

Interim readings (owner decision pending): content locations are flat,
Containers, Roles, and Bindings are written as files, and repositories
are arranged with ``processkit init --governing|--project --yes`` plus
file writes and Git commits.
"""

from __future__ import annotations

import contextlib
import copy
import hashlib
import json
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterator

import helpers_part1 as h1
import helpers_part2 as h2

SLUG = "inheritance"
LOCK = "processkit.lock"
LOCK_API = "lock.processkit.projectious.work/v1"
CACHE = ".processkit"
NOT_FETCHED = "cli.upstream-not-fetched"
NOT_COMMITTED = "storage.target-not-committed"
MARK = "# --- inheritance tables (test fixture) ---\n"

OK, VALIDATION, USAGE, ENVIRONMENT, REFUSED = 0, 1, 2, 3, 4
CATEGORY = {VALIDATION: "validation", USAGE: "usage",
            ENVIRONMENT: "environment", REFUSED: "refused"}


# --------------------------------------------------------------------------
# processkit.toml (inheritance-config.schema.json)
# --------------------------------------------------------------------------

def upstream(name: str, source: Any, ref: str) -> str:
    """One ``[[upstream]]`` table."""
    return ("[[upstream]]\n"
            f"name = {json.dumps(name)}\n"
            f"source = {json.dumps(str(source))}\n"
            f"ref = {json.dumps(ref)}\n")


def winner(item: str, upstream_name: str) -> str:
    """One ``[[winner]]`` table."""
    return ("[[winner]]\n"
            f"item = {json.dumps(item)}\n"
            f"upstream = {json.dumps(upstream_name)}\n")


def restricted(*typed_names: str) -> str:
    """The ``[downstream]`` table."""
    return f"[downstream]\nrestricted = {json.dumps(list(typed_names))}\n"


def set_tables(repo: Path, *tables: str) -> None:
    """Replace the inheritance tables of ``processkit.toml``.

    The tables follow a marker comment at the end of the file, so that a
    later call replaces what an earlier call wrote.
    """
    path = repo / "processkit.toml"
    base = path.read_text(encoding="utf-8").split(MARK)[0]
    if not base.endswith("\n"):
        base += "\n"
    path.write_text(base + MARK + "\n".join(tables), encoding="utf-8")


# --------------------------------------------------------------------------
# Synthetic items
# --------------------------------------------------------------------------

def rule(rule_id: str, level: str = "MUST", *, final: bool | None = None,
         text: str | None = None) -> dict:
    doc: dict[str, Any] = {
        "id": rule_id, "level": level,
        "text": text or f"RULE-TEXT-{rule_id} is binding."}
    if final is not None:
        doc["final"] = final
    return doc


def std(name: str, version: str = "1.0.0", rules: list | None = None,
        **spec: Any) -> dict:
    """A complete, valid Standard for every profile."""
    doc = h2.standard(name)
    doc["metadata"]["labels"] = {"area": "delivery"}
    doc["spec"].update({
        "title": name.replace("-", " ").capitalize(),
        "version": version,
        "status": "active",
        "owner": "Synthetic owner",
        "summary": f"Synthetic summary of {name}.",
        "triggers": [f"Working on {name.replace('-', ' ')}"],
        "applicability": {"profiles": ["*"]},
        "rules": rules if rules is not None else [rule("GEN-001")],
        "sections": [],
    })
    doc["spec"].update(spec)
    return doc


def override(upstream_name: str, name: str, version: str,
             effect: str, reason: str = "local needs differ",
             **more: Any) -> dict:
    """A ``spec.overrides`` object."""
    doc = {"upstream": upstream_name, "name": name, "version": version,
           "reason": reason, "effect": effect}
    doc.update(more)
    return doc


def amend(name: str, upstream_name: str, version: str, *,
          reason: str = "local needs differ",
          rule_levels: list | None = None,
          add_rules: list | None = None) -> dict:
    """An amending Standard: ``spec`` holds only ``overrides``
    (content-kinds@v1 PK-STD-006)."""
    more: dict[str, Any] = {}
    if rule_levels is not None:
        more["ruleLevels"] = rule_levels
    if add_rules is not None:
        more["addRules"] = add_rules
    return {
        "apiVersion": h1.API,
        "kind": "Standard",
        "metadata": {"name": name, "labels": {"area": "delivery"}},
        "spec": {"overrides": override(
            upstream_name, name, version, "amend", reason, **more)},
    }


def replacing(item: dict, upstream_name: str, version: str,
              reason: str = "local needs differ") -> dict:
    """``item`` as a complete ``replace`` override of the inherited item
    with its own name."""
    doc = copy.deepcopy(item)
    doc["spec"]["overrides"] = override(
        upstream_name, doc["metadata"]["name"], version, "replace", reason)
    return doc


def level(rule_id: str, new: str) -> dict:
    return {"rule": rule_id, "level": new}


def write(repo: Path, *items: dict) -> list[Path]:
    """Write items at their declared locations, in canonical form."""
    paths = []
    for item in items:
        if item["kind"] in ("Skill", "DecisionRecord"):
            paths.append(h2.write_item(repo, item))
        else:
            paths.append(h1.write_item(repo, item))
    return paths


def std_path(name: str) -> str:
    return f"context/standards/{name}.json"


def typed(*names: str, kind: str = "Standard") -> list[str]:
    return sorted(f"{kind}/{name}" for name in names)


# --------------------------------------------------------------------------
# Git (test setup and independent observation)
# --------------------------------------------------------------------------

def git_bytes(git, *args: str, cwd: Path) -> bytes:
    """Standard output of a git command, as bytes."""
    harness = type(git).__call__.__globals__
    proc = subprocess.run(
        ["git", *args], cwd=str(cwd), capture_output=True,
        env=harness["clean_env"](git.home), check=True)
    return proc.stdout


def head(git, repo: Path, rev: str = "HEAD") -> str:
    """The full commit ID ``rev`` names (annotated tags peeled)."""
    return git("rev-parse", "--verify", f"{rev}^{{commit}}",
               cwd=repo).strip()


def commit(git, repo: Path, message: str = "change") -> str:
    git.commit_all(repo, message)
    return head(git, repo)


def tag(git, repo: Path, name: str, *, annotated: bool = False) -> str:
    if annotated:
        git("tag", "-a", name, "-m", name, cwd=repo)
    else:
        git("tag", name, cwd=repo)
    return head(git, repo, name)


TYPES = {"100644": "file", "100755": "executable", "120000": "symlink"}


def content_digest(git, repo: Path, rev: str) -> str:
    """The content digest of a commit, computed independently from
    ``git ls-tree -r`` and the blob bytes (interfaces.yaml
    ``content_digest``; PK-INH-038)."""
    listing = git_bytes(git, "ls-tree", "-r", "-z", rev, cwd=repo)
    rows = []
    for record in listing.split(b"\0"):
        if not record:
            continue
        meta, path = record.split(b"\t", 1)
        mode, _kind, blob = meta.decode("ascii").split(" ")
        if mode == "160000":
            continue  # gitlink: excluded
        data = git_bytes(git, "cat-file", "blob", blob, cwd=repo)
        rows.append((path, TYPES[mode],
                     hashlib.sha256(data).hexdigest()))
    manifest = b"".join(
        path + b"\0" + kind.encode() + b"\0" + digest.encode() + b"\n"
        for path, kind, digest in sorted(rows))
    return "sha256:" + hashlib.sha256(manifest).hexdigest()


def boundary(git, repo: Path) -> dict:
    """Git state no processkit command may change (PK-PROD-026,
    interfaces.yaml ``git_boundary``)."""
    state = dict(h2.git_state(git, repo))
    state["log"] = git("log", "--all", "--oneline", cwd=repo)
    state["branches"] = git("branch", "--list", "--all", cwd=repo)
    state["fetch-head"] = (repo / ".git" / "FETCH_HEAD").exists()
    return state


def cache(repo: Path) -> dict:
    """Every file of the local cache; empty when it does not exist."""
    root = repo / CACHE
    if not root.exists():
        return {}
    return h1.snapshot(root, skip=())


@contextlib.contextmanager
def unreachable(*repos: Path) -> Iterator[None]:
    """Make upstream sources unreachable, as a stand-in for a disabled
    network: the source paths do not exist while the block runs."""
    moved = []
    try:
        for repo in repos:
            away = repo.with_name(repo.name + ".away")
            repo.rename(away)
            moved.append((repo, away))
        yield
    finally:
        for repo, away in moved:
            away.rename(repo)


# --------------------------------------------------------------------------
# Commands
# --------------------------------------------------------------------------

def run_fetch(cli, repo: Path, *args: str):
    return cli("fetch", *args, "-o", "json", cwd=repo)


def run_lock(cli, repo: Path, *args: str, yes: bool = True):
    extra = ("--yes",) if yes else ()
    return cli("lock", *args, *extra, "-o", "json", cwd=repo)


def fetch_data(result) -> dict:
    """``data`` of a fetch run, valid against fetch-result.schema.json."""
    env = h2.envelope(result, command="fetch")
    h1.assert_schema(env["data"], SLUG, "fetch-result.schema.json")
    refs = env["data"]["refs"]
    assert refs == sorted(refs, key=lambda r: r["upstream"]), refs
    commits = env["data"]["commits"]
    keys = [(c["source"], c["commit"]) for c in commits]
    assert keys == sorted(set(keys)), keys
    for entry in commits:
        assert entry["for"] == sorted(entry["for"]), entry
    # fetch writes only the local cache: no repository file change.
    assert env.get("plan", {}).get("changes", []) == [], env["plan"]
    assert env.get("changes", []) == [], env["changes"]
    return env["data"]


def fetch(cli, repo: Path) -> dict:
    """A successful ``processkit fetch``; returns ``data``."""
    result = run_fetch(cli, repo)
    assert result.returncode == OK, h1.describe_run(result)
    env = h2.envelope(result, command="fetch")
    assert env["plan"]["operation"] == "fetch", env["plan"]
    assert env["plan"]["changes"] == [] and env["changes"] == []
    return fetch_data(result)


def lock_data(result) -> dict:
    """``data`` of a lock run, valid against lock-result.schema.json."""
    env = h2.envelope(result, command="lock")
    h1.assert_schema(env["data"], SLUG, "lock-result.schema.json")
    data = env["data"]
    names = [u["name"] for u in data["upstreams"]]
    assert names == sorted(set(names)), names
    for member in ("added", "changed", "removed", "newlyConflicting"):
        assert data[member] == sorted(data[member]), (member, data)
    return data


def lock(cli, repo: Path, *args: str) -> dict:
    """A successful ``processkit lock --yes``; returns ``data``."""
    result = run_lock(cli, repo, *args)
    assert result.returncode == OK, h1.describe_run(result)
    return lock_data(result)


def fetch_lock(cli, git, repo: Path, *args: str,
               commit_lock: bool = True) -> dict:
    """Fetch, then lock (owner decision #213 finding 3)."""
    fetch(cli, repo)
    data = lock(cli, repo, *args)
    if commit_lock:
        git.commit_all(repo, "lock upstreams")
    return data


def validate(cli, repo: Path, *args: str):
    return cli("validate", *args, "-o", "json", cwd=repo)


def passes(result) -> dict:
    """Exit code 0 without error diagnostics; returns the envelope."""
    env = h2.envelope(result)
    assert result.returncode == OK, h1.describe_run(result)
    return env


def fails(result, code: str, rc: int = VALIDATION, *,
          names: str | None = None) -> dict:
    """The run fails with exit code ``rc`` and an error diagnostic
    ``code`` of the matching category; returns the first one.

    ``names``: text the diagnostic must name (PK-INH-004, interfaces.yaml
    ``every_upstream_diagnostic_names``). The contract does not fix the
    member, so any member of the diagnostic counts.
    """
    env = h2.envelope(result)
    assert result.returncode == rc, h1.describe_run(result)
    found = [d for d in env["diagnostics"]
             if d["code"] == code and d["severity"] == "error"]
    assert found, f"no error {code}: {h1.describe_run(result)}"
    if names is not None:
        found = [d for d in found if mentions(d, names)]
        assert found, f"{code} does not name {names}: {env['diagnostics']}"
    assert found[0]["category"] == CATEGORY[rc], found[0]
    return found[0]


def warns(result, code: str, *, rc: int | None = OK) -> dict:
    """A warning ``code`` is reported; warnings do not change the exit
    code (cli@v1 exit_codes.warnings_change_exit_code)."""
    env = h2.envelope(result)
    if rc is not None:
        assert result.returncode == rc, h1.describe_run(result)
    found = [d for d in env["diagnostics"] if d["code"] == code]
    assert found, f"no {code}: {h1.describe_run(result)}"
    assert found[0]["severity"] == "warning", found[0]
    return found[0]


def absent(result, code: str) -> None:
    env = h2.envelope(result)
    found = [d for d in env["diagnostics"] if d["code"] == code]
    assert not found, found


def mentions(diagnostic: dict, text: str) -> bool:
    """Whether any member of a diagnostic names ``text``."""
    return text in json.dumps(diagnostic, ensure_ascii=False)


def of_item(diagnostics: list[dict], code: str, name: str) -> list[dict]:
    """Diagnostics ``code`` that concern the item ``name``."""
    return [d for d in diagnostics
            if d["code"] == code and mentions(d, name)]


def not_fetched(result, upstream_name: str) -> dict:
    """``cli.upstream-not-fetched``: exit code 3, names the upstream,
    ``nextAction`` ``run-fetch``, and the fix (PK-CLI-005, PK-CLI-044)."""
    found = fails(result, NOT_FETCHED, ENVIRONMENT, names=upstream_name)
    assert found["nextAction"] == "run-fetch", found
    assert "processkit fetch" in found["fix"], found
    return found


# --------------------------------------------------------------------------
# The lock file (lock.schema.json)
# --------------------------------------------------------------------------

def lock_bytes(repo: Path) -> bytes | None:
    path = repo / LOCK
    return path.read_bytes() if path.exists() else None


def lock_doc(repo: Path) -> dict:
    """The lock, checked against its schema, its serialization
    (PK-STORE-049), and its entry order (PK-INH-040)."""
    raw = (repo / LOCK).read_bytes()
    doc = json.loads(raw)
    h1.assert_schema(doc, SLUG, "lock.schema.json")
    assert raw == h1.dump(doc).encode("utf-8"), (
        "processkit.lock is not in deterministic serialization")
    names = [e["name"] for e in doc["upstreams"]]
    assert names == sorted(set(names)), names
    assert doc["apiVersion"] == LOCK_API
    assert doc["kind"] == "Lock"
    return doc


def entries(repo: Path) -> dict[str, dict]:
    return {e["name"]: e for e in lock_doc(repo)["upstreams"]}


def edit_lock(repo: Path, change) -> None:
    """Rewrite the lock by hand, in canonical form (test setup)."""
    doc = json.loads((repo / LOCK).read_text(encoding="utf-8"))
    change(doc)
    (repo / LOCK).write_text(h1.dump(doc), encoding="utf-8")


# --------------------------------------------------------------------------
# Served items and provenance (provenance.schema.json)
# --------------------------------------------------------------------------

def location(upstream_name: str | None, source: Any, commit_id: str | None,
             path: str) -> dict:
    return {"upstream": upstream_name,
            "source": None if source is None else str(source),
            "commit": commit_id, "path": path}


def provenance(status: dict) -> dict:
    """``status.provenance``, valid against provenance.schema.json."""
    prov = status["provenance"]
    h1.assert_schema(prov, SLUG, "provenance.schema.json")
    return prov


def listing(cli, repo: Path, kind: str = "Standard", *args: str,
            rc: int | None = OK) -> dict[str, dict]:
    """Entries of ``processkit get TYPE -o json`` by name; every entry
    carries schema-valid provenance (PK-INH-015)."""
    result = cli("get", kind, *args, "-o", "json", cwd=repo)
    env = h2.envelope(result, command="get", rc=rc)
    h1.assert_schema(env["data"], "mcp-context-serving",
                     "list-result.schema.json")
    found = {}
    for entry in env["data"]["items"]:
        provenance(entry["status"])
        found[entry["ref"]["name"]] = entry
    return found


def item(cli, repo: Path, kind: str, name: str, *args: str) -> dict:
    """``processkit get TYPE NAME --level 1 -o json``: the served item
    with its full status."""
    result = cli("get", kind, name, "--level", "1", *args, "-o", "json",
                 cwd=repo)
    env = h2.envelope(result, command="get item", rc=OK)
    h1.assert_schema(env["data"]["status"], "ontology",
                     "status.schema.json")
    provenance(env["data"]["status"])
    return env["data"]


def describe(cli, repo: Path, kind: str, name: str, *args: str) -> dict:
    """``processkit describe TYPE NAME -o json``: the described item."""
    result = cli("describe", kind, name, *args, "-o", "json", cwd=repo)
    env = h2.envelope(result, command="describe", rc=OK)
    h1.assert_schema(env["data"], "mcp-context-serving",
                     "explain-result.schema.json")
    status = env["data"]["item"]["status"]
    h1.assert_schema(status, "ontology", "status.schema.json")
    provenance(status)
    return env["data"]["item"]


def origin(cli, repo: Path, kind: str, name: str) -> dict:
    return describe(cli, repo, kind, name)["status"]["provenance"][
        "origin"]


def rules(served: dict) -> list[tuple[str, str]]:
    """``(id, level)`` of the rules of a served Standard, in order."""
    return [(r["id"], r["level"]) for r in served["spec"]["rules"]]


# --------------------------------------------------------------------------
# Repositories
# --------------------------------------------------------------------------

def governing(cli, git, path: Path, *items: dict,
              tag_name: str | None = None) -> Path:
    """An initialized governing repository with ``items``, committed."""
    git.init(path)
    h1.init_repo(cli, path, "--governing")
    write(path, *items)
    git.commit_all(path, "governing content")
    if tag_name is not None:
        tag(git, path, tag_name)
    return path


def project(cli, git, path: Path, *tables: str) -> Path:
    """An initialized project repository declaring ``tables``,
    committed."""
    git.init(path)
    h1.init_repo(cli, path, "--project")
    if tables:
        set_tables(path, *tables)
    git.commit_all(path, "init project")
    return path


def secure_coding(version: str = "1.0.0") -> dict:
    return std("secure-coding", version,
               [rule("SEC-001"), rule("SEC-002", final=True)])


def api_design(version: str = "2.0.0") -> dict:
    return std("api-design", version,
               [rule("API-001"), rule("API-002", "SHOULD")])


def company_repo(cli, git, base: Path) -> Path:
    """Common fixture ``company`` (journeys.md), tagged ``v1.0.0``."""
    return governing(cli, git, base / "company", secure_coding(),
                     std("code-review"), tag_name="v1.0.0")


def platform_repo(cli, git, base: Path, company: Path) -> Path:
    """Common fixture ``platform``: declares ``company`` at ``v1.0.0``,
    fetched, locked, and committed on ``main``."""
    repo = governing(cli, git, base / "platform")
    set_tables(repo, upstream("company", company, "v1.0.0"))
    fetch_lock(cli, git, repo, commit_lock=False)
    write(repo, api_design(), std("release-notes"))
    git.commit_all(repo, "platform content and lock")
    return repo


FOUR = ("api-design", "code-review", "release-notes", "secure-coding")


@dataclass
class World:
    """The common fixture and the project of journey 1."""

    company: Path
    platform: Path
    payments: Path

    @property
    def repos(self) -> tuple[Path, Path]:
        return (self.company, self.platform)


def world(cli, git, base: Path, *, locked: bool = True,
          commit_lock: bool = True) -> World:
    """``payments-api`` declaring ``platform`` at ``main``; with
    ``locked`` it is fetched and locked (journey 1 after step 6)."""
    company = company_repo(cli, git, base)
    platform = platform_repo(cli, git, base, company)
    payments = project(cli, git, base / "payments-api",
                       upstream("platform", platform, "main"))
    if locked:
        fetch_lock(cli, git, payments, commit_lock=commit_lock)
    return World(company, platform, payments)


def relock(cli, git, repo: Path, *args: str) -> dict:
    """Fetch, ``lock --update``, and commit the lock."""
    return fetch_lock(cli, git, repo, "--update", *args)


def bump_company(cli, git, w: World, tag_name: str, *items: dict,
                 lock_args: tuple[str, ...] = ()) -> None:
    """Change ``company``, tag it, move ``platform`` to the tag, and
    commit ``platform``'s new lock on ``main``."""
    write(w.company, *items)
    git.commit_all(w.company, f"company {tag_name}")
    tag(git, w.company, tag_name)
    set_tables(w.platform, upstream("company", w.company, tag_name))
    git.commit_all(w.platform, f"company at {tag_name}")
    fetch_lock(cli, git, w.platform, *lock_args)
