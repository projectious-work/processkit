# PK1-P3 — baseline

Step 0 of the spec-driven development cycle
(`.standards/spec-driven-development-cycle.md`). Companion files:
[`traceability.md`](traceability.md) (requirement inventory) and
[`plan.md`](plan.md) (implementation plan). Status: draft for the plan
review of §4. Nothing here changes a specification.

The code of PK1-P1 and PK1-P2 is not in the repository yet. This baseline
plans against the architecture of
[`../PK1-P2/plan.md`](../PK1-P2/plan.md) as amended by
[`../PK1-P2/plan-amendments.md`](../PK1-P2/plan-amendments.md). The
assumptions that must be re-checked when that code lands are in
`plan.md` section 3.

## 1. Frozen specification versions

Frozen in #212 (commit `ee2efce4`, `status = "frozen"`, `FREEZE.sha256`,
tags `spec/mcp-context-serving/v1` and `spec/security/v1`).

| Version | Role in this cycle |
|---|---|
| `mcp-context-serving@v1` | contract, everything a stdio server and `processkit get context` make observable |
| `security@v1` | contract for the stdio-applicable parts: content as data, MCP input limits, no network, discovery without credentials |

Freeze check, run before wave 0 and at every integration checkpoint:

```sh
for s in mcp-context-serving security cli content-kinds ontology \
    repository-storage access-control inheritance; do
  (cd spec/$s/v1 && sha256sum -c FREEZE.sha256 --quiet) || echo "DRIFT $s"
done
```

Result on 2026-11-11 at `ec7fb6eb`: no drift for `mcp-context-serving`
and `security`.

## 2. Scope

In scope: `processkit mcp serve --stdio [--profile NAME]...` over the
application core of PK1-P2; the connection briefing; the six tools
`get_context`, `list`, `get`, `explain`, `validate`, `ontology`; the
resources `processkit://<namespace>/<kind>/<name>` and
`processkit:health`; the prompts for Skills and ProcessSpecifications;
applicability by triggers, profiles, labels, and paths; deterministic
assembly with a cache; generations and change detection; request limits
on stdio; pinned profiles from `--profile`; and `processkit get context`
returning exactly the MCP result.

Out of scope, owned by later phases:

| Later phase | Owns | This cycle leaves |
|---|---|---|
| PK1-P4 `inheritance@v1` | upstreams, lock, fetch, profiles of locked upstreams, lock as assembly input, lock and upstream health checks | the `Upstreams` port of P2 stays the only source of inherited items; the lock digest is `null`; health asks the port |
| PK1-P5 `access-control@v1`, `security@v1` | `mcp serve --http`, TLS, authenticators, Roles and Bindings, `mcp.group-profiles`, HTTP statuses, `GET /healthz`, transport hardening, caller isolation between principals | a transport-neutral MCP endpoint; the ports `AccessPolicy` (with a principal) and `PinPolicy`; a `Principal` value in the shape of `access-control@v1` `principal.schema.json` |
| PK1-P7 | `migrate` | unchanged stub |
| PK1-P8 | release evidence, performance measurement on the reference host | a seeded corpus generator and a measurement script |

Requirement counts: 123 rows (81 of `mcp-context-serving@v1`, 27 of
`security@v1`, 15 handed over from PK1-P2); 71 in scope, 37 in scope in
part, 15 deferred (P4 2, P5 11, P8 2), none not applicable. Rows:
`traceability.md`.

### Deferral hand-off

`roadmap.yaml` lists `inheritance@v1` for PK1-P4 and `access-control@v1`
and `security@v1` for PK1-P5. Neither lists `mcp-context-serving@v1`.
The rows below therefore need the owner's explicit approval, as finding
F-04 of the PK1-P2 plan review required for the same situation; the
receiving cycle must trace them.

| Requirement | Remainder | Receiving phase |
|---|---|---|
| PK-MCP-057, PK-PERF-003 | whole | PK1-P5 |
| PK-MCP-002, -041, -045, -051, -054, -071, -077, -080, -081, -088, PK-PROD-004, PK-PROD-005 | shared-server half (journeys 6 and 11, journey 8 steps 4 to 6, journey 10 step 2) | PK1-P5 |
| PK-MCP-030, -032, -042, -089, -090, PK-PROD-006, PK-STORE-003, PK-MODEL-057 | lock and upstream half (journey 2 step 2b, journey 9 lock and fetch steps, journey 10 variant b) | PK1-P4 |
| PK-PERF-001, -002, -004 | measurement on the reference host, release evidence (journey 12) | PK1-P8 |

