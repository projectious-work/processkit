# Move the MCP server onto the official SDK

## 2026-12-20 Assessment

**Scope and reader.** No roadmap item. Rule `ANI-064` (the server uses the
official MCP SDK of its language) is the first open row of
[the applicability record](../applicability-record.md). The reader is the
product owner and whoever implements the move. This entry is the assessment
that comes before any code; the later entries record the result.

**Where the protocol is implemented today.** `src/processkit/mcp/` holds
1166 lines: line framing (`framing.py`), the JSON-RPC envelope and error
objects (`jsonrpc.py`), the lifecycle, version negotiation and method table
(`protocol.py`), the thread scheduler (`scheduler.py`), the stdio loop
(`stdio.py`), the method handlers (`handlers.py`), result rendering
(`results.py`), the tool manifest (`manifest.py`), the wiring
(`endpoint.py`), and the composition root (`serve.py`). The shared server
(`src/processkit/server/`, 2413 lines) has its own HTTP/1.1 layer on `h11`
(`http11.py`), its TLS and listener code, JWT and certificate
authentication, and a request pipeline (`pipeline.py`) that calls
`McpEndpoint.receive` and `McpEndpoint.execute` for the body of one POST.
Nothing in `src/` imports the SDK today; the unit tests use it as an
independent client.

**The SDK.** `uv.lock` pins `mcp` 2.3.0 (released 2026-10-02) in the `dev`
group, with `mcp-types` 2.3.0. 2.x is the current major. It is asynchronous
(`anyio`), built on pydantic models, and knows two protocol eras: the
handshake revisions `2024-11-05`, `2025-03-26`, `2025-06-18`, `2025-11-25`,
and the stateless per-request revision `2026-07-28`. The pieces that matter
here are `mcp.server.lowlevel.Server` (constructor-registered `on_*`
handlers, a middleware chain around every inbound message, cancellation by
`notifications/cancelled`, lifecycle gating, `initialize` negotiation,
`MCPError(code, message, data)` for errors with a free `data` member), the
public `Connection.from_envelope` and `serve_one` for a single exchange
without a session, and `mcp.server.stdio.stdio_server`. Its HTTP transport
is an ASGI application (starlette, uvicorn). The paths below were run
against the installed source with an in-memory stream pair: `initialize`
with an old version, `tools/list`, `tools/call`, an unknown method, invalid
params, `ping`, and a call before `initialize`.

**Mapping of the requirements.** "SDK" means the SDK does it unchanged;
"on the SDK" means processkit keeps the behavior with code that plugs into
the SDK (a handler, a middleware, or the stream pair the SDK reads); "kept"
means the code stays as it is because it is not protocol code.

