"""Artifact gates: allow-lists, forbidden trees, secrets, checksums."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from release_support import VERSION, commit, identity, members, pack, write

from tools.release import gates, sbom

PREFIX = f"processkit-{VERSION}"


def check(project: Path, artifacts: list[Path]) -> gates.Gate:
    commit_id, tree = identity(project)
    return gates.artifact_content(project, commit_id, tree, artifacts)


def problems(result: gates.Gate) -> str:
    assert result.outcome == gates.FAIL, result
    return "\n".join(result.problems)


@pytest.mark.req("PK-CLI-047", "PK-PROD-002")
def test_artifacts_of_the_allow_list_pass(
    project: Path, tmp_path: Path
) -> None:
    sdist, wheel = members(project)
    result = check(project, pack(tmp_path / "dist", sdist, wheel))
    assert result.outcome == gates.PASS, result.problems
    assert result.evidence["sdist"]["entries"] == len(sdist)
    assert result.evidence["wheel"]["entries"] == len(wheel)
    names = {name.removeprefix(PREFIX + "/") for name in sdist}
    assert names == {
        ".gitignore",
        "CHANGELOG.md",
        "LICENSE",
        "PKG-INFO",
        "docs/package-readme.md",
        "pyproject.toml",
        "src/processkit/__init__.py",
        "src/processkit/_data/release.json",
        "src/processkit/_stamp.json",
        "tools/release/build-constraints.txt",
        "uv.lock",
    }


@pytest.mark.req("PK-PROD-002")
@pytest.mark.parametrize(
    ("name", "reason"),
    [
        ("archive/old.md", "forbidden tree archive/"),
        ("release/key.pem", "forbidden tree release/"),
        ("dist/old.whl", "forbidden tree dist/"),
        ("docs-site/config.toml", "forbidden tree docs-site/"),
        ("src/context/skill.md", "forbidden tree"),
        ("src/.processkit/x.toml", "forbidden tree"),
        (".standards/standard.md", "hidden file or directory .standards"),
        (".claude/settings.json", "hidden file or directory .claude"),
        (".github/workflows/ci.yml", "hidden file or directory .github"),
        (".devcontainer/Dockerfile.local", "hidden file or directory"),
        ("src/processkit/.env", "hidden file or directory .env"),
        ("AGENTS.md", "forbidden file AGENTS.md"),
        ("processkit-v1.0-rfc-draft.md", "forbidden file"),
        ("src/processkit/server.pem", "forbidden file type server.pem"),
        ("src/processkit/__pycache__/x.cpython-312.pyc", "forbidden file"),
        ("docs/other.md", "not in the allow-list"),
        ("tests/unit/test_x.py", "not in the allow-list"),
        ("src/processkit/extra.py", "not in the allow-list"),
    ],
)
def test_a_forbidden_or_unexpected_path_in_the_sdist_is_refused(
    project: Path, tmp_path: Path, name: str, reason: str
) -> None:
    sdist, wheel = members(project)
    sdist[f"{PREFIX}/{name}"] = b"x\n"
    found = problems(check(project, pack(tmp_path / "dist", sdist, wheel)))
    assert f"sdist: {PREFIX}/{name}: {reason}" in found


@pytest.mark.req("PK-PROD-002")
@pytest.mark.parametrize(
    ("name", "reason"),
    [
        ("context/skill.md", "not in the allow-list"),
        ("processkit/extra.py", "not in the allow-list"),
        ("processkit/.hidden", "hidden file or directory"),
        ("archive/x.md", "forbidden tree archive/"),
        ("../evil.py", "unsafe path"),
        ("/etc/passwd", "unsafe path"),
    ],
)
def test_a_forbidden_or_unexpected_path_in_the_wheel_is_refused(
    project: Path, tmp_path: Path, name: str, reason: str
) -> None:
    sdist, wheel = members(project)
    wheel[name] = b"x\n"
    found = problems(check(project, pack(tmp_path / "dist", sdist, wheel)))
    assert f"wheel: {name}: {reason}" in found


@pytest.mark.req("PK-PROD-002")
def test_a_missing_file_is_refused(project: Path, tmp_path: Path) -> None:
    sdist, wheel = members(project)
    del sdist[f"{PREFIX}/LICENSE"]
    del wheel["processkit/__init__.py"]
    found = problems(check(project, pack(tmp_path / "dist", sdist, wheel)))
    assert f"sdist: {PREFIX}/LICENSE is missing" in found
    assert "wheel: processkit/__init__.py is missing" in found


SECRETS = {
    "private-key": "-----BEGIN OPENSSH PRIVATE KEY-----\n",
    "pem-block": "-----BEGIN PUBLIC KEY-----\n" + "MCowBQYDK2VwAyEA" * 3 + "\n",
    "aws-access-key": "key = AKIAIOSFODNN7EXAMPLE\n",
    "github-token": "token: ghp_" + "a1B2" * 9 + "\n",
    "slack-token": "xoxb-123456789012-abcdefghijkl\n",
    "jwt": "eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0.c2lnbmF0dXJl\n",
}


@pytest.mark.req("PK-SEC-011")
@pytest.mark.parametrize("pattern", sorted(SECRETS))
def test_key_material_in_an_artifact_is_refused(
    project: Path, tmp_path: Path, pattern: str
) -> None:
    write(
        project, "src/processkit/notes.py", f'TEXT = """{SECRETS[pattern]}"""'
    )
    commit(project)
    sdist, wheel = members(project)
    found = problems(check(project, pack(tmp_path / "dist", sdist, wheel)))
    assert f"notes.py: matches secret pattern {pattern}" in found
    assert "sdist: " in found and "wheel: " in found


def test_a_pem_marker_in_a_regular_expression_is_no_key_material() -> None:
    code = rb'CRL = re.compile(rb"-----BEGIN X509 CRL-----.*?-----END")'
    assert gates.secret_findings("x.py", code) == []


@pytest.mark.req("PK-OUT-005")
def test_a_stamp_that_differs_from_head_is_refused(
    project: Path, tmp_path: Path
) -> None:
    sdist, wheel = members(project)
    other = gates.stamp_bytes("0" * 40, "1" * 40)
    sdist[f"{PREFIX}/{gates.STAMP}"] = other
    wheel["processkit/_stamp.json"] = other
    found = problems(check(project, pack(tmp_path / "dist", sdist, wheel)))
    assert "sdist: the build stamp is not the source identity" in found
    assert "wheel: the build stamp is not the source identity" in found


@pytest.mark.req("PK-OUT-005")
def test_an_unstamped_artifact_is_refused(
    project: Path, tmp_path: Path
) -> None:
    sdist, wheel = members(project)
    del sdist[f"{PREFIX}/{gates.STAMP}"]
    del wheel["processkit/_stamp.json"]
    found = problems(check(project, pack(tmp_path / "dist", sdist, wheel)))
    assert "src/processkit/_stamp.json is missing" in found
    assert "wheel: the build stamp is not the source identity" in found


@pytest.mark.req("PK-CLI-047")
def test_a_platform_wheel_or_an_extra_artifact_is_refused(
    project: Path, tmp_path: Path
) -> None:
    sdist, wheel = members(project)
    tagged = pack(tmp_path / "a", sdist, wheel, "cp312-cp312-win_amd64")
    assert "artifact set is" in problems(check(project, tagged))
    extra = pack(tmp_path / "b", sdist, wheel)
    other = tmp_path / "b" / f"processkit-{VERSION}-py3-none-win_amd64.whl"
    other.write_bytes(b"")
    assert "artifact set is" in problems(check(project, [*extra, other]))
    info = f"{PREFIX}.dist-info/WHEEL"
    wheel[info] = wheel[info].replace(b"py3-none-any", b"cp312-abi3-linux")
    retagged = pack(tmp_path / "c", sdist, wheel)
    assert "not a pure py3-none-any wheel" in problems(check(project, retagged))


@pytest.mark.req("PK-OUT-005")
def test_metadata_that_differs_from_the_project_is_refused(
    project: Path, tmp_path: Path
) -> None:
    sdist, wheel = members(project)
    info = f"{PREFIX}.dist-info/METADATA"
    wheel[info] = (
        wheel[info]
        .replace(b"Version: 1.0.0b1.dev0", b"Version: 1.0.0b2")
        .replace(b"Short text.", b"The v0 README.")
        .replace(b"Requires-Dist: jsonschema>=4.21\n", b"")
    )
    found = problems(check(project, pack(tmp_path / "dist", sdist, wheel)))
    assert "wheel METADATA: Version is ['1.0.0b2']" in found
    assert "the long description is not docs/package-readme.md" in found
    assert "Requires-Dist ['h11'] differs" in found


@pytest.mark.req("PK-PROD-002")
def test_a_changed_allow_list_in_pyproject_is_refused(
    project: Path, tmp_path: Path
) -> None:
    sdist, wheel = members(project)
    artifacts = pack(tmp_path / "dist", sdist, wheel)
    text = (project / "pyproject.toml").read_text("utf-8")
    write(
        project,
        "pyproject.toml",
        text.replace('"CHANGELOG.md",', '"CHANGELOG.md",\n  "archive",'),
    )
    found = problems(check(project, artifacts))
    assert "the sdist only-include list differs" in found


def test_an_oversized_artifact_is_refused(
    project: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    sdist, wheel = members(project)
    monkeypatch.setattr(gates, "MAX_ARTIFACT_BYTES", 100)
    found = problems(check(project, pack(tmp_path / "dist", sdist, wheel)))
    assert "exceed the size bound" in found


def test_a_link_in_the_sdist_is_refused(project: Path, tmp_path: Path) -> None:
    import tarfile

    sdist, wheel = members(project)
    artifacts = pack(tmp_path / "dist", sdist, wheel)
    with tarfile.open(artifacts[0], "w:gz") as archive:
        info = tarfile.TarInfo(f"{PREFIX}/link")
        info.type = tarfile.SYMTYPE
        info.linkname = "/etc/passwd"
        archive.addfile(info)
    assert "link: not a regular file" in problems(check(project, artifacts))


@pytest.mark.req("PK-REL-001")
def test_reproducibility_compares_digests(tmp_path: Path) -> None:
    for folder, data in (("a", b"1"), ("b", b"1"), ("c", b"2")):
        (tmp_path / folder).mkdir()
        (tmp_path / folder / "x.whl").write_bytes(data)
    first = [tmp_path / "a" / "x.whl"]
    assert gates.reproducible(first, [tmp_path / "b" / "x.whl"]).ok
    differ = gates.reproducible(first, [tmp_path / "c" / "x.whl"])
    assert differ.outcome == gates.FAIL and "x.whl" in differ.problems[0]
    assert gates.reproducible(first, []).outcome == gates.FAIL
    assert gates.reproducible([], []).outcome == gates.FAIL


@pytest.mark.req("PK-REL-001")
def test_checksums_are_written_and_verified(tmp_path: Path) -> None:
    (tmp_path / "b.whl").write_bytes(b"wheel")
    (tmp_path / "a.tar.gz").write_bytes(b"sdist")
    listing = gates.checksums([tmp_path / "b.whl", tmp_path / "a.tar.gz"])
    lines = listing.decode("ascii").splitlines()
    assert [line.split(" *")[1] for line in lines] == ["a.tar.gz", "b.whl"]
    assert gates.verify_checksums(tmp_path) == ["SHA256SUMS is missing"]
    (tmp_path / "SHA256SUMS").write_bytes(listing)
    assert gates.verify_checksums(tmp_path) == []
    (tmp_path / "b.whl").write_bytes(b"tampered")
    assert gates.verify_checksums(tmp_path) == [
        "SHA256SUMS: b.whl has another digest"
    ]
    (tmp_path / "a.tar.gz").unlink()
    assert "SHA256SUMS: 'a.tar.gz' is missing" in gates.verify_checksums(
        tmp_path
    )


def audit(vulns: list[dict], **extra: object) -> str:
    dependency = {"name": "h11", "version": "0.14.0", "vulns": vulns, **extra}
    return json.dumps({"dependencies": [dependency], "fixes": []})


def test_the_advisory_scan_is_classified() -> None:
    clean = gates.audit_result("a", 0, audit([]))
    assert clean.outcome == gates.PASS
    fixable = audit([{"id": "GHSA-x", "fix_versions": ["0.16.0"]}])
    result = gates.audit_result("a", 1, fixable)
    assert result.outcome == gates.FAIL
    assert result.problems == ("h11 0.14.0: GHSA-x",)
    no_fix = audit([{"id": "GHSA-y", "fix_versions": []}])
    assert gates.audit_result("a", 1, no_fix).outcome == gates.WARN
    broken = gates.audit_result("a", 2, "connection refused")
    assert broken.outcome == gates.FAIL
    assert broken.evidence == {"scanner": "error"}
    skipped = audit([], skip_reason="not on the index")
    del json.loads(skipped)["dependencies"][0]["vulns"]
    assert gates.audit_result("a", 0, skipped).outcome == gates.FAIL
    assert gates.audit_result("a", 3, audit([])).outcome == gates.FAIL


def finding(test: str, severity: str, name: str = "processkit/a.py") -> dict:
    return {
        "test_id": test,
        "filename": name,
        "line_number": 3,
        "issue_severity": severity,
        "issue_text": "text",
    }


def bandit(results: list[dict], loc: int = 10) -> str:
    totals = {"loc": loc}
    for level in ("LOW", "MEDIUM", "HIGH"):
        totals[f"SEVERITY.{level}"] = sum(
            1 for r in results if r["issue_severity"] == level
        )
    return json.dumps(
        {"results": results, "metrics": {"_totals": totals}, "errors": []}
    )


def test_the_static_analysis_is_classified() -> None:
    review = {
        "accepted": [{"test": "B108", "file": "processkit/a.py", "count": 1}]
    }
    low = gates.static_analysis_result(bandit([finding("B101", "LOW")]), review)
    assert low.outcome == gates.PASS
    assert low.evidence["lowByTest"] == {"B101": 1}
    reviewed = bandit([finding("B108", "MEDIUM")])
    assert gates.static_analysis_result(reviewed, review).outcome == gates.PASS
    more = bandit([finding("B108", "MEDIUM"), finding("B108", "MEDIUM")])
    result = gates.static_analysis_result(more, review)
    assert "2 findings, 1 reviewed" in result.problems[0]
    other = bandit([finding("B108", "MEDIUM", "processkit/b.py")])
    assert gates.static_analysis_result(other, review).outcome == gates.FAIL
    high = bandit([finding("B602", "HIGH")])
    assert gates.static_analysis_result(high, review).outcome == gates.FAIL
    accepted_high = {
        "accepted": [{"test": "B602", "file": "processkit/a.py", "count": 1}]
    }
    assert (
        gates.static_analysis_result(high, accepted_high).outcome == gates.FAIL
    )
    assert gates.static_analysis_result("", review).outcome == gates.FAIL
    empty = gates.static_analysis_result(bandit([], loc=0), review)
    assert empty.problems == ("the analyzer read no code",)


def test_the_secret_scan_is_classified() -> None:
    plugins = [{"name": "PrivateKeyDetector"}]
    clean = json.dumps({"plugins_used": plugins, "results": {}})
    assert gates.secret_scan_result(clean).outcome == gates.PASS
    found = json.dumps(
        {
            "plugins_used": plugins,
            "results": {"a.py": [{"type": "Private Key", "line_number": 2}]},
        }
    )
    result = gates.secret_scan_result(found)
    assert result.problems == ("a.py:2: Private Key",)
    none = json.dumps({"plugins_used": [], "results": {}})
    assert gates.secret_scan_result(none).outcome == gates.FAIL
    assert gates.secret_scan_result("Traceback").outcome == gates.FAIL


@pytest.mark.req("PK-REL-001")
def test_the_bill_of_materials_comes_from_the_lock(project: Path) -> None:
    commit_id, tree = identity(project)
    artifacts = {"processkit.whl": "0" * 64}
    document = sbom.build(project, commit_id, tree, 1794485690, artifacts)
    again = sbom.build(project, commit_id, tree, 1794485690, artifacts)
    assert sbom.serialize(document) == sbom.serialize(again)
    assert document["bomFormat"] == "CycloneDX"
    assert document["specVersion"] == "1.6"
    assert document["metadata"]["timestamp"] == "2026-11-12T12:14:50Z"
    by_role: dict[str, list[dict]] = {}
    for component in document["components"]:
        role = next(
            p["value"]
            for p in component["properties"]
            if p["name"] == sbom.ROLE
        )
        by_role.setdefault(role, []).append(component)
    locked = {c["name"]: c for c in by_role["locked-dependency"]}
    assert sorted(locked) == ["attrs", "h11", "jsonschema"]
    assert locked["attrs"]["scope"] == "required"
    assert locked["h11"]["scope"] == "optional"
    assert {"name": "processkit:extra", "value": "server"} in locked["h11"][
        "properties"
    ]
    assert locked["attrs"]["purl"] == "pkg:pypi/attrs@26.1.0"
    assert locked["attrs"]["licenses"] == [{"license": {"id": "MIT"}}]
    reference = locked["attrs"]["externalReferences"][0]
    assert reference["hashes"] == [{"alg": "SHA-256", "content": "ab" * 32}]
    external = by_role["external-runtime-prerequisite"]
    assert [c["name"] for c in external] == ["CPython", "OpenSSL", "Git"]
    assert all("version" not in c for c in external)
    properties = {
        p["name"]: p["value"] for p in document["metadata"]["properties"]
    }
    assert properties["processkit:sourceCommit"] == commit_id
    assert properties["processkit:sourceTree"] == tree
    assert properties["processkit:artifact:processkit.whl"] == (
        "sha256:" + "0" * 64
    )
    root = document["dependencies"][0]
    assert root["dependsOn"] == [
        "pkg:pypi/h11@0.16.0",
        "pkg:pypi/jsonschema@4.26.0",
    ]


def test_export_tree_holds_the_committed_files_only(
    project: Path, tmp_path: Path
) -> None:
    write(project, "ignored-by-nobody.txt", "untracked\n")
    write(project, "CHANGELOG.md", "uncommitted edit\n")
    commit_id, _ = identity(project)
    gates.export_tree(project, commit_id, tmp_path / "tree")
    assert not (tmp_path / "tree" / "ignored-by-nobody.txt").exists()
    assert not (tmp_path / "tree" / ".git").exists()
    text = (tmp_path / "tree" / "CHANGELOG.md").read_text("utf-8")
    assert text == "# Changelog\n"


def test_the_clean_environment_drops_python_and_index_variables(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("PYTHONPATH", "/src")
    monkeypatch.setenv("VIRTUAL_ENV", "/venv")
    monkeypatch.setenv("UV_INDEX_URL", "https://mirror.example.invalid")
    monkeypatch.setenv("PIP_EXTRA_INDEX_URL", "https://x.example.invalid")
    env = gates.clean_environment({"SOURCE_DATE_EPOCH": "1"})
    assert not {"PYTHONPATH", "VIRTUAL_ENV", "UV_INDEX_URL"} & set(env)
    assert "PIP_EXTRA_INDEX_URL" not in env
    assert env["SOURCE_DATE_EPOCH"] == "1" and "PATH" in env
