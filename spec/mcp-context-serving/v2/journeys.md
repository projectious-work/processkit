# MCP context serving — acceptance journeys

Journeys 1 and 2 are release acceptance journeys 5 and 7 of the #197
baseline. Every journey runs against the exact release artifacts, in a
temporary Git repository with synthetic data, no ambient credentials or user
configuration, and an MCP test client that records the server instructions,
`tools/list`, and every tool result. Identifiers are those of
`interfaces.yaml`; result shapes are those of `schemas/`.

Shared fixture "governed project": a project repository whose
`processkit.toml` declares `profiles = ["service", "documentation"]`, with:

- Standard `always-on`: `spec.alwaysOn` true, applicability `["*"]`, two
  rules;
- Standard `release-rules`: applicability `["service"]`, trigger
  `release checklist`;
- Standard `doc-style`: applicability `["documentation"]`, trigger
  `ticket`;
- ProcessSpecification `ticket-handling`: no applicability, label
  `area=support`, trigger `new ticket`, states `new`, `triaged`, `done`;
- Skill `triage-ticket`: applicability `["*"]`, trigger `ticket triage`;
- MCPServer entry `issue-tracker`: label `area=support`, trigger
  `issue tracker`.

All items are in the root Container, committed, locked, and fetched, with a
working-copy revision R1. The governed project has no `[selection]` table
unless a journey adds one.

## 1. Harness over stdio without instruction or skill files (release journey 5)

Preconditions: the governed project; the harness configuration contains only
the processkit MCP server entry; no instruction file, skill directory, or
plugin exists in the repository or the harness configuration.

Steps:

1. Start the harness, which runs `processkit mcp serve --stdio`.
2. Read the server instructions at connection.
3. Call `get_context(task="triage a new ticket", profiles=["service"])`
   and run `processkit get context --task "triage a new ticket" --profile
   service -o json`.
4. Call `get(kind="Skill", name="triage-ticket", level=1)` and
   `get(kind="ProcessSpecification", name="ticket-handling", level=2,
   section="triaged")`.
5. List the repository tree and harness configuration directory.

Expected results:

- The instructions have the full form of `briefing.format`: the
  `Revision:` line names R1; `## Always-on rules` holds the two rules of
  `always-on`; `## Index` lists `always-on`, `release-rules`, `doc-style`,
  `ticket-handling`, `triage-ticket`, and `issue-tracker` in kind order;
  `## Start of a task` tells the agent to call `get_context`.
- The result validates against `schemas/output-get_context.schema.json`,
  its `data` against `schemas/context-result.schema.json`, and `isError` is
  false. `data.items` are, in this order: `always-on` (bases `always-on`
  and `profile` `*`), `release-rules` (`profile` `service`),
  `triage-ticket` (`profile` `*`, `trigger` `ticket triage`), and
  `ticket-handling` (`trigger` `new ticket`). Every entry has trust
  `instruction`, level-0 `item` members, and `status` in the
  `listStatus` shape. `excluded.items` holds exactly `doc-style` with
  reason `profile`; there is no `excluded.pinned`. `issue-tracker` appears
  nowhere. `revision` names R1 and `data.cacheKey` matches
  `^sha256:[0-9a-f]{64}$`.
- The CLI envelope's `data` equals the tool's `data`, and its diagnostics
  equal the tool's diagnostics.
- Step 4 returns the skill with `disclosure.body` at level 1 and only the
  `triaged` state in `disclosure.section` at level 2, each with full
  `status`.
- No instruction file, skill directory, plugin, or vendor rule file was
  created; `git status --porcelain` is empty; the server opened no network
  listener and made no outbound connection.

Covers: PK-PROD-004, PK-PROD-008, PK-PROD-014, PK-MCP-001,
PK-MCP-002, PK-MCP-010, PK-MCP-020, PK-MCP-033, PK-MCP-044, PK-MCP-052 (by
contrast: no pin, full index), PK-MCP-058, PK-MCP-059, PK-MCP-060,
PK-MCP-070, PK-MCP-082, PK-MCP-083, PK-MCP-084, PK-MCP-087.

## 2. Cache hit and invalidation (release journey 7)

