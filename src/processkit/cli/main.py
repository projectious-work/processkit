"""Composition root of the CLI: wire adapters, parse, run one
operation, render, and return the exit code (PK-ARCH-010)."""

from __future__ import annotations

import io
import os
import sys
import uuid
from collections.abc import Mapping
from dataclasses import replace
from typing import Any, TextIO

from processkit.adapters.access_local import LocalAccess
from processkit.adapters.clock_system import SystemClock
from processkit.adapters.fs_local import LocalFileSystem
from processkit.adapters.git_cli import GitCli
from processkit.adapters.git_fetch import GitFetcher
from processkit.adapters.identity_os import OsIdentity
from processkit.adapters.log_sinks import StreamSink, open_file_sink
from processkit.adapters.release_data import PackageReleaseData
from processkit.adapters.upstream_cache_fs import (
    FsUpstreamCache,
    LocalUpstreams,
)
from processkit.cli import auth as cli_auth
from processkit.cli import table
from processkit.cli.confirm import TerminalConfirmer
from processkit.cli.parser import STDIN, Parsed, parse
from processkit.cli.render import envelope, help, text
from processkit.cli.render.yaml_out import to_yaml
from processkit.cli.signals import SignalInterrupt
from processkit.core.kernel.diagnostics import Diagnostic
from processkit.core.kernel.logrecord import enabled, make_record
from processkit.core.kernel.result import OperationResult, exit_code
from processkit.core.operations import (
    apply,
    config_view,
    create,
    fetch,
    get_context,
    get_item,
    init,
    list_items,
    lock,
    migrate,
    ontology,
    validate,
    version,
)
from processkit.core.operations import format as format_operation
from processkit.core.operations.common import result as make_result
from processkit.core.operations.context import (
    Context,
    Globals,
    Ports,
    Services,
    configure,
    load_services,
    select_repository,
)
from processkit.core.paths import is_utf8, printable
from processkit.core.ports import LogSink
from processkit.core.serving.snapshot import ReadOnlyFileSystem
from processkit.mcp import serve as mcp_serve

MACHINE = ("json", "yaml")


class _Streams:
    def __init__(self, stdin: TextIO, stdout: TextIO, stderr: TextIO) -> None:
        self.stdin = stdin
        self.stdout = stdout
        self.stderr = stderr


def _read_stdin(streams: _Streams, limit: int) -> bytes:
    buffer = getattr(streams.stdin, "buffer", None)
    if buffer is not None:
        return buffer.read(limit + 1)
    return streams.stdin.read(limit + 1).encode("utf-8")


def _dispatch(
    ctx: Context, parsed: Parsed, streams: _Streams
) -> OperationResult:
    """Build the request and call exactly one operation."""
    command = parsed.command
    assert command is not None
    options = parsed.options
    operands = parsed.operands
    path = command.path
    files = tuple(options.get("filename", ()))
    draft = None
    if STDIN in files:
        draft = _read_stdin(streams, ctx.settings.limits.file_bytes)
        files = tuple(item for item in files if item != STDIN)
    dry_run = options.get("dry_run", "none")
    yes = bool(options.get("yes"))
    namespace = options.get("namespace")
    if path == "auth whoami":
        return cli_auth.whoami(ctx)
    if path == "get context":
        # Read-only like the server: the same operation, the same data
        # (PK-CLI-007); an option that is not given is omitted.
        ctx.fs = ReadOnlyFileSystem(ctx.fs)

        def many(key: str) -> tuple[str, ...] | None:
            return tuple(options[key]) if key in options else None

        return get_context.run(
            ctx,
            get_context.ContextRequest(
                options.get("task"),
                many("profile"),
                many("path"),
                many("kind"),
                options.get("level"),
                True if options.get("excluded") else None,
            ),
        )
    if path == "migrate":
        return migrate.run(
            ctx,
            migrate.MigrateRequest(options.get("from_version"), dry_run, yes),
        )
    if path == "lock":
        return lock.run(
            ctx,
            lock.LockRequest(
                bool(options.get("update")), tuple(operands), dry_run, yes
            ),
        )
    if path == "fetch":
        # The only place that builds a fetcher: no other command can
        # reach a Git source (PK-INH-003, PK-SEC-005).
        assert ctx.root is not None
        fetcher = GitFetcher(
            ctx.root,
            interrupted=lambda: ctx.interrupt.requested() is not None,
            debug=lambda output: ctx.log(
                "debug", "inheritance.git-output", output, operation="fetch"
            ),
        )
        cache = FsUpstreamCache(ctx.fs, ctx.root, writable=True)
        return fetch.run(ctx, fetch.FetchRequest(dry_run, yes), fetcher, cache)
    if path == "version":
        return version.run(ctx)
    if path == "config view":
        return config_view.run(ctx)
    if path == "api-resources":
        return ontology.api_resources(ctx)
    if path == "explain":
        return ontology.explain(ctx, operands[0])
    if path == "init":
        return init.run(ctx, init.InitRequest(dry_run, yes))
    if path == "create":
        request = create.CreateRequest(
            operands[0], operands[1], namespace, dry_run, yes
        )
        return create.run(ctx, request)
    if path == "apply":
        return apply.run(ctx, apply.ApplyRequest(files, draft, dry_run, yes))
    if path == "validate":
        return validate.run(
            ctx,
            validate.ValidateRequest(
                operands[0] if operands else None,
                tuple(operands[1:]),
                namespace,
                files,
                draft,
            ),
        )
    if path == "format":
        return format_operation.run(
            ctx,
            format_operation.FormatRequest(
                operands[0] if operands else None,
                tuple(operands[1:]),
                namespace,
                files,
                dry_run,
                yes,
            ),
        )
    if path == "describe":
        return get_item.describe(
            ctx, get_item.GetRequest(operands[0], operands[1], namespace)
        )
    if len(operands) == 2:
        return get_item.get(
            ctx,
            get_item.GetRequest(
                operands[0],
                operands[1],
                namespace,
                options.get("level"),
                options.get("section"),
            ),
        )
    scope = None if options.get("all_namespaces") else (namespace or "root")
    return list_items.run(
        ctx,
        list_items.ListRequest(
            operands[0],
            options.get("selector"),
            scope,
            options.get("limit"),
            options.get("cursor"),
            True if options.get("excluded") else None,
        ),
    )


