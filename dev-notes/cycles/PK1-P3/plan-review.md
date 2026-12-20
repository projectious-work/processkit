# PK1-P3 — plan review

Gate §4 of the spec-driven development cycle
(`.standards/spec-driven-development-cycle.md`). Reviewer: Claude Opus 5.5
(`claude-opus-5-5`, Anthropic), an independent agent that did not write
the plan and did not receive the author's reasoning. Round 1 of at most 2.

Reviewed drafts: `baseline.md`, `traceability.md`, `plan.md` in this
directory, as of commit `ec7fb6eb` plus the untracked cycle directory.
Baseline read: `spec/mcp-context-serving/v1` (requirements, interfaces,
journeys, all ten schemas, overview for contradiction only), the
stdio-applicable parts of `spec/security/v1`, the consumed parts of
`cli@v1`, `content-kinds@v1`, and `access-control@v1`,
`../PK1-P2/traceability.md` and `plan-amendments.md`, `../PK1-P2/plan.md`
(architecture), `docs/v1/architecture.md`,
`docs/v1/verification-and-release.md`,
`.standards/agent-native-product-interfaces.md`,
`.standards/agent-execution-budget.md`, and `roadmap.yaml` (PK1-P3 to
PK1-P8). Of `tests/acceptance/` only `conftest.py` was read.

Freeze check re-run: no drift for the eight frozen versions.

## Verdict

**Approve with amendments.**

The plan is well structured: every in-scope requirement has exactly one
owning work package, the dependency graph is sound, the invariants are
the right ones, and the decision to implement the MCP protocol in the
package is justified. One blocking defect (F-01: the JSON-RPC envelope
would be parsed with the content parser limits, so `validate` would
reject legitimate drafts) and eight major findings must be amended before
§5. Approval under §5 also needs the owner's decisions on the essential
ambiguities (E-01, E-02 narrowed, and the new F-01 reading) and on the
deferral hand-off. These were already named as preconditions in
`baseline.md` section 6.

## 1. Requirement inventory check (by script)

Extraction: list items `- **PK-<AREA>-<NNN>:**` after removing HTML
comments, from both `requirements.md` files. Handed-over set: every
PK1-P2 row that is "deferred to PK1-P3", or "in scope (part)" with a
remainder naming P3. The `security@v1` rows among them are counted in the
security table.

| Check | Result |
|---|---|
| `mcp-context-serving@v1` IDs | 81, unique, each exactly once in `traceability.md` |
| `security@v1` IDs | 27, unique, each exactly once |
| handed-over IDs | 15 (PK-STD-005, PK-CLI-001, -007, -040, -041, PK-MODEL-045, -057, -061, -062, PK-STORE-003, PK-CONT-004, -012, -019, -022, PK-PROD-005), each exactly once; equal to the set selected from the PK1-P2 matrix |
| rows with an ID not extracted | none |
| total rows | 123 |
| classification counts | 71 in scope, 37 in scope (part), 15 deferred (P4 2, P5 11, P8 2), 0 not applicable; equal to the drafts |
| plan ↔ matrix ownership | the requirement lists of WP3-01 to WP3-13 name exactly the 108 in-scope rows, each with the owner the matrix gives |

The matrix is complete. The disagreements are about classification
(section 2), not about coverage.

## 2. Classification

I classified every row myself. I agree with every row except these:

