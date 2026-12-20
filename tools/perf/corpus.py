"""Seeded synthetic corpus of ``performance.method`` (PK-PERF-004).

200 Standards, 100 Skills, 100 ProcessSpecifications, 50 MCPServer
entries, 25 DecisionRecords, and 25 Documents: 500 items. With
``--upstreams 0`` they are in one repository. With ``--upstreams 2``
the same items are split over the repository and two upstream
governing repositories, which the repository declares, fetches, and
locks with the real CLI (``processkit fetch``, ``processkit lock``).

    uv run python tools/perf/corpus.py DIRECTORY [--seed N]
        [--upstreams 0|2] [--cmd PROGRAM]
    uv run python tools/perf/corpus.py --check [--seed N]
        [--upstreams 0|2] [--cmd PROGRAM]

The split is a choice of this tool (the method says only "split over
the repository and two locked, fetched upstreams"): of every kind the
items with index modulo 4 of 0 or 1 stay in the repository, 2 goes to
the first upstream, 3 to the second: 252, 124, and 124 items. Both
upstreams are direct upstreams of the repository.

``--check`` builds the corpus twice in temporary directories and
fails unless digest, commits, and the lock's content digests are
equal, ``processkit validate`` passes, and the repository serves 500
items.
"""

from __future__ import annotations

import copy
import hashlib
import json
import os
import random
import subprocess
import sys
import tempfile
from collections.abc import Mapping, Sequence
from importlib import resources
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
COUNTS = {
    "Standard": 200,
    "Skill": 100,
    "ProcessSpecification": 100,
    "MCPServer": 50,
    "DecisionRecord": 25,
    "Document": 25,
}
PLURALS = {
    "Standard": "standards",
    "Skill": "skills",
    "ProcessSpecification": "processspecifications",
    "MCPServer": "mcpservers",
    "DecisionRecord": "decisionrecords",
    "Document": "documents",
}
PROFILES = ("service", "documentation", "cli", "library")
AREAS = ("delivery", "support", "security", "quality", "operations")
WORDS = (
    "release", "ticket", "review", "deploy", "incident", "schema", "audit",
    "backup", "branch", "merge", "triage", "report", "design", "test",
)  # fmt: skip
HEAD = (
    "schema-version = 1\n"
    'profiles = ["service", "documentation", "cli", "library"]\n\n'
    '[content]\ndirectory = "context"\n'
)
SOURCES = (
    '\n[[document-sources]]\npattern = "docs/**/*.md"\nnamespace = "root"\n'
    'labels = { area = "docs" }\nsummary = "A synthetic guide."\n'
    'triggers = ["guide lookup"]\n'
)
TOML = HEAD + SOURCES
UPSTREAMS = ("company", "platform")
REPOSITORY = "repo"
REF = "main"
# Fixed identity and time: equal content gives equal commit IDs.
DATE = "2026-01-01T00:00:00+00:00"
IGNORE = ".processkit/\n"
# The server treats a watched file younger than two seconds as
# possibly changing and loads the repository again on every request
# (PK1-P3 baseline N-17). A measurement waits this long after the
# corpus was written.
SETTLE = 3.0


def _template(name: str) -> str:
    root = resources.files("processkit").joinpath("_data", "templates")
    return root.joinpath(name).read_text("utf-8")


def _dumps(value: object) -> str:
    return (
        json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    )


def _common(doc: dict, name: str, rng: random.Random, profiled: bool) -> dict:
    doc = copy.deepcopy(doc)
    doc["metadata"]["name"] = name
    doc["metadata"]["labels"] = {"area": rng.choice(AREAS)}
    spec = doc["spec"]
    spec["title"] = name.replace("-", " ").title()
    spec["summary"] = "Synthetic item about " + " ".join(rng.sample(WORDS, 3))
    spec["triggers"] = [" ".join(rng.sample(WORDS, 2))]
    if profiled:
        chosen = rng.choice((["*"], [rng.choice(PROFILES)]))
        spec["applicability"] = {"profiles": chosen}
    return doc


