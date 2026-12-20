# PK1-P3 — independent implementation verification, round 2

Gate: §8 and §9 of `.standards/spec-driven-development-cycle.md`, the
last verification round of this cycle. Verifier: Claude Opus 5.5
(`claude-opus-5-5`), the round-1 verifier, still independent of the
implementation. Worktree: branch `feat/pk1-p3-mcp`, commit `d593ee88`
(the merge of the round-1 corrections in `e41ef9cf`). Date: 2026-11-12.

Baseline: as in `verification-1.md`. Decisions of the integration owner
taken as given: V-02 is not fixed on this branch and goes to PK1-P4;
V-03 and V-05 are specification inconsistencies for the owner.

## Verdict

**Implementation accepted; phase completion conditional on owner
records.** No blocking or major implementation finding remains. V-01,
V-04, V-06, V-07, V-08, V-09, and V-10 are closed; I re-ran each
reproduction and tried variants built to break the fixes. Targeted
regression probes found no regression. Four items remain, and none
needs code on this branch:

1. The owner decides V-03 (`outputSchema` that validating clients
   cannot resolve). This is still a major specification inconsistency.
2. The owner decides V-05 (the fallback briefing can exceed the budget).
3. The deferral of the `lock` health check to PK1-P4 (V-02) is
   recorded in the hand-off with the owner's confirmation.
4. The cycle record states the three new interim readings
   (R2-01).

The phase can close when 1 to 4 are recorded.

## What was run

- `uv run pytest -q`: 541 passed. `tools/generate.py --check`: clean.
  `uv lock --check`: clean. `tests/acceptance/mcp`: 214 passed, no
  skips. The coordinator reports 1193 acceptance tests in total; I ran
  the MCP part only. In round 1 the other 979 passed, and the round-1
  corrections do not touch them except through configuration loading,
  which I probed directly.
- My own stdio client (the same as in round 1) and new probe scripts,
  in temporary Git repositories. Every result was validated against
  `tool-result.schema.json`, the per-tool `data` schemas, and cli@v1
  `diagnostic.schema.json`; every JSON-RPC error against
  `rpc-error.schema.json`.

## Round-1 findings re-verified

| Finding | Result | Evidence |
|---|---|---|
| V-01 | closed | `budget-bytes` as `4096.0`, `4.096e3`, `4096.000000001`, `inf`, `nan`, `1e400`, `true`, `"4096"`, `[4096]`, an inline table, or a date: `validate`, `config view`, and the start of `mcp serve` all fail with `cli.config-invalid-value`, exit 1. TOML integer forms `4_096`, `0x1000`, `0o10000`, `0b1000000000000`, `+4096` are integers and give the summarized form, 751 bytes. `-0` and `99999999999999999999` fail the range. A running server whose budget becomes `4096.0` answers with `cli.config-invalid-value` and `processkit:health` reports `blocked`. Operator integer keys (`mcp.*`, `limits.*`, `transport.*`) refuse `10.0`, `true`, and `1e1`, and accept `0x10` as 16. |
| V-04 | closed | For `list`: trailing `=` or `==`, inserted `....`, an appended or dropped character, lower-casing, a newline, a non-ASCII digit, JSON with spaces, and positions 0, -1, 5.0, 63 (end), 64, and 10^30 are all `cursor-invalid`. The issued string and an in-range position (62) are accepted; the latter is an issued cursor for another `limit`, which `pagination.cursor.limit_may_change` allows. Changed selector, pinned instead of unpinned server, or a `list` cursor given to `resources/list` or `prompts/list`: `cursor-invalid`. Changed generation: `cursor-stale` with `rerun`; after reverting the content the cursor is valid again; it is valid in a second process. The CLI equals MCP for the issued, padded, end, and in-range cursors. |
| V-06 | closed | 800 Standards; a writer rewrites every file in bursts while `list` (limit 200) runs for 40 s. Result: 18 answers, each with one version in every summary (no torn result); 34 answers with `mcp-context-serving.working-copy-changing`. That result validates against the schemas, has `isError` true, `data`, `revision`, and `generation` null, and `nextAction` `rerun`. Health during churn: `working-copy` `unavailable`, state `blocked`. 2.5 s after the writer stops, the next request serves the final version and health is `healthy`. |
| V-07 | closed | `docs/dependencies.md` names `mcp` as a development dependency and says where it is used. |
| V-08 | closed | Every test file and directory that `traceability.md` names exists. The two folded directories are mentioned only to say they were folded. |
| V-09 | closed | `docs/reference/mcp-server.md` matches what I observed for the lifecycle, the error table (including -32603 for `resources/read` and `prompts/get` in a blocked state, while `resources/list` lists only `processkit:health` and `prompts/list` is empty), cancellation, timeout, the exit codes 0/143/130, and start refusals (no root 3, missing operator file 3, usage 2, unknown profile 2, invalid configuration 1, nothing on stdout). |
| V-10 | closed | The README marks the `--transport` daemon, `mcp proxy`, and per-skill servers as v0 only and links to the v1 section. |
| V-02 | deferred | Unchanged: a `processkit.lock` holding `garbage` still yields `lock` `passed`, state `healthy`. See "Deferral of V-02". |
| V-03 | owner | Unchanged. The `mcp` SDK `call_tool` still fails with "Unresolvable"; this is pinned by a unit test. A proposed change is recorded in the implementation log. |
| V-05 | owner | Unchanged. A proposed change is recorded in the implementation log. |