| Row | Draft | My classification | Reason |
|---|---|---|---|
| PK-MCP-092 | in scope | in scope (part): working copy and `processkit.lock` bytes now; the local upstream cache P4 | the requirement names the local cache, which P4 owns; this matches PK-MCP-042 (F-02) |
| PK-MCP-030, -032, PK-PROD-006 | part: "the lock input is null until P4" | part: the lock *file* enters now through `generation.lockDigest`; P4 adds the resolved lock and the upstream items | `generations.identifier` defines `lockDigest` as the SHA-256 of the `processkit.lock` bytes, null only when the file is absent (F-02) |
| PK-MCP-042 | part: lock changes P4 | part: working copy and lock file now; the local cache and fetch P4 | as above |
| PK-MCP-048 | in scope | in scope, but the planned tests cover only `mcp-context-serving.*` codes | "every diagnostic" includes every reused code the server returns (F-04) |
| PK-PERF-001, -002, -004 | part, P8 remainder needs owner approval | part, P8 remainder **has** roadmap authority | `roadmap.yaml` PK1-P8 lists `mcp-context-serving@v1` and `security@v1`; `baseline.md` section 2 says the reverse (F-12) |

The rows marked "deferred" are deferred with explicit authority (the
roadmap entry for PK1-P5 lists `security@v1`, and the PK1-P2
`plan-amendments.md` hand-off covers PK-SEC-018 and -028), or they carry
an approval request to the owner (PK-MCP-057, PK-PERF-003, and the P4 and
P5 halves of the `mcp-context-serving@v1` rows). No row requires a
specification change before implementation can start. Rows that remain
blocked by an unresolved decision: PK-CLI-001, PK-MCP-085 (E-01);
PK-MCP-023 and -067 for the missing-resource error (E-02); PK-SEC-004,
-021, and -022 on the MCP side, and PK-MCP-022 and -064 for large drafts
(F-01).

## 3. Journeys and schemas

Every in-scope journey step maps to a work package:

- mcp/J1: WP3-07, -04, -12, -13.
- mcp/J2 steps 1, 2a, 2c, and 3: WP3-06. Step 2b is P4, except the lock
  file digest (F-02).
- mcp/J3: WP3-10, -05, -03.
- mcp/J4: WP3-01, -09, -10, -13.
- mcp/J5: WP3-07. Step 4 is P2 (consumed).
- mcp/J7: WP3-05 with WP3-02.
- mcp/J8 steps 1 to 3: WP3-12, -03, -04, -05, -07.
- mcp/J9 commit step: WP3-02.
- mcp/J10 variants a, c, d and step 3: WP3-08, -03, -12.
- security/J1 step 2, J2 step 1, J4, J8 step 5: WP3-13.
- security/J3 step 3: WP3-09.
- security/J3 step 2 (MCP half): see F-01.
- cli/J5, J12 step 5, J13 step 4: WP3-12 and -13.
- content-kinds/J2 step 3: WP3-10, with the test gap noted in F-10.
- content-kinds/J6 and J7: WP3-07, -04, -13.

Every schema has an owner: `tool-result` and `rpc-error` WP3-09;
`tool-inputs` WP3-01 and -03; `context-result` WP3-04; `list-result`
WP3-05; `explain-result` WP3-05; `validate-result` WP3-10 (P2 operation);
`health-report` WP3-08; `project-config` and `operator-config` are
consumed from P2 (A-07).

## 4. Findings

### F-01 (blocking) — Content parser limits applied to the JSON-RPC envelope