Preconditions: the governed project served over stdio with an operator
configuration that sets `logging.level = "debug"`.

Steps:

1. Call `get_context(task="triage a new ticket", profiles=["service"],
   level=1)` twice, then once as `get_context(task="  Ticket NEW a
   triage!", profiles=["service", "service"], level=1)`.
2. Change one input at a time and repeat the call after each: (a) commit an
   edit to `release-rules` (new revision R2); (b) update the lock to a
   different upstream pin and fetch; (c) change the argument `level` to 0.
3. Restart the server and repeat the step-1 call against R1 content.

Expected results:

- The three step-1 calls return byte-identical results with the same cache
  key, revision, and `generation`. The log has one
  `mcp-context-serving.cache-miss` and then two
  `mcp-context-serving.cache-hit` records for that cache key; the results
  carry no cache state.
- Each change in step 2 yields a new cache key and a fresh result reflecting
  the change (new revision R2 or the new lock); no stale entry is returned.
- Entries are ordered by basis tier, kind, namespace, and name, identically
  on every call.
- Time of day and the history of earlier calls do not change any result or
  cache key.
- Step 3 returns output byte-identical to step 1 for equal inputs.

Covers: PK-PROD-006, PK-PROD-007, PK-MCP-030, PK-MCP-031, PK-MCP-032,
PK-MCP-033, PK-MCP-042, PK-MCP-078, PK-MCP-080, PK-MCP-086.

## 3. Level-by-level disclosure, resources, prompts, and explain

Preconditions: the governed project served over stdio.

Steps:

1. Call `list(kind="Standard")` and `processkit get Standard -A -o json`;
   repeat with the selector `area=support` on `ProcessSpecification`
   (`-l area=support`).
2. Call `get` for `release-rules` without `level`, at levels 0 and 1, and
   with `section` set to one section id; call it with `level=2` and no
   section, and with `level=0` and a section; compare with
   `processkit get Standard release-rules`.
3. Read the resource `processkit://root/Standard/release-rules`.
4. List the MCP prompts and get `Skill/triage-ticket`.
5. Call `explain(kind="Standard", name="release-rules")` and
   `get_context(kinds=["Role"])`.

Expected results:

- `list` returns level-0 entries ordered by name, `nextCursor` null, and
  equals the CLI result; the selector filters identically.
- `get` without `level` returns level 1; with `section` it returns level 2;
  `level=2` without a section and `level=0` with a section fail with
  `mcp-context-serving.invalid-argument`. Each result equals the CLI.
- The resource content equals the `data` of `get` at level 1.
- The prompts are named `ProcessSpecification/ticket-handling` and
  `Skill/triage-ticket`, have no arguments, and the prompt message text
  equals the item's resource content (recommended behavior).
- `explain` data validates against `schemas/explain-result.schema.json`
  with `applicability.profiles` `["service"]`, `withinPin` null,
  `withinSelection` true, and `exclusionReason` null; its
  `item.status.provenance.visibility` is `internal` (the governed project
  has no `[downstream]` table).
- `get_context(kinds=["Role"])` fails with
  `mcp-context-serving.invalid-argument`.

Covers: PK-PROD-008, PK-PROD-014, PK-MCP-021, PK-MCP-023, PK-MCP-061,
PK-MCP-065, PK-MCP-067, PK-MCP-068, PK-MCP-082.

## 4. Fixed, read-only tool set

Preconditions: the governed project, plus a Standard named `write_file`
whose content describes a tool, and an MCPServer entry with a reachable test
endpoint that records connections.

Steps:

1. Run `initialize`, call `tools/list`, and compare it to the release's
   published tool schemas.
2. Call `validate(kind="Standard", content=<draft text>)` with a valid and
   an invalid draft.
3. Call `get_context` and `list(kind="MCPServer")`.
4. Inspect the repository and the test endpoint.

Expected results:

- `initialize` accepts protocol versions `2025-06-18` and `2025-11-25`.
- `tools/list` returns exactly `get_context`, `list`, `get`, `explain`,
  `validate`, `ontology` with the published names, descriptions, the
  input schema of each tool equal to its `schemas/input-<tool>.schema.json`
  and the output schema equal to its `schemas/output-<tool>.schema.json`,
  and the annotations of `protocol.tool_annotations`; the `write_file`
  item adds or changes nothing.
