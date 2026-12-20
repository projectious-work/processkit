"""Fail-closed release build of the processkit v1 package.

Usage, from a clean worktree in the development container::

    uv run python -m tools.release.build --check-only
    uv run python -m tools.release.build --out dist/release-evidence

The build checks the source (clean tree, lock, immutable inputs,
dependency record, licenses, generator drift, specification freeze
against the digest files and the freeze tags, version, security
policy), compares every locked digest with the package index, exports
the committed tree, writes the build
stamp into that copy only, builds the source distribution and the wheel
twice with ``uv build``, and checks the artifacts (reproducibility,
allow-lists, secrets, advisories, static analysis, installation). A
passed build leaves the evidence directory
``<out>/<version>/<commit>/``; a failed build leaves only
``<out>/<version>/<commit>-failed/build-record.json``.

Nothing is signed, tagged, published, or pushed here; see
``docs/release-build.md``.
"""

from __future__ import annotations

import argparse
import json
import platform
import shutil
import ssl
import sys
import tempfile
import tomllib
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path

from tools.release import artifact_env, gates, sbom
from tools.release.gates import FAIL, PASS, Gate

REPO = Path(__file__).resolve().parents[2]
RECORD_VERSION = 1
SIGNATURES = {
    "present": False,
    "reason": "The development container signs nothing. security@v1 "
    "PK-SEC-010 and PK-SEC-030 require Sigstore bundles signed by the "
    "release workflow identity; that is work of the human-controlled "
    "host and needs the owner decision A8-02 (PK1-P8 baseline).",
}
NOT_PROVEN = (
    "signatures and provenance attestation (PK-SEC-010, PK-SEC-030)",
    "an exact annotated tag (PK-REL-001); the tag is created on the host "
    "after the merge, and the publisher verifies that the tag tree "
    "equals source.sourceTree",
    "platforms other than the one in toolchain.platform (x86_64 Linux, macOS)",
    "publication and post-publication verification",
)


def _now() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def _first_line(command: Sequence[str], cwd: Path) -> str | None:
    done = gates.run(command, cwd)
    lines = (done.stdout or done.stderr).strip().splitlines()
    return lines[0] if done.returncode == 0 and lines else None