| Requirement | Today | On the SDK |
|---|---|---|
| PK-MCP-001, PK-MCP-043 (stdio, foreground, one working copy) | `StdioServer` | on the SDK: `Server.run` over a stream pair that processkit feeds from its own stdin reader |
| PK-MCP-002 (shared server is the only network transport) | `server/` | kept: the SDK's ASGI transport is not started; nothing in `src/` binds a port except `server/` |
| PK-MCP-003, PK-PROD-022, PK-PROD-025 (read-only, no proxying) | six handlers | kept: the handlers are the same functions |
| PK-MCP-010, -011, -012, -055, -069, -070 (briefing) | `Handlers.instructions` in the `initialize` result | on the SDK: a middleware around `initialize` sets `instructions` from `ServingSession.briefing` on every connection; the SDK constructor value is not used, because the briefing depends on the principal and the generation |
| PK-MCP-024 (tool definitions fixed by the release) | `Manifest.tools_list` | on the SDK: `on_list_tools` returns the packaged manifest as `Tool` models; the run above showed that annotations, `outputSchema`, and unknown schema keywords survive; a test compares the list to `mcp-tools.json` |
| PK-MCP-058, -059, -060 (tool results) | `results.tool_result` | on the SDK: `CallToolResult(content=[text with the RFC 8785 form], structured_content=document, is_error=...)`; the text item is built by the existing `jcs` code, not by pydantic |
| PK-MCP-066, PK-SEC-013, PK-SEC-014 (protocol versions) | `negotiate`: the requested version if it is `2025-06-18` or `2025-11-25`, else the newest | on the SDK, with a filter: the SDK negotiates `2024-11-05` and `2025-03-26` too, and opens the `2026-07-28` era for a request that carries its envelope. The list in `interfaces.yaml` is exactly two revisions, so processkit rewrites an unsupported `protocolVersion` of `initialize` to `2025-11-25` and removes the era envelope key from `_meta` before the SDK sees a message. See "Risks" |
| PK-MCP-066 (annotations, contract version) | manifest and `results` | kept |
| PK-MCP-023, -067, -068 (resources, prompts) | six handlers | on the SDK: `on_list_resources`, `on_read_resource`, `on_list_prompts`, `on_get_prompt`; `resources/templates/list` returns the empty list. The capabilities object of the frozen `protocol.capabilities` (`subscribe: false`) is passed explicitly, because the SDK derives a smaller one from the registered handlers |
| PK-MCP-040, -071 (request size) | `LineReader` reads at most the limit plus one byte | on the SDK: the SDK's stdio reader has no line limit, so processkit keeps `LineReader` and puts its output on the stream pair; the SDK's `stdio_server` is not used for reading |
| PK-MCP-081, -085, PK-SEC-004, -021, -022 (bounded errors, one diagnostic, `rpc-error.schema.json`) | `jsonrpc.error_response` | on the SDK: oversized and malformed lines are answered by processkit before the SDK sees them; errors raised inside the SDK chain are converted by a middleware that maps every `MCPError` and validation failure to the diagnostic form with the frozen codes. The SDK's own `-32601` and `-32602` bodies (`data` is the method name or an empty string) would otherwise reach the wire and fail the schema |
| PK-MCP-040, -071, -081 (concurrency limit, `-32000`, rejected at once) | `Scheduler.submit` | on the SDK: a middleware counts running requests and raises `MCPError(-32000)` with the diagnostic; the count includes abandoned work until it ends |
| PK-MCP-040, -071, -081 (timeout, `-32001`, request cancelled) | `Scheduler.tick` | on the SDK: the middleware wraps the call in an `anyio` deadline; the cancelled scope sets the request's `Interrupt` so the synchronous domain code stops |
| PK-MCP-041 (no shared request context) | one `Call` per request | kept: one `RequestContext` per call, as today |
| Cancellation by `notifications/cancelled` | `Scheduler.cancel` | SDK |
| Initialize gating, `ping`, unknown method | `Protocol._admit` | SDK; the error bodies are converted as above. The in-flight duplicate id rejection of `Scheduler.submit` has no SDK counterpart and moves into the middleware |
| PK-MCP-042, -092 (generation check per request, `generation` in results) | `SnapshotManager` in `core/` | kept |
| PK-MCP-088, -089 (`processkit:health`) | `ServingSession` | kept; read through `on_read_resource` |
| PK-MCP-030 to -034, -049, -050, -060 to -065, -072 to -084, -087, -090 to -091 (assembly, cache, pagination, profiles, matching) | `core/serving` | kept: no SDK code involved |
| PK-MCP-051, -075 (pinned profiles, unknown profile at start) | `mcp/serve.py` | kept |
| stdout discipline (`ANI-063`, `LOG-002`; invariant I-22) | `sys.stdout` redirected to stderr, the writer owns the real stream | on the SDK: the writer is processkit's; the SDK's `stdio_server` would also divert descriptors 0 and 1, and that is more than processkit has today. Because processkit passes explicit streams, that claim is skipped, and the existing redirect stays |
| SIGTERM, end of input, exit codes 0, 130, 143 (`cli@v1`) | `StdioServer.run`, `serve.run` | on the SDK: the main task runs under `anyio.run` in the main thread; the signal handler of the CLI still raises `KeyboardInterrupt`; the ordered shutdown (stop admitting, cancel, close the writer, join threads with a bound) moves to the `finally` of the runner. This is the part with the most risk (see below) |
| PK-SEC-005 (no network, no telemetry by default) | none imported | on the SDK: the SDK imports `opentelemetry-api`, which sends nothing without an exporter, and an HTTP client (`httpx2`) that processkit never starts. A test asserts that `processkit mcp serve --stdio` opens no socket |
| PK-SEC-023 to -027 (Origin, session header, method, header limits, rejection bodies, no-store headers) | `server/http11.py`, `server/pipeline.py`, `server/http/` | kept: they are HTTP-transport rules, and the SDK's ASGI transport can express none of the order, the codes, the connection limit, or the header timeout. The shared server keeps its `h11` layer and calls the SDK per request (below) |
| PK-SEC-024 (stateless form, no `Mcp-Session-Id`) | pipeline checks | kept; the SDK runs one exchange per POST through `serve_one` with `Connection.from_envelope`, which has no session |
| PK-MCP-071 on the shared server (limits after authentication and after `access-control@v1`) | pipeline order | kept |
| PK-SEC-011, -031 (pinned and recorded dependencies) | `uv.lock`, `docs/dependencies.md` | on the SDK: `mcp` becomes a direct runtime dependency with an exact major range, and a row in `docs/dependencies.md`; see "Dependencies" |
| PK-SEC-019, -020 (limits only from operator configuration) | `serve.limit` | kept |
| PK-PERF-001 (stdio start to briefing under 2 s) | 0.14 s to import | on the SDK: importing `mcp.server.lowlevel` and `mcp.server.runner` takes 0.47 s on this host (pydantic, starlette, uvicorn). That stays inside the objective; the measurement goes into the release evidence |