- `validate` returns outcome `valid`, then outcome `invalid` with the
  violations as diagnostics and `isError` true; it writes no file
  (`git status --porcelain` empty, no new files under `.processkit/`
  holding the draft).
- The catalogued endpoint received no connection.

Covers: PK-MCP-003, PK-MCP-022, PK-MCP-024, PK-MCP-064, PK-MCP-066,
PK-MCP-093, PK-PROD-022, PK-PROD-025.

## 5. Briefing budget and stability

Preconditions: the governed project with 200 additional synthetic skills,
each with one label, and `briefing.budget-bytes` set below the size of the
full form but above the summarized form.

Steps:

1. Connect three times as the same principal at the same revision and
   record the instructions.
2. Raise the budget above the full form size and reconnect.
3. Set the budget to 4096 and give `always-on` rules of 5000 bytes in
   total; reconnect.
4. Set `briefing.budget-bytes = 1000` and run `processkit config view`.
5. Restore the budget of step 2, set the text of the first rule of
   `always-on` to `"\tKeep\r\n\nlogs\u2028short. "` (JSON escapes) and
   the `spec.title` of `release-rules` to `"Release\nrules"`, commit, and
   reconnect.

Expected results:

- The three briefings are byte-identical, at most the budget in UTF-8
  bytes, and in the summarized form: `## Index (summarized)` with one
  count line per kind and one per label, the always-on rules, and the
  `get_context` instruction.
- With the larger budget the full form appears.
- Step 3 gives the fallback form and logs
  `mcp-context-serving.briefing-over-budget`.
- Step 4 fails with `cli.config-invalid-value`.
- Step 5: the rule line reads `- <rule.id> <rule.level>: Keep logs
  short.` on one line (`briefing.format.single_line_text`: inner runs of
  control and line separator characters become one space, outer ones and
  outer white space are removed), and the index line of `release-rules`
  starts with `- Standard/root/release-rules: Release rules - `.

Covers: PK-MCP-010, PK-MCP-011, PK-MCP-012, PK-MCP-069, PK-MCP-070.

## 6. Excluded items respect access

Preconditions: a shared server (`access-control@v1`) serving the governed
project; principal A may get and list all Standards; principal B may get
and list `release-rules` but not `doc-style`.

Steps:

1. As A and as B, call `get_context(task="ticket", profiles=["service"])`
   and `list(kind="Standard")`.

Expected results:

- A's `get_context` result reports `doc-style` in `excluded.items` with
  reason `profile`.
- B's results do not mention `doc-style` in any field, count, or reason;
  B's result is identical to one from a repository without `doc-style`.

Covers: PK-MCP-044, PK-MCP-045, PK-MCP-041, PK-MCP-091.

## 7. Pagination

Preconditions: the governed project with 250 synthetic Standards.

Steps:

1. Call `list(kind="Standard")` without `limit`; follow `nextCursor` to the
   end.
2. Repeat step 1.
3. Call `list(kind="Standard", limit=7)` and follow cursors, changing
   `limit` to 9 for one page.
4. Commit a change, then reuse a cursor from step 3.
5. Call `list` with `limit=0`, with `limit=201`, with a cursor from step 1
   on `kind="Skill"`, and with the cursor `abc`.

Expected results:

- Step 1 pages hold 50 entries each except the last; every Standard
  appears exactly once; the last page has `nextCursor` null.
- Step 2 returns byte-identical pages and cursors.
- Step 3 pages hold at most 7 (or 9) entries, in the same order as step 1,
  with no gap or repeat.
- Step 4 fails with `mcp-context-serving.cursor-stale`; no page mixes
  generations.
- Step 5 fails with `mcp-context-serving.invalid-argument` twice, then
  `mcp-context-serving.cursor-invalid` twice.

Covers: PK-MCP-049, PK-MCP-050, PK-MCP-042, PK-MCP-062, PK-MCP-063.

## 8. Serve-time pinned profiles

