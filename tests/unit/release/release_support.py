"""A small synthetic project for the release-gate tests."""

from __future__ import annotations

import hashlib
import io
import json
import tarfile
import zipfile
from pathlib import Path

import pytest

from fakes.gitrepo import git
from tools.release import gates

VERSION = "1.0.0b1.dev0"
HASH = "sha256:" + "ab" * 32
PIN = "    --hash=sha256:" + "cd" * 32 + "\n"

PYPROJECT = f"""\
[project]
name = "processkit"
version = "{VERSION}"
readme = "docs/package-readme.md"
license = "MIT"
dependencies = ["jsonschema>=4.21"]

[project.optional-dependencies]
server = ["h11>=0.16.0"]

[build-system]
requires = ["hatchling==1.33.0"]
build-backend = "hatchling.build"

[tool.hatch.build.targets.sdist]
only-include = [
  "src/processkit",
  "uv.lock",
  "CHANGELOG.md",
  "tools/release/build-constraints.txt",
]

[tool.hatch.build.targets.wheel]
only-include = ["src/processkit"]
sources = ["src"]
"""


def _locked(name: str, version: str, dependencies: str = "") -> str:
    url = f"https://files.pythonhosted.org/{name}-{version}.tar.gz"
    return (
        f'[[package]]\nname = "{name}"\nversion = "{version}"\n'
        'source = { registry = "https://pypi.org/simple" }\n'
        f"{dependencies}"
        f'sdist = {{ url = "{url}", hash = "{HASH}" }}\n\n'
    )


LOCK = (
    'version = 1\nrequires-python = ">=3.12"\n\n'
    + _locked("attrs", "26.1.0")
    + _locked("h11", "0.16.0")
    + _locked(
        "jsonschema", "4.26.0", 'dependencies = [\n    { name = "attrs" },\n]\n'
    )
    + f'[[package]]\nname = "processkit"\nversion = "{VERSION}"\n'
    'source = { editable = "." }\n'
    'dependencies = [\n    { name = "jsonschema" },\n]\n\n'
    "[package.optional-dependencies]\n"
    'server = [\n    { name = "h11" },\n]\n'
)

DEPENDENCIES = """\
# Runtime dependencies

| Package | Purpose | License | Reviewed |
|---|---|---|---|
| `jsonschema` | Validation | MIT | 2026-11-11 |

## Optional extra `server`

| Package | Purpose | License | Reviewed |
|---|---|---|---|
| `h11` | HTTP parsing | MIT | 2026-11-12 |

| Package | Lower bound |
|---|---|
| `h11` | 0.16.0 |
"""

LICENSES = {
    "allowed": ["MIT"],
    "packages": {
        name: {"license": "MIT", "declared": "MIT", "reviewed": "2026-11-12"}
        for name in ("attrs", "h11", "jsonschema")
    },
}

FILES = {
    "pyproject.toml": PYPROJECT,
    "uv.lock": LOCK,
    "LICENSE": "MIT License\n",
    "CHANGELOG.md": "# Changelog\n",
    ".gitignore": "dist/\n",
    "SECURITY.md": (
        "# Security\n\nReport at "
        "https://github.com/example/example/security/advisories/new\n"
    ),
    "docs/dependencies.md": DEPENDENCIES,
    "docs/package-readme.md": "# processkit\n\nShort text.\n",
    "docs/other.md": "not shipped\n",
    "archive/old.md": "retired\n",
    "release/key.pem": "public key placeholder\n",
    ".standards/standard.md": "company standard\n",
    "src/context/skill.md": "v0 content\n",
    "src/processkit/__init__.py": '"""processkit."""\n',
    "src/processkit/_data/release.json": json.dumps(
        {"release": "1.0.0-beta.1.dev.0"}
    ),
    "ontology/source/release.json": "{}\n",
    "docs/specs/cli/v1/requirements.md": "frozen\n",
    "docs/specs/cli/v1/FREEZE.sha256": (
        hashlib.sha256(b"frozen\n").hexdigest() + "  requirements.md\n"
    ),
    "tools/generate.py": "import sys\nsys.exit(0)\n",
    "tools/release/build-constraints.txt": "hatchling==1.33.0 \\\n" + PIN,
    "tools/release/tools-requirements.txt": "bandit==1.9.4 \\\n" + PIN,
    "tools/release/licenses.json": json.dumps(LICENSES),
    "tools/release/advisories.json": json.dumps({"advisories": []}),
    "tools/release/static-analysis-review.json": json.dumps({"accepted": []}),
}


