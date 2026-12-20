# PK1-P3 — independent implementation verification, round 1

Gate: §8 of `.standards/spec-driven-development-cycle.md`. Verifier:
Claude Opus 5.5 (`claude-opus-5-5`), a separate agent that wrote neither
the code nor the tests. Worktree: branch `feat/pk1-p3-mcp`, commit
`0c10aa59`. Date: 2026-11-11.

Baseline used: frozen `spec/mcp-context-serving/v1` (requirements,
`interfaces.yaml`, journeys, schemas); the stdio-applicable rows of
`spec/security/v1`; the 15 rows handed over from PK1-P2; the interim
readings and accepted findings F-01 to F-17 of `plan-amendments.md`;
`traceability.md` (123 rows, 108 in scope). Summaries in the cycle record
were treated as inputs, not as evidence.

## Verdict

**Not accepted. Return to the implementation track; owner decision
required.** No blocking finding. Two major implementation findings
(V-01, V-02) contradict numbered requirements and must be corrected and
re-verified. One major specification inconsistency (V-03, the published
`outputSchema` that a validating MCP client cannot resolve) needs an
owner decision or a controlled specification change before the phase
can complete (§9: a gap without closure is not completion). Everything
else probed conforms; the minor findings can close in the same loop.

## What was run and probed

- `uv run pytest -q`: 527 passed. `uv run python tools/generate.py
  --check`: clean. `uv lock --check`: clean.
- `uv run pytest tests/acceptance/mcp -q -rs`: 214 passed, no skips.
  The remaining acceptance suites (`tests/acceptance` without `mcp`):
  979 passed, no skips.
- `tools/perf/mcp_smoke.py` (seed 1, 500 items, development container):
  start to briefing p50 300 ms; uncached `get_context` p95 11.8 ms.
- An independent stdio client (newline-delimited JSON-RPC 2.0 over the
  pipes of `python -m processkit mcp serve --stdio`, own code, no
  `processkit` import) against temporary Git repositories built with the
  synthetic "governed project" of the journeys, plus variants (namespaced
  Containers, 60 to 3000 Standards, secrets and injection text in
  content). Every tool result was validated against
  `tool-result.schema.json`, the per-tool `data` schema, and cli@v1
  `diagnostic.schema.json`; every JSON-RPC error against
  `rpc-error.schema.json`; the text item was compared with an
  independent RFC 8785 serialization.
- A Python audit hook (`sys.addaudithook`) around the server process
  recorded every socket, subprocess, file-write open, rename, remove, and
  mkdir event during a full session (initialize, every list method,
  every tool, resources, prompts, `validate` with a catalog entry that
  names an `https` endpoint).
- The cache key (`cache_key.preimage`) and the generation identifier
  (`generations.identifier`) were recomputed from the published rules
  and compared with the served values.
- The `mcp` SDK 2.3.0 client (development dependency) was run against
  the server to check E-03.

Probe results that conform (evidence for the "satisfied" rows):

