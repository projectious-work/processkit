"""What every operation runs with: ports, release data, configuration."""

from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from typing import Any

from processkit.core.config.effective import Invocation, Settings, settings
from processkit.core.config.keys import KeyCatalog
from processkit.core.config.project import ProjectConfig
from processkit.core.kernel.diagnostics import Diagnostic, DiagnosticCatalog
from processkit.core.kernel.redaction import Redactor
from processkit.core.kernel.schemas import SchemaStore, load_store
from processkit.core.ontology.kinds import KindTable
from processkit.core.ontology.registry import Registry
from processkit.core.ports import (
    AccessPolicy,
    Clock,
    Confirmer,
    FileSystem,
    GitReader,
    Identity,
    Interrupt,
    ReleaseData,
    Upstreams,
)


@dataclass(frozen=True)
class Services:
    """Release-owned data, loaded once through the ``ReleaseData`` port."""

    release: Mapping[str, Any]
    catalog: DiagnosticCatalog
    keys: KeyCatalog
    kinds: KindTable
    kinds_data: Mapping[str, Any]
    registry: Registry
    schemas: SchemaStore
    data: ReleaseData

    def with_redactor(self, redactor: Redactor) -> Services:
        return replace(self, catalog=self.catalog.with_redactor(redactor))

    def template(self, name: str) -> bytes:
        return self.data.read(f"templates/{name}")


def load_services(data: ReleaseData) -> Services:
    """Read the catalogs, the registry, and the schemas of the release."""

    def read(name: str) -> Any:
        return json.loads(data.read(name))

    kinds_data = read("kinds.json")
    return Services(
        release=read("release.json"),
        catalog=DiagnosticCatalog(
            read("diagnostics.json")["codes"], Redactor()
        ),
        keys=KeyCatalog(read("config-keys.json")),
        kinds=KindTable.from_data(kinds_data),
        kinds_data=kinds_data,
        registry=Registry(read("ontology-registry.json")),
        schemas=load_store(data),
        data=data,
    )


@dataclass
class Context:
    """One invocation: ports, the selected root, and configuration."""

    services: Services
    fs: FileSystem
    git: GitReader
    clock: Clock
    identity: Identity
    upstreams: Upstreams
    access: AccessPolicy
    confirmer: Confirmer
    interrupt: Interrupt
    settings: Settings
    root: str | None = None
    project: ProjectConfig = field(default_factory=ProjectConfig)
    project_bytes: bytes | None = None
    operator_path: str | None = None
    operator_loaded: bool = False
    invocation: Invocation = field(default_factory=Invocation)
    diagnostics: list[Diagnostic] = field(default_factory=list)
    config_diagnostics: list[Diagnostic] = field(default_factory=list)

    @property
    def catalog(self) -> DiagnosticCatalog:
        return self.services.catalog

    @property
    def release(self) -> str:
        return self.services.release["release"]


def default_settings(services: Services) -> Settings:
    """Settings with no operator file and no invocation override."""
    return settings(services.keys, {}, Invocation())
