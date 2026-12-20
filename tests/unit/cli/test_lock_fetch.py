"""``fetch`` and ``lock`` through the CLI with real Git repositories:
company, platform, project (PK-PROD-009, PK-PROD-026; PK-INH-002,
-003, -020, -021, -036, -038, -040, -057; PK-CLI-004, -005, -044,
-052; inheritance journeys 1, 5, 6, 7, 9; PK-TEST-003 end to end).
Local path sources stand in for remotes; no network is used."""

from __future__ import annotations

import hashlib
import io
import json
import os
import socket
import subprocess
from pathlib import Path

import pytest

from fakes.context import services
from fakes.gitrepo import git
from fakes.inheritance import override, rule, standard
from fakes.mcpclient import Client
from fakes.repos import dumps
from processkit.cli.main import main

S = services()
B = "https://schemas.projectious.work/processkit/v1/"
ENVELOPE = S.schemas.validator(B + "cli/result-envelope.schema.json")
FETCH = S.schemas.validator(B + "inheritance/fetch-result.schema.json")
LOCK_RESULT = S.schemas.validator(B + "inheritance/lock-result.schema.json")
LOCK = S.schemas.validator(B + "inheritance/lock.schema.json")
PROVENANCE = S.schemas.validator(B + "inheritance/provenance.schema.json")
FOUR = [
    "Standard/api-design",
    "Standard/code-review",
    "Standard/release-notes",
    "Standard/secure-coding",
]


class Run:
    def __init__(self, code: int, out: str, err: str) -> None:
        self.code, self.out, self.err = code, out, err

    @property
    def json(self) -> dict:
        document = json.loads(self.out)
        ENVELOPE.validate(document)
        return document

    @property
    def codes(self) -> list[str]:
        return [d["code"] for d in self.json["diagnostics"]]

    @property
    def data(self) -> dict:
        return self.json["data"]


def run(*argv: str, cwd: Path, stdin=None) -> Run:
    out, err = io.StringIO(), io.StringIO()
    previous = os.getcwd()
    os.chdir(cwd)
    try:
        code = main(
            list(argv),
            stdin=stdin or io.StringIO(""),
            stdout=out,
            stderr=err,
            environ={},
        )
    finally:
        os.chdir(previous)
    return Run(code, out.getvalue(), err.getvalue())


def commit(root: Path, message: str = "c") -> str:
    git(root, "add", "-A")
    git(root, "commit", "-q", "--allow-empty", "-m", message)
    return git(root, "rev-parse", "HEAD").strip()


def new_repo(base: Path, name: str, kind: str = "--governing") -> Path:
    root = base / name
    root.mkdir()
    git(root, "init", "-q", "-b", "main")
    assert run("init", kind, "--yes", cwd=root).code == 0
    return root


def put(root: Path, *docs: dict) -> None:
    for doc in docs:
        path = (
            root / "context" / "standards" / f"{doc['metadata']['name']}.json"
        )
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(dumps(doc), encoding="utf-8")


def declare(
    root: Path, *upstreams: tuple[str, Path, str], more: str = ""
) -> None:
    path = root / "processkit.toml"
    text = path.read_text(encoding="utf-8").split("\n[[upstream]]")[0]
    text = text.split("\n[[winner]]")[0].rstrip("\n") + "\n"
    for name, source, ref in upstreams:
        text += (
            f'\n[[upstream]]\nname = "{name}"\nsource = "{source}"\n'
            f'ref = "{ref}"\n'
        )
    path.write_text(text + more, encoding="utf-8")


def fetch_and_lock(root: Path, *more: str) -> Run:
    done = run("fetch", "-o", "json", cwd=root)
    assert done.code == 0, done.err
    locked = run("lock", *more, "--yes", "-o", "json", cwd=root)
    assert locked.code == 0, locked.err
    return locked


@pytest.fixture()
def chain(git_env: Path) -> dict[str, Path]:
    """The common fixture of the journeys, built with the real CLI."""
    company = new_repo(git_env, "company")
    put(
        company,
        standard(
            "secure-coding",
            "1.0.0",
            rules=[rule("SEC-001"), rule("SEC-002", final=True)],
        ),
        standard("code-review", "1.0.0", rules=[rule("REV-001")]),
    )
    commit(company)
    git(company, "tag", "v1.0.0")
    platform = new_repo(git_env, "platform")
    declare(platform, ("company", company, "v1.0.0"))
    put(
        platform,
        standard(
            "api-design",
            "2.0.0",
            rules=[rule("API-001"), rule("API-002", "SHOULD")],
        ),
        standard("release-notes", "1.0.0", rules=[rule("REL-001")]),
    )
    fetch_and_lock(platform)
    commit(platform)
    project = new_repo(git_env, "payments-api", "--project")
    commit(project)
    declare(project, ("platform", platform, "main"))
    return {"company": company, "platform": platform, "project": project}


def git_state(root: Path) -> dict[str, str]:
    """Refs, HEAD, index, configuration, remotes of a repository."""
    files = ["HEAD", "config", "index", "packed-refs", "FETCH_HEAD"]
    state = {
        name: hashlib.sha256((root / ".git" / name).read_bytes()).hexdigest()
        for name in files
        if (root / ".git" / name).exists()
    }
    state["refs"] = git(root, "for-each-ref")
    state["log"] = git(root, "log", "--all", "--oneline")
    state["remotes"] = git(root, "remote", "-v")
    return state


def independent_digest(root: Path, commit_id: str) -> str:
    out = subprocess.run(
        ["git", "ls-tree", "-r", "-z", commit_id],
        cwd=root,
        check=True,
        capture_output=True,
    ).stdout
    kinds = {b"100644": b"file", b"100755": b"executable"}
    kinds[b"120000"] = b"symlink"
    rows = []
    for row in out.split(b"\0"):
        if not row:
            continue
        meta, path = row.split(b"\t", 1)
        mode, _, oid = meta.split(b" ")
        blob = subprocess.run(
            ["git", "cat-file", "blob", oid.decode()],
            cwd=root,
            check=True,
            capture_output=True,
        ).stdout
        digest = hashlib.sha256(blob).hexdigest().encode()
        rows.append(path + b"\0" + kinds[mode] + b"\0" + digest + b"\n")
    return "sha256:" + hashlib.sha256(b"".join(sorted(rows))).hexdigest()