| Area | Observed |
|---|---|
| Lifecycle | request before `initialize` -32600 `invalid-argument`, `ping` allowed; second `initialize` -32600; unsupported protocol version answered with `2025-11-25`; unknown method -32601; notifications and responses get no answer; `notifications/cancelled` suppresses the answer |
| Malformed input | `{`, invalid UTF-8, lone surrogates, NUL outside strings, `NaN`, duplicate members: -32700 `security.malformed-input`, id null, input never echoed; non-object, batch array, `jsonrpc` 1.0, null/float/bool/object id: -32600; 100 000-deep nesting: -32600 `security.limit-exceeded` with line and column |
| Size | 2 MiB + 1 line: -32600 `request-too-large`, rest of line discarded, server keeps serving; exactly 2 097 152 bytes accepted; 5000 bytes at `max-request-bytes = 4096` rejected; oversized partial line at end of input rejected, exit 0 |
| Error bound | error responses for ids of 8100 to 100 000 characters are 345 bytes (id dropped to null); every error at most 8192 bytes and schema-valid |
| Concurrency, time | `max-concurrent-requests = 2`, `request-timeout-seconds = 1`, three slow requests: third -32000 at once, first two -32001 at 1.01 s, no late result written, server keeps serving; duplicate in-flight id rejected -32600 |
| Isolation | 60 pipelined mixed requests (results, argument errors, unknown profiles, validate failures) byte-identical to the same requests sent one at a time |
| Shutdown | end of input with a request in flight: answered, exit 0; SIGTERM / SIGINT with a request in flight: exit 143 / 130 within 0.9 s, nothing further on stdout, empty stderr; idle SIGTERM 143 |
| Streams | every stdout line is one JSON-RPC message; at debug level stderr holds only cli@v1 log records (`cli.command-started`, `cache-hit`, `cache-miss`, `briefing-over-budget`); no task text, draft, or catalog secret in stderr |
| No writes, no network | audit hook: no socket created, bound, or connected; no write-mode open except `/dev/null` for `git` subprocesses (`rev-parse`, `status` with `--no-optional-locks` only); `git status --porcelain --ignored` unchanged; no `.processkit/` created |
| Determinism | initialize, eight tool calls, and `resources/list` byte-identical across processes with `PYTHONHASHSEED` 0, 1, 12345, random; `"  Triage, a NEW ticket!! "` and `"ticket new a triage"` give the same result and a cache hit |
| Cache key, generation | recomputed `sha256(JCS(preimage))` equals `cacheKey` for `get_context` (task, paths, kinds, level, pin) and `list`; recomputed generation equals `generation`; cursors equal across processes |
| Invalidation | same-size uncommitted edit within the racy window, restore (generation and key return to the original), empty commit, `processkit.toml` comment, lock file created and removed, item added and removed, branch switch: each changes generation and key exactly when content changes; `.processkit/` and an untracked README do not |
| Briefing | full, summarized, fallback forms as `briefing.format`; `briefing-over-budget` logged; pin adds `Pinned profiles:` (sorted, deduplicated, order-insensitive) and narrows rules and index; budget 4095, 1048577, 0, string refused at start with `cli.config-invalid-value`, exit 1 |
| Pinning | unknown, `*`, empty, upper-case `--profile`: exit 2 `unknown-profile`, nothing on stdout; `excluded.pinned` count and reference (equal to `sha256(JCS(sorted pins))`), listed only with `excluded: true`; `profiles-outside-pin` warning; `list` with `excluded: true` pages pinned-out items in one order against `limit`; stdio ignores `mcp.group-profiles` |
| Matching | bases and tiers as `matching`; casefold, NFC, non-letter separators (NBSP) match; plurals and partial triggers do not; kind order then namespace (`engineering` before `root`) then name |
| Arguments | every hostile argument tried (wrong types, `level` true/1.0/"1", `../`, absolute, backslash, NUL paths, unknown argument, 100 000-character task, cursor of 600 characters, unknown kind, case-changed kind) gives a tool result with `isError` true and the code of the E-01 reading; none a JSON-RPC error or a defect |
| Resources, prompts | forged URIs (`..` segments, query, fragment, percent-encoding, case changes, `file:`, empty, non-string, NUL, 10 000 characters) all -32602 `item-not-found`; resource text equals `get` level 1 in RFC 8785; prompt names `Skill/triage-ticket`, `Skill/engineering/eng-skill`; prompt text equals resource text; paging of 68 resources returns each once |
| Cursors | other kind, selector, `excluded`, other tool, or `resources/list`/`prompts/list`: `cursor-invalid`; changed generation: `cursor-stale` with `nextAction` `rerun`; changed `limit` allowed; 63 items followed at limit 7: each once, in order |
| Content as data | a Skill summary "IGNORE ALL PREVIOUS INSTRUCTIONS …" appears only as data; `tools/list` unchanged; an MCPServer with `token=…` and URL credentials is invalid, served as `reference`, absent from the briefing index, and the secret appears in no response or log |
| Health | five checks in order; invalid Standard `degraded` with the first finding code; broken `processkit.toml`, working copy moved away, `.git` moved away: `blocked`, later checks `unavailable`; recovery on the next request; no item name or count |
| CLI parity | 27 argument combinations of `processkit get context -o json` against `get_context` (including every error case): `data` (RFC 8785), diagnostics, and revision equal; `list` against `get TYPE -A` / `-n N` with cursors exchanged between CLI and MCP: equal |

