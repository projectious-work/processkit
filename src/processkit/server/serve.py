"""Composition root of ``processkit mcp serve --http --listen
ADDRESS`` (PK-ACC-030, -031, -050; PK-MCP-002). The only module that
wires the network adapters; the CLI imports it inside the branch of
this command, so nothing else needs the extra ``processkit[server]``.

The server is read-only: it writes log records and nothing else, and
it never creates a key or a certificate (invariants I-44, I-47)."""

from __future__ import annotations

import importlib
import warnings
from collections.abc import Callable, Sequence

from processkit.core.kernel.diagnostics import Diagnostic
from processkit.core.kernel.result import OperationResult
from processkit.core.operations.common import result as make_result
from processkit.core.operations.context import Context
from processkit.core.ports import Interrupt
from processkit.server import startup
from processkit.server.listen import Address
from processkit.server.settings import OIDC, PROXY, X509, from_operator

COMMAND = "mcp serve"
EXTRA_MODULES = ("h11", "jwt", "cryptography")
GROUP_PROFILES = "mcp.group-profiles"
IMPORT_WARNING = "inheritance.import-unknown-upstream"


def missing_module() -> str | None:
    """The first module of the extra that cannot be imported."""
    for name in EXTRA_MODULES:
        try:
            importlib.import_module(name)
        except ImportError:
            return name
    return None


def _refuse(ctx: Context, *made: Diagnostic) -> OperationResult:
    return make_result(ctx, COMMAND, diagnostics=made)


