# PK1-P5 — implementation log

Implementation track of roadmap phase PK1-P5 on branch
`feat/pk1-p5-access-impl`. Plan: [`plan.md`](plan.md) as amended by
[`plan-amendments.md`](plan-amendments.md) and
[`plan-review.md`](plan-review.md). The track never read, listed, or
ran `tests/acceptance`. All tests of the track live under `tests/unit`
(A5-18), as in the earlier cycles.

Environment: CPython 3.12.11, OpenSSL 3.0.16, `uv` 0.7.22; locked
`cryptography` 50.0.2, `pyjwt` 2.15.1, `h11` 0.16.0.

## Wave 0 — WP5-01

Requirements: PK-ACC-011, PK-ACC-034; PK-SEC-011, -017, -019, -031.

### Landing check (plan section 3) against the real P3 and P4 code

| # | Result | Delta and conservative adaptation |
|---|---|---|
| A5-01 | differs | `AccessPolicy.access_set(principal, items)` took no time and there is no `explain`. Now `access_set(principal, items, request_time=None)`; `AccessSet` gained `binding(...)` (granting Binding of an allowed row). `can-i` calls `core.access` from `core/operations/auth.py` (allowed by plan 4.1), so the port has no `explain`. The rule policy raises when the time is missing (fail closed) |
| A5-02 | differs in part | `Principal`, the frozen `RequestContext`, and one access set per request exist. `ServingSession.request` took no request time; it now takes `request_time` and creates the per-request decision recorder |
| A5-03 | holds in part | `McpEndpoint.handle(raw, principal)` and `lifecycle=False` exist. The endpoint did not report the rpc code of an answer: error answers are now `jsonrpc.Reply` (a `bytes` value that carries the rpc code and the diagnostic code), so stdio callers are unchanged |
| A5-04 | differs | The P3 scheduler is bound to one output stream and keys its entries by the client's JSON-RPC id. It is not used on HTTP. The pipeline has its own admission (`server/limits.py` `Gate`), deadline, and one cancel token per request, so no state is keyed by a client-chosen id (F-03) |
| A5-05 | holds in part | Listing, matching, briefing, catalog, `get`, `describe` filter through the access set with the declared verb. Not principal-aware before this cycle (closed in WP5-07): the draft of `validate` was checked against every item; the kind table and the registry held the entries of every OntologyExtension; the health `content` code came from any item; result diagnostics of the resolution (`snapshot.diagnostics`) reached every caller; `find_item` searched the snapshot before it asked the access set |
| A5-06 | holds | `PinPolicy.pinned_profiles(principal)`, `adapters/pin_static.py` |
| A5-07 | differs in part | `session.health(rc)` needs a request context; `ServingSession.state()` now reads the state without a principal for `GET /healthz` |
| A5-08 | holds | `listing.cache_key` with `accessSetDigest`; cursors bind the digest too |
| A5-09 | holds | `Item.upstream` is the declaring lock entry name (with `/` for transitive entries), `provenance.restricted` and `restrictedBy`, `provenance.overrides`; `access_import.imported` and `unknown` |
| A5-10 | holds | inherited Roles, Bindings, and Containers are items of the effective set |
| A5-11 | holds | value checks added: `https` URL without user information, query, or fragment for `auth.oidc.issuer` and `.audience`; at least one `allowed-names`; header-name syntax; `access` left `forbiddenProjectTables` (N-01) |
| A5-12 | differs in part | the HTTP codes already had `nextAction`; fourteen `access.*` codes added |
| A5-13 | holds | see WP5-04 |
| A5-14 | holds | both `auth` commands and `mcp serve --http` were stubs; `--http` needs `--listen` |
| A5-15 | holds | `Clock.now()` added (epoch seconds) |
| A5-16 | holds | rules extended, see below |
| A5-17 | holds | records are filtered in `Context.log`; the audit path bypasses it |
| A5-18 | holds | every test of the track is under `tests/unit` |
| A5-19 | no owner decision reached this track | the interim readings of the amendments are used |

Namespace arguments (review F-05): the review's example does not occur
in the real code. `list` never compared the `namespace` argument with
the Container tree: an unknown namespace and a namespace without a
readable item both give an empty page with the same bytes; `get`,
`explain`, `resources/read`, and `prompts/get` give `item-not-found`
for both. N-32 therefore holds by construction; WP5-07 pins it with
tests.

Cache and memo inventory (review F-07; replaced after the delta
review, finding DR-04, by the inventory re-derived there):

| State | Location | Key | Lifetime | Class |
|---|---|---|---|---|
| Result cache | `core/serving/cache.py` `ResultCache` | (cache key, source digest); cache key = release, tool, arguments with pinned profiles, generation, access-set digest | generation | keyed by digest and pins |
| Access-set memo | `adapters/access_rules.py` `RuleAccess._sets` | tuple of (Binding reference, source) of the grants that bind the principal at the request time | rule base | principal-independent value (function of rule base, grants, items) |
| Rule base | `RuleAccess._base`, `_items` | identity of the served item list | snapshot | principal-independent |
| Served snapshot | `core/serving/snapshot.py` `SnapshotManager._served` | input stamps | until a change | principal-independent |
| File and Git answers | `RecordingFileSystem._memo`, `FrozenGit._memo` | method, path | snapshot | principal-independent (raw content) |
| Reduced kind table and registry | `Context.visible`, set by `common.tables` | snapshot identity | one request | per request; never crosses requests |
| Schema validators | `core/kernel/schemas.py` `SchemaStore._validators` | schema id | process | principal-independent |
| Kind token index | `core/ontology/kinds.py` `KindTable._by_token` | token | table | principal-independent |
| Path helper | `core/paths.py` `lru_cache` | path text | process | pure function |
| Decision recorder | `core/access/records.py` `Recorder` | row | one request | per request |
| Issuer keys | `adapters/oidc_http.py` `HttpIssuerKeys._keys` | none | process | no caller data |
| Parsed signing keys | `adapters/jwt_pyjwt.py` `PyJwtVerifier._parsed` | JWK and algorithm | process, bounded | no caller data |
| Group pins | `adapters/pin_groups.py` `GroupPins._profiles` | group | process | configuration |
| Health single flight | `core/serving/snapshot.py` `SnapshotManager._landed` | number of the change check | until the next check | the served snapshot itself (principal-independent); handed only to callers that arrived before that check started |
| Limiter windows | `server/limits.py` `Limiter` | (authenticator, user) | idle sweep | per principal by design |
| Connections, threads | `server/listener.py`, `ThreadRunner` | connection | connection | per connection |
| P3 scheduler | `mcp/scheduler.py` | client id | — | not wired on HTTP |

No cache stores a principal-dependent projection under a key without
the digest and pins. Every principal-dependent projection (N-17, N-18,
N-19, the health code, the filter of result diagnostics, excluded
reports) is computed per request, after the principal-independent
caches.

These deltas touch A5-01 to A5-05 and A5-07. Under review finding F-11
the integration owner requests a delta review of plan sections 4.2,
4.9, and 5; this track adapted conservatively and continued, as
instructed.

### Dependencies and advisory review

- `[project.optional-dependencies] server`: `cryptography>=50.0.0`,
  `h11>=0.16.0`, `pyjwt>=2.15.0`; the same three in the development
  group. `uv lock`, `uv sync`. The base package keeps `jsonschema` and
  `pyyaml` only.