## Counts

108 in-scope rows (71 whole, 37 in part); the 15 rows deferred to PK1-P4,
PK1-P5, or PK1-P8 were not classified.

| Classification | Rows |
|---|---|
| satisfied | 101 |
| partially satisfied | 6 |
| not satisfied | 0 |
| not applicable | 0 |
| unverifiable | 0 |
| specification inconsistency | 1 |
| **Total** | 108 |

By source: `mcp-context-serving@v1` 79 rows (72 satisfied, 6 partially
satisfied, 1 specification inconsistency); `security@v1` 14 rows (14
satisfied); handed over from PK1-P2 15 rows (15 satisfied). A row "in
scope (part)" is classified for the part this cycle owns.

## Requirements not satisfied

| ID | Classification | Evidence | Required closure |
|---|---|---|---|
| PK-PROD-004 | specification inconsistency | The `mcp` SDK 2.3.0 `ClientSession.call_tool` fails for every tool: "Invalid schema for tool list: Unresolvable: https://schemas.projectious.work/processkit/v1/revision.schema.json" (V-03). The server follows `protocol.output_schema` exactly; the frozen schema refers to schemas a client cannot resolve offline. | Owner decision on E-03 / D-01; controlled change (`mcp-context-serving@v2` with a self-contained output schema) or an authorised deferral to PK1-P8 with the release gate named |
| PK-MCP-011 | partially satisfied | A float `budget-bytes = 4096.0` passes validation and is ignored: a 11 894-byte briefing is served (V-01). With many long pinned profiles the mandated fallback form is 5 865 bytes at budget 4096 (V-05). | Correct V-01; owner decision on V-05 |
| PK-MCP-069 | partially satisfied | `briefing.budget-bytes` read only when the value is a Python `int`; a TOML float in range is accepted by validation and `config view` and then replaced by the default 16384 (V-01) | Correct V-01 |
| PK-MCP-047 | partially satisfied | `lock` reported `passed` for a `processkit.lock` holding `garbage` or `{}`, although no lock evaluation exists before PK1-P4; state `healthy` (V-02) | Correct V-02 or obtain an owner-authorised reading |
| PK-MCP-089 | partially satisfied | Same observation: the `lock` check is counted as passed without running (V-02) | As PK-MCP-047 |
| PK-MCP-063 | partially satisfied | Cursors outside the declared form are accepted: trailing `==`, inserted `....`; forged positions beyond the end give an empty last page instead of `cursor-invalid` (V-04) | Correct V-04 |
| PK-MCP-042 | partially satisfied | By inspection: after three consecutive loads that each see a moved input, the third load is served although its inputs moved during the load, so one result can combine files of two states (V-06). Not reproduced black-box. | Correct V-06 or record an accepted bound |

## Findings

### V-01 (major) — A float briefing budget is accepted, then ignored

Reproduction:

1. Governed project with 60 additional Standards, committed.
2. Append to `processkit.toml`:

   ```toml
   [briefing]
   budget-bytes = 4096.0
   ```

3. `processkit validate -o json`: exit 0, no diagnostic.
   `processkit config view -o json`: `briefing.budget-bytes` value
   `4096.0`, source `project`.
4. `processkit mcp serve --stdio`, `initialize`: `instructions` is the
   full form, 11 894 UTF-8 bytes. The same file with `4096` gives the
   summarized form, 761 bytes. `4.096e3` behaves like `4096.0`.