## 3. Applicable files

`spec/mcp-context-serving/v1/`: `requirements.md` (normative),
`interfaces.yaml` (normative where a requirement cites it),
`journeys.md` (12 journeys), `schemas/` (10 schemas), `overview.md`
(explanatory; reviewed for contradiction only). There is no `examples/`
directory.

`spec/security/v1/`: `requirements.md`, `interfaces.yaml`
(`content_handling`, `input_limits`, `bounded_diagnostic`, `limits`,
`limit_configuration`, `network`, `credentials.discovery_responses`),
`journeys.md`.

| Journey | Runs in this cycle |
|---|---|
| mcp/J1 (release journey 5), J3, J4, J5, J7 | whole |
| mcp/J2 (release journey 7) | all but step 2b (lock change, P4) |
| mcp/J8 | steps 1 to 3 (steps 4 to 6 need the shared server, P5) |
| mcp/J9 | the commit step (lock and fetch steps P4) |
| mcp/J10 | step 1 variants a, c, d and step 3 (variant b P4; step 2 P5) |
| mcp/J6, J11 | P5; J11 step 3 (configuration) is observable now, see N-01 |
| mcp/J12 | P8; a smoke measurement runs now |
| security/J1, J2 step 1, J3 steps 2 (MCP half) and 3, J4, J8 step 5 (MCP and `get context` part) | MCP and `get context` steps |
| cli/J5, cli/J12 step 5, cli/J13 step 4, content-kinds/J2 (MCP `validate`), J6, J7 | the MCP and `get context` steps that P2 left |

### Consumed contracts of other frozen versions

| Consumed | From | Needed for |
|---|---|---|
| `schemas/diagnostic.schema.json`, `log-record.schema.json`, `result-envelope.schema.json` (`command` value `get context`), `mcp_mapping`, `commands[get context]`, `commands[mcp serve --stdio]`, exit categories | `cli@v1` | diagnostics, log events, the CLI side of equivalence |
| `access_set` (content, digest), `operation_declarations.mcp`, `schemas/principal.schema.json`, PK-ACC-023, -043 to -046 | `access-control@v1` | the access set per request, readable items, the principal value |
| `kind_tokens`, `levels`, `sections`, `attribution`, Standard `spec.alwaysOn` and `spec.rules[]` | `content-kinds@v1` | entries, briefing rules, kind order |
| `schemas/status.schema.json` (`listStatus`), selectors, references form | `ontology@v1` | entry `status`, `list.selector`, prompt names |
| `schemas/revision.schema.json`, root and location rules | `repository-storage@v1` | `revision`, generation, change detection |
| `schemas/provenance.schema.json` | `inheritance@v1` | `status.provenance` |

## 4. Governing decisions and standards

- Product decisions `docs/v1/decisions.md`: C4 (MCP is the agent
  interface), C5 (deterministic, cacheable assembly), C6 (lock is an
  assembly input), C7 (access set is an assembly input), C8 (two
  read-only serving modes, no daemon), C9 (catalog, not a gateway), C10
  (Python, one application core).
- Architecture `docs/v1/architecture.md`: PK-ARCH-010 (thin MCP adapter;
  core free of MCP SDK types, transport sessions, model vendors),
  PK-ARCH-011 (ports), PK-ARCH-012 (schemas and fixtures define
  behavior), PK-ARCH-013 (tool definitions generated from one source,
  drift-checked), PK-ARCH-014 (no database; disposable caches),
  PK-ARCH-015.
- Verification `docs/v1/verification-and-release.md`: PK-TEST-004
  (byte-identical results, stable order, invalidation on every input
  change, briefing budget), PK-TEST-005 (CLI and MCP equivalence; MCP
  discovery equals the published tool schemas), PK-TEST-007 (security
  cases, now over MCP), PK-TEST-008 (synthetic data, no ambient
  credentials). Release journeys 5 and 7.
- ADR 0001 (CLI style B): `get context` and `mcp serve` grammar. ADR 0002
  applies in P4.