class Build:
    """One run of the release build."""

    def __init__(self, repo: Path, python: str, uv: str = "uv") -> None:
        self.repo = repo
        self.python = python
        self.uv = uv
        self.gates: list[Gate] = []
        self.started = _now()
        self.identity: dict[str, object] = {}
        self.extra: dict[str, object] = {}
        self.evidence: dict[str, bytes] = {}

    def add(self, result: Gate) -> Gate:
        self.gates.append(result)
        return result

    @property
    def ok(self) -> bool:
        return all(result.ok for result in self.gates)

    def _log(self, name: str, done) -> None:
        """Keep the raw scanner output, as the security standard asks."""
        self.evidence[f"logs/{name}.json"] = done.stdout.encode("utf-8")
        text = f"exit {done.returncode}\n{done.stderr}"
        self.evidence[f"logs/{name}.stderr.txt"] = text.encode("utf-8")

    # --- stages -----------------------------------------------------------

    def check_source(self) -> bool:
        """Source gates; all run, so one report names every problem."""
        identity = self.add(gates.source_identity(self.repo))
        self.identity = dict(identity.evidence)
        checks = (
            lambda: gates.lock_check(self.repo, self.uv),
            lambda: gates.immutable_inputs(self.repo),
            lambda: gates.dependency_record(self.repo),
            lambda: gates.license_review(self.repo),
            lambda: gates.generator_check(self.repo),
            lambda: gates.spec_freeze(self.repo),
            lambda: gates.version_consistency(self.repo),
            lambda: gates.security_policy(self.repo),
        )
        for check in checks:
            try:
                self.add(check())
            except (OSError, ValueError, KeyError, TypeError) as error:
                self.add(
                    Gate(
                        "source-input",
                        "PK-SEC-011",
                        FAIL,
                        (f"unreadable source input: {error!r}",),
                    )
                )
        return self.ok

    def check_lock_digests(self, index=gates.index_files) -> bool:
        """The locked digests against the package index (network)."""
        try:
            self.add(gates.locked_digests(self.repo, index))
        except (OSError, ValueError, KeyError, TypeError) as error:
            self.add(
                Gate(
                    "locked-digests",
                    "PK-SEC-011",
                    FAIL,
                    (f"unreadable source input: {error!r}",),
                )
            )
        return self.ok

    def _build_once(self, work: Path, label: str) -> list[Path]:
        tree = work / f"tree-{label}"
        out = work / f"dist-{label}"
        commit = str(self.identity["sourceCommit"])
        gates.export_tree(self.repo, commit, tree)
        stamp = gates.stamp_bytes(commit, str(self.identity["sourceTree"]))
        (tree / gates.STAMP).write_bytes(stamp)
        env = gates.clean_environment(
            {"SOURCE_DATE_EPOCH": str(self.identity["commitTime"])}
        )
        done = gates.run(
            [
                self.uv,
                "build",
                "--python",
                self.python,
                "--require-hashes",
                "--build-constraints",
                str(tree / gates.BUILD_CONSTRAINTS),
                "--out-dir",
                str(out),
                str(tree),
            ],
            work,
            env,
        )
        self.evidence[f"logs/uv-build-{label}.log"] = (
            done.stdout + done.stderr
        ).encode("utf-8")
        if done.returncode != 0:
            tail = done.stderr.strip()[-800:]
            raise RuntimeError(f"uv build: exit {done.returncode}: {tail}")
        return sorted(p for p in out.iterdir() if p.name != ".gitignore")

    def build(self, work: Path) -> list[Path]:
        """Build twice from two exports; check content and equality."""
        try:
            first = self._build_once(work, "1")
            second = self._build_once(work, "2")
        except (RuntimeError, OSError) as error:
            self.add(Gate("build", "PK-REL-001", FAIL, (str(error),)))
            return []
        self.add(Gate("build", "PK-REL-001", PASS))
        self.add(gates.reproducible(first, second))
        self.add(
            gates.artifact_content(
                self.repo,
                str(self.identity["sourceCommit"]),
                str(self.identity["sourceTree"]),
                first,
            )
        )
        return first

    def export_requirements(self, work: Path) -> dict[str, Path]:
        """Hashed exports of the lock: base, and with the extra."""
        files = {}
        problems = []
        for name, extra in (("base", []), ("server", ["--extra", "server"])):
            target = work / f"requirements-{name}.txt"
            done = gates.run(
                [
                    self.uv,
                    "export",
                    "--quiet",
                    "--frozen",
                    "--no-dev",
                    "--no-emit-project",
                    "--no-header",
                    "--format",
                    "requirements-txt",
                    *extra,
                    "--output-file",
                    str(target),
                ],
                self.repo,
            )
            if done.returncode != 0 or not target.is_file():
                problems.append(f"uv export ({name}): {done.stderr.strip()}")
                continue
            entries, unpinned = gates.parse_requirements(
                target.read_text("utf-8")
            )
            problems += [f"{target.name}: unpinned {x}" for x in unpinned]
            problems += [
                f"{target.name}: {pkg} has no hash"
                for pkg, entry in entries.items()
                if not entry["hashes"]
            ]
            files[name] = target
        self.add(gates.gate("lock-export", "PK-SEC-011", problems))
        return files

    def tools(self, work: Path) -> Path | None:
        """Environment with the pinned, hashed scanners."""
        target = work / "tools-env"
        env = gates.clean_environment()
        steps = (
            [self.uv, "venv", "--quiet", "--python", self.python, str(target)],
            [
                self.uv,
                "pip",
                "install",
                "--quiet",
                "--python",
                str(target / "bin" / "python"),
                "--require-hashes",
                "--requirement",
                str(self.repo / gates.TOOLS_REQUIREMENTS),
            ],
        )
        for step in steps:
            done = gates.run(step, work, env)
            if done.returncode != 0:
                self.add(
                    Gate(
                        "scanner-tools",
                        "security standard",
                        FAIL,
                        (
                            "the pinned scanners could not be installed: "
                            + done.stderr.strip()[-800:],
                        ),
                    )
                )
                return None
        self.add(Gate("scanner-tools", "security standard", PASS))
        return target / "bin"

    def scan(
        self, work: Path, tools: Path, artifacts: list[Path], exports: dict
    ) -> None:
        """Advisories, static analysis, and secrets."""
        env = gates.clean_environment()
        audits = (
            ("advisory-scan-runtime", exports["server"]),
            ("advisory-scan-build", self.repo / gates.BUILD_CONSTRAINTS),
        )
        for gate_id, requirements in audits:
            done = gates.run(
                [
                    str(tools / "pip-audit"),
                    "--require-hashes",
                    "--disable-pip",
                    "--requirement",
                    str(requirements),
                    "--format",
                    "json",
                    "--progress-spinner",
                    "off",
                ],
                work,
                env,
            )
            self._log(gate_id, done)
            self.add(gates.audit_result(gate_id, done.returncode, done.stdout))
        unpacked = work / "unpacked"
        for artifact in artifacts:
            kind = "wheel" if artifact.name.endswith(".whl") else "sdist"
            gates.unpack(artifact, unpacked / kind)
        done = gates.run(
            [
                str(tools / "bandit"),
                "--quiet",
                "--recursive",
                "processkit",
                "--format",
                "json",
            ],
            unpacked / "wheel",
            env,
        )
        self._log("static-analysis", done)
        review = json.loads(
            (self.repo / gates.STATIC_REVIEW).read_text("utf-8")
        )
        self.add(gates.static_analysis_result(done.stdout, review))
        done = gates.run(
            [
                str(tools / "detect-secrets"),
                "scan",
                "--all-files",
                "--disable-plugin",
                "HexHighEntropyString",
                "--disable-plugin",
                "Base64HighEntropyString",
                ".",
            ],
            unpacked,
            env,
        )
        self._log("secret-scan", done)
        self.add(gates.secret_scan_result(done.stdout))

    def bill_of_materials(
        self, work: Path, tools: Path, artifacts: list[Path]
    ) -> Path | None:
        document = sbom.build(
            self.repo,
            str(self.identity["sourceCommit"]),
            str(self.identity["sourceTree"]),
            int(self.identity["commitTime"]),
            {path.name: gates.sha256_file(path) for path in artifacts},
        )
        version = document["metadata"]["component"]["version"]
        target = work / f"processkit-{version}.cdx.json"
        target.write_bytes(sbom.serialize(document))
        done = gates.run(
            [str(tools / "python"), "-c", sbom.VALIDATOR, str(target)],
            work,
            gates.clean_environment(),
        )
        problems = []
        if done.returncode != 0:
            problems.append(
                "not valid CycloneDX 1.6: "
                + (done.stdout + done.stderr).strip()[-800:]
            )
        roles = [
            prop["value"]
            for component in document["components"]
            for prop in component["properties"]
            if prop["name"] == sbom.ROLE
        ]
        evidence = {
            "file": target.name,
            "specVersion": document["specVersion"],
            "lockedComponents": roles.count("locked-dependency"),
            "externalPrerequisites": roles.count(
                "external-runtime-prerequisite"
            ),
            "validatedWith": "cyclonedx-python-lib JsonStrictValidator",
        }
        self.add(gates.gate("sbom", "PK-REL-001", problems, evidence))
        return target if not problems else None

    def installed(self, work: Path, wheel: Path, constraints: Path) -> None:
        """Install the wheel; the program reports the source identity."""
        problems: list[str] = []
        evidence: dict[str, object] = {}
        try:
            record = artifact_env.create(
                self.python, "server", work / "envs", wheel, constraints
            )
            path = artifact_env.git_only_path(work / "envs")
            smoke = artifact_env.smoke(str(record["program"]), path, work)
        except (artifact_env.ArtifactError, ValueError, KeyError) as error:
            self.add(
                Gate("installed-artifact", "PK-OUT-005", FAIL, (str(error),))
            )
            return
        version = smoke["version"]
        if version["sourceCommit"] != self.identity["sourceCommit"]:
            problems.append(
                f"the installed program reports sourceCommit "
                f"{version['sourceCommit']}"
            )
        project = tomllib.loads(
            (self.repo / "pyproject.toml").read_text("utf-8")
        )["project"]
        if version["release"] != gates.semver(project["version"]):
            problems.append(f"the program reports release {version['release']}")
        distributions = dict(record["distributions"])
        distributions.pop(gates.normalize(project["name"]), None)
        evidence = {
            "python": record["python"],
            "openssl": record["openssl"],
            "version": version,
            "smoke": smoke["outcomes"],
            "distributions": {
                name: value["version"] for name, value in distributions.items()
            },
        }
        self.extra["installed"] = evidence
        self.add(
            gates.gate("installed-artifact", "PK-OUT-005", problems, evidence)
        )
        metadata = gates.license_review(self.repo, distributions)
        self.add(
            Gate(
                "license-metadata",
                metadata.requirement,
                metadata.outcome,
                metadata.problems,
                metadata.evidence,
            )
        )

    # --- record -----------------------------------------------------------

    def _build_python(self) -> str | None:
        found = _first_line([self.uv, "python", "find", self.python], self.repo)
        if found is None:
            return None
        code = "import platform as p, ssl; print(p.python_implementation(),"
        code += " p.python_version(), '/', ssl.OPENSSL_VERSION)"
        return _first_line([found, "-c", code], self.repo)

    def toolchain(self) -> dict[str, object]:
        constraints = self.repo / gates.BUILD_CONSTRAINTS
        closure = {}
        if constraints.is_file():
            entries, _ = gates.parse_requirements(
                constraints.read_text("utf-8")
            )
            closure = {
                name: e["version"] for name, e in sorted(entries.items())
            }
        tools = self.repo / gates.TOOLS_REQUIREMENTS
        scanners = {}
        if tools.is_file():
            entries, _ = gates.parse_requirements(tools.read_text("utf-8"))
            scanners = {
                name: entries[name]["version"]
                for name in (
                    "pip-audit",
                    "bandit",
                    "detect-secrets",
                    "cyclonedx-python-lib",
                )
                if name in entries
            }
        return {
            "uv": _first_line([self.uv, "--version"], self.repo),
            "git": _first_line(["git", "--version"], self.repo),
            "driverPython": platform.python_version(),
            "driverOpenssl": ssl.OPENSSL_VERSION,
            "buildPythonRequest": self.python,
            "buildPython": self._build_python(),
            "buildClosure": closure,
            "scanners": scanners,
            "platform": platform.platform(),
            "machine": platform.machine(),
        }

    def record(self, mode: str, artifacts: Sequence[Path] = ()) -> dict:
        inputs = {}
        for name in (
            "pyproject.toml",
            "uv.lock",
            gates.BUILD_CONSTRAINTS,
            gates.TOOLS_REQUIREMENTS,
            gates.LICENSES,
            gates.STATIC_REVIEW,
            gates.ADVISORIES,
            "docs/dependencies.md",
        ):
            path = self.repo / name
            inputs[name] = gates.sha256_file(path) if path.is_file() else None
        version = None
        try:
            version = tomllib.loads(
                (self.repo / "pyproject.toml").read_text("utf-8")
            )["project"]["version"]
        except (OSError, ValueError, KeyError):
            pass
        return {
            "recordVersion": RECORD_VERSION,
            "result": "passed" if self.ok else "failed",
            "mode": mode,
            "project": "processkit",
            "version": version,
            "release": gates.semver(version) if version else None,
            "source": self.identity,
            "sourceDateEpoch": self.identity.get("commitTime"),
            "startedAt": self.started,
            "finishedAt": _now(),
            "toolchain": self.toolchain(),
            "inputs": inputs,
            "artifacts": [
                {
                    "file": path.name,
                    "bytes": path.stat().st_size,
                    "sha256": gates.sha256_file(path),
                }
                for path in sorted(artifacts, key=lambda p: p.name)
            ],
            "gates": [result.record() for result in self.gates],
            "signatures": SIGNATURES,
            "notProven": list(NOT_PROVEN),
            **self.extra,
        }