def items(seed: int = 1) -> list[tuple[str, int, dict[str, str]]]:
    """The 500 items as (kind, index, repository path -> text), in
    the order of generation."""
    rng = random.Random(seed)
    out: list[tuple[str, int, dict[str, str]]] = []
    standard = json.loads(_template("standard.template.json"))
    for index in range(COUNTS["Standard"]):
        doc = _common(standard, f"standard-{index:03d}", rng, True)
        if index < 2:
            doc["spec"]["alwaysOn"] = True
            doc["spec"]["applicability"] = {"profiles": ["*"]}
        path = f"context/standards/standard-{index:03d}.json"
        out.append(("Standard", index, {path: _dumps(doc)}))
    skill = json.loads(_template("skill.template.json"))
    body = _template("skill.template.md")
    for index in range(COUNTS["Skill"]):
        name = f"skill-{index:03d}"
        doc = _common(skill, name, rng, True)
        files = {
            f"context/skills/{name}/skill.json": _dumps(doc),
            f"context/skills/{name}/SKILL.md": body.replace(
                "name: example-skill", f"name: {name}"
            ),
        }
        out.append(("Skill", index, files))
    process = json.loads(_template("process-specification.template.json"))
    for index in range(COUNTS["ProcessSpecification"]):
        doc = _common(process, f"process-{index:03d}", rng, False)
        path = f"context/processes/process-{index:03d}.json"
        out.append(("ProcessSpecification", index, {path: _dumps(doc)}))
    server = json.loads(_template("mcp-server.template.json"))
    for index in range(COUNTS["MCPServer"]):
        doc = _common(server, f"server-{index:03d}", rng, False)
        path = f"context/mcp-servers/server-{index:03d}.json"
        out.append(("MCPServer", index, {path: _dumps(doc)}))
    decision = _template("decision-record.template.md")
    for index in range(COUNTS["DecisionRecord"]):
        name = f"decision-{index:03d}"
        text = decision.replace("name: example-decision", f"name: {name}")
        path = f"context/decisions/{name}.md"
        out.append(("DecisionRecord", index, {path: text}))
    for index in range(COUNTS["Document"]):
        words = " ".join(rng.sample(WORDS, 4))
        text = (
            f"# Guide {index}\n\nSynthetic guide about {words}.\n\n"
            "## Details\n\nMore text.\n"
        )
        out.append(("Document", index, {f"docs/guide-{index:03d}.md": text}))
    return out


def owner(index: int, upstreams: int = 2) -> str:
    """The repository that holds the item with ``index`` of its kind."""
    if upstreams == 0 or index % 4 < 2:
        return REPOSITORY
    return UPSTREAMS[index % 4 - 2]


def _declarations(sources: Mapping[str, str]) -> str:
    return "".join(
        f'\n[[upstream]]\nname = "{name}"\nsource = "{sources[name]}"\n'
        f'ref = "{REF}"\n'
        for name in UPSTREAMS
    )


def generate_split(
    seed: int = 1, sources: Mapping[str, str] | None = None
) -> dict[str, dict[str, bytes]]:
    """Repository name -> path -> content for the variant with two
    upstreams. ``sources`` gives the absolute path of each upstream;
    without it the declaration holds the placeholder ``/<name>``, the
    form the corpus digest is taken over."""
    sources = sources or {name: f"/{name}" for name in UPSTREAMS}
    out: dict[str, dict[str, str]] = {
        REPOSITORY: {
            "processkit.toml": HEAD + SOURCES + _declarations(sources),
            ".gitignore": IGNORE,
        }
    }
    for name in UPSTREAMS:
        out[name] = {"processkit.toml": HEAD + SOURCES}
    for _kind, index, files in items(seed):
        out[owner(index)].update(files)
    return {
        name: {path: text.encode("utf-8") for path, text in files.items()}
        for name, files in out.items()
    }


def generate(seed: int = 1) -> dict[str, bytes]:
    """Repository path -> content of the corpus in one repository."""
    files: dict[str, str] = {"processkit.toml": TOML}
    for _kind, _index, made in items(seed):
        files.update(made)
    return {path: text.encode("utf-8") for path, text in files.items()}


def digest(files: Mapping[str, bytes]) -> str:
    """SHA-256 over the sorted (path, SHA-256) pairs of the corpus."""
    lines = [
        f"{hashlib.sha256(data).hexdigest()}  {path}\n"
        for path, data in sorted(files.items())
    ]
    return hashlib.sha256("".join(lines).encode("utf-8")).hexdigest()


