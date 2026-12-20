# PK1-P3 — implementation log

Kept by the implementation track. One section per wave; per work
package: requirements addressed, files, tests, deviations, risks,
proposed specification changes. The acceptance suite is never read or
run here; all tests of this track live under `tests/unit/` (the task
brief narrows the plan's `tests/component` and `tests/conformance`
directories to `tests/unit/`, as in PK1-P2).

## Wave 0 — landing check and shared contracts (WP3-01)

### Landing check (plan section 3)

| # | Result against the P2 code |
|---|---|
| A-01 | holds: `OperationResult` has `data`, `diagnostics`, `revision`, `generation`; requests are frozen dataclasses with `None` for absent |
| A-02 | holds in part: `listing.cache_key`, the cursor codec, and omission of absent arguments exist; there was no separate argument digest (the cursor binds the arguments itself) |
| A-03 | differs: the P2 port was `readable(verb, kind, namespace, name)`. Changed to `access_set(principal, items) -> AccessSet` (`may`, `digest`). The digest covers valid items only; `may` of the local principal is true for every item, so invalid items stay listed (N-21: the P2 behavior) |
| A-04 | holds: `revision.generation(revision, configDigest, lockDigest, items)`; the lock digest was already the SHA-256 of `processkit.lock` when present (F-02). Files that yield no item are not in the generation (N-16) |
| A-05 | differs: `open_snapshot(ctx)` loads and validates in one call, but `Item` and `Snapshot` are mutable. They are treated as immutable after the load; draft validation re-reads through a memoizing filesystem instead of touching them |
| A-06 | differs: only four `mcp-context-serving.*` codes existed. Added `unknown-profile`, `profiles-outside-pin`, `request-too-large`, `concurrency-limit`, `request-timeout`, `unknown-tool`. There is no registry of log events; the three event names are constants of the serving code |
| A-07 | holds: `profiles`, `briefing.budget-bytes` (range-checked, read from `ProjectConfig.values`), the four `mcp.*` limits (range-checked), `mcp.group-profiles`; N-21 as amended |
| A-08 | holds: the parser accepts both grammars; `mcp serve -o` is `cli.option-not-applicable`; nothing on standard output |
| A-09 | differs: `Context` was one mutable object per invocation. Added `Context.for_request()` (own diagnostics, interrupt, correlation identifier) and `Context.log()` |
| A-10 | holds: floats were rejected; the writer now has the RFC 8785 number form (N-20) |
| A-11 | holds: `describe` returned `withinPin` null; `list` returned `excluded` `{"items": []}` |
| A-12 | `status.source.path` of a Skill is `<location>/<name>/skill.json`; a path naming the skill directory matches by prefix |
| A-13 | `list` attaches no item diagnostics; `get_context` follows (N-24, F-17): an invalid item is an entry with `status.validation.outcome` `invalid`, trust `reference`, and no diagnostics |
| A-14 | deny list per package plus a layer order; `threading` was not imported anywhere. Rule of F-03 added |
| A-15 | holds: `release.json` has `mcpProtocolVersions` and `mcpToolContractVersion` |
| A-16 | the text renderer falls back to YAML of `data`; `get context` gets its own projection |
| A-17 | root selection reports `cli.root-not-found` and `storage.not-a-working-copy` |
| A-18 | no owner decision since the P2 amendments is recorded in the repository; the interim readings stand |

### Work

- Requirements: PK-MCP-024, PK-MCP-048, PK-SEC-011, PK-SEC-031;
  PK-ARCH-010, -013; PW-AGENT-011, -022, -023, -024.
- Files: `core/ports.py` (`Principal`, `AccessSet`, `AccessPolicy`,
  `PinPolicy`, `WorkingCopyProbe`, `Stamp`, `Timer`, `CheckOutcome`,
  `Upstreams.health`), `core/kernel/jcs.py`, `core/operations/context.py`,
  `core/operations/common.py`, `core/operations/list_items.py`,
  `core/serving/listing.py`, `adapters/access_local.py`,
  `adapters/clock_system.py`, `adapters/upstreams_none.py`,
  `ontology/source/mcp-tools.json`, `ontology/source/diagnostics.json`,
  `tools/gen/mcp_tools.py`, `tools/generate.py`, `_data/mcp-tools.json`,
  `_data/diagnostics.json`, `docs/reference/mcp-tools.md`,
  `docs/reference/mcp-server.md`, `pyproject.toml` (dev group: `mcp`),
  `uv.lock`, `tests/fakes/` (access, pins, probe, timer, the governed
  project), tests in `tests/unit/test_architecture.py`,
  `tests/unit/kernel/test_jcs_numbers.py`,
  `tests/unit/generator/test_mcp_tools.py`.