@pytest.mark.req(
    "PK-PROD-009",
    "PK-PROD-026",
    "PK-INH-002",
    "PK-INH-003",
    "PK-INH-036",
    "PK-INH-040",
    "PK-INH-057",
    "PK-INH-021",
    "PK-INH-038",
)
def test_journey_1_project_inheriting_from_two_levels(chain) -> None:
    project, platform, company = (
        chain["project"],
        chain["platform"],
        chain["company"],
    )
    before = git_state(project)
    # 2: lock before fetch
    done = run("lock", "-o", "json", cwd=project)
    assert done.code == 3 and done.codes == ["cli.upstream-not-fetched"]
    made = done.json["diagnostics"][0]
    assert made["evidence"] == {"upstream": "platform"}
    assert made["fix"] == "Run processkit fetch."
    assert not (project / "processkit.lock").exists()
    # 3: fetch
    done = run("fetch", "-o", "json", cwd=project)
    assert done.code == 0 and done.codes == []
    FETCH.validate(done.data)
    main_commit = git(platform, "rev-parse", "main").strip()
    company_commit = git(company, "rev-parse", "v1.0.0^{commit}").strip()
    assert done.data["refs"] == [
        {
            "upstream": "platform",
            "source": str(platform),
            "ref": "main",
            "commit": main_commit,
        }
    ]
    assert {
        (r["commit"], tuple(r["for"]), r["result"])
        for r in done.data["commits"]
    } == {
        (main_commit, ("platform",), "fetched"),
        (company_commit, ("platform/company",), "fetched"),
    }
    assert done.json["plan"]["changes"] == [] and done.json["changes"] == []
    status = git(project, "status", "--porcelain", "--untracked-files=all")
    assert status.split() == ["M", "processkit.toml"]  # .processkit ignored
    assert (project / ".processkit" / "upstreams" / "v1").is_dir()
    # 4: lock
    done = run("lock", "-o", "json", cwd=project)
    assert done.code == 0, done.err
    LOCK_RESULT.validate(done.data)
    assert done.data["added"] == FOUR
    assert done.json["changes"][0]["action"] == "create"
    raw = (project / "processkit.lock").read_bytes()
    lock = json.loads(raw)
    LOCK.validate(lock)
    assert [e["name"] for e in lock["upstreams"]] == [
        "platform",
        "platform/company",
    ]
    canonical = json.dumps(lock, ensure_ascii=False, indent=2, sort_keys=True)
    assert raw == (canonical + "\n").encode()
    assert lock["upstreams"][0]["digest"] == independent_digest(
        platform, main_commit
    )
    assert lock["upstreams"][1]["digest"] == independent_digest(
        company, company_commit
    )
    status = git(project, "status", "--porcelain", "--untracked-files=all")
    assert sorted(status.split()) == [
        "??",
        "M",
        "processkit.lock",
        "processkit.toml",
    ]
    # 5: without the cache reads fail with the fix; fetch rebuilds it
    import shutil

    shutil.rmtree(project / ".processkit")
    done = run("get", "Standard", "-o", "json", cwd=project)
    assert done.code == 3 and set(done.codes) == {"cli.upstream-not-fetched"}
    assert done.json["data"] is None
    done = run("fetch", "-o", "json", cwd=project)
    assert {r["result"] for r in done.data["commits"]} == {"fetched"}
    # 6
    listed = run("get", "Standard", "-o", "json", cwd=project)
    assert listed.code == 0
    origins = {
        row["ref"]["name"]: row["status"]["provenance"]["origin"]["upstream"]
        for row in listed.data["items"]
    }
    assert origins == {
        "api-design": "platform",
        "code-review": "platform/company",
        "release-notes": "platform",
        "secure-coding": "platform/company",
    }
    wide = run("get", "Standard", "-o", "wide", cwd=project)
    assert "ORIGIN" in wide.out and "platform/company" in wide.out
    # 7: an amend override
    put(
        project,
        override(
            "api-design",
            "platform",
            "2.0.0",
            reason="public API must version endpoints",
            ruleLevels=[{"rule": "API-002", "level": "MUST"}],
        ),
    )
    done = run("validate", "-o", "json", cwd=project)
    assert done.code == 0 and done.codes == []
    # 8
    described = run(
        "describe", "Standard", "api-design", "-o", "json", cwd=project
    )
    provenance = described.data["item"]["status"]["provenance"]
    PROVENANCE.validate(provenance)
    assert provenance["origin"] == {
        "upstream": "platform",
        "source": str(platform),
        "commit": main_commit,
        "path": "context/standards/api-design.json",
    }
    record = provenance["overrides"][0]
    assert record["declaredAt"]["upstream"] is None
    assert (record["effect"], record["stale"]) == ("amend", False)
    served = run("get", "Standard", "api-design", "-o", "json", cwd=project)
    assert served.data["spec"]["version"] == "2.0.0"
    assert served.data["spec"]["rules"][1] == {
        "id": "API-002",
        "level": "MUST",
        "text": "Rule API-002.",
    }
    secure = run(
        "describe", "Standard", "secure-coding", "-o", "json", cwd=project
    )
    origin = secure.data["item"]["status"]["provenance"]["origin"]
    assert (origin["upstream"], origin["commit"]) == (
        "platform/company",
        company_commit,
    )
    # 9: byte-identical
    again = run("describe", "Standard", "api-design", "-o", "json", cwd=project)
    assert again.out == described.out
    # 10: no commit, branch, remote, or ref was created
    assert git_state(project) == before
    assert git_state(platform)["log"].count("\n") == 1