Preconditions: the governed project. For steps 5 and 6, a shared server
with operator configuration `mcp.group-profiles` binding group
`release-eng` to `["service"]` and group `writers` to
`["documentation"]`; principals C (in `release-eng`), D (in no listed
group, may read everything except `release-rules`), and E (in both
groups).

Steps:

1. Run `processkit mcp serve --stdio --profile marketing`.
2. Run `processkit mcp serve --stdio --profile service`; connect twice and
   record the briefing.
3. Call `get_context(task="triage a new ticket")`,
   `get_context(task="ticket", excluded=true)`, `list(kind="Standard")`,
   `list(kind="Standard", excluded=true, limit=2)`, and
   `get_context(profiles=["documentation"])`.
4. Run `processkit mcp serve --http --listen <addr> --profile service`;
   connect as D and call `list(kind="Standard")`.
5. Run the shared server without `--profile`; connect as C and as E and
   call `get_context(task="ticket")`.
6. Run the shared server with `--profile documentation`; connect as C and
   call `get_context(task="ticket")`.

Expected results:

- Step 1 exits with code 2 and `mcp-context-serving.unknown-profile`.
- Both briefings are byte-identical, carry the line `Pinned profiles:
  service` and the revision, and index only `always-on`, `release-rules`,
  `ticket-handling`, `triage-ticket`, and `issue-tracker`.
- In step 3, `doc-style` is never an entry. Without `excluded`, results
  carry `excluded.pinned` with `count` 1 (for `get_context(task="ticket")`
  and `list`), `listed` false, and a `reference` equal to the sha256 of
  `["service"]` in RFC 8785; `excluded.items` is empty. With
  `excluded=true`, `doc-style` appears in `excluded.items` with reason
  `pinned-profile`, and in `list` it counts against `limit=2`.
  `get_context(profiles=["documentation"])` returns no item with a
  `profile` basis and reports the warning
  `mcp-context-serving.profiles-outside-pin`. Cache keys differ from the
  unpinned server's keys for the same caller arguments.
- Step 4: D does not receive `release-rules` despite the pin, and the
  pinned count does not include it.
- Step 5: C receives only items within `service`; E receives items within
  `service` or `documentation`, including `doc-style`.
- Step 6: C receives items within `documentation` only.

Covers: PK-MCP-051, PK-MCP-052, PK-MCP-053, PK-MCP-054, PK-MCP-055,
PK-MCP-056, PK-MCP-057, PK-MCP-072, PK-MCP-073, PK-MCP-074, PK-MCP-075,
PK-MCP-076, PK-MCP-077, PK-MCP-090.

## 9. Change detection and consistent generations

Preconditions: the governed project served over stdio; a client issuing
`get_context` in a loop.

Steps:

1. While the loop runs, commit a change touching two items, then update the
   lock, then delete and rebuild `.processkit/` via `processkit fetch`.

Expected results:

- Every result reflects entirely the old or entirely the new state of each
  change; no result mixes items from two generations; the first request
  that starts after a change reflects it without restarting the server.
- `generation` changes with each content change and is equal for results
  of equal content, including after the cache rebuild.

Covers: PK-MCP-042, PK-MCP-092.

## 10. Health and diagnostics

Preconditions: the governed project; variants (a) all upstreams fetched,
(b) one locked upstream not fetched, (c) the working copy removed after
start, (d) one invalid Standard added.

Steps:

1. Start the stdio server in each variant and read `processkit:health`.
2. In variant (a) and (b), start the shared server and request
   `GET /healthz`.
3. Call `get(kind="Standard", name="release-rules", level=3)` twice.

Expected results:

- The report validates against `schemas/health-report.schema.json` and
  lists the five checks in order. (a) `healthy`, every check `passed`;
  (b) `blocked`, `upstreams-fetched` `failed` with code
  `cli.upstream-not-fetched` and `content` `unavailable`; (c) `blocked`,
  `working-copy` `failed` and every later check `unavailable`; (d)
  `degraded`, `content` `failed`. No report contains an item name or a
  count.
- `GET /healthz` reports the same state.
- The server runs in the foreground and exits with its parent; no service
  unit, daemon, or background process remains.