def split_digest(split: Mapping[str, Mapping[str, bytes]]) -> str:
    """The digest of a split corpus: every path is prefixed with the
    name of its repository."""
    return digest(
        {
            f"{name}/{path}": data
            for name, files in split.items()
            for path, data in files.items()
        }
    )


def _write(directory: Path, files: Mapping[str, bytes]) -> None:
    for path, data in files.items():
        target = directory / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)


def write(directory: Path, seed: int = 1) -> str:
    """Write the one-repository corpus below ``directory``; return its
    digest. No Git repository is made."""
    files = generate(seed)
    _write(directory, files)
    return digest(files)


def git_environment() -> dict[str, str]:
    """An environment in which Git ignores the user's configuration
    and commits with a fixed identity and time."""
    return dict(
        os.environ,
        GIT_CONFIG_GLOBAL=os.devnull,
        GIT_CONFIG_NOSYSTEM="1",
        GIT_AUTHOR_NAME="perf",
        GIT_AUTHOR_EMAIL="perf@example.invalid",
        GIT_COMMITTER_NAME="perf",
        GIT_COMMITTER_EMAIL="perf@example.invalid",
        GIT_AUTHOR_DATE=DATE,
        GIT_COMMITTER_DATE=DATE,
    )


def git(root: Path, *args: str) -> str:
    done = subprocess.run(
        ["git", *args],
        cwd=root,
        check=True,
        capture_output=True,
        text=True,
        env=git_environment(),
    )
    return done.stdout


def commit(root: Path, message: str = "corpus") -> str:
    """Commit everything below ``root``; return the commit ID."""
    if not (root / ".git").exists():
        git(root, "init", "-q", "-b", REF)
    git(root, "add", "-A")
    git(root, "commit", "-q", "--allow-empty", "-m", message)
    return git(root, "rev-parse", "HEAD").strip()


def program(cmd: Sequence[str] | None = None) -> tuple[list[str], dict]:
    """The program under test and its environment: ``cmd`` (for
    example the ``processkit`` of an installed wheel), or this source
    tree with the running interpreter. No ``PROCESSKIT_`` variable is
    passed on."""
    env = {
        name: value
        for name, value in os.environ.items()
        if not name.startswith("PROCESSKIT_")
    }
    if cmd:
        env.pop("PYTHONPATH", None)
        return list(cmd), env
    env["PYTHONPATH"] = str(REPO / "src")
    return [sys.executable, "-m", "processkit"], env


def cli(
    root: Path, *argv: str, cmd: Sequence[str] | None = None
) -> subprocess.CompletedProcess:
    """Run the real CLI in ``root``."""
    command, env = program(cmd)
    return subprocess.run(
        [*command, *argv],
        cwd=root,
        capture_output=True,
        text=True,
        env=env,
        timeout=300,
    )


def _must(done: subprocess.CompletedProcess, what: str) -> dict:
    if done.returncode != 0:
        raise RuntimeError(
            f"{what} ended with {done.returncode}: {done.stdout[-2000:]}"
            f"{done.stderr[-2000:]}"
        )
    return json.loads(done.stdout) if done.stdout.startswith("{") else {}


def build(
    directory: Path,
    seed: int = 1,
    upstreams: int = 0,
    cmd: Sequence[str] | None = None,
    extra: Mapping[str, bytes] | None = None,
) -> dict:
    """Build the corpus below ``directory`` as committed Git
    repositories: ``repo`` and, with two upstreams, ``company`` and
    ``platform``, fetched and locked with the real CLI. ``extra`` adds
    files to the repository before its first commit (access rules).
    Returns root, digest, commits, and the lock's entries."""
    if upstreams not in (0, 2):
        raise ValueError("upstreams is 0 or 2")
    directory = directory.resolve()
    root = directory / REPOSITORY
    record: dict = {"seed": seed, "upstreams": upstreams, "root": str(root)}
    commits: dict[str, str] = {}
    if upstreams == 0:
        files = dict(generate(seed))
        files[".gitignore"] = IGNORE.encode()
        record["corpusDigest"] = "sha256:" + digest(generate(seed))
        _write(root, {**files, **(extra or {})})
        commits[REPOSITORY] = commit(root)
        record["lock"] = []
    else:
        record["corpusDigest"] = "sha256:" + split_digest(generate_split(seed))
        sources = {name: str(directory / name) for name in UPSTREAMS}
        split = generate_split(seed, sources)
        for name in UPSTREAMS:
            _write(directory / name, split[name])
            commits[name] = commit(directory / name)
        _write(root, {**split[REPOSITORY], **(extra or {})})
        commits[REPOSITORY] = commit(root)
        _must(cli(root, "fetch", "-o", "json", cmd=cmd), "fetch")
        _must(cli(root, "lock", "--yes", "-o", "json", cmd=cmd), "lock")
        commits[REPOSITORY + "+lock"] = commit(root, "lock")
        lock = json.loads((root / "processkit.lock").read_text("utf-8"))
        record["lock"] = [
            {
                key: entry.get(key)
                for key in ("name", "ref", "commit", "digest")
                if key in entry
            }
            for entry in lock.get("upstreams", [])
        ]
    record["commits"] = commits
    return record


