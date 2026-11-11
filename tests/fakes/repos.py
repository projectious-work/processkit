"""In-memory repositories and item documents shared by the unit tests."""

from __future__ import annotations

import copy
import json
from typing import Any

from fakes import MemoryFS
from fakes.context import TOML, services

ROOT = "/repo"
API = "processkit.projectious.work/v1"


def dumps(value: Any) -> str:
    return (
        json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    )


def template(name: str) -> Any:
    data = services().template(name)
    return json.loads(data) if name.endswith(".json") else data.decode()


def _named(doc: dict, name: str, namespace: str | None, labels) -> dict:
    doc = copy.deepcopy(doc)
    doc["metadata"]["name"] = name
    if namespace:
        doc["metadata"]["namespace"] = namespace
    if labels is not None:
        if labels:
            doc["metadata"]["labels"] = labels
        else:
            doc["metadata"].pop("labels", None)
    return doc


def standard(name="git-branching", namespace=None, labels=None, **spec) -> dict:
    doc = _named(template("standard.template.json"), name, namespace, labels)
    doc["spec"].update(spec)
    return doc


def mcp_server(
    name="issue-tracker", namespace=None, labels=None, **spec
) -> dict:
    doc = _named(template("mcp-server.template.json"), name, namespace, labels)
    doc["spec"].update(spec)
    return doc


def process(
    name="example-process", namespace=None, labels=None, **spec
) -> dict:
    doc = _named(
        template("process-specification.template.json"), name, namespace, labels
    )
    doc["spec"].update(spec)
    return doc


def worked_example() -> dict:
    return template("process-specification.example.json")


def skill(name="triage-ticket", namespace=None, labels=None, **spec) -> dict:
    doc = _named(template("skill.template.json"), name, namespace, labels)
    doc["spec"].update(spec)
    return doc


def container(name: str, parent: str | None = None, **spec) -> dict:
    body = {"title": name.title(), "owner": "Owner", "lifecycle": "active"}
    if parent:
        body["parent"] = f"Container/{parent}"
    body.update(spec)
    return {
        "apiVersion": API,
        "kind": "Container",
        "metadata": {"name": name},
        "spec": body,
    }


def role(name: str) -> dict:
    return {
        "apiVersion": API,
        "kind": "Role",
        "metadata": {"name": name},
        "spec": {"responsibilities": [f"Acts as {name}."]},
    }


def binding(name: str, relation: str, subject, target: str, **spec) -> dict:
    body = {"relation": relation, "subject": subject, "target": target}
    body.update(spec)
    return {
        "apiVersion": API,
        "kind": "Binding",
        "metadata": {"name": name},
        "spec": body,
    }


def decision(
    name="trunk-based", status="accepted", body="Notes.\n", **spec
) -> str:
    front = {
        "apiVersion": API,
        "kind": "DecisionRecord",
        "metadata": {"name": name, "labels": {"area": "delivery"}},
        "spec": {
            "title": "Trunk based",
            "status": status,
            "date": "2026-11-08",
            "deciders": ["Engineering leads"],
            "summary": "We work trunk based.",
            "triggers": ["Choosing a branching model"],
            "context": "Long-lived branches hurt.",
            "decision": "Use short-lived branches.",
            "consequences": "Small pull requests.",
        },
    }
    front["spec"].update(spec)
    return "---json\n" + dumps(front) + "---\n" + body


PATHS = {
    "Standard": "context/standards/{}.json",
    "ProcessSpecification": "context/processes/{}.json",
    "MCPServer": "context/mcp-servers/{}.json",
    "Skill": "context/skills/{}/skill.json",
    "Container": "context/ontology/containers/{}.json",
    "Role": "context/ontology/roles/{}.json",
    "Binding": "context/ontology/bindings/{}.json",
    "OntologyExtension": "context/ontology/extensions/{}.json",
    "DecisionRecord": "context/decisions/{}.md",
}


def path_of(doc: dict) -> str:
    return PATHS[doc["kind"]].format(doc["metadata"]["name"])


def repo(
    *docs: dict, toml: str = TOML, files: dict[str, Any] | None = None
) -> MemoryFS:
    """A repository at ``/repo`` holding the given item documents."""
    fs = MemoryFS(ROOT)
    fs.put(f"{ROOT}/processkit.toml", toml)
    fs.mkdir(f"{ROOT}/context")
    for doc in docs:
        add(fs, doc)
    for path, content in (files or {}).items():
        put(fs, path, content)
    return fs


def put(fs: MemoryFS, path: str, content: Any) -> None:
    if isinstance(content, dict | list):
        content = dumps(content)
    fs.put(f"{ROOT}/{path}", content)


def add(fs: MemoryFS, doc: dict) -> str:
    path = path_of(doc)
    put(fs, path, doc)
    if doc["kind"] == "Skill":
        body = template("skill.template.md").replace(
            "name: example-skill", f"name: {doc['metadata']['name']}"
        )
        md = path.replace("skill.json", "SKILL.md")
        if f"{ROOT}/{md}" not in fs.files:
            put(fs, md, body)
    return path