- Company standards v2.2.0, binding. Agent-native product interfaces:
  PW-AGENT-010 (one use case per overlapping operation), -011 (no SDK
  types in domain or application packages), -020 (strict versioned
  schemas, stable outcome codes, bounded timeout and cancellation), -021,
  -022 (content never alters tool definitions), -023 (collision-checked
  names), -024 (stable capability snapshot per running server), -030,
  -032, -033 (resources enforce the same access as the source), -043 (no
  secrets in schemas, results, logs); its release-conformance list
  (protocol conformance, malformed and oversized requests, adapter
  equivalence, immutable manifest, injection tests, cancellation,
  redaction). Also: spec-driven development cycle; software architecture
  and code design; security and software supply chain; application
  output, logging, and evidence; compatibility and machine interfaces;
  software verification and release engineering; agent execution budget
  (at most three sub-agents at once, both tracks counted).
- Cycle rules carried from PK1-P2 `plan-amendments.md`: the primary
  session is integration owner; the implementation track never reads or
  runs `tests/acceptance`; `testpaths` is `tests/unit`.
- User-facing behavior: the briefing text, the tool set, and the result
  shapes are fixed by the frozen version (`briefing.format`, `tools`,
  `schemas/`). This cycle introduces no new mental model, so no
  alternatives are drawn.

## 5. Ambiguities and contradictions

Reading rule: schemas, then numbered requirements, then journeys and
interface prose. "Essential" means the two tracks cannot settle the
contract without a decision. Every item states the interim reading the
plan uses.

### Essential

**E-01 — Which code an argument gets that fails the tool input schema,
and whether the CLI reports the same.**
`schemas/tool-inputs.schema.json` gives patterns and bounds (`get.name`
`^[a-z][a-z0-9]*(?:-[a-z0-9]+)*$`, `list.cursor`, `kind`
`^[A-Z][A-Za-z0-9]*$`, `profiles` items, `selector` 4096). `interfaces.yaml`
`errors.owned` says `mcp-context-serving.invalid-argument` applies when
an "argument fails the tool input schema". Against this stand: PK-MCP-085
and `cli@v1` PK-CLI-001 (MCP reports the same codes as the CLI for the
same input); `cli@v1` journey 12 step 3 (`get standard Example-Rule`
fails with `mcp-context-serving.item-not-found`); PK-MCP-063 (a malformed
cursor is `cursor-invalid`); PK-MCP-075 (a profile that is not known is
`unknown-profile`); `content-kinds@v1` `kind_tokens.unknown`
(`content-kinds.unknown-kind`). The PK1-P2 reading N-14 left input-schema
checks to the MCP adapter, which makes the two interfaces disagree for
the same input. An acceptance author can derive either code.
Interim reading: one argument check in the core, used by both adapters,
driven by the packaged input schema. A code that a numbered requirement
or the owning specification gives for the argument replaces
`invalid-argument`: `name` or `namespace` that fails its pattern in
`get`, `explain`, a resource URI, or a prompt name is `item-not-found`
(no such item can exist); a `kind` that names no kind is
`content-kinds.unknown-kind`, in `get_context.kinds` it is
`invalid-argument` (PK-MCP-082); a `cursor` that fails its pattern is
`cursor-invalid`; a `profiles` entry that fails its pattern is
`unknown-profile`. Every other schema failure (unknown argument, wrong
type, length, item count, `level`, `limit`) is `invalid-argument` with
`evidence.argument`. Proposed change: `mcp-context-serving@v2` states
this precedence in `errors`.

**E-02 — How a failure outside a tool call is delivered.**
`schemas/rpc-error.schema.json` closes `error.code` to -32700, -32600,
-32602, -32000, -32001 and describes itself as the response for "a
request limit, an unknown tool, or an unparsable message".
`interfaces.yaml` `resources[0].not_found` and `errors.owned`
(`item-not-found` for `resources/read` and `prompts/get`) name a
diagnostic but no JSON-RPC code; these methods have no tool result. The
MCP specification uses -32002 for a missing resource, which the schema
does not admit. No text covers an unknown method (-32601 in JSON-RPC
2.0), a request before `initialize`, invalid `params` of `tools/call`,
or a defect outside a tool.
Interim reading: every JSON-RPC error of the server has the object shape
of the schema (`code`, `message` of at most 200 characters, `data` with
exactly one diagnostic, at most 8192 bytes). Where a code of the enum
fits, it is used, so the response validates: a missing or unreadable
resource or prompt is -32602 with `item-not-found`; invalid `params` and
a request before `initialize` are -32602 and -32600 with
`invalid-argument`; a JSON value that is not a request object, and a
batch array, are -32600 with `security.malformed-input`. Two codes
outside the enum are unavoidable: -32601 for an unknown method
(diagnostic `invalid-argument`, `evidence.argument` `method`) and -32603
for a defect outside a tool call (`cli.internal-error`). A defect inside
a tool call is a tool result with `isError` true. Proposed change:
`mcp-context-serving@v2` adds the two codes and the method table.