- Advisory source reached: the OSV database (`api.osv.dev`), queried
  by package and version on 2026-11-12. Result: no advisory for the
  locked versions and none at the three lower bounds.
- Deviation from the review's bounds, in the stricter direction:
  `pyjwt 2.10.1` (review F-15) has sixteen advisories in OSV, among
  them accepting an unknown `crit` header (GHSA-752w-5fwx-jx9f) and an
  allow-list bypass with `PyJWK` keys (GHSA-jq35-7prp-9v3f); `2.14.0`
  still has two. The bound is `2.15.0`, the lowest version without an
  advisory. `cryptography` 46.0.5 to 49.0.0 have one to six
  advisories; the bound is `50.0.0`. `h11>=0.16.0` as reviewed.
  Details: `docs/dependencies.md`.
- Licences: `cryptography` Apache-2.0 OR BSD-3-Clause, `pyjwt` MIT,
  `h11` MIT; transitive `cffi` (MIT), `pycparser` (BSD-3-Clause).

### Files

`pyproject.toml`, `uv.lock`, `docs/dependencies.md`,
`ontology/source/diagnostics.json`, `ontology/source/config-keys.json`,
regenerated `_data` and `docs/reference`, `core/ports.py`,
`core/config/operator.py`, `adapters/clock_system.py`,
`adapters/access_local.py`, `tests/unit/test_architecture.py`,
`tests/unit/config/test_access_keys.py`, `tests/fakes/identity.py`,
`tests/fakes/__init__.py`.

### Deviations and readings

- Ports: the plan's `LeafCertificate.client_auth(der)` became
  `CertificateReader` with `leaf` (subject CN and O, client usage,
  validity), `bundle`, and `revocation_lists`, because review F-02
  (validity per request), F-09 (a list for every CA), and N-06
  (ambiguous bundles) need those facts. It verifies nothing.
- `IssuerKeys.refresh()` takes no time argument: the 60-second spacing
  uses a monotonic clock inside the adapter and is not an
  authorization input.
- A new interim code outside every contract, as
  `cli.command-unavailable` is: `cli.server-extra-missing`
  (environment, exit code 3), reported when `mcp serve --http` starts
  without the extra.
- `security.credential-file-permissions` now has the fix text of
  `security@v1` (`chmod 600 <path>`).
- Architecture rules added: the three packages of the extra are
  imported only by `server/http11.py`, `adapters/jwt_pyjwt.py`, and
  `adapters/x509_leaf.py`; sockets and TLS only in `server/listener.py`,
  `server/tls.py`, and `adapters/oidc_http.py`; loading
  `processkit.cli.main` or `processkit.mcp.serve` imports no server
  module (import graph over module-level imports); pure server modules
  import no I/O module; `cli`, `mcp`, `server` never import the
  evaluator; `server` never imports `adapters/access_local.py`; no
  server or access module writes a file; `core/access` ranks between
  `inheritance` and `serving`.

Gate after wave 0: `uv run pytest -q` 764 passed; ruff and the
generator check clean; `uv lock --check` clean. Commit `925b7b6d`.

One P2 test changed on purpose (`test_journey_8_configuration`): its
operator file used an audience with user information to prove
redaction. With the A5-11 value check such a value is refused, so the
test now uses a plain audience and asserts that the refusal names the
key and never the value.

## Wave 1 — WP5-02 to WP5-06

### WP5-02 Principal and authenticator chain

- Requirements: PK-ACC-012, -015, -035, -037, -039 (and the pure
  parts of PK-ACC-014, -038: the x509 mapping).
- Files: `server/settings.py` (`ServerSettings`),
  `server/auth/principal.py` (`make`, `ANONYMOUS`, `PeerFacts`),
  `chain.py`, `proxy.py`, `x509.py`.
- Tests: `tests/unit/server/auth/test_chain.py` (all 155 outcome
  combinations for chains of one to three with anonymous on and off;
  fail-closed chain; header removal for seven kinds of peers in any
  letter case and for repeated lines, also when `trusted-proxy` is not
  listed; proxy identity; acc/J4 on fakes; x509 mapping).
- Readings: identity header values are decoded as UTF-8 (they arrive
  as ISO 8859-1 bytes); a value that is not UTF-8, an empty group
  line, or a value outside the bounds rejects with `invalid-token`
  (N-07, N-28). With `auth.anonymous = true` a request whose identity
  headers were removed and that has no other credential is anonymous
  (PK-ACC-035: every authenticator abstained); the headers are never
  an identity. An authenticator that raises rejects.

### WP5-03 Rule model, sources, evaluation, access set

- Requirements: PK-ACC-018, -020, -021, -040, -041, -043, -044, -046;
  PK-MCP-080; PK-INH-030, -031, -060, -061.
- Files: `core/access/model.py`, `sources.py`, `evaluate.py`,
  `accessset.py`, `adapters/access_rules.py`, `adapters/access_local.py`.
- Tests: `tests/unit/access/test_evaluate.py` (J1, J5, J7, J8, J15 on
  the in-memory fixture `tests/fakes/access.py`; exact matching; scope
  tree; validity bounds with offsets and fractions; first Binding by
  code point; additivity property; no clock import),
  `test_accessset.py` (three hand-computed RFC 8785 digests; one rule
  base per item list; fail-closed policy), `test_sources.py` (inh/J8
  steps 1 to 3; N-22; N-37; transitive entry names).
- Readings: N-20 to N-22 and N-37 as written. A Container with an
  error contributes no parent link (fewer ancestors, fewer grants);
  `root` is an ancestor of every Container. A downstream Binding that
  targets an upstream Role grants nothing (one repository must declare
  both). Validity bounds keep their fraction of a second (the P2
  parser drops it).

### WP5-04 Access content validation

- Requirements: PK-ACC-025, -054.
- Files: `core/validation/relations.py` (`_access_rules`),
  `core/validation/engine.py`.
- Tests: `tests/unit/validation/test_access_content.py` (the seven
  additions of acc/J7 with codes, pointers, and files; offsets; the
  Role stays served as invalid).
- Deviations: `ontology.invalid-selector` of a Role rule is reported
  with category `validation`, scope `item`, next action `fix-content`
  (the catalog entry describes the `-l` option: usage, invocation).
  A `grants-role` subject given as a typed reference now gives only
  `ontology.relation-endpoint`; before, an unresolved reference at the
  same pointer was reported as well (acc/J7 expects one code).

### WP5-05 HTTP checks, routes, responses

- Requirements: PK-ACC-052, -055; PK-SEC-013, -014, -023, -024, -026,
  -027; PK-MCP-088.
- Files: `server/http/checks.py`, `routes.py`, `responses.py`.
- Tests: `tests/unit/server/http/test_http_rules.py`.
- Readings: several `Origin` lines never pass; `access_token` is
  found also percent-encoded, without a value, and after `;`;
  `OPTIONS` on an unknown path is 405 with `Allow: GET, POST`; only
  origin-form targets are routed, by exact match without decoding;
  the response allow-list is `Allow`, `Content-Type`, `Retry-After`,
  `WWW-Authenticate` plus the three security headers.

### WP5-06 Access limits