def _report(build: Build) -> None:
    for result in build.gates:
        print(f"{result.outcome:8} {result.id}  [{result.requirement}]")
        for problem in result.problems:
            print(f"           {problem}")


def run(
    repo: Path,
    out: Path | None,
    python: str = "3.12",
    check_only: bool = False,
) -> tuple[int, Path | None]:
    """Run the build; return the exit code and the evidence directory."""
    build = Build(repo, python)
    mode = "check-only" if check_only else "build"
    source_ok = build.check_source()
    if check_only or out is None:
        _report(build)
        print(json.dumps({"result": "passed" if source_ok else "failed"}))
        return (0 if source_ok else 1), None
    version = "unknown"
    try:
        version = tomllib.loads((repo / "pyproject.toml").read_text("utf-8"))[
            "project"
        ]["version"]
    except (OSError, ValueError, KeyError):
        pass
    commit = str(build.identity.get("sourceCommit") or "unknown")
    final = out / version / commit
    failed = out / version / f"{commit}-failed"
    if final.exists():
        print(
            f"error: {final} exists; evidence is never overwritten",
            file=sys.stderr,
        )
        return 1, None
    artifacts: list[Path] = []
    with tempfile.TemporaryDirectory(prefix="processkit-release-") as name:
        work = Path(name)
        if source_ok and build.check_lock_digests():
            artifacts = build.build(work)
        exports = build.export_requirements(work) if build.ok else {}
        tools = build.tools(work) if build.ok else None
        files: list[Path] = []
        if build.ok and tools is not None:
            build.scan(work, tools, artifacts, exports)
            bom = build.bill_of_materials(work, tools, artifacts)
            wheel = next(p for p in artifacts if p.name.endswith(".whl"))
            build.installed(work, wheel, exports["server"])
            if bom is not None:
                files = [*artifacts, bom, *exports.values()]
        target = final if build.ok else failed
        if failed.exists():
            shutil.rmtree(failed)
        target.mkdir(parents=True)
        if build.ok:
            for path in files:
                shutil.copyfile(path, target / path.name)
            listed = [target / path.name for path in files]
            (target / "SHA256SUMS").write_bytes(gates.checksums(listed))
            problems = gates.verify_checksums(target)
            build.add(gates.gate("checksums", "PK-REL-001", problems))
            for name, data in build.evidence.items():
                path = target / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(data)
        record = build.record(mode, files if build.ok else artifacts)
        (target / "build-record.json").write_bytes(gates.canonical(record))
    _report(build)
    print(f"{'passed' if build.ok else 'FAILED'}: {target}")
    return (0 if build.ok else 1), target


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m tools.release.build",
        description="Fail-closed release build of the processkit package.",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=REPO / "dist" / "release-evidence",
        help="evidence root (default: dist/release-evidence)",
    )
    parser.add_argument(
        "--python",
        default="3.12",
        help="interpreter of the build environment (default: 3.12)",
    )
    parser.add_argument(
        "--check-only",
        action="store_true",
        help="run the source gates only; build nothing",
    )
    args = parser.parse_args(argv)
    code, _ = run(REPO, args.out.resolve(), args.python, args.check_only)
    return code


if __name__ == "__main__":
    sys.exit(main())
