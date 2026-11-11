# PK1-P3 — implementation plan

Step 2 of the spec-driven development cycle. Baseline, consumed
contracts, and ambiguities (E-01 to E-03, N-01 to N-26):
[`baseline.md`](baseline.md). Requirement rows:
[`traceability.md`](traceability.md). This plan writes no product code.
It builds on the architecture of [`../PK1-P2/plan.md`](../PK1-P2/plan.md)
as amended by `../PK1-P2/plan-amendments.md` ("P2 plan" below).

## 1. Result in one paragraph

`processkit mcp serve --stdio` becomes a second driving adapter,
`processkit.mcp`, beside `processkit.cli`. Both call the same core. The
core gains a serving session that holds one immutable snapshot per
generation, computes one access set per request, normalizes arguments,
matches and orders items, reports exclusions, caches assembled results,
and builds the briefing and the health report. The MCP adapter
implements JSON-RPC 2.0 and the MCP lifecycle over standard input and
output in the package, bounds every request, and renders each operation
result as a tool result. `processkit get context` calls the same
operation and prints the same `data`.

## 2. Decision: the MCP protocol is implemented in the package

Decision: `processkit.mcp` implements the stdio transport, JSON-RPC 2.0,
and the MCP methods it needs itself. The `mcp` Python SDK is not a
runtime dependency. It is added to the `dev` dependency group only, as an
independent test client.

| Criterion | In the package | `mcp` SDK as runtime dependency |
|---|---|---|
| PK-ARCH-010, PW-AGENT-011 | no SDK type exists in the package; the architecture test forbids the import | possible only by discipline; SDK models and sessions sit next to the core |
| PK-MCP-081, `rpc-error.schema.json` | the error object is built by processkit: closed shape, one diagnostic, 8192 bytes, `id` null | the SDK writes its own error objects and texts for parse errors, unknown tools, and handler exceptions; they change between SDK releases |
| `mcp.max-request-bytes` ("read at most to the limit plus one byte") | the reader stops at the limit and resynchronizes | the SDK reads whole lines without a bound before processkit sees them |
| -32000 at once, -32001 with cancel | scheduler owned by processkit | SDK task groups queue and run handlers; rejection codes are not ours |
| PK-MCP-058 (text equals RFC 8785 of `structuredContent`) | one value, two renderings, no model layer | the SDK re-serializes through its models and validates against `outputSchema` (E-03) |
| PK-MCP-066 (exactly `2025-06-18` and `2025-11-25`) | a table of two versions | the SDK negotiates a moving set of versions |
| PK-MCP-024, PW-AGENT-024 | `tools/list` is the packaged manifest, loaded once | tool definitions are derived from registered handlers |
| PK-SEC-005, P2 architecture test (no network module in the package) | no network module is imported | the SDK imports an HTTP client and server stack at import time |
| PK-SEC-011, -031, PK-ARCH-015 | no new runtime dependency; `docs/dependencies.md` unchanged | about twenty transitive packages, some compiled, each to be reviewed |
| PK-PERF-001 (start under 2 s) | standard library imports only | import time of the SDK and its model library |
| PK1-P5 (stateless Streamable HTTP, POST only, no sessions) | the same endpoint object answers one message per call | the SDK HTTP transport is session-oriented |

Cost of the decision: processkit owns protocol conformance. Scope is
small: `initialize`, `notifications/initialized`, `ping`, `tools/list`,
`tools/call`, `resources/list`, `resources/read`,
`resources/templates/list`, `prompts/list`, `prompts/get`,
`notifications/cancelled`. No sampling, elicitation, roots,
subscriptions, progress, or logging capability exists in the contract.

Mitigation: three independent checks. (1) Golden transcripts of raw
JSON-RPC lines per protocol version in `tests/unit/mcp/`. (2) Component
tests that drive the real process with the SDK's client
(`tests/component/mcp/`); they are skipped with a recorded reason only
if the development dependency cannot be installed. (3) The acceptance
track's own client. The architecture test fails when any module under
`src/` imports `mcp`.

## 3. Assumptions about the P2 code, to re-check when it lands

WP3-01 starts with this check and records each result in the
development note. A difference is reported to the integration owner
before dependent work starts.