- Requirements: PK-ACC-033, -051 (review F-14).
- Files: `server/limits.py`.
- Tests: `tests/unit/server/test_limits.py` (acc/J11 sequence; sliding
  window; `Retry-After`; order of the four checks; refund; identity;
  idle entries; 16 threads).
- Reading: `mcp.max-concurrent-requests` is the fourth check of the
  same admission, so that "all checked, then all counted" holds for it
  too.

Gate after wave 1: `uv run pytest -q` 864 passed; ruff and the
generator check clean.

## Wave 2 — WP5-07 to WP5-11 (summary; details per package below)

Commits `9127e65b` (WP5-07, WP5-08) and `d0e86397` (WP5-09 to
WP5-11). Gate after wave 2: 970 passed; ruff and generator clean.

## Merge of `feat/pk1-p4-inheritance-impl` (`f16fe67d`)

Merged at the wave 2 boundary as instructed (no rebase). One conflict
in `core/operations/common.py` (both sides added code after
`repository_diagnostics`; both kept). 982 tests passed after the merge.

Consequences for this cycle:

- Rule sources are built from served items only, and the resolver
  serves nothing of a lock entry below an upstream that the upstream
  does not declare, so such an entry is no rule source by
  construction.
- Found while writing the negative test: a *direct* entry of the
  serving lock that the served repository's own `processkit.toml`
  does not declare is still read under an outdated lock (PK1-P4
  reading D-05), so its items, Roles, and Bindings are served items.
  New rule in this cycle (`core/access/sources.py` `importable`): an
  import name counts only when its first segment is an upstream the
  served repository declares (`Snapshot.upstreams`, passed to the
  policy as `declared`); without the declared names nothing is
  imported. `AccessPolicy.access_set` gained the optional argument
  `declared`.
- Negative test:
  `test_an_undeclared_lock_entry_never_contributes_an_access_rule`
  (`tests/unit/access/test_sources.py`): an undeclared entry below a
  declared upstream and an undeclared direct entry, both named by the
  operator's import list, grant nothing through the evaluator, the
  policy, and the serving session.
- Open for the owner (PK1-P4 area, not changed here): reads for the
  local principal still serve the items of an undeclared direct lock
  entry under `inheritance.lock-outdated`.
- The item-scoped findings of the merge (`_item_scoped`) are never
  shown to a non-local principal: `names_item` drops every finding of
  the resolution that has an `item` member in its evidence.

## Wave 2 — details

### WP5-07 Enforcement points

- Requirements: PK-PROD-011; PK-ACC-017, -023, -024, -049; PK-MCP-044,
  -045, -054, -091.
- Files: `core/operations/common.py` (`find_item`, `tables`,
  `item_status`, `decide`, `decide_candidates`, `names_item`),
  `get_item.py`, `list_items.py`, `get_context.py`, `briefing.py`,
  `resources.py`, `ontology.py`, `validate.py`, `health.py`,
  `repository.py` (draft filter), `core/serving/session.py`,
  `core/serving/health.py`, `core/operations/context.py`.
- Tests: `tests/unit/serving/test_enforcement.py` (18): the mask-free
  differential oracle over 40 requests of every tool, resource,
  prompt, and the briefing for six variants of unreadable content and
  for an unreadable OntologyExtension; warm-cache isolation of two
  principals; the reduced-repository oracle; acc/J1, J6; N-32; mcp/J6;
  mcp/J8 step 4; drafts; health; diagnostics.
- Enforcement per row of plan section 4.9, as found in the real code:

| Surface | State before | Change |
|---|---|---|
| `list`, `get_context`, briefing, `resources/list`, `prompts/list` | filtered by the access set | candidates recorded; resources of a kind the principal cannot resolve are left out |
| `get`, `explain`, `resources/read`, `prompts/get` | snapshot search, then access check | access-set lookup first; nothing else depends on existence |
| references (N-17) | resolved for every caller | unresolved without `origin` when the target is not readable |
| item diagnostics (N-18) | served whole | reduced to the code when they name another file or item |
| result diagnostics | every finding of the resolution | findings that name an item, a file other than the two root files, or the operator configuration are not shown to a non-local principal |
| kind table, `ontology` (N-19) | every extension | release entries plus the extensions the principal may get |
| `validate` draft | checked against every item, resolved with the draft | checked against readable items, and the Containers of namespaces with a readable item; the draft joins after the resolution |
| health (N-34) | code of any item | code only from a readable item; state global |
| cache | keyed by digest and pins | unchanged |

- Readings: N-32 for drafts: a namespace is known when the principal
  may get its Container or an item in it. A draft with
  `spec.overrides` is not resolved against upstreams for a non-local
  principal (it would probe unreadable upstream items); it is
  validated as a plain item. Decision records for the kind table: one
  `get` per OntologyExtension, in every request that resolves a kind.

### WP5-08 Operation declarations and audit records

- Requirements: PK-ACC-022, -026, -045, -053; PK-OUT-003, -008.
- Files: `core/access/declarations.py`, `records.py`,
  `adapters/log_sinks.py` (`LockedSink` moved here, `AuditSink`),
  `mcp/protocol.py` (declared methods only), `mcp/jsonrpc.py`
  (`Reply`), `mcp/handlers.py`, `mcp/endpoint.py`.
- Tests: `tests/unit/access/test_operation_declarations.py`,
  `test_records.py` (acc/J16; once per request, also on a cache hit;
  failing audit; level-independent sink; N-33 shapes; no bearer
  material; batch equals single records).
- Reading (N-16): acc/J16 says "one record ... for the first call";
  with the reference of `eng-std` to the existing `fin-std` the `get`
  writes a second record (`get`, `fin-std`, deny). The baseline
  default is used; an acceptance test that counts records per call
  must allow it.

### WP5-09 OIDC authenticator

- Requirements: PK-ACC-013, -036.
- Files: `server/auth/oidc.py`, `adapters/jwt_pyjwt.py`,
  `adapters/oidc_http.py`.
- Tests: `tests/unit/server/auth/test_oidc_claims.py`,
  `tests/unit/adapters/test_jwt_verifier.py` (real libraries: eight
  algorithms; `none`, HMAC, unlisted; HS256 with the RSA public key
  as secret in PEM and DER; key type and curve; `use`, `alg`,
  `key_ops`; `oct`, private, and 1024-bit keys; tampering; foreign
  key with a known `kid`; `jku`, `x5u`, `jwk`, `x5c`; `crit`;
  malformed and 1 MiB tokens), `test_oidc_http.py` (in-process HTTPS
  issuer: unreachable, untrusted, status, redirects, issuer mismatch,
  `http`, `file`, `ftp`, `data` URLs, oversized, slow, bounded key
  set, refresh spacing and single flight, proxy variables,
  `SSL_CERT_FILE`).
- Deviation: the fetch uses `http.client.HTTPSConnection`, not
  `urllib.request`: there is no opener, so no redirect, proxy, or
  other scheme handler exists. A refresh never waits: a caller that
  finds a fetch running gets the current keys.
- Readings: unknown `kid` after the refresh is logged as
  `bad-signature`; a `kid` whose key does not fit the algorithm as
  `rejected-algorithm`; a token without `kid` and without exactly one
  fitting key as `invalid-token`; non-finite numeric dates reject.

