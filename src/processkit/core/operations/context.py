"""What every operation runs with: ports, release data, configuration."""

from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from typing import Any

from processkit.core import paths
from processkit.core.config.effective import Invocation, Settings, settings
from processkit.core.config.keys import KeyCatalog
from processkit.core.config.operator import load_operator
from processkit.core.config.project import (
    FILE_NAME,
    ProjectConfig,
    load_project,
)
from processkit.core.kernel.diagnostics import Diagnostic, DiagnosticCatalog
from processkit.core.kernel.logrecord import enabled, make_record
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
    LinkRefused,
    LogSink,
    Principal,
    ReleaseData,
    Upstreams,
)
from processkit.core.repository.root import select_root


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
    # Set per request by a serving session (``serving.session``): the
    # snapshot, the access set, and the pinned profiles of the request.
    request: Any = None
    # The kind table and registry of a non-local request (N-19).
    visible: Any = None
    cache: Any = None
    sink: LogSink | None = None
    correlation_id: str = "-"
    component: str = "core"

    @property
    def catalog(self) -> DiagnosticCatalog:
        return self.services.catalog

    @property
    def principal(self) -> Principal:
        """The principal of the request, else the ``local`` principal."""
        if self.request is not None:
            return self.request.principal
        return Principal(user=self.identity.login_name() or "local")

    def for_request(self, **changes: Any) -> Context:
        """A context of one request: own diagnostics, shared services."""
        changes.setdefault("config_diagnostics", list(self.config_diagnostics))
        return replace(self, diagnostics=[], visible=None, **changes)

    def log(
        self,
        level: str,
        event: str,
        message: str,
        fields: dict[str, Any] | None = None,
        operation: str | None = None,
    ) -> None:
        """Write one redacted operational log record, if enabled."""
        if self.sink is None or not enabled(level, self.settings.log_level):
            return
        self.sink.emit(
            make_record(
                time=self.clock.now_utc(),
                level=level,
                event=event,
                message=message,
                correlation_id=self.correlation_id,
                redactor=self.catalog.redactor,
                component=self.component,
                operation=operation,
                fields=fields,
            )
        )

    @property
    def release(self) -> str:
        return self.services.release["release"]


def default_settings(services: Services) -> Settings:
    """Settings with no operator file and no invocation override."""
    return settings(services.keys, {}, Invocation())


@dataclass(frozen=True)
class Ports:
    """The adapters one invocation runs with."""

    fs: FileSystem
    git: GitReader
    clock: Clock
    identity: Identity
    upstreams: Upstreams
    access: AccessPolicy
    confirmer: Confirmer
    interrupt: Interrupt


@dataclass(frozen=True)
class Globals:
    """The invocation layer: global options and environment."""

    root_flag: str | None = None
    root_env: str | None = None
    config_flag: str | None = None
    config_env: str | None = None
    log_level_flag: str | None = None
    log_level_env: str | None = None
    unknown_env: tuple[str, ...] = ()


def configure(
    services: Services, ports: Ports, options: Globals
) -> tuple[Context, bool]:
    """Load the operator layer; return the context and whether to stop."""
    catalog = services.catalog
    diagnostics = [
        catalog.make("cli.unknown-environment-variable", variable=name)
        for name in options.unknown_env
    ]
    invocation = Invocation(options.log_level_flag, options.log_level_env)
    named = options.config_flag or options.config_env
    operator: dict[str, Any] = {}
    operator_path = None
    loaded = False
    stop = False
    if named is not None:
        operator_path = paths.absolute(named, ports.fs.cwd())
        try:
            data = ports.fs.read_bytes(operator_path, services.keys.max_bytes)
        except OSError:
            diagnostics.append(
                catalog.make("cli.config-unreadable", path=operator_path)
            )
            stop = True
        else:
            operator, found = load_operator(
                data, operator_path, services.keys, services.schemas, catalog
            )
            loaded = not any(d.is_error for d in found)
            stop = not loaded
            diagnostics += found
    chosen = settings(services.keys, operator, invocation)
    redactor = Redactor(chosen.redaction_patterns)
    services = services.with_redactor(redactor)
    context = Context(
        services=services,
        fs=ports.fs,
        git=ports.git,
        clock=ports.clock,
        identity=ports.identity,
        upstreams=ports.upstreams,
        access=ports.access,
        confirmer=ports.confirmer,
        interrupt=ports.interrupt,
        settings=chosen,
        operator_path=operator_path,
        operator_loaded=loaded,
        invocation=invocation,
        diagnostics=diagnostics,
    )
    context.config_diagnostics = [d for d in diagnostics if d.evidence]
    return context, stop


