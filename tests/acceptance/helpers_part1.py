"""Helpers for the part-1 acceptance tests.

Part 1 covers ontology@v1, repository-storage@v1, and the CLI-observable
part of security@v1. Everything here is derived from the frozen
specifications under ``spec/``; nothing imports ``processkit``.
"""

from __future__ import annotations

import copy
import hashlib
import json
import re
from pathlib import Path
from typing import Any, Iterable

import yaml
from jsonschema import Draft202012Validator
from referencing import Registry, Resource

SPEC = Path(__file__).resolve().parents[2] / "docs" / "specs"
API = "processkit.projectious.work/v1"
RESULT_API = "cli.processkit.projectious.work/v1"

EXIT_OK = 0
EXIT_VALIDATION = 1
EXIT_USAGE = 2
EXIT_ENVIRONMENT = 3
EXIT_REFUSED = 4

# Declared location per kind, relative to the content directory
# (repository-storage@v1 interfaces.yaml kind_locations).
LOCATIONS = {
    "Standard": "standards/{name}.json",
    "ProcessSpecification": "processes/{name}.json",
    "Skill": "skills/{name}/skill.json",
    "MCPServer": "mcp-servers/{name}.json",
    "DecisionRecord": "decisions/{name}.md",
    "Container": "ontology/containers/{name}.json",
    "Role": "ontology/roles/{name}.json",
    "Binding": "ontology/bindings/{name}.json",
    "OntologyExtension": "ontology/extensions/{name}.json",
}


# --------------------------------------------------------------------------
# Specification access
# --------------------------------------------------------------------------

def spec_text(slug: str, relative: str) -> str:
    return (SPEC / slug / "v1" / relative).read_text(encoding="utf-8")


def interfaces(slug: str) -> dict:
    """The parsed interface catalog of one specification."""
    return yaml.safe_load(spec_text(slug, "interfaces.yaml"))


def example(name: str) -> str:
    """A published content-kinds@v1 template or example, as text."""
    return spec_text("content-kinds", f"examples/{name}")


def load_schema(slug: str, name: str) -> dict:
    return json.loads(spec_text(slug, f"schemas/{name}"))


def _registry() -> Registry:
    registry = Registry()
    for path in sorted(SPEC.glob("*/v1/schemas/*.json")):
        schema = json.loads(path.read_text(encoding="utf-8"))
        if "$id" in schema:
            registry = registry.with_resource(
                schema["$id"], Resource.from_contents(schema)
            )
    return registry


_REGISTRY = _registry()


def schema_errors(
    instance: Any, slug: str, name: str, fragment: str = ""
) -> list[str]:
    """Violations of ``instance`` against a published schema.

    ``fragment`` selects a sub-schema by JSON pointer, for example
    ``/$defs/listStatus``.
    """
    schema = load_schema(slug, name)
    target = {"$ref": schema["$id"] + ("#" + fragment if fragment else "")}
    validator = Draft202012Validator(target, registry=_REGISTRY)
    return [
        f"{'/'.join(str(p) for p in e.absolute_path)}: {e.message}"
        for e in validator.iter_errors(instance)
    ]


def assert_schema(
    instance: Any, slug: str, name: str, fragment: str = ""
) -> None:
    errors = schema_errors(instance, slug, name, fragment)
    assert not errors, f"{slug}/{name}{fragment}: {errors[:5]}"


# --------------------------------------------------------------------------
# Serialization and files
# --------------------------------------------------------------------------

def dump(value: Any) -> str:
    """Deterministic serialization (repository-storage@v1
    serialization_written_by_processkit, reference_equivalence)."""
    return (
        json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True)
        + "\n"
    )


def sha256(data: bytes) -> str:
    return "sha256:" + hashlib.sha256(data).hexdigest()


def file_digest(path: Path) -> str:
    return sha256(path.read_bytes())


