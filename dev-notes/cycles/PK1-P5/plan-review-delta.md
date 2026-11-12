# PK1-P5 — delta plan review (review finding F-11)

Reviewer: Claude Opus 5.5 (`claude-opus-5-5`, Anthropic), an independent
agent that wrote neither the plan nor the code. Date: 2026-11-12.
Worktree: `feat/pk1-p5-access-impl` at `cc992b86`, read-only.

Information barrier: nothing under `tests/acceptance` was read or
listed (its `conftest.py` was not needed either). The acceptance suite
was not run. Two unit-level experiments were run with
`uv run python` (section 6).

Scope (F-11): plan sections 4.2 (ports, principal, access policy, access
set and digest), 4.9 (enforcement points) and 5 (invariants I-37 to
I-49), as amended by `plan-amendments.md` and `plan-review.md`, against
the code that exists now, and against `spec/access-control/v1`, the
transport and server parts of `spec/security/v1`, the handed-over rows
of `traceability.md`, and `docs/v1/architecture.md`. Also covered: the
deviations D5-01 to D5-09, the "smaller choices" of
`implementation-log.md`, dependency packaging, and the security
checklist of the original review (section 6 of `plan-review.md`).

## Verdict

**Adapted design approved with amendments.**

The adapted design keeps the structure that the plan review approved:
one immutable access set per request, computed once by the only policy
the shared server wires (`adapters/access_rules.py`), looked up with
`may` before selector, order, count, page, and cursor, and a
digest-keyed result cache. The landing-check deltas (A5-01 to A5-05,
A5-07) were adapted in the conservative direction: every new optional
argument of the policy fails closed when absent, the P3 scheduler is not
used on HTTP so no state is keyed by a client-chosen id, and the five
P3 gaps of A5-05 were closed in WP5-07. The re-derived cache inventory
contains no cache that holds a principal-dependent projection under a
key without the access-set digest and pins.

One major finding (DR-01, a revocation-list file can add trust anchors
for client certificates) must be fixed before WP5-10 is accepted. Ten
minor findings ask for hardening, a corrected record, or a recorded
reading. Nothing found here is blocking for the whole phase.

## 1. Landing-assumption deltas

| # | Plan assumed | Code is | Adaptation | Still satisfies 4.2, 4.9, 5? |
|---|---|---|---|---|
| A5-01 | `access_set(principal, snapshot, request_time)` and `explain(...)` on the `AccessPolicy` port | `access_set(principal, items, request_time=None, declared=None)` (`core/ports.py:344`); no `explain`; `AccessSet.binding(...)` added | `RuleAccess` raises without a request time and for a `local` principal; without `declared` nothing is imported; `can-i` calls `core.access` directly from `core/operations/auth.py` | Yes. All defaults fail closed (I-37). `explain` moved into the operation, which plan 4.1 allows and I-48 still holds (only `core.access` decides). Duplicated assembly of rule base and imports: DR-11 |
| A5-02 | `ServingSession.request(principal, correlation_id, interrupt)` plus request time | `request(principal, correlation_id, interrupt, request_time=None)`; frozen `RequestContext` with `decisions: Recorder` | Request time added; the recorder is per request | Yes. One access set per request (I-14 of P3, PK-MCP-080); the time reaches only the policy (I-42) |
| A5-03 | `McpEndpoint.handle` free of stdio state and reports the rpc code | `handle` exists; the shared server calls `receive` and `execute(message, principal, token, request_time, correlation_id)`; replies are `jsonrpc.Reply` carrying rpc and diagnostic codes | Pipeline maps the codes to HTTP status (N-12) | Yes. `lifecycle=False` makes `Protocol.state` constant, so no lifecycle state is shared between principals |
| A5-04 | P3 scheduler exposes admission, deadline, cancel token | Scheduler is bound to one stream and keyed by client ids | Not used on HTTP. `server/limits.py` `Limiter` admits (four checks, then count), `ThreadRunner` enforces the deadline, one `CancelToken` per request | Yes, and stricter than planned: F-03 holds by construction (`notifications/cancelled` is 202 with no effect; no id-keyed state; arrays are -32600/400 and refunded; undeclared methods are -32601) |
| A5-05 | Every P3 read surface already filters through the access set | Five surfaces did not (validate draft, kind table and registry, health code, result diagnostics, `find_item` order) | Closed in WP5-07 | Yes; see the read-path table (section 2) |
| A5-07 | `session.health(rc)`; state readable without a principal | `health(rc)` needs a context | `ServingSession.state()` added for `GET /healthz` | Yes (PK-MCP-088, N-34). Cost and contention: DR-08 |

