"""CycloneDX 1.6 bill of materials from ``uv.lock`` (PK-REL-001).

The document describes the locked runtime closure of the package for
every supported platform, not one installation: each component lists
all locked distribution files with their digests. Programs that
processkit needs but does not ship (CPython, OpenSSL, Git) are separate
components with the role ``external-runtime-prerequisite``. The output
depends only on the inputs, so equal inputs give equal bytes.
"""

from __future__ import annotations

import json
import tomllib
import uuid
from collections.abc import Mapping
from datetime import UTC, datetime
from pathlib import Path

from tools.release import gates

ROLE = "processkit:role"
PREREQUISITES = (
    {
        "type": "platform",
        "name": "CPython",
        "requirement": ">=3.12",
        "use": "interpreter of the package (requires-python)",
    },
    {
        "type": "library",
        "name": "OpenSSL",
        "requirement": "the library of the interpreter's ssl module",
        "use": "TLS, certificate path validation, and revocation checks "
        "of the shared server through the standard-library ssl module",
    },
    {
        "type": "application",
        "name": "Git",
        "requirement": ">=2.47.0",
        "use": "started as a program by every command (read-only) and "
        "by processkit fetch",
    },
)


def _purl(name: str, version: str) -> str:
    return f"pkg:pypi/{gates.normalize(name)}@{version}"


def _license(expression: str | None) -> list[dict]:
    if not expression:
        return []
    if " OR " in expression or " AND " in expression:
        return [{"expression": expression}]
    return [{"license": {"id": expression}}]


def _walk(packages: Mapping[str, Mapping], start: list[str]) -> set[str]:
    seen: set[str] = set()
    todo = list(start)
    while todo:
        name = gates.normalize(todo.pop())
        if name in seen:
            continue
        seen.add(name)
        todo += [d["name"] for d in packages[name].get("dependencies", [])]
    return seen


def _files(package: Mapping) -> list[dict]:
    files = list(package.get("wheels", []))
    if "sdist" in package:
        files.insert(0, package["sdist"])
    return [
        {
            "type": "distribution",
            "url": item["url"],
            "hashes": [
                {
                    "alg": "SHA-256",
                    "content": item["hash"].removeprefix("sha256:"),
                }
            ],
        }
        for item in files
    ]


def build(
    repo: Path,
    commit: str,
    tree: str,
    epoch: int,
    artifacts: Mapping[str, str],
) -> dict:
    """The bill of materials; ``artifacts`` maps file name to SHA-256."""
    project = tomllib.loads((repo / "pyproject.toml").read_text("utf-8"))
    table = project["project"]
    lock = tomllib.loads((repo / "uv.lock").read_text("utf-8"))
    packages = {gates.normalize(p["name"]): p for p in lock["package"]}
    root = packages[gates.normalize(table["name"])]
    review = json.loads((repo / gates.LICENSES).read_text("utf-8"))
    licenses = review["packages"]
    base = _walk(packages, [d["name"] for d in root.get("dependencies", [])])
    extras: dict[str, set[str]] = {}
    for extra, items in sorted(root.get("optional-dependencies", {}).items()):
        extras[extra] = _walk(packages, [d["name"] for d in items]) - base

    root_ref = _purl(table["name"], table["version"])
    components = []
    dependencies = [
        {
            "ref": root_ref,
            "dependsOn": sorted(
                _purl(name, packages[name]["version"])
                for name in gates.direct_dependencies(project)
            ),
        }
    ]
    for name in sorted(base.union(*extras.values())):
        package = packages[name]
        ref = _purl(name, package["version"])
        properties = [{"name": ROLE, "value": "locked-dependency"}]
        properties += [
            {"name": "processkit:extra", "value": extra}
            for extra, members in extras.items()
            if name in members
        ]
        components.append(
            {
                "type": "library",
                "bom-ref": ref,
                "name": package["name"],
                "version": package["version"],
                "scope": "required" if name in base else "optional",
                "purl": ref,
                "licenses": _license(licenses.get(name, {}).get("license")),
                "externalReferences": _files(package),
                "properties": properties,
            }
        )
        dependencies.append(
            {
                "ref": ref,
                "dependsOn": sorted(
                    {
                        _purl(d["name"], packages[d["name"]]["version"])
                        for d in package.get("dependencies", [])
                    }
                ),
            }
        )
    for item in PREREQUISITES:
        components.append(
            {
                "type": item["type"],
                "bom-ref": f"external:{item['name'].lower()}",
                "name": item["name"],
                "description": item["use"],
                "properties": [
                    {"name": ROLE, "value": "external-runtime-prerequisite"},
                    {
                        "name": "processkit:versionRequirement",
                        "value": item["requirement"],
                    },
                ],
            }
        )
    stamp = datetime.fromtimestamp(epoch, UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    properties = [
        {"name": "processkit:sourceCommit", "value": commit},
        {"name": "processkit:sourceTree", "value": tree},
        {
            "name": "processkit:scope",
            "value": "locked runtime closure of uv.lock for every "
            "supported platform, base installation and extras; not one "
            "installed environment",
        },
    ]
    properties += [
        {"name": f"processkit:artifact:{name}", "value": f"sha256:{digest}"}
        for name, digest in sorted(artifacts.items())
    ]
    return {
        "bomFormat": "CycloneDX",
        "specVersion": "1.6",
        "serialNumber": "urn:uuid:"
        + str(uuid.uuid5(uuid.NAMESPACE_URL, f"{root_ref}#{commit}")),
        "version": 1,
        "metadata": {
            "timestamp": stamp,
            "tools": {
                "components": [
                    {
                        "type": "application",
                        "name": "processkit tools/release/sbom.py",
                        "version": commit,
                    }
                ]
            },
            "component": {
                "type": "application",
                "bom-ref": root_ref,
                "name": table["name"],
                "version": table["version"],
                "purl": root_ref,
                "licenses": _license(table.get("license")),
            },
            "properties": properties,
        },
        "components": components,
        "dependencies": dependencies,
    }


def serialize(document: Mapping) -> bytes:
    text = json.dumps(document, ensure_ascii=False, indent=2, sort_keys=True)
    return (text + "\n").encode("utf-8")


VALIDATOR = """\
import sys
from cyclonedx.schema import SchemaVersion
from cyclonedx.validation.json import JsonStrictValidator
text = open(sys.argv[1], encoding="utf-8").read()
error = JsonStrictValidator(SchemaVersion.V1_6).validate_str(text)
if error is not None:
    print(repr(error))
    sys.exit(1)
"""
