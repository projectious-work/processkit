"""Builds services and contexts over the in-memory fakes."""

from __future__ import annotations

from functools import lru_cache

from fakes import (
    FakeClock,
    FakeConfirmer,
    FakeGit,
    FakeIdentity,
    FakeInterrupt,
    MemoryFS,
)
from processkit.adapters.access_local import LocalAccess
from processkit.adapters.release_data import PackageReleaseData
from processkit.adapters.upstreams_none import NoUpstreams
from processkit.core.config.project import load_project
from processkit.core.kernel.limits import Limits
from processkit.core.operations.context import (
    Context,
    Services,
    default_settings,
    load_services,
)

LIMITS = Limits(1048576, 64, 10000, 262144)
TOML = 'schema-version = 1\n\n[content]\ndirectory = "context"\n'


@lru_cache(maxsize=1)
def services() -> Services:
    return load_services(PackageReleaseData())


def make_context(
    fs: MemoryFS | None = None, git: FakeGit | None = None
) -> Context:
    """A context over a fake repository at ``/repo``."""
    fs = fs or MemoryFS()
    if "/repo/processkit.toml" not in fs.files:
        fs.put("/repo/processkit.toml", TOML)
    loaded = services()
    data = fs.files["/repo/processkit.toml"]
    project, found = load_project(
        data, loaded.keys, loaded.schemas, loaded.catalog
    )
    return Context(
        services=loaded,
        fs=fs,
        git=git or FakeGit(),
        clock=FakeClock(),
        identity=FakeIdentity(),
        upstreams=NoUpstreams(),
        access=LocalAccess(),
        confirmer=FakeConfirmer(),
        interrupt=FakeInterrupt(),
        settings=default_settings(loaded),
        root="/repo",
        project=project,
        project_bytes=data,
        config_diagnostics=found,
    )


class Serving:
    """A serving session over an in-memory repository, with fakes."""

    def __init__(
        self,
        fs: MemoryFS,
        *,
        pinned: tuple[str, ...] = (),
        hidden: tuple[tuple[str, ...], ...] = (),
        git: FakeGit | None = None,
        operator: dict | None = None,
        cache=None,
        log_level: str = "info",
    ) -> None:
        from dataclasses import replace

        from fakes import FakeAccess, FakePins, FakeProbe, ListLog
        from processkit.core.config.effective import Invocation, settings
        from processkit.core.operations.serve import ServingBackend
        from processkit.core.ports import Principal
        from processkit.core.serving.session import ServingSession
        from processkit.core.serving.snapshot import SnapshotManager

        self.fs = fs
        self.git = git or FakeGit()
        self.log = ListLog()
        self.access = FakeAccess(hidden)
        self.probe = FakeProbe(fs, self.git)
        self.principal = Principal("tester")
        base = make_context(fs, self.git)
        loaded = services()
        chosen = settings(loaded.keys, operator or {}, Invocation())
        base.settings = replace(chosen, log_level=log_level)
        base.sink = self.log
        base.access = self.access
        self.base = base
        inputs = loaded.schemas.schema(
            "https://schemas.projectious.work/processkit/v1/"
            "mcp-context-serving/tool-inputs.schema.json"
        )["$defs"]
        self.backend = ServingBackend(base, inputs)
        self.manager = SnapshotManager(
            fs,
            self.git,
            self.probe,
            "/repo",
            self.backend.load,
            self.backend.unsettled,
        )
        self.session = ServingSession(
            self.manager, self.access, FakePins(*pinned), self.backend, cache
        )

    def request(self, correlation: str = "c-1"):
        return self.session.request(
            self.principal, correlation, FakeInterrupt()
        )

    def call(self, tool: str, **arguments):
        return self.session.call(self.request(), tool, arguments)

    def context(self):
        """A request context for calling operations directly."""
        return self.backend.context(self.request(), self.session.cache)

    def events(self) -> list[tuple[str, dict]]:
        return [(r["event"], r.get("fields", {})) for r in self.log.records]
