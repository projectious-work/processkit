"""Gates of the release build (PK1-P8 WP8-01).

Every gate returns a :class:`Gate` with its real outcome and never
raises for a failed check; the driver (``tools.release.build``) stops
at the first outcome that is not ``pass`` or ``warn``. Standard library
only; programs are started without a shell.
"""

from __future__ import annotations

import hashlib
import io
import json
import os
import re
import subprocess
import sys
import tarfile
import tomllib
import urllib.parse
import urllib.request
import zipfile
from collections import Counter
from collections.abc import Callable, Iterable, Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass, field
from pathlib import Path, PurePosixPath

PASS, FAIL, WARN, NOT_RUN = "pass", "fail", "warn", "not-run"

REGISTRIES = frozenset({"https://pypi.org/simple"})
STAMP = "src/processkit/_stamp.json"
BUILD_CONSTRAINTS = "tools/release/build-constraints.txt"
TOOLS_REQUIREMENTS = "tools/release/tools-requirements.txt"
LICENSES = "tools/release/licenses.json"
ADVISORIES = "tools/release/advisories.json"
STATIC_REVIEW = "tools/release/static-analysis-review.json"
README = "docs/package-readme.md"

# Reviewed allow-list of the source distribution. It must equal
# [tool.hatch.build.targets.sdist].only-include, so a change needs both.
SDIST_INCLUDE = (
    "src/processkit",
    "uv.lock",
    "CHANGELOG.md",
    BUILD_CONSTRAINTS,
)
# Files hatchling always adds to a source distribution.
SDIST_ALWAYS = (".gitignore", "LICENSE", "pyproject.toml", README)
WHEEL_INCLUDE = ("src/processkit",)
DIST_INFO = (
    "METADATA",
    "WHEEL",
    "RECORD",
    "entry_points.txt",
    "licenses/LICENSE",
)
MAX_ARTIFACT_BYTES = 2 * 1024 * 1024