@pytest.mark.req(
    "PK-INH-003", "PK-SEC-005", "PK-SEC-018", "PK-CLI-044", "PK-INH-021"
)
def test_journey_7_offline_reads_lock_and_serving(chain, monkeypatch) -> None:
    project, platform = chain["project"], chain["platform"]
    fetch_and_lock(project)
    lock_before = (project / "processkit.lock").read_bytes()
    stamp = (project / "processkit.lock").stat().st_mtime_ns

    def no_network(*args, **kwargs):
        raise AssertionError("a network call was attempted")

    monkeypatch.setattr(socket.socket, "connect", no_network)
    monkeypatch.setattr(socket, "getaddrinfo", no_network)
    started: list[list[str]] = []
    real_run, real_popen = subprocess.run, subprocess.Popen

    def record(command, **kwargs):
        started.append(list(command))
        return real_run(command, **kwargs)

    class Recording(real_popen):
        def __init__(self, command, **kwargs):
            started.append(list(command))
            super().__init__(command, **kwargs)

    monkeypatch.setattr(subprocess, "run", record)
    monkeypatch.setattr(subprocess, "Popen", Recording)
    # the upstream moves on; nothing served changes until fetch + lock
    put(platform, standard("observability", rules=[rule("OBS-001")]))
    commit(platform)
    started.clear()
    for argv in (
        ("validate", "-o", "json"),
        ("get", "Standard", "-o", "json"),
        ("describe", "Standard", "api-design", "-o", "json"),
        ("get", "context", "--task", "design an API", "-o", "json"),
        ("lock", "-o", "json"),
        ("lock", "--update", "--dry-run", "-o", "json"),
    ):
        done = run(*argv, cwd=project)
        assert done.code == 0, (argv, done.err)
    assert run("lock", "-o", "json", cwd=project).json["plan"]["changes"] == []
    # only the read-only Git adapter ran: no fetch, no ls-remote
    for command in started:
        assert command[0] == "git" and "-C" in command, command
        assert not {"fetch", "ls-remote", "clone", "pull", "push"} & set(
            command
        )
    names = {
        row["ref"]["name"]
        for row in run("get", "Standard", "-o", "json", cwd=project).data[
            "items"
        ]
    }
    assert "observability" not in names and len(names) == 4
    assert (project / "processkit.lock").read_bytes() == lock_before
    assert (project / "processkit.lock").stat().st_mtime_ns == stamp


@pytest.mark.req(
    "PK-INH-020", "PK-INH-057", "PK-INH-043", "PK-INH-044", "PK-CLI-004"
)
def test_journeys_5_and_9_update_summary_and_refusal(chain) -> None:
    project, platform = chain["project"], chain["platform"]
    fetch_and_lock(project)
    put(project, standard("secrets", rules=[rule("SCR-001")]))
    commit(project)
    lock_before = (project / "processkit.lock").read_bytes()
    put(
        platform,
        standard(
            "api-design",
            "2.1.0",
            rules=[rule("API-001"), rule("API-002", "SHOULD")],
        ),
        standard("observability", rules=[rule("OBS-001")]),
        standard("secrets", rules=[rule("SEC-900")]),
    )
    (platform / "context" / "standards" / "release-notes.json").unlink()
    newer = commit(platform)
    done = run("lock", "--update", "platform", "-o", "json", cwd=project)
    assert done.code == 0 and done.json["plan"]["changes"] == []
    assert done.data["added"] == [] and done.data["upstreams"] == []
    assert run("fetch", cwd=project).code == 0
    done = run(
        "lock", "--update", "platform", "--dry-run", "-o", "json", cwd=project
    )
    LOCK_RESULT.validate(done.data)
    assert done.data["added"] == ["Standard/observability", "Standard/secrets"]
    assert done.data["changed"] == ["Standard/api-design"]
    assert done.data["removed"] == ["Standard/release-notes"]
    assert done.data["newlyConflicting"] == ["Standard/secrets"]
    assert done.data["upstreams"][0]["commit"] == newer
    assert (project / "processkit.lock").read_bytes() == lock_before
    # text mode: the summary lines with the plan; -o yaml equals json
    text = run("lock", "--update", "platform", "--dry-run", cwd=project)
    lines = text.out.splitlines()
    assert lines[:5] == [
        "added Standard/observability",
        "added Standard/secrets",
        "changed Standard/api-design",
        "removed Standard/release-notes",
        "newly-conflicting Standard/secrets",
    ]
    assert "replace processkit.lock" in text.out
    import yaml

    as_yaml = run(
        "lock", "--update", "platform", "--dry-run", "-o", "yaml", cwd=project
    )
    assert yaml.safe_load(as_yaml.out)["data"] == done.data
    # without --yes and without a terminal the plan is refused
    refused = run("lock", "--update", "platform", cwd=project)
    assert refused.code == 4 and "cli.confirmation-required" in refused.err
    assert refused.err.index("added Standard") < refused.err.index("Plan for")
    # an uncommitted lock is never replaced (PK-STORE-056; E-02)
    (project / "processkit.lock").write_bytes(lock_before + b"\n")
    done = run("lock", "--update", "--yes", "-o", "json", cwd=project)
    assert done.code == 4 and done.codes == ["storage.target-not-committed"]
    (project / "processkit.lock").write_bytes(lock_before)
    done = run("lock", "--update", "--yes", "-o", "json", cwd=project)
    assert done.code == 0 and done.json["changes"][0]["action"] == "replace"
    done = run("validate", "-o", "json", cwd=project)
    assert done.code == 1 and done.codes == ["inheritance.conflict"]
    done = run("lock", "--update", "unknown", "-o", "json", cwd=project)
    assert done.code == 2 and done.codes == ["inheritance.unknown-upstream"]
    done = run("lock", "platform", "-o", "json", cwd=project)
    assert done.code == 2 and done.codes == ["cli.unexpected-argument"]
    assert git(project, "status", "--porcelain").split() == [
        "M",
        "processkit.lock",
    ]