| # | Assumption | Used by |
|---|---|---|
| A-01 | `OperationResult` carries `data`, `diagnostics`, `revision`, `generation`; requests are frozen dataclasses with `None` for an absent argument | WP3-06, WP3-10 |
| A-02 | `core/serving/listing.py` exposes the cache-key preimage, the argument digest, and the cursor codec as functions; absent arguments are omitted (N-05) | WP3-03, WP3-05, WP3-06 |
| A-03 | `AccessPolicy.access_set(items)` returns a set with a test per verb (`get`, `list`) and the digest of `access-control@v1` `access_set.digest`; whether invalid items are members (N-21) | WP3-01, WP3-04 |
| A-04 | `core/repository/revision.py` computes revision and generation from a loaded item set; which files enter the generation (N-16) | WP3-02 |
| A-05 | loading and validation are callable as one function that returns an immutable item set, statuses, and diagnostics, safe to read from several threads | WP3-02 |
| A-06 | `_data/diagnostics.json` holds all ten `mcp-context-serving.*` codes with category, scope, severity; the three log events have a registry | WP3-01 |
| A-07 | configuration exposes `profiles`, `briefing.budget-bytes` (range checked), the four `mcp.*` limits (range checked), and `mcp.group-profiles`; N-21 code as amended | WP3-01, WP3-07, WP3-11 |
| A-08 | the parser accepts the full grammar of `get context` and `mcp serve`; `mcp serve -o` is a usage error; nothing is written to standard output for `mcp serve` errors (F-07) | WP3-12 |
| A-09 | a `Context` can be derived per request with its own `Interrupt` and correlation identifier; log record creation is safe from several threads | WP3-01, WP3-11 |
| A-10 | `kernel/jcs.py` rejects floats (N-20) | WP3-01 |
| A-11 | `describe` returns `withinPin` null; `list` returns `excluded` `{"items": []}` and applies no pin | WP3-05 |
| A-12 | `status.source.path` of a Skill (N-23) | WP3-04 |
| A-13 | which diagnostics a read operation attaches for invalid items (N-24) | WP3-04, WP3-10 |
| A-14 | form of `tests/unit/test_architecture.py` (deny list per package); `threading` is allowed in the core | WP3-01 |
| A-15 | `_data/release.json` holds the protocol versions and the tool contract version that `version` reports | WP3-01, WP3-09 |
| A-16 | the text renderer has a slot per command for the `get context` projection | WP3-12 |
| A-17 | codes of root selection failures (health check `working-copy`, N-11) | WP3-08 |
| A-18 | owner decisions on the P2 items E-01, E-02, N-03, N-21 since the amendments | WP3-01 |

## 4. Architecture

### 4.1 Layers

```text
processkit.cli      argv, envelope, exit code        (P2; get context added)
processkit.mcp      stdio framing, JSON-RPC, MCP lifecycle, scheduler,
        |           tool/resource/prompt handlers, result rendering
        v
processkit.core.serving.session    one entry for serving requests
        |  snapshot -> access set -> arguments -> operation -> cache
processkit.core.operations         use cases (P2 plus get_context, ...)
processkit.core.ports              Protocols
        ^
processkit.adapters                P2 adapters plus probe, pin
```

Rules added to the architecture test:

- `processkit.mcp` imports `processkit.core` and nothing from
  `processkit.cli`; `processkit.cli.main` imports `processkit.mcp.serve`
  only to start the server. `processkit.core` imports neither.
- No module under `src/` imports `mcp`, `anyio`, `asyncio` transports,
  `socket`, `http`, `urllib.request`, or `ssl`.
- `threading` and `sys` streams are used only in `processkit.mcp` (and
  the P2 composition root); the core stays free of I/O.
- Only `core/writes/pipeline.py` calls `write_atomic` (P2 I-11); no
  module reachable from `processkit.mcp` imports `core/writes`.

### 4.2 New and changed files

```text
src/processkit/
  core/
    ports.py                 # changed: Principal, PinPolicy,
                             #   WorkingCopyProbe, Timer; AccessPolicy
                             #   takes the principal
    kernel/jcs.py            # changed: RFC 8785 numbers (N-20)
    operations/
      context.py             # changed: per-request derivation (A-09)
      get_context.py         # new use case
      briefing.py  health.py  resources.py  prompts.py   # new use cases
      describe.py            # changed: withinPin
      unavailable.py         # changed: get context, mcp serve --stdio
                             #   removed from the stub list
    serving/
      snapshot.py            # Snapshot, SnapshotManager
      session.py             # ServingSession, RequestContext
      arguments.py           # argument check, normalization
      profiles.py            # known profiles, within, filter, pin
      matching.py            # words, bases, selection, order
      assembly.py            # get_context data, excluded report
      cache.py               # ResultCache, key
      briefing.py            # three forms, budget
      health.py              # five checks, state
      catalog.py             # resources and prompts: list, read
      listing.py             # changed: pin, excluded, paging of both
  adapters/
    probe_local.py           # WorkingCopyProbe
    pin_static.py            # PinPolicy for --profile
    clock_system.py          # changed: Timer
    access_local.py          # changed: principal parameter
    upstreams_none.py        # changed: health answers (N-11)
  mcp/
    jsonrpc.py               # message model, error objects (pure)
    framing.py               # bounded line reader, line writer
    manifest.py              # tool definitions, server info
    protocol.py              # lifecycle, versions, method table
    results.py               # tool result, rpc error rendering
    handlers.py              # tools, resources, prompts, ping
    scheduler.py             # concurrency, timeout, cancel
    endpoint.py              # McpEndpoint: one message in, one out
    stdio.py                 # StdioServer: run loop, shutdown
    serve.py                 # composition root of mcp serve --stdio
  cli/
    table.py  requests.py  main.py  render/text.py   # changed
  _data/mcp-tools.json       # generated
ontology/source/mcp-tools.json           # hand-written source
tools/gen/mcp_tools.py                   # generator module
tools/perf/corpus.py  tools/perf/mcp_smoke.py
docs/reference/mcp-tools.md  docs/reference/mcp-server.md   # generated
tests/unit/serving/  tests/unit/mcp/
tests/component/mcp/  tests/component/snapshot/
tests/conformance/mcp/
tests/fakes/             # changed: fakes of the new ports
```

### 4.3 Ports