def select_repository(
    ctx: Context, options: Globals, *, for_init: bool = False
) -> bool:
    """Select and check the root, then load project configuration.

    Returns whether the command may run; diagnostics go to ``ctx``.
    """
    catalog = ctx.catalog
    selection = select_root(
        ctx.fs,
        catalog,
        flag=options.root_flag,
        environment=options.root_env,
        for_init=for_init,
    )
    ctx.diagnostics[:0] = [d for d in selection.diagnostics if not d.is_error]
    ctx.diagnostics += [d for d in selection.diagnostics if d.is_error]
    if selection.root is None:
        return False
    root = selection.root
    ctx.root = root
    top = ctx.git.toplevel(root)
    if top is None or ctx.fs.real_path(top) != root:
        ctx.diagnostics.append(
            catalog.make("storage.not-a-working-copy", root=root)
        )
        return False
    return read_project(ctx, for_init=for_init)


def read_project(ctx: Context, *, for_init: bool = False) -> bool:
    """Load ``processkit.toml`` of the selected root into ``ctx``.

    Returns whether the command may run; diagnostics go to ``ctx``.
    """
    catalog = ctx.catalog
    root = ctx.root
    assert root is not None
    config_path = paths.join(root, FILE_NAME)
    if ctx.fs.lstat(config_path) is None:
        if not for_init:
            # Root selection saw it; it vanished since. Every command
            # but ``init`` fails as without it (PK-CLI-008, PK-CLI-027;
            # PK1-P8 verification round 3, V3-05).
            ctx.diagnostics.append(
                catalog.make("cli.root-not-found", directory=root)
            )
        return for_init
    try:
        data = ctx.fs.read_bytes(
            config_path, ctx.services.keys.max_bytes, root=root
        )
    except LinkRefused:
        ctx.diagnostics.append(
            catalog.make(
                "storage.symlink-escape",
                file=FILE_NAME,
                path=FILE_NAME,
                reason="its target is outside its root",
            )
        )
        return False
    except OSError as error:
        ctx.diagnostics.append(
            catalog.make(
                "cli.io-error",
                file=FILE_NAME,
                path=FILE_NAME,
                reason=type(error).__name__,
            )
        )
        return False
    ctx.project_bytes = data
    ctx.project, found = load_project(
        data, ctx.services.keys, ctx.services.schemas, catalog
    )
    if not found:
        content = ctx.project.content_directory
        resolved = ctx.fs.real_path(paths.join(root, content))
        inside = paths.relative_to(resolved, root)
        first = paths.collision_key((inside or "").split("/")[0])
        if not inside or first in (".git", ".processkit"):
            found.append(
                catalog.make(
                    "storage.invalid-content-directory",
                    file=FILE_NAME,
                    evidence={"key": "content.directory"},
                    directory=content,
                    reason="it resolves outside the working copy or into "
                    ".git or .processkit",
                )
            )
    if not found:
        segments = ctx.project.content_directory.split("/")
        for depth in range(1, len(segments) + 1):
            directory = paths.join(root, "/".join(segments[:depth]))
            if ctx.fs.lstat(directory + "/.git") is not None:
                found.append(
                    catalog.make(
                        "storage.invalid-content-directory",
                        file=FILE_NAME,
                        evidence={"key": "content.directory"},
                        directory=ctx.project.content_directory,
                        reason="it is inside a nested repository",
                    )
                )
                break
    ctx.diagnostics += found
    ctx.config_diagnostics += found
    return for_init or not any(d.is_error for d in found)