- Deviations:
  1. The probe port is `stamp(path)` and `repository(root)`, each
     returning `Stamp(state, racy)`, instead of one `token(root, paths)`.
     The snapshot manager stamps every path before it reads it, so a
     change during a load is seen; `racy` carries the two-second rule of
     N-17 without a clock in the core.
  2. Every catalog code now has a `nextAction` (F-04); 21 codes of
     PK1-P2 lacked one. Values chosen here are agent proposals.
  3. Integers beyond 2^53 are written as the IEEE double RFC 8785
     prescribes (`2^53 + 1` gives `9007199254740992`).
  4. The architecture rule "no module reachable from `processkit.mcp`
     imports `core/writes`" is enforced for direct imports only: the P2
     module `operations/common.py` imports the result types of the write
     pipeline. The runtime guard is the read-only filesystem of I-19.
  5. P2 test `test_jcs_vectors` asserted that a float is rejected; it
     now asserts an unsupported type.
- E-03 measurement (F-05), `mcp` SDK 2.3.0 client-side validation
  (`ClientSession.validate_tool_result`: `jsonschema` with an empty
  `referencing.Registry`) against the generated manifest: every sample
  `structuredContent` fails with `Unresolvable:
  https://schemas.projectious.work/processkit/v1/revision.schema.json`
  (and `.../cli/diagnostic.schema.json`). The SDK client therefore
  rejects every tool result of a server that publishes the frozen
  `outputSchema`. The schema is published unchanged (amendment F-05);
  the golden transcripts are the protocol gate; SDK-client tests call
  the tools through the request API that does not validate output.
  Proposed change: `mcp-context-serving@v2` publishes a bundled output
  schema.
- N-02: the six tool descriptions in `ontology/source/mcp-tools.json`
  are agent proposals awaiting owner sign-off.

Tests after wave 0: `uv run pytest -q` 380 passed; `ruff format --check`
and `ruff check` clean on `src`, `tools`, `tests/unit`, `tests/fakes`;
`tools/generate.py --check` clean; `uv lock --check` clean.

## Wave 1 — building blocks (WP3-02, WP3-03, WP3-09)

### WP3-02 Snapshot and generations

- Requirements: PK-MCP-042, PK-MCP-092, PK-STORE-003.
- Files: `core/serving/snapshot.py` (`SnapshotManager`, `Served`,
  `Loaded`, `RecordingFileSystem`, `ReadOnlyFileSystem`, `FrozenGit`),
  `core/operations/serve.py` (`load_state`), `adapters/probe_local.py`,
  `core/operations/context.py` (`read_project` split out of
  `select_repository`), `core/operations/repository.py` (a request's
  snapshot is returned by `open_snapshot`); tests
  `tests/unit/serving/test_snapshot.py` (fakes and a real Git
  repository).
- Deviations: `core/serving` may not import `core/operations` (P2
  layer order), so the manager takes the load function as a parameter
  and `load_state` lives in `core/operations/serve.py`.
  `core/repository/revision.py` is unchanged.
- Readings: a blocked state (working copy gone, invalid
  `processkit.toml`, unfetched upstream) is a `Served` without a
  snapshot; a missing `processkit.toml` after start fails the check
  `project-configuration` with `cli.root-not-found`. F-14: the
  no-upstream adapter reports `lock` passed without a lock file and
  unavailable with one, and `upstreams-fetched` failed with
  `cli.upstream-not-fetched` for a declared upstream.
- Risk: the Git state is read from `HEAD`, the reference it names,
  `packed-refs`, and `index`; a reference changed through a symbolic
  chain of more than one level is seen only through `HEAD` or the index.

### WP3-03 Arguments, normalization, profiles