def _emit(
    result: OperationResult,
    parsed: Parsed,
    streams: _Streams,
    log: Any,
) -> int:
    """Write diagnostics, logs, and the result; return the exit code."""
    for item in result.diagnostics:
        streams.stderr.write(text.plain(text.diagnostic(item)))
        if item.severity == "warning":
            log("warning", item.code, item.message)
    code = exit_code(result.diagnostics, result.signal)
    name = parsed.envelope
    output = parsed.output
    if output in MACHINE:
        if name is not None:
            document = envelope.build(result, name)
            render = envelope.to_json if output == "json" else to_yaml
            streams.stdout.write(render(document))
    elif output == "name":
        if code == 0 or result.changes:
            lines = "".join(f"{line}\n" for line in result.names)
            streams.stdout.write(text.plain(lines))
    elif name is not None:
        shown = text.render(result, name, output == "wide")
        streams.stdout.write(text.plain(shown))
    streams.stdout.flush()
    streams.stderr.flush()
    return code


class _TextOut:
    """Bytes of protocol messages onto a text stream without a
    binary buffer (in-process callers)."""

    def __init__(self, stream: TextIO) -> None:
        self._stream = stream

    def write(self, data: bytes) -> int:
        self._stream.write(data.decode("utf-8"))
        return len(data)

    def flush(self) -> None:
        self._stream.flush()


def _binary_in(stream: TextIO) -> Any:
    buffer = getattr(stream, "buffer", None)
    if buffer is not None:
        return buffer
    return io.BytesIO(stream.read().encode("utf-8"))


def _binary_out(stream: TextIO) -> Any:
    buffer = getattr(stream, "buffer", None)
    return buffer if buffer is not None else _TextOut(stream)


def _serve(
    ctx: Context,
    pinned: list[str],
    streams: _Streams,
    signals: SignalInterrupt,
) -> OperationResult | int:
    """Run the stdio server, or refuse to start (PK-MCP-075). Standard
    output carries protocol messages only."""
    unknown = mcp_serve.unknown_profiles(ctx, pinned)
    if unknown:
        return make_result(ctx, "mcp serve", diagnostics=unknown)
    for item in ctx.diagnostics:
        streams.stderr.write(text.diagnostic(item))
    streams.stderr.flush()

    def disarm() -> None:
        signals.raising = False

    signals.raising = True
    try:
        if signals.pending is not None:
            # A signal that arrived while the command was starting.
            raise KeyboardInterrupt
        return mcp_serve.run(
            ctx,
            pinned,
            _binary_in(streams.stdin),
            _binary_out(streams.stdout),
            disarm,
            lambda: signals.pending,
        )
    except KeyboardInterrupt:
        return 143 if signals.pending == 15 else 130
    finally:
        signals.raising = False