### WP5-10 TLS, client certificates, credential files

- Requirements: PK-ACC-014, -038; PK-SEC-016, -029.
- Files: `server/tls.py`, `server/credfile.py`, `server/auth/x509.py`,
  `adapters/x509_leaf.py`.
- Tests: `tests/unit/server/test_tls.py` (loopback; 22 with Python
  3.13, 21 and one skip with 3.12).
- **Deviation from baseline N-27 (TLS 1.2 and 1.3): the server offers
  TLS 1.3 only.** Measured: with `OP_NO_TICKET` and `num_tickets = 0`
  a TLS 1.2 client still resumes a session by its ID
  (`session_reused` true), and the standard library has no public way
  to switch the server's session cache off. Review F-02 requires that
  a resumption attempt yields a full handshake with verification.
  With TLS 1.3 and no tickets this holds (tested). Proposed change:
  `access-control@v2` or `security@v2` states the protocol versions.
- Readings: trust anchors are self-signed roots (no partial chains);
  verification flags are set as a whole, so Python 3.12 and 3.13
  verify alike (no strict RFC 5280 flag: the test CA of the
  acceptance track needs no special profile); a leaf that cannot be
  parsed is refused as `untrusted`.
- R-03 as decided: no private `ssl` API. On Python 3.12 `x509` and
  `trusted-proxy` with different bundles are refused at start
  (`access.file-unusable`, key `auth.trusted-proxy.ca-bundle`); with
  3.13 the trust anchor of `get_verified_chain()` decides (tested on
  3.13.5).

### WP5-11 HTTP/1.1 connections and transport limits

- Requirements: PK-SEC-004, -020, -021, -022, -025.
- Files: `server/http11.py`, `server/listener.py`, `server/listen.py`.
- Tests: `tests/unit/server/test_http11.py` (34; raw TLS client, fake
  handler; 22 malformed or ambiguous requests).
- Readings: the header timeout of a new connection runs from the
  accept; on a kept-alive connection the idle timeout runs until the
  first byte of the next request and the header timeout from that
  byte (sec/J9 step 4 needs an idle close without a record after the
  header timeout has long passed). Pipelined requests are not served:
  the response to a request that arrived with more bytes closes the
  connection. A request with a truncated body gets 400 or a plain
  close. Lingering close only after a response that leaves input
  unread.

## Wave 3 — WP5-13, WP5-12

Commit `82b94bf6`.

### WP5-13 `auth whoami` and `auth can-i`

- Requirements: PK-ACC-027, -042, -047, -048 (and PK-ACC-037, review
  F-21: `os.geteuid()`).
- Files: `core/operations/auth.py`, `cli/auth.py`,
  `cli/render/text.py`, `adapters/identity_os.py`.
- Tests: `tests/unit/cli/test_auth_commands.py` (acc/J9, acc/J14
  through the real CLI; order of N-23; audit failure exits 5).
- Reading: `can-i` keeps `needs_root = false` in the command table and
  selects the repository itself after the privilege check, so that
  the order of N-23 holds (without the privilege the answer does not
  depend on a repository).

### WP5-12 Shared-server command and request pipeline

- Requirements: PK-ACC-030, -031, -032, -050; PK-MCP-002, -040, -041,
  -051, -057, -071, -077, -081; PK-PROD-004, -005; PK-INH-059.
- Files: `server/serve.py`, `startup.py`, `pipeline.py`, `events.py`,
  `adapters/pin_groups.py`, `cli/main.py`, `cli/table.py`,
  `ontology/source/release.json`.
- Tests: `tests/unit/server/test_startup.py`,
  `test_request_pipeline.py`, `test_serve_process.py`,
  `test_serve_modes.py` (real process over TLS: acc/J1 to J5, J10,
  J11, J12, J16; sec/J6, J7, J9; mcp/J8 steps 4 to 6, mcp/J11;
  SIGTERM).
- Readings: the request time is read once at the start of the
  pipeline and also decides the certificate validity of review F-02.
  A JSON array body is 400 and is refunded (F-03 with F-14: it counts
  at most once, here not at all). `GET /healthz` reads the state of
  the current generation per request (F-25): on the perf corpus (601
  files) the cost is the change detection of one request; no memo
  was needed. The extra is checked after the repository is selected.
  `--listen` with port 0 or a malformed value is
  `cli.invalid-option-value` before any configuration check.
- Changed earlier tests: the later-phase stub list (now `migrate`
  only) in `test_conformance.py` and `test_read_operations.py`;
  `test_stdio_process.py` expects `access.tls-not-configured` for
  `mcp serve --http` without configuration.
- `security.credential-file-permissions` names the mode in its
  message, because `mcp serve` has no `-o json` and the evidence is
  not shown in text.
- Not done: the import warning at start
  (`inheritance.import-unknown-upstream`) is announced on standard
  error and logged, but has no real-process test (it needs an
  upstream cache on disk); the unit tests of PK1-P4 cover the
  finding itself.

## Wave 4 — WP5-14

- Requirements: PK-ACC-001, -010, -016; PK-SEC-001, -005, -012, -015;
  PK-MODEL-050; PK-PERF-003; PK-TEST-006, -007, -008.
- Files: `tests/unit/server/test_serve_conformance.py`,
  `tools/perf/server_smoke.py`, `tools/gen/server.py`,
  `tools/gen/pages/shared-server-security.md`,
  `docs/reference/shared-server.md`,
  `docs/reference/shared-server-security.md`, `README.md`,
  `CHANGELOG.md`, `dev-notes/PK1-P5-shared-server-and-access-control.md`.
- PK-TEST-006 matrix: every cell has a test; the map is in the
  development note.
- Timing (`filtering.timing`): 100 warm-up, 1000 forbidden
  interleaved with 1000 missing `get` requests on one kept-alive
  connection; medians within 2 ms in six parallel suite runs on this
  host (8 CPUs, loaded). The measurement needs raised limits: the
  default `limits.principal-requests-per-minute = 600` rejects it.
- Smoke (not a gate), this host (Linux aarch64, 8 CPUs, Python
  3.12.11), seed 1, corpus `5d1427dc…`, 50 principals with 60
  requests each on kept-alive connections: 112 requests per second,
  no failure, 384 decision records per request; `initialize` p50
  435 ms, p95 698 ms, max 2022 ms; `get_context` p50 422, p95 520, max
  1801; `list` p50 382, p95 465, max 831. One principal alone:
  `initialize` p50 9.6 ms, `get_context` 6.6 ms, `list` 7.4 ms. Before
  the two optimizations below the 50-principal p50 was about 1 s.
- Optimizations that keep the observable behavior: the rule policy
  keeps one immutable access set per list of grants that bind a
  principal at the request time (key: Binding references; no
  identity, no time); the records of one request are built in one
  pass and equal the single records (tested).
- The hand-written threat model lives in `tools/gen/pages/` and is
  copied by the generator, because `docs/reference/` is a generated
  directory (its drift check removes other files).