- Step 3 returns `mcp-context-serving.invalid-argument` in the cli@v1
  diagnostic shape with category, scope, and next action, identical on
  both calls.

Covers: PK-MCP-043, PK-MCP-046, PK-MCP-047, PK-MCP-048, PK-MCP-085,
PK-MCP-088, PK-MCP-089.

## 11. Request limits and caller isolation

Preconditions: a shared server serving the governed project with operator
configuration `mcp.max-request-bytes = 4096`,
`mcp.max-concurrent-requests = 2`, `mcp.request-timeout-seconds = 1`;
principals A and B with different access; a test hook that slows assembly
beyond one second.

Steps:

1. Send a 5000-byte request, a slowed request, and three concurrent
   slowed requests; call an unknown tool.
2. Run interleaved concurrent `get_context` calls as A and B, including
   calls that produce diagnostics.
3. Put `[mcp]` with `max-request-bytes = 1` in `processkit.toml`; set
   `mcp.max-request-bytes = 0` in the operator file.

Expected results:

- The oversized request gets HTTP 413 and a body valid against
  `schemas/rpc-error.schema.json` with code -32600 and
  `mcp-context-serving.request-too-large`; the slowed request gets -32001
  `mcp-context-serving.request-timeout`; the third concurrent request gets
  HTTP 503 with `Retry-After: 1` and -32000
  `mcp-context-serving.concurrency-limit`; the unknown tool gets -32602
  `mcp-context-serving.unknown-tool`. Each body is at most 8192 bytes and
  the server keeps serving.
- No result or diagnostic for A contains B's data or diagnostics, and vice
  versa.
- Step 3 fails with `cli.config-unknown-key` and then
  `cli.config-invalid-value`.

Covers: PK-MCP-040, PK-MCP-041, PK-MCP-071, PK-MCP-081.

## 12. Performance objectives

Preconditions: the corpus and reference host of `performance.method`.

Steps:

1. Measure stdio start to served briefing.
2. Measure uncached and cached `get_context` latencies.
3. Run the shared server and drive it with the open-loop schedule of
   `performance.method.concurrency`: 50 principals, each sending one
   `get_context` request per second for 60 s, alternating the cached and
   the uncached class.

Expected results (recommended objectives; a miss is reported, not a
failure of correctness):

- Startup under 2 s; cached within 50 ms; uncached within 500 ms; under
  the request rate of step 3 the p95 of each class, measured from the
  scheduled send time, meets the same targets.
- The release evidence records every item of `performance.method.evidence`,
  including the achieved send rate, the late sends, and the misses.

Covers: PK-PERF-001, PK-PERF-002, PK-PERF-003, PK-PERF-004.

## 13. Validating client accepts every result (release journey 5)

Preconditions: the governed project with one invalid Standard added; the
stdio server; the `mcp` Python SDK at version 2.3.0 installed in an
environment without network access; a second client that validates every
`structuredContent` with python-jsonschema `Draft202012Validator` and an
empty `referencing.Registry` (`protocol.validating_clients`).

Steps:

1. Connect with the SDK client (`ClientSession`), call `list_tools`, and
   inspect every `inputSchema` and `outputSchema`.
2. With the SDK client, call each of the six tools once successfully
   (`get_context(task="ticket")`, `list(kind="Standard")`,
   `get(kind="Standard", name="release-rules")`,
   `explain(kind="Standard", name="release-rules")`,
   `validate(kind="Standard", content=<valid draft>)`, `ontology()`), and
   `ontology(concept="Standard")`.
3. With the SDK client, call each tool so that it fails:
   `get_context(level=3)`, `list(kind="Standard", limit=0)`,
   `get(kind="Standard", name="missing")`,
   `explain(kind="Standard", name="missing")`,
   `validate(kind="Standard", content=<invalid draft>)`,
   `ontology(concept="Nothing")`.
4. Repeat steps 2 and 3 with the second client.

Expected results:

- Every `inputSchema` and `outputSchema` has `type` `object` at its root
  and is self-contained: every `$ref` starts with `#`, and there is no
  `$dynamicRef`. Each equals the content of its file in `schemas/`.