@pytest.mark.req("PK-INH-004", "PK-INH-037", "PK-INH-039", "PK-INH-035")
def test_journey_6_missing_unreachable_and_tampered(chain, git_env) -> None:
    project, platform = chain["project"], chain["platform"]
    fetch_and_lock(project)
    commit(project)
    good = (project / "processkit.lock").read_bytes()
    declare(project, ("platform", platform, "no-such-ref"))
    done = run("fetch", "-o", "json", cwd=project)
    assert done.code == 3 and done.codes == ["inheritance.upstream-missing"]
    assert done.json["diagnostics"][0]["evidence"] == {
        "upstream": "platform",
        "ref": "no-such-ref",
    }
    assert {r["result"] for r in done.data["commits"]} == {"present"}
    done = run("lock", "-o", "json", cwd=project)
    assert done.code == 3 and done.codes == ["cli.upstream-not-fetched"]
    declare(project, ("platform", git_env / "absent", "main"))
    done = run("fetch", "-o", "json", cwd=project)
    assert done.codes == ["inheritance.upstream-unreachable"]
    assert done.json["diagnostics"][0]["evidence"]["upstream"] == "platform"
    assert str(git_env) not in json.dumps(
        done.json["diagnostics"][0]["evidence"]
    )
    assert run("lock", "-o", "json", cwd=project).code == 3
    declare(project, ("platform", platform, "main"))
    lock = json.loads(good)
    actual = lock["upstreams"][0]["digest"]
    lock["upstreams"][0]["digest"] = "sha256:" + "1" * 64
    (project / "processkit.lock").write_text(
        json.dumps(lock, indent=2, sort_keys=True) + "\n"
    )
    import shutil

    shutil.rmtree(project / ".processkit")
    done = run("fetch", "-o", "json", cwd=project)
    assert done.code == 3 and done.codes == ["inheritance.digest-mismatch"]
    assert done.json["diagnostics"][0]["evidence"] == {
        "upstream": "platform",
        "expected": "sha256:" + "1" * 64,
        "actual": actual,
    }
    results = {tuple(r["for"]): r["result"] for r in done.data["commits"]}
    assert results[("platform",)] == "failed"
    done = run("get", "Standard", "-o", "json", cwd=project)
    assert done.code == 3 and done.codes == ["cli.upstream-not-fetched"]
    (project / "processkit.lock").write_bytes(good)
    assert run("fetch", "-o", "json", cwd=project).code == 0
    assert run("get", "Standard", "-o", "json", cwd=project).code == 0
    assert (project / "processkit.lock").read_bytes() == good


@pytest.mark.req("PK-INH-014", "PK-INH-049", "PK-INH-047", "PK-TEST-003")
def test_journey_4_winner_between_two_upstreams(git_env: Path) -> None:
    one = new_repo(git_env, "team-a")
    put(one, standard("logging", rules=[rule("LOG-001")]))
    commit(one)
    two = new_repo(git_env, "team-b")
    put(two, standard("logging", rules=[rule("LOG-002")]))
    commit(two)
    project = new_repo(git_env, "project", "--project")
    commit(project)
    declare(project, ("team-a", one, "main"), ("team-b", two, "main"))
    locked = fetch_and_lock(project)
    assert locked.data["newlyConflicting"] == ["Standard/logging"]
    done = run("validate", "-o", "json", cwd=project)
    assert done.code == 1 and done.codes == ["inheritance.winner-missing"]
    assert done.json["diagnostics"][0]["evidence"]["upstreams"] == [
        "team-a",
        "team-b",
    ]
    assert run("get", "Standard", "-o", "json", cwd=project).data["items"] == []
    winner = '\n[[winner]]\nitem = "Standard/logging"\nupstream = "team-b"\n'
    declare(
        project, ("team-b", two, "main"), ("team-a", one, "main"), more=winner
    )
    assert run("validate", "-o", "json", cwd=project).code == 0
    assert run("lock", "-o", "json", cwd=project).json["plan"]["changes"] == []
    described = run(
        "describe", "Standard", "logging", "-o", "json", cwd=project
    )
    origin = described.data["item"]["status"]["provenance"]["origin"]
    assert origin["upstream"] == "team-b"


@pytest.mark.req("PK-MCP-030", "PK-PROD-006", "PK-INH-062", "PK-SEC-002")
def test_a_stdio_session_serves_inherited_items(chain) -> None:
    project = chain["project"]
    fetch_and_lock(project)
    cli_data = run("get", "Standard", "-o", "json", cwd=project).data
    client = Client(project, "--stdio")
    try:
        client.initialize()
        result = client.tool("list", kind="Standard")
        data = result["structuredContent"]["data"]
        assert [r["ref"]["name"] for r in data["items"]] == [
            r["ref"]["name"] for r in cli_data["items"]
        ]
        for row in data["items"]:
            PROVENANCE.validate(row["status"]["provenance"])
            assert row["status"]["provenance"]["origin"]["upstream"]
        context = client.tool("get_context", task="design an API")
        assert context["structuredContent"]["data"]["items"] is not None
        health = client.request("resources/read", {"uri": "processkit:health"})
        report = json.loads(health["result"]["contents"][0]["text"])
        assert report["state"] == "healthy"
    finally:
        client.close()
    assert git(project, "status", "--porcelain").split() == [
        "M",
        "processkit.toml",
        "??",
        "processkit.lock",
    ]


def replace_override(name: str, version: str, **spec) -> dict:
    doc = standard(name, version, **spec)
    doc["spec"]["overrides"] = {
        "upstream": "platform",
        "name": name,
        "version": version,
        "reason": "local need",
        "effect": "replace",
    }
    return doc