Namespaces (F-05, N-32): confirmed by reading. No operation compares a
`namespace` argument with the Container tree, so an unknown namespace
and an unreadable one give the same bytes; drafts treat a namespace as
known only when its Container or an item in it is readable
(`core/operations/repository.py` remote branch).

## 2. Read paths of the actual code

All application reads of a non-local request start in
`core/serving/session.py` `ServingSession.request`, which takes one
snapshot and one `AccessSet` from the wired policy. The enforcement
mechanism is that one object (`AccessSet.may`), consulted at the call
sites below; the set is never bypassed by a different policy, but the
call sites are kept honest by discipline and tests, not by structure
(DR-03).

| Read path | Enforcement point (file: function) | Verb | Unfiltered items reachable? | Judgement |
|---|---|---|---|---|
| `tools/call list` | `serving/listing.py: select` (`may` before sort and page); `operations/list_items.py: run` (cursor and cache key bound to digest and pins); kind via `common.tables` | list | No | OK |
| `tools/call get` | `operations/common.py: find_item` (`may` before `snapshot.find`; decision noted for missing and forbidden alike); `common.item_status` (N-17, N-18); `common.result` drops resolution findings that name an item | get | No | OK (I-41 holds: same path, one lookup, one record, one diagnostic) |
| `tools/call explain` (describe) | same as `get` via `get_item._locate` | get | No | OK |
| `tools/call get_context` | `operations/get_context.py: build` filters with `may("get")` before `matching.select`; excluded report over readable items; cache key digest and pins | get | No | OK. `unknown-profile` compares with configuration profiles only (not items) |
| `tools/call ontology` (api-resources, concept) | `common.tables` (release entries plus readable OntologyExtensions; one `get` decision per extension) | get on extension | No | OK (N-19) |
| `tools/call validate` (draft) | `operations/repository.py: open_snapshot` remote branch: re-resolves the snapshot's memoised files, keeps readable items plus Containers of known namespaces, appends the draft after the resolution; kind via `tables` | none | No (the full set is loaded, then reduced before validation) | OK. Override drafts: DR-06; no decision records: DR-05 |
| briefing / `initialize` instructions | `operations/briefing.py` (candidates recorded) and `serving/briefing.py: _rules, _indexed` (`may` per item; counts and labels from readable items) | list, get | No | OK; `Revision` line is the recorded N-34 class residual |
| `resources/list` | `operations/resources.py: list_resources` (`tables` filter for kinds, `catalog.listed` with `may("list")`, `catalog.page` bound to digest and pins) | list | No | OK |
| `resources/read` (item) | `resources.item_text` → `get_item.get` | get | No | OK; forbidden equals missing, also with repository-level warnings present |
| `resources/read processkit:health` | `operations/health.py: run` → `serving/health.py: content_outcome(readable)` | none | Yes, for the state and outcome only (global by contract, PK-MCP-088) | OK: the `code` comes only from readable items (N-34 residual recorded) |
| `prompts/list` | `resources.list_prompts` → `catalog.listed(..., PROMPT_KINDS)` | list | No | OK |
| `prompts/get` | `resources.get_prompt` → `item_text` (get) first; `snapshot.find` only after success | get | No | OK |
| `ping`, `tools/list`, `resources/templates/list` | no item read (release data) | none | No | OK |
| `GET /healthz` | `server/pipeline.py` step 4 → `ServingSession.state()` | none | State only | OK; DR-08 for cost |
| Metadata path | `server/http/routes.py: metadata_document` (configuration only) | none | No | OK |
| References inside a served item | `common.item_status`: `may("get", target)` with a decision; otherwise `{pointer, ref, resolved: false}` | get | No | OK (PK-ACC-024). List entries carry `listStatus` without references |
| Item diagnostics | `common.item_status`: reduced to the code when they name another file or item | get | No | OK (N-18) |
| Result-level diagnostics | `common.result` → `names_item` filter for remote principals | — | **Yes, in a blocked state** (`inheritance.import-unknown-upstream`) | DR-02 |
| Error texts and evidence | `common.not_found` built from the request; `unknown_tool` echoes identifiers only; `cli.internal-error` carries the exception type name only | — | No | OK |
| Cursors | `listing.encode_cursor/decode_cursor`, `catalog.page`: bound to generation, arguments, digest, pins | — | No (stale versus invalid follows the generation: N-34 residual) | OK |
| Counts, excluded reports | computed over the readable list (`list_items`, `assembly.excluded_report`, `matching.select`) | as operation | No | OK |
| Namespaces | by construction (above) | — | No | OK (N-32) |
| Provenance, imported and restricted items | `core/access/evaluate.py: decide` (restricted needs the marking repository's and the served repository's allow); `core/access/sources.py: importable` (only entries below declared upstreams) | — | No | OK; stricter than planned (fail closed) |
| CLI `auth can-i` | `core/operations/auth.py: can_i` → `evaluate.grants_of`, `decide`, `decide_kind` (local invocation only, after the impersonate privilege) | impersonate | By design (local administrator) | OK; DR-11 |
| CLI read commands, stdio server | `adapters/access_local.py` (local principal, no records) | — | By design (PK-ACC-046) | OK; DR-07 |