- No call in steps 2 and 3 raises an error in the SDK client; the SDK
  returns `structuredContent` for each successful call.
- In step 3 every result has `isError` true. `data` is null, except for
  `validate`, whose `data.outcome` is `invalid`. The error codes are, in
  call order, `mcp-context-serving.invalid-argument` (twice),
  `mcp-context-serving.item-not-found` (twice), the draft's validation
  codes, and `ontology.unknown-concept`.
- The second client accepts every result of steps 2 and 3, including the
  `isError` results, and no client made a network request.
- Every result's `apiVersion` is `mcp.processkit.projectious.work/v2`.

Covers: PK-MCP-058, PK-MCP-093, PK-MCP-094, PK-MCP-066, PK-PROD-004.

## 14. Selection pins the stdio server and the CLI

Preconditions: the governed project, whose `processkit.toml` declares
`profiles = ["service", "documentation", "operations"]`, with a Standard
`on-call` with applicability `["operations"]` and trigger `ticket`, and
the table:

```toml
[selection]
profiles = ["service"]
languages = ["operations"]
```

For step 5, a shared server (`access-control@v1`) serving the same
repository, principal A may read everything.

Steps:

1. Run `processkit mcp serve --stdio` without `--profile`; connect twice
   and record the briefing.
2. Call `get_context(task="ticket")` and
   `get_context(task="ticket", excluded=true)`, and run
   `processkit get context --task ticket -o json` and
   `processkit get context --task ticket --excluded -o json`.
3. Call `list(kind="Standard")` and run `processkit get Standard -o json`.
4. Call `get(kind="Standard", name="doc-style")` and
   `explain(kind="Standard", name="doc-style")`.
5. As A on the shared server without `--profile`, call
   `get_context(task="ticket")` and connect for the briefing.
6. Set `languages = ["cobol"]` and run `processkit validate -o json`,
   `processkit mcp serve --stdio`, and `processkit get context -o json`.

Expected results:

- 1: both briefings are byte-identical, carry the line `Pinned profiles:
  operations, service`, and index `always-on`, `on-call`, `release-rules`,
  `ticket-handling`, `triage-ticket`, and `issue-tracker`, not
  `doc-style`.
- 2: each MCP result equals the CLI result's `data` and diagnostics.
  `on-call` is an entry with a `profile` basis `operations`; `doc-style`
  is never an entry; `excluded.pinned` has `count` 1 and a `reference`
  equal to the sha256 of `["operations","service"]` in RFC 8785; there is
  no `excluded.selection` (no exclusion is declared). With `excluded`
  true, `doc-style` is in `excluded.items` with reason `pinned-profile`.
- 3: `doc-style` is not listed; the CLI and MCP results are equal.
- 4: `get` returns `doc-style`; `explain` reports `withinPin` false,
  `withinSelection` false, and `exclusionReason` null.
- 5: the shared server applies no selection: the briefing has no
  `Pinned profiles:` line and indexes `doc-style`; `doc-style` is an entry
  of the result (basis `trigger` `ticket`, no profile filter applies); the
  result has neither `excluded.pinned` nor `excluded.selection`.
- 6: `validate` fails (exit code 1) with
  `mcp-context-serving.selection-unknown-profile`, evidence
  `{profile: "cobol", key: "languages"}`; `mcp serve --stdio` refuses to
  start with the same code (exit code 1); `get context` fails with it.

Covers: PK-MCP-095, PK-MCP-096, PK-MCP-097, PK-MCP-100, PK-MCP-052,
PK-MCP-055, PK-MCP-065, PK-MCP-072, PK-CLI-007 (cli@v2).

## 15. Exclusions with a reason

Preconditions: the governed project; `triage-ticket` has `spec.final`
true; a governing repository `downstream-check` that declares the governed
project as its only upstream (fetched and locked after each step that
commits the project).

Steps:

1. Add to the project:

   ```toml
   [[selection.exclude]]
   item = "Standard/release-rules"
   reason = "This project ships no releases."
   ```

   Commit, start `processkit mcp serve --stdio`, read the briefing, call
   `get_context(task="release checklist ticket", profiles=["service"])`,
   the same with `excluded=true`, `list(kind="Standard")`,
   `list(kind="Standard", excluded=true, limit=2)`, and
   `explain(kind="Standard", name="release-rules")`.