def run(
    ctx: Context,
    address: Address,
    pinned: Sequence[str],
    interrupt: Interrupt,
    announce: Callable[[Diagnostic], None],
    started: Callable[[int], None] | None = None,
) -> OperationResult | int:
    """Run the start-up checks, then serve until a signal. Returns
    the refusal as a result (nothing listens then), or the exit code
    0 after a clean shutdown (baseline N-30). ``announce`` shows a
    warning to the operator; ``started`` is told the bound port."""
    catalog = ctx.catalog
    module = missing_module()
    if module is not None:
        return _refuse(
            ctx, catalog.make("cli.server-extra-missing", module=module)
        )
    # The modules below need the extra; they are imported only now.
    from processkit.adapters.access_rules import RuleAccess
    from processkit.adapters.clock_system import SystemTimer
    from processkit.adapters.jwt_pyjwt import PyJwtVerifier
    from processkit.adapters.log_sinks import AuditSink, LockedSink
    from processkit.adapters.oidc_http import HttpIssuerKeys
    from processkit.adapters.pin_groups import GroupPins
    from processkit.adapters.pin_static import StaticPins
    from processkit.adapters.probe_local import LocalProbe
    from processkit.adapters.x509_leaf import CryptographyCertificates
    from processkit.core.operations.serve import ServingBackend
    from processkit.core.ports import IssuerUnavailable
    from processkit.core.serving.session import ServingSession
    from processkit.core.serving.snapshot import SnapshotManager
    from processkit.mcp import serve as mcp_serve
    from processkit.mcp.endpoint import McpEndpoint
    from processkit.server import tls
    from processkit.server.auth import oidc, proxy, x509
    from processkit.server.events import ServerLog
    from processkit.server.limits import Limiter
    from processkit.server.listener import Listener, ThreadRunner
    from processkit.server.pipeline import Pipeline

    assert ctx.root is not None
    services = ctx.services
    settings = from_operator(ctx.settings.operator, services.keys.default)
    # Pinned profiles: ``--profile`` wins over the group defaults.
    unknown = mcp_serve.unknown_profiles(ctx, pinned)
    if unknown:
        return _refuse(ctx, *unknown)
    groups = GroupPins(settings.group_profiles)
    strangers = (
        [] if pinned else mcp_serve.unknown_profiles(ctx, groups.names())
    )
    if strangers:
        return _refuse(
            ctx,
            catalog.make(
                "cli.config-invalid-value",
                file=ctx.operator_path,
                evidence={"key": GROUP_PROFILES},
                key=GROUP_PROFILES,
                reason="it names a profile that is not known: "
                + ", ".join(made.evidence["profile"] for made in strangers),
            ),
        )
    reader = CryptographyCertificates()

    def build(given):
        try:
            return tls.build_context(given)
        except tls.TlsSetupError as failure:
            raise startup.Unusable(
                failure.key, failure.path, failure.reason
            ) from None

    prepared = startup.check(
        settings,
        ctx.fs,
        reader,
        build,
        ctx.clock.now(),
        tls.HAS_VERIFIED_CHAIN,
        tls.trusted_certificates,
    )
    if isinstance(prepared, startup.Failure):
        return _refuse(
            ctx,
            catalog.make(
                prepared.code,
                evidence=prepared.evidence or None,
                **prepared.facts,
            ),
        )
    if ctx.sink is not None:
        ctx.sink = LockedSink(ctx.sink)
    ctx.component = "mcp"
    log = ServerLog(
        ctx.sink, ctx.clock, catalog.redactor, ctx.settings.log_level
    )
    process = ctx.correlation_id

    def library_warning(message, category, *details, **more) -> None:
        # The log carries JSON records only: a warning of a library
        # is recorded by its category, without its text and without
        # a source path (verification round 1, V-06).
        log.emit(
            "warning",
            "access.library-warning",
            "a library reported a warning",
            process,
            {"category": getattr(category, "__name__", "Warning")},
        )

    warnings.showwarning = library_warning
    authenticators = []
    keys = None
    if settings.has(OIDC):
        keys = HttpIssuerKeys(
            settings.oidc_issuer or "",
            on_refresh_failure=lambda reason: log.emit(
                "warning",
                "access.oidc-refresh-failed",
                "the signing keys of the issuer could not be fetched "
                "again; the previous keys stay in use",
                process,
                {"reason": reason},
            ),
        )
        try:
            keys.load()
        except IssuerUnavailable as failure:
            return _refuse(
                ctx,
                catalog.make("access.oidc-unavailable", reason=failure.reason),
            )
    verifier = PyJwtVerifier()
    proxy_authenticator = None
    for name in settings.authenticators:
        if name == OIDC and keys is not None:
            authenticators.append(oidc.authenticator(settings, verifier, keys))
        elif name == X509:
            authenticators.append(x509.authenticator())
        elif name == PROXY:
            proxy_authenticator = proxy.authenticator(settings)
            authenticators.append(proxy_authenticator)
    # The only access policy of a shared server: Roles and Bindings.
    policy = RuleAccess(settings.imports)
    ctx.access = policy
    backend = ServingBackend(ctx, {})
    manager = SnapshotManager(
        ctx.fs, ctx.git, LocalProbe(), ctx.root, backend.load, backend.unsettled
    )
    session = ServingSession(
        manager,
        policy,
        StaticPins(pinned) if pinned else groups,
        backend,
        audit=AuditSink(ctx.sink) if ctx.sink is not None else None,
        clock=ctx.clock,
        redactor=catalog.redactor,
    )
    endpoint = McpEndpoint(
        session=session,
        release=services.release,
        data=services.data,
        catalog=catalog,
        limits=ctx.settings.limits,
        max_request_bytes=settings.max_request_bytes,
        lifecycle=False,
    )
    backend.use_schemas(
        {name: endpoint.manifest.input_schema(name) for name in backend.tools}
    )
    timer = SystemTimer()
    runner = ThreadRunner(timer.monotonic)
    pipeline = Pipeline(
        settings=settings,
        endpoint=endpoint,
        health=session,
        authenticators=authenticators,
        limiter=Limiter(
            timer,
            principal_rate=settings.principal_rate,
            principal_concurrent=settings.principal_concurrent,
            server_rate=settings.server_rate,
            server_concurrent=settings.max_concurrent,
        ),
        runner=runner,
        clock=ctx.clock,
        log=log,
        messages={code: catalog.make(code).message for code in MESSAGE_CODES},
        versions=services.release["mcpProtocolVersions"],
        proxy_authenticator=proxy_authenticator,
    )
    listener = Listener(
        address,
        prepared.context,
        prepared.settings,
        pipeline,
        reader,
        tls.Membership(
            x509=prepared.x509,
            proxy=prepared.proxy,
            x509_listed=settings.has(X509),
            proxy_listed=settings.has(PROXY),
        ),
    )
    try:
        listener.bind()
    except OSError:
        return _refuse(
            ctx, catalog.make("access.listen-failed", address=str(address))
        )
    # Warnings for the operator: of the invocation, of the operator's
    # import list (PK-INH-059), and of the TLS material.
    for made in ctx.diagnostics:
        announce(made)
    for made in manager.current().loaded.blocking:
        if made.code == IMPORT_WARNING:
            announce(made)
    snapshot = manager.current().snapshot
    for made in snapshot.diagnostics if snapshot is not None else ():
        if made.code == IMPORT_WARNING:
            announce(made)
            log.emit("warning", made.code, made.message, process)
    for event, message in prepared.warnings:
        log.emit("warning", event, message, process)
    log.emit(
        "info",
        "access.server-started",
        "the shared server listens",
        process,
        {
            "address": str(address),
            "authenticators": list(settings.authenticators),
        },
    )
    if started is not None:
        started(listener.port)
    try:
        listener.serve(lambda: interrupt.requested() is not None)
    finally:
        listener.shutdown(float(settings.request_timeout))
        runner.join(2.0)
        log.emit(
            "info",
            "access.server-stopped",
            "the shared server stopped",
            process,
        )
        if isinstance(ctx.sink, LockedSink):
            ctx.sink.close()
    return 0


MESSAGE_CODES = (
    "security.origin-rejected",
    "security.credential-in-url",
    "security.session-rejected",
    "security.method-not-allowed",
    "security.header-too-large",
    "security.connection-limit",
    "security.header-timeout",
    "access.unauthenticated",
    "access.principal-limit",
    "access.server-limit",
    "access.unknown-path",
    "access.certificate-rejected",
)