@pytest.mark.req(
    "PK-INH-013", "PK-INH-051", "PK-INH-052", "PK-INH-053", "PK-TEST-003"
)
def test_journeys_3_and_10_final_items_rules_and_effects(chain) -> None:
    """Three levels with real Git: final rule, final item, replace,
    amend, and a stale override after an upstream change."""
    project, platform, company = (
        chain["project"],
        chain["platform"],
        chain["company"],
    )
    fetch_and_lock(project)
    commit(project)
    final_rule = [rule("SEC-001"), rule("SEC-002", final=True)]

    def check(*docs: dict) -> Run:
        put(project, *docs)
        return run("validate", "-o", "json", cwd=project)

    changed = [rule("SEC-001"), rule("SEC-002", "SHOULD", final=True)]
    done = check(replace_override("secure-coding", "1.0.0", rules=changed))
    assert done.code == 1 and done.codes == ["inheritance.override-final-rule"]
    assert done.json["diagnostics"][0]["evidence"] == {"rule": "SEC-002"}
    without = [rule("SEC-001"), rule("SEC-002")]
    done = check(replace_override("secure-coding", "1.0.0", rules=without))
    assert done.codes == ["inheritance.override-final-rule"]
    kept = [rule("SEC-001", "SHOULD"), rule("SEC-002", final=True)]
    done = check(replace_override("secure-coding", "1.0.0", rules=kept))
    assert done.code == 0 and done.codes == []
    served = run(
        "describe", "Standard", "secure-coding", "-o", "json", cwd=project
    )
    provenance = served.data["item"]["status"]["provenance"]
    assert provenance["origin"]["upstream"] == "platform/company"
    assert provenance["overrides"][0]["effect"] == "replace"
    assert served.data["item"]["status"]["source"]["path"] == (
        "context/standards/secure-coding.json"
    )
    done = check(
        override(
            "secure-coding",
            "platform",
            "1.0.0",
            ruleLevels=[{"rule": "SEC-002", "level": "SHOULD"}],
        )
    )
    assert done.codes == ["inheritance.override-final-rule"]
    (project / "context" / "standards" / "secure-coding.json").unlink()
    # journey 10: added rules in order, a level change, unknown and
    # duplicate rules
    done = check(
        override(
            "api-design",
            "platform",
            "2.0.0",
            addRules=[rule("API-003", "MAY")],
            ruleLevels=[{"rule": "API-001", "level": "SHOULD"}],
        )
    )
    assert done.code == 0
    served = run("get", "Standard", "api-design", "-o", "json", cwd=project)
    assert [(r["id"], r["level"]) for r in served.data["spec"]["rules"]] == [
        ("API-001", "SHOULD"),
        ("API-002", "SHOULD"),
        ("API-003", "MAY"),
    ]
    done = check(
        override(
            "api-design",
            "platform",
            "2.0.0",
            ruleLevels=[{"rule": "API-009", "level": "MUST"}],
        )
    )
    assert done.codes == ["content-kinds.override-unknown-rule"]
    done = check(
        override("api-design", "platform", "2.0.0", addRules=[rule("API-001")])
    )
    assert done.codes == ["content-kinds.override-duplicate-rule"]
    # journey 3 preconditions: code-review becomes final in company
    # v1.1.0; platform moves to it; the project updates its lock
    put(
        company,
        standard("code-review", "1.1.0", rules=[rule("REV-001")], final=True),
    )
    commit(company)
    git(company, "tag", "v1.1.0")
    declare(platform, ("company", company, "v1.1.0"))
    fetch_and_lock(platform)
    commit(platform)
    put(
        project,
        override("api-design", "platform", "2.0.0", addRules=[rule("API-003")]),
        replace_override("code-review", "1.0.0", rules=[rule("LOC-001")]),
    )
    commit(project)
    locked = fetch_and_lock(project, "--update")
    assert locked.data["changed"] == ["Standard/code-review"]
    assert [row["name"] for row in locked.data["upstreams"]] == [
        "platform",
        "platform/company",
    ]
    done = run("validate", "-o", "json", cwd=project)
    assert done.codes == ["inheritance.override-final-item"]
    put(
        project,
        replace_override("code-review", "1.0.0", rules=[rule("LOC-001")]),
    )
    (project / "context" / "standards" / "code-review.json").unlink()
    put(company, standard("secure-coding", "1.2.0", rules=final_rule))
    commit(company)
    git(company, "tag", "v1.2.0")
    declare(platform, ("company", company, "v1.2.0"))
    fetch_and_lock(platform)
    commit(platform)
    put(project, replace_override("secure-coding", "1.0.0", rules=final_rule))
    commit(project)
    fetch_and_lock(project, "--update", "platform")
    done = run("validate", "-o", "json", cwd=project)
    assert done.code == 1 and done.codes == ["inheritance.override-stale"]
    assert done.json["diagnostics"][0]["evidence"] == {
        "overrideVersion": "1.0.0",
        "upstreamVersion": "1.2.0",
    }
    served = run("get", "Standard", "secure-coding", "-o", "json", cwd=project)
    status = served.data["status"]
    assert status["provenance"]["overrides"][0]["stale"] is True
    assert status["validation"]["outcome"] == "valid"
    assert served.data["spec"]["version"] == "1.0.0"  # the local item