def write(root: Path, name: str, text: str) -> None:
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def commit(root: Path, message: str = "change") -> str:
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", message)
    return git(root, "rev-parse", "HEAD").strip()


@pytest.fixture()
def project(git_env: Path) -> Path:
    """A committed project that passes every source gate."""
    root = git_env / "project"
    root.mkdir()
    git(root, "init", "-q", "-b", "main")
    for name, text in FILES.items():
        write(root, name, text)
    commit(root, "init")
    # The freeze tag of the one frozen specification version, on an
    # earlier commit than the one that is built.
    git(root, "tag", "-a", "spec/cli/v1", "-m", "freeze cli v1")
    git(root, "commit", "-q", "--allow-empty", "-m", "after the freeze")
    return root


def identity(root: Path) -> tuple[str, str]:
    evidence = gates.source_identity(root).evidence
    return str(evidence["sourceCommit"]), str(evidence["sourceTree"])


def metadata(readme: str) -> bytes:
    head = (
        "Metadata-Version: 2.4\nName: processkit\n"
        f"Version: {VERSION}\n"
        "Requires-Dist: jsonschema>=4.21\n"
        "Requires-Dist: h11>=0.16.0; extra == 'server'\n"
    )
    return (head + "\n" + readme).encode("utf-8")


def members(root: Path) -> tuple[dict[str, bytes], dict[str, bytes]]:
    """Members of a correct source distribution and wheel of ``root``."""
    commit_id, tree = identity(root)
    stamp = gates.stamp_bytes(commit_id, tree)
    readme = (root / gates.README).read_text("utf-8")
    prefix = f"processkit-{VERSION}"
    info = f"{prefix}.dist-info"
    tracked = gates.tracked_files(root, commit_id)
    sdist = {
        name: (root / name.removeprefix(prefix + "/")).read_bytes()
        for name in gates.expected_sdist(tracked, prefix)
        if not name.endswith(("PKG-INFO", "_stamp.json"))
    }
    sdist[f"{prefix}/PKG-INFO"] = metadata(readme)
    sdist[f"{prefix}/{gates.STAMP}"] = stamp
    wheel = {
        name.removeprefix("src/"): (root / name).read_bytes()
        for name in tracked
        if name.startswith("src/processkit/")
    }
    wheel["processkit/_stamp.json"] = stamp
    wheel[f"{info}/METADATA"] = metadata(readme)
    wheel[f"{info}/WHEEL"] = (
        b"Wheel-Version: 1.0\nRoot-Is-Purelib: true\nTag: py3-none-any\n"
    )
    for name in ("RECORD", "entry_points.txt", "licenses/LICENSE"):
        wheel[f"{info}/{name}"] = b"x\n"
    return sdist, wheel


def pack(
    out: Path,
    sdist: dict[str, bytes],
    wheel: dict[str, bytes],
    wheel_tag: str = "py3-none-any",
) -> list[Path]:
    """Write the two artifacts from their members."""
    out.mkdir(parents=True, exist_ok=True)
    tar_path = out / f"processkit-{VERSION}.tar.gz"
    with tarfile.open(tar_path, "w:gz") as archive:
        for name, data in sorted(sdist.items()):
            info = tarfile.TarInfo(name)
            info.size = len(data)
            archive.addfile(info, io.BytesIO(data))
    zip_path = out / f"processkit-{VERSION}-{wheel_tag}.whl"
    with zipfile.ZipFile(zip_path, "w") as archive:
        for name, data in sorted(wheel.items()):
            archive.writestr(name, data)
    return [tar_path, zip_path]
