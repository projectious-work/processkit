# PK1-P5 — plan review (§4)

Gate §4 of `.standards/spec-driven-development-cycle.md`, round 1.

- Reviewer: Claude Opus 5.5 (`claude-opus-5-5`, Anthropic), a separate
  agent without the author's reasoning. Date 2026-11-11.
- Reviewed drafts: `baseline.md`, `traceability.md`, `plan.md` in this
  directory, at branch `feat/pk1-p2-cli` `5f6f883b` (untracked files).
- Checked against: `spec/access-control/v1/` (requirements, interfaces,
  journeys, all seven schemas, overview for contradiction only); the
  shared-server parts of `spec/security/v1/` (requirements, interfaces,
  `http-rejection.schema.json`, journeys 5 to 7 and 9); the consumed
  parts of `mcp-context-serving@v1` (limits, cache key, pagination,
  generations, health, journeys 6, 8, 10, 11), `inheritance@v1`
  (access import, journey 8), `ontology@v1` journey 7, `cli@v1`
  log-record schema and PK-CONFIG-001 to -008; the traceability and
  plan-amendment files of PK1-P2, PK1-P3, PK1-P4 (and P2
  `verification-1.md`); `docs/v1/architecture.md`;
  `docs/v1/verification-and-release.md` (PK-TEST-006 to -008);
  `.standards/security-and-software-supply-chain.md`;
  `.standards/agent-native-product-interfaces.md`; `roadmap.yaml`
  PK1-P5; P2 code in `src/processkit` (ports, listing, identity,
  config-key catalog).
- Information barrier: under `tests/acceptance` only `conftest.py` was
  read (to confirm `clean_env(extra=...)` for E-03).

## Verdict

**Approve with amendments.** The plan is thorough, sequenced, and MECE
apart from small overlaps; the dependency choices are sound. It may be
baselined (§5) once finding F-01 (owner decisions) is closed and the
amendments of F-02 to F-12 are applied. F-13 to F-28 are minor and may be
applied in the work package that owns them. No finding requires
rejecting the plan, and none requires a change to a frozen
specification before implementation; F-10 and N-17 record
non-disclosure limits that the owner must accept and that are
candidates for `access-control@v2` / `mcp-context-serving@v2`.

Counts: 28 findings — 1 blocking (gate), 11 major, 16 minor.

## 1. Requirement inventory (scripted)

Script: IDs extracted as list items `- **PK-<AREA>-<NNN>:**` after
removing HTML comments (same rule as the drafts), compared with the
rows of `traceability.md`; handed-over IDs looked up in every
`spec/*/v1/requirements.md`; P5 hand-offs collected by grep over the
P2 to P4 traceability, plan, baseline, review, and amendment files.

| Check | Result |
|---|---|
| `access-control@v1` IDs | 45 extracted, 45 rows, each once |
| `security@v1` IDs | 27 extracted, 27 rows, each once |
| Handed-over rows | 25, each once; each exists in its owning `requirements.md` |
| Total rows / distinct | 97 / 97, no duplicate, none missing |
| P2 hand-offs to P5 | PK-MODEL-050, PK-OUT-003, -008, PK-PROD-005 + SEC rows: all present |
| P3 hand-offs to P5 | 17 non-SEC rows (PK-MCP-002, -040, -041, -044, -045, -051, -054, -057, -071, -077, -080, -081, -088, -091, PK-PROD-004, -005, PK-PERF-003): all present |
| P4 hand-offs to P5 | PK-INH-030, -031, -059, -060, -061 + PK-SEC-001, -005, -015: all present |
| Classification counts | 78 in scope, 13 in part, 2 deferred, 4 not applicable: equal to the drafts |
| Rows per WP | equal to `traceability.md` and to the WP requirement lists of `plan.md` |
| WP column vs classification | a row has a WP exactly when in scope or in part |

## 2. Classification of the requirements

My classification of the 97 rows, in the five categories of §4:

| Category | Rows | Notes |
|---|---|---|
| covered | 84 | 72 in scope or in part without condition, plus the 12 rows noted below that need an amendment |
| covered under an interim reading, blocked until the owner accepts it | 7 | PK-ACC-034, PK-SEC-019 (E-01); PK-ACC-051, PK-MCP-040, PK-MCP-081 (E-02); PK-ACC-013, PK-ACC-036 (E-03) |
| not applicable, with rationale | 4 | PK-SEC-002, -003, -018, -028: agree (delivered by P2 to P4; no shared-server remainder) |
| deferred with explicit authority | 2 | PK-SEC-010, -030 to PK1-P8: agree; roadmap PK1-P8 lists `security@v1` |
| requires a specification change | 0 | the residual limits of F-10 and N-17 are covered as written; the owner accepts them (F-01) |