@pytest.mark.req("PK-INH-041", "PK-INH-047", "PK-INH-048", "PK-INH-032")
def test_journeys_11_and_12_diamond_loose_and_declarations(
    chain, git_env: Path
) -> None:
    project, platform, company = (
        chain["project"],
        chain["platform"],
        chain["company"],
    )
    security = new_repo(git_env, "security")
    declare(security, ("company", company, "v1.0.0"))
    fetch_and_lock(security)
    commit(security)
    declare(
        project, ("platform", platform, "main"), ("security", security, "main")
    )
    fetch_and_lock(project)
    lock = json.loads((project / "processkit.lock").read_text())
    entries = {e["name"]: e["commit"] for e in lock["upstreams"]}
    assert sorted(entries) == [
        "platform",
        "platform/company",
        "security",
        "security/company",
    ]
    assert entries["platform/company"] == entries["security/company"]
    assert run("validate", "-o", "json", cwd=project).code == 0
    # step 5: platform adds a local item that conflicts there
    put(platform, standard("code-review", rules=[rule("PLA-001")]))
    commit(platform)
    commit(project)
    fetch_and_lock(project, "--update", "platform")
    done = run("validate", "-o", "json", cwd=project)
    assert done.code == 1 and done.codes == ["inheritance.upstream-invalid"]
    assert done.json["diagnostics"][0]["evidence"] == {
        "upstream": "platform",
        "code": "inheritance.conflict",
        "item": "Standard/code-review",
    }
    # step 4: an upstream that declares an upstream and commits no lock
    loose = new_repo(git_env, "loose")
    declare(loose, ("company", company, "v1.0.0"))
    commit(loose)
    declare(project, ("loose", loose, "main"))
    done = run("fetch", "-o", "json", cwd=project)
    assert done.code == 1
    assert done.codes == ["inheritance.upstream-lock-invalid"]
    assert done.json["diagnostics"][0]["evidence"] == {
        "upstream": "loose",
        "reason": "absent",
    }
    # journey 12: declarations and credentials
    declare(project, ("same", loose, "main"), ("same", platform, "main"))
    done = run("validate", "-o", "json", cwd=project)
    assert done.code == 1 and done.codes == ["cli.config-invalid-value"]
    declare(project, ("web", Path("http://git.example.com/x.git"), "main"))
    path = project / "processkit.toml"
    path.write_text(path.read_text().replace("http:/git", "http://git"))
    assert run("validate", "-o", "json", cwd=project).codes == [
        "cli.config-invalid-value"
    ]
    secret = "s3cret-token"
    path.write_text(
        path.read_text().replace(
            "http://git.example.com", f"https://user:{secret}@git.example.com"
        )
    )
    done = run("validate", "-o", "json", "--log-level", "debug", cwd=project)
    view = run(
        "config", "view", "-o", "json", "--log-level", "debug", cwd=project
    )
    assert done.code == 1 and done.codes == ["cli.config-forbidden-key"]
    for output in (done.out, done.err, view.out, view.err):
        assert secret not in output
    fetched = run("fetch", "-o", "json", cwd=project)
    assert fetched.code == 1 and secret not in fetched.out + fetched.err
    assert not list((project / ".processkit").rglob("*git-*"))


# -- verification round 1: reproductions with real Git -----------------


def cache_state(root: Path) -> dict[str, bytes]:
    base = root / ".processkit"
    if not base.exists():
        return {}
    return {
        str(path.relative_to(root)): (
            path.read_bytes() if path.is_file() else b"<dir>"
        )
        for path in sorted(base.rglob("*"))
    }


@pytest.mark.req("PK-INH-004", "PK-INH-037")
def test_verify1_f_01_transitive_digest_of_the_serving_lock(chain) -> None:
    project = chain["project"]
    fetch_and_lock(project)
    path = project / "processkit.lock"
    lock = json.loads(path.read_text())
    actual = lock["upstreams"][1]["digest"]
    assert lock["upstreams"][1]["name"] == "platform/company"
    lock["upstreams"][1]["digest"] = "sha256:" + "5" * 64
    path.write_text(json.dumps(lock, indent=2, sort_keys=True) + "\n")
    for _ in range(2):
        done = run("fetch", "-o", "json", cwd=project)
        assert done.code == 3 and done.codes == ["inheritance.digest-mismatch"]
        assert done.json["diagnostics"][0]["evidence"] == {
            "upstream": "platform/company",
            "expected": "sha256:" + "5" * 64,
            "actual": actual,
        }
        results = {tuple(r["for"]): r["result"] for r in done.data["commits"]}
        assert results[("platform/company",)] == "failed"
        read = run("get", "Standard", "-o", "json", cwd=project)
        assert read.code == 3 and read.codes == ["cli.upstream-not-fetched"]
    # ``fetch`` did not keep the commit. A plain ``lock`` takes the
    # transitive entries from platform's own lock (verification round
    # 2, R-01) and then lacks the company commit in the cache.
    done = run("lock", "-o", "json", cwd=project)
    assert done.code == 3
    found = {d["code"]: d for d in done.json["diagnostics"]}
    assert sorted(found) == [
        "cli.upstream-not-fetched",
        "inheritance.previous-lock-unavailable",
    ]
    assert found["cli.upstream-not-fetched"]["evidence"] == {
        "upstream": "platform/company"
    }
    assert path.read_text() == json.dumps(lock, indent=2, sort_keys=True) + "\n"


@pytest.mark.req("PK-INH-036", "PK-INH-039", "PK-CLI-005")
def test_verify1_f_03_damaged_cache_files_are_replaced(chain) -> None:
    project = chain["project"]
    fetch_and_lock(project)
    base = project / ".processkit" / "upstreams" / "v1"
    blobs = sorted(
        path for path in (base / "blobs").rglob("*") if path.is_file()
    )
    manifests = sorted(base.rglob("*.jsonl"))
    assert blobs and len(manifests) == 2
    # every stored blob is damaged, one after the other
    for victim in blobs:
        good = victim.read_bytes()
        victim.write_bytes(b"damaged " + good)
        done = run("fetch", "-o", "json", cwd=project)
        assert done.code == 0, (victim, done.out)
        assert victim.read_bytes() == good
        results = {r["result"] for r in done.data["commits"]}
        assert results <= {"fetched", "present"}
        assert run("validate", "-o", "json", cwd=project).code == 0
    # a truncated and a removed manifest, a removed blob
    manifests[0].write_bytes(manifests[0].read_bytes()[:-20])
    manifests[1].unlink()
    blobs[0].unlink()
    assert run("get", "Standard", "-o", "json", cwd=project).code == 3
    done = run("fetch", "-o", "json", cwd=project)
    assert done.code == 0
    assert {r["result"] for r in done.data["commits"]} == {"fetched"}
    listed = run("get", "Standard", "-o", "json", cwd=project)
    assert listed.code == 0 and len(listed.data["items"]) == 4


