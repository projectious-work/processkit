"""Composition root of ``processkit mcp serve --stdio`` (PK-MCP-001,
PK-MCP-051, PK-MCP-075). The CLI builds the context once and passes it
in, so root, configuration, and logging resolve as for every other
command (amendment F-11)."""

from __future__ import annotations

import sys
import threading
from collections.abc import Mapping, Sequence
from typing import Any, BinaryIO

from processkit.adapters.clock_system import SystemTimer
from processkit.adapters.pin_static import StaticPins
from processkit.adapters.probe_local import LocalProbe
from processkit.core.kernel.diagnostics import Diagnostic
from processkit.core.operations.context import Context
from processkit.core.operations.repository import open_snapshot
from processkit.core.operations.serve import ServingBackend
from processkit.core.ports import LogSink
from processkit.core.serving import profiles
from processkit.core.serving.session import ServingSession
from processkit.core.serving.snapshot import SnapshotManager
from processkit.mcp.endpoint import McpEndpoint
from processkit.mcp.stdio import StdioServer

REQUEST_BYTES = "mcp.max-request-bytes"
CONCURRENT = "mcp.max-concurrent-requests"
TIMEOUT = "mcp.request-timeout-seconds"


class _LockedSink:
    """One log record at a time from the request threads."""

    def __init__(self, inner: LogSink) -> None:
        self._inner = inner
        self._lock = threading.Lock()

    def emit(self, record: Mapping[str, Any]) -> None:
        with self._lock:
            self._inner.emit(record)


def unknown_profiles(ctx: Context, pinned: Sequence[str]) -> list[Diagnostic]:
    """``unknown-profile`` for every ``--profile`` that is not known."""
    known = tuple(ctx.project.profiles)
    if pinned and profiles.unknown(pinned, known) and ctx.root is not None:
        # Profiles of fetched upstreams are known too (PK-MCP-090); in
        # a blocked state only those of the repository (N-26).
        opened = open_snapshot(ctx)
        if opened.snapshot is not None:
            known = tuple(opened.snapshot.profiles)
    return [
        ctx.catalog.make(
            "mcp-context-serving.unknown-profile",
            evidence={"profile": name},
            profile=name,
        )
        for name in profiles.unknown(pinned, known)
    ]


def limit(ctx: Context, key: str) -> int:
    """A request limit: operator configuration or the release default;
    no option and no environment variable reaches it (PK-SEC-019)."""
    return ctx.settings.operator.get(key, ctx.services.keys.default(key))


def build(
    ctx: Context,
    pinned: Sequence[str],
    stdin: BinaryIO,
    stdout: BinaryIO,
) -> StdioServer:
    """Wire the stdio server over the context of the invocation."""
    if ctx.sink is not None:
        ctx.sink = _LockedSink(ctx.sink)
    ctx.component = "mcp"
    assert ctx.root is not None
    services = ctx.services
    endpoint_limits = ctx.settings.limits
    backend = ServingBackend(ctx, {})
    manager = SnapshotManager(
        ctx.fs, ctx.git, LocalProbe(), ctx.root, backend.load
    )
    session = ServingSession(manager, ctx.access, StaticPins(pinned), backend)
    endpoint = McpEndpoint(
        session=session,
        release=services.release,
        data=services.data,
        catalog=ctx.catalog,
        limits=endpoint_limits,
        max_request_bytes=limit(ctx, REQUEST_BYTES),
    )
    backend.use_schemas(
        {name: endpoint.manifest.input_schema(name) for name in backend.tools}
    )
    return StdioServer(
        endpoint,
        stdin,
        stdout,
        ctx.principal,
        timer=SystemTimer(),
        max_request_bytes=limit(ctx, REQUEST_BYTES),
        max_concurrent=limit(ctx, CONCURRENT),
        timeout_seconds=limit(ctx, TIMEOUT),
    )


def run(
    ctx: Context,
    pinned: Sequence[str],
    stdin: BinaryIO,
    stdout: BinaryIO,
) -> int:
    """Serve until the input ends. Text written to ``sys.stdout`` by
    any code goes to standard error while the server runs."""
    server = build(ctx, pinned, stdin, stdout)
    previous = sys.stdout
    sys.stdout = sys.stderr
    try:
        return server.run()
    finally:
        sys.stdout = previous