The shared server wires only `RuleAccess` (`server/serve.py: run`,
`policy = RuleAccess(settings.imports)` passed to the session and set
as `ctx.access`); `RuleAccess` raises for a `local` principal; the
architecture test forbids importing `adapters/access_local.py` from
`processkit.server`. A request is marked remote only by its principal's
authenticator, which on the server can only be `oidc`, `x509`,
`trusted-proxy`, or `anonymous` (`server/auth/principal.py: make`,
`ANONYMOUS`). F-07 item 2 holds.

## 3. Re-derived cache and memo inventory

Derived by searching the source for module- and instance-level dicts,
sets, lists, `lru_cache`, and memo fields, then reading every hit that
can outlive one request.

| State | Location | Key | Lifetime | Class | Correct? |
|---|---|---|---|---|---|
| Result cache | `core/serving/cache.py: ResultCache` | `(cache key, source digest)`; cache key = release, tool, arguments with `pinnedProfiles`, generation, `accessSetDigest` | generation | keyed by digest and pins | Yes. Cached values contain only projections that are functions of the access set (readable items, reduced tables) and of `is_remote`, which is constant for one server |
| Access-set memo | `adapters/access_rules.py: RuleAccess._sets` | tuple of the Binding references of the principal's grants at the request time | rule base | principal-independent value (function of rule base, grants, items) | Yes, given one usable grant per Binding reference (true today); hardening in DR-04. **Missing from the implementation log's inventory** |
| Rule base | `RuleAccess._base` / `_items` | identity of the served item list | snapshot | principal-independent | Yes |
| Served snapshot | `core/serving/snapshot.py: SnapshotManager._served` | input stamps | until a change | principal-independent | Yes |
| File and Git answers | `RecordingFileSystem._memo`, `FrozenGit._memo` | method, path | snapshot | principal-independent | Yes (raw content, not projections) |
| Reduced kind table and registry | `Context.visible` set by `common.tables` | snapshot identity | **one request** | per request | Yes. The log calls it a cache keyed by readable extension names; it is a per-request memo and never crosses requests |
| Schema validators | `core/kernel/schemas.py: SchemaStore._validators` | schema id | process | principal-independent | Yes (missing from the log) |
| Kind token index | `core/ontology/kinds.py: KindTable._by_token` | token | table | principal-independent | Yes |
| Path helper | `core/paths.py` `lru_cache` | path text | process | pure function | Yes |
| Decision recorder | `core/access/records.py: Recorder` | row | one request | per request | Yes |
| Issuer keys | `adapters/oidc_http.py: HttpIssuerKeys._keys` | none | process | no caller data | Yes |
| Parsed signing keys | `adapters/jwt_pyjwt.py: PyJwtVerifier._parsed` | JWK and allow-listed algorithm | process, bounded 256 | no caller data | Yes |
| Group pins | `adapters/pin_groups.py: GroupPins._profiles` | group | process | configuration | Yes |
| Limiter windows | `server/limits.py: Limiter` | `(authenticator, user)` | idle sweep | per principal by design | Yes |
| Connections, threads | `server/listener.py`, `ThreadRunner` | connection | connection | per connection | Yes |
| P3 scheduler | `mcp/scheduler.py` | client id | — | not wired on HTTP | Yes |