## Readings chosen by the implementer

- **`mcp-context-serving.working-copy-changing`.** I accept it as an
  interim reading. It replaces a result that could mix two states
  (forbidden by PK-MCP-042) with a retryable environment failure. It
  has the cli@v1 diagnostic shape, a `nextAction` (PK-MCP-048), and is
  marked "interim … not part of any contract" in the catalog. It
  extends the code list of `errors`, so it must reach the owner as a
  proposed change (R2-01).
- **Cursors accepted only as the exact issued string.** I accept it.
  It closes PK-MCP-063 and the cursor half of PK1-P5 risk 5. An
  in-range forged position decodes to a cursor that a request with
  another `limit` would have issued, so it reveals nothing new.
- **The local access set allows exactly the rows of its digest.** I
  accept it, and it closes PK1-P5 risk 1. It follows PK-ACC-046 ("every
  item") over `access_set.local_principal` in `interfaces.yaml`
  ("every valid item"); baseline N-21 recorded that conflict. Observed
  in a repository with one invalid Standard: the served `cacheKey`
  equals the preimage computed with a digest over all items, and
  differs from one computed with a digest over valid items only. A
  numbered requirement outranks interface prose, so PK-MCP-079 and
  PK-MCP-080 stay satisfied under this reading. The result is still a
  visible difference from the published `access_set` text, so the
  conflict needs an owner record and a proposed `access-control@v2`
  correction (R2-01).

## Deferral of V-02

The integration owner classifies PK-MCP-047 and PK-MCP-089 (lock half)
as closed by deferral to PK1-P4.

**Is it acceptable?** Yes as a disposition, but not yet as evidence:

- Acceptable because before PK1-P4 nothing in processkit writes or
  reads a lock, and PK1-P4 replaces the no-upstream adapter that
  produces the outcome.
- The current behaviour still reports `healthy` for a lock file the
  server cannot evaluate. That is known and pre-release.
- The evidence is incomplete for three reasons:
  - Only the implementation log records the disposition (V-02, D-03).
  - `plan-amendments.md` says PK1-P4 does not list
    `mcp-context-serving@v1`, so remainders reach P4 "in the P4 and P5
    cycle baselines and need the owner's confirmation".
  - The traceability rows of PK-MCP-047 and PK-MCP-089 still name only
    the `lock` and `upstreams-fetched` failure cases as P4 work, not
    the present-but-unevaluated lock.
- To close it, the hand-off must carry the exact obligation: with a
  lock file present and no lock evaluation, `lock` is not `passed`.
  The PK1-P4 verification must check it, and the owner must confirm.

## Regression probes

| Area | Observed |
|---|---|
| Shutdown at end of input | 120 sessions, 12 in parallel, each with `initialize` and 8 pipelined `get_context` calls, input closed at once: 120 times exit 0 with 9 JSON lines, empty stderr |
| Signals after start | 200 sessions, 12 in parallel. SIGTERM or SIGINT sent 0–50 ms after 8 pipelined requests, once the `initialize` response had arrived: 100 times 143, 100 times 130, every stdout line complete JSON, empty stderr. The single-session probe (request in flight) gives 143 and 130 within 0.9 s. |
| Signals during start | Sent 250–450 ms after process start, before serving: some sessions end by the signal itself (-15, -2), and SIGINT then prints a Python traceback to stderr (R2-02) |
| Limits | `max-concurrent-requests = 2`, `request-timeout-seconds = 1`: third request -32000 at once, two -32001 at 1.05 s, no late result. 5000-byte line at 4096: -32600. A cancelled request gets no answer. Exit 0 at end of input with a request in flight. |
| Determinism | initialize, eight tool calls, and `resources/list` byte-identical across `PYTHONHASHSEED` 0, 1, 12345, random. Equal normalized tasks give a cache hit. Log events unchanged. |
| CLI parity | 27 `get context` argument combinations: `data`, diagnostics, and revision equal to `get_context` (0 differences). `list` against `get TYPE -A` with exchanged cursors: equal. |
| Isolation | 60 pipelined mixed requests byte-identical to the same requests sent one at a time |
| Hostile arguments | the round-1 corpus of 80 calls gives the same codes. Every result is schema-valid. `git status` unchanged. |

## Counts

108 in-scope rows. I did not classify the 15 rows deferred by
`traceability.md`.

| Classification | Rows |
|---|---|
| satisfied | 104 |
| partially satisfied (remainder closed by deferral to PK1-P4) | 2 |
| not satisfied | 0 |
| not applicable | 0 |
| unverifiable | 0 |
| specification inconsistency | 2 |
| **Total** | 108 |

Changes since round 1:

- PK-MCP-069, PK-MCP-063, and PK-MCP-042 are now satisfied.
- PK-MCP-011 is now a specification inconsistency: the V-01 part is
  fixed and only V-05 remains.
- PK-MCP-047 and PK-MCP-089 are partially satisfied, with the
  remainder deferred to PK1-P4.
- PK-PROD-004 is unchanged.

By source:

- `mcp-context-serving@v1`: 75 satisfied, 2 deferred-in-part, 2
  inconsistencies.
- `security@v1`: 14 satisfied.
- Handed over from PK1-P2: 15 satisfied.

## Requirements not satisfied

| ID | Classification | Evidence | Required closure |
|---|---|---|---|
| PK-PROD-004 | specification inconsistency | The `mcp` SDK client rejects every `tools/call` result ("Unresolvable" `$ref` in the frozen `outputSchema`, V-03). The server follows `protocol.output_schema` exactly. | Owner decision: `mcp-context-serving@v2` with a self-contained output schema, or a deferral that names the release gate. Record it in the cycle record. |
| PK-MCP-011 | specification inconsistency | V-01 is fixed. With 120 pinned profiles of 44 characters, the fallback form is 5 865 bytes at budget 4096 (V-05). `briefing.format.fallback` mandates the full pinned line; `briefing.observable` forbids exceeding the budget. | Owner decision on the proposed change in the implementation log. Record it. |
| PK-MCP-047 | partially satisfied; remainder deferred to PK1-P4 | `lock` is `passed` for an unevaluated `processkit.lock` (V-02, D-03) | Hand-off entry in the PK1-P4 baseline naming this obligation and its check; owner confirmation |
| PK-MCP-089 | partially satisfied; remainder deferred to PK1-P4 | Same observation | As PK-MCP-047 |

## Findings

### R2-01 (minor) — New readings are not recorded for the owner

Evidence:

- `plan-amendments.md` ("Interim readings pending owner decision")
  still lists only E-01, E-02, E-04, and N-01.
- The development note's "Remaining" list names E-03 but not:
  - V-05;
  - the V-02 deferral;
  - the interim code `mcp-context-serving.working-copy-changing`;
  - the N-21 resolution, under which the local access-set digest
    covers every item, unlike the text of access-control@v1
    `access_set.local_principal`.
- These four appear only in the implementation log's round-1 table and
  risk notes.
- The note's "Remaining" list also still says the operations do not
  poll the cancel flag. That has been wrong since integration loop 1
  (cooperative cancel), and the regenerated reference now documents
  the opposite.

Expected: §9 requires every non-satisfied result to have an explicit
closure, and §10 requires follow-up work with explicit ownership and
location. Each item the owner must decide needs a recorded entry with
its proposed specification change. The development note must describe
the delivered behaviour.

### R2-02 (minor, pre-existing) — A signal during start-up prints a traceback

Reproduction: start `processkit mcp serve --stdio` and send SIGINT
about 0.3 s later, before the server answers `initialize` (Python
still importing).

Observed: exit by signal (-2) and a Python traceback on stderr. SIGTERM
at the same moment exits -15 without output.

Expected: cli@v1 exit codes 130 and 143 and no traceback. The
implementation log already lists this as "not covered" (signal before
the handlers are installed). The reference "End of the server" does not
mention it. The traceback contains no request content, so this is a
low-severity follow-up candidate, not a gate item.

## Return to implementation track

Contract terms only.

1. Record, as items the owner must decide, each with its proposed
   specification change:
   - the self-contained tool output schema (PK-PROD-004, PK-MCP-058);
   - the fallback briefing against the budget (PK-MCP-011);
   - the diagnostic code for a working copy that keeps changing during
     a read (PK-MCP-042, `errors`);
   - the access set of the `local` principal covering every item,
     invalid ones included (PK-ACC-046 against
     `access_set.local_principal`).
2. Carry the `lock` health obligation into the PK1-P4 baseline with the
   owner's confirmation: while a lock file exists that processkit cannot
   evaluate, the `lock` check is not `passed` (PK-MCP-047, PK-MCP-089).
3. Make the development note describe the delivered cancellation
   behaviour.
4. Owned follow-up candidate, not required for this phase: a
   termination signal that arrives while the server is still starting
   gives the cli@v1 exit code without a traceback (cli@v1 exit codes),
   or the reference states the exception.

No re-verification of code is needed for items 1 to 3. The integration
owner checks the records.