def write_text(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(text.encode("utf-8"))
    return path


def write_json(path: Path, value: Any) -> Path:
    return write_text(path, dump(value))


def item_path(repo: Path, item: dict, content: str = "context") -> Path:
    kind = item["kind"]
    name = item["metadata"]["name"]
    return repo / content / LOCATIONS[kind].format(name=name)


def write_item(repo: Path, item: dict, content: str = "context") -> Path:
    """Write a JSON item at its declared location."""
    return write_json(item_path(repo, item, content), item)


def rel(repo: Path, path: Path) -> str:
    return path.relative_to(repo).as_posix()


def snapshot(root: Path, skip: Iterable[str] = (".git",)) -> dict:
    """Every file below ``root`` with its bytes (links as their target),
    except the directories named in ``skip`` at the top level."""
    result: dict[str, Any] = {}
    skipped = set(skip)
    for path in sorted(root.rglob("*")):
        relative = path.relative_to(root)
        if relative.parts[0] in skipped:
            continue
        if path.is_symlink():
            result[relative.as_posix()] = ("link", str(path.readlink()))
        elif path.is_file():
            result[relative.as_posix()] = path.read_bytes()
    return result


def repo_files(repo: Path) -> dict:
    """Repository files, without Git data and the local cache."""
    return snapshot(repo, skip=(".git", ".processkit"))


def temp_files(root: Path) -> list[str]:
    """Leftover temporary files (PK-STORE-058)."""
    return [
        p.as_posix() for p in root.rglob(".*.processkit-tmp-*")
        if ".git" not in p.relative_to(root).parts[:1]
    ]


# --------------------------------------------------------------------------
# Git state
# --------------------------------------------------------------------------

def git_state(git, repo: Path) -> dict:
    """Git state that no processkit command may change (PK-STORE-040)."""
    head = git("rev-parse", "--verify", "-q", "HEAD", cwd=repo).strip()
    return {
        "head": head,
        "branch": git("symbolic-ref", "-q", "HEAD", cwd=repo).strip(),
        "refs": git("for-each-ref", cwd=repo),
        "index": git("ls-files", "--stage", cwd=repo),
        "config": (repo / ".git" / "config").read_bytes(),
        "stash": git("stash", "list", cwd=repo),
    }


def porcelain(git, repo: Path) -> list[str]:
    """Changed paths of ``git status --porcelain``."""
    out = git(
        "status", "--porcelain=v1", "--untracked-files=all", cwd=repo
    )
    return sorted(line[3:] for line in out.splitlines() if line)


# --------------------------------------------------------------------------
# CLI results
# --------------------------------------------------------------------------

def envelope(result) -> dict:
    """The one result envelope of a ``-o json`` run."""
    try:
        doc = result.json()
    except ValueError as exc:  # pragma: no cover - failure path
        raise AssertionError(
            f"stdout is not one JSON document for {result.args}: "
            f"{result.stdout[:400]!r}; stderr: {result.stderr[:400]!r}"
        ) from exc
    assert isinstance(doc, dict), doc
    assert doc.get("apiVersion") == RESULT_API, doc
    assert doc.get("kind") == "Result", doc
    return doc


def valid_envelope(result) -> dict:
    """The envelope, checked against cli@v1 result-envelope.schema.json."""
    doc = envelope(result)
    assert_schema(doc, "cli", "result-envelope.schema.json")
    return doc


def diagnostics(result, code: str | None = None) -> list[dict]:
    found = envelope(result)["diagnostics"]
    if code is None:
        return found
    return [d for d in found if d["code"] == code]


def codes(result) -> list[str]:
    return [d["code"] for d in diagnostics(result)]


def error_codes(result) -> list[str]:
    return [
        d["code"] for d in diagnostics(result) if d["severity"] == "error"
    ]


def describe_run(result) -> str:
    return (
        f"args={result.args} rc={result.returncode}\n"
        f"stdout={result.stdout[:1500]}\nstderr={result.stderr[:1500]}"
    )


def assert_ok(result) -> dict:
    """Exit code 0 and outcome succeeded; returns the envelope."""
    assert result.returncode == EXIT_OK, describe_run(result)
    doc = envelope(result)
    assert doc["outcome"] == "succeeded", describe_run(result)
    assert not [
        d for d in doc["diagnostics"] if d["severity"] == "error"
    ], describe_run(result)
    return doc


def assert_diag(
    result,
    code: str,
    *,
    exit_code: int | None = EXIT_VALIDATION,
    file: str | None = None,
    pointer: str | None = None,
    severity: str = "error",
    category: str | None = None,
) -> dict:
    """One diagnostic with ``code`` (and file, pointer) is reported.

    Returns the first matching diagnostic.
    """
    if exit_code is not None:
        assert result.returncode == exit_code, describe_run(result)
    found = diagnostics(result, code)
    assert found, f"no {code}: {describe_run(result)}"
    if file is not None:
        found = [d for d in found if d.get("file") == file]
        assert found, f"no {code} for file {file}: {describe_run(result)}"
    if pointer is not None:
        found = [d for d in found if d.get("pointer") == pointer]
        assert found, (
            f"no {code} at pointer {pointer}: {describe_run(result)}"
        )
    found = [d for d in found if d["severity"] == severity]
    assert found, f"no {code} with severity {severity}"
    if category is not None:
        assert found[0]["category"] == category, found[0]
    assert_schema(found[0], "cli", "diagnostic.schema.json")
    return found[0]


def assert_no_diag(result, code: str, file: str | None = None) -> None:
    found = diagnostics(result, code)
    if file is not None:
        found = [d for d in found if d.get("file") == file]
    assert not found, f"unexpected {code}: {found}"


def files_named(result) -> set[str]:
    """Every file any diagnostic of the result names."""
    return {d["file"] for d in diagnostics(result) if "file" in d}


def list_entries(result) -> list[dict]:
    """Entries of a ``get TYPE -o json`` result."""
    doc = assert_ok(result)
    assert doc["command"] == "get", doc["command"]
    return doc["data"]["items"]


def list_names(result) -> list[str]:
    return [e["ref"]["name"] for e in list_entries(result)]


def served_names(result) -> list[str]:
    """Names in a list result, whatever the exit code."""
    data = envelope(result)["data"]
    if not data:
        return []
    return [e["ref"]["name"] for e in data.get("items", [])]


# --------------------------------------------------------------------------
# Repositories
# --------------------------------------------------------------------------

def init_repo(cli, repo: Path, kind: str = "--governing") -> dict:
    """``processkit init`` with confirmation; returns the envelope."""
    result = cli("init", kind, "--yes", "-o", "json", cwd=repo)
    return assert_ok(result)


def governing(cli, git, repo: Path) -> Path:
    """An initialized governing repository, committed."""
    init_repo(cli, repo)
    git.commit_all(repo, "init processkit")
    return repo


def set_content_directory(repo: Path, value: str) -> None:
    """Change ``[content] directory`` in processkit.toml (as TOML text)."""
    path = repo / "processkit.toml"
    text = path.read_text(encoding="utf-8")
    new, count = re.subn(
        r'(?m)^(\s*directory\s*=\s*)"context"\s*$',
        lambda m: m.group(1) + json.dumps(value),
        text,
    )
    assert count == 1, f"no [content] directory = \"context\" in: {text}"
    path.write_text(new, encoding="utf-8")


def append_toml(repo: Path, text: str) -> None:
    path = repo / "processkit.toml"
    current = path.read_text(encoding="utf-8")
    if not current.endswith("\n"):
        current += "\n"
    path.write_text(current + text, encoding="utf-8")


DOCUMENT_SOURCE = (
    "\n[[document-sources]]\n"
    'pattern = "context/documents/*.md"\n'
    'namespace = "root"\n'
    'labels = { area = "handbook" }\n'
    'summary = "Handbook page."\n'
    'triggers = ["Reading the handbook"]\n'
)


def operator_config(home: Path, body: str, name: str = "operator.toml"):
    """An operator configuration file outside the repository."""
    path = home / name
    path.write_text("schema-version = 1\n" + body, encoding="utf-8")
    return path


# --------------------------------------------------------------------------
# Items
# --------------------------------------------------------------------------

def standard(
    name: str,
    *,
    namespace: str | None = None,
    labels: dict | None = None,
    annotations: dict | None = None,
    **spec: Any,
) -> dict:
    """A valid Standard built from the published template."""
    item = json.loads(example("standard.template.json"))
    item["metadata"] = {"name": name}
    item["metadata"]["labels"] = (
        {"area": "delivery"} if labels is None else labels
    )
    if not item["metadata"]["labels"]:
        del item["metadata"]["labels"]
    if namespace is not None:
        item["metadata"]["namespace"] = namespace
    if annotations is not None:
        item["metadata"]["annotations"] = annotations
    item["spec"]["title"] = f"Standard {name}"
    item["spec"].update(spec)
    return item


def container(
    name: str,
    *,
    parent: str | None = None,
    discriminator: str | None = None,
    lifecycle: str = "active",
    **spec: Any,
) -> dict:
    item = {
        "apiVersion": API,
        "kind": "Container",
        "metadata": {"name": name, "labels": {"area": "org"}},
        "spec": {
            "title": name.capitalize(),
            "owner": "Synthetic owner",
            "lifecycle": lifecycle,
        },
    }
    if parent is not None:
        item["spec"]["parent"] = f"Container/{parent}"
    if discriminator is not None:
        item["spec"]["discriminator"] = discriminator
    item["spec"].update(spec)
    return item


def binding(
    name: str,
    relation: str,
    subject: Any,
    target: str,
    *,
    scope: str | None = None,
) -> dict:
    item = {
        "apiVersion": API,
        "kind": "Binding",
        "metadata": {"name": name, "labels": {"area": "relations"}},
        "spec": {"relation": relation, "subject": subject,
                 "target": target},
    }
    if scope is not None:
        item["spec"]["scope"] = scope
    return item


def process_spec(name: str, **spec: Any) -> dict:
    item = json.loads(example("process-specification.template.json"))
    item["metadata"]["name"] = name
    item["metadata"]["labels"] = {"area": "delivery"}
    item["spec"].update(spec)
    return item


def mcp_server(name: str, **spec: Any) -> dict:
    item = json.loads(example("mcp-server.template.json"))
    item["metadata"]["name"] = name
    item["metadata"]["labels"] = {"area": "tools"}
    item["spec"].update(spec)
    return item


def skill(name: str, **spec: Any) -> dict:
    item = json.loads(example("skill.template.json"))
    item["metadata"]["name"] = name
    item["metadata"]["labels"] = {"area": "delivery"}
    item["spec"].update(spec)
    return item


def write_skill(repo: Path, item: dict, body: str | None = None) -> Path:
    """Write skill.json and SKILL.md; returns the skill directory."""
    path = write_item(repo, item)
    if body is None:
        body = example("skill.template.md").replace(
            "name: example-skill", f"name: {item['metadata']['name']}"
        )
    write_text(path.parent / "SKILL.md", body)
    return path.parent


def decision_front_matter(name: str) -> dict:
    """The front matter object of a valid DecisionRecord."""
    return {
        "apiVersion": API,
        "kind": "DecisionRecord",
        "metadata": {"name": name, "labels": {"area": "delivery"}},
        "spec": {
            "title": "Example decision",
            "status": "proposed",
            "date": "2026-01-01",
            "deciders": ["Synthetic decider"],
            "summary": "A synthetic decision for tests.",
            "triggers": ["Testing decision records"],
            "context": "Synthetic context.",
            "decision": "Synthetic decision.",
            "consequences": "Synthetic consequences.",
            "alternatives": [],
        },
    }


def decision_yaml(name: str) -> str:
    """A valid DecisionRecord file with YAML front matter (the published
    template with its name substituted)."""
    text = example("decision-record.template.md")
    assert "name: example-decision" in text
    return text.replace("name: example-decision", f"name: {name}")


def decision_path(repo: Path, name: str) -> Path:
    return repo / "context" / "decisions" / f"{name}.md"


def extension(name: str = "incident-management") -> dict:
    """The OntologyExtension example of ontology@v1 interfaces.yaml
    (extensions.example)."""
    item = json.loads(interfaces("ontology")["extensions"]["example"])
    item["metadata"]["name"] = name
    return item


def runbook_kind(**overrides: Any) -> dict:
    """A content kind an extension adds (ontology@v1 journey J8.8)."""
    kind = {
        "kind": "Runbook",
        "plural": "runbooks",
        "shortName": "rb",
        "concept": "Specification",
        "schema": {
            "type": "object",
            "additionalProperties": False,
            "required": ["title", "summary", "triggers"],
            "properties": {
                "title": {"type": "string"},
                "summary": {"type": "string"},
                "triggers": {"type": "array",
                             "items": {"type": "string"}},
            },
        },
    }
    kind.update(overrides)
    return {k: v for k, v in kind.items() if v is not None}


def clone(value: Any) -> Any:
    return copy.deepcopy(value)


def selector_offset(diagnostic: dict) -> Any:
    """The ``offset`` member of an ontology.invalid-selector diagnostic.

    ontology@v1 PK-MODEL-069 names the member ``offset`` "of the cli@v1
    diagnostic object", whose schema is closed and has no such member;
    both placements are accepted here (reported as a contract defect).
    """
    if "offset" in diagnostic:
        return diagnostic["offset"]
    return diagnostic.get("evidence", {}).get("offset")


# --------------------------------------------------------------------------
# The repository of repository-storage@v1 journey 1
# --------------------------------------------------------------------------

J1_FILES = {
    ".gitignore",
    "processkit.toml",
    "context/standards/example-rule.json",
    "context/skills/example-skill/skill.json",
    "context/skills/example-skill/SKILL.md",
    "context/mcp-servers/example-server.json",
    "context/decisions/example-decision.md",
    "context/documents/guide.md",
}

GUIDE = "# Guide\n\nSynthetic handbook page.\n"


def journey1(cli, git, repo: Path, commit: bool = True) -> Path:
    """Steps 1 to 3 of repository-storage@v1 journey 1."""
    init_repo(cli, repo)
    append_toml(repo, DOCUMENT_SOURCE)
    git.commit_all(repo, "init processkit")
    for kind, name in [
        ("Standard", "example-rule"),
        ("Skill", "example-skill"),
        ("MCPServer", "example-server"),
    ]:
        assert_ok(cli("create", kind, name, "-o", "json", cwd=repo))
    write_text(decision_path(repo, "example-decision"),
               decision_yaml("example-decision"))
    write_text(repo / "context" / "documents" / "guide.md", GUIDE)
    if commit:
        git.commit_all(repo, "add content")
    return repo


def messy(value: Any) -> str:
    """JSON that is not in deterministic serialization: unsorted keys,
    four-space indentation, no trailing newline."""
    def reverse(node: Any) -> Any:
        if isinstance(node, dict):
            return {k: reverse(node[k]) for k in sorted(node, reverse=True)}
        if isinstance(node, list):
            return [reverse(n) for n in node]
        return node

    text = json.dumps(reverse(value), ensure_ascii=False, indent=4)
    assert text + "\n" != dump(value)
    return text