- Gate at the end: 1027 passed, 1 skipped (Python 3.12: the dual-bundle
  membership test); six runs of the whole suite in parallel, six times
  green; `ruff`, `tools/generate.py --check`, `uv lock --check`,
  freeze check of eight specifications, traceability check (97 rows,
  25 handed over, each in its owning `requirements.md`) clean.
  Server, adapter, access, and auth tests also pass on Python 3.13.5
  (229) and with the lower bounds `cryptography 50.0.0`,
  `pyjwt 2.15.0`, `h11 0.16.0` in a clean environment (228, 1 skip).
  In an environment with `jsonschema` and `pyyaml` only, every
  non-server command runs, no server module is loaded, and
  `mcp serve --http` reports `cli.server-extra-missing` (exit 3).

## Contract defects and proposed specification changes

| # | Reference | Finding | Reading used |
|---|---|---|---|
| D5-01 | review F-02 against baseline N-27 | no resumption cannot be had with TLS 1.2 through the public `ssl` API | TLS 1.3 only |
| D5-02 | `filtering.timing.measurement` against `limits` defaults | 2100 requests of one principal exceed 600 per minute | the measurement raises the limits |
| D5-03 | acc/J16 against `decision_log.granularity` (N-16) | "one record for the first call" while the reference of `eng-std` decides `fin-std` too | N-16 |
| D5-04 | `security@v1` `credential_files.on_refusal` | `evidence.mode` is not observable for `mcp serve` (no `-o json`) | the message names the mode |
| D5-05 | PK-SEC-025 `transport.header-timeout-seconds` "from the end of the previous request" against sec/J9 step 4 | a kept-alive connection would be closed with a rejection record before the idle timeout | idle timeout until the first byte, header timeout from it |
| D5-06 | acc/J7 `ontology.relation-endpoint` | PK1-P2 reported an unresolved reference at the same pointer as well | only `relation-endpoint` |
| D5-07 | PK1-P4 reading D-05 | a direct lock entry that the served repository does not declare is still served under an outdated lock | not changed; such an entry is never a rule source |
| D5-08 | E-01, E-02, E-03, N-17, N-34 | as in the baseline and the review | interim readings |
| D5-09 | `operator_configuration` `auth.oidc.audience` "https URL" | user information, query, and fragment are refused here | stricter value check |

## Not satisfied or only in part

- PK-PERF-003: smoke only; the measurement on the reference host is
  PK1-P8.
- PK-SEC-010, -030: PK1-P8 (deferred rows).
- PK-SEC-012: no security defect was reported in this cycle; the
  negative tests above are permanent.
- Review F-02 test "renegotiation attempt": not executable (TLS 1.3
  has no renegotiation; `OP_NO_RENEGOTIATION` is asserted). "A
  keep-alive connection across `notAfter`" is tested in the pipeline
  with a settable clock, not with a real certificate that expires
  during the test.
- PK-INH-059: the warning at shared-server start has no real-process
  test.
- macOS and OpenSSL 3.5 were not available; evidence is PK1-P8.
- The acceptance suite was never read or run by this track.

## Flake check before the hand-over

Parallel runs of the whole unit suite found two load-sensitive tests
of this cycle, both in the tests and not in the product:

- `test_a_rejection_with_an_unread_body_is_readable` sent 200 KiB of
  unread body, more than the 64 KiB the lingering close drains
  (review F-13), so the connection could be reset. The guarantee is
  now tested within the bound (40 KiB); beyond it a response or a
  reset is accepted and the server must survive.
- `test_journey_11_concurrency_and_mcp_journey_11` relied on a
  one-second request time-out while it started further connections;
  the time-out is 6 seconds and the replies are captured in the
  polling loop.

Evidence: before the fixes 3 failures in 4 parallel runs and 1 in 12;
after them eight runs of `tests/unit/server` and `tests/unit/mcp` at
the same time, eight times green (209 passed, 1 skipped), and the
whole suite once more (below).


## Delta plan review (`plan-review-delta.md`) — DR-01 to DR-11

The integration owner merged `feat/pk1-p4-inheritance-impl` again
(`cc992b86`; 1032 unit tests before this work). All eleven findings
are fixed; each has a negative test written with the fix.

| Finding | Status | Change | Tests |
|---|---|---|---|
| DR-01 (major) | fixed | `server/startup.py`: a revocation-list file that holds anything but `X509 CRL` PEM blocks fails check 5 (`access.file-unusable`, key `auth.x509.revocation-list`, "it holds something other than revocation lists") before the TLS context is built; after it is built, the number of certificates the context trusts (`tls.trusted_certificates`, `cert_store_stats()["x509"]`) must equal the number of distinct certificates of the listed bundles, else the same failure. The second check also covers a file that changes between the check and the load, and any loader that adds an anchor | `test_startup.py::test_dr_01_*` (2), `test_tls.py::test_dr_01_a_ca_in_the_revocation_file_never_authenticates` (real files: the hazard, the refusal for `x509` and for `trusted-proxy`, the raced file, a bundle read differently), `test_serve_modes.py::test_journey_10_start_up_conditions` (real process refuses) |
| DR-02 | fixed | `core/operations/disclosure.py` (`names_item`, `blocked_for_remote`); applied to the blocking findings in `open_snapshot` (all operations, the `Refused` paths of resources and prompts) and in `ServingBackend._call`. A blocked state keeps a reason: when every finding had to go, the bare code of the first error stays | `test_delta_review.py::test_dr_02_*` (2; unfetched upstream with an import list naming an unknown entry, ten surfaces) |
| DR-03 | fixed | (a) `test_architecture.py::test_only_reviewed_sites_read_items_from_a_snapshot` pins the 23 call sites that read items or findings from a snapshot, in both directions; (b) the operations take their verb from `core/access/declarations.py` (`common.verb_of`) and `test_dr_03_recorded_verbs_equal_the_declarations` compares the verbs of the written records with the registry for every MCP operation | as named |
| DR-04 | fixed | the inventory above; the memo key is the tuple of (Binding reference, source) pairs | `test_dr_04_the_memo_key_names_binding_and_source` |
| DR-05 | reading recorded | N-38 in `baseline.md`: a filter of an operation declared `verb: none` (`validate`, the health resource) is a projection, not a decision, and writes no record. Reason: the operations return nothing of a stored item, and one record per served item on every `validate` call would bury the decisions that release content. Proposed sentence for `access-control@v2` | `test_dr_03_*` asserts no record for both |
| DR-06 | fixed | `open_snapshot`: a remote draft with `spec.overrides` joins the resolution when the principal may `get` the inherited item of the draft's identity (the only item an override reads); otherwise it gets the findings of `overrides.apply` for a target that does not exist. A plain draft named like an unreadable inherited item still joins after the resolution (no conflict finding) | `test_dr_06_override_drafts_resolve_readable_targets_only` (readable equals the local answer; unreadable equals missing byte for byte) |
| DR-07 | fixed | `LocalAccess` raises for an authenticator other than `local`; `PeerFacts` defaults to an empty validity interval | `test_chain.py::test_dr_07_defaults_fail_closed` |
| DR-08 | fixed | `SnapshotManager.current_or_last()` (non-blocking lock attempt, else the last served snapshot) behind `ServingSession.state()`; `Pipeline._state` reads the state at most once per second | `test_dr_08_health_never_queues_behind_a_change_check`, `test_request_pipeline.py::test_dr_08_health_is_read_at_most_once_per_second` |
| DR-09 | fixed | `CERT_NONE` when neither `x509` nor `trusted-proxy` is listed | `test_tls.py::test_bundle_membership` (clients with any certificate connect, no peer facts, no rejection record) |
| DR-10 | fixed | `HttpIssuerKeys._get` runs the exchange on a helper thread and shuts its socket down at one absolute deadline that covers connect, handshake, request, status line, headers, and body | `test_oidc_http.py::test_dr_10_*` (dripped header bytes; a peer that never answers) |
| DR-11 | fixed | `core/access/evaluate.py` `bound_grants` (imports, declared upstreams, grants) and `explain`; `RuleAccess` and `auth can-i` both use them | `test_dr_11_can_i_agrees_with_the_server_for_every_item` (property over random principals, every served item, both verbs, same granting Binding), `test_dr_11_both_use_the_same_imports` |