2. Run `processkit validate -o json` in the project.
3. In `downstream-check`, run `processkit fetch`,
   `processkit lock --update`, and `processkit get Standard -o json`.
4. Add an exclusion of `Skill/triage-ticket` (final) and one of
   `Standard/missing`. Run `processkit validate -o json`, then call
   `get_context(task="ticket triage")` over stdio.
5. Add a second exclusion of `Standard/release-rules`; run
   `processkit validate -o json`.

Expected results:

- 1: the briefing index does not list `release-rules`. Without
  `excluded`, the results carry `excluded.selection` with `count` 1 (for
  `get_context` and for `list`) and `digest` equal to `sha256:` and the
  hex SHA-256 of `["Standard/release-rules"]` in RFC 8785, and
  `release-rules` appears in no entry and in no `excluded.items`. With
  `excluded=true`, `release-rules` is in `excluded.items` with reason
  `selection` (not `profile`), and in `list` it counts against `limit=2`.
  `explain` reports `withinSelection` false and `exclusionReason` `This
  project ships no releases.`. No result has `excluded.pinned`.
- 2: validation succeeds; `release-rules` is validated like every item.
- 3: `downstream-check` lists `release-rules`: the selection does not
  change what the project provides downstream.
- 4: validation fails (exit code 1) with
  `mcp-context-serving.exclusion-final` for `Skill/triage-ticket` and
  reports `mcp-context-serving.exclusion-unknown-item` as a warning for
  `Standard/missing`. Over stdio, `triage-ticket` is still an entry
  (the exclusion is not applied), the result carries both codes as
  warnings with `isError` false, and `excluded.selection.digest` covers
  `["Standard/missing","Standard/release-rules"]`.
- 5: validation fails with `cli.config-invalid-value`.

Covers: PK-MCP-095, PK-MCP-096, PK-MCP-098, PK-MCP-099, PK-MCP-101,
PK-MCP-065, PK-MCP-073.

## 16. `--profile` within and outside the selection

Preconditions: the governed project with `[selection] profiles =
["service"]`.

Steps:

1. Run `processkit mcp serve --stdio --profile documentation`.
2. Run `processkit mcp serve --stdio --profile marketing`.
3. Run `processkit mcp serve --stdio --profile service`, read the
   briefing, and call `get_context(task="ticket")`.
4. While the server of step 3 runs, change the selection to
   `profiles = ["documentation"]` and call `get_context(task="ticket")`.
5. Remove `[selection]`, run `processkit mcp serve --stdio --profile
   documentation`, and call `get_context(task="ticket")`.

Expected results:

- 1: the process exits with code 2 and
  `mcp-context-serving.profile-outside-selection`, evidence
  `{profile: "documentation"}`.
- 2: exit code 2 with `mcp-context-serving.unknown-profile` (checked
  first).
- 3: the server starts; the briefing line is `Pinned profiles: service`.
- 4: the call fails with `mcp-context-serving.profile-outside-selection`
  and `isError` true.
- 5: the server starts and pins `documentation` as in v1 behaviour.

Covers: PK-MCP-097, PK-MCP-075, PK-MCP-051.

## Verified by component tests only

- **PK-MCP-034:** the v1 half (matching limited to declared triggers,
  profiles, labels, and paths) is observed through match bases in journeys 1
  and 2, but proving that no lexical or semantic signal influenced ranking
  needs assembly tests over crafted inputs; the clause about later ranking
  applies only once such ranking exists.
- **PK-MCP-079:** journeys observe the cache key's form, equality, and
  change; recomputing the exact preimage needs the generation's file
  digests, which an assembly test computes directly.
- **PK-MCP-093 (equivalence):** that each `output-<tool>.schema.json`
  accepts exactly the documents described by `tool_results` and the
  tool's data schema is checked by a schema test over a corpus of valid
  and invalid documents for every tool; journeys 4 and 13 observe the
  published schemas and their use.
