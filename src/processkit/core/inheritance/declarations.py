"""Upstream declarations, winners, and restricted marks of a project
configuration (PK-INH-001, PK-INH-032, PK-INH-049, PK-INH-061)."""

from __future__ import annotations

from dataclasses import dataclass

from processkit.core.config.project import ProjectConfig
from processkit.core.ontology.references import ROOT

Identity = tuple[str, str, str]


@dataclass(frozen=True)
class UpstreamDecl:
    """One ``[[upstream]]`` table."""

    name: str
    source: str
    ref: str


@dataclass(frozen=True)
class WinnerDecl:
    """One ``[[winner]]`` table; ``item`` is the typed name as written."""

    item: str
    identity: Identity
    upstream: str


def identity_of(typed: str) -> Identity:
    """``<kind>/<name>`` or ``<kind>/<namespace>/<name>`` as identity."""
    parts = typed.split("/")
    if len(parts) == 2:
        return (parts[0], ROOT, parts[1])
    return (parts[0], parts[1], parts[2])


def typed_name(identity: Identity) -> str:
    """The shortest typed name of an identity."""
    kind, namespace, name = identity
    if namespace == ROOT:
        return f"{kind}/{name}"
    return f"{kind}/{namespace}/{name}"


def upstreams(project: ProjectConfig) -> tuple[UpstreamDecl, ...]:
    """Declarations sorted by name; table order has no effect."""
    found = [
        UpstreamDecl(entry["name"], entry["source"], entry["ref"])
        for entry in project.upstreams
    ]
    return tuple(sorted(found, key=lambda decl: decl.name))


def winners(project: ProjectConfig) -> tuple[WinnerDecl, ...]:
    found = [
        WinnerDecl(entry["item"], identity_of(entry["item"]), entry["upstream"])
        for entry in project.values.get("winner", ())
    ]
    return tuple(sorted(found, key=lambda w: (w.item, w.upstream)))


def restricted(project: ProjectConfig) -> tuple[str, ...]:
    """Typed names of ``[downstream] restricted``, sorted."""
    return tuple(sorted(set(project.values.get("downstream.restricted", ()))))