Spec: `security@v1` `input_limits.inputs` (MCP requests are bounded by
the limits that `mcp-context-serving@v1` owns; the parser limits apply to
files, drafts, and configuration), `limits.parser` (`limits.string-bytes`
262144), and security/J3 step 2; `mcp-context-serving@v1` PK-MCP-022,
PK-MCP-064, PK-MCP-081, and `limits` (`mcp.max-request-bytes`, "read at
most to the limit plus one byte").

`plan.md` section 4.8 and WP3-09 parse every message "with the bounded
JSON reader of P2 (depth, members, string limits)". The `content`
argument of `validate` holds the whole draft as one JSON string. Every
draft over 256 KiB would then fail at the protocol layer, although
`limits.file-bytes` allows 1 MiB. The rejection would also come with an
undefined code. Separately, security/J3 step 2 expects
`security.limit-exceeded` for the 2 MiB and 100 MiB drafts over MCP.
With the default `mcp.max-request-bytes` of 2 MiB, both messages are
over the request limit, so PK-MCP-081 and `limits.on_exceed` give
`mcp-context-serving.request-too-large` (-32600). The drafts miss this
cross-specification conflict, which is essential: an acceptance author
can derive either code.

Amendment:

1. Bound the envelope by `mcp.max-request-bytes` only for sizes and
   string lengths. Keep a structural guard of depth and members on the
   envelope; on failure answer -32600 with `security.limit-exceeded` and
   `id` null.
2. Pass the `content` string unchanged to the P2 bounded draft reader.
   That reader checks the size against `limits.file-bytes` first and
   gives `security.limit-exceeded` with `evidence.limit`
   `limits.file-bytes` in a tool result.
3. Add this as essential item E-04 with the interim reading of
   section 6, and route it to the owner with E-01 and E-02.
4. Add WP3-09 and WP3-10 tests: a 300 KiB valid draft validates; a
   1.5 MiB draft gives `security.limit-exceeded` as a tool result; a
   draft whose message exceeds `mcp.max-request-bytes` gives -32600
   `request-too-large`; the deep, wide, and long-string drafts of
   security/J3 give one `security.limit-exceeded` each as a tool result.

### F-02 (major) — The lock digest is not null before P4

Spec: `interfaces.yaml` `generations.identifier` (`lockDigest`: the
SHA-256 of the `processkit.lock` bytes, or null), `watched_inputs`, and
`cache_key.preimage` (contains `generation`); PK-MCP-030, -032, -042,
-092.

`baseline.md` section 2 ("the lock digest is `null`") and `plan.md`
section 4.4 (`Snapshot` "lock digest (null before P4)") contradict the
formula. The formula needs no inheritance logic. WP3-02 already plans a
test where a lock file that appears gives a new generation, so the plan
contradicts itself. A repository that has a `processkit.lock` would get a
wrong `generation` and wrong cache keys.

Amendment: `Snapshot.lock_digest` is the SHA-256 of the
`processkit.lock` bytes whenever the file exists (re-check A-04 against
the P2 `revision.py`). The probe watches the file. Reclassify the rows
as in section 2. Add a WP3-02 test: editing the lock bytes changes
`generation` and the `get_context` cache key. P4 adds only resolution,
the local cache, and the lock and upstream health.

### F-03 (major) — The `threading` rule contradicts the session design

Spec: PK-ARCH-010, PK-ARCH-011; P2 architecture rule (the core imports
no I/O module).

Section 4.1 says `threading` is used only in `processkit.mcp`. Sections
4.4 and I-14 put a lock around `SnapshotManager` (single-flight load)
and around the result cache, both in `core/serving`. A-14 assumes
`threading` is allowed in the core. As written, the architecture test of
WP3-01 either fails or must be weakened without a record.

Amendment: state one rule. Recommended: `core/serving/session.py`,
`snapshot.py`, and `cache.py` may import `threading` for `Lock` and
`Event` only (no threads started, no I/O). Every other core module
imports no `threading`. The architecture test enforces this allow-list.
The alternative is a `LockFactory` port. Record the choice as a frozen
interface at C0.

### F-04 (major) — PK-MCP-048 tested only for one specification's codes

Spec: PK-MCP-048 ("every diagnostic … evidence, and a next action");
PK-MCP-085; cli@v1 `diagnostic.schema.json` (`evidence` and
`nextAction` optional).

The MCP server returns many reused codes: `security.*`, `content-kinds.*`,
`ontology.*`, `storage.*`, `cli.*`. N-03 and the WP3-01 test cover only
`mcp-context-serving.*`. Because of PK-CLI-001, the CLI must carry the
same diagnostics, so a gap in the catalog is a gap on both interfaces.

Amendment: in WP3-01, assert that every code in the packaged diagnostic
catalog has a `nextAction`. In WP3-10, assert that every diagnostic in
the results of the handler test corpus has `evidence`, possibly `{}`
after redaction or size capping, and a `nextAction`. Extend N-03 to "every
code the server can return". Report any P2 catalog entry without a next
action at C0.

### F-05 (major) — E-03 measured too late; a risk, not an ambiguity

Spec: `protocol.output_schema`; `tool-result.schema.json` (absolute
`$ref`s); PK-MCP-058; PK-SEC-005.

The contract is unambiguous: publish the frozen schema unchanged. E-03
does not stop an acceptance author, so it does not affect
test-readiness. It is a probable interoperability defect. Common client
SDKs validate `structuredContent` against `outputSchema`, and a
validator that does not fetch remote references cannot resolve the
absolute `$ref`s. The plan measures this only in WP3-10 (wave 4).
Mitigation (2) of section 2 also depends on the same SDK client, so the
component tests of WP3-12 could fail for this reason alone.

Amendment: move E-03 to the risk register as a "suspected specification
defect". Run the measurement in WP3-01, before C0: build the generated
manifest and a sample `structuredContent`, then run the SDK's
client-side output validation against them. No server is needed. Report
the result at C0 so the owner can decide (a §7 change, or acceptance)
before wave 4. Record in WP3-12 that SDK-client component tests are
skipped with a reason, not weakened, if the owner accepts the defect.

### F-06 (major) — E-02 conflicts with `tool_results.argument_errors`

Spec: `interfaces.yaml` `tool_results.argument_errors` ("tool result with
`isError` true and `mcp-context-serving.invalid-argument` (not a
JSON-RPC error)"); `errors.owned` `unknown-tool` (-32602);
`rpc-error.schema.json` (description: only request limits, unknown
tools, and unparsable messages).

E-02 maps "invalid `params` of `tools/call`" to -32602 with
`invalid-argument`, and WP3-10 tests "`arguments` missing or not an
object" without an expected outcome. An `arguments` member of the wrong
type is an argument error, so the contract makes it a tool result. A
missing `arguments` member is optional in MCP and means `{}`.

Amendment: (a) `arguments` absent means `{}`. (b) `arguments` present
but not an object gives a tool result with `isError` true and
`invalid-argument` (`evidence.argument` `arguments`). (c) `params` not an
object, or `name` missing or not a string, gives -32602 with
`unknown-tool`. (d) For `resources/read` and `prompts/get` of a missing
item, WP3-09 records the error codes that the texts of both MCP versions
give. The codes there are SHOULD-level, and the closed enum of
`rpc-error.schema.json` does not reach these methods, whose errors are
outside the schema's described scope. Keep -32602 with `item-not-found`
only if neither version requires otherwise, and state that choice as the
proposed `@v2` change.

### F-07 (major) — The pin-exclusion set has two owners

Spec: PK-MCP-044, -072, -073; `matching.excluded_pinned`;
`pagination.excluded_true`.

WP3-04 owns the exclusion report of `get_context`. WP3-05 owns "the list
half" of the same rows. Both run in parallel in wave 2, and each would
implement "the same call without the pin" (N-04) on its own. If they
diverge, `excluded.pinned.count` differs between `get_context` and
`list`, and between `list` and `resources/list`.

Amendment: one function, `profiles.pin_partition(items, pinned,
caller_filter)`, returns the in-pin, pin-excluded, and profile-excluded
sets. WP3-03 owns it (wave 1). WP3-04 and WP3-05 consume it. Move the
N-04 corner test to WP3-03.

### F-08 (major) — File ownership gaps

Spec: cycle standard §2 (each file has one owning task).

- `tests/fakes/repos.py`: WP3-01 owns `tests/fakes/`, and WP3-04 adds
  the governed project there. Assign the fixture to WP3-01, or give
  WP3-04 its own `tests/fakes/governed.py`.
- `docs/reference/mcp-server.md` is marked "generated" in section 4.2
  but owned by WP3-13, and no generator module is named. Decide whether
  it is generated or written by hand, and name the owner of the
  generator.
- `tools/generate.py` (the P2 registry of generators) must register
  `tools/gen/mcp_tools.py`. Name WP3-01 as its owner for this change.
- `src/processkit/_data/diagnostics.json` and `_data/release.json` are
  regenerated if A-06 or A-15 fail. Name WP3-01.

### F-09 (major) — Equivalence of inputs the CLI parses itself

Spec: PK-CLI-001, PK-MCP-085, PK-CLI-049; cli@v1 `mcp_mapping`
(`type_resolution`), `commands[get context].check` ("data is
byte-identical"); cli/J5.

These points are missed ambiguities:

- whether `get context --kind K` is resolved like TYPE (case-insensitive,
  plurals, short names) and which code `--kind widget` gives on the CLI;
- `--level x` or `--limit x`, which the CLI rejects with
  `cli.invalid-option-value` before any operation;
- what "byte-identical `data`" means when the CLI pretty-prints its
  envelope.

I-16 answers the last point only for the equivalence suite.

Amendment: add N-27. Default: `--kind` uses the TYPE table, and a name
that resolves to no kind is `content-kinds.unknown-kind`. Values the CLI
cannot convert to the tool's argument type stay CLI parser errors and
are outside the "same input" of PK-CLI-001. Byte identity is between the
RFC 8785 serialization of the parsed CLI `data` and the MCP text item.
The WP3-13 equivalence table lists only inputs that are representable on
both interfaces, and it names its cases.

## 5. Minor findings

**F-10 (minor) — Test gaps.** Add these tests:

- WP3-13: no task text, draft bytes, or operator secret-pattern value
  appears in a log record or an rpc error (I-21, PW-AGENT-043).
- WP3-06 or WP3-13: equal bytes from two processes that run with
  different `PYTHONHASHSEED` values.
- WP3-11: a duplicate in-flight request id.
- WP3-10: diagnostics of the MCP `validate` tool carry `file` `-`, as
  content-kinds/J2 step 3 requires for equality with `validate -f -`.
- WP3-10: `prompts/get` for a Standard name, which has no prompt.
- WP3-10: negative resource URIs (wrong case of the kind, an extra
  segment, percent-encoding, a query string, `..`).
- WP3-08: health under N-10 while the working copy is blocked.

**F-11 (minor) — Two composition roots.** `mcp/serve.py` repeats root
selection, configuration loading, and the logging sink. Global options
(`--root`, `--config`, `PROCESSKIT_*`) could then resolve differently
for `get context` and `mcp serve`, which would break PK-CLI-041. Have
`cli.main` build the P2 `Context` (or its bootstrap function) once and
pass it to `mcp.serve`. Owner: WP3-12.

**F-12 (minor) — Hand-off text.** `baseline.md` section 2 says that no
later roadmap entry lists `mcp-context-serving@v1`. PK1-P8 lists it and
`security@v1`, so the P8 remainders (PK-PERF-001, -002, -004) already
have authority. Correct the text. The approval request then covers only
the P4 and P5 halves.

**F-13 (minor) — Accuracy of the decision record.** Section 2 states
two facts that were not verified: the SDK imports an HTTP stack at import
time, and the SDK HTTP transport is session-oriented. The SDK also
offers a stateless Streamable HTTP mode. Verify both claims or remove
them. The decision rests on the other rows (section 7 of this review).

**F-14 (minor) — N-11 and the P2 no-upstream adapter.** P2 reports
`cli.upstream-not-fetched` for a project that declares an upstream.
N-11 instead makes `lock` `unavailable`. Use the P2 outcome for
`upstreams-fetched` (failed, `cli.upstream-not-fetched`), which is what
journey 10 variant b expects, and make `lock` pass when the lock file is
absent and no upstream is declared. Otherwise CLI reads and health
disagree on the same repository.

**F-15 (minor) — E-01 completeness and regression.** Extend the E-01
table to `list.namespace` with an invalid pattern (equal to the P2
behaviour of `get TYPE -n BAD`), an unknown `section`
(`content-kinds.unknown-section`), and an unknown `concept`
(`ontology.unknown-concept`). The argument check moves into the path the
CLI also uses, so at C4 the integration owner re-runs the cli@v1
acceptance journeys that P2 passed.

**F-16 (minor) — Execution budget.** Section 8 allows "at most two
implementation sub-agents" while the acceptance track runs, beside an
implementing agent. Depending on how the implementing agent is counted,
that is four agents at once. State the count so that it is at most
three (`agent-execution-budget.md`).

**F-17 (minor) — N-24 needs a stated default.** Because of PK-MCP-058,
attaching item diagnostics to `get_context` and `list` would set
`isError` on every result of a degraded repository. Decide at C0, before
WP3-04 starts, and record the default. Recommended default: the item is
reported with `status.validation.outcome` `invalid` and no diagnostics,
unless the P2 `list` operation already attaches them. In that case
equality with P2 wins, and the defect goes to the owner.

## 6. Ambiguities

| Item | Real | "Essential" right | Interim reading best supported | Note |
|---|---|---|---|---|
| E-01 | yes | yes | yes, with F-15 | see below |
| E-02 | yes | only for `resources/read` and `prompts/get` of a missing item; the other cases are defaults | partly; amend per F-06 | |
| E-03 | the risk is real | no: the contract is unambiguous | yes (publish unchanged) | F-05 |
| N-01 | yes | no | yes: PK-SEC-019 and security `limit_configuration` rank over mcp `limits` prose and J11 step 3 | the mcp `limits` comment and `errors.reused` are defects too |
| N-02 | yes | no | yes | owner sign-off at C0 |
| N-03 | yes | no | scope too narrow | F-04 |
| N-04 | yes | no | yes: the letter of PK-MCP-073 and the schema text of `count`; report `matching.excluded_profile` as the defect | F-07 for ownership |
| N-05 to N-08 | yes | no | yes | |
| N-09 | yes | no | yes | (b) is a good reading |
| N-10 | yes | no | yes | |
| N-11 | yes | no | partly | F-14 |
| N-12 to N-23 | yes | no | yes | N-16 and N-17 are good catches |
| N-24 | yes | no | undecided | F-17 |
| N-25, N-26 | yes | no | yes | |

**E-01 judgement.** The reading follows the hierarchy:

- `profiles` and PK-MCP-075, `cursor` and PK-MCP-063, and the MCP
  `kind` and PK-CONT-019 are cases where a numbered requirement gives a
  more specific code than the interface prose of `errors.owned`.
- For `kinds` in `get_context`, the schema enum and PK-MCP-082 agree on
  `invalid-argument`.
- For `name` and `namespace` in `get` and `explain`, no numbered
  requirement gives a code. Two readings of the same rank remain:
  `errors.owned` `invalid-argument` (schema failure) and `item-not-found`
  (a missing item). cli/J12 step 3 and PK-MCP-085's equality obligation
  decide for `item-not-found` on both interfaces.

A pattern-invalid name cannot exist as an item, so this reading reveals
nothing (PK-ACC-023).

**Missed ambiguities:**

- E-04, essential: MCP drafts over the request or parser limits (F-01).
  Interim reading: the envelope is bounded by `mcp.max-request-bytes`
  and a structural guard. A draft is bounded by `limits.file-bytes` and
  the parser limits, as a tool result with `security.limit-exceeded`. A
  message over `mcp.max-request-bytes` is -32600 `request-too-large`,
  so at default limits the 2 MiB and 100 MiB drafts of security/J3
  step 2 give `request-too-large` over MCP. The numbered PK-MCP-081
  ranks over the journey. Proposed change: `security@v2` journey 3
  step 2 uses a draft between the two limits.
- N-27, not essential: CLI-parsed inputs and the meaning of "byte
  identical" (F-09).
- N-28, not essential: the lock file digest before P4 (F-02). This is a
  plan defect rather than an ambiguity.

## 7. Architecture conformance and the in-package MCP decision

The layering of section 4.1 conforms to PK-ARCH-010 and -011 and to
PW-AGENT-010 and -011:

- one core;
- adapters without core logic;
- the principal and the pin enter only through `ServingSession.request`;
- no SDK type in the core.

PK-ARCH-013 is met by one hand-written source, `mcp-tools.json`,
resolved against the frozen schemas with a drift check. PK-ARCH-014 is
met by in-memory, disposable caches (N-18). F-03 is the only
inconsistency.

**Decision to implement MCP in the package: endorsed.** Four facts
decide it:

- the closed, size-bounded error object of PK-MCP-081 and
  `rpc-error.schema.json`;
- reading at most limit + 1 bytes per message;
- immediate rejection with -32000 and timeout with -32001 under the
  server's own scheduler;
- the exact two-version table of PK-MCP-066.

An SDK would own all four. No new runtime dependency is a further
benefit (PK-SEC-011, -031). The method set is small and closed by
`protocol.capabilities`. The mitigations are adequate: golden
transcripts per protocol version, an independent SDK client, and the
acceptance client. They need two conditions:

1. WP3-09 checks the texts of both protocol versions for the methods in
   the table. This covers the lifecycle, the error codes of
   `resources/read` and `prompts/get` (F-06 d), and the rule that stdio
   messages contain no embedded newline.
2. Because of F-05, the SDK client may be unusable until E-03 is
   decided. The golden transcripts must then stand alone as the gate.

## 8. Sequencing, MECE, and tests

The sequencing is sound. Wave 1 is file-disjoint. Wave 2 depends
correctly on WP3-03, and F-07 moves the shared pin logic there. WP3-06
waits for 02, 04, and 05. The adapter work waits for the session. The
checkpoints carry the right owner actions.

MECE holds for requirements (section 1). For files, it holds except for
F-08.

The test plan is strong:

- determinism by shuffled input order, repeated runs, cache on and off,
  and a fake clock;
- invalidation for each single input;
- access-hiding negatives with a restricting fake;
- injection through a tool named `write_file` and line breaks in the
  briefing;
- bounded errors without request bytes;
- runtime no-network and no-write proofs.

The gaps are F-01, F-04, and F-10.

## 9. Test-readiness

- **`mcp-context-serving@v1`** is test-ready once the owner accepts, or
  replaces, the interim readings of E-01, E-02 (missing resource and
  prompt), and E-04. Every other conflict found (N-01, N-04, journey 11
  step 3) is settled by the hierarchy without inventing a code. Until
  those decisions exist, §5 approval is blocked, as `baseline.md`
  section 6 already states.
- **`security@v1`**, stdio parts: test-ready under the E-04 reading.

## 10. Amendment checklist

| Finding | Severity | Owner of the change |
|---|---|---|
| F-01 | blocking | plan author: section 4.8, WP3-09, WP3-10, baseline E-04 |
| F-02 | major | plan author: baseline section 2, plan section 4.4, WP3-02, traceability rows |
| F-03 | major | plan author: section 4.1, WP3-01 |
| F-04 | major | plan author: N-03, WP3-01, WP3-10 |
| F-05 | major | plan author: risks, WP3-01, C0 |
| F-06 | major | plan author: E-02, method table, WP3-10 |
| F-07 | major | plan author: WP3-03, -04, -05 |
| F-08 | major | plan author: section 4.2, WP3-01, -04, -13 |
| F-09 | major | plan author: N-27, WP3-13 |
| F-10 to F-17 | minor | plan author |
