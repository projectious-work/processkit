"""Clean environments with the built wheel, for artifact tests.

For every requested interpreter and variant (``base``, ``server``) the
command creates an empty virtual environment, installs the wheel of an
evidence directory with the hashed lock export as constraints, proves
that ``processkit`` resolves into that environment, smokes three
commands, and prints what the acceptance suite needs (PK-REL-002,
PK1-P8 review finding 9)::

    uv run python -m tools.release.artifact_env \\
        --artifacts dist/release-evidence/<version>/<commit> \\
        --work <empty directory> --python 3.12 --python 3.13

``--python`` takes a version that ``uv`` can find or the path of an
interpreter. Standard library plus ``uv``; no shell.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
import tempfile
from collections.abc import Mapping, Sequence
from pathlib import Path

from tools.release import gates

VARIANTS = ("base", "server")
CONSTRAINTS = "requirements-server.txt"

PROBE = """\
import importlib.util, json, platform, ssl, sys, sysconfig
from importlib import metadata
import processkit

def declared(meta):
    expression = meta.get("License-Expression")
    if expression:
        return expression
    text = (meta.get("License") or "").strip().splitlines()[:1]
    text += [c for c in meta.get_all("Classifier") or []
             if c.startswith("License ::")]
    return "; ".join(text)