- Requirements: PK-MCP-053, -056, -061, -074, -075, -076, -078, -090;
  PK-CONT-019.
- Files: `core/serving/arguments.py`, `core/serving/profiles.py`; tests
  `test_arguments.py`, `test_profiles.py`.
- Reading of E-01 as built: `arguments.check` rejects only what an
  untyped caller can get wrong (unknown argument, missing argument,
  JSON type) with `invalid-argument`. Every rule a CLI invocation can
  break too is applied in the shared operation, so both interfaces
  report one code: `task`, `profiles`, `paths`, `kinds`, and `level` of
  `get_context` in `normalize_context` (`invalid-argument`); patterns
  of `name`, `namespace`, `kind`, `cursor`, `selector`, `section`, and
  `concept` by the operation that owns the more specific code.
- `profiles.pin_partition` is the single owner of the pin exclusion
  (F-07), with the N-04 corner tested.

### WP3-09 Protocol layer

- Requirements: PK-MCP-058, -066, -081; PK-SEC-004, -021, -022.
- Files: `mcp/jsonrpc.py`, `mcp/framing.py`, `mcp/protocol.py`,
  `mcp/results.py`, `mcp/manifest.py`; tests
  `tests/unit/mcp/test_protocol_layer.py` (transcripts of both protocol
  versions).
- Readings (E-02, F-06, N-14): a second `initialize` and a request
  before `initialize` are -32600 `invalid-argument`; a request `id`
  that is null, a float, or a boolean is -32600 `security.malformed-
  input`; duplicate object members are -32700. A final line without a
  line end is served. The lifecycle does not wait for
  `notifications/initialized`.
- Not done: the texts of the two MCP revisions were not fetched (no
  network use in this track); the error code of a missing resource or
  prompt stays -32602 `item-not-found` as the amendment allows.

Tests after wave 1: `uv run pytest -q` 422 passed; ruff and the
generator check clean.

## Merge of the PK1-P2 integration fixes

`git merge feat/pk1-p2-cli-impl` (commit `7362d1ff`) at the wave 1
boundary; one conflict in `core/operations/common.py` (both sides added
a function), resolved by keeping both. 434 tests passed after the merge.

## Wave 2 — serving logic (WP3-04, WP3-05, WP3-08)

### WP3-04 Matching and assembly

- Requirements: PK-PROD-006, -007; PK-MCP-020, -030, -031, -034, -044,
  -045, -052, -054, -060, -072, -073, -082, -083, -084, -087, -091;
  PK-CONT-004.
- Files: `core/serving/matching.py`, `core/serving/assembly.py`,
  `core/operations/get_context.py`, `core/operations/common.py`
  (`cached`, `access_of`, `pinned_of`); tests
  `tests/unit/serving/test_matching.py` (matching and assembly in one
  file).
- Journey 1 and journey 8 step 3 values are reproduced on the fakes
  (checkpoint C2).
- Readings: an unknown profile gives one `unknown-profile` diagnostic
  per unknown name; an invalid item is matched by its labels and by a
  path only (its `spec` is not trusted) and is within every profile
  set; several `paths` that match one item give one `path` basis (the
  value is the source path); the `excluded.items` of `get_context` are
  one list in entry order, with both reasons interleaved.
- Not done: the cancel flag is not polled inside matching; an abandoned
  request runs to its end and its result is dropped by the scheduler.

### WP3-05 Listing under a pin, resources, prompts

- Requirements: PK-MCP-023, -049, -050, -062, -063, -065, -067, -068.
- Files: `core/operations/list_items.py`, `core/operations/get_item.py`
  (`withinPin`, `exact`), `core/operations/validate.py` and
  `ontology.py` (`exact`), `core/serving/catalog.py`,
  `core/operations/resources.py`, `core/operations/prompts.py`,
  `core/serving/listing.py` (entry level); tests
  `tests/unit/serving/test_listing_pin.py`.
- Readings: the MCP tools compare `kind` and `concept` exactly; a
  resource URI or prompt name that fails its form is `item-not-found`
  with the facts `?`; a failed `resources/read` of an unknown kind is
  `item-not-found`, not `content-kinds.unknown-kind` (identical to a
  missing item); a pin limits `resources/list` and `prompts/list`, not
  `resources/read`; prompts list valid items only; a prompt name with
  the namespace `root` written out is not a prompt name.