Found on the way and fixed: the remote draft branch of `open_snapshot`
reused the name `known`, which also holds whether the Git state is
known, for a set of namespaces; the uncommitted marks of a draft
validation could be wrong for a principal without readable items. The
variable is renamed (`namespaces`). A test race in
`test_journey_11_concurrency_and_mcp_journey_11` (a poll admitted just
before the slow request was turned away) is removed: `slow_post`
returns only when the server holds the request.

### Loader audit (DR-01, same class of defect)

Every place where a file of the operator or a response of the issuer
reaches a library loader:

| Input | Loader | Can it add a trust anchor or widen identity? | Guard |
|---|---|---|---|
| `auth.x509.revocation-list` | `SSLContext.load_verify_locations(cafile=...)` | yes: every certificate block in the file (measured: `x509` count 2 with one bundle) | file must hold `X509 CRL` blocks only; trusted-certificate count after the build |
| `auth.x509.ca-bundle`, `auth.trusted-proxy.ca-bundle` | same loader; parsed by `cryptography` for the start-up facts | the library also reads `TRUSTED CERTIFICATE` and `X509 CERTIFICATE` blocks that the parser does not; a CRL in a bundle is loaded as a list | the count check: the context must trust exactly the certificates the parser found, so a block the two read differently refuses the start; an extra list only revokes |
| `tls.certificate` | `load_cert_chain` | no: chain certificates are sent to clients and are not added to the verification store (the count check would catch it) | count check |
| `tls.private-key` | `load_cert_chain` with a failing password callback | no; the file is read for the key only | owner-only rule on the resolved path |
| bare server context | `SSLContext(PROTOCOL_TLS_SERVER)` | no default CA paths are loaded (count 0, tested for an oidc-only server) | count check |
| issuer discovery document, key set | `json.loads`, `RSAAlgorithm.from_jwk`, `ECAlgorithm.from_jwk` | no certificate loader is involved; `x5c`, `x5u`, `jku`, `jwk` are never read; private, symmetric, short, and wrong-curve keys never verify | `_fits`, tests of `test_jwt_verifier.py` |
| issuer TLS trust | `ssl.create_default_context()` (platform store, `SSL_CERT_FILE`) | a separate context for the outbound connection only; it is never used for client certificates | interim reading E-03 |
| operator and project TOML | bounded TOML parser | no | key catalog |
| client certificate (leaf) | `cryptography` parser, after OpenSSL verified it | reads names, validity, usage only | verification stays with OpenSSL |

No second defect of this class was found.

### Gate after the delta review

`uv run pytest -q`: 1048 passed, 1 skipped (Python 3.12). `ruff`,
`tools/generate.py --check`, `uv lock --check`, and the freeze check
are clean. Eight runs of `tests/unit/server`, `tests/unit/mcp`, and
the issuer tests at the same time: eight times 221 passed, 1 skipped;
four runs of the whole suite at the same time: see the hand-over
report. The server, access, and delta-review tests also pass at the
lower bounds of the three dependencies (238, 1 skip) and on Python
3.13.5 (224).


## Integration finding on DR-08 — stale `GET /healthz`

Regression of `85e30dbb`: the fix of DR-08 answered `GET /healthz`
from a one-second memo in the pipeline and, under contention, from
the last served snapshot. A change of the working copy followed at
once by a health read was reported with the state before the change
(PK-MCP-089 "when health is read", PK-MCP-088 same state as the
resource, PK-MCP-042, PK-ACC-052).

Fix: both shortcuts are removed. `SnapshotManager.current_shared()`
coalesces health reads instead: a caller takes part only in a change
check that starts after it arrived, so its answer is never older
than the working copy at the time of the request; callers that
arrive while a check runs wait and share the next one; at most one
health-driven check runs at a time. The check itself is the ordinary
`current()` (the stamp comparison decides whether anything is
loaded), so `/healthz` and `processkit:health` read the same state.
The intent of DR-08 holds by this and by the transport limits: any
number of health requests adds at most one check at a time to the
snapshot lock, so an authenticated request waits for one check at
most.

Tests: `test_delta_review.py::test_health_is_never_older_than_the_working_copy`
(change, then an immediate read; equal to the resource; a change
while another health read is in flight),
`::test_dr_08_health_reads_share_one_change_check` (40 concurrent
reads: one check at a time, at most two health checks in all, an
authenticated request served behind one check),
`test_request_pipeline.py::test_healthz_reads_the_state_on_every_request`,
and the real process
`test_serve_conformance.py::test_healthz_follows_the_working_copy_at_once`
(invalid Standard committed, `GET /healthz` on the same connection at
once: `degraded`, as `processkit:health`; healthy again after the
revert).

Gate: `uv run pytest -q` 1050 passed, 1 skipped; ruff and the
generator check clean; parallel runs in the hand-over report.


## Security verification round 1 — V-01 to V-10

Commits: `62276557` (V-01, V-06, V-07; its V-08 and V-09 changes
were withdrawn, see below), the commit that restores the contract
behaviour for V-08 and V-09, and the commit of V-02 to V-05 and
V-10. `57846f37` restores test files outside the track's scope that
`62276557` had reformatted.

| Finding | Result | Change | Tests |
|---|---|---|---|
| V-01 revocation only for the leaf | fixed | `VERIFY_CRL_CHECK_CHAIN`: every certificate of the verified chain is checked; a CA without a list fails the handshake | `test_tls.py::test_v_01_*` (revoked intermediate, intermediate without a list, two levels of intermediates, proxy bundle) |
| V-07 no stated reason | fixed | `access.certificate-rejected` carries `cause`: `revocation-list-missing`, `revocation-list-expired`, `subject-not-readable` | `test_tls.py::test_v_07_*` |
| V-02 findings and kinds depend on unreadable extensions | fixed | the principal view (below) | `test_cross_item_rules.py` R09, R10, R11, R12 |
| V-03 Container cycle through an unreadable Container | fixed | the principal view | `test_cross_item_rules.py` R04, R05 |
| V-04 `revision.uncommitted` | fixed | the revision of the view: readable items and the two root files; the same in every tool and in the briefing; a state without a snapshot counts the root files only | `::test_v_04_*` |
| V-05 decision records of the kind table | fixed | `common.tables` decides nothing; `validate`, `ontology`, and a `get` or `list` with an invalid name or an unknown kind write no record (N-16, N-38) | `::test_v_05_*` |
| V-06 raw library warning on the log | fixed | the leaf parser catches warnings and refuses the certificate (`subject-not-readable`); any other library warning becomes an `access.library-warning` record with the category only | `test_tls.py::test_v_06_*`, `test_serve_modes.py::test_v_09_reserved_names_and_v_06_log_hygiene` |
| V-08 proxy certificate served as its own identity | not changed: open owner decision | behaviour as PK-ACC-035 states; only the start-up warning `access.proxy-bundle-shared` now comes in both chain orders (a log record, no decision) | `test_chain.py::test_v_08_one_ca_in_both_bundles_follows_the_chain`, `test_serve_modes.py::test_v_08_one_ca_in_both_bundles` pin the observed behaviour |
| V-09 `system:` names from a remote authenticator | not changed: open owner decision | behaviour as `access-control@v1` states: no reserved prefix | `test_chain.py::test_v_09_names_with_the_prefix_system_are_ordinary_names`, `test_serve_modes.py::test_v_09_system_names_and_v_06_log_hygiene` pin the observed behaviour |
| V-10 traceability names missing files | fixed | the Verification column names the files that carry the requirement marker | `test_architecture.py::test_the_traceability_matrix_names_test_files_that_exist` |

