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