| Port | Operations | Adapter in this cycle | Later phase |
|---|---|---|---|
| `Principal` (value) | `user`, `groups`, `authenticator`; shape of `access-control@v1` `principal.schema.json` | built from `Identity.login_name()` with authenticator `local` | P5 authenticators create it per request |
| `AccessPolicy` (changed) | `access_set(principal, items) -> AccessSet` with `may(verb, kind, namespace, name)` and `digest` | `access_local.py` ignores the principal (PK-ACC-046) | P5 evaluates Roles and Bindings and reads the clock once |
| `PinPolicy` (new) | `pinned_profiles(principal) -> sorted tuple`, empty when nothing is pinned | `pin_static.py`: the `--profile` set for every principal; the CLI uses an empty one | P5 adds `mcp.group-profiles` |
| `WorkingCopyProbe` (new) | `token(root, paths) -> opaque comparable value` from file metadata and Git state, without reading content | `probe_local.py` | P4 adds the upstream cache directory to `paths` |
| `Timer` (new) | `monotonic() -> seconds` | `clock_system.py` | — |
| `Upstreams` (changed) | adds `health() -> outcomes of lock and upstreams-fetched` | `upstreams_none.py` (N-11) | P4 real evaluation |
| `Interrupt` (P2) | `requested()` | one cancel token per MCP request | — |

The principal and the pin reach the core only through
`ServingSession.request(principal)`. A transport never passes an access
decision, a role, or a profile through tool arguments (PW-AGENT-040).

### 4.4 Serving session (core)

```text
ServingSession(ports, configuration, limits, release, pin_policy)
  request(principal, correlation_id, interrupt) -> RequestContext
      1. snapshot = SnapshotManager.current()        (PK-MCP-092)
      2. access = AccessPolicy.access_set(principal, snapshot.items)
      3. pinned = PinPolicy.pinned_profiles(principal)
  call(rc, tool, arguments) -> OperationResult        six tools
  briefing(rc) -> str
  health(rc) -> report
  resources_list(rc, cursor) / resource_read(rc, uri)
  prompts_list(rc, cursor) / prompt_get(rc, name)
```

`call` runs: argument check (E-01) → normalization (PK-MCP-078) → cache
lookup for `get_context` and `list` → operation → cache store → log
event. The operation receives the `RequestContext`; it never reads the
session, the clock, or another request's state. `RequestContext` is
frozen: snapshot, access set, pinned set, correlation identifier,
interrupt.

`Snapshot` is immutable: root, revision object, generation, project
configuration digest, lock digest (null before P4), item set with
statuses and diagnostics, known profiles, internal source digest (N-16),
probe token. `SnapshotManager.current()` compares the probe token under
a lock; on a difference it loads a new snapshot (single flight), repeats
the load at most twice if the token moves during it, and keeps the old
result cache only if generation and source digest are both unchanged.
A request holds its snapshot reference until it ends.

### 4.5 Matching and assembly (core)

`matching.py` is pure and takes `(items, access set, F, pinned, task
words, paths, kinds)`:

1. keep items the caller may read with the verb of the operation
   (`get` for `get_context`, PK-MCP-091);
