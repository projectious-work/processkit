"""The common fixture of access-control@v1 ``journeys.md`` as an
in-memory repository, and helpers for Roles and grants."""

from __future__ import annotations

from typing import Any

from fakes import MemoryFS, repos
from fakes.context import make_context
from processkit.core.operations.repository import open_snapshot
from processkit.core.ports import Principal
from processkit.core.repository.itemset import Snapshot

FUTURE = "2099-12-31T23:59:59Z"
KINDS = ["Standard", "ProcessSpecification", "Skill"]
ALICE = Principal("alice", ("engineering@example.com",), "oidc")
CI_BOT = Principal("ci-bot", ("ops",), "x509")
ANONYMOUS = Principal(
    "system:anonymous", ("system:unauthenticated",), "anonymous"
)
NOW = 1794355200.0  # 2026-11-11T00:00:00Z


def access_role(name: str, *rules: dict[str, Any], **spec: Any) -> dict:
    doc = repos.role(name)
    if rules:
        doc["spec"]["access"] = list(rules)
    doc["spec"].update(spec)
    return doc


def rule(
    kinds: list[str] | None = None,
    verbs: list[str] | None = None,
    **more: Any,
) -> dict[str, Any]:
    return {
        "kinds": kinds or ["Standard"],
        "verbs": verbs or ["get", "list"],
        **more,
    }


def grant(
    name: str,
    subject: tuple[str, str],
    role: str,
    scope: str,
    **spec: Any,
) -> dict:
    """A ``grants-role`` Binding; ``subject`` is (User|Group, name)."""
    return repos.binding(
        name,
        "grants-role",
        {"principal": subject[0], "name": subject[1]},
        f"Role/{role}",
        scope=f"Container/{scope}",
        **spec,
    )


def standard(name: str, namespace: str, sensitivity: str | None, **spec):
    labels = {"sensitivity": sensitivity} if sensitivity else {}
    return repos.standard(
        name,
        namespace,
        labels,
        title=f"Title of {name}",
        summary=f"Summary of {name}.",
        **spec,
    )


def common_docs() -> list[dict]:
    """Containers, Standards, Roles, and Bindings of the common
    fixture."""
    return [
        repos.container("company"),
        repos.container("engineering", "company"),
        repos.container("finance", "company"),
        standard(
            "eng-std",
            "engineering",
            "internal",
            references=[{"ref": "Standard/finance/fin-std", "title": "Fin"}],
        ),
        standard("eng-secret", "engineering", "confidential"),
        standard("fin-std", "finance", None),
        access_role(
            "standards-reader",
            rule(KINDS, selector="sensitivity notin (confidential)"),
        ),
        grant(
            "engineering-reads-standards",
            ("Group", "engineering@example.com"),
            "standards-reader",
            "engineering",
            validity={"until": FUTURE},
        ),
        access_role("ops-reader", rule(KINDS)),
        grant("ops-reads-all", ("Group", "ops"), "ops-reader", "company"),
    ]


def common(*more: dict, replace: dict[str, dict] | None = None) -> MemoryFS:
    """The common fixture with more documents; ``replace`` swaps a
    document by its ``metadata.name``."""
    docs = [
        (replace or {}).get(doc["metadata"]["name"], doc)
        for doc in common_docs()
    ]
    return repos.repo(*docs, *more)


def snapshot(fs: MemoryFS) -> Snapshot:
    opened = open_snapshot(make_context(fs))
    assert opened.snapshot is not None, opened.diagnostics
    return opened.snapshot