No cache stores a principal-dependent projection under a key without the
digest and pins. Every principal-dependent projection (N-17, N-18, N-19,
health code, result-diagnostic filter, excluded reports) is computed per
request, after the principal-independent caches.

Thread safety under the threaded server: the result cache, rule policy,
recorder, snapshot manager, file memo, Git memo, limiter, listener,
issuer keys, and the server log sink are behind locks; the request
context is frozen and each request gets its own `Context` (fresh
diagnostics list and `visible`). Two unlocked dicts
(`SchemaStore._validators`, `PyJwtVerifier._parsed`) can only race to
build an equal value twice. Items of the served snapshot are not mutated
after the load; the remote draft path re-parses items, so its validation
mutates fresh objects only. Per-principal isolation: request ids are
only echoed in the requester's response; cancellation is one token per
request; limits are per `(authenticator, user)`; no endpoint state is
shared (F-03).

## 4. Deviations and smaller choices

| Item | Consistent with contract and amendments? | Needs an owner decision? |
|---|---|---|
| D5-01 TLS 1.3 only | Yes. F-02 (no resumption without full verification) governs, and the measured fact holds: the standard library has no public way to switch off the server's TLS 1.2 session-ID cache. Changes the baseline default N-27 (not a contract value). Documented in the reference page and threat model | **Yes (compatibility):** operators with TLS 1.2-only proxies or clients cannot connect. Approve TLS 1.3 only, or ask for an alternative; propose the protocol statement for `security@v2` |
| D5-02 timing measurement raises limits | Yes; a contract defect between two frozen values. Test-only | No; record for v2 |
| D5-03 N-16 record count | Yes | No |
| D5-04 mode in the message | Yes; the message passes the redactor and the mode is not secret | No |
| D5-05 idle then header timeout | Yes; the only reading that satisfies sec/J9 step 4 | No; record for v2 |
| D5-06 one code for a typed-reference subject | Yes (acc/J7) | No |
| D5-07 undeclared direct lock entry served under an outdated lock | Access side is fail closed (never a rule source); the serving itself is PK1-P4 behavior | **Yes (PK1-P4 area)**, as the log says |
| D5-08 interim readings | Unchanged | Still the provisional defaults of F-01 |
| D5-09 stricter audience value | Yes; RFC 9728 resource identifiers have no fragment; the metadata URL is derived from the audience | No |
| `http.client` for issuer discovery | Yes, stricter than the plan (no opener, no proxy, redirect, or scheme handler; `http.client` reads no proxy variables). Deadline gap: DR-10 | No |
| Pipelined requests not served | Yes. RFC 9112 lets a server close after a response; the close is after a complete response with lingering drain, and h11 never frames the second request. Clients must retry | No |
| Remote `validate` draft not resolved against upstreams | Safe, but loses validation the contract does not require to lose | Owner or integration owner, unless DR-06 is adopted |
| New interim code `cli.server-extra-missing` | Matches the provisional dependency default ("an environment diagnostic that names the extra"); catalog entry is marked interim. It is outside every frozen contract | **Yes:** confirm the code and exit 3 for `cli@v2` together with the extra decision |
| Imports limited to declared upstreams (`declared` argument) | Yes; consistent with PK-INH-046 and PK-INH-059 to -061 and fail closed without the names; `can-i` uses the same rule | No |
| Port `CertificateReader` instead of `LeafCertificate` | Yes; it decides nothing (I-48) | No |
| `IssuerKeys.refresh()` without a time | Yes; the monotonic spacing is not an authorization input (I-42) | No |