print(json.dumps({
    "module": processkit.__file__,
    "purelib": sysconfig.get_paths()["purelib"],
    "prefix": sys.prefix,
    "python": platform.python_version(),
    "implementation": platform.python_implementation(),
    "openssl": ssl.OPENSSL_VERSION,
    "serverModules": {
        name: importlib.util.find_spec(name) is not None
        for name in ("cryptography", "h11", "jwt")
    },
    "distributions": {
        d.metadata["Name"]: {
            "version": d.version, "declared": declared(d.metadata)
        }
        for d in metadata.distributions()
    },
}))
"""


class ArtifactError(Exception):
    """An environment could not be created or failed a check."""


def _checked(command: Sequence[str], cwd: Path, env: Mapping[str, str]) -> str:
    done = gates.run(command, cwd, env)
    if done.returncode != 0:
        raise ArtifactError(
            f"{' '.join(command[:4])} ...: exit {done.returncode}\n"
            f"{done.stderr.strip()[-2000:]}"
        )
    return done.stdout


def find_artifacts(directory: Path) -> dict[str, Path]:
    """Wheel, source distribution, and constraints of a verified set."""
    problems = gates.verify_checksums(directory)
    if problems:
        raise ArtifactError("; ".join(problems))
    listed = {
        line.partition(" *")[2]
        for line in (directory / "SHA256SUMS").read_text("ascii").splitlines()
    }
    wheels = sorted(name for name in listed if name.endswith(".whl"))
    sdists = sorted(name for name in listed if name.endswith(".tar.gz"))
    if len(wheels) != 1 or len(sdists) != 1 or CONSTRAINTS not in listed:
        raise ArtifactError(
            "SHA256SUMS must list one wheel, one source distribution, and "
            f"{CONSTRAINTS}"
        )
    return {
        "wheel": directory / wheels[0],
        "sdist": directory / sdists[0],
        "constraints": directory / CONSTRAINTS,
    }


def git_only_path(work: Path) -> Path:
    """A directory that holds only a link to ``git``."""
    git = shutil.which("git")
    if git is None:
        raise ArtifactError("git is not on PATH")
    folder = work / "git-only-path"
    folder.mkdir(parents=True, exist_ok=True)
    link = folder / "git"
    if link.is_symlink() or link.exists():
        link.unlink()
    link.symlink_to(Path(git).resolve())
    return folder


def create(
    python: str,
    variant: str,
    work: Path,
    wheel: Path,
    constraints: Path,
    uv: str = "uv",
) -> dict[str, object]:
    """Create one environment; return its record."""
    if variant not in VARIANTS:
        raise ArtifactError(f"unknown variant {variant}")
    env = gates.clean_environment()
    label = Path(python).name if os.sep in python else python
    target = work / f"py{label.removeprefix('python')}-{variant}"
    if target.exists():
        raise ArtifactError(f"{target} exists; use an empty --work")
    work.mkdir(parents=True, exist_ok=True)
    _checked(
        [uv, "venv", "--quiet", "--python", python, str(target)], work, env
    )
    interpreter = target / "bin" / "python"
    extra = "[server]" if variant == "server" else ""
    requirement = work / f"{target.name}-install.txt"
    requirement.write_text(
        f"processkit{extra} @ {wheel.resolve().as_uri()} "
        f"--hash=sha256:{gates.sha256_file(wheel)}\n",
        encoding="utf-8",
    )
    _checked(
        [
            uv,
            "pip",
            "install",
            "--quiet",
            "--python",
            str(interpreter),
            "--require-hashes",
            "--requirement",
            str(requirement),
            "--constraint",
            str(constraints.resolve()),
        ],
        work,
        env,
    )
    neutral = Path(tempfile.mkdtemp(prefix="neutral-", dir=work))
    probe = json.loads(_checked([str(interpreter), "-c", PROBE], neutral, env))
    module = Path(probe["module"]).resolve()
    purelib = Path(probe["purelib"]).resolve()
    resolves = module.is_relative_to(purelib) and purelib.is_relative_to(
        target.resolve()
    )
    if not resolves:
        raise ArtifactError(
            f"processkit resolves to {module}, not into {purelib}"
        )
    # The MCP SDK, a base dependency (ANI-064), brings pyjwt[crypto]
    # (cryptography) and uvicorn (h11): both variants hold the three
    # modules that the shared server imports.
    if not all(probe["serverModules"].values()):
        raise ArtifactError(
            f"variant {variant}: server modules {probe['serverModules']}"
        )
    program = target / "bin" / "processkit"
    if not program.is_file():
        raise ArtifactError(f"{program} is missing")
    return {
        "variant": variant,
        "requestedPython": python,
        "python": probe["python"],
        "implementation": probe["implementation"],
        "openssl": probe["openssl"],
        "environment": str(target),
        "program": str(program),
        "module": str(module),
        "resolvesIntoSitePackages": True,
        "distributions": {
            gates.normalize(name): value
            for name, value in sorted(probe["distributions"].items())
        },
    }


def smoke(program: str, path: Path, work: Path) -> dict[str, object]:
    """``version``, ``init``, and ``validate`` with only ``git`` on PATH."""
    home = Path(tempfile.mkdtemp(prefix="home-", dir=work))
    repo = home / "repo"
    repo.mkdir()
    env = {
        "PATH": str(path),
        "HOME": str(home),
        "LANG": "C.UTF-8",
        "LC_ALL": "C.UTF-8",
        "GIT_CONFIG_GLOBAL": str(home / ".gitconfig"),
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_TERMINAL_PROMPT": "0",
    }
    _checked(["git", "init", "-q", "-b", "main", str(repo)], home, env)
    version = json.loads(
        _checked([program, "version", "-o", "json"], repo, env)
    )
    outcomes = {"version": version["outcome"]}
    for name, arguments in (
        ("init", ["init", "--yes", "-o", "json"]),
        ("validate", ["validate", "-o", "json"]),
    ):
        result = json.loads(_checked([program, *arguments], repo, env))
        outcomes[name] = result["outcome"]
    return {"version": version["data"], "outcomes": outcomes}


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m tools.release.artifact_env",
        description="Create clean environments with the built wheel.",
    )
    parser.add_argument("--artifacts", required=True, type=Path)
    parser.add_argument("--work", required=True, type=Path)
    parser.add_argument("--python", action="append", required=True)
    parser.add_argument(
        "--variant", action="append", choices=VARIANTS, default=None
    )
    args = parser.parse_args(argv)
    work = args.work.resolve()
    try:
        found = find_artifacts(args.artifacts.resolve())
        path = git_only_path(work)
        records = []
        for python in args.python:
            for variant in args.variant or VARIANTS:
                record = create(
                    python, variant, work, found["wheel"], found["constraints"]
                )
                record["smoke"] = smoke(str(record["program"]), path, work)
                records.append(record)
    except ArtifactError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    document = {
        "artifacts": str(args.artifacts.resolve()),
        "wheelSha256": gates.sha256_file(found["wheel"]),
        "minimalPath": str(path),
        "unsetVariables": ["PYTHONPATH", "VIRTUAL_ENV"],
        "environments": records,
    }
    (work / "artifact-envs.json").write_bytes(gates.canonical(document))
    for record in records:
        version = record["smoke"]["version"]
        print(f"# CPython {record['python']}, {record['variant']} install")
        print(f"#   sourceCommit {version['sourceCommit']}")
        print(f"#   module {record['module']}")
        print(f"PROCESSKIT_TEST_CMD={record['program']}")
        print(f"PATH={path}")
    print(f"# record: {work / 'artifact-envs.json'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