**E-03 — `outputSchema` refers to schemas a client cannot fetch.**
`interfaces.yaml` `protocol.output_schema` and journey 4 require every
tool to declare `schemas/tool-result.schema.json` as `outputSchema`. That
schema has absolute `$ref` values
(`https://schemas.projectious.work/processkit/v1/revision.schema.json`,
`.../cli/diagnostic.schema.json`). The MCP specification asks clients to
validate `structuredContent` against `outputSchema`; a client that
validates offline cannot resolve the references and may reject every
tool result, which would fail release journey 5 with a real harness.
PK-SEC-005 forbids the server to depend on a network fetch, and the
schemas are not served at that address by processkit.
Interim reading: publish the frozen schema byte for value, unchanged
(schemas rank first). WP3-10 measures the effect with the reference
client of the `mcp` Python SDK as a development-only test client and
reports the result at checkpoint C4. If the client rejects results, work
on `tools/list` stops under §7. Proposed change: `mcp-context-serving@v2`
publishes a bundled output schema (references moved into `$defs`).

### Not essential (default stated)

**N-01 — Code for an `mcp.*` limit key in `processkit.toml`.**
Journey 11 step 3 and `interfaces.yaml` `limits` and `errors.reused`
(`cli.config-unknown-key`) against `security@v1` PK-SEC-019 and `cli@v1`
`errors.owned` (`cli.config-forbidden-key`). Default: the PK1-P2 reading
N-21 stands (numbered requirement first): the four limit keys are
`cli.config-forbidden-key`; `mcp.group-profiles` is
`cli.config-unknown-key`. Journey 11 step 3 is a contract defect to be
decided before PK1-P5.

**N-02 — The tool descriptions are in no specification.**
PK-MCP-024 and journey 4 ("published names, descriptions"). Default:
WP3-01 writes the six descriptions in
`ontology/source/mcp-tools.json`; the generator packages them as
`_data/mcp-tools.json` and documents them in
`docs/reference/mcp-tools.md`. They are marked agent proposal and need
owner sign-off at checkpoint C0.

**N-03 — "Every diagnostic" has evidence and a next action.**
PK-MCP-048 against `errors.owned`, where `profiles-outside-pin` and
`unknown-tool` have no `next_action` and five codes list no evidence.
Default: every `mcp-context-serving.*` diagnostic carries `evidence`
(the argument, tool, profile, or limit key and value, never content) and
`nextAction`; the two missing ones are `fix-invocation`.

