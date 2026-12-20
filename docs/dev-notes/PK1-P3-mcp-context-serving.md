# PK1-P3 — Serve personalized context over MCP (development note)

Status: implemented on `feat/pk1-p3-mcp-impl`; awaiting the integration
owner's acceptance run and the independent conformance review. The
roadmap status is unchanged. Details per work package:
`dev-notes/cycles/PK1-P3/implementation-log.md`.

## 2026-11-12 State of the phase

### What exists

- `processkit mcp serve --stdio [--profile NAME]...`: JSON-RPC 2.0 and
  the MCP lifecycle over standard input and output, implemented in
  `processkit.mcp` without the `mcp` SDK (a development dependency
  only, as an independent test client). Protocol versions `2025-06-18`
  and `2025-11-25`.
- The level-0 briefing as server instructions; the six tools; item
  resources, `processkit:health`, and prompts.
- `processkit get context`: the same core operation as the
  `get_context` tool, with equal `data` and diagnostics.
- A serving session in the core: one snapshot, one access set, and one
  pinned set per request; a result cache in memory; change detection
  from file and Git metadata at the start of every request.
- Request limits from operator configuration: message size,
  concurrency, timeout, and the list limit; bounded JSON-RPC errors.

### Check it

```sh
uv run pytest -q
uv run python tools/generate.py --check
printf '%s\n' '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{}}' \
  | uv run processkit mcp serve --stdio
uv run processkit get context --task "triage a new ticket" -o json
uv run python tools/perf/mcp_smoke.py
```

### Landing check, defaults, and readings

The result of the landing check (plan section 3, A-01 to A-18), the
defaults applied for N-01 to N-27, and every reading chosen where the
contract left a choice are in the implementation log, per wave.

Interim readings awaiting the owner's decision (unchanged from
`plan-amendments.md`): E-01 (one argument rule set; specific codes win
over `invalid-argument`), E-02 (the rpc-error shape for every JSON-RPC
error; -32601 and -32603 outside the code enum), E-04 (a draft over the
request limit is `request-too-large`), N-01 (a limit key in
`processkit.toml` is `cli.config-forbidden-key`).

Agent proposals awaiting sign-off: the six tool descriptions (N-02) and
the `nextAction` of 21 diagnostic codes that had none (F-04).

### E-03 measurement

The `mcp` Python SDK 2.3.0 validates `structuredContent` against the
published `outputSchema` with an empty reference registry. The frozen
`tool-result.schema.json` refers to `revision.schema.json` and
`cli/diagnostic.schema.json` by absolute URL, so
`ClientSession.call_tool` fails for every tool with "Invalid schema for
tool …: Unresolvable". Every other SDK call (initialize, `tools/list`,
resources, prompts) works on both protocol versions. The schema is
published unchanged, as the amendment F-05 decides; a unit test pins the
SDK outcome. Proposed change: `mcp-context-serving@v2` publishes a
bundled output schema.

### Performance smoke (not a gate)

`tools/perf/mcp_smoke.py`, seed 1, corpus digest
`sha256:5d1427dca561e77530273ee454674860131af6f7fedc7c6bd22cf8b7a420ee4d`
(500 items in one repository, no upstreams), development container:
Linux aarch64, 8 CPUs, CPython 3.13.5.

| Metric | Samples | p50 | p95 | Maximum | Objective |
|---|---|---|---|---|---|
| start to briefing | 10 | 271 ms | 278 ms | 278 ms | under 2 s |
| cached `get_context` | 200 | 5.3 ms | 6.0 ms | 7.6 ms | 50 ms |
| uncached `get_context` | 200 | 8.1 ms | 9.4 ms | 12.4 ms | 500 ms |

The briefing of this corpus is the summarized form (1072 bytes); a
level-1 `get_context` result is 9812 bytes. The measurement on the
reference host with two locked upstreams belongs to PK1-P8.

### Ports later phases plug into

- PK1-P4: `Upstreams.health()` and `Upstreams.missing()`; the lock
  digest is already part of the generation; `Served.known_profiles`
  gains the profiles of locked upstreams; the snapshot manager stamps
  every path the load reads, so an upstream cache read through the
  `FileSystem` port is watched without a change.
- PK1-P5: `McpEndpoint.handle(message, principal)` (one message in, one
  out, `lifecycle=False` for the stateless transport), `Principal`,
  `AccessPolicy.access_set(principal, items)`, `PinPolicy`, the
  scheduler, and `ServingSession.health()` for `/healthz`.
- PK1-P8: `tools/perf/corpus.py` and `tools/perf/mcp_smoke.py`.

### Remaining

- Owner decisions on E-01, E-02, E-04, N-01, and on E-03.
- The texts of the two MCP revisions were not compared method by
  method (no network use in this track).
- A cancelled or timed-out request stops at the next checkpoint of
  `get_context`, `list`, and `validate`; loading a snapshot is not
  interruptible, and `get`, `explain`, and `ontology` check only at
  the start of the call.
- Open owner decisions, recorded in
  `cycles/PK1-P3/plan-amendments.md`: the self-contained output
  schema (V-03), the fallback briefing against the budget (V-05), the
  interim code `mcp-context-serving.working-copy-changing`, and the
  local access set (PK-ACC-046).
- A signal that arrives before the handlers are installed ends the
  process by the signal itself; follow-up in PK1-P8.
- Deferred to later phases as `traceability.md` states: the shared
  server (PK1-P5), upstreams and the resolved lock (PK1-P4), the
  release measurement (PK1-P8).