**Frozen requirements at risk.** None that makes the move impossible. Two
need care, and the owner should know about them:

1. *Protocol revisions (PK-MCP-066, `protocol.mcp_protocol_versions`).* The
   SDK serves five revisions and the frozen list has two. Without a filter,
   a client that asks for `2024-11-05` would be answered with that version
   instead of `2025-11-25` (the unit test `test_protocol_layer.py` checks
   the old answer). The filter at the entrance keeps the frozen behavior. It
   works because processkit controls the stream pair; it would not work
   with the SDK's own stdio or HTTP transport.
2. *Error bodies (PK-MCP-081).* The schema `rpc-error.schema.json` lists
   five codes, the current code also answers `-32601` for an unknown method
   (outside that enum, a behavior the acceptance tests do not check against
   the schema), and the SDK's own bodies fail the schema. The middleware
   keeps the shape for every error that processkit can cause.

**What cannot be done on the SDK, and stays processkit code.** The bounded
line reader, the envelope guard of `jsonrpc.parse` (nesting depth, member
counts, no echo of input: PK-SEC-004, PK-SEC-022), and the whole HTTP layer
of the shared server. The SDK replaces the lifecycle, the method table,
version negotiation, the cancellation notification, the scheduler threads,
and the JSON-RPC encoding. That is about 600 of the 1166 lines. This is
less than "delete the protocol code", and it is the largest part that the
frozen requirements allow.

**Dependencies.** `stdio` serving is in the base installation, so `mcp`
must be a base dependency (`[project].dependencies`), not an extra. This
reverses a documented choice: `docs/dependencies.md` says that the base
installation and `mcp serve --stdio` import none of the packages of the
extra, and an architecture test enforces it. The frozen security spec
(`dependencies.record`) asks for one row per direct runtime dependency of
`[project].dependencies`, which allows the change. `mcp` 2.3.0 adds about
eighteen packages to the base closure beyond the ones already locked
(`anyio`, `idna`, `typing-extensions` is already there, `httpx2`,
`httpcore2`, `truststore`, `mcp-types`, `pydantic`, `pydantic-core`,
`annotated-types`, `typing-inspection`, `opentelemetry-api`,
`python-multipart`, `sse-starlette`, `starlette`, `uvicorn`, `click`, and
`mcp` itself; `pywin32` on Windows). The exact count comes from `uv.lock`
and is in the final report. Each needs an entry in
`tools/release/licenses.json`, an advisory review, and a place in the bill
of materials. `installer/python-runtime.in` pins `mcp[cli]>=1.0,<2.0` for
the shipped v0 servers; it is the runtime of the v0 line, not of this
package, and it stays.

**Architecture rule.** `PK-ARCH-010` says that domain and application code
must not depend on MCP SDK types. The test
`test_no_module_imports_the_mcp_sdk_or_a_transport` is broader than the
rule: it forbids every module outside the network modules. It is narrowed
to `core/`, `adapters/`, and `cli/`; `mcp/` and `server/` are the adapters
the rule names.

**Risks.**

- Synchronous domain code runs in worker threads under an async server. The
  bridge is `anyio.to_thread.run_sync(..., abandon_on_cancel=True)` with the
  request's `Interrupt`; the shared server needs one event loop in a
  dedicated thread for `serve_one`, called from its worker threads.
- SIGTERM handling and the ordered shutdown (`ANI-064` does not ask for them,
  `ANI-063` and the acceptance tests do) are the most likely place for a
  regression.
- `mcp` 2.x is young (2.3.0 after two months), and its private modules
  (`runner`, `_methods`) are not part of the public contract. The move uses
  `Server`, `MCPError`, `Connection.from_envelope`, `serve_one`, and
  `mcp_types` only.

**Decision.** Feasible, with the filter and the middleware above. Phase 2
follows this entry; it records the result in a new entry.

## 2026-12-20 Implementation

**Scope and reader.** Rule `ANI-064`. For the product owner and the next
person who changes the server or raises the SDK major. Status: done in
this branch, pending review.