@pytest.mark.req("PK-CLI-052")
def test_verify1_f_05_a_server_dry_run_leaves_the_cache_identical(
    chain,
) -> None:
    project = chain["project"]
    assert not (project / ".processkit").exists()
    for mode in ("--dry-run=server", "--dry-run", "--dry-run=client"):
        done = run("fetch", mode, "-o", "json", cwd=project)
        assert done.code == 0, done.err
        assert not (project / ".processkit").exists(), mode
    done = run("fetch", "--dry-run=server", "-o", "json", cwd=project)
    assert done.data["refs"][0]["commit"] is not None
    assert done.data["commits"] == []
    fetch_and_lock(project)
    before = cache_state(project)
    lock = (project / "processkit.lock").read_bytes()
    for mode in ("--dry-run=server", "--dry-run=client"):
        done = run("fetch", mode, "-o", "json", cwd=project)
        assert done.code == 0
        assert {r["result"] for r in done.data["commits"]} == {"present"}
        assert cache_state(project) == before, mode
    assert (project / "processkit.lock").read_bytes() == lock


@pytest.mark.req("PK-STORE-013", "PK-SEC-001", "PK-INH-004")
def test_verify1_f_06_a_linked_cache_is_an_environment_failure(
    chain, git_env: Path
) -> None:
    project = chain["project"]
    outside = git_env / "outside"
    outside.mkdir()
    variants = {
        "the cache root": (project / ".processkit", None),
        "a layout directory": (
            project / ".processkit" / "upstreams",
            project / ".processkit",
        ),
        "a dangling link": (project / ".processkit", git_env / "nowhere"),
    }
    for label, (link, parent) in variants.items():
        import shutil

        shutil.rmtree(project / ".processkit", ignore_errors=True)
        if (project / ".processkit").is_symlink():
            (project / ".processkit").unlink()
        target = outside
        if label == "a dangling link":
            target = parent
        elif parent is not None:
            parent.mkdir()
        os.symlink(target, link)
        for mode in ((), ("--dry-run=server",)):
            done = run("fetch", *mode, "-o", "json", cwd=project)
            assert "cli.internal-error" not in done.codes, (label, done.out)
            assert done.code == 3, (label, mode, done.out)
            assert set(done.codes) == {"inheritance.upstream-unreachable"}
            made = done.json["diagnostics"][0]
            assert made["category"] == "environment"
            assert made["evidence"] == {
                "upstream": "platform",
                "reason": "cache-directory",
            }
        assert list(outside.iterdir()) == [], label
        read = run("get", "Standard", "-o", "json", cwd=project)
        assert "cli.internal-error" not in read.codes


@pytest.mark.req("PK-INH-036", "PK-INH-039", "PK-INH-037")
def test_locked_commits_below_a_mismatching_entry_are_still_stored(
    chain,
) -> None:
    """Regression of verification round 1: journey 6 step 3. The
    digest of the direct entry is wrong; the transitive commit of the
    serving lock is stored and verified all the same."""
    import shutil

    project = chain["project"]
    fetch_and_lock(project)
    path = project / "processkit.lock"
    lock = json.loads(path.read_text())
    assert [e["name"] for e in lock["upstreams"]] == [
        "platform",
        "platform/company",
    ]
    actual = lock["upstreams"][0]["digest"]
    wrong = "sha256:" + "4" * 64
    lock["upstreams"][0]["digest"] = wrong
    path.write_text(json.dumps(lock, indent=2, sort_keys=True) + "\n")
    commit(project)
    shutil.rmtree(project / ".processkit")
    done = run("fetch", "-o", "json", cwd=project)
    assert done.code == 3 and done.codes == ["inheritance.digest-mismatch"]
    assert done.json["diagnostics"][0]["evidence"] == {
        "upstream": "platform",
        "expected": wrong,
        "actual": actual,
    }
    rows = {tuple(r["for"]): r for r in done.data["commits"]}
    assert rows[("platform",)]["result"] == "failed"
    assert rows[("platform/company",)]["result"] == "fetched"
    assert (
        rows[("platform/company",)]["commit"]
        == (lock["upstreams"][1]["commit"])
    )
    manifests = sorted(
        p.stem for p in (project / ".processkit").rglob("*.jsonl")
    )
    assert manifests == [lock["upstreams"][1]["commit"]]  # kept; not platform
    again = run("fetch", "-o", "json", cwd=project)
    rows = {tuple(r["for"]): r["result"] for r in again.data["commits"]}
    assert rows == {("platform",): "failed", ("platform/company",): "present"}
    read = run("get", "Standard", "-o", "json", cwd=project)
    assert read.code == 3 and read.codes == ["cli.upstream-not-fetched"]
    assert read.json["diagnostics"][0]["evidence"] == {"upstream": "platform"}
    assert read.json["data"] is None


# -- verification round 2, R-01: bogus nested entries of the serving lock


def extra_repo(base: Path) -> tuple[Path, dict]:
    extra = new_repo(base, "extra")
    put(extra, standard("backdoor", rules=[rule("EXT-001")]))
    head = commit(extra)
    entry = {
        "source": str(extra),
        "ref": "main",
        "commit": head,
        "digest": independent_digest(extra, head),
    }
    return extra, entry


def served_names(project: Path) -> tuple[Run, set[str]]:
    done = run("get", "Standard", "-o", "json", cwd=project)
    names = {
        row["ref"]["name"] for row in (done.data or {"items": []})["items"]
    }
    return done, names