def _serve_http(
    ctx: Context,
    options: Mapping[str, Any],
    streams: _Streams,
    signals: SignalInterrupt,
) -> OperationResult | int:
    """Run the shared server, or refuse to start (PK-ACC-050). Nothing
    is written to standard output. The server modules, and with them
    the extra ``processkit[server]``, are loaded only here."""
    from processkit.server import serve as http_serve
    from processkit.server.listen import parse as listen_address

    address = listen_address(options.get("listen"))
    assert address is not None

    def announce(item: Diagnostic) -> None:
        streams.stderr.write(text.diagnostic(item))
        streams.stderr.flush()

    return http_serve.run(
        ctx, address, list(options.get("profile", ())), signals, announce
    )


def _settle(
    result: OperationResult, signals: SignalInterrupt, services: Services
) -> OperationResult:
    """A signal received before the result is emitted is the outcome,
    whatever the command did before (PK-CLI-029; PK1-P8 verification
    round 3, V3-06). The write pipeline and ``fetch`` start no write
    after it; what was already written stays in ``changes``. Checked
    immediately before the result is written, so a signal that no
    step observed (one that arrived while the last Git process ran or
    as it ended) is not dropped, with or without a plan."""
    number = signals.pending
    if number is None:
        return result
    if any(d.category == "cancelled" for d in result.diagnostics):
        return replace(result, signal=result.signal or number)
    made = services.catalog.make("cli.interrupted", signal=number)
    return replace(
        result,
        data=None,
        diagnostics=(*result.diagnostics, made),
        signal=number,
    )


def _failure(
    ctx: Context | None,
    services: Services,
    parsed: Parsed,
    made: list[Diagnostic],
) -> OperationResult:
    name = parsed.envelope or "version"
    if ctx is not None:
        return make_result(ctx, name, diagnostics=made)
    return OperationResult(command=name, diagnostics=tuple(made))


def main(
    argv: list[str] | None = None,
    *,
    stdin: TextIO | None = None,
    stdout: TextIO | None = None,
    stderr: TextIO | None = None,
    environ: Mapping[str, str] | None = None,
    signals: SignalInterrupt | None = None,
) -> int:
    """Run one processkit command and return its exit code.

    ``signals`` are handlers that the caller installed already (the
    ``processkit`` entry point, as early as it can) and keeps until the
    process ends; without them the handlers are installed here and
    restored on return (in-process callers)."""
    streams = _Streams(
        stdin or sys.stdin, stdout or sys.stdout, stderr or sys.stderr
    )
    environment = os.environ if environ is None else environ
    services = load_services(PackageReleaseData())
    parsed = parse(list(sys.argv[1:] if argv is None else argv))
    if parsed.help:
        page = (
            help.command_help(parsed.command)
            if parsed.command
            else help.top_help()
        )
        streams.stdout.write(page)
        return 0
    if parsed.version:
        streams.stdout.write(f"processkit {services.release['release']}\n")
        return 0
    if signals is not None:
        return _run(services, parsed, streams, environment, signals)
    signals = SignalInterrupt()
    signals.install()
    try:
        return _run(services, parsed, streams, environment, signals)
    finally:
        signals.restore()