## 5. Dependencies and packaging

`pyproject.toml` declares `[project.optional-dependencies] server =
["cryptography>=50.0.0", "h11>=0.16.0", "pyjwt>=2.15.0"]`; the base
dependencies stay `jsonschema` and `pyyaml`; `uv.lock` has the extra with
the same markers and locks `cryptography 50.0.2`, `h11 0.16.0`,
`pyjwt 2.15.1`. The floors are at or above the review's (F-15) and the
stricter choice is recorded. This review had no advisory database
access and did not re-verify the OSV results.

Import isolation: `server/serve.py` imports every module of the extra
inside `run`, after `missing_module()`; `cli/main.py` imports
`processkit.server` only inside `_serve_http` and the `--listen` check
of `mcp serve --http`. Experiment: importing `processkit.cli.main` and
`processkit.mcp.serve` loads no module of `h11`, `jwt`, `cryptography`,
`ssl`, `http`, `socket`, or `processkit.server` (result: empty list).
The architecture test pins the same rule.

## 6. Security checklist of the original review

| Area | Finding |
|---|---|
| Authenticator chain | Matches PK-ACC-035: first accept wins; a raising or malformed authenticator rejects; a rejection never becomes anonymous; reason only in the log |
| Proxy header stripping | Before any authenticator, for any chain; case-insensitive; every repeated line; proxy = proxy bundle and exactly one allowed CN. F-28 warning present |
| JWT handling | Allow-list of eight asymmetric algorithms; `none`, HMAC, `crit`, unlisted rejected; `jku`, `x5u`, `jwk`, `x5c` unused; key type, curve, `use`, `key_ops`, private members, 2048-bit floor checked; library text never escapes; claims checked with the one request time |
| Certificate validity per request | Leaf `notBefore`/`notAfter` checked at the start of every request, also on proxy connections (`pipeline._handle`), and again in the x509 authenticator. Fail-open defaults of `PeerFacts`: DR-07 |
| Revocation scope | Loaded for every client certificate whenever set; a CA without a list fails start. **A certificate inside the list file becomes a trust anchor: DR-01** |
| Request smuggling | h11 0.16; strict head re-check (one length header, `chunked` only, no CL+TE, no bare LF, no folding); body read only after authentication and limits; pipelining closed |
| Credential-file permissions | Checked on the resolved path; the key is loaded from that path; missing file is check 5 (F-18) |
| Secrets in logs | Fixed reasons; Origin truncated and redacted; no header, token, query, body |
| Audit completeness | One record per item and verb per request, also on a cache hit; written before the response; a sink failure fails the request (N-24); decisions before a time-out written. Projection filters unrecorded: DR-05 |
| Outbound connections | Only the issuer and its `jwks_uri`, HTTPS, no redirect, no proxy. Header-phase deadline: DR-10 |

Experiments (scratchpad, not committed):

1. A PEM file with one CRL followed by one self-signed CA certificate,
   loaded with `SSLContext.load_verify_locations(cafile=...)` as
   `server/tls.py` loads `auth.x509.revocation-list`:
   `cert_store_stats()` = `{'x509': 1, 'crl': 1, 'x509_ca': 1}`. The
   certificate is a trust anchor.
2. Import graph of the non-server entry points (section 5).
3. A same-named unreadable Standard placed at another path: the
   misplaced item takes `storage.location-mismatch` and
   `ontology.duplicate-name`; the readable item's status is unchanged.
   No duplicate-name oracle.

## 7. Findings

### DR-01 — major — the revocation-list file can add trust anchors

Location: `server/tls.py: build_context` (`load_verify_locations(cafile=
settings.revocation_list)`); `adapters/x509_leaf.py: revocation_lists`
(extracts only `X509 CRL` blocks); `server/startup.py: check` step 5;
`server/tls.py: Membership.of` (without `needs_chain` it returns the
listed flags, not the anchor).