def served(
    root: Path, cmd: Sequence[str] | None = None
) -> dict[str, dict[str, int]]:
    """Kind -> origin -> number of items the repository serves, read
    with ``get`` page by page. The origin is the upstream name, or
    ``repo`` for a local item."""
    out: dict[str, dict[str, int]] = {}
    for kind, plural in PLURALS.items():
        counts: dict[str, int] = {}
        cursor = None
        while True:
            argv = ["get", plural, "--limit", "200", "-o", "json"]
            if cursor:
                argv += ["--cursor", cursor]
            data = _must(cli(root, *argv, cmd=cmd), "get")["data"]
            for row in data["items"]:
                origin = row["status"]["provenance"]["origin"]
                name = origin.get("upstream") or REPOSITORY
                counts[name] = counts.get(name, 0) + 1
            cursor = data.get("nextCursor")
            if not cursor:
                break
        out[kind] = dict(sorted(counts.items()))
    return out


def expected(upstreams: int) -> dict[str, dict[str, int]]:
    """What ``served`` returns for a correct corpus."""
    out: dict[str, dict[str, int]] = {}
    for kind, count in COUNTS.items():
        counts: dict[str, int] = {}
        for index in range(count):
            name = owner(index, upstreams)
            counts[name] = counts.get(name, 0) + 1
        out[kind] = dict(sorted(counts.items()))
    return out


def check(
    seed: int = 1, upstreams: int = 2, cmd: Sequence[str] | None = None
) -> dict:
    """Build twice; compare; validate; count the served items."""
    records = []
    problems: list[str] = []
    with tempfile.TemporaryDirectory(prefix="pk-corpus-") as directory:
        for name in ("first", "second"):
            records.append(build(Path(directory) / name, seed, upstreams, cmd))
        first, second = records
        if first["corpusDigest"] != second["corpusDigest"]:
            problems.append("the corpus digest differs between two builds")
        for name in UPSTREAMS if upstreams else (REPOSITORY,):
            if first["commits"][name] != second["commits"][name]:
                problems.append(f"the commit of {name} differs")
        if first["lock"] != second["lock"]:
            problems.append("the lock entries differ")
        if upstreams and len(first["lock"]) != upstreams:
            problems.append("the lock does not hold both upstreams")
        root = Path(first["root"])
        done = cli(root, "validate", "-o", "json", cmd=cmd)
        if done.returncode != 0:
            problems.append(f"validate ended with {done.returncode}")
        counts = served(root, cmd)
        if counts != expected(upstreams):
            problems.append(f"served items differ from the method: {counts}")
    record = dict(first, served=counts, problems=problems)
    del record["root"]
    return record


def options(args: Sequence[str], names: Mapping[str, type]) -> dict:
    """``--name value`` options of the given types; flags are bool."""
    out: dict = {}
    for name, kind in names.items():
        if name not in args:
            continue
        if kind is bool:
            out[name] = True
            continue
        out[name] = kind(args[args.index(name) + 1])
    return out


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    given = options(
        args, {"--seed": int, "--upstreams": int, "--cmd": str, "--check": bool}
    )
    seed = given.get("--seed", 1)
    cmd = [given["--cmd"]] if "--cmd" in given else None
    if given.get("--check"):
        record = check(seed, given.get("--upstreams", 2), cmd)
        print(json.dumps(record, indent=2, sort_keys=True))
        return 1 if record["problems"] else 0
    if not args or args[0].startswith("--"):
        print(__doc__, file=sys.stderr)
        return 2
    record = build(Path(args[0]), seed, given.get("--upstreams", 0), cmd)
    print(json.dumps(record, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