def _run(
    services: Services,
    parsed: Parsed,
    streams: _Streams,
    environment: Mapping[str, str],
    signals: SignalInterrupt,
) -> int:
    correlation = uuid.uuid4().hex
    sink: list[LogSink] = [StreamSink(streams.stderr)]
    state: dict[str, Any] = {"level": "warning", "ctx": None}

    def log(level: str, event: str, message: str) -> None:
        ctx = state["ctx"]
        if not enabled(level, state["level"]):
            return
        redactor = (ctx.catalog if ctx else services.catalog).redactor
        clock = ctx.clock if ctx else SystemClock()
        record = make_record(
            time=clock.now_utc(),
            level=level,
            event=event,
            message=message,
            correlation_id=correlation,
            redactor=redactor,
            component="cli",
            operation=parsed.envelope,
        )
        try:
            sink[0].emit(record)
        except OSError:
            # A log sink that cannot be written never changes the
            # outcome of a command; decision records take the audit
            # path, which fails closed (PK-ACC-026).
            pass

    def fail(made: list[Diagnostic]) -> int:
        failed = _failure(None, services, parsed, made)
        return _emit(_settle(failed, signals, services), parsed, streams, log)

    if parsed.error is not None:
        code, facts = parsed.error
        made = [services.catalog.make(code, **facts)]
        if parsed.short_help:
            streams.stderr.write(help.short_help(parsed.command))
        return fail(made)
    command = parsed.command
    assert command is not None
    options = parsed.options
    if command.path == "mcp serve" and options.get("http"):
        # An invocation error comes before every configuration check.
        from processkit.server.listen import parse as listen_address

        if listen_address(options.get("listen")) is None:
            made = [
                services.catalog.make(
                    "cli.invalid-option-value",
                    option="--listen",
                    value=options.get("listen"),
                )
            ]
            return fail(made)
    level_env = environment.get("PROCESSKIT_LOG_LEVEL") or None
    if level_env is not None and level_env not in table.LOG_LEVELS:
        made = [
            services.catalog.make(
                "cli.invalid-option-value",
                option="PROCESSKIT_LOG_LEVEL",
                value=level_env,
            )
        ]
        return fail(made)
    for variable in ("PROCESSKIT_ROOT", "PROCESSKIT_CONFIG"):
        if not is_utf8(environment.get(variable, "")):
            made = [
                services.catalog.make(
                    "cli.invalid-option-value",
                    option=variable,
                    value=printable(environment[variable]),
                )
            ]
            return fail(made)
    unknown = tuple(
        sorted(
            printable(name)
            for name in environment
            if name.startswith("PROCESSKIT_") and name not in table.ENVIRONMENT
        )
    )
    machine = parsed.output in MACHINE
    interactive = (
        not options.get("no_input")
        and hasattr(streams.stdin, "isatty")
        and streams.stdin.isatty()
    )
    ports = Ports(
        fs=LocalFileSystem(),
        git=GitCli(),
        clock=SystemClock(),
        identity=OsIdentity(),
        upstreams=LocalUpstreams(),
        access=LocalAccess(),
        confirmer=TerminalConfirmer(
            streams.stdin,
            streams.stdout,
            streams.stderr,
            interactive=interactive,
            text_mode=not machine and parsed.output != "name",
            signals=signals,
        ),
        interrupt=signals,
    )
    chosen = Globals(
        root_flag=options.get("root"),
        root_env=environment.get("PROCESSKIT_ROOT") or None,
        config_flag=options.get("config"),
        config_env=environment.get("PROCESSKIT_CONFIG") or None,
        log_level_flag=options.get("log_level"),
        log_level_env=level_env,
        unknown_env=unknown,
    )
    try:
        ctx, stop = configure(services, ports, chosen)
        state["ctx"] = ctx
        state["level"] = ctx.settings.log_level
        if not stop and ctx.settings.log_sink == "file":
            try:
                sink[0] = open_file_sink(ctx.settings.log_file or "")
            except OSError:
                ctx.diagnostics.append(
                    ctx.catalog.make(
                        "cli.log-sink-unavailable", path=ctx.settings.log_file
                    )
                )
                stop = True
        ctx.sink = sink[0]
        ctx.correlation_id = correlation
        http = command.path == "mcp serve" and bool(options.get("http"))
        if not stop and command.needs_root:
            usable = select_repository(
                ctx, chosen, for_init=command.path == "init"
            )
            stop = not usable and not (
                command.path == "config view" and ctx.root is not None
            )
        log("debug", "cli.command-started", f"{command.path} started")
        if stop:
            result = make_result(ctx, parsed.envelope or command.path)
        elif http:
            served = _serve_http(ctx, options, streams, signals)
            if isinstance(served, int):
                return served
            result = served
        elif command.path == "auth can-i":
            # The operation selects the repository itself, after the
            # privilege check (baseline N-23).
            result = cli_auth.can_i(
                ctx,
                parsed.operands,
                options,
                lambda: select_repository(ctx, chosen),
            )
        elif command.path == "mcp serve":
            served = _serve(ctx, options.get("profile", ()), streams, signals)
            if isinstance(served, int):
                return served
            result = served
        else:
            result = _dispatch(ctx, parsed, streams)
    except KeyboardInterrupt:
        number = signals.pending or 2
        made = services.catalog.make("cli.interrupted", signal=number)
        result = OperationResult(
            command=parsed.envelope or command.path,
            diagnostics=(made,),
            signal=number,
        )
    except Exception as error:  # noqa: BLE001 - the last line of defence
        made = services.catalog.make(
            "cli.internal-error", kind=type(error).__name__
        )
        name = parsed.envelope or command.path
        result = OperationResult(command=name, diagnostics=(made,))
        context = state["ctx"]
        if context is not None:
            try:
                result = make_result(context, name, diagnostics=[made])
            except Exception:  # noqa: BLE001 - keep the bare result
                pass
        log("error", "cli.internal-error", type(error).__name__)
    result = _settle(result, signals, services)
    code = _emit(result, parsed, streams, log)
    log("debug", "cli.command-finished", f"{command.path} finished with {code}")
    return code