### WP3-08 Health

- Requirements: PK-MCP-046, -047, -088, -089.
- Files: `core/serving/health.py`, `core/operations/health.py`,
  `adapters/upstreams_none.py`.
- Reading (F-14, N-11): before PK1-P4 the `lock` check passes whether
  or not a lock file exists, because reads ignore the lock; a declared
  upstream fails `upstreams-fetched` with `cli.upstream-not-fetched`.
  Risk: a repository with an invalid lock file is reported healthy
  until PK1-P4 evaluates the lock.

Also written in this wave, tested in wave 3: `core/serving/cache.py`,
`core/serving/session.py`, and the backend in
`core/operations/serve.py`.

Tests after wave 2: `uv run pytest -q` 455 passed; ruff and the
generator check clean.

## Wave 3 — session and briefing (WP3-06, WP3-07)

### WP3-06 Serving session and result cache

- Requirements: PK-MCP-032, -033, -079, -080, -086.
- Files: `core/serving/session.py` (`ServingSession`,
  `RequestContext`), `core/serving/cache.py`,
  `core/operations/serve.py` (`ServingBackend`, `run_tool`); tests
  `tests/unit/serving/test_session.py`.
- Deviation from plan section 4.4: the session delegates the use cases
  to a backend object (`ServingBackend`), because `core/serving` ranks
  below `core/operations` in the P2 layer order. The method signatures
  of `ServingSession` are those of the plan. The cache lookup runs
  inside the two cached operations (`common.cached`), after the shared
  normalization, so the CLI path logs `cache-miss` the same way (N-18).
- Journey 2 values are reproduced on the fakes (checkpoint C3): one
  `cache-miss`, two `cache-hit`, byte-identical results; the preimage
  of PK-MCP-079 is recomputed from file digests in the test.
- A defect inside a tool call is a tool result with
  `cli.internal-error`.

### WP3-07 Briefing

- Requirements: PK-PROD-008, -014; PK-MCP-010, -011, -012, -055, -069,
  -070; PK-STD-005.
- Files: `core/serving/briefing.py`, `core/operations/briefing.py`;
  tests `tests/unit/serving/test_briefing.py` (golden texts of journeys
  1, 5, and 8).
- Readings: an always-on Standard without a visible rule gets no
  block; label lines of the summarized form count an item once per
  label; control characters and the separators U+2028 and U+2029 become
  one space (N-08); in a blocked state the briefing has `Revision:
  none` and `(none)` sections (N-10).

Tests after wave 3: `uv run pytest -q` 468 passed; ruff and the
generator check clean.

## Wave 4 — adapter integration (WP3-10, WP3-11, WP3-12)

### WP3-10 Handlers and equivalence of results

- Requirements: PK-MCP-003, -021, -022, -059, -064, -085; PK-SEC-002;
  PK-MODEL-045, -057, -061, -062; PK-CONT-012, -022.
- Files: `mcp/handlers.py`, `mcp/endpoint.py`; tests
  `tests/unit/mcp/test_endpoint.py`.
- Readings (E-02, F-06): `arguments` absent is `{}`; `arguments` that
  is not an object (also `null`) is a tool result with
  `invalid-argument`; a missing or non-string tool `name` is -32602
  `unknown-tool` (a name that is not a plain identifier is not echoed);
  a failure of `resources/*` or `prompts/*` with a usage diagnostic is
  -32602, with any other diagnostic (a blocked state) -32603. Both are
  outside the code enum of `rpc-error.schema.json` only for -32601 and
  -32603.
- F-01 tests: a 300 KiB valid draft validates; a 1.5 MiB draft and the
  deep, wide, and long-string drafts give one `security.limit-exceeded`
  each as a tool result; a message over `mcp.max-request-bytes` is
  -32600 `request-too-large`.

### WP3-11 Scheduler and limits