# Trees and files that must never be in an artifact, whatever the
# allow-list says (PK-PROD-002, PK-ARCH-002, review finding 8).
FORBIDDEN_ROOTS = frozenset(
    {
        "archive",
        "release",
        "dist",
        "build",
        "docs-site",
        "installer",
        "scripts",
        "dev-notes",
        "examples",
        "fixtures",
        "release-notes",
        "release-deferrals",
    }
)
FORBIDDEN_PREFIXES = ("src/context/", "src/.processkit/")
FORBIDDEN_NAMES = frozenset(
    {
        "AGENTS.md",
        "CLAUDE.md",
        "GEMINI.md",
        "aibox.toml",
        "aibox.lock",
        "processkit-v1.0-rfc-draft.md",
        "id_rsa",
        "id_ed25519",
    }
)
FORBIDDEN_SUFFIXES = (
    ".pem",
    ".key",
    ".p12",
    ".pfx",
    ".jks",
    ".der",
    ".crt",
    ".pyc",
)
SECRET_PATTERNS: tuple[tuple[str, re.Pattern[bytes]], ...] = (
    ("private-key", re.compile(rb"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----")),
    (
        "pem-block",
        re.compile(rb"-----BEGIN [A-Z0-9 ]+-----\r?\n[A-Za-z0-9+/=\r\n]{40,}"),
    ),
    ("openssh-key", re.compile(rb"ssh-(rsa|ed25519|dss) AAAA[0-9A-Za-z+/]")),
    ("aws-access-key", re.compile(rb"\b(AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("github-token", re.compile(rb"\bgh[pousr]_[0-9A-Za-z]{36,}\b")),
    ("github-pat", re.compile(rb"\bgithub_pat_[0-9A-Za-z_]{40,}\b")),
    ("slack-token", re.compile(rb"\bxox[abprs]-[0-9A-Za-z-]{10,}\b")),
    ("age-secret-key", re.compile(rb"AGE-SECRET-KEY-1[0-9A-Z]{20,}")),
    ("pypi-token", re.compile(rb"\bpypi-AgE[0-9A-Za-z_-]{40,}\b")),
    (
        "jwt",
        re.compile(
            rb"\beyJ[0-9A-Za-z_-]{8,}\.eyJ[0-9A-Za-z_-]{8,}\.[0-9A-Za-z_-]{8,}"
        ),
    ),
)

_PIN = re.compile(r"([A-Za-z0-9][A-Za-z0-9._-]*)==([A-Za-z0-9.!+_-]+)")
_PEP440 = re.compile(r"(\d+)\.(\d+)\.(\d+)(?:(a|b|rc)(\d+))?(?:\.dev(\d+))?")
_DATE = re.compile(r"\d{4}-\d{2}-\d{2}")
_HEX40 = re.compile(r"[0-9a-f]{40}")
_PROJECT = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")
INDEX_SECONDS = 60
SPECS = "docs/specs/"
_FREEZE_TAG = re.compile(r"spec/[a-z0-9][a-z0-9-]*/v[0-9]+")


@dataclass(frozen=True)
class Gate:
    """Outcome of one gate, as written to ``build-record.json``."""

    id: str
    requirement: str
    outcome: str
    problems: tuple[str, ...] = ()
    evidence: Mapping[str, object] = field(default_factory=dict)

    @property
    def ok(self) -> bool:
        return self.outcome in (PASS, WARN)

    def record(self) -> dict[str, object]:
        data = asdict(self)
        data["problems"] = list(self.problems)
        data["evidence"] = dict(self.evidence)
        return data


def gate(
    gate_id: str,
    requirement: str,
    problems: Iterable[str],
    evidence: Mapping[str, object] | None = None,
) -> Gate:
    """``pass`` without problems, else ``fail``."""
    found = tuple(problems)
    return Gate(
        gate_id, requirement, FAIL if found else PASS, found, evidence or {}
    )


def run(
    command: Sequence[str],
    cwd: Path,
    env: Mapping[str, str] | None = None,
    timeout: float = 900,
) -> subprocess.CompletedProcess[str]:
    """Run a program without a shell; a missing program is exit 127."""
    try:
        return subprocess.run(
            list(command),
            cwd=str(cwd),
            env=None if env is None else dict(env),
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
    except FileNotFoundError as error:
        return subprocess.CompletedProcess(list(command), 127, "", str(error))
    except subprocess.TimeoutExpired:
        return subprocess.CompletedProcess(list(command), 124, "", "timeout")


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def canonical(value: object) -> bytes:
    """The deterministic JSON serialization of the generator."""
    text = json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True)
    return (text + "\n").encode("utf-8")


def normalize(name: str) -> str:
    """PEP 503 normalized distribution name."""
    return re.sub(r"[-_.]+", "-", name).lower()


def semver(version: str) -> str | None:
    """PEP 440 version as SemVer 2.0.0, like ``tools/generate.py``."""
    match = _PEP440.fullmatch(version)
    if not match:
        return None
    major, minor, patch, stage, number, dev = match.groups()
    pre = []
    if stage:
        pre += [{"a": "alpha", "b": "beta", "rc": "rc"}[stage], number]
    if dev is not None:
        pre += ["dev", dev]
    core = f"{int(major)}.{int(minor)}.{int(patch)}"
    return core + ("-" + ".".join(pre) if pre else "")


def _toml(path: Path) -> dict:
    return tomllib.loads(path.read_text(encoding="utf-8"))


def _git(repo: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return run(["git", *args], repo)


# --- source gates ---------------------------------------------------------


def source_identity(repo: Path) -> Gate:
    """Clean worktree; commit, tree ID, and description of ``HEAD``."""
    requirement = "PK-REL-001"
    top = _git(repo, "rev-parse", "--show-toplevel")
    if top.returncode != 0:
        return gate("clean-tree", requirement, ["not a Git worktree"])
    if Path(top.stdout.strip()).resolve() != repo.resolve():
        return gate(
            "clean-tree", requirement, ["not the root of the Git worktree"]
        )
    status = _git(repo, "status", "--porcelain=v1", "--untracked-files=all")
    commit = _git(repo, "rev-parse", "--verify", "HEAD^{commit}")
    tree = _git(repo, "rev-parse", "--verify", "HEAD^{tree}")
    when = _git(repo, "log", "-1", "--format=%ct", "HEAD")
    if any(p.returncode != 0 for p in (status, commit, tree, when)):
        return gate("clean-tree", requirement, ["Git cannot read HEAD"])
    problems = [
        f"worktree is not clean: {line}"
        for line in status.stdout.splitlines()[:20]
    ]
    if (repo / STAMP).exists():
        problems.append(f"{STAMP} exists in the source tree")
    describe = _git(repo, "describe", "--tags", "--always", "--long")
    tag = _git(repo, "describe", "--tags", "--exact-match", "HEAD")
    branch = _git(repo, "rev-parse", "--abbrev-ref", "HEAD")
    evidence = {
        "sourceCommit": commit.stdout.strip(),
        "sourceTree": tree.stdout.strip(),
        "commitTime": int(when.stdout.strip()),
        "describe": describe.stdout.strip() or None,
        "exactTag": tag.stdout.strip() if tag.returncode == 0 else None,
        "branch": branch.stdout.strip() or None,
    }
    if not _HEX40.fullmatch(evidence["sourceCommit"]):
        problems.append("the commit ID is not a 40-digit SHA-1 ID")
    return gate("clean-tree", requirement, problems, evidence)


def lock_check(repo: Path, uv: str = "uv") -> Gate:
    """``uv lock --check``: the lock matches ``pyproject.toml``."""
    done = run([uv, "lock", "--check"], repo)
    problems = (
        []
        if done.returncode == 0
        else [f"uv lock --check: exit {done.returncode}", done.stderr.strip()]
    )
    return gate("lock-check", "PK-SEC-031", problems)


def requirement_lines(
    text: str,
) -> tuple[list[tuple[str, dict]], list[str]]:
    """Every pinned line of a hashed requirements file, in order, as
    (normalized name, entry), and its unpinned lines."""
    pinned: list[tuple[str, dict]] = []
    unpinned: list[str] = []
    logical = re.sub(r"\\\n", " ", text)
    for raw in logical.splitlines():
        line = raw.split(" #", 1)[0].strip()
        if not line or line.startswith("#"):
            continue
        head = line.split("--hash", 1)[0].split(";", 1)[0].strip()
        match = _PIN.fullmatch(head)
        if not match:
            unpinned.append(line[:80])
            continue
        entry = {
            "version": match.group(2),
            "hashes": re.findall(r"--hash=sha256:([0-9a-f]{64})\b", line),
        }
        pinned.append((normalize(match.group(1)), entry))
    return pinned, unpinned


def duplicate_pins(pinned: list[tuple[str, dict]]) -> list[str]:
    """Projects pinned on more than one line (verification round 3,
    V3-07): ``parse_requirements`` keeps one line per project, so the
    digests of the others would be checked by nothing."""
    seen = Counter(name for name, _ in pinned)
    return sorted(name for name, count in seen.items() if count > 1)


def parse_requirements(text: str) -> tuple[dict[str, dict], list[str]]:
    """Entries of a hashed requirements file and its unpinned lines.
    A project pinned twice keeps its last line; the gates that check
    digests read every line (``requirement_lines``) and fail on a
    duplicate (``duplicate_pins``)."""
    pinned, unpinned = requirement_lines(text)
    return dict(pinned), unpinned


def _hashed_file(repo: Path, name: str, problems: list[str]) -> dict:
    path = repo / name
    if not path.is_file():
        problems.append(f"{name} is missing")
        return {}
    pinned, unpinned = requirement_lines(path.read_text("utf-8"))
    entries = dict(pinned)
    problems += [f"{name}: not an exact pin: {line}" for line in unpinned]
    problems += [
        f"{name}: {pkg} is pinned on more than one line"
        for pkg in duplicate_pins(pinned)
    ]
    problems += [
        f"{name}: {pkg} has no sha256 hash"
        for pkg, entry in sorted(entries.items())
        if not entry["hashes"]
    ]
    if not entries:
        problems.append(f"{name} pins nothing")
    return entries


def immutable_inputs(repo: Path) -> Gate:
    """No unresolved or mutable dependency input (PK-SEC-011)."""
    problems: list[str] = []
    project = _toml(repo / "pyproject.toml")
    name = normalize(project["project"]["name"])
    lock = _toml(repo / "uv.lock")
    packages = lock.get("package", [])
    for package in packages:
        label = f"uv.lock: {package['name']}"
        source = package.get("source", {})
        if normalize(package["name"]) == name:
            if source not in ({"editable": "."}, {"virtual": "."}):
                problems.append(f"{label}: unexpected source {source}")
            continue
        if set(source) != {"registry"}:
            problems.append(f"{label}: source is not a registry: {source}")
        elif source["registry"] not in REGISTRIES:
            problems.append(f"{label}: registry {source['registry']}")
        files = list(package.get("wheels", []))
        if "sdist" in package:
            files.append(package["sdist"])
        if not files:
            problems.append(f"{label}: no artifact is locked")
        for item in files:
            if not str(item.get("hash", "")).startswith("sha256:"):
                problems.append(f"{label}: an artifact has no sha256 hash")
    if project.get("tool", {}).get("uv", {}).get("sources"):
        problems.append("pyproject.toml: [tool.uv.sources] is not allowed")
    constraints = _hashed_file(repo, BUILD_CONSTRAINTS, problems)
    tools = _hashed_file(repo, TOOLS_REQUIREMENTS, problems)
    requires = project.get("build-system", {}).get("requires", [])
    if not requires:
        problems.append("pyproject.toml: [build-system].requires is empty")
    for requirement in requires:
        match = _PIN.fullmatch(requirement.strip())
        if not match:
            problems.append(
                f"pyproject.toml: build requirement {requirement!r} is not "
                "an exact pin"
            )
            continue
        entry = constraints.get(normalize(match.group(1)))
        if entry is None or entry["version"] != match.group(2):
            problems.append(
                f"{BUILD_CONSTRAINTS}: does not pin {requirement} "
                "(recompile it, see docs/release-build.md)"
            )
    evidence = {
        "lockedPackages": len(packages),
        "buildRequires": list(requires),
        "buildClosure": {
            pkg: entry["version"] for pkg, entry in sorted(constraints.items())
        },
        "buildConstraintsSha256": _digest_or_none(repo / BUILD_CONSTRAINTS),
        "toolClosurePackages": len(tools),
        "toolRequirementsSha256": _digest_or_none(repo / TOOLS_REQUIREMENTS),
    }
    return gate("immutable-inputs", "PK-SEC-011", problems, evidence)


def index_files(registry: str, name: str) -> dict[str, str]:
    """File name and SHA-256 of every file that a package index lists
    for a project (the JSON form of the simple repository API, PEP
    691). Raises ``OSError`` or ``ValueError`` when it cannot."""
    if not registry.startswith("https://"):
        raise ValueError(f"the index {registry} is not an https URL")
    if not _PROJECT.fullmatch(name):
        raise ValueError(f"{name!r} is no normalized project name")
    request = urllib.request.Request(  # noqa: S310 - https only, see above
        f"{registry.rstrip('/')}/{name}/",
        headers={
            "Accept": "application/vnd.pypi.simple.v1+json",
            "User-Agent": "processkit-release-build",
        },
    )
    with urllib.request.urlopen(request, timeout=INDEX_SECONDS) as answer:  # noqa: S310
        listing = json.load(answer)
    return {
        item["filename"]: item["hashes"]["sha256"]
        for item in listing["files"]
        if "sha256" in item.get("hashes", {})
    }


def file_version(file_name: str) -> tuple[str, str] | None:
    """Normalized project name and version of a distribution file
    (wheel: PEP 427 file name; source distribution: name-version with
    the archive suffix); None for any other name."""
    if file_name.endswith(".whl"):
        parts = file_name[: -len(".whl")].split("-")
        if len(parts) not in (5, 6):
            return None
        return normalize(parts[0]), parts[1]
    for suffix in (".tar.gz", ".zip"):
        if file_name.endswith(suffix):
            stem = file_name[: -len(suffix)]
            name, dash, version = stem.rpartition("-")
            if dash and name and version:
                return normalize(name), version
    return None


def _wanted_digests(repo: Path) -> tuple[dict, dict, list[str]]:
    """What the committed inputs claim: per project the files of
    ``uv.lock`` with their digests, and the digests of the hashed
    requirement files."""
    problems: list[str] = []
    project = normalize(_toml(repo / "pyproject.toml")["project"]["name"])
    locked: dict[str, list[tuple[str, str, str]]] = {}
    for package in _toml(repo / "uv.lock").get("package", []):
        name = normalize(package["name"])
        if name == project:
            continue
        label = f"{package['name']} {package.get('version', '')}".strip()
        files = list(package.get("wheels", []))
        if "sdist" in package:
            files.append(package["sdist"])
        for item in files:
            digest = str(item.get("hash", ""))
            file_name = PurePosixPath(
                urllib.parse.urlsplit(str(item.get("url", ""))).path
            ).name
            if not digest.startswith("sha256:") or not file_name:
                problems.append(
                    f"uv.lock: {label}: a file has no URL or no sha256 hash"
                )
                continue
            locked.setdefault(name, []).append(
                (label, file_name, digest.removeprefix("sha256:"))
            )
    required: dict[str, list[tuple[str, str, str]]] = {}
    for file in (BUILD_CONSTRAINTS, TOOLS_REQUIREMENTS):
        path = repo / file
        if not path.is_file():
            problems.append(f"{file} is missing")
            continue
        pinned, _ = requirement_lines(path.read_text("utf-8"))
        problems += [
            f"{file}: {name} is pinned on more than one line"
            for name in duplicate_pins(pinned)
        ]
        # Every line, not one per project (verification round 3, V3-07).
        for name, entry in sorted(pinned, key=lambda pair: pair[0]):
            for digest in entry["hashes"]:
                label = f"{file}: {name} {entry['version']}"
                required.setdefault(name, []).append(
                    (label, entry["version"], digest)
                )
    return locked, required, problems


def locked_digests(
    repo: Path,
    index: Callable[[str, str], Mapping[str, str]] = index_files,
) -> Gate:
    """Every locked digest is the digest the index has for that file.

    ``immutable-inputs`` proves that digests exist. An installer
    checks the digest of each file it downloads, so a false digest of
    an installed file fails the build and the artifact environments
    (``--require-hashes``). The digests of the files that this
    platform never installs (source distributions, wheels of other
    platforms) would pass unchecked into the bill of materials and
    the hashed exports (PK1-P8 verification round 1, V1-09). Here
    every file of ``uv.lock`` and every digest of the hashed
    requirement files is compared with the index. An index that
    cannot be read proves nothing: the gate fails.
    """
    locked, required, problems = _wanted_digests(repo)
    (registry,) = sorted(REGISTRIES)
    names = sorted(set(locked) | set(required))

    def ask(name: str) -> Mapping[str, str] | str:
        try:
            return dict(index(registry, name))
        except (OSError, ValueError, KeyError, TypeError) as error:
            return f"{type(error).__name__}: {error}"[:200]

    with ThreadPoolExecutor(max_workers=8) as pool:
        answers = dict(zip(names, pool.map(ask, names), strict=True))
    for name in names:
        listed = answers[name]
        if isinstance(listed, str):
            problems.append(
                f"{name}: the index {registry} cannot be read ({listed}); "
                f"the locked digests of {name} are not verified"
            )
            continue
        for label, file_name, digest in locked.get(name, []):
            if file_name not in listed:
                problems.append(
                    f"uv.lock: {label}: the index does not list {file_name}"
                )
            elif listed[file_name] != digest:
                problems.append(
                    f"uv.lock: {label}: {file_name} is locked with sha256 "
                    f"{digest}; the index has {listed[file_name]}"
                )
        for label, version, digest in required.get(name, []):
            # A digest belongs to a file of the pinned version, not to
            # any file of the project (verification round 2, V2-03).
            known = {
                value
                for file_name, value in listed.items()
                if file_version(file_name) == (name, version)
            }
            if digest not in known:
                problems.append(
                    f"{label}: sha256 {digest} is a digest of no file of "
                    f"{name} version {version} in the index"
                )
    evidence = {
        "registry": registry,
        "lockedFiles": sum(len(files) for files in locked.values()),
        "requirementDigests": sum(len(found) for found in required.values()),
        "projects": names,
    }
    return gate("locked-digests", "PK-SEC-011", problems, evidence)


def _digest_or_none(path: Path) -> str | None:
    return sha256_file(path) if path.is_file() else None


def direct_dependencies(project: Mapping) -> list[str]:
    """Normalized names of the base and extra runtime dependencies."""
    table = project["project"]
    specs = list(table.get("dependencies", []))
    for extra in table.get("optional-dependencies", {}).values():
        specs += extra
    names = {
        normalize(re.match(r"[A-Za-z0-9._-]+", spec).group(0)) for spec in specs
    }
    return sorted(names)


def dependency_rows(text: str) -> dict[str, dict[str, str]]:
    """Rows of the ``Package | Purpose | License | Reviewed`` tables."""
    rows: dict[str, dict[str, str]] = {}
    inside = False
    for line in text.splitlines():
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if not line.lstrip().startswith("|"):
            inside = False
        elif cells == ["Package", "Purpose", "License", "Reviewed"]:
            inside = True
        elif inside and len(cells) == 4 and not set(cells[0]) <= set("-: "):
            rows[normalize(cells[0].strip("`"))] = {
                "purpose": cells[1],
                "license": cells[2],
                "reviewed": cells[3],
            }
    return rows


def dependency_record(repo: Path) -> Gate:
    """One reviewed row per direct runtime dependency (PK-SEC-031)."""
    problems: list[str] = []
    direct = direct_dependencies(_toml(repo / "pyproject.toml"))
    record = repo / "docs" / "dependencies.md"
    rows = (
        dependency_rows(record.read_text("utf-8")) if record.is_file() else {}
    )
    reviewed = _license_review(repo, problems).get("packages", {})
    for name in direct:
        row = rows.get(name)
        if row is None:
            problems.append(f"docs/dependencies.md: no row for {name}")
            continue
        if not row["purpose"]:
            problems.append(f"docs/dependencies.md: {name} has no purpose")
        if not _DATE.fullmatch(row["reviewed"]):
            problems.append(f"docs/dependencies.md: {name} has no review date")
        known = reviewed.get(name, {}).get("license")
        if not row["license"] or row["license"] != known:
            problems.append(
                f"docs/dependencies.md: license of {name} "
                f"({row['license'] or 'none'}) differs from the license "
                f"review ({known or 'none'})"
            )
    problems += [
        f"docs/dependencies.md: row {name} is not a direct dependency"
        for name in sorted(set(rows) - set(direct))
    ]
    return gate(
        "dependency-record", "PK-SEC-011, PK-SEC-031", problems, {"rows": rows}
    )


def runtime_closure(repo: Path) -> dict[str, str]:
    """Locked runtime closure, base and every extra, on any platform."""
    lock = _toml(repo / "uv.lock")
    project = normalize(_toml(repo / "pyproject.toml")["project"]["name"])
    packages = {normalize(p["name"]): p for p in lock.get("package", [])}
    root = packages[project]
    todo = [d["name"] for d in root.get("dependencies", [])]
    for extra in root.get("optional-dependencies", {}).values():
        todo += [d["name"] for d in extra]
    closure: dict[str, str] = {}
    while todo:
        name = normalize(todo.pop())
        if name in closure or name == project:
            continue
        package = packages[name]
        closure[name] = package["version"]
        todo += [d["name"] for d in package.get("dependencies", [])]
    return dict(sorted(closure.items()))


def _license_review(repo: Path, problems: list[str]) -> dict:
    path = repo / LICENSES
    if not path.is_file():
        problems.append(f"{LICENSES} is missing")
        return {}
    return json.loads(path.read_text("utf-8"))


def license_review(
    repo: Path, installed: Mapping[str, Mapping[str, str]] | None = None
) -> Gate:
    """Reviewed, allowed license for every package of the closure.

    ``installed`` maps a normalized name to the ``version`` and the
    ``declared`` license metadata of a clean installation; a package
    whose metadata differs from the review fails the gate.
    """
    problems: list[str] = []
    review = _license_review(repo, problems)
    allowed = set(review.get("allowed", []))
    reviewed = review.get("packages", {})
    closure = runtime_closure(repo)
    for name, version in closure.items():
        entry = reviewed.get(name)
        if entry is None:
            problems.append(f"{LICENSES}: no review for {name} {version}")
            continue
        ids = set(re.split(r"\s+(?:OR|AND)\s+|[()]", entry.get("license", "")))
        ids.discard("")
        if not ids or not ids <= allowed:
            problems.append(
                f"{LICENSES}: license of {name} is not allowed: "
                f"{entry.get('license')!r}"
            )
        if not _DATE.fullmatch(entry.get("reviewed", "")):
            problems.append(f"{LICENSES}: {name} has no review date")
        if installed is not None and name in installed:
            declared = installed[name]["declared"]
            if declared != entry.get("declared"):
                problems.append(
                    f"{LICENSES}: {name} {installed[name]['version']} "
                    f"declares {declared!r}, reviewed {entry.get('declared')!r}"
                )
    problems += [
        f"{LICENSES}: {name} is not in the locked closure"
        for name in sorted(set(reviewed) - set(closure))
    ]
    if installed is not None:
        problems += [
            f"installed distribution {name} is not in the locked closure"
            for name in sorted(set(installed) - set(closure))
        ]
    evidence = {
        "closure": closure,
        "licenses": {
            name: reviewed.get(name, {}).get("license") for name in closure
        },
        "allowed": sorted(allowed),
        "comparedWithInstalledMetadata": sorted(installed or {}),
    }
    return gate("license-review", "PK-SEC-011", problems, evidence)


def generator_check(repo: Path) -> Gate:
    """``tools/generate.py --check``: no drift of generated files."""
    done = run([sys.executable, "tools/generate.py", "--check"], repo)
    problems = []
    if done.returncode != 0:
        problems = [f"tools/generate.py --check: exit {done.returncode}"]
        problems += done.stderr.strip().splitlines()[:20]
    return gate("generator-drift", "PK-ARCH-013", problems)


def _blob_id(data: bytes, digits: int) -> str:
    """The Git object ID of a blob (SHA-1 or SHA-256 repository)."""
    digest = hashlib.sha1 if digits == 40 else hashlib.sha256  # noqa: S324
    return digest(b"blob %d\0" % len(data) + data).hexdigest()


def _tagged_files(repo: Path, tag: str) -> dict[str, str] | None:
    """Path below the version directory and blob ID of every file of the
    frozen version in the tree of its tag ``tag``; None when the
    repository has no such tag.

    Tags made before the specifications moved to ``docs/specs/`` store
    the version at ``spec/<slug>/v<N>/``, which is also the tag name
    (company rule MIG-003).
    """
    ref = f"refs/tags/{tag}"
    if _git(repo, "rev-parse", "--verify", "--quiet", ref).returncode != 0:
        return None
    for directory in (_version_directory(tag), tag):
        listed = _git(
            repo, "ls-tree", "-r", "-z", "--full-tree", ref, f"{directory}/"
        )
        if listed.returncode != 0:
            return None
        files = {}
        for row in listed.stdout.split("\0"):
            if not row:
                continue
            head, _, path = row.partition("\t")
            files[path.removeprefix(f"{directory}/")] = head.split(" ")[2]
        if files:
            return files
    return {}


def _version_directory(tag: str) -> str:
    """Directory of the version that the tag ``spec/<slug>/v<N>`` froze."""
    return SPECS + tag.removeprefix("spec/")


def _freeze_tag(repo: Path, tag: str, problems: list[str]) -> str | None:
    """Compare a frozen version with the tree of its freeze tag
    ``spec/<slug>/v<N>``; return the commit of the tag.

    The digest file of a version is no proof of its own: a frozen file
    and its digest can be edited together (PK1-P8 verification round 1,
    V1-08). The tag fixes the version. Without the tag nothing is
    proven, so the gate fails.
    """
    directory = _version_directory(tag)
    tagged = _tagged_files(repo, tag)
    if tagged is None:
        problems.append(
            f"tag {tag} is missing in this repository, so the frozen "
            f"version {directory} cannot be compared with it (fetch the "
            "tags: git fetch --tags)"
        )
        return None
    if not tagged:
        problems.append(f"tag {tag} holds no file below {directory}")
    digits = len(next(iter(tagged.values()), "0" * 40))
    found = {}
    base = repo / directory
    for path in sorted(base.rglob("*")) if base.is_dir() else ():
        rel = path.relative_to(base).as_posix()
        if path.is_symlink():
            found[rel] = _blob_id(os.fsencode(os.readlink(path)), digits)
        elif path.is_file():
            found[rel] = _blob_id(path.read_bytes(), digits)
    for rel in sorted(set(tagged) | set(found)):
        name = f"{directory}/{rel}"
        if rel not in found:
            problems.append(f"frozen file {name} of tag {tag} is missing")
        elif rel not in tagged:
            problems.append(f"file {name} is not in tag {tag}")
        elif found[rel] != tagged[rel]:
            problems.append(
                f"frozen file {name} differs from the tree of tag {tag}"
            )
    commit = _git(repo, "rev-parse", "--verify", f"refs/tags/{tag}^{{commit}}")
    return commit.stdout.strip() or None


def spec_freeze(repo: Path) -> Gate:
    """Every frozen specification version is what its freeze fixes.

    Two proofs, both required: every ``FREEZE.sha256`` holds, and every
    version directory equals the version in the tree of its tag
    ``spec/<slug>/v<N>``.
    A version is frozen when it has a digest file or a tag; a tagged
    version cannot leave the gate by dropping its digest file.
    """
    problems: list[str] = []
    files = 0
    freezes = sorted(repo.glob(f"{SPECS}*/v*/FREEZE.sha256"))
    for freeze in freezes:
        for line in freeze.read_text("utf-8").splitlines():
            if not line.strip():
                continue
            digest, name = line.split(maxsplit=1)
            target = freeze.parent / name.lstrip("*")
            files += 1
            rel = target.relative_to(repo).as_posix()
            if not target.is_file():
                problems.append(f"frozen file {rel} is missing")
            elif sha256_file(target) != digest:
                problems.append(f"frozen file {rel} differs from its digest")
    if not freezes:
        problems.append(f"no {SPECS}*/v*/FREEZE.sha256 found")
    versions = {
        "spec/" + f.parent.relative_to(repo / SPECS).as_posix() for f in freezes
    }
    listed = _git(repo, "tag", "--list", "spec/*/v*")
    if listed.returncode != 0:
        problems.append("Git cannot list the freeze tags")
    versions.update(
        name for name in listed.stdout.split() if _FREEZE_TAG.fullmatch(name)
    )
    tags = {}
    for tag in sorted(versions):
        commit = _freeze_tag(repo, tag, problems)
        if commit is not None:
            tags[tag] = commit
    evidence = {
        "specifications": [
            f.parent.relative_to(repo).as_posix() for f in freezes
        ],
        "files": files,
        "tags": tags,
    }
    return gate("spec-freeze", "PK-ARCH-013", problems, evidence)


def version_consistency(repo: Path) -> Gate:
    """Package version, release data, and lock denote one version."""
    problems: list[str] = []
    project = _toml(repo / "pyproject.toml")["project"]
    version = project["version"]
    release = semver(version)
    if release is None:
        problems.append(f"pyproject.toml: version {version} is not supported")
    data = repo / "src" / "processkit" / "_data" / "release.json"
    packaged = json.loads(data.read_text("utf-8")).get("release")
    if packaged != release:
        problems.append(
            f"_data/release.json has release {packaged!r}; the package "
            f"version {version} denotes {release!r}"
        )
    source = repo / "ontology" / "source" / "release.json"
    if source.is_file():
        declared = json.loads(source.read_text("utf-8")).get("release")
        if declared not in (None, release):
            problems.append(
                f"ontology/source/release.json has release {declared!r}"
            )
    name = normalize(project["name"])
    locked = [
        p["version"]
        for p in _toml(repo / "uv.lock").get("package", [])
        if normalize(p["name"]) == name
    ]
    if locked != [version]:
        problems.append(f"uv.lock has the package at {locked}, not {version}")
    evidence = {"version": version, "release": release}
    return gate("version-consistency", "PK-OUT-005", problems, evidence)


def security_policy(repo: Path) -> Gate:
    """Private reporting channel; a test names every advisory."""
    problems: list[str] = []
    policy = repo / "SECURITY.md"
    text = policy.read_text("utf-8") if policy.is_file() else ""
    if not text:
        problems.append("SECURITY.md is missing")
    elif not re.search(r"security/advisories/new|mailto:\S+@", text):
        problems.append("SECURITY.md names no private reporting channel")
    path = repo / ADVISORIES
    advisories: list[str] = []
    if not path.is_file():
        problems.append(f"{ADVISORIES} is missing")
    else:
        advisories = list(json.loads(path.read_text("utf-8"))["advisories"])
    for identifier in advisories:
        if not re.fullmatch(r"GHSA(-[0-9a-z]{4}){3}", identifier):
            problems.append(f"{ADVISORIES}: {identifier!r} is not a GHSA ID")
            continue
        found = _git(repo, "grep", "-l", "-F", identifier, "--", "tests")
        if found.returncode != 0 or not found.stdout.strip():
            problems.append(f"no test names advisory {identifier}")
    return gate(
        "security-policy", "PK-SEC-012", problems, {"advisories": advisories}
    )


# --- artifact gates -------------------------------------------------------


def stamp_bytes(commit: str, tree: str) -> bytes:
    """Content of the build stamp ``processkit/_stamp.json``."""
    return canonical({"sourceCommit": commit, "sourceTree": tree})


def tracked_files(repo: Path, commit: str) -> list[str]:
    done = _git(repo, "ls-tree", "-r", "--name-only", "-z", commit)
    if done.returncode != 0:
        raise RuntimeError(f"git ls-tree failed: {done.stderr.strip()}")
    return [name for name in done.stdout.split("\0") if name]


def _below(path: str, roots: Iterable[str]) -> bool:
    return any(path == root or path.startswith(root + "/") for root in roots)


def expected_sdist(tracked: Iterable[str], prefix: str) -> set[str]:
    """Member names the reviewed allow-list permits, and requires."""
    names = {p for p in tracked if _below(p, SDIST_INCLUDE)}
    names |= {*SDIST_ALWAYS, STAMP, "PKG-INFO"}
    return {f"{prefix}/{name}" for name in names}


def expected_wheel(tracked: Iterable[str], dist_info: str) -> set[str]:
    names = {
        p.removeprefix("src/") for p in tracked if _below(p, WHEEL_INCLUDE)
    }
    names.add(STAMP.removeprefix("src/"))
    names |= {f"{dist_info}/{name}" for name in DIST_INFO}
    return names


def forbidden_reason(path: str, top_level_dotfiles: Iterable[str] = ()) -> str:
    """Why ``path`` (relative to the artifact root) must not ship."""
    pure = PurePosixPath(path)
    parts = pure.parts
    if pure.is_absolute() or ".." in parts or not parts:
        return "unsafe path"
    if parts[0] in FORBIDDEN_ROOTS:
        return f"forbidden tree {parts[0]}/"
    if any(path.startswith(prefix) for prefix in FORBIDDEN_PREFIXES):
        return "forbidden tree"
    for part in parts:
        if part.startswith(".") and path not in top_level_dotfiles:
            return f"hidden file or directory {part}"
    if parts[-1] in FORBIDDEN_NAMES or "__pycache__" in parts:
        return f"forbidden file {parts[-1]}"
    if parts[-1].lower().endswith(FORBIDDEN_SUFFIXES):
        return f"forbidden file type {parts[-1]}"
    return ""


def secret_findings(path: str, data: bytes) -> list[str]:
    return [
        f"{path}: matches secret pattern {name}"
        for name, pattern in SECRET_PATTERNS
        if pattern.search(data)
    ]


def read_sdist(path: Path) -> tuple[dict[str, bytes], list[str]]:
    """Regular members of a source distribution, and unsafe members."""
    members: dict[str, bytes] = {}
    problems: list[str] = []
    with tarfile.open(path, "r:gz") as archive:
        for info in archive:
            if info.isdir():
                continue
            if not info.isreg():
                problems.append(f"{info.name}: not a regular file")
                continue
            if info.name in members:
                problems.append(f"{info.name}: duplicate member")
            members[info.name] = archive.extractfile(info).read()
    return members, problems


def read_wheel(path: Path) -> tuple[dict[str, bytes], list[str]]:
    members: dict[str, bytes] = {}
    problems: list[str] = []
    with zipfile.ZipFile(path) as archive:
        for info in archive.infolist():
            if info.is_dir():
                continue
            if (info.external_attr >> 16) & 0o170000 == 0o120000:
                problems.append(f"{info.filename}: symbolic link")
            if info.filename in members:
                problems.append(f"{info.filename}: duplicate member")
            members[info.filename] = archive.read(info)
    return members, problems


def _content_problems(
    label: str,
    members: Mapping[str, bytes],
    expected: set[str],
    strip: str,
    dotfiles: Iterable[str] = (),
) -> list[str]:
    problems = []
    for name in sorted(members):
        relative = name.removeprefix(strip)
        reason = forbidden_reason(relative, dotfiles)
        if reason:
            problems.append(f"{label}: {name}: {reason}")
        elif name not in expected:
            problems.append(f"{label}: {name}: not in the allow-list")
        problems += secret_findings(f"{label}: {name}", members[name])
    problems += [
        f"{label}: {name} is missing"
        for name in sorted(expected - set(members))
    ]
    return problems


def _metadata_problems(
    label: str, data: bytes, project: Mapping, readme: str
) -> list[str]:
    text = data.decode("utf-8")
    head, _, body = text.partition("\n\n")
    fields: dict[str, list[str]] = {}
    for line in head.splitlines():
        key, _, value = line.partition(": ")
        fields.setdefault(key, []).append(value)
    problems = []
    if fields.get("Name") != [project["name"]]:
        problems.append(f"{label}: Name is {fields.get('Name')}")
    if fields.get("Version") != [project["version"]]:
        problems.append(f"{label}: Version is {fields.get('Version')}")
    if body.strip() != readme.strip():
        problems.append(f"{label}: the long description is not {README}")
    required = {
        normalize(re.match(r"[A-Za-z0-9._-]+", value).group(0))
        for value in fields.get("Requires-Dist", [])
    }
    declared = set(direct_dependencies({"project": project}))
    if required != declared:
        problems.append(
            f"{label}: Requires-Dist {sorted(required)} differs from "
            f"pyproject.toml {sorted(declared)}"
        )
    return problems


def artifact_content(
    repo: Path, commit: str, tree: str, artifacts: Sequence[Path]
) -> Gate:
    """Artifact set and content against the reviewed allow-lists."""
    problems: list[str] = []
    project = _toml(repo / "pyproject.toml")
    table = project["project"]
    name, version = table["name"], table["version"]
    hatch = project.get("tool", {}).get("hatch", {}).get("build", {})
    targets = hatch.get("targets", {})
    if tuple(targets.get("sdist", {}).get("only-include", ())) != SDIST_INCLUDE:
        problems.append(
            "pyproject.toml: the sdist only-include list differs from the "
            "reviewed list in tools/release/gates.py"
        )
    if tuple(targets.get("wheel", {}).get("only-include", ())) != WHEEL_INCLUDE:
        problems.append(
            "pyproject.toml: the wheel only-include list differs from the "
            "reviewed list in tools/release/gates.py"
        )
    if table.get("readme") != README:
        problems.append(f"pyproject.toml: readme is not {README}")
    wheel_name = f"{name}-{version}-py3-none-any.whl"
    sdist_name = f"{name}-{version}.tar.gz"
    found = sorted(path.name for path in artifacts)
    if found != sorted([wheel_name, sdist_name]):
        problems.append(
            f"artifact set is {found}; expected exactly {wheel_name} and "
            f"{sdist_name}"
        )
        return gate("artifact-content", "PK-CLI-047, PK-PROD-002", problems)
    by_name = {path.name: path for path in artifacts}
    tracked = tracked_files(repo, commit)
    readme = (repo / README).read_text("utf-8")
    stamp = stamp_bytes(commit, tree)
    evidence: dict[str, object] = {}

    sdist, unsafe = read_sdist(by_name[sdist_name])
    prefix = f"{name}-{version}"
    problems += [f"sdist: {text}" for text in unsafe]
    problems += _content_problems(
        "sdist",
        sdist,
        expected_sdist(tracked, prefix),
        prefix + "/",
        (".gitignore",),
    )
    if sdist.get(f"{prefix}/{STAMP}") != stamp:
        problems.append("sdist: the build stamp is not the source identity")
    if f"{prefix}/PKG-INFO" in sdist:
        problems += _metadata_problems(
            "sdist PKG-INFO", sdist[f"{prefix}/PKG-INFO"], table, readme
        )

    wheel, unsafe = read_wheel(by_name[wheel_name])
    dist_info = f"{name}-{version}.dist-info"
    problems += [f"wheel: {text}" for text in unsafe]
    problems += _content_problems(
        "wheel", wheel, expected_wheel(tracked, dist_info), ""
    )
    if wheel.get(STAMP.removeprefix("src/")) != stamp:
        problems.append("wheel: the build stamp is not the source identity")
    tags = wheel.get(f"{dist_info}/WHEEL", b"").decode("utf-8").splitlines()
    if "Tag: py3-none-any" not in tags or "Root-Is-Purelib: true" not in tags:
        problems.append("wheel: not a pure py3-none-any wheel")
    if [line for line in tags if line.startswith("Tag: ")] != [
        "Tag: py3-none-any"
    ]:
        problems.append("wheel: more than one tag")
    if f"{dist_info}/METADATA" in wheel:
        problems += _metadata_problems(
            "wheel METADATA", wheel[f"{dist_info}/METADATA"], table, readme
        )
    for label, path, members in (
        ("sdist", by_name[sdist_name], sdist),
        ("wheel", by_name[wheel_name], wheel),
    ):
        size = path.stat().st_size
        if size > MAX_ARTIFACT_BYTES:
            problems.append(f"{label}: {size} bytes exceed the size bound")
        evidence[label] = {
            "file": path.name,
            "bytes": size,
            "entries": len(members),
            "sha256": sha256_file(path),
        }
    return gate(
        "artifact-content", "PK-CLI-047, PK-PROD-002", problems, evidence
    )


def reproducible(first: Sequence[Path], second: Sequence[Path]) -> Gate:
    """Two builds of one commit are byte-identical."""
    one = {path.name: sha256_file(path) for path in first}
    two = {path.name: sha256_file(path) for path in second}
    problems = [
        f"{name}: {one.get(name)} and {two.get(name)} differ"
        for name in sorted(set(one) | set(two))
        if one.get(name) != two.get(name)
    ]
    if not one:
        problems.append("nothing was built")
    return gate(
        "reproducible-build",
        "verification standard",
        problems,
        {"first": one, "second": two},
    )


def checksums(files: Sequence[Path]) -> bytes:
    """``SHA256SUMS`` in the format of ``sha256sum`` (binary mode)."""
    lines = [
        f"{sha256_file(path)} *{path.name}\n"
        for path in sorted(files, key=lambda p: p.name)
    ]
    return "".join(lines).encode("ascii")


def verify_checksums(directory: Path) -> list[str]:
    """Problems of ``SHA256SUMS`` in ``directory``; empty when it holds."""
    listing = directory / "SHA256SUMS"
    if not listing.is_file():
        return ["SHA256SUMS is missing"]
    problems = []
    lines = listing.read_text("ascii").splitlines()
    for line in lines:
        digest, _, name = line.partition(" *")
        target = directory / name
        if "/" in name or not name or not target.is_file():
            problems.append(f"SHA256SUMS: {name!r} is missing")
        elif sha256_file(target) != digest:
            problems.append(f"SHA256SUMS: {name} has another digest")
    if not lines:
        problems.append("SHA256SUMS is empty")
    return problems


# --- scanner results ------------------------------------------------------


def audit_result(gate_id: str, exit_code: int, output: str) -> Gate:
    """Classify a ``pip-audit -f json`` run (plan gate G10).

    A finding with a fixed version fails, a finding without one warns,
    and a scanner that did not produce a report fails as its own case.
    """
    requirement = "security standard (dependency advisories)"
    try:
        report = json.loads(output)
        dependencies = report["dependencies"]
    except (ValueError, KeyError, TypeError):
        return Gate(
            gate_id,
            requirement,
            FAIL,
            (f"the scanner produced no report (exit {exit_code})",),
            {"scanner": "error"},
        )
    fixable, unfixable, skipped = [], [], []
    for dependency in dependencies:
        label = f"{dependency.get('name')} {dependency.get('version')}"
        if "skip_reason" in dependency:
            skipped.append(f"{label}: {dependency['skip_reason']}")
        for vuln in dependency.get("vulns", []):
            text = f"{label}: {vuln.get('id')}"
            (fixable if vuln.get("fix_versions") else unfixable).append(text)
    evidence = {
        "scanner": "ran",
        "dependencies": len(dependencies),
        "fixAvailable": fixable,
        "noFix": unfixable,
    }
    problems = fixable + [f"not audited: {text}" for text in skipped]
    if problems:
        return Gate(gate_id, requirement, FAIL, tuple(problems), evidence)
    if unfixable:
        return Gate(gate_id, requirement, WARN, tuple(unfixable), evidence)
    if exit_code != 0:
        return Gate(
            gate_id,
            requirement,
            FAIL,
            (f"the scanner exited with {exit_code}",),
            evidence,
        )
    return Gate(gate_id, requirement, PASS, (), evidence)


def static_analysis_result(output: str, review: Mapping) -> Gate:
    """Classify a ``bandit -f json`` run against the reviewed findings.

    High severity always fails. Medium severity passes only for a
    reviewed (test, file) pair with at most the reviewed count. Low
    severity is counted in the record.
    """
    requirement = "security standard (static security analysis)"
    try:
        report = json.loads(output)
        results = report["results"]
        totals = report["metrics"]["_totals"]
    except (ValueError, KeyError, TypeError):
        return Gate(
            "static-analysis",
            requirement,
            FAIL,
            ("the analyzer produced no report",),
        )
    accepted = {
        (item["test"], item["file"]): item["count"]
        for item in review.get("accepted", [])
    }
    problems: list[str] = []
    seen: dict[tuple[str, str], int] = {}
    low: dict[str, int] = {}
    for item in results:
        key = (item["test_id"], item["filename"])
        where = f"{item['filename']}:{item['line_number']} {item['test_id']}"
        if item["issue_severity"] == "LOW":
            low[item["test_id"]] = low.get(item["test_id"], 0) + 1
        elif item["issue_severity"] == "MEDIUM" and key in accepted:
            seen[key] = seen.get(key, 0) + 1
        else:
            problems.append(
                f"{where}: {item['issue_severity']} {item['issue_text']}"
            )
    for key, count in sorted(seen.items()):
        if count > accepted[key]:
            problems.append(
                f"{key[1]} {key[0]}: {count} findings, {accepted[key]} reviewed"
            )
    problems += [f"analyzer error: {e}" for e in report.get("errors", [])]
    if not totals.get("loc"):
        problems.append("the analyzer read no code")
    evidence = {
        "linesOfCode": totals.get("loc"),
        "high": int(totals.get("SEVERITY.HIGH", 0)),
        "medium": int(totals.get("SEVERITY.MEDIUM", 0)),
        "low": int(totals.get("SEVERITY.LOW", 0)),
        "lowByTest": dict(sorted(low.items())),
        "reviewedMedium": [
            f"{k[1]} {k[0]} x{v}" for k, v in sorted(seen.items())
        ],
    }
    return gate("static-analysis", requirement, problems, evidence)


def secret_scan_result(output: str) -> Gate:
    """Classify a ``detect-secrets scan`` run: any finding fails."""
    requirement = "security standard (secret scan)"
    try:
        report = json.loads(output)
        results = report["results"]
        plugins = [plugin["name"] for plugin in report["plugins_used"]]
    except (ValueError, KeyError, TypeError):
        return Gate(
            "secret-scan",
            requirement,
            FAIL,
            ("the scanner produced no report",),
        )
    problems = [
        f"{name}:{item['line_number']}: {item['type']}"
        for name, items in sorted(results.items())
        for item in items
    ]
    if not plugins:
        problems.append("the scanner ran without plugins")
    return gate("secret-scan", requirement, problems, {"plugins": plugins})


def unpack(artifact: Path, target: Path) -> None:
    """Unpack a wheel or a source distribution for the scanners."""
    target.mkdir(parents=True)
    if artifact.name.endswith(".whl"):
        members, _ = read_wheel(artifact)
    else:
        members, _ = read_sdist(artifact)
    for name, data in members.items():
        path = target.joinpath(*PurePosixPath(name).parts)
        if not path.resolve().is_relative_to(target.resolve()):
            raise RuntimeError(f"unsafe member {name}")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)


def export_tree(repo: Path, commit: str, target: Path) -> None:
    """Write the tracked files of ``commit`` to the new directory."""
    done = subprocess.run(
        ["git", "archive", "--format=tar", commit],
        cwd=str(repo),
        capture_output=True,
        check=False,
    )
    if done.returncode != 0:
        raise RuntimeError(done.stderr.decode("utf-8", "replace").strip())
    target.mkdir(parents=True)
    with tarfile.open(fileobj=io.BytesIO(done.stdout)) as archive:
        archive.extractall(target, filter="data")


def clean_environment(extra: Mapping[str, str] | None = None) -> dict[str, str]:
    """Environment of the build and of the installed program.

    Only the listed variables pass; ``PYTHONPATH``, ``VIRTUAL_ENV``,
    index overrides, and credentials do not.
    """
    keep = (
        "PATH",
        "HOME",
        "TMPDIR",
        "UV_CACHE_DIR",
        "UV_PYTHON_INSTALL_DIR",
        "HTTP_PROXY",
        "HTTPS_PROXY",
        "NO_PROXY",
        "http_proxy",
        "https_proxy",
        "no_proxy",
        "SSL_CERT_FILE",
        "SSL_CERT_DIR",
    )
    env = {name: os.environ[name] for name in keep if name in os.environ}
    env.update({"LANG": "C.UTF-8", "LC_ALL": "C.UTF-8", "TZ": "UTC"})
    env.update(extra or {})
    return env