The 25 handed-over rows and the P5 halves of PK-SEC-001, -005, -015 are
covered, but their authority is pending: the roadmap entry of PK1-P5
lists only `access-control@v1` and `security@v1`, so the owner confirms
the hand-off table (F-01).

Disagreements and conditions (classification category unchanged, plan
amended):

| Row | Issue | Finding |
|---|---|---|
| PK-ACC-014, PK-ACC-038 | validity checked only at handshake; resumption and keep-alive | F-02 |
| PK-ACC-038 | revocation list must apply to proxy certificates also when `x509` is not listed | F-09 |
| PK-SEC-014, PK-MCP-041 | cross-principal effects through client-chosen JSON-RPC ids | F-03 |
| PK-PROD-011, PK-ACC-023 | namespace and Container existence oracle | F-05 |
| PK-PROD-011, PK-ACC-023 | `generation`, cursor staleness, health `content` code | F-10 |
| PK-ACC-027, PK-ACC-053 | `can-i` decision record principal has no authenticator | F-06 |
| PK-ACC-037 | local identity uses the real, not the effective, user | F-21 |
| PK-ACC-051 | late rejections stay counted (N-14) | F-14 |
| PK-ACC-033 | row owned by WP5-06, health half built in WP5-05 | F-22 |
| PK-ACC-016, PK-SEC-027 | library exception texts and the logged Origin | F-23 |

## 3. Journey, schema, and work-package coverage

Every in-scope journey step maps to at least one work package
(`traceability.md` journey table checked against the step lists of
acc/J1 to J16, sec/J5 steps 2 and 3, sec/J6, J7, J9, mcp/J6, J8 steps 4
to 6, J10 step 2, J11, inh/J8 steps 1 to 4, ont/J7). Every schema has an
owner: `role` and `binding` (WP5-03, WP5-04, P2), `principal` (WP5-02),
`can-i-result` (WP5-13), `access-log-record` (WP5-08),
`access-rejection`, `health`, `http-rejection` (WP5-05). The component-
only list of `journeys.md` (PK-ACC-017, -022, -044, -045) has unit or
architecture tests. Sequencing is consistent (waves 0 to 4; WP5-12
last), with the exceptions in F-22.

## 4. Findings

### F-01 — blocking (gate §5) — owner decisions outstanding

Spec: cycle standard §4, §5, §7; `roadmap.yaml` PK1-P5 `specs`;
PK-SEC-011; PK-ARCH-001.

Approval under §5 needs the owner's decision on:

1. E-01, E-02, E-03: accept the interim readings as the contract for
   this cycle (judgement in section 5 below) and the proposed v2
   changes.
2. The three runtime dependencies (`cryptography`, `pyjwt`, `h11`) and
   plain dependencies versus an optional extra `processkit[server]`.
3. The hand-off table of `baseline.md` section 2 (rows of
   `ontology@v1`, `cli@v1`, `mcp-context-serving@v1`, `inheritance@v1`
   in a phase whose roadmap entry does not list them).
4. R-03: on Python 3.12, either rely on the private
   `SSLSocket._sslobj.get_verified_chain()` (feature-detected), or
   require Python 3.13 when `x509` and `trusted-proxy` are both listed
   with different bundles, or use the public path verifier of
   `cryptography.x509.verification` to decide bundle membership (see
   F-24).
5. Acceptance of the residual non-disclosure limits: N-17 (reference
   validity), F-10 (`generation`, cursor staleness, `/healthz` and the
   health `content` check), as threat-model entries and v2 proposals.

Amendment: record each decision in `plan-amendments.md` before C0.
WP5-01 does not add dependencies before item 2; WP5-09 does not start
before E-03; WP5-12 does not start before E-02.

### F-02 — major — certificate validity is checked once per connection

Spec: PK-ACC-014 ("verify ... validity"), PK-ACC-038, PK-ACC-043,
`authenticators.kinds[x509].tls_handshake`.

The plan verifies validity, purpose, and revocation in the handshake
and then trusts `PeerFacts` for the life of the connection. Two paths
let a certificate outlive its validity:

- Keep-alive: the idle timeout applies only between requests, so a
  busy connection can stay open indefinitely; a certificate that
  expires during it keeps authenticating every later request.
- TLS session resumption: Python's server context issues TLS 1.3
  tickets (`num_tickets` default 2) and TLS 1.2 tickets unless
  `OP_NO_TICKET`; a resumed session skips chain verification and
  reports the original peer certificate, so an expired certificate is
  accepted on a new connection within the ticket lifetime.
- TLS 1.2 renegotiation could change the peer certificate after
  `PeerFacts` were taken (client-initiated renegotiation is off by
  default only from OpenSSL 3.0).

Amendment (WP5-10, invariant I-44 extended):

1. Server context: `OP_NO_TICKET`, `num_tickets = 0`,
   `OP_NO_RENEGOTIATION`; a component test shows that a resumption
   attempt yields a full handshake with verification.
2. `PeerFacts` carries the leaf's `notBefore` and `notAfter`. At the
   start of every request on a connection with a client certificate,
   if the request time t is not within them, the server closes the
   connection without a response and logs `access.certificate-rejected`
   with reason `expired` or `not-yet-valid` (same observable as the
   handshake failure). Proxy connections are treated the same.
3. Tests: a keep-alive connection across the leaf's `notAfter` (fake
   clock); resumption; renegotiation attempt.

### F-03 — major — cross-principal effects through JSON-RPC ids