- Requirements: PK-MCP-040, -041, -071; PK-SEC-017, -019, -020.
- Files: `mcp/scheduler.py`; tests `tests/unit/mcp/test_scheduler.py`.
- Readings (N-15): one thread per admitted request; a request over the
  limit gets -32000 at once; a watchdog calls `Scheduler.tick()` every
  50 ms, which answers -32001 at the deadline and sets the cancel flag;
  a cancelled request (`notifications/cancelled`) gets no response; a
  second request with the `id` of a running one is -32600
  `invalid-argument`. Values below 1 cannot reach the scheduler
  (range-checked configuration) and are raised to 1 if they do.
- Not done: no test hook slows assembly (journey 11 is PK1-P5); the
  timeout is tested with a fake timer and blocking fake operations.

### WP3-12 Serve command and `get context`

- Requirements: PK-MCP-001, -002, -043, -051, -077; PK-CLI-007, -040,
  -041; PK-PROD-005.
- Files: `mcp/stdio.py`, `mcp/serve.py`, `adapters/pin_static.py`,
  `cli/table.py`, `cli/main.py`, `cli/render/text.py`,
  `ontology/source/release.json` (stub list), tests
  `tests/unit/mcp/test_stdio_process.py` (real processes, raw lines and
  the SDK client on both protocol versions), `tests/fakes/mcpclient.py`.
- Deviations: the request mapping stays in `cli/main.py` (there is no
  `cli/requests.py` in the P2 code); `core/operations/unavailable.py`
  is unchanged, the stub list is release data: `get context` and `mcp
  serve` left it and `mcp serve --http` (PK1-P5) entered it.
- `get context` selects the repository root like every repository
  command and carries `root` and `revision` (integration note of
  2026-11-11); outside a repository it fails with `cli.root-not-found`.
- Start (N-10, F-11): `cli.main` builds the context once; a usage
  error, a missing root, a root that is no working copy, an invalid
  `processkit.toml`, an unreadable operator file, or an unknown
  `--profile` refuses the start with the CLI's exit code and nothing on
  standard output. A declared upstream does not refuse the start.
- End (N-25): exit code 0 at end of input after the admitted requests
  were answered, and on SIGTERM or SIGINT without further answers.
- E-03 with the real server: `ClientSession.call_tool` of the SDK
  (2.3.0) fails with "Invalid schema for tool list: Unresolvable"; every
  other SDK call works on both protocol versions. The test pins this
  outcome so a change is noticed.
- Smoke test by hand (`python -m processkit mcp serve --stdio` in a
  temporary Git repository): initialize, `tools/list`, every tool,
  resources, prompts, health, unknown tool, unknown method, unparsable
  and oversized lines; every result validated against the frozen
  schemas; `get context -o json` data and diagnostics equal the tool
  result; `git status` empty and no `.processkit/` afterwards.

Tests after wave 4: `uv run pytest -q` 490 passed; ruff and the
generator check clean.

## Wave 5 — conformance and closure (WP3-13)

- Requirements: PK-PROD-004, -022, -023, -025; PK-SEC-001, -003, -005,
  -012, -015; PK-CLI-001; PK-PERF-001, -002, -004; PK-TEST-004, -005,
  -007.
- Files: `tests/unit/conformance/test_mcp_conformance.py`,
  `tests/unit/generator/test_perf_corpus.py`, `tools/perf/corpus.py`,
  `tools/perf/mcp_smoke.py`, `README.md` (MCP section), `CHANGELOG.md`,
  `dev-notes/PK1-P3-mcp-context-serving.md`.
  `docs/reference/mcp-server.md` is generated since wave 0.
- Tests: the equivalence table of 31 CLI invocations against the tool
  calls of cli@v1 `mcp_mapping` (data and diagnostics by RFC 8785
  bytes, revision, exit code against `isError`), with valid and invalid
  inputs both interfaces can express, and a cursor carried from the CLI
  to MCP and back; discovery against the packaged manifest and
  `version`; a full session with socket calls patched to fail and
  started processes recorded (only `git`), tree and `git status`
  unchanged, no `.processkit/`, no harness file; injection content
  (tool list, capabilities, and `config view` unchanged; the skill
  script returned as content, no marker file; a link that leaves the
  content directory and `..` sections return no outside content); no
  operator secret, task text, or draft text in discovery responses,
  JSON-RPC errors, or logs; equal bytes from two server processes and
  two CLI processes with different `PYTHONHASHSEED`.
