"""The transport-neutral MCP endpoint: one message in, one message out
(plan section 4.8). The stdio server drives it through the scheduler;
the shared server of PK1-P5 calls ``handle`` per HTTP request."""

from __future__ import annotations

import uuid
from collections.abc import Mapping
from typing import Any

from processkit.core.access import declarations
from processkit.core.kernel.diagnostics import Diagnostic, DiagnosticCatalog
from processkit.core.kernel.limits import Limits
from processkit.core.ports import Interrupt, Principal, ReleaseData
from processkit.core.serving.session import ServingSession
from processkit.mcp.handlers import Call, Handlers
from processkit.mcp.jsonrpc import Message
from processkit.mcp.manifest import Manifest
from processkit.mcp.protocol import Protocol
from processkit.mcp.scheduler import CancelToken


class McpEndpoint:
    """Wires the manifest, the protocol, and the handlers to one
    serving session."""

    def __init__(
        self,
        *,
        session: ServingSession,
        release: Mapping[str, Any],
        data: ReleaseData,
        catalog: DiagnosticCatalog,
        limits: Limits,
        max_request_bytes: int,
        lifecycle: bool = True,
    ) -> None:
        self.manifest = Manifest(data)
        self._catalog = catalog
        handlers = Handlers(
            session, self.manifest, catalog, release["mcpToolContractVersion"]
        )
        self.protocol = Protocol(
            release=release,
            manifest=self.manifest,
            catalog=catalog,
            limits=limits,
            max_request_bytes=max_request_bytes,
            methods=handlers.methods(),
            instructions=handlers.instructions,
            lifecycle=lifecycle,
            declared=declarations.method_declared,
        )

    def make(self, code: str, **facts: Any) -> Diagnostic:
        """Transport diagnostics come from the catalog (invariant I-23)."""
        return self._catalog.make(code, **facts)

    def receive(self, raw: object) -> Message | bytes | None:
        """Parse and admit: a message to execute, a response, or None."""
        return self.protocol.receive(raw)

    def execute(
        self,
        message: Message,
        principal: Principal,
        interrupt: Interrupt | None = None,
        request_time: float | None = None,
        correlation_id: str | None = None,
    ) -> bytes:
        """Run one admitted request for ``principal``. The shared
        server passes the request time and the correlation ID of the
        HTTP request; each call has its own cancel token, so no state
        is shared through a client-chosen id."""
        call = Call(
            principal,
            interrupt or CancelToken(),
            correlation_id or uuid.uuid4().hex,
            request_time,
        )
        return self.protocol.execute(message, call)

    def error(self, identifier: Any, code: int, made: Diagnostic) -> bytes:
        return self.protocol.error(identifier, code, made)

    def handle(self, raw: object, principal: Principal) -> bytes | None:
        """One message in, at most one message out."""
        received = self.receive(raw)
        if received is None or isinstance(received, bytes):
            return received
        if received.id is None:
            return None
        return self.execute(received, principal)