**What changed.** `src/processkit/mcp/` now runs on the SDK's lowlevel
`Server`. `protocol.py` (lifecycle, negotiation, method table) and
`scheduler.py` (threads, deadlines, cancellation) are deleted. New:
`intake.py` (size limit, envelope guard, refusals, the two filters of the
assessment), `sdk.py` (the server and its one middleware: concurrency
`-32000`, timeout `-32001`, the briefing in `initialize`, error shapes),
`admission.py` (the concurrency slot that an abandoned thread keeps),
`interrupt.py` (the cancel token). `handlers.py` holds the `on_*`
callbacks; each runs the synchronous session on a daemon thread of its own
and sets the request's token when the request ends early. `stdio.py`
drives `Server.run` over a stream pair that processkit feeds from its own
bounded reader. `endpoint.py` keeps its constructor and its `receive` and
`execute` for the shared server, whose `execute` is now one SDK exchange
(`JSONRPCDispatcher`, `Connection.from_envelope`, `serve_connection`) on an
event loop in a daemon thread, which is the SDK's own stateless HTTP path
without its ASGI transport. The domain code under `core/` is unchanged.
The pipeline of the shared server changed in four lines: it passes the
`MCP-Protocol-Version` of the request and asks the endpoint for its two
transport diagnostics.

**Decisions and deviations.**

- *The SDK's `stdio_server` is not used.* It reads a line without a bound.
  processkit's reader and writer feed the same stream pair. The SDK's
  descriptor claim (fd 0 to the null device, fd 1 to standard error) is
  therefore also absent; the existing redirect of `sys.stdout` stays.
- *The end of input.* The SDK cancels requests in flight when its input
  ends. processkit passes the end on when every admitted request has its
  answer, or after the request timeout plus one second, as before.
- *Signals.* The handler of the CLI raises `KeyboardInterrupt` in the main
  thread. Inside the event loop that exception ended a task group half way
  and printed a traceback (found by `test_shutdown.py`, in one run of
  twelve). The server now disarms the handler when it starts and watches
  the pending signal itself every 50 ms, as the old watchdog did; it stops
  writing, cancels the connection, and returns the same exit codes (143,
  130). A signal that arrives before the loop starts still raises, outside
  the loop.
- *`initialize` with missing members.* The SDK requires `capabilities`
  and `clientInfo`; the intake supplies empty ones, so a client that
  leaves them out is answered, as it was before.
- *Members that the session validates.* The SDK checks the type of
  `arguments`, `uri`, `name`, and `cursor` before a handler runs and
  answers with a generic error. The middleware keeps the raw values and
  hands the SDK a request that passes, so the diagnostics of the
  operations (`item-not-found`, `invalid-argument`) are the same as
  before.
- *The default span middleware of the SDK is removed* (PK-SEC-005).
- *`mcp` is a base dependency*, not an extra: `processkit mcp serve
  --stdio` is in the base installation. The consequence is in
  `docs/dependencies.md`: the closure of base and extra grows from 12 to
  29 packages on Linux and macOS, and `cryptography`, `h11`, and `jwt` are
  now installed without the extra. `tools/release/artifact_env.py` no
  longer requires them to be absent from the `base` variant. The extra
  `server` stays, because the shared server imports those packages
  directly.
- *`installer/python-runtime.in`* pins `mcp[cli]>=1.0,<2.0` for the
  shipped v0 servers. It is the runtime of the v0 line and is not changed.
- *An acceptance test changed.* `test_server_is_a_foreground_process_
  without_listener` failed on any `socket:` descriptor. The event loop of
  the SDK keeps an unnamed pair of connected sockets for its wake-up. The
  test now fails on an internet socket, a listening socket, and a named
  Unix socket, which is what PK-MCP-002 rules out.
- *The architecture tests* now allow the SDK in `src/processkit/mcp/` only
  and still forbid its transports and its client everywhere.

**Tests.** `tests/unit/mcp/test_scheduler.py` is replaced by
`test_stdio_server.py` (limit, timeout with the slot kept, cancellation,
lifecycle, duplicate identifiers, end of input, size, the era envelope) and
`test_sdk_protocol.py` (each supported revision is negotiated; any other
gets `2025-11-25`). `test_protocol_layer.py` covers the intake; the
process tests of `test_stdio_process.py` are unchanged, and those of
`test_shutdown.py` send complete `initialize` parameters. The results are in
the pull request.

**Compatibility and operations.** The wire behavior that the acceptance
suites check is unchanged. Differences a client can see: a request for
`2024-11-05` or `2025-03-26` is answered with `2025-11-25`, as before; the
text of the generic error for a malformed `initialize` differs. Start-up
imports the SDK, 0.47 s on the reference host in this container.

**Open.** A conformance client in the local gate (`ANI-065`) is still
missing; the SDK client of `test_stdio_process.py` is a start.