- Reading: `item-not-found` names the requested kind, namespace, and
  name when they have the form of names (as the CLI does); a URI or
  name of another form is reported with `?`.
- Performance smoke: see `dev-notes/PK1-P3-mcp-context-serving.md`
  (start to briefing p50 271 ms; cached `get_context` p95 6.0 ms;
  uncached p95 9.4 ms; 500 items, no upstreams, development container).
- No security defect was found in this cycle; the negative tests above
  are permanent (PK-SEC-012).

Tests after wave 5: `uv run pytest -q` 497 passed; `ruff format
--check` and `ruff check` clean on `src`, `tools`, `tests/unit`,
`tests/fakes`; `tools/generate.py --check` clean (it includes the
freeze check of every specification); `uv lock --check` clean;
`docs/dependencies.md` unchanged (no runtime dependency added).

## Contract defects and open readings for the owner

| # | Reference | Finding | Reading used |
|---|---|---|---|
| D-01 | `protocol.output_schema`, `tool-result.schema.json` (E-03) | the published `outputSchema` has absolute `$ref` values; the `mcp` SDK client rejects every tool result | published unchanged; measured and pinned by a test |
| D-02 | `rpc-error.schema.json` code enum against JSON-RPC 2.0 (E-02) | no code for an unknown method, a defect outside a tool, or a blocked state on `resources/*` and `prompts/*` | -32601 and -32603 in the rpc-error shape |
| D-03 | `health.checks` `lock` before PK1-P4 against PK-MCP-047 (N-11, F-14) | the lock cannot be evaluated, yet journey 10 variant b needs `upstreams-fetched` failed, which needs `lock` passed | `lock` passes before PK1-P4 |
| D-04 | `errors.owned` `invalid-argument` ("fails the tool input schema") against PK-CLI-001 and the owning codes (E-01) | `selector` over 4096, `section` and `concept` length, `namespace` pattern of `list` would differ between CLI and MCP | the operation's own code on both interfaces; `list` with a namespace of another form returns no items |
| D-05 | `tool-result.schema.json` `revision` ("null only when the working copy cannot be read") against the PK1-P2 fix IL1-11 | a blocked state with a readable working copy (invalid `processkit.toml`, unfetched upstream) has a revision but no generation | revision as the CLI gives it; null when the working copy is gone |
| D-06 | PK-MCP-048 against cli@v1 `diagnostic.schema.json` (F-04) | 21 catalog codes of PK1-P2 had no next action | a `nextAction` for every code (agent proposal) |
| D-07 | `matching.excluded_profile` against PK-MCP-073 (N-04) | reason of an item outside the pin that the caller's profiles also leave out | `profile`; `pinned-profile` only for items the unpinned call would return |

## Not satisfied or only in part

- PK-MCP-040 (time limit): the timeout answers and cancels, but the
  operations do not poll the cancel flag; abandoned work runs to its
  end (bounded by the size of the repository) and counts against the
  concurrency limit meanwhile.
- PK-MCP-066: both protocol versions pass the transcripts and the SDK
  client, but the revision texts were not compared method by method.
- PK-MCP-058 with a validating client: see D-01.
- Later-phase halves as `traceability.md` classifies them: PK-MCP-057
  and PK-PERF-003 (PK1-P5); the shared-server halves of PK-MCP-002,
  -041, -045, -051, -054, -071, -077, -080, -081, -088; the lock and
  upstream halves of PK-MCP-030, -032, -042, -089, -090, -092; the
  reference-host measurement of PK-PERF-001, -002, -004 (PK1-P8).
- The plan's `tests/component` and `tests/conformance` directories are
  folded into `tests/unit` (task brief); the acceptance suite was never
  read or run by this track.

## Integration loop 1 — returned findings

`git merge feat/pk1-p2-cli-impl` (commit `6e1c2873`) first; 517 tests
passed after the merge.