### The principal view (V-02, V-03, V-04)

Before, a non-local principal was served from the snapshot of the
whole repository, filtered by its access set. Every finding and the
kind table came from the validation of all items, so a rule that
judges one item by another carried facts of unreadable items into
results.

Now `open_snapshot` gives a non-local principal a view: the items its
access set may read (`get` or `list`) are loaded, resolved against
the upstreams, and validated among themselves. The view is kept per
served state and access-set digest (`ServingSession.views`, 16
entries), so principals with equal access share it. Drafts of
`validate` use the same pipeline without the cache. The rule base
and the access set are computed over every identified item of the
state, so that whether an item is served is decided inside the view
and not by a finding that depends on another item. Decision records
still name the candidates of the whole state (N-16).

What stays of an unreadable item, existence only and never a field:

- a typed reference of a stored item to an existing item resolves
  (the accepted residual N-17; a draft's reference does not);
- the Container of a readable item is a known namespace, and a
  readable Container whose parent exists has no `unknown-parent`
  finding; the parent's own parent is not followed, so no cycle
  through it is seen;
- `generation`, cursor staleness, and the health state (N-34).

Cross-item rules of the engine, enumerated from
`core/validation/{engine,containers,relations,extensions}.py` and
`core/kinds/*.py` (every use of the item list, the index, or the
effective tables), each with its differential case in
`tests/unit/serving/test_cross_item_rules.py`:

| Rule | Code or effect | Needed the view | Case |
|---|---|---|---|
| R1 | `ontology.duplicate-name` | yes | R01 |
| R2 | `ontology.duplicate-container` | yes | R02 |
| R3 | `content-kinds.document-name-collision` | restrictive reading, see below | `test_a_file_that_shares_an_identity_with_an_unreadable_file` |
| R4 | `ontology.unknown-parent` | yes (fields); existence is N-17 | R04 |
| R5 | `ontology.container-cycle` | yes (V-03) | R05 |
| R6 | `ontology.unknown-namespace` | yes (fields) | R06 |
| R7 | `ontology.unresolved-reference`, reference entries and `origin` | fields; existence is N-17 | R07 |
| R8 | `ontology.relation-cardinality` | yes, not reported by the verification | R08 |
| R9 | `ontology.extension-duplicate-name` | yes (V-02) | R09 |
| R10 | `ontology.extension-type-name-taken` | yes (V-02) | R10 |
| R11 | `ontology.extension-namespace-taken` (inherited extension) | yes, not reported | R11 |
| R12 | effective kind table and registry: schema, location, and relation types of extension kinds | yes | R12 |
| R13 | `content-kinds.upstream-not-catalogued` | yes, not reported | R13 |
| R14 | `content-kinds.supersession-missing`, `content-kinds.supersession-status` | yes, not reported | R14 (two cases) |
| R15 | inheritance: override, shadow, `inheritance.conflict` | no: judged per identity before the view; findings that name an item are not shown (DR-02, DR-06) | `test_delta_review.py` |
| — | `revision.uncommitted`, briefing mark | yes (V-04) | `test_v_04_*` |

Further rules that needed the same treatment beyond V-02 and V-03:
R1, R2, R8, R11, R12 (schema of an extension kind), R13, R14.

Readings chosen, each the more restrictive one:

- **Readable for the view** is `get` or `list`. An item a principal
  may only `list` is shown with its validity by `list`, so it has to
  be validated; its fields can therefore influence a finding of an
  item the principal may `get`. `access-control@v1` does not name
  the verb. Proposal for `access-control@v2`.
- **One identity in several files** (R3, and two valid files of one
  kind and name): the access set has one row per identity. The row is
  granted only when every file of the identity is granted; a file
  that stops itself (wrong location, missing envelope) gives no row
  and is no part of a view. Consequence: a principal that may read
  one of two colliding files reads neither and can tell that a second
  file exists. Recorded as a residual; closing it needs a decision
  per file (`access-control@v2`).
- The coordinator's rule "a reference to an unreadable item treated
  exactly as a reference to a missing one (N-17)" is implemented as
  N-17 was accepted: the reference is returned unresolved and
  nothing of the target is shown, and the referring stored item
  keeps its validity. Making the referring item invalid would close
  N-17 and contradict the owner's acceptance in `plan-review.md`
  F-01; it is one line (`phantoms` in `open_snapshot`) if wanted.

Cost: one load and validation per served state and access set on the
first request; later requests read the cached view.

### V-08 and V-09 — open owner decisions

`62276557` had implemented both as restrictive interim readings. The
integration owner withdrew that instruction: the changes deviated
from numbered requirements of the frozen `access-control@v1`
(PK-ACC-012, -035, -037, -039, `binding_match`), and an interim
reading resolves an ambiguity, it does not override a requirement.
The contract behaviour is restored; nothing is hardened.

**V-08.** Observed: with one CA in `auth.x509.ca-bundle` and
`auth.trusted-proxy.ca-bundle`, the certificate of a configured
proxy is also an `x509` credential. With `x509` first every proxied
request is served as the proxy certificate's subject (review F-28).
With `trusted-proxy` first a request whose identity headers are
missing or invalid is rejected by `trusted-proxy`, and the chain
goes on to `x509`, which accepts the certificate's subject
(PK-ACC-035: the first authenticator that accepts defines the
principal). Risk: a failure of the proxy to set the headers is
served with the access of the proxy certificate's subject instead of
being refused. Proposed for `access-control@v2`: a proxy connection
without valid identity headers is rejected instead of falling
through; or a CA shared by both bundles refuses the start.

**V-09.** Observed: an OIDC claim, a proxy header, or a certificate
CN or O may carry a user or group with the prefix `system:`, for
example `system:anonymous` or `system:unauthenticated`. The
principal keeps the authenticator that accepted it and differs from
the anonymous principal only in that member. Risk: Bindings match by
name, so a Binding for the group `system:unauthenticated` or the
user `system:anonymous` also matches such a caller. Proposed for
`access-control@v2`: reserve the prefix `system:` for names the
server assigns.


## Security verification round 2 — W-01 to W-03a, V-06a

| Finding | Result | Change | Tests |
|---|---|---|---|
| W-01 a readable item disappears | fixed | only a defect of an item's own file removes its access row (`Item.own_stop`, computed from the file and release data); every other stop is decided in the principal's view | `test_cross_item_rules.py`: R09, R10 (the reproduction), R11, `W01-*`, and the assertion `assert_served` in every case |
| W-02 memory without bound | fixed | cause removed (below); view cache bounded by count and by items, of the current state only; loaded and resolved files shared by all views | `test_view_cache.py` |
| W-03, W-03a delta lists and several lists of one CA | fixed by refusal | a revocation-list file with a delta list or with more than one list for one CA refuses the start (`access.file-unusable`, key `auth.x509.revocation-list`) | `test_startup.py::test_w_03_*`, `test_serve_modes.py` (six real files), `test_tls.py::test_w_03a_one_full_list_per_ca_revokes_at_every_level` |
| V-06a trusted certificates refused by a library warning | fixed | the reader discards library warnings and returns the subject; the contract's bounds are applied by the authenticator (HTTP 401, `invalid-token`) | `test_tls.py::test_v_06_no_library_warning_decides_or_is_printed`, `test_serve_modes.py::test_v_09_system_names_and_v_06_log_hygiene` |

### W-01 — whole-state conditions before the access set

The access set was computed over the items of the served state with
their whole-state flag `stop`. A readable item whose kind was
ambiguous in the whole state (an unreadable extension adds the same
kind) had no row.

Conditions that can stop or drop an item before the access set is
computed, and what decides now:

| Condition | Whole-state effect | Now | Case |
|---|---|---|---|
| kind table: kind unknown or ambiguous (R10, R12) | `stop` (location mismatch, unknown kind) | row kept; decided in the view | R10, R12 |
| extension rules R9 to R11: a readable extension is invalid in the whole state, its kinds vanish | `stop` of items of its kinds | row kept | R09, R11 |
| registry: an instance concept of an unreadable extension named like a kind (`ontology.instance-kind`) | `stop` | row kept | `W01-instance-concept-named-like-a-kind` |
| own file: kind not a string, instance kind of the release, missing or unsupported `apiVersion`, wrong location or file name | `stop` | `own_stop`: no row, for every principal | R01, R02 (the misplaced twin) |
| duplicate identities, one file misplaced (R1, R2) | the misplaced file is unserved | the misplaced file has no row and is in no view | R01, R02 |
| duplicate identities, two valid files (R3, Documents of two sources) | both unserved | row granted when one file is; the files that are not are `hidden` from the view; results of such a set are not cached | R03 |
| Containers and namespaces (R4 to R6) | `unserved` (not `stop`) | never removed a row; decided in the view | R04, R05, R06 |
| inheritance: shadow, override, conflict, restricted items | per identity, before validation | unchanged: the resolution runs on all files for every view; a shadow is no candidate | R11, `W01-invalid-unreadable-upstream-item` |
| document sources | a file matched by two sources is a finding of that file (`content-kinds.document-source-overlap`); two files with one name are R3 | the file's own condition; R3 as above | R03 |
| unidentified items (no kind, no valid name) | no candidate | own file; unchanged | — |

Not changed, and recorded on the threat-model page as open for the
owner: the rule base itself (Containers, Roles, Bindings) is that of
the whole served set (PK-ACC-021), so access can depend on such items
that a principal cannot read.

The reading "a row is granted only when every file of an identity
is" of round 1 is replaced: it made a readable Document disappear
when an unreadable file with the same name was added.

### W-02 — retention, measurement, bound

Measurement (`gc.get_objects`, `gc.get_referrers`, `sys.getrefcount`
on a session with 20 distinct access sets and two rounds of `list`):
24 view snapshots outside the cache stayed alive after `gc.collect()`.
Each was referenced by the request's `Context`, by the closures of
the operation, and by the result `Opened`; the `Context` was
referenced by the finished frames `open_snapshot`, `run_tool`,
`ServingBackend._call`, and `ServingBackend.call`. The frames were
held by a traceback: `RecordingFileSystem._ask` remembered an
`OSError` of a path (for example a file that does not exist) and
raised the same exception object for every later caller. Python adds
the raising frames to the traceback of that object, so it collected
the frames, and with them the context and the view, of every request
that loaded files, for as long as the state was served. Ten access
sets fit the cache, loaded once each, and did not grow.

Fix: the remembered error is kept without a traceback and every
caller gets a copy. Then:

- `ViewCache`: at most 64 views and 200 000 items in all views
  together, least recently used first; a view above the item bound
  is not kept; views of an earlier served state are dropped at the
  next request. At the bound a view is built again on demand: never
  an error, never another access set's view (the key is the state,
  the digest, and the hidden files).