2. compute the filter F (PK-MCP-076) and the unpinned filter F′ (the
   caller's profiles, or null);
3. compute bases under F (PK-MCP-082) per `matching.bases`;
4. entries: readable, requested kind, within F, at least one basis;
5. exclusions per N-04; `excluded.pinned` exactly while a pin exists;
6. order by tier of the most shared basis, kind, namespace, name, by
   code point; bases ordered by tier, then value.

`assembly.py` turns entries into `context-result.schema.json` data with
the P2 views and `listStatus`, adds `cacheKey`, `level`, and
`profileFilter`. No score, weight, or lexical signal exists in the
module (PK-MCP-034).

### 4.6 Briefing (core)

`briefing.py` is a pure function of `(snapshot, access set, pinned set,
budget)`. It builds the full form; if its UTF-8 size exceeds the budget
it builds the summarized form; if that exceeds the budget it returns the
fallback form and a flag that makes the caller log
`mcp-context-serving.briefing-over-budget`. Rules need verb `get`, index
entries verb `list` (`access-control@v1` `operation_declarations`).
Text is neutralized per N-08. Layout per `briefing.format` and N-07.

### 4.7 Health (core)

`health.py` evaluates the five checks in order on the current snapshot
state and returns the report of `health-report.schema.json`. The first
failed or unavailable blocking check makes every later check
`unavailable`. `code` is the code of the first diagnostic of the failed
check. The report is built from check outcomes only; it has no access to
item names or counts.

### 4.8 MCP adapter

```text
stdin --framing--> jsonrpc --protocol--> scheduler --handlers--> session
stdout <--framing-- results <-----------------------------------'
```

- `framing.py`: reads standard input as bytes, one message per line;
  reads at most `mcp.max-request-bytes` + 1 bytes of a line, then
  discards to the line end and yields an oversize marker; writes one
  line per message under a lock, UTF-8, `\n`, flushed.
- `jsonrpc.py`: parses with the bounded JSON reader of P2 (depth,
  members, string limits); classifies request, notification, response,
  invalid; builds error objects.
- `protocol.py`: states `new`, `initializing`, `ready`, `closed`;
  version table `2025-06-18`, `2025-11-25`; capabilities and server
  info of `interfaces.yaml` `protocol`; method table.
- `manifest.py`: reads `_data/mcp-tools.json` once at start; checks six
  unique names; `tools/list` returns it unchanged for the life of the
  process.
- `handlers.py`: maps `tools/call` to `session.call`; an unknown tool
  name is -32602 `mcp-context-serving.unknown-tool`; `arguments` are
  passed as given, never pre-validated in the adapter (E-01).
- `results.py`: tool result = `structuredContent` (the document of
  `tool-result.schema.json`), one text item with its RFC 8785 form,
  `isError` true exactly when a diagnostic has severity `error`; rpc
  error = shape of E-02, size-checked at 8192 bytes.
- `scheduler.py`: admission against `mcp.max-concurrent-requests`,
  one thread per admitted request, deadline from
  `mcp.request-timeout-seconds` by `Timer`, cancel token, at most one
  response per request id.
- `endpoint.py`: `McpEndpoint.handle(message bytes, principal) ->
  response bytes or None`. It is the unit P5 calls per HTTP request.
- `stdio.py`: run loop; ends at end of input or on SIGTERM or SIGINT
  (N-25); exit code 0.
- `serve.py`: root selection, configuration, logging sink, pin check
  (PK-MCP-075), wiring; refuses to start per N-10.

Method table:

| Method | Answer |
|---|---|
| `initialize` | protocol version, capabilities, `serverInfo`, `instructions` = briefing |
| `notifications/initialized`, other notifications | none |
| `ping` | `{}` |
| `tools/list` | the six tools: `name`, `description`, `inputSchema`, `outputSchema`, `annotations` |
| `tools/call` | tool result, or -32602 for an unknown tool or invalid `params` |
| `resources/list` | page of resources and `nextCursor` (N-12) |
| `resources/read` | one content item `application/json`; health for `processkit:health` |
| `resources/templates/list` | empty list |
| `prompts/list`, `prompts/get` | PK-MCP-068 (N-13) |
| `notifications/cancelled` | cancels the request |
| anything else | -32601 (E-02) |

## 5. Cross-cutting invariants

P2 invariants I-01 to I-13 stay in force. This cycle adds:

**I-14 One request, one snapshot, one access set.** A request reads
content only through its `RequestContext`. A result names exactly one
generation. No module-level mutable state exists in `core/serving`
except the session's snapshot reference and cache, both behind locks.

**I-15 Closed assembly inputs.** A tool result is a function of the
release, the snapshot, the access set, and the normalized arguments
including `pinnedProfiles`. Clock, environment, process identity,
request order, thread, and cache state are not inputs. A test runs
every tool with the cache disabled and enabled and compares bytes.

**I-16 One value, two renderings.** `structuredContent`, the text item,
and the CLI `data` come from the same Python value. The text item is
`jcs(value)`. The CLI prints `data` with its own writer; equality is of
parsed values, and of `jcs` bytes in the equivalence suite.

**I-17 Cache key and cache identity.** `cacheKey` is exactly
`sha256:` + hex of SHA-256 over the RFC 8785 preimage `{apiVersion,
release, tool, arguments, generation, accessSetDigest}`, computed by the
one P2 function. The cache index is `(cacheKey, source digest)`. A
cached value is the complete operation result. Entries of an old
generation are dropped. Bounds: 256 entries and 64 MiB (constants).
Cache state never reaches a result.

**I-18 Filter order.** Access, then pin, then caller profiles, then
matching, then ordering, then exclusion report, then paging. Nothing is
counted, ordered, or truncated before the access filter (PK-ACC-023,
PK-MCP-054).

**I-19 Read-only and offline.** The serving session and the MCP adapter
write no file and open no connection. The `FileSystem` given to
`serve.py` and to `get context` is wrapped so that every write method
raises. The tool manifest comes from release data only; content cannot
add, rename, or alter a tool, resource template, annotation, or
capability.

**I-20 Bounds.** Message bytes, JSON depth and sizes, concurrent
requests, request time, list limit, rpc error 8192 bytes, diagnostic
4096 bytes, briefing budget. Every bound is checked before the work it
protects. No value disables a bound. A bound violation never ends the
server.

**I-21 Redaction and silence.** Log records carry `event`, `tool`,
`cacheKey`, `correlationId`, a limit key and value, and a duration; never
argument values, draft content, task text, or item content. Every
string in a log record and in an rpc error message passes the
`Redactor`.

**I-22 Standard output is the protocol.** In `mcp serve --stdio`
standard output carries only JSON-RPC messages, one per line. Logs and
text diagnostics go to standard error or the file sink. `serve.py`
takes the binary standard output for the writer and rebinds the text
stream to standard error.

**I-23 Diagnostics are made in one place.** The adapter creates only
the transport diagnostics (`request-too-large`, `concurrency-limit`,
`request-timeout`, `unknown-tool`, `security.malformed-input`, and the
E-02 cases), all through `DiagnosticCatalog.make`. Every other
diagnostic comes from the operation, so CLI and MCP report the same
codes.

**I-24 Briefing determinism.** The briefing depends only on snapshot,
access set, pinned set, and budget; LF line endings, one LF at the end.

## 6. Work packages

MECE rule as in the P2 plan: every in-scope row of `traceability.md` and
every file has one owning work package. A work package is done when its
tests, written first, pass and the gate passes.

The gate:

```sh
uv run ruff format --check src tools tests/unit tests/component \
  tests/conformance
uv run ruff check src tools tests/unit tests/component tests/conformance
uv run pytest tests/unit tests/component tests/conformance -q
uv run python tools/generate.py --check
uv lock --check
```

The implementation track never reads, lists, or runs `tests/acceptance`.

### Wave 0 — landing check and shared contracts

#### WP3-01 Landing check, ports, catalogs, tool manifest

- Requirements: PK-MCP-024, PK-MCP-048, PK-SEC-011, PK-SEC-031. Also
  PK-ARCH-010, -013, PW-AGENT-011, -022, -023, -024.
- Files: `core/ports.py`, `core/operations/context.py`,
  `core/kernel/jcs.py`, `adapters/clock_system.py`,
  `adapters/access_local.py`, `tests/fakes/` (new ports),
  `tests/unit/test_architecture.py`, `ontology/source/mcp-tools.json`,
  `ontology/source/diagnostics.json` (only if A-06 fails),
  `tools/gen/mcp_tools.py`, `src/processkit/_data/mcp-tools.json`,
  `docs/reference/mcp-tools.md`, `pyproject.toml` (`dev` group: the
  `mcp` SDK as test client), `uv.lock`.
- Work: run the check of section 3 and record it. Write the manifest
  source: per tool `name`, `description` (N-02), `inputSchema` as a
  reference to `tool-inputs.schema.json#/$defs/<tool>`, `outputSchema`
  as a reference to `tool-result.schema.json` (E-03), the four
  annotations. The generator resolves the references to the frozen
  schema values and fails on a duplicate or unknown name.
- Tests first: architecture rules of section 4.1, each with a failing
  sample; the manifest has exactly six tools whose input schemas equal
  the frozen `$defs` and whose output schema equals the frozen schema;
  generator drift on an edited description; the catalog has every
  `mcp-context-serving.*` code with evidence keys and `nextAction`
  (N-03); RFC 8785 number vectors (appendix B of the RFC), integers
  beyond 2^53, `-0`, rejection of NaN and infinity; a fake
  `AccessPolicy` that hides items; `Principal` validates against
  `principal.schema.json`.
- Validation: the gate; `git status --porcelain` empty after
  `tools/generate.py`; `docs/dependencies.md` unchanged.

### Wave 1 — independent building blocks

File-disjoint; may run in parallel within the execution budget.

#### WP3-02 Snapshot and generations

- Requirements: PK-MCP-042, PK-MCP-092, PK-STORE-003.
- Files: `core/serving/snapshot.py`, `adapters/probe_local.py`,
  `core/repository/revision.py` (only if A-04 requires a source digest
  hook).
- Tests first (`tests/unit/serving/test_snapshot.py`, fakes): equal
  content gives an equal generation in a new manager; each of these
  gives a new generation: item edit, item add, item removal, commit,
  `processkit.toml` edit, lock file appearing; a touched file keeps the
  generation and the cache; an unparsable file edited keeps the
  generation and changes the source digest; a change during a load
  causes a reload; a request that started before a change keeps its
  snapshot; two threads asking at once cause one load.
  `tests/component/snapshot/` with a real Git repository: edit, stage,
  commit, checkout, same-size edit within one second, removal of the
  working copy, removal of `.processkit/`; the probe starts no `git`
  process when nothing changed; `.git` is byte-identical afterwards.

#### WP3-03 Arguments, normalization, profiles

- Requirements: PK-MCP-053, -056, -061, -074, -075, -076, -078, -090;
  PK-CONT-019.
- Files: `core/serving/arguments.py`, `core/serving/profiles.py`.
- Tests first (`test_arguments.py`, `test_profiles.py`): every row of
  `normalization`: `"  Ticket NEW a triage!"` and `"triage a new
  ticket"` normalize equal; NFC and casefold cases; duplicate and
  unsorted profiles; paths with `.`, empty segments, trailing `/`,
  `..`, `\`, NUL, absolute, empty result; kinds order and `Role`;
  defaults of `level`, `excluded`, `limit`; `pinnedProfiles` always
  present. E-01 table: one case per argument and failure with the
  expected code and `evidence.argument`; unknown argument; wrong type;
  `task` of 4097 characters; 65 profiles. `get` level rules of
  PK-MCP-061. `within`: no applicability, `*`, shared profile, none.
  Filter F: no pin and no argument is null; pin only; intersection;
  empty intersection with the warning `profiles-outside-pin`; unknown
  profile fails; pin reference digest equals SHA-256 of
  `jcs(["service"])`.

#### WP3-09 Protocol layer

- Requirements: PK-MCP-058, -066, -081; PK-SEC-004, -021, -022.
- Files: `mcp/jsonrpc.py`, `mcp/framing.py`, `mcp/protocol.py`,
  `mcp/results.py`, `mcp/manifest.py`.
- Tests first (`tests/unit/mcp/`): framing: a line of limit, limit + 1,
  and 100 MiB (generated lazily) gives one `request-too-large` with
  `id` null and the next line is served; no more than limit + 1 bytes
  are held; invalid UTF-8; empty line; end of input mid-line. JSON-RPC:
  unparsable text is -32700 `security.malformed-input`; array, number,
  missing `jsonrpc`, missing `method`, `id` of a wrong type; deep
  nesting stops at the parser limit with one diagnostic. Every error
  object validates against `rpc-error.schema.json` where its code is in
  the enum, is at most 8192 bytes with a 1 MiB fact, and contains no
  16-byte run of the request. Lifecycle: both versions accepted and
  echoed; another version answered with `2025-11-25`; capabilities and
  `serverInfo` equal `interfaces.yaml` `protocol`; request before
  `initialize`; second `initialize`; `ping`; unknown method; unknown
  notification. Tool result rendering: text equals `jcs`
  (`structuredContent`); `isError` for error, warning-only, and no
  diagnostics; the document validates against
  `tool-result.schema.json`.

### Wave 2 — serving logic

#### WP3-04 Matching and assembly

- Requirements: PK-PROD-006, -007; PK-MCP-020, -030, -031, -034, -044,
  -045, -052, -054, -060, -072, -073, -082, -083, -084, -087, -091;
  PK-CONT-004.
- Files: `core/serving/matching.py`, `core/serving/assembly.py`,
  `core/operations/get_context.py`.
- Tests first (`test_matching.py`, `test_assembly.py`; the governed
  project of `journeys.md` as an in-memory repository in
  `tests/fakes/repos.py`): the entries, bases, order, and exclusions of
  journey 1; each basis alone; label value words; a trigger that is not
  a word subset; path equal and path prefix, upstream item never by
  path; `*` basis; tier order with an item that has several bases;
  namespace and name order by code point with non-ASCII names; entries
  validate against `context-result.schema.json`, level 0 and 1;
  `get_context()` without arguments; journey 8 step 3 values under a
  pin; the N-04 corner; a restricting fake access set: a hidden item is
  absent from entries, exclusions, and `pinned.count`, and the result
  equals that of a repository without the item; a pin never reveals a
  hidden item; a property test over shuffled input order and repeated
  runs gives identical bytes; a crafted task with near-miss words
  (stem, substring, synonym) matches nothing.

#### WP3-05 Listing under a pin, resources, prompts

- Requirements: PK-MCP-023, -049, -050, -062, -063, -065, -067, -068.
- Files: `core/serving/listing.py`, `core/serving/catalog.py`,
  `core/operations/describe.py`, `core/operations/resources.py`,
  `core/operations/prompts.py`.
- Tests first (`test_listing_pin.py`, `test_catalog.py`): P2 listing
  tests still pass; under a pin: items within the pin only,
  `excluded.pinned.count` over all pages, `listed` false; with
  `excluded` true the pin-excluded entries are paged in one order with
  the items and count against `limit` (journey 8: limit 2); journey 7:
  250 items, pages of 50, limits 7 and 9 mixed, cursor of another kind,
  cursor `abc`, stale cursor, limit 0 and 201; `mcp.list-max-items` 20
  makes the default 20. Resources: content equals `get` level 1 data in
  `jcs` form; namespace `root`; order and pages (N-12); unreadable
  equals missing. Prompts: names in both reference forms, no arguments,
  description is `spec.summary`, message text equals the resource
  content. `describe`: `withinPin` true, false, null.

#### WP3-08 Health

- Requirements: PK-MCP-046, -047, -088, -089.
- Files: `core/serving/health.py`, `core/operations/health.py`,
  `adapters/upstreams_none.py`.
- Tests first (`test_health.py`): variants a, c, d of journey 10 and the
  N-11 upstream case; each check failing alone; unavailable never
  counts as passed; state table; order of the five checks; the report
  validates against `health-report.schema.json`; a repository with
  marker names and 37 items gives a report that contains neither a
  marker nor the number.

### Wave 3 — session and briefing

#### WP3-06 Serving session and result cache

- Requirements: PK-MCP-032, -033, -079, -080, -086.
- Files: `core/serving/session.py`, `core/serving/cache.py`.
- Tests first (`test_session.py`, `test_cache.py`): journey 2: three
  equal calls give identical bytes, one `cache-miss` then two
  `cache-hit` records with `tool` and `cacheKey`; each single input
  change (content, access set, each argument, pin) gives a new key and
  a fresh result; a new session gives the same bytes; the preimage is
  recomputed in the test from file digests and equals the key
  (PK-MCP-079); `get`, `explain`, `validate`, `ontology` are not
  cached; cache disabled equals cache enabled for every tool (I-15);
  the fake clock advanced by a year changes nothing; one access set per
  request (the fake policy is called once); entry and byte bounds
  evict; an old generation's entries are gone; concurrent equal calls
  give equal bytes.

#### WP3-07 Briefing

- Requirements: PK-PROD-008, -014; PK-MCP-010, -011, -012, -055, -069,
  -070; PK-STD-005.
- Files: `core/serving/briefing.py`, `core/operations/briefing.py`.
- Tests first (`test_briefing.py`): golden text of journey 1 (full form,
  `Revision:` with and without `(uncommitted)` and `none`); golden text
  under the pin of journey 8 with the `Pinned profiles:` line; a rule
  with `profiles` outside the pin is left out; empty sections print
  `(none)`; journey 5: 200 skills and a budget between the two forms
  gives the summarized form with kind and label lines; budget 4096
  with 5000 bytes of rules gives the fallback and the over-budget flag;
  size is at most the budget for the first two forms; byte identity
  over repeated calls and shuffled input; multi-byte text counted in
  bytes; N-08 line-break injection cannot create a heading; a hidden
  item is absent from rules, index, and counts; invalid items absent.

### Wave 4 — adapter integration

#### WP3-10 Handlers and equivalence of results

- Requirements: PK-MCP-003, -021, -022, -059, -064, -085;
  PK-SEC-002; PK-MODEL-045, -057, -061, -062; PK-CONT-012, -022.
- Files: `mcp/handlers.py`, `mcp/endpoint.py`.
- Tests first (`test_handlers.py`, `test_endpoint.py`; endpoint driven
  in process with fakes): `tools/list` equals the manifest with any
  repository content, including a Standard named `write_file`; each
  tool returns the operation's `data` and diagnostics unchanged;
  `validate` with a valid, an invalid, an oversized, and a malformed
  draft writes nothing (write-refusing filesystem) and reports the P2
  codes; unknown tool; `arguments` missing or not an object;
  `resources/read` of an item, of `processkit:health`, of a missing and
  of a malformed URI; prompts; every served entry carries kind and
  `status.provenance`; E-03 measurement: the SDK client calls each tool
  and the outcome is recorded.

#### WP3-11 Scheduler and limits

- Requirements: PK-MCP-040, -041, -071; PK-SEC-017, -019, -020.
- Files: `mcp/scheduler.py`.
- Tests first (`test_scheduler.py`, fake `Timer`, blocking fake
  operations): with a limit of 2, a third request is rejected at once
  with -32000 and is served after one ends; a request past the
  deadline gets -32001, its cancel flag is set, and a late result is
  dropped; `notifications/cancelled` stops a request; one response per
  id; interleaved requests with distinct diagnostics never see each
  other's data; limits come from the operator configuration object
  only (no option, no environment variable); the server answers after
  each rejection.

#### WP3-12 Serve command and `get context`

- Requirements: PK-MCP-001, -002, -043, -051, -077; PK-CLI-007, -040,
  -041; PK-PROD-005. Needs WP3-10 and WP3-11.
- Files: `mcp/stdio.py`, `mcp/serve.py`, `adapters/pin_static.py`,
  `cli/table.py`, `cli/requests.py`, `cli/main.py`,
  `cli/render/text.py`, `core/operations/unavailable.py`.
- Tests first (`tests/component/mcp/`, real process, temporary Git
  repository, clean environment): session over pipes with raw lines
  and with the SDK client on both protocol versions; `--profile
  marketing` exits 2 with `unknown-profile` on standard error and
  nothing on standard output; `--profile service` twice gives one
  sorted pin; an operator file with `mcp.group-profiles` changes
  nothing; standard output holds only JSON lines while the log level is
  `debug`; end of input ends the process with code 0 and no child
  remains; SIGTERM; start refusals of N-10. `tests/component/cli/`:
  `get context` with every option maps per `mcp_mapping`; omitted
  options are omitted; envelope `command` is `get context`; `data` and
  diagnostics equal the MCP result for the same arguments; `--http`
  still answers with the P2 stub.

### Wave 5 — conformance and closure

#### WP3-13 Conformance, security negatives, performance smoke, evidence

- Requirements: PK-PROD-004, -022, -023, -025; PK-SEC-001, -003, -005,
  -012, -015; PK-CLI-001; PK-PERF-001, -002, -004. Also PK-TEST-004,
  -005, -007.
- Files: `tests/conformance/mcp/**`, `tools/perf/corpus.py`,
  `tools/perf/mcp_smoke.py`, `docs/reference/mcp-server.md`,
  `README.md` (MCP section), `CHANGELOG.md`,
  `dev-notes/PK1-P3-mcp-context-serving.md`.
- Tests: equivalence suite: for every `mcp_mapping` entry and a table
  of valid and invalid inputs, CLI `data` and diagnostics equal the MCP
  result (`jcs` bytes); discovery equals the packaged manifest. Absence
  checks over a full session: no file created or changed (tree digest
  and `git status --porcelain`), nothing under `.processkit/`, no
  process started except `git`. No-network test: the server and `get
  context` run with socket creation patched to fail. Injection content
  of security journey 4 changes neither `tools/list`, capabilities,
  nor `config view`; a skill script is returned as content and no
  marker file exists; path traversal and symlink sections over `get`
  return no outside content. Discovery responses with a seeded secret
  in operator configuration contain no credential value. The stub list
  no longer contains `get context` and `mcp serve --stdio`.
- Performance smoke (not a gate): corpus of `performance.method`
  without upstreams, seed recorded; start to briefing, cached and
  uncached `get_context`; p50, p95, maximum in the development note.
- Closure: checkpoint C5; development note with section 3 results, the
  defaults applied, and the E-03 measurement; hand over to the
  independent conformance review.

## 7. Dependency graph and integration checkpoints

```text
W0  WP3-01
W1  WP3-02   WP3-03   WP3-09            (each needs W0 only)
W2  WP3-04 (needs 03)   WP3-05 (needs 03)   WP3-08 (needs 02)
W3  WP3-06 (needs 02, 04, 05)   WP3-07 (needs 02, 03)
W4  WP3-10 (needs 06, 07, 08, 09)   WP3-11 (needs 09)
    WP3-12 (needs 10, 11)
W5  WP3-13 (needs everything)
```

| Checkpoint | After | Must hold | Integration owner does |
|---|---|---|---|
| C0 | wave 0 | the gate; section 3 recorded; manifest generated; N-02 texts ready | decides differences found by the landing check; signs off N-02; confirms E-01 to E-03 route |
| C1 | wave 1 | the gate; golden protocol transcripts on both versions | — |
| C2 | wave 2 | the gate; journey 1 values reproduced on fakes | — |
| C3 | wave 3 | the gate; journey 2 and journey 5 values reproduced on fakes | — |
| C4 | wave 4 | the gate; a manual stdio session returns the briefing and `get_context`; E-03 measurement reported | merges both tracks on the phase branch, runs `tests/acceptance`, classifies failures, returns implementation defects in contract terms |
| C5 | wave 5 | the gate; evidence list of `baseline.md` section 7 | runs the acceptance loop until green; starts the conformance review |

Rollback: one commit per work package on the phase branch
(Conventional Commits, for example `feat(mcp): add the protocol
layer`). The changed P2 files are listed in section 4.2 and each has one
owning work package, so a revert of one commit is safe. No persistent
state and no migration exist. The frozen `spec/` tree is never part of a
commit. A specification defect is recorded with its reference and
reported to the integration owner; affected work stops (§7).

## 8. Agents, ownership, models

- Integration owner: the primary session. It does not implement. It
  alone sees both tracks and runs `tests/acceptance` from checkpoint C4
  on.
- Implementation track: one implementing agent for all waves, because
  the serving session, the argument rules, and the adapter share one
  model. Waves 1 and 2 are file-disjoint and may use sub-agents. The
  execution budget counts both tracks: while the acceptance track runs,
  at most two implementation sub-agents work at once.
- Acceptance track: owns `tests/acceptance/**`, including its MCP test
  client; it does not read the phase branch.
- Model class: deep reasoning for WP3-02, WP3-04, WP3-06, WP3-09, and
  WP3-11 (concurrency, determinism, protocol errors); a cost-efficient
  class for the manifest and catalog transcription in WP3-01, fixtures,
  reference pages, and the corpus generator.
- Reviewer: the designated plan reviewer before approval (§4) and the
  independent conformance reviewer after wave 5 (§8), two rounds each
  at most.
- Frozen shared interfaces after C0: `core/ports.py`, `RequestContext`,
  `ServingSession` method signatures, `_data/mcp-tools.json`, the
  invariants of section 5.

## 9. Later phases

| Later need | What exists after this cycle | What the phase adds |
|---|---|---|
| Upstreams (P4) | `Snapshot.lock_digest`, `Upstreams.health()`, probe paths, known profiles as a snapshot member | real values behind the same members |
| Shared server (P5) | `McpEndpoint.handle(bytes, principal)`, `Principal`, `AccessPolicy` with a principal, `PinPolicy`, the scheduler | HTTP transport, authenticators, group pins, HTTP statuses, `/healthz` from `session.health` |
| Release (P8) | corpus generator and measurement script | reference-host run and evidence |

## 10. Risks

| Risk | Consequence | Mitigation |
|---|---|---|
| P2 code differs from section 3 | rework in waves 1 to 3 | landing check first; shared contracts frozen only at C0 |
| E-03: clients reject results | release journey 5 fails with a real harness | measured in WP3-10; stop and decide under §7 |
| Own protocol implementation misses a rule of a protocol version | interoperability defect | three independent clients (section 2); the method table is small; the 2025-11-25 text is checked in WP3-09 |
| Metadata fingerprint misses a same-size edit on a coarse timestamp | stale result, breaks PK-MCP-042 | two-second re-read window (N-17); component test with a same-second edit; fallback is to hash every file per request |
| Threads and cancellation | a timed-out request keeps running | cancel token checked per file and per item; abandoned work counts against the limit; results dropped by request id |
| Start time with 500 items | PK-PERF-001 missed | measured at C5; first snapshot loads at `initialize`; a validation cache under `.processkit/` is a later option, not planned |
| Level-1 `get_context` of many items is large | slow harness, large cache entries | byte bound of the cache; size reported (N-19) |
| Changing P2 files (`listing.py`, `ports.py`, `describe.py`) | P2 tests break | P2 tests are part of the gate; one owner per changed file |
| Diagnostics of invalid items set `isError` on every result of a degraded repository | agents treat a usable result as failed | recorded under N-24; decided at C0 from the P2 behavior |
| Development dependency cannot be installed | no SDK client check | transcripts and the acceptance client remain; the skip is recorded |

## 11. Unknowns

- Whether the reference client rejects results because of E-03.
- The exact differences between protocol versions `2025-06-18` and
  `2025-11-25` for the methods of section 4.8; the plan assumes none
  that changes the server's answers. WP3-09 verifies this against the
  published revisions.
- Every row of section 3 until the P2 code is on the branch.
- Owner decisions on E-01 to E-03 and on the hand-off table of
  `baseline.md` section 2.