| Finding | Fix | Test |
|---|---|---|
| IL3-02 | an empty `concept`, and a `section` that is empty or longer than 1024 characters, are `mcp-context-serving.invalid-argument` with `evidence.argument`, in the shared operations, so `explain ""` and `get TYPE NAME --section ""` report the same. This decides D-04 for these two arguments; a well-formed unknown value keeps `ontology.unknown-concept` and `content-kinds.unknown-section` | `test_il3_02_*` |
| IL3-07 | `get` at level 2 of an item that is served without content (an invalid item, for example a Skill with a link that leaves the repository) fails with `content-kinds.unknown-section` for every key, on MCP and CLI; levels 0 and 1 still show the invalid form | `test_il3_07_*`, `test_content_cannot_change_tools_or_run` (real link) |
| IL3-08 | `validate` with a `kind` (MCP) or TYPE operand (CLI) that names an instance concept validates the draft and reports `ontology.instance-kind` with `data` `{kind, outcome: invalid}`, as without the operand; a draft without `kind` takes the concept of the call; a name that is neither kind nor concept stays `content-kinds.unknown-kind` | `test_il3_08_*` |
| IL3-06 | `processkit:health` is the first entry of `resources/list` and counts against its page; a page holds at most the page size (N-12 withdrawn) | `test_il3_06_*` |
| PK-MCP-040 | cooperative cancel: a serving request checks its cancel flag at the start of a tool call, before and after assembly of `get_context` and `list`, before matching, and before the draft is validated against the repository; a cancelled request ends with `cli.interrupted` (never sent: the scheduler already answered) and stores nothing in the cache. The load of a new snapshot is not interruptible; it is shared by all requests and bounded by the repository size | `test_a_cancelled_request_stops_at_the_next_boundary` |

Readings: the CLI compares the TYPE operand of an instance concept by
its exact name (`validate WorkItem`); `validate workitem` stays
`content-kinds.unknown-kind`. A `section` over 1024 characters is a
length failure like the empty one.

Tests after loop 1: `uv run pytest -q` 522 passed; ruff and the
generator check clean.

## Shutdown defect of the stdio server (returned after loop 1)

- Observed: the server process sometimes ended with SIGABRT (-6) at end
  of input. Reproduced with standard error captured (200 sessions of
  six pipelined requests, 16 at a time, before the fix): 87 aborts
  with "Fatal Python error: _enter_buffered_busy: could not acquire lock
  for <_io.BufferedWriter name='<stdout>'> at interpreter shutdown",
  and 75 sessions lost one or more responses.
- Cause: `Scheduler._work` marked the scheduler idle before it wrote
  the response. `StdioServer.run` waited for idle at end of input and
  returned, so the interpreter finalized while a daemon request thread
  was still writing to standard output (abort), or before it wrote
  (lost response).
- Fix (`mcp/scheduler.py`, `mcp/stdio.py`, `mcp/framing.py`,
  `mcp/serve.py`, `cli/main.py`):
  1. a response is written before its request stops counting as
     running, so "idle" means answered and written;
  2. ordered shutdown in `StdioServer.close()`: stop admitting and
     cancel what runs (`Scheduler.stop`), close the writer under its
     lock (a write in progress ends first, later writes are dropped),
     end and join the watchdog, join the request threads for at most
     two seconds; the log sink is closed the same way, so no thread of
     the server can hold a standard stream when the process exits;
  3. at end of input the admitted requests are answered first (each
     bounded by the request timeout), then the exit code is 0;
  4. a signal abandons the running requests, writes nothing further,
     and gives the cli@v1 exit codes: 143 for SIGTERM, 130 for SIGINT
     (this replaces the N-25 default of exit code 0 on a signal); the
     handler stops raising once the shutdown has started; a signal that
     arrived while the command was starting is honoured before serving;
  5. a request thread that a signal kept from starting is skipped when
     the threads are joined (it raised `RuntimeError` in the first
     version of the fix, found by the new stress test).
- Tests (`tests/unit/mcp/test_shutdown.py`): write-before-idle;
  `stop` cancels and silences; a signal inside `submit`; 48 real
  sessions closed with five requests in flight (exit 0, six lines, empty
  standard error); 24 real sessions ended by SIGTERM or SIGINT with
  requests in flight (143 or 130, complete lines only, no "Fatal", no
  traceback).
