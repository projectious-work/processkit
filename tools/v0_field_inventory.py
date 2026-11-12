"""Inventory of the v0 fields of the supported releases (PK-MIG-026;
PK1-P7 baseline N-21). Run once from the repository root::

    uv run python tools/v0_field_inventory.py

It reads the three v0 schemas and the skill ``FORMAT.md`` at every tag
of the supported range with ``git show`` (read-only) and writes
``tests/fixtures/v0-schemas/field-inventory.json``. A unit test checks
every field of the inventory against the mapping table. Nothing of the
product imports this module.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parents[1]
OUTPUT = "tests/fixtures/v0-schemas/field-inventory.json"
FIRST, LAST = (0, 8, 0), (0, 28, 8)
SCHEMAS = {
    "DecisionRecord": "src/context/schemas/decisionrecord.yaml",
    "Process": "src/context/schemas/process.yaml",
    "Artifact": "src/context/schemas/artifact.yaml",
}
FORMAT = "src/context/skills/FORMAT.md"
# The process schema left the product with v0.25.0 (process
# definitions became Artifacts).
OPTIONAL_AFTER = {"Process": (0, 24, 0)}


def _git(*args: str) -> str | None:
    done = subprocess.run(  # noqa: S603
        ["git", "-C", str(REPO), *args],
        capture_output=True,
        text=True,
        check=False,
    )
    return done.stdout if done.returncode == 0 else None


def _version(tag: str) -> tuple[int, ...] | None:
    match = re.fullmatch(r"v(\d+)\.(\d+)\.(\d+)", tag)
    return tuple(int(part) for part in match.groups()) if match else None


def tags() -> list[str]:
    listed = (_git("tag", "-l", "v0.*") or "").split()
    known = [(v, tag) for tag in listed if (v := _version(tag)) is not None]
    return [tag for v, tag in sorted(known) if FIRST <= v <= LAST]


def _skill_fields(text: str) -> set[str]:
    """Members of the first front-matter example of ``FORMAT.md``."""
    match = re.search(r"```yaml\n---\n(name:.*?)\n---\n```", text, re.S)
    if match is None:
        raise SystemExit("FORMAT.md has no front-matter example")
    front = yaml.safe_load(match.group(1))
    fields = {f"/{name}" for name in front}
    fields.discard("/metadata")
    for name in front.get("metadata", {}):
        if name != "processkit":
            fields.add(f"/metadata/{name}")
    block = front.get("metadata", {}).get("processkit", {})
    fields |= {f"/metadata/processkit/{name}" for name in block}
    return fields


def build() -> dict:
    out: dict = {"range": "v0.8.0 to v0.28.8", "sources": {}}
    names = tags()
    for kind, path in (*SCHEMAS.items(), ("Skill", FORMAT)):
        fields: set[str] = set()
        blobs: dict[str, str] = {}
        for tag in names:
            blob = (_git("rev-parse", f"{tag}:{path}") or "").strip()
            if not blob:
                limit = OPTIONAL_AFTER.get(kind)
                if limit is None or _version(tag) <= limit:
                    raise SystemExit(f"{tag} has no {path}")
                continue
            blobs[tag] = blob
            text = _git("show", f"{tag}:{path}") or ""
            if kind == "Skill":
                fields |= _skill_fields(text)
                continue
            schema = yaml.safe_load(text)["spec"]["spec_schema"]
            fields |= {f"/spec/{name}" for name in schema["properties"]}
        out["sources"][kind] = {
            "path": path,
            "fields": sorted(fields),
            "blobs": blobs,
        }
    out["tags"] = names
    return out


def main() -> int:
    target = REPO / OUTPUT
    target.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(build(), ensure_ascii=False, indent=2, sort_keys=True)
    target.write_text(text + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