- The loaded and resolved files (`_gather`) are read once per served
  state (`Served.memo`) and shared; a view copies the item shells it
  validates (`_copies`). Only the validation is repeated per view.

Numbers (501 items, `list` with a limit of 5 per principal, in
process, Python 3.12; resident memory after each round; "before" is
`e1129628`):

| Distinct sets | First request, mean | Steady state, mean | Memory before | Memory after |
|---|---|---|---|---|
| 1 | 283 ms → 299 ms | 2.8 ms → 3.0 ms | 41 MiB flat | 40 MiB flat |
| 10 | 153 ms → 132 ms | 2.8 ms → 2.9 ms | 74 → 81 MiB | 45 MiB flat |
| 50 | 150 ms → 121 ms | 141 ms (every request rebuilt) → 3.0 ms | 222 → 402 → 581 → 760 MiB, 201 live snapshots after four rounds | 66 MiB flat, 51 snapshots |
| 100 (above the bound) | not measured → 121 ms | not measured → 110 ms (rebuilt on demand) | not measured | 87 MiB flat, 65 snapshots |

The first request of a state still pays the load of the files once
(about 290 ms here); a rebuilt view costs the validation of its items
(about 110 ms for 400 items).

### W-03 and W-03a — one full list per CA

The public `ssl` interface loads lists into the verification store
and switches the check on; it does not enable delta lists, and
OpenSSL uses one list per issuer. A revocation in a second list of an
issuer, or a base list superseded by a delta, can therefore be
ignored. The guarantee that can be given is the refusal: the start
fails for a file that holds a delta list (critical or not) or more
than one list for one issuer name. With one full list per CA every
listed certificate of a chain fails the handshake (tested at the
leaf and at an intermediate, two intermediates deep).

### V-06a

The round-1 fix let any library warning refuse a verified
certificate. Now the warnings are discarded while the leaf is read
(under the same lock; no text reaches the log), the subject is
returned as it is, and the bounds are the contract's: a CN of 65 or
100 characters is that user; an empty or a 300-character CN is HTTP
401 with `invalid-token`; a three-letter country or a serial number
that is not positive decides nothing. `subject-not-readable` remains
only for a certificate the library cannot parse at all.

## Correction note (PK1-P8)

Added on 2026-11-12 under finding V1-11 of the PK1-P8 verification
round 1. The text above is unchanged. Two phrases read as settled and
are not: "R-03 as decided" (Python 3.12 and client certificates) is a
provisional default of the integration owner, open as OD-39; "the
accepted residual N-17" is a residual recorded for the product owner,
open as OD-40 (`dev-notes/cycles/PK1-P8/baseline.md`, section 5). The
product owner has accepted neither.