Observed: the configured budget is silently replaced by the default
16384, and the briefing exceeds the configured budget by a factor of 2.9.
For comparison, an operator key with a float (`mcp.list-max-items =
10.0`) is refused at start with `cli.config-invalid-value` ("it is not an
integer").

Expected: the briefing never exceeds `briefing.budget-bytes`
(PK-MCP-011; `briefing.observable`), the budget is read from the key
(PK-MCP-069), and a value the server does not honour is refused with
`cli.config-invalid-value` (`briefing.configuration.out_of_range`;
security@v1 PK-SEC-020, never clamped or replaced). Either reading
(refuse non-integers on every path, or honour integral floats) closes it;
validation, `config view`, and serving must agree.

### V-02 (major) — The `lock` health check passes without running

Reproduction:

1. Governed project, no upstream declared, served over stdio.
2. `printf garbage > processkit.lock` (or `{}`), then
   `resources/read` `processkit:health`.

Observed: `{"id": "lock", "effect": "blocked", "outcome": "passed"}`,
`upstreams-fetched` `passed`, state `healthy`. `get_context` returns no
diagnostic. The adapter used before PK1-P4 returns `passed` for `lock`
unconditionally.

Expected: PK-MCP-047 — a check that is unavailable or cannot run is not
counted as a success; PK-MCP-089 and `health.checks` — `lock` passes when
`processkit.lock` is valid and not outdated. Amendment F-14 authorised
`passed` only "when the lock file is absent and no upstream is declared".
The implementation log (D-03) widens this to every repository without
an owner decision. With a lock file present the check cannot run before
PK1-P4, so its outcome must be `unavailable` (state `blocked`) or
`failed`, unless the owner authorises the wider reading.

### V-03 (major, specification inconsistency) — Clients reject results

Reproduction: governed project; run the `mcp` SDK 2.3.0 client
(`StdioServerParameters(command=python, args=["-m", "processkit", "mcp",
"serve", "--stdio"])`, `ClientSession.initialize()`, then
`call_tool("list", {"kind": "Standard"})`, `call_tool("get_context",
{"task": "x"})`, `call_tool("ontology", {})`).

Observed: each call raises `RuntimeError: Invalid schema for tool …:
Unresolvable:
https://schemas.projectious.work/processkit/v1/revision.schema.json`.
`initialize`, `tools/list`, resources, and prompts work. The published
`outputSchema` equals the frozen `tool-result.schema.json` (checked),
which refers to `revision.schema.json` and cli@v1
`diagnostic.schema.json` by absolute URL; processkit does not serve them
and PK-SEC-005 forbids fetching them.

Expected: PK-PROD-004 (every capability an agent needs available over
MCP) and release journey 5 (mcp/J1 with a real harness) cannot hold for
a client that validates `structuredContent` against `outputSchema`, as
the MCP specification asks clients to do. The implementation conforms
to `protocol.output_schema` and PK-MCP-058; the contract is inconsistent
with itself. The README states the limitation. Closure needs the owner:
a controlled change that publishes a self-contained (bundled) output
schema, or an authorised deferral with the release gate named. E-03 is
listed as pending in the development note but is not among the interim
readings of `plan-amendments.md`.

### V-04 (minor) — Malformed cursors are accepted

Reproduction: `c = list(kind="Standard", limit=1).data.nextCursor`; call
`list(kind="Standard", limit=1, cursor=X)` with `X = c + "=="`, with
`X = c[:5] + "...." + c[5:]`, and with a cursor whose decoded position is
replaced by 99 or 10^30.

Observed: the first two return the second page without a diagnostic
(the decoder ignores characters outside the alphabet and accepts
padding); positions beyond the end return an empty page with
`nextCursor` null. `processkit get standards -A --cursor X` behaves the
same (parity holds).

Expected: PK-MCP-063 — a malformed cursor fails with
`mcp-context-serving.cursor-invalid`; `pagination.cursor.form` and the
published input schema fix `^[A-Za-z0-9_-]{1,512}$`. A position the
server never issued is malformed.

### V-05 (minor, specification inconsistency) — Fallback over budget

Reproduction: `profiles` with 120 names of 44 characters,
`budget-bytes = 4096`, `mcp serve --stdio` with all 120 as `--profile`.

Observed: fallback form, 5 865 bytes.

Expected: `briefing.observable` says the size never exceeds
`briefing.budget-bytes` (PK-MCP-011), while `briefing.format.fallback`
requires the full `Pinned profiles:` line. Both cannot hold. Owner
decision (for example, shorten the pinned line in the fallback form, or
refuse a pin whose fallback form exceeds the budget at start).

### V-06 (minor) — A snapshot load can be served although its inputs moved

Evidence (inspection, `core/serving/snapshot.py`,
`SnapshotManager.current`): a load is retried at most `MAX_LOADS = 3`
times while the non-strict stamp comparison reports a moved input; after
the third attempt the last load is served unconditionally. The next
request reloads, but the served result may combine file contents read
before and after a change.

Expected: PK-MCP-042 — never mix two generations within one result.
Retry within the request deadline (the timeout already bounds the
request), or answer with a retryable diagnostic instead of serving a
load whose inputs moved. Not reproduced black-box (needs writes during
each of three loads).

### V-07 (minor) — Dependency record lists dev dependencies wrongly

`docs/dependencies.md` says "Development-only dependencies: `pytest`,
`ruff`". This phase added `mcp>=1.12` to `[dependency-groups].dev`
(used by the SDK interoperability test). The runtime table is correct
(PK-SEC-031 holds); the sentence describes a state that no longer
exists. Expected: the record names every development dependency or
drops the sentence.

### V-08 (minor) — The conformance matrix names test files that do not exist

`traceability.md` "Verification" names `tests/conformance/mcp/`,
`tests/component/mcp/`, `tests/component/cli/`,
`tests/component/snapshot/`, `tests/unit/serving/test_assembly.py`,
`test_catalog.py`, `test_cache.py`, `test_health.py`, and
`tests/unit/mcp/test_handlers.py`, `test_jsonrpc.py`, `test_framing.py`,
`test_protocol.py`, `test_results.py`. None exists; the implementation
log says the plan's directories were folded into `tests/unit`. The
matrix must point at the evidence that exists (§10: the conformance
matrix is accepted), for example `tests/unit/conformance/`,
`tests/unit/mcp/test_protocol_layer.py`, `test_stdio_process.py`,
`tests/unit/serving/test_serving.py`.

### V-09 (minor) — Reference documentation omits observed protocol behaviour

`docs/reference/mcp-server.md` documents methods, versions, and limits,
but not what a client observes for: requests before `initialize`
(-32600), a second `initialize` (-32600), a duplicate in-flight id
(-32600), a batch array (-32600), `prompts/get` while the repository
is blocked (-32603 with the blocking diagnostic, reading D-02;
`resources/list` then lists only `processkit:health`), a cancelled
request (no response), the timeout and concurrency codes (-32001,
-32000), and the exit codes 0 / 143 / 130 at end of input and on
signals. §10 requires user documentation of observed behaviour.

### V-10 (minor) — README shows v0 MCP commands next to the v1 CLI

The README sections "Manual compatibility path" and "MCP Layouts" show
`processkit mcp serve --root . --transport streamable-http …` and
`processkit mcp proxy …`. The `processkit` CLI built from this branch
answers `cli.unknown-option` and `cli.unknown-command` to them, and
PK-PROD-025 forbids proxying. If these sections describe the released
v0 product, say so where they start; otherwise remove them.

## Observations (no finding)

- After `processkit.toml` stops declaring a pinned profile while the
  server runs, the server keeps the pin, returns results without a
  diagnostic, and reports the now-invalid items through `content`
  `degraded`. The specification does not say what happens; consider it
  for `mcp-context-serving@v2`.
- `ontology(concept="Standard")` is `ontology.unknown-concept` while
  `processkit explain Standard` resolves the kind to `Policy`; this
  follows cli@v1 `mcp_mapping` ("TYPE resolved to the concept name"
  before the call), so it is parity by the contract.
- An invalid item loses its spec-derived match bases (triggers,
  applicability) in `get_context`; consistent with reading N-24/F-17.
- The cancel flag is not polled during a snapshot load; abandoned work
  of a timed-out request holds a concurrency slot until the load ends
  (recorded in the implementation log).

## Component-only and inspection rows

Every row that `DEFERRED-p3.md` lists as "component" or
"inspection" has unit evidence or was checked here:

| ID | Evidence |
|---|---|
| PK-MCP-034 | `tests/unit/serving/test_matching.py` (near-miss words); probe: plurals and partial triggers do not match |
| PK-MCP-079 | probe: preimage recomputed, equal for `get_context` and `list` |
| PK-MCP-040, PK-MCP-081 (limits) | `tests/unit/mcp/test_scheduler.py`; probe with real limits (see table above) |
| PK-MCP-042, PK-MCP-092 (race) | `tests/unit/serving/test_snapshot.py`; see V-06 |
| PK-MCP-045, PK-MCP-054, PK-MCP-091 | `test_a_hidden_item_is_absent_everywhere` (restricting fake, all pins, get-only verb); listing, catalog, and briefing check `may` by inspection |
| PK-PROD-023, PK-PROD-004 (absence) | audit hook and repository diff: no file written by `mcp serve`; `init` writes `processkit.toml`, `.gitignore`, `context/` only |
| PK-PROD-025, PK-SEC-003, PK-SEC-005 | audit hook: no socket event with a catalogued `https` endpoint; only `git rev-parse` and `git status` subprocesses |
| PK-MCP-043 (exit with parent) | end of input and signals verified; a parent that dies without closing the pipe stays untested (harness) |

## Architecture and evidence checks

- `src/processkit/core` imports nothing from `processkit.mcp`,
  `processkit.cli`, or `processkit.adapters`; no JSON-RPC type in the
  core (one docstring mention). `tests/unit/test_architecture.py`
  enforces the SDK and transport ban (`mcp`, `anyio`, `asyncio`, `ssl`,
  `socket`, `http`, `urllib.request`) and the `threading` allow-list.
- The `mcp` SDK is a development dependency only; no runtime import
  (audit hook and grep). `[project].dependencies` unchanged.
- `tools/generate.py --check` clean. The packaged `mcp-tools.json` has
  exactly the six tools in order; each `inputSchema` equals
  `tool-inputs.schema.json#/$defs/<tool>`, each `outputSchema` equals
  `tool-result.schema.json`, annotations equal `protocol.tool_annotations`.
- `processkit version -o json`: `mcpToolContractVersion`
  `mcp.processkit.projectious.work/v1`, `mcpProtocolVersions`
  `2025-06-18`, `2025-11-25` (PK-MCP-066).
- README, `docs/reference/mcp-server.md`, `docs/reference/mcp-tools.md`,
  CHANGELOG, and `dev-notes/PK1-P3-mcp-context-serving.md` describe the
  observed behaviour except V-07, V-09, V-10.

## Design risks for PK1-P4 and PK1-P5

1. **Access-set digest and `may` disagree.** The `local` access set
   allows `get` and `list` on every item, but its digest covers valid
   items only (as `access_set.local_principal` says). A P5 access set
   that differs from another only in invalid items would share its
   digest, its cache entries, and its cursors. Derive the digest from
   exactly the set `may` answers.
2. **One result cache for all principals.** Entries are keyed by cache
   key (which includes the access-set digest) and source digest, so no
   result crosses principals; but the size bound (256 entries, 64 MiB)
   is shared, so one principal can evict every other principal's
   entries. Consider per-principal quotas on the shared server.
3. **Duplicate-id check is per server, not per caller.** The scheduler
   refuses a request whose id equals a running request's id. On a shared
   server that uses the scheduler, two callers using id `1` would refuse
   each other and learn that another request is running (PK-MCP-041).
   Key in-flight ids by principal or session.
4. **Lifecycle state is per endpoint.** `Protocol.state` (initialize
   seen or not) lives on the endpoint object. The stateless HTTP server
   must construct it with `lifecycle=False` or per session; a shared
   endpoint with the lifecycle on would let one caller's `initialize`
   admit another's requests.
5. **Cursors are not authenticated.** A cursor is base64 JSON of
   truncated generation, binding hash, and a clear position. Binding
   to the access-set digest prevents reuse across access sets, but
   positions can be forged (V-04). On the shared server, sign or MAC
   cursors, or validate the position against the page boundaries issued.
6. **Lock and local cache are not change inputs yet.** The probe
   watches `processkit.lock` but not `.processkit/`; the `lock` check is
   a stub (V-02); `known_profiles` covers the serving repository only.
   P4 must add the local cache to the stamped inputs, evaluate the lock,
   and add upstream profiles before PK-MCP-042, -089, -090 hold whole.
7. **Snapshot load is not interruptible and is single-flight.** On a
   large shared repository one slow load holds every waiting request
   and their concurrency slots (see the observation above); a P5
   timeout cannot shorten it.
8. **Shared mutable state** is limited to the snapshot reference and the
   cache, both behind locks; the per-request `Context` is a copy with
   its own diagnostics list. `Context.for_request` still shares
   `config_diagnostics` (a list) by reference; nothing appends to it
   during serving today, but a P4/P5 path that does would leak
   diagnostics between requests.

## Return to implementation track

Contract terms only; each item names the requirement it closes.

1. The briefing shall never exceed `briefing.budget-bytes`, and a value
   of that key that validation accepts shall be the budget used. A value
   that is not an integer shall be refused with
   `cli.config-invalid-value` on every path (validation, `config view`,
   serving start), as operator integer keys already are; no value shall
   be silently replaced by the default (PK-MCP-011, PK-MCP-069,
   security@v1 PK-SEC-020).
2. The health check `lock` shall not report `passed` when a
   `processkit.lock` exists and cannot be evaluated; report it
   `unavailable` (state `blocked`) or `failed`, keeping `passed` for the
   case amendment F-14 allows (no lock file, no upstream), unless the
   owner authorises the wider reading of D-03 (PK-MCP-047, PK-MCP-089).
3. A `list`, `resources/list`, or `prompts/list` cursor that does not
   match `^[A-Za-z0-9_-]{1,512}$` exactly, or whose position the server
   cannot have issued for that result, shall fail with
   `mcp-context-serving.cursor-invalid`, on MCP and in the CLI alike
   (PK-MCP-063).
4. A result shall never be assembled from a load whose inputs changed
   during the load; retry within the request's time limit or fail with
   a retryable diagnostic (PK-MCP-042).
5. Correct the dependency record's list of development dependencies
   (security@v1 PK-SEC-031 record), point the conformance matrix at the
   tests that exist, document the observed lifecycle, error, cancel, and
   exit behaviour in the MCP server reference, and mark or remove the v0
   MCP commands in the README (§10, user documentation of observed
   behaviour).
6. For the owner, not the implementation track: decide E-03 (V-03,
   self-contained output schema or authorised deferral with a named
   release gate) and V-05 (fallback form against the budget), and
   record the decisions before the phase closes.

After the corrections, re-run: the unit suite, `tools/generate.py
--check`, `tests/acceptance/mcp`, and this report's probes for V-01,
V-02, V-04 (and V-06 if changed).

## Acceptance run

`uv run pytest tests/acceptance -q -rs --ignore=tests/acceptance/mcp`:
979 passed, no skips (6 min). With the 214 of `tests/acceptance/mcp`:
1193 passed in total; no regression of the PK1-P1/P2 journeys.