Spec: PK-ACC-014, PK-ACC-038 (certificates that chain to
`auth.x509.ca-bundle`), PK-ACC-039 (`auth.trusted-proxy.ca-bundle`),
`operator_configuration` (`auth.x509.revocation-list` is a revocation
list), invariant I-37, review F-09.

OpenSSL loads every PEM certificate of the `cafile` as a trust anchor
(experiment 1). Start-up check 5 parses only the CRL blocks, so a list
file that also carries a CA certificate passes. When only one
certificate authenticator is listed, or both with equal bundles,
`Membership.of` reports every verified chain as belonging to the listed
bundle, so a leaf issued by the extra CA (with its CRL in the same file)
authenticates as an `x509` principal with any CN and O as groups, or as
a proxy whose CN is allowed. Files that concatenate an organisation's
CAs with their CRLs are a common operator pattern, so this is an
authentication trust widening through ordinary misconfiguration; F-09
treated the analogous case (a CA without a list) as fail closed.

Amendment: (a) start-up check 5 refuses `auth.x509.revocation-list`
with `access.file-unusable` (`evidence.key`
`auth.x509.revocation-list`, reason "it holds something other than
revocation lists") when the file contains any PEM block other than
`X509 CRL`, or bytes outside PEM blocks that OpenSSL would read as a
certificate; (b) as defence in depth, after the context is built,
`cert_store_stats()["x509_ca"]` equals the number of distinct CA
certificates of the listed bundles, else the same failure; (c) WP5-10
test: a list file with an extra CA and a leaf of that CA is refused at
start; the threat model states that trust anchors come only from the
bundles.

### DR-02 — minor — blocked-state diagnostics bypass the remote filter

Location: `core/operations/common.py: result` (the `names_item` filter
runs only when a snapshot exists); `core/operations/repository.py:
open_snapshot` (request path returns `loaded.blocking`);
`core/inheritance/service.py: resolve_reads` (the operator finding
`inheritance.import-unknown-upstream` is added before the
missing-upstream return); `core/operations/resources.py: _snapshot,
item_text` (`Refused(diagnostics[0])`).

Spec: I-40, PK-ACC-023 (`filtering.surfaces`, errors and diagnostics),
and the code's own rule `OPERATOR_FINDINGS` ("never for a remote
caller"). `server/serve.py` announces this code from
`loaded.blocking`, which confirms it is there.

When an upstream is not fetched, every tool result, and every
`resources/read` or `prompts/get` refusal, of a remote principal carries
the operator's import-list finding with `evidence.upstream`. The content
is operator configuration, not item content, hence minor.

Amendment: apply the remote filter (`names_item`, at least
`OPERATOR_FINDINGS`) to diagnostics of a blocked state in `result` and
in the `Refused` paths, choosing the first remaining diagnostic; unit
test with an unfetched upstream and an import list naming an unknown
entry.

### DR-03 — minor — one enforcement mechanism by discipline only

Location: `core/operations/*`, `core/serving/*` (twelve call sites read
`Snapshot.served()`, `.items`, `.find`, `.diagnostics`, or
`.all_diagnostics()` and apply `may` themselves);
`core/access/declarations.py` (the verbs used at the call sites are
hard-coded, not looked up as plan 4.10 says).

Spec: plan 4.9 ("every read goes through the access set"), F-07
(structural deny-by-default), PK-ACC-045.

Every current call site is correct (section 2), and the differential
oracle covers 40 requests. A future operation that reads
`snapshot.served()` without `may` would leak silently.

Amendment: (a) an architecture test that allows those snapshot
accessors only at the reviewed call sites (`common.find_item`,
`decide_candidates`, `tables`, `listing.select`, `catalog.listed`,
`serving/briefing.build`, `get_context.build`, `health.content_outcome`,
the remote branch of `open_snapshot`, `resources.get_prompt` after
`item_text`, `ServingSession.request`, and the CLI-only operations),
so that a new site needs review; (b) a test that, for each MCP
operation of `declarations.MCP_OPERATIONS`, the verbs of the decision
records it writes equal the declared verb.

### DR-04 — minor — cache inventory record incomplete; access-set memo key

Location: `implementation-log.md` "Cache and memo inventory";
`adapters/access_rules.py: RuleAccess.access_set` (`key = tuple(grant.
binding for grant in grants)`).

Spec: F-07 item 1.

The recorded inventory omits the access-set memo added in WP5-14,
`SchemaStore._validators`, and the per-request recorder, and describes
the per-request `Context.visible` memo as a keyed cache. The
classification of every entry is right (section 3). The memo's
correctness rests on one usable grant per Binding reference, which the
duplicate and conflict rules give today but nothing in `core.access`
asserts.

Amendment: replace the log's table with the table of section 3; key the
memo by `(binding, source)` pairs (or by the grant objects), so that the
key determines the value without relying on a validation rule of
another package.

### DR-05 — minor — projection filters write no decision record

Location: `core/operations/repository.py` remote branch (`readable` over
every item); `core/operations/health.py: run` (`readable` over every
item with an error).

Spec: PK-ACC-026 ("every access decision"), PK-ACC-053 ("one record per
item and verb that a request decides"); `operation_declarations` gives
`validate` and the health resource `verb: none`.

Both paths ask `may("get")` for items without recording. Recording
them would add one record per item to every `validate` call; not
recording is defensible because the operations read no stored item.

Amendment: record the reading as N-38 in `baseline.md` ("a filter of an
operation declared `verb: none` is a projection, not a decision, and
writes no record") and propose the sentence for `access-control@v2`;
or record the decisions. Either is acceptable; silence is not.

### DR-06 — minor — remote draft with `spec.overrides` is not resolved

Location: `core/operations/repository.py: open_snapshot` (remote branch
appends the draft after the resolution).

Spec: `operation_declarations` validate note ("references in the draft
resolve only to items the principal may get"); PK-MCP parity of CLI and
MCP results.

The note limits resolution to readable targets; it does not ask to skip
it. A remote agent's override draft is validated as a plain item and
may be reported valid when the same draft fails locally.

Amendment: resolve the draft's override when the principal may `get`
the target and the same `may` decides every item the override reads;
otherwise report exactly what a nonexistent target gives. Test both. If
the track keeps the current behavior, the owner decides and the
reference page states it.

### DR-07 — minor — fail-open defaults outside the shared-server wiring

Location: `adapters/access_local.py: LocalAccess.access_set` (accepts any
principal); `server/auth/principal.py: PeerFacts` (`not_before =
-inf`, `not_after = +inf` defaults).

Spec: I-37 ("no code path returns allow as a fallback"), F-07 item 2,
F-02.

Neither is reachable today: the server never wires `LocalAccess`, and
`tls.accept` always sets the bounds. Both would fail open if a future
wiring or test helper used the defaults.

Amendment: `LocalAccess` raises for an authenticator other than `local`
(symmetric to `RuleAccess`); `PeerFacts` has no default validity, or an
empty interval.

### DR-08 — minor — `/healthz` contends for the snapshot lock

Location: `server/pipeline.py` step 4 → `ServingSession.state()` →
`SnapshotManager.current()` (stamps every input under one lock).

Spec: PK-ACC-052, review F-25 (memo when the probe is costly), I-49.

`/healthz` is unauthenticated and uncounted; each call stats every
input under the lock that every authenticated request also takes, so an
anonymous client bounded only by `transport.max-connections` can slow
all principals.

Amendment: answer `/healthz` from the last state when a change check
ran within the last second, or with a non-blocking lock attempt that
returns the last known state; record the measurement.

### DR-09 — minor — client certificates refused on an oidc-only server

Location: `server/tls.py: build_context` (`CERT_OPTIONAL` with no trust
anchors when neither `x509` nor `trusted-proxy` is listed).

Spec: baseline N-05 (keys of unlisted authenticators are unused),
PK-ACC-013.

On an `oidc`-only server a client that presents any certificate fails
the handshake and is logged as `access.certificate-rejected untrusted`,
although no certificate is an authentication input.

Amendment: `CERT_NONE` (no certificate request) when no certificate
authenticator is listed; F-09 still holds because no certificate is
presented.

### DR-10 — minor — issuer fetch deadline covers only the body

Location: `adapters/oidc_http.py: _get` (`HTTPSConnection(timeout=10)`
is per socket operation until `getresponse` returns; the absolute
deadline is applied only in the body loop).

Spec: plan 4.6 ("10 seconds ... per response"), I-49, PK-ACC-036.

A slow issuer can drip header bytes and keep start-up, or the one
request thread that refreshes, waiting well beyond 10 seconds. Other
requests are not blocked (the refresh lock is non-blocking).

Amendment: one absolute deadline across connect, request, status line,
headers, and body; test with an issuer that drips header bytes.

### DR-11 — minor — `can-i` assembles the rule base apart from the policy

Location: `core/operations/auth.py: can_i` (`model.build`,
`sources.importable` with the operator key) next to
`adapters/access_rules.py` (`settings.imports`).

Spec: PK-ACC-027, PK-ACC-047 (`can-i` explains the server's decision),
A5-01 delta.

Both paths call the same evaluator functions today, but the rule base
and the import list are assembled twice from two configuration views.

Amendment: one `core.access` function that takes items, principal,
time, imports, and declared upstreams and returns a `Decision`, used by
both; a property test that `can-i` allows exactly the rows of
`RuleAccess.access_set` for every served item of the common fixture.

## 8. Return to implementation track

In contract terms, before WP5-10 and WP5-07 are accepted:

1. Trust anchors for client certificates come from
   `auth.x509.ca-bundle` and `auth.trusted-proxy.ca-bundle` only
   (PK-ACC-014, -038, -039): a revocation-list file holding anything but
   revocation lists fails start-up check 5 with `access.file-unusable`,
   and the TLS context's CA count is checked (DR-01).
2. No diagnostic that names an item or the operator configuration
   reaches a non-local principal, also in a blocked state
   (PK-ACC-023 `filtering.surfaces`; DR-02).
3. The enforcement call sites are pinned by an architecture test, and
   each operation's recorded verb equals its declaration (PK-ACC-045;
   DR-03).
4. The cache inventory in the implementation log matches section 3;
   the access-set memo is keyed so that the key determines the value
   (F-07; DR-04).
5. A reading for projection filters of `verb: none` operations is
   recorded, or their decisions are written (PK-ACC-026, -053; DR-05).
6. A remote override draft is resolved against readable targets, or the
   owner accepts the current behavior (DR-06).
7. Hardening: `LocalAccess` refuses non-local principals, `PeerFacts`
   has no open validity default (DR-07); `/healthz` cannot contend for
   the snapshot lock without bound (DR-08); no certificate is requested
   when no certificate authenticator is listed (DR-09); the issuer fetch
   has one absolute deadline (DR-10); `can-i` and the server share one
   assembly of rule base and imports (DR-11).

Unchanged and confirmed: deny by default (I-37), one identity per
request (I-38), fixed check order with the certificate validity check
first (I-39), non-disclosure with the recorded residuals N-17 and N-34
(I-40), one path for missing and forbidden (I-41), time only as an
authorization input (I-42), secrets (I-43), TLS only (I-44), credential
files (I-45), outbound connections (I-46), read-only server (I-47),
adapters decide nothing (I-48), bounded state (I-49).

## 9. Decisions only the product owner can make

1. D5-01: TLS 1.3 only on the shared server (TLS 1.2 clients and
   proxies cannot connect), versus another way to satisfy F-02 for TLS
   1.2; and the protocol statement for `security@v2`.
2. `cli.server-extra-missing` (environment, exit 3) as a new code for
   `cli@v2`, together with the still provisional decision on the extra
   `processkit[server]` (F-01 item 1).
3. D5-07 (PK1-P4 area): whether reads keep serving the items of a
   direct lock entry the served repository does not declare.
4. DR-06, only if the track does not adopt the amendment: whether a
   remote principal's override draft may stay unresolved.
5. The provisional defaults of F-01 (dependencies, R-03, E-01 to E-03,
   residuals N-17 and N-34, hand-off rows) remain open; nothing in this
   review changes their recommendation.