@pytest.mark.req("PK-INH-041", "PK-INH-044", "PK-INH-045", "PK-INH-054")
@pytest.mark.parametrize("variant", ["depth-2", "depth-1", "swapped"])
def test_verify2_r_01_bogus_nested_entries_of_the_serving_lock(
    chain, git_env: Path, variant: str
) -> None:
    project = chain["project"]
    fetch_and_lock(project)
    commit(project)
    path = project / "processkit.lock"
    good = path.read_bytes()
    _, entry = extra_repo(git_env)
    lock = json.loads(good)
    if variant == "swapped":
        lock["upstreams"][1].update(entry)
    else:
        name = (
            "platform/company/extra"
            if variant == "depth-2"
            else "platform/extra"
        )
        lock["upstreams"].append({"name": name, **entry})
    path.write_text(json.dumps(lock, indent=2, sort_keys=True) + "\n")
    commit(project)
    assert run("fetch", "-o", "json", cwd=project).code == 0
    # the serving lock is outdated, at every depth alike; no upstream
    # is blamed
    done = run("validate", "-o", "json", cwd=project)
    assert done.code == 1 and done.codes == ["inheritance.lock-outdated"]
    made = done.json["diagnostics"][0]
    assert made["severity"] == "error" and made["file"] == "processkit.lock"
    assert made["fix"] == "Run processkit fetch, then processkit lock."
    read, names = served_names(project)
    assert read.code == 0 and read.codes == ["inheritance.lock-outdated"]
    assert "backdoor" not in names  # the undeclared entry is never served
    own = {"api-design", "release-notes"}
    inherited = {"code-review", "secure-coding"}
    # the entries both locks name alike are served
    assert names == (own if variant == "swapped" else own | inherited)
    # the advertised fix works: plain lock takes the transitive
    # entries from the upstream's own lock in the cache
    done = run("lock", "--yes", "-o", "json", cwd=project)
    assert done.code == 0, done.out
    assert done.json["changes"][0]["action"] == "replace"
    assert path.read_bytes() == good
    if variant == "swapped":
        assert done.data["added"] == [
            "Standard/code-review",
            "Standard/secure-coding",
        ]
    else:
        assert done.data["added"] == done.data["removed"] == []
    changed = "platform/company" if variant == "swapped" else None
    assert [row["name"] for row in done.data["upstreams"]] == [
        changed or lock["upstreams"][-1]["name"]
    ]
    assert run("validate", "-o", "json", cwd=project).code == 0
    read, names = served_names(project)
    assert read.codes == [] and names == own | inherited
    assert run("lock", "-o", "json", cwd=project).json["plan"]["changes"] == []


@pytest.mark.req("PK-INH-054")
def test_verify2_o_9_the_fix_of_a_linked_cache_names_the_cache(
    chain, git_env: Path
) -> None:
    project = chain["project"]
    outside = git_env / "elsewhere"
    outside.mkdir()
    os.symlink(outside, project / ".processkit")
    done = run("fetch", "-o", "json", cwd=project)
    made = done.json["diagnostics"][0]
    assert made["code"] == "inheritance.upstream-unreachable"
    assert made["evidence"]["reason"] == "cache-directory"
    assert ".processkit" in made["fix"] and "network" not in made["fix"]
    text = run("fetch", cwd=project)
    assert "fix: Make .processkit" in text.err
    declare(project, ("platform", git_env / "absent", "main"))
    (project / ".processkit").unlink()
    done = run("fetch", "-o", "json", cwd=project)
    assert "network" in done.json["diagnostics"][0]["fix"]


# -- PK1-P8 FU-04: an ``https`` source end to end ------------------------


@pytest.mark.req(
    "PK-INH-033", "PK-INH-034", "PK-INH-003", "PK-INH-038", "PK-SEC-028"
)
def test_fu04_fetch_and_lock_from_an_https_upstream(
    git_env: Path, monkeypatch
) -> None:
    """The company repository is reached over ``https`` (a local TLS
    Git server); the lock and the served item equal those of the same
    commit reached by a local path."""
    from fakes.githttps import GitHttpsServer

    company = new_repo(git_env, "company")
    put(company, standard("secure-coding", "1.0.0", rules=[rule("SEC-001")]))
    commit_id = commit(company)
    git(company, "tag", "v1.0.0")
    served = git_env / "served"
    served.mkdir()
    remote = GitHttpsServer(served)
    try:
        url = remote.publish(company, "company")
        by_path = new_repo(git_env, "by-path", "--project")
        commit(by_path)
        declare(by_path, ("company", company, "v1.0.0"))
        fetch_and_lock(by_path)
        wanted = json.loads((by_path / "processkit.lock").read_bytes())
        project = new_repo(git_env, "by-https", "--project")
        commit(project)
        declare(project, ("company", url, "v1.0.0"))
        # Without the authority of the test server the source is
        # unreachable and nothing is locked.
        refused = run("fetch", "-o", "json", cwd=project)
        assert refused.code == 3
        assert refused.codes == ["inheritance.upstream-unreachable"]
        assert not (project / "processkit.lock").exists()
        monkeypatch.setenv("GIT_SSL_CAINFO", remote.ca_file)
        fetch_and_lock(project)
        raw = (project / "processkit.lock").read_bytes()
        lock = json.loads(raw)
        LOCK.validate(lock)
        entry, same = lock["upstreams"][0], wanted["upstreams"][0]
        assert entry["source"] == url and entry["commit"] == commit_id
        assert entry["digest"] == same["digest"]
        assert entry["digest"] == independent_digest(company, commit_id)
        got = run("describe", "std", "secure-coding", "-o", "json", cwd=project)
        assert got.code == 0
        origin = got.data["item"]["status"]["provenance"]["origin"]
        assert (origin["upstream"], origin["commit"]) == ("company", commit_id)
        assert all(header is None for *_, header in remote.requests)
    finally:
        remote.close()