- Evidence after the fix: 400 pipelined sessions, 16 at a time: 400
  times exit 0 with six responses; 400 signalled sessions: 200 times
  143 and 200 times 130; 36 runs of the whole unit suite, six at a
  time (`pytest -q -p no:cacheprovider tests/unit`): 36 times "527
  passed".
- Not covered: a signal before Python has installed the handlers
  (during interpreter start and imports) ends the process by the
  signal itself, as for every command.

## Independent verification round 1 — returned findings

| Finding | Result | Test |
|---|---|---|
| V-01 (major) | fixed. `[briefing] budget-bytes` must be a TOML integer: `4096.0`, `4.096e3`, a boolean, a string, or an array is `cli.config-invalid-value` (`evidence.key` `briefing.budget-bytes`) when `processkit.toml` is loaded, so `validate`, `config view`, `get context`, every repository command, and the start of `mcp serve` refuse it; a server that is already running reports a blocked state. Cause: JSON Schema counts `4096.0` as an integer, and `briefing.budget` then fell back to the default. The fallback is removed. Audit: `briefing.budget-bytes` is the only numeric project key; the operator loader already required `type(value) is int` for every integer key; a test now feeds a float and a boolean to every integer key of both layers | `test_v01_*` |
| V-02 | not changed on this branch, as instructed: the `lock` health check still passes before PK1-P4 whether or not a lock file exists (D-03). PK1-P4 replaces the no-upstream adapter and its verification covers the check | — |
| V-03 | no code change (owner): see D-01. Proposed change: `mcp-context-serving@v2` publishes a self-contained output schema (references moved into `$defs`), or the owner defers with a named release gate | pinned by `test_the_sdk_client_can_use_the_server` |
| V-04 | fixed. A cursor is accepted only as the exact string the server issues: the form `^[A-Za-z0-9_-]{1,512}$` over the whole string, strict base64url, no padding, canonical content, a position of at least 1 and below the length of the result. Trailing `=`, inserted or appended characters, another spelling of the same content, and positions at or beyond the end are `cursor-invalid` for `list` on MCP and CLI and for `resources/list` and `prompts/list` | `test_v04_*` |
| V-05 | no code change (owner): the fallback form has no smaller form, so with a very long `Pinned profiles:` line it can exceed `briefing.budget-bytes` (N-09 c) although `briefing.observable` says the size never exceeds the budget. Proposed change: `mcp-context-serving@v2` either states that the fallback form is exempt and bounded by the profile names, or defines how the pinned line is shortened | — |
| V-06 | fixed. When the inputs moved during each of the three loads, the read is discarded: the request gets a blocked state (`data` null, `revision` and `generation` null, health `working-copy` `unavailable`) with the retryable diagnostic `mcp-context-serving.working-copy-changing` (`nextAction` `rerun`), nothing is cached, and the next request loads again. The code is interim and outside the contract, like `cli.command-unavailable`; proposed change: `mcp-context-serving@v2` names the code | `test_v06_*` (forces the race) |
| V-07 | fixed: `docs/dependencies.md` lists the development dependency `mcp` and its use | — |
| V-08 | fixed: the verification column of `traceability.md` names the test files that exist | — |
| V-09 | fixed: `docs/reference/mcp-server.md` (generated) describes the lifecycle, the JSON-RPC error codes with their diagnostics, cancellation and timeout, the end of the server with its exit codes, and the start refusals | generator drift test |
| V-10 | fixed: the v0 MCP commands of the README (`mcp serve --transport …`, `mcp proxy`, per-skill servers) are marked as v0 only and point to the v1 section | — |

Risk notes for PK1-P5, closed here:

- `Context.for_request` copies `config_diagnostics`, so requests share
  no mutable list (`test_request_contexts_do_not_share_*`).
- The access set of the local principal allows exactly the rows its
  digest covers: both verbs on every item given, valid or not
  (PK-ACC-046). Before, the digest covered valid items only while
  `may` allowed everything, so two different sets could share a digest.
  The digest of a repository with invalid items changes with this; its
  cache keys and cursors change accordingly.

Left to PK1-P5 as instructed: per-caller scheduler state, cursor
authentication, and cache partitioning.

Tests after verification round 1: `uv run pytest -q` 541 passed; ruff
and the generator check clean.
