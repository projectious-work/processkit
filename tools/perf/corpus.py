"""Seeded synthetic corpus of ``performance.method`` (PK-PERF-004).

Writes 200 Standards, 100 Skills, 100 ProcessSpecifications, 50
MCPServer entries, 25 DecisionRecords, and 25 Documents into one
repository. The split over two locked upstreams arrives with PK1-P4.

    uv run python tools/perf/corpus.py DIRECTORY [--seed N]
"""

from __future__ import annotations

import copy
import hashlib
import json
import random
import sys
from importlib import resources
from pathlib import Path

COUNTS = {
    "Standard": 200,
    "Skill": 100,
    "ProcessSpecification": 100,
    "MCPServer": 50,
    "DecisionRecord": 25,
    "Document": 25,
}
PROFILES = ("service", "documentation", "cli", "library")
AREAS = ("delivery", "support", "security", "quality", "operations")
WORDS = (
    "release", "ticket", "review", "deploy", "incident", "schema", "audit",
    "backup", "branch", "merge", "triage", "report", "design", "test",
)  # fmt: skip
TOML = (
    "schema-version = 1\n"
    'profiles = ["service", "documentation", "cli", "library"]\n\n'
    '[content]\ndirectory = "context"\n\n'
    '[[document-sources]]\npattern = "docs/**/*.md"\nnamespace = "root"\n'
    'labels = { area = "docs" }\nsummary = "A synthetic guide."\n'
    'triggers = ["guide lookup"]\n'
)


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


def generate(seed: int = 1) -> dict[str, bytes]:
    """Return repository path -> content of the corpus for ``seed``."""
    rng = random.Random(seed)
    files: dict[str, str] = {"processkit.toml": TOML}
    standard = json.loads(_template("standard.template.json"))
    for index in range(COUNTS["Standard"]):
        doc = _common(standard, f"standard-{index:03d}", rng, True)
        if index < 2:
            doc["spec"]["alwaysOn"] = True
            doc["spec"]["applicability"] = {"profiles": ["*"]}
        files[f"context/standards/standard-{index:03d}.json"] = _dumps(doc)
    skill = json.loads(_template("skill.template.json"))
    body = _template("skill.template.md")
    for index in range(COUNTS["Skill"]):
        name = f"skill-{index:03d}"
        doc = _common(skill, name, rng, True)
        files[f"context/skills/{name}/skill.json"] = _dumps(doc)
        files[f"context/skills/{name}/SKILL.md"] = body.replace(
            "name: example-skill", f"name: {name}"
        )
    process = json.loads(_template("process-specification.template.json"))
    for index in range(COUNTS["ProcessSpecification"]):
        doc = _common(process, f"process-{index:03d}", rng, False)
        files[f"context/processes/process-{index:03d}.json"] = _dumps(doc)
    server = json.loads(_template("mcp-server.template.json"))
    for index in range(COUNTS["MCPServer"]):
        doc = _common(server, f"server-{index:03d}", rng, False)
        files[f"context/mcp-servers/server-{index:03d}.json"] = _dumps(doc)
    decision = _template("decision-record.template.md")
    for index in range(COUNTS["DecisionRecord"]):
        name = f"decision-{index:03d}"
        files[f"context/decisions/{name}.md"] = decision.replace(
            "name: example-decision", f"name: {name}"
        )
    for index in range(COUNTS["Document"]):
        words = " ".join(rng.sample(WORDS, 4))
        files[f"docs/guide-{index:03d}.md"] = (
            f"# Guide {index}\n\nSynthetic guide about {words}.\n\n"
            "## Details\n\nMore text.\n"
        )
    return {path: text.encode("utf-8") for path, text in files.items()}


def digest(files: dict[str, bytes]) -> str:
    """SHA-256 over the sorted (path, SHA-256) pairs of the corpus."""
    lines = [
        f"{hashlib.sha256(data).hexdigest()}  {path}\n"
        for path, data in sorted(files.items())
    ]
    return hashlib.sha256("".join(lines).encode("utf-8")).hexdigest()


def write(directory: Path, seed: int = 1) -> str:
    """Write the corpus below ``directory``; return its digest."""
    files = generate(seed)
    for path, data in files.items():
        target = directory / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    return digest(files)


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if not args:
        print(__doc__, file=sys.stderr)
        return 2
    seed = int(args[args.index("--seed") + 1]) if "--seed" in args else 1
    print(write(Path(args[0]), seed))
    return 0


if __name__ == "__main__":
    sys.exit(main())