**N-04 — Reason for an item outside the pin that the caller's profiles
also leave out.** `matching.excluded_profile` ("reason pinned-profile
when the item is outside the pinned set") against PK-MCP-044 and
PK-MCP-073 ("an item that only the pin leaves out") and the schema text
of `excluded.pinned.count`. Default (numbered requirements): let U be
the result of the same call without a pin. Items of U that are outside
the pinned set are pin-excluded: counted, reason `pinned-profile`, listed
only with `excluded` true. Every other readable item with a basis other
than `profile` that fails the filter has reason `profile` and is always
listed. Journey 8 holds under both readings.

**N-05 — Members of the normalized arguments.** `normalization` and
`cache_key.preimage` do not say whether an absent argument is omitted or
`null`. Default: absent arguments are omitted; `level`, `excluded`, and
`limit` carry their defaults; `task` is the sorted word array and is
omitted when empty; `pinnedProfiles` is always present. The key of
`list` includes `cursor` and `limit`, so every page has its own key.
The function of PK1-P2 `serving/listing.py` is the single
implementation; re-check its choice.

**N-06 — Provenance in the briefing index.** `security@v1`
`content_handling` lists the briefing index among the surfaces that
carry "kind and provenance"; `briefing.format` fixes an index line with
kind, namespace, name, title, and summary only. Default: the format of
the owning version; provenance is in `list` and `get`.

**N-07 — Layout details of the briefing.** `briefing.format` shows one
always-on Standard and does not state blank lines for the summarized
form. Default: one blank line between `###` blocks; the summarized
section is the heading, a blank line, the kind lines each followed by
its label lines, then the sentence on the next line; counts are written
`<n> items` also for 1; an item with two labels is counted on both label
lines; kinds in the order Standard, ProcessSpecification, Skill,
MCPServer.

**N-08 — Line breaks in `spec.title`, `spec.summary`, and rule text.**
The content schemas allow them; a line break would let content forge a
heading of the briefing. Default: in the briefing every run of control
characters and line separators becomes one space (PW-AGENT-022,
PK-SEC-001); `list` and `get` serve the text unchanged.

**N-09 — Briefing edge cases.** (a) Invalid items have no served title or
summary (`content-kinds@v1` PK-CONT-011): they are left out of rules,
index, and counts; health reports them. (b) "One resolved revision" of
PK-MCP-012 is read as one generation, because an uncommitted working
copy keeps its revision line while content changes. (c) The fallback
form has no smaller form; it is sent even if a very long pinned-profile
line exceeds the budget, and the warning is logged.

**N-10 — Start and service in a blocked state.** No text says whether
`mcp serve --stdio` starts without a root or with an invalid
`processkit.toml`, although health checks 1 and 2 exist. Default: errors
of the invocation, root selection, and configuration refuse to start
with the CLI's code and exit code; repository and upstream errors do
not. After start, a blocked generation gives: `initialize` succeeds with
the full form, `Revision: none` where unreadable, and `(none)` sections;
tool calls return `data` null with the blocking diagnostic and
`revision` and `generation` as the schema allows; health reports
`blocked`.

**N-11 — Health checks before PK1-P4.** `health.checks` `lock` and
`upstreams-fetched` refer to `inheritance@v1`. Default: the `Upstreams`
port answers both; the no-upstream adapter passes both when the project
declares no upstream and reports `lock` `unavailable` when it declares
one. A check after an unavailable blocking check is `unavailable`, as
after a failed one. The code of a failed `working-copy` check is the
code root selection gives.

**N-12 — Resource listing.** Order for kinds outside `kind_tokens`,
descriptor fields, and `processkit:health` are not stated. Default:
order `kind_tokens`, then other kinds by code point, then namespace,
name; `name` is `<kind>/<namespace>/<name>`, `title` `spec.title`,
`description` `spec.summary`, `mimeType` `application/json`; the health
resource is the first entry of the first page and does not count against
the page size; `resources/templates/list` returns an empty list.

**N-13 — Prompt listing.** Order and paging are not stated. Default:
kind (`kind_tokens`), namespace, name; pages and cursors as
`resources/list`.

**N-14 — Protocol behavior the version does not state.** Default: a
client version other than the two supported is answered with
`2025-11-25`; `ping` is answered before and after `initialize`; unknown
notifications are ignored; `notifications/cancelled` cancels the named
request; methods of undeclared capabilities are unknown methods (E-02).

**N-15 — Limits on stdio.** `limits` defines concurrency as "requests one
server executes at once" and the timeout as "the request is cancelled".
Default: every admitted request runs on its own thread; a request that
arrives while `mcp.max-concurrent-requests` are running is rejected at
once; at the deadline the server answers -32001 and sets the request's
cancel flag; the abandoned work counts against the limit until it ends.
The "test hook that slows assembly" of journey 11 is not defined by any
interface and must be decided before PK1-P5.

**N-16 — The generation does not cover files that yield no item.**
`generations.identifier` hashes items only; an unparsable file changes
diagnostics without changing the identifier. Default: the published
identifier is as specified; the cache is also bound to an internal
digest of every file read, so a stale result cannot be served.

**N-17 — How a change is detected.** "Checked at the start of each
request; no file watcher is required". Default: a metadata fingerprint
of every source file, `processkit.toml`, `processkit.lock`, and the Git
state per request; content is re-read when the fingerprint differs or a
file changed within two seconds before the last check; a load is
repeated when the fingerprint moves during it.

**N-18 — Where the cache lives.** Default: in memory, per process,
bounded by entry count and bytes (release constants), dropped on a new
generation; nothing is written under `.processkit/`. `processkit get
context` runs the same path and logs `cache-miss`.

**N-19 — `get_context` has no result bound.** Only `list` is paginated.
Default: none added; the performance smoke reports the level-1 size.

**N-20 — Numbers in RFC 8785.** Served `spec` values of extension kinds
may hold non-integer numbers. Default: the canonical writer gains the
ECMAScript number form of RFC 8785; `structuredContent` and the text
item are produced from the same value.

**N-21 — Access set of the local principal.** `access-control@v1`
`access_set.local_principal` ("every valid item") against PK-ACC-046
("every item"). It decides the digest and whether invalid items are
listed. Default: the PK1-P2 adapter decides; re-check and record.

**N-22 — Known and pinned profiles over time.** Default: before PK1-P4
the known profiles are those of the serving repository; the pinned set
is fixed at start and stays if the repository later drops a profile.

**N-23 — Path basis.** `matching.bases.path` compares
`status.source.path`; for a Skill it is not stated whether that is the
directory or `skill.json`. Default: the PK1-P2 value; a path that names
the skill directory matches in both cases.

**N-24 — Invalid items in `get_context`.** PK-CONT-011 ("report the
invalid item in results that would have included it") and PK-MCP-087
(trust `reference`). Default: an invalid item is matched on what its
metadata still gives (labels) and served as kind, metadata, and status;
whether its diagnostics join the result, and so set `isError`, follows
the PK1-P2 `list` operation.

**N-25 — "Exits with its parent".** Journey 10. Default: the server
exits with code 0 at end of input on standard input and on SIGTERM or
SIGINT after answering nothing further; it starts no child that
outlives it.

**N-26 — Change check against the latency objective.** PK-MCP-092
(shall) and PK-PERF-002 (should). Default: correctness first; the
fingerprint of N-17 keeps the check cheap; a miss of the objective is
reported, not hidden.

## 6. Blockers

E-01, E-02, and E-03 are essential; under the cycle standard they stop
plan approval (§5) until the owner decides or accepts the interim
reading as the contract. Their reach: E-01 the argument check (WP3-03)
and the equivalence suite (WP3-13); E-02 the error rendering (WP3-09);
E-03 `tools/list` (WP3-01, WP3-10). Waves 0 to 3 do not depend on E-02
or E-03.

Dependency blocker: the PK1-P2 code must be on the phase branch before
wave 0 ends; WP3-01 starts with the landing check of `plan.md`
section 3.

## 7. Evidence required for completion

1. `traceability.md` complete: every in-scope row has a passing test or
   a recorded inspection; every deferred row is accepted by the owner
   (hand-off table of section 2).
2. `uv run pytest tests/unit tests/component tests/conformance` green,
   `ruff` clean, `uv run python tools/generate.py --check` green, freeze
   check green, `uv lock --check` green.
3. Acceptance suite, run by the integration owner only, green for the
   journey steps of section 3 without skips other than a named later
   phase.
4. PK-TEST-004: byte-identity, order, invalidation per input, and budget
   tests. PK-TEST-005: equivalence suite for every `mcp_mapping` entry
   and `tools/list` against the packaged manifest.
5. Agent-native conformance list: protocol conformance on both protocol
   versions, malformed and oversized requests, immutable manifest and
   name collision, injection through content, cancellation and timeout,
   redaction of requests, results, and logs.
6. Runtime proof of no network and no write: `mcp serve --stdio` and
   `get context` with sockets blocked and with a write-refusing
   filesystem.
7. E-03 measurement with the reference client; decisions on E-01 to
   E-03; defaults applied for N-01 to N-26 listed in the development
   note.
8. Performance smoke for PK-PERF-001 and -002 with host, seed, corpus
   digest, p50, p95, maximum (not a gate).
9. Independent conformance review (§8), two rounds at most.
10. Development note `dev-notes/PK1-P3-mcp-context-serving.md`,
    `README.md` and `docs/reference/` updated, `CHANGELOG.md`;
    `roadmap.yaml` changes only with owner approval.