Spec: PK-SEC-014 (request isolation), PK-MCP-041, `security@v1`
`request_isolation`; P3 N-14 ("`notifications/cancelled` cancels the
named request").

Without sessions, JSON-RPC ids are chosen by clients and are not
unique across principals. If the P3 endpoint's cancellation table is
shared, principal B can cancel A's in-flight request by sending
`notifications/cancelled` with A's id. The same holds for any other
id- or token-keyed state (progress tokens), for `logging/setLevel` if
it changes server state, and for JSON-RPC batches (one POST counted
once by N-13 but executing many calls).

Amendment (new baseline item N-31 and WP5-12):

- On the shared server, `notifications/cancelled` is answered with 202
  and has no effect (a client cancels by closing the connection), or
  it is scoped to the same connection and limit identity; the plan
  states which.
- No endpoint state is keyed by a client-chosen id across requests;
  `logging/setLevel` changes nothing shared.
- A JSON array body is rejected (-32600, HTTP 400) and counts once;
  the supported versions have no batching.
- The registry test of WP5-08 enumerates the endpoint's whole method
  dispatch table (also `ping`, `completion/complete`,
  `logging/setLevel`, notifications), and a method without a
  declaration fails closed.
- `test_isolation.py` adds B cancelling A's id and asserts A's result.

### F-04 — major — the non-disclosure oracle of I-40 is ill-defined

Spec: PK-PROD-011, PK-ACC-023, PK-ACC-024; mcp/J6 ("identical to one
from a repository without `doc-style`"); baseline N-17.

I-40 compares each result with the result of "a repository from which
the unreadable items were removed (the cache key and digest
excepted)". That repository differs by construction in more than the
cache key:

- `revision` and `generation` differ (another commit, other items);
  cursors embed the generation;
- under N-17 a readable item that references a forbidden item stays
  valid, but in the reduced repository the reference is unresolved
  and the referring item becomes invalid (`eng-std` → `fin-std` in the
  common fixture);
- principal A of the common fixture cannot `get` any Container; removing
  "unreadable items" would remove `engineering` and make `eng-std`
  invalid.

Amendment (I-40, WP5-07, WP5-14):

1. Define the reduced repository: remove the items the principal
   cannot read with the operation's verb, except Containers, Roles,
   and Bindings; list the members excluded from comparison
   (`generation`, the revision object, cursor strings — compare the
   decoded positions instead) and the expected N-17 difference of
   referring items; justify each in the threat model.
2. Add a mask-free differential oracle: two snapshots that differ only
   in unreadable items (content, title, labels, validity, presence,
   names that sort first) must give byte-identical results for the
   same principal apart from `generation` and revision. This catches
   ordering, count, ranking, and diagnostic leaks without a
   hand-built expectation.

### F-05 — major — namespace arguments disclose Containers

Spec: PK-PROD-011, PK-ACC-023, `filtering.surfaces` (errors and
diagnostics); P3 amendment E-01 (bad namespace in `get` is
`item-not-found`, "everything else is `invalid-argument`").

Missed surface: the `namespace` argument of `list`, `get_context`,
`resources/read`, `prompts/get`, and the briefing's Container data.
For principal A of the fixture, `list(kind=Standard,
namespace=finance)` returns an empty page while
`list(..., namespace=nope)` returns `invalid-argument`: the existence
of a Container the principal cannot read is observable. The fixture
also shows that ordinary Roles do not grant `get` on Containers, so
"may get the Container" alone is too strict.

Amendment: new baseline item N-32 with interim reading — for a
non-local principal a namespace is known when it is `root`, when the
principal may `get` its Container, or when it holds an item the
principal may read with the operation's verb; every other namespace
behaves exactly as a non-existing one (same code, message, and
result). Add a row to section 4.9 and to the PK-TEST-006 matrix, and a
WP5-07 test comparing `finance` with `nope` for A.

### F-06 — major — `can-i` decision record cannot validate as planned

Spec: PK-ACC-027, PK-ACC-053, `access-log-record.schema.json`
(`fields.principal` → `principal.schema.json`, `authenticator`
required; `impersonator` = "the principal that impersonated"); acc/J9
step 4 (records valid against the schema).

`plan.md` 4.15 says "authenticator of the record: `local` for the
impersonator; the impersonated principal has user and groups only".
A `fields.principal` without `authenticator` fails the schema, and
putting the impersonator into `principal` contradicts the schema's
meaning of `impersonator`.

Amendment (missed ambiguity, new N-33): `access.impersonation` has
`principal` = the invoking local principal and `impersonated` =
`{user, groups}`; `access.decision` has `principal` = `{user: --as,
groups: --as-group deduplicated and sorted, authenticator: "local"}`
(the only authenticator of a CLI invocation, `authenticators.kinds
[local].use`) and `impersonator` = the invoking local principal. WP5-13
validates both records against the schema.

### F-07 — major — caches and structural deny-by-default

Spec: PK-ACC-020, PK-ACC-044, PK-ACC-046, PK-MCP-032; PW-AGENT-033;
I-37.

Section 4.9 has one row for "cache" (the result cache keyed by the
digest). P3 and P4 will hold other memoized state: briefing parts,
validation status and diagnostics per snapshot, the kind table,
reference resolution, the health probe, and the rule base of this plan.
Any of them that stores a principal-dependent projection under a key
without the access-set digest and pins leaks between principals. Also,
the plan says the local principal "never reaches `core.access`" but
not how the shared server is prevented from using the allow-all
adapter.

Amendment:

1. Landing check (A5 table) gains a row: inventory every cache and
   memo in `core/serving`, `core/inheritance`, `mcp`; classify each as
   principal-independent (keyed by generation only) or keyed by digest
   and pins; principal-dependent projections (N-18 diagnostic
   reduction, N-17 references, N-19 kind table, excluded reports) are
   applied after any cache keyed without the digest.
2. The shared-server composition root wires only
   `adapters/access_rules.py`; `access_rules` raises on a principal
   whose authenticator is `local`; the architecture test forbids any
   import of `adapters/access_local.py` from `processkit.server`.
3. Test: two principals with different access sets alternate the same
   requests against a warm cache (every tool, resource, prompt, and the
   briefing), and each result equals the cold result of that principal.

### F-08 — major — PK-TEST-006 matrix misses surfaces and attacks

Spec: PK-TEST-006; `filtering.surfaces`; release-conformance list of
the agent-native standard (authorization denial before effects,
malformed and oversized requests).

The matrix of WP5-14 has one row per surface family. Required
additions, each one test:

- Surfaces: `resources/list`, `prompts/list`, `explain` (item and
  kind), `ontology` and kind resolution (N-19), `validate` drafts
  (reference to an unreadable item; a draft whose name equals an
  unreadable item — duplicate-name oracle; a Binding draft scoped to an
  unreadable Container), namespace arguments (F-05), cursors (forged
  position, cursor of another principal, stale versus invalid),
  excluded-item reports, `initialize` instructions, rpc error messages
  for unknown kind and namespace, the `processkit:health` resource
  (F-10).
- `oidc`: HS256 signed with the RSA public key as secret (algorithm
  confusion); a `kid` of a key whose type does not fit the algorithm;
  `jku`, `x5u`, `jwk`, `x5c` header parameters (never used); `crit`
  header; two `Authorization` headers; token signed by a foreign key
  with a known `kid`; `exp` as a string and as `true`.
- `x509`: a certificate that expires on a kept-alive connection;
  resumption (F-02); a revoked proxy certificate with only
  `trusted-proxy` listed (F-09).
- `trusted-proxy`: identity headers in mixed case, repeated, and with
  an empty value on a non-proxy connection; a proxy certificate from
  the x509 bundle with `x509` before `trusted-proxy` (documents the
  operator hazard of F-28).
- Isolation: F-03 cases.

### F-09 — major — revocation list scope (N-05 against `applies_to`)

Spec: PK-ACC-038 ("listed in `auth.x509.revocation-list`");
`operator_configuration` `auth.x509.revocation-list` `applies_to:
every client certificate`.

N-05 says keys of an authenticator that is not listed "are validated
for type and otherwise unused". Read literally, with only
`trusted-proxy` listed a configured revocation list would be ignored
and a revoked proxy certificate accepted (fail open). N-04 also leaves
a misconfiguration (no list for an issuing CA, an expired list) to be
discovered as every connection failing with reason `untrusted`.

Amendment: N-05 excludes `auth.x509.revocation-list`, which applies to
every presented certificate whenever it is set. Start-up check 5
fails with `access.file-unusable` (`evidence.key`
`auth.x509.revocation-list`) when the file has no list for a CA of a
loaded bundle; a list whose `nextUpdate` has passed logs one warning at
start. Tests in WP5-10.

### F-10 — major — side channels through generation and health

Spec: PK-PROD-011, PK-ACC-023, PK-ACC-033; `mcp-context-serving@v1`
`generations.identifier`, `pagination.cursor`, `health`,
`health-report.schema.json`, PK-MCP-088.

Missed ambiguities. The tool-result member `generation` hashes
`[kind, namespace, name, digest]` of every item, readable or not, and
cursors carry it, so a principal can observe that unreadable content
changed (also through `cursor-stale` versus `cursor-invalid`). The
health `content` check fails for an invalid unreadable item, which
makes `/healthz` and `processkit:health` `degraded`, and the latter
carries the `code` of the first finding, which may come from an item
the caller cannot read.

Amendment (new N-34, threat model, F-01 item 5):

- `generation` follows the frozen formula over all served items
  ("equal content gives an equal identifier"); the change-detection
  channel is a recorded limit; the comparison oracles of F-04 mask it.
- `/healthz` and the resource report the global state (PK-MCP-088
  requires the same state).
- In `processkit:health` read by a non-local principal, `checks[].code`
  of `content` is taken only from a finding of an item the principal
  may `get`, and omitted otherwise (the schema does not require
  `code`).
- Proposed v2 change: state both rules in `mcp-context-serving@v2`.

### F-11 — major — the plan rests on P3 and P4 code that is not there

Spec: cycle standard §4, §6; baseline section 6.

Section 4.9 and the ports of 4.2 are derived from the P3 and P4 plans;
19 assumptions (A5-01 to A5-19) are unverified. The enforcement
checklist is the core of this phase's security and can only be
complete against real code.

Amendment: when the landing check finds a difference in A5-01 to
A5-10 or in the cache inventory of F-07, the integration owner
requests a delta review of sections 4.2, 4.9, and 5 from the plan
reviewer before WP5-03 and WP5-07 start (within the review-round
budget), and records it in the cycle record.

### F-12 — major — the planned traceability check does not cover hand-offs

Spec: cycle standard §1, §4.

The script of `plan.md` section 6 checks the access-control and
security IDs and the total of 97, but not that the 25 handed-over IDs
equal the hand-offs of the earlier cycles; a dropped hand-off would
pass.

Amendment: the script also extracts the P5 hand-offs from
`../PK1-P2/`, `../PK1-P3/`, `../PK1-P4/` (traceability and
plan-amendments) and asserts set equality with the handed-over table,
and asserts that each handed-over ID exists in its owning
`requirements.md`.

### F-13 — minor — lingering close

Spec: PK-SEC-025, PK-MCP-040; E-02.

"Close after every rejection that leaves a body unread" makes the
kernel send a TCP reset when unread bytes remain, which can destroy the
401, 413, or -32001 response before the client reads it — exactly the
E-02 path. Amendment: `shutdown(SHUT_WR)` (TLS `unwrap` where
possible), then drain for at most 1 second and 64 KiB, then close;
WP5-11 tests that the client reads the full response.

### F-14 — minor — rejected requests remain counted (N-14)

Spec: PK-ACC-051 ("A rejected request shall not count against a
limit"), `limits.counts`.

N-14 keeps a request counted when it is rejected after the body read
starts (chunked body over the limit, invalid JSON, 415, 400). That
contradicts the literal requirement. Amendment: requests rejected with
an HTTP 4xx before the endpoint runs are removed from the windows
(refund); a time-out (-32001) is an accepted request and stays
counted. Unit test in WP5-06.

### F-15 — minor — HTTP parsing details

Spec: PK-SEC-004, PK-SEC-025; N-10, N-11.

`h11` resolves `Transfer-Encoding` with `Content-Length` by letting
the transfer coding win; it does not reject the request. N-11 needs an
explicit check on the raw headers before `h11` frames the body (WP5-11
already tests the case). Also state: only origin-form targets are
routed (absolute-form and `*` are 404 except `OPTIONS` 405); exact path
match without decoding (`/%6Dcp`, `//mcp`, `/mcp/` are 404); every
deadline is absolute (no per-`recv` timeout), also for the handshake
of the 503 path (N-15). Lower bounds: `h11>=0.16.0` (chunked-trailer
smuggling fix, CVE-2025-43859), `pyjwt>=2.10.1`, and a current
`cryptography`; WP5-01 records the advisory check.

### F-16 — minor — JWT and key-discovery hardening

Spec: PK-ACC-013, PK-ACC-036, `key_discovery`; N-08, N-09.

Add to N-09 and WP5-09: header parameters `jku`, `x5u`, `jwk`, `x5c`
are never used; a token with `crit` is rejected; key type and curve
must fit the algorithm (P-256 for ES256, P-384 for ES384); RSA keys
under 2048 bits and `oct` keys are never used; the key set is bounded
(for example 64 keys); numeric dates are JSON numbers and not booleans;
`iss` and each `aud` value must be strings; several `Authorization`
headers reject (`invalid-token`); the scheme `Bearer` is compared
without regard to case (RFC 7235); a request whose `kid` is known never
waits on the refresh lock; the opener of `oidc_http.py` has only an
HTTPS handler (no `file`, `ftp`, `data`, proxy, or redirect handler) and
builds the discovery URL by appending to the configured issuer.

### F-17 — minor — TLS context details

Spec: PK-ACC-032, PK-ACC-038; N-27; E-03.

- Set `verify_flags` explicitly on both the inbound context and the
  outbound issuer context, so that Python 3.12 and 3.13 behave alike
  (3.13 `create_default_context()` adds `VERIFY_X509_STRICT` and
  `VERIFY_X509_PARTIAL_CHAIN`); tell the acceptance track at C0
  whether the test CA must satisfy strict RFC 5280 checks.
- `load_cert_chain` gets a `password` callback that fails, so an
  encrypted key gives `access.file-unusable` instead of a terminal
  prompt that blocks start.
- ALPN offers only `http/1.1`.

### F-18 — minor — start-up check 4 with a missing key file

Spec: PK-ACC-050 `startup_checks` 4 and 5; PK-SEC-029.

Not stated whether a `tls.private-key` that does not exist or cannot
be examined fails check 4 or check 5. Interim reading: check 4 fails
only on permission bits of an existing file; a missing or unstatable
file fails check 5 (`access.file-unusable`). The key is loaded from the
same resolved path that was checked; the remaining race is recorded
(the directory is not checked by PK-SEC-029).

### F-19 — minor — audit completeness

Spec: PK-ACC-026, PK-ACC-053, cli@v1 `log-record` (`correlationId`).

State that the decisions made before a time-out or cancellation are
still written; every record of a request carries the request's
`correlationId`; the record `time` is a separate clock reading and is
not the request time (I-42 says the clock is read once per request).

### F-20 — minor — N-22 Container identity across repositories

Spec: PK-INH-030, -060; `authorization.allow_when_all` (scope).

N-22 does not say in which tree an imported upstream Binding's scope is
resolved. Interim: in the effective Container tree of the served
snapshot (P4 A5-10); a test with an upstream Binding scoped to a
Container that the downstream overrides.

### F-21 — minor — local identity is the real user

Spec: PK-ACC-037 ("effective operating-system user").

`adapters/identity_os.py` uses `os.getuid()`. Amendment: `os.geteuid()`;
the file is owned by WP5-13 (it is in no work package today).

### F-22 — minor — ownership and sequencing overlaps

Spec: MECE rule of `plan.md` section 6.

- WP5-07 owns `core/operations/*`, which overlaps
  `core/operations/auth.py` (WP5-13) and `unavailable.py` (WP5-12);
  list WP5-07's files explicitly.
- WP5-13 tests `tests/unit/cli/test_auth_dispatch.py` while the
  dispatch in `cli/main.py` is WP5-12's and comes later; move that test
  to WP5-12.
- `docs/reference/shared-server.md` is "generated" but no work package
  owns the generator; WP5-01 or WP5-14 owns it.
- PK-ACC-033 is owned by WP5-06 while its health half is built in
  WP5-05; note the split in the row.

### F-23 — minor — secrets and untrusted text in logs

Spec: PK-ACC-016, PK-SEC-022, PK-SEC-027; security standard
("Redaction occurs before buffering, logging").

Exception messages of `PyJWT`, `ssl`, and `urllib` never reach a log
record or a response (they can contain header or token fragments);
only the typed reason is logged. The rejected Origin is logged
truncated (for example 256 bytes) and as JSON. A debug-level run logs
no header and no request body.

### F-24 — minor — dependency decisions

Spec: PK-SEC-011, PK-SEC-031; security standard, dependency policy;
PK-ARCH-001.

The choices are sound: `h11` (maintained sans-I/O parser, pure Python,
no transitive dependencies) is the right answer to smuggling behind a
proxy; `pyjwt` plus `cryptography` avoids local JOSE and signature
code; the stdlib TLS server keeps the peer certificate, handshake
failure, and check order under processkit's control, which the
contract makes observable. Two points: the claim checks the adapter
re-implements (`exp`, `nbf`, `aud`, `iss`) need the negative tests of
F-08; and for bundle membership the public verifier of
`cryptography.x509.verification` (client verifier with a store per
bundle) is an alternative to the private 3.12 method that also gives
the per-request time check of F-02 — offered to the owner with R-03.
"Supported dependency versions are tested": test the locked versions
and the declared lower bounds once in WP5-01.

### F-25 — minor — health cost and probe

Spec: PK-ACC-052, N-29, R-10.

`/healthz` is unauthenticated and uncounted. WP5-12 measures the probe
cost on the P3 and P4 corpus; if it hashes files per request, a
per-generation memo of the probe result is used (still "evaluated when
health is read" on the current generation).

### F-26 — minor — threat-model content

Spec: security standard "Security model"; agent-native standard
"Transport and deployment".

`docs/reference/shared-server-security.md` covers, besides STRIDE and
the OWASP Top 10, the list of the agent-native standard: identities,
authorization, TLS, origins, request isolation, rate and concurrency
limits, tenant boundaries, credential handling, audit, deployment,
revocation (list read at start, R-13), and incident recovery (server
key rotation needs a restart; issuer key rotation through `kid`
refresh). It records the residuals N-17, F-10, the off-origin
`jwks_uri` (bounded to what the issuer names), and the issuer trust of
E-03.

### F-27 — minor — N-03 operator impact

Spec: PK-ACC-038.

Agree with N-03 (a certificate without an extended key usage extension
is refused). It departs from RFC 5280, where absence means any usage,
and some enterprise CAs issue such client certificates; the reference
page states it.

### F-28 — minor — operator hazards in the chain

Spec: PK-ACC-039, N-06.

When one CA is in both bundles and `x509` precedes `trusted-proxy`,
every proxied request is accepted as the proxy's own identity. The
server logs a warning at start for that configuration, and the
reference page tells operators that the proxy must remove client-sent
identity headers.

## 5. Ambiguities of `baseline.md` section 5

### Essential

| Item | Real? | Essential? | Interim reading | Judgement |
|---|---|---|---|---|
| E-01 | yes: PK-SEC-019 and PK-ACC-034 against `limit_rules`, `reused_codes`, acc/J11, mcp/J11 step 3 | yes: an acceptance test cannot expect both codes | `cli.config-forbidden-key` | best supported: a numbered requirement (PK-SEC-019) outranks interface prose and journeys; same as P2 F-06 and P3 N-01 |
| E-02 | yes: no interface defines the "test hook"; journeys run release artifacts | yes: both tracks need one way to make a request slow | slow request body inside the timed span | best supported and avoids a test hook in release artifacts; add: the -32001 body has `id` null, the response is followed by lingering close (F-13), "receipt" means the end of the request head |
| E-03 | yes: no key names the trust anchors of the issuer connection | yes: OIDC journeys fail unless both tracks agree | platform default store, honoring `SSL_CERT_FILE` / `SSL_CERT_DIR` | best available without inventing a key; note that python.org builds on macOS ship an empty default store, and that a trust anchor taken from the process environment sits beside PK-ACC-011's "operator configuration only"; the v2 key `auth.oidc.ca-bundle` is the right fix |

### Not essential

I agree that N-01 to N-30 are real and not essential, and with each
default, with these changes:

- N-04, N-05: amended by F-09.
- N-08, N-09: extended by F-16.
- N-11: CL with TE needs an explicit check (F-15).
- N-13: plus F-03 (cancellation, batches).
- N-14: refund of late rejections (F-14).
- N-15: the handshake of the 503 path runs under the header timeout.
- N-16: decisions before a time-out are written (F-19).
- N-22: plus F-20.
- N-27: plus F-02 (no tickets, no renegotiation) and F-17.
- N-29: plus F-25.

### Missed ambiguities (to add)

| New item | Subject | Finding |
|---|---|---|
| N-31 | `notifications/cancelled`, id-keyed state, and batches without sessions | F-03 |
| N-32 | which namespaces a non-local principal may name | F-05 |
| N-33 | `principal` and `impersonator` of the `can-i` decision record | F-06 |
| N-34 | `generation`, cursor staleness, and the health `content` code on the shared server | F-10 |
| N-35 | certificate validity after the handshake | F-02 |
| N-36 | start-up check 4 for a missing key file | F-18 |
| N-37 | scope of imported Bindings in the effective Container tree | F-20 |

None of them is essential: the acceptance journeys do not observe them
(acc/J9 validates the record shape, which the interim reading of N-33
satisfies), so each default is set by this plan.

## 6. Security design review (summary)

| Area | Assessment |
|---|---|
| Deny by default at every read path | Sound design (one access set per request, set lookup for `get`, filter before order and count). Gaps: namespaces (F-05), side channels (F-10), cache inventory and allow-all adapter (F-07), oracle (F-04) |
| Authenticator chain | Matches PK-ACC-035 and the interface (first accept, invalid never anonymous, fixed 401 body, reason in the log only) |
| Trusted-proxy stripping and spoofing | Correct: removal before any authenticator, case-insensitive, repeated lines, proxy = bundle and exactly one allowed CN. Hazard F-28 |
| TLS configuration | TLS 1.2+, `CERT_OPTIONAL`, no plain listener. Add F-02 and F-17 |
| Client certificates and CRL | OpenSSL in the handshake, EKU gap closed after it. Add F-02, F-09 |
| JWT validation | Allow-list, no `none`/HMAC, key type check, fail closed on every library exception, own claim checks with the one request time. Add F-16 |
| JWKS refresh and SSRF | `https` only, no redirect, no proxy, size and time bounds, once per 60 s, single flight. Off-origin `jwks_uri` is a recorded residual (F-26) |
| Request smuggling and parsing limits | `h11`, head limit, absolute deadlines, body read at most limit + 1. Add F-15, F-13 |
| Credential files | Rule as PK-SEC-029; F-18 for order; F-17 for encrypted keys |
| Secrets in logs | Constant bodies, no header or query logging, `Redactor`. Add F-23 |
| Audit records | Complete fields, level-independent, fail closed on sink failure (N-24). F-06, F-19 |
| Threading | One limiter lock, single-flight refresh, frozen `RequestContext`, locked sink. F-03 for shared endpoint state |

## 7. Test readiness

`access-control@v1` is test-ready for this cycle once the owner accepts
the interim readings of E-01 to E-03 (F-01): every journey has concrete
fixtures, codes, and schema references; the remaining gaps (N-01 to
N-37) do not change what the journeys observe. `security@v1` is
test-ready for the shared-server journeys (5 steps 2 and 3, 6, 7, 9).
The acceptance track needs from the owner, at C0: the E-01 code for
acc/J11 and mcp/J11 step 3, the slow-body method of E-02, the
`SSL_CERT_FILE` mechanism of E-03, and the certificate profile of F-17.
