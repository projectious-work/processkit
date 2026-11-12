# PK1-P5 — baseline

Step 0 of the spec-driven development cycle
(`.standards/spec-driven-development-cycle.md`). Companion files:
[`traceability.md`](traceability.md) (requirement inventory) and
[`plan.md`](plan.md) (implementation plan). Status: draft for the plan
review of §4. Nothing here changes a specification.

State of the code on 2026-11-11, branch `feat/pk1-p2-cli` at `5f6f883b`:
PK1-P1 and PK1-P2 are implemented in `src/processkit`. PK1-P3 (stdio MCP)
and PK1-P4 (inheritance) are not in the repository; this baseline plans
against the real P2 code and against `../PK1-P3/plan.md` and
`../PK1-P4/plan.md` with their `plan-amendments.md`. The assumptions to
re-check when that code lands are in `plan.md` section 3.

## 1. Frozen specification versions

Frozen in #212 (`status = "frozen"`, `FREEZE.sha256`, tags
`spec/access-control/v1` and `spec/security/v1`).

| Version | Role in this cycle |
|---|---|
| `access-control@v1` | contract, whole: authenticators, principal, Roles and Bindings, access set, filtering, decision log, `auth` commands, shared-server start-up, limits, health endpoint |
| `security@v1` | contract for the shared-server parts: transport hardening (PK-SEC-013, -014, -023 to -027), credential files (PK-SEC-016, -029), and the shared-server halves of PK-SEC-001, -005, -015, -017, -019, -020 |

Freeze check, run before wave 0 and at every integration checkpoint:

```sh
for s in access-control security mcp-context-serving inheritance \
    ontology cli repository-storage content-kinds; do
  (cd spec/$s/v1 && sha256sum -c FREEZE.sha256 --quiet) || echo "DRIFT $s"
done
```

Result on 2026-11-11 at `5f6f883b`: no drift in any of the eight
versions.

## 2. Scope

In scope: `processkit mcp serve --http --listen ADDRESS [--profile
NAME]...`, a read-only shared server over TLS only; the operator
configuration keys of `access-control@v1` and the `transport.*` keys of
`security@v1`; the authenticators `local`, `oidc`, `x509`, and
`trusted-proxy` (identity consumed, never managed) and the anonymous
principal; Roles and `grants-role` Bindings scoped to Containers;
deny-by-default authorization of every read surface; the access set as
cache and assembly input; decision and impersonation log records; HTTP
rejection shapes; `GET /healthz`; transport, per-principal, per-server,
and MCP request limits on HTTP; `processkit auth whoami` and
`processkit auth can-i`; group default pinned profiles
(`mcp.group-profiles`); imported Roles and Bindings of upstreams and
restricted inherited items.

Out of scope, owned by later phases:

| Later phase | Owns | This cycle leaves |
|---|---|---|
| PK1-P6 | dogfooding content, real Roles and Bindings of the governed repositories | a usable server and `can-i` |
| PK1-P7 | `migrate` | unchanged stub |
| PK1-P8 | release evidence, signing, the dependency build gate, performance on the reference host (PK-PERF-003, -004), platform matrix | dependency rows in `docs/dependencies.md`, a 50-principal smoke script, the threat model page |

Requirement counts: 97 rows (45 of `access-control@v1`, 27 of
`security@v1`, 25 handed over); 78 in scope, 13 in scope in part,
2 deferred (PK1-P8), 4 not applicable. Rows: `traceability.md`.

### Deferral hand-off received

`roadmap.yaml` lists `access-control@v1` and `security@v1` for PK1-P5.
The rows below belong to versions that PK1-P5 does not list. They were
handed over by the cycles named and need the owner's confirmation, as
`../PK1-P3/plan-amendments.md` and `../PK1-P4/plan-amendments.md` state.

| Rows | From | Remainder received |
|---|---|---|
| PK-MODEL-050 | PK1-P2 (`ontology@v1`) | label and access filtering on the shared server, ontology/J7 |
| PK-OUT-003, PK-OUT-008 | PK1-P2 (`cli@v1`) | the audit records of `access-control@v1` |
| PK-MCP-057, PK-PERF-003 | PK1-P3 | whole (the measurement of PK-PERF-003 stays PK1-P8) |
| PK-MCP-002, -040, -041, -044, -045, -051, -054, -071, -077, -080, -081, -088, -091; PK-PROD-004, -005 | PK1-P3 | shared-server half: mcp/J6, mcp/J8 steps 4 to 6, mcp/J10 step 2, mcp/J11 |
| PK-INH-030, -031, -060 | PK1-P4 | whole |
| PK-INH-059, -061 | PK1-P4 | the import itself, the warning at shared-server start, the effect of the restricted mark on a shared server; inh/J8 steps 1 to 4 |
| PK-SEC-001, -005, -015 | PK1-P2, -P3, -P4 | shared-server half (`security@v1` is listed; authority exists) |

Nothing is handed on except the PK1-P8 rows of section 2.

## 3. Applicable files

`spec/access-control/v1/`: `requirements.md` (normative, 45
requirements), `interfaces.yaml` (normative where a requirement cites
it), `journeys.md` (J1 to J16 and the component-only list), `schemas/`
(7 schemas), `overview.md` (explanatory; reviewed for contradiction
only). There is no `examples/` directory.

`spec/security/v1/`: `requirements.md`, `interfaces.yaml`
(`shared_server_http`, `limits.transport`, `limit_configuration`,
`network`, `credentials`, `errors`), `schemas/http-rejection.schema.json`,
`journeys.md` (5 steps 2 and 3, 6, 7, 9).

| Journey | Runs in this cycle |
|---|---|
| acc/J1 (release journey 6) to acc/J16 | whole |
| sec/J6, sec/J7, sec/J9 | whole |
| sec/J5 | steps 2 and 3 (shared server); the rest ran in P2 to P4 |
| mcp/J6, mcp/J11 | whole (J11 step 3 see E-01) |
| mcp/J8 | steps 4 to 6 |
| mcp/J10 | step 2 (`GET /healthz`) |
| inh/J8 | steps 1 to 4 |
| ont/J7 | whole |
| mcp/J12 | PK1-P8; a smoke measurement with 50 principals runs now |

### Consumed contracts of other frozen versions

| Consumed | From | Needed for |
|---|---|---|
| tools, resources, prompts, briefing, `limits`, `health`, `pinning`, `errors` (`http_status`, `rpc_code`), `schemas/rpc-error.schema.json`, `schemas/operator-config.schema.json` (`mcp.group-profiles`) | `mcp-context-serving@v1` | the endpoint behind `/mcp`, HTTP statuses of request limits, `/healthz` state, group pins |
| `schemas/log-record.schema.json`, `schemas/diagnostic.schema.json`, result envelope, exit categories, configuration layers, redaction (PK-OUT-004, -009), PK-CLI-049 | `cli@v1` | log records, `auth` command results, start-up failures |
| selectors, Container tree, typed references, relation registry (`grants-role`: subject `principal`, target `Role`, scope) | `ontology@v1` | rule matching, scope, validation codes |
| `schemas/provenance.schema.json` (`origin.upstream`, `restricted`, `restrictedBy`), `access`, `imported_access_rules` | `inheritance@v1` | rule sources and restricted items |
| item locations of Role, Binding, Container | `repository-storage@v1` | fixtures |

## 4. Governing decisions and standards

- Product decisions `docs/v1/decisions.md`: C7 (Kubernetes-pattern
  access control, consumed identity), C8 (two read-only serving modes,
  TLS-only authenticated shared server, no daemon), C10 (one application
  core, thin adapters), C5 and C6 (deterministic assembly; access set
  and lock as inputs).
- Architecture `docs/v1/architecture.md`: PK-ARCH-001 (Python 3.12 or
  later), PK-ARCH-010 (thin adapters), PK-ARCH-011 (ports for
  filesystem, Git, clock, network), PK-ARCH-012, PK-ARCH-013,
  PK-ARCH-014 (no database), PK-ARCH-015.
- Verification `docs/v1/verification-and-release.md`: PK-TEST-006
  (negative cases per authenticator: expired, not-yet-valid,
  wrong-audience, wrong-issuer tokens; untrusted, expired, revoked
  certificates; spoofed proxy headers; disabled anonymous access; proof
  that forbidden items do not appear through list, get, context,
  briefing, references, counts, errors, or timing beyond a documented
  bound), PK-TEST-005, PK-TEST-007, PK-TEST-008 (synthetic identity
  infrastructure, no ambient credentials). Release journey 6.
- ADR 0001 (CLI style B): `auth whoami`, `auth can-i`, `mcp serve`.
- Company standards v2.2.0, binding. Security and software supply
  chain: documented security model with *STRIDE* and the *OWASP Top 10*
  for the HTTP interface; fail closed; no secrets in diagnostics;
  redaction before logging; dependency policy (purpose, maintenance,
  license, provenance, transitive weight, vulnerabilities, platform
  support, standard-library alternative); permanent negative tests.
  Agent-native product interfaces: PW-AGENT-040 (identity never inferred
  from project files, prompts, or environment variables), -041, -043 (no
  credential values in schemas, results, logs), -033 (resources enforce
  the same access as the source); "Transport and deployment" (a remote
  transport needs its own threat model covering identities,
  authorization, TLS, origins, request isolation, rate and concurrency
  limits, tenant boundaries, credential handling, audit, revocation, and
  recovery; stdio assumptions are never exposed on a socket); the
  release-conformance list (authorization denial before effects,
  redaction, malformed and oversized requests). Also: spec-driven
  development cycle; software architecture and code design; application
  configuration; application output, logging, and evidence; agent
  execution budget (at most three sub-agents at once, both tracks).
- Cycle rules carried from PK1-P2 to PK1-P4: the primary session is
  integration owner; the implementation track never reads, lists, or
  runs `tests/acceptance`.
- User-facing behavior: commands, options, result shapes, HTTP paths,
  and codes are fixed by the frozen versions. This cycle introduces no
  new mental model, so no alternatives are drawn.

## 5. Ambiguities and contradictions

Reading rule: schemas, then numbered requirements, then journeys and
interface prose. "Essential" means the two tracks cannot settle the
contract without a decision. Every item states the interim reading the
plan uses. References without a version are to `access-control@v1`.

### Essential

**E-01 — Code for a `limits.*` key in `processkit.toml`.**
PK-ACC-034 ("The limit keys shall follow `security@v1` PK-SEC-019"),
`security@v1` PK-SEC-019 ("If project configuration contains a limit
key, then processkit shall fail with `cli.config-forbidden-key`"), and
`cli@v1` `errors.owned` give `cli.config-forbidden-key`. Against this
stand `interfaces.yaml` `operator_configuration.limit_rules` and
`errors.reused_codes` ("project configuration sets ... a limits.* key
(security@v1 PK-SEC-019)": `cli.config-unknown-key`) and journey 11
("The project configuration fails with `cli.config-unknown-key`"). The
same defect is `mcp-context-serving@v1` journey 11 step 3 (P3 item
N-01, "to be decided before PK1-P5").
Interim reading (numbered requirement first, and the P2 code):
`limits.*`, `transport.*`, and the four `mcp.*` limit keys in
`processkit.toml` fail with `cli.config-forbidden-key`. The last
expectation of acc/J11 and mcp/J11 step 3 are contract defects.
Proposed change: `access-control@v2` and `mcp-context-serving@v2`
correct the journeys and `reused_codes`. Reach: no P5 code (P2 behavior
stays); the acceptance tests of both journeys.

**E-02 — How a request becomes slow.** acc/J11 needs "two concurrent
slow requests of A"; mcp/J11 needs "a test hook that slows assembly
beyond one second". No interface defines a hook, and the journeys run
"against the exact release-candidate artifacts". P3 item N-15 left this
for PK1-P5.
Interim reading: the product has no test hook. A request is in progress
from the moment it passes the limits of `http_endpoints.request_order`
until its response is written, and `mcp.request-timeout-seconds` runs
from that moment ("time from receipt of a request"). The request body
is read inside that span. A client that sends the body slowly therefore
holds a per-principal and a server concurrency slot and reaches the
time limit (-32001, HTTP 200) without any hook. The acceptance track
slows requests this way. Proposed change: both versions state when a
request starts and remove the word "hook". Reach: `server/pipeline.py`
(WP5-12), the acceptance tests of acc/J11 and mcp/J11.

**E-03 — Which certificate authorities the server trusts for the
issuer.** PK-ACC-036 and `authenticators.kinds[oidc].key_discovery`
require an HTTPS fetch of the discovery document and the keys before
the server listens. No operator key names a CA bundle for that
connection, and the journeys use "a test OIDC issuer" that cannot have
a publicly trusted certificate. An implementation that trusts only a
packaged bundle fails every OIDC journey; a test that expects a
`PROCESSKIT_` variable fails the implementation.
Interim reading: the outbound connection uses the default trust store
of the TLS library (`ssl.create_default_context()`), which honors the
OpenSSL variables `SSL_CERT_FILE` and `SSL_CERT_DIR`. The acceptance
harness passes `SSL_CERT_FILE` in the server's environment
(`tests/acceptance/conftest.py` `clean_env(extra=...)` allows it). No
`PROCESSKIT_` variable and no new key exist. Proposed change:
`access-control@v2` adds the operator key `auth.oidc.ca-bundle`
(absolute path, PEM, default: system store). Reach: `adapters/
oidc_http.py` (WP5-09), every OIDC journey.

### Not essential (default stated)

**N-01 — `access.*` keys in `processkit.toml`.** `errors.reused_codes`
gives `cli.config-unknown-key`; the P2 catalog lists `access` under
`forbiddenProjectTables`, so the code reports
`cli.config-forbidden-key`. `cli@v1` PK-CONFIG-002 forbids
"authenticators, credentials, listen addresses, or executables"; an
impersonator list is none of them. Default: follow `interfaces.yaml`;
WP5-01 removes `access` from the forbidden tables so that the key is an
unknown project key. `auth.*` and `tls.*` stay forbidden (acc/J10
step 8).

**N-02 — Health body member.** `overview.md` ("body `{"status":
...}`") against `schemas/health.schema.json` and journeys 1 and 10
(`{"state": ...}`). Default: the schema; the overview is not
normative.

**N-03 — A certificate without an extended key usage extension.**
PK-ACC-038 ("lacks client-authentication usage") and `tls_handshake`
("without client-authentication extended key usage"). OpenSSL accepts
a client certificate that has no extended key usage extension at all
(measured, `plan.md` section 2.3) and rejects one that has the
extension without `clientAuth`. Default: both are refused. The second
fails inside the handshake. The first is detected directly after the
handshake; the server closes the connection before it reads a request,
sends no HTTP response, and logs `access.certificate-rejected` with
reason `usage`. With TLS 1.3 a client sees every client-certificate
failure only after its own handshake has ended, so the two cases look
alike to a client. An acceptance test should assert "no HTTP response
and the log record", not a client-side handshake exception.

**N-04 — Verification failures outside the five reasons.**
`fields.reason` is one of `untrusted`, `expired`, `not-yet-valid`,
`usage`, `revoked`. With `auth.x509.revocation-list` set, OpenSSL also
fails a certificate whose issuer has no list in the file, and a list
that has expired. `applies_to: every client certificate` includes
proxy certificates. Default: fail closed; the handshake fails; reason
`untrusted` for every verification error that is none of expired,
not-yet-valid, usage, or revoked. The reference page tells operators
to supply a current list for every issuing CA of both bundles. The
list is read at start; a new list needs a restart.

**N-05 — Which bundles are trusted in the handshake.** PK-ACC-038
names both bundles without saying whether an authenticator must be
listed. Default: the handshake trusts the bundle of each listed
authenticator (`x509`, `trusted-proxy`). Keys of an authenticator that
is not listed are validated for type and otherwise unused. With
neither listed, the server still requests a certificate and every
presented certificate fails the handshake.

**N-06 — Which bundle a certificate chains to.** `abstain_when` and
PK-ACC-039 distinguish "chains to `auth.x509.ca-bundle`" from "chains
to `auth.trusted-proxy.ca-bundle`"; both bundles may hold the same CA
(acc/J4 uses the test CA for the proxy). Default: the trust anchor of
the chain that the TLS library verified decides. A certificate whose
anchor is in both bundles chains to both. If the same subject name
appears with different keys in the two bundles, the start-up check
fails with `access.file-unusable`.

**N-07 — Log reason for rejections the reason list does not name.**
`unauthenticated_response.log` lists ten reasons; none fits a token
that is not a JWT or has a `groups` claim of a wrong type, an x509
certificate with no or several CN values, or a proxy request with a
missing, empty, or repeated user header. Default: `invalid-token` for
every token defect without its own reason (also a user or group value
outside the bounds of `principal.schema.json`); `missing-user` for the
CN and the proxy user header cases; `untrusted-proxy-header` when
identity headers were removed from a connection that is not a proxy
and no authenticator accepted; `no-credential` when every authenticator
abstained and no identity header was present. With several rejecting
authenticators the reason of the first in chain order is logged.

**N-08 — Claims the token must carry.** PK-ACC-013 validates expiry
and not-before but does not say whether `exp` is required. Default:
`exp`, `iss`, and `aud` are required (a token without `exp` is
`invalid-token`); `nbf` is optional; `iat` is not checked. A token is
expired when `exp + 60 <= t` and not yet valid when `nbf - 60 > t`,
with t the request time. Numeric dates must be JSON numbers.

**N-09 — Signing keys.** `key_discovery` does not state how a key is
selected. Default: by the `kid` header; a token without `kid` is
accepted only when the key set has exactly one key usable for the
algorithm; keys with `use` other than `sig`, with an `alg` that
differs from the token's algorithm, or of a type that does not fit the
algorithm family are never used; the discovery document's `issuer`
must equal `auth.oidc.issuer` and `jwks_uri` must be an `https` URL,
else `access.oidc-unavailable`. Redirects are not followed; proxy
environment variables are ignored (PK-SEC-005: only the issuer's
URLs); responses are bounded to 1 MiB and 10 seconds each.

**N-10 — Paths and methods outside the stated table.** `check_order`
puts the method check before authentication but does not place the
path check. Default: transport limits, Origin, credential in URL,
`Mcp-Session-Id`, then routing: an unknown path is HTTP 404
`access.unknown-path` for every method except `OPTIONS`, which is
always HTTP 405 (PK-SEC-026); a known path with another method is 405
with its `Allow` header. The query component is ignored for routing.

**N-11 — HTTP failures without a code.** No schema covers a request
that is not valid HTTP/1.1, a body that is not `application/json`, a
body without a length, or an unsupported `MCP-Protocol-Version`
header. Default: invalid HTTP syntax, and a request with both
`Content-Length` and `Transfer-Encoding`, is HTTP 400 with an empty
body, the connection is closed, and one `warning` record with event
`security.malformed-input` is written; a `Content-Type` other than
`application/json` on `/mcp` is HTTP 415 and an unsupported
`MCP-Protocol-Version` value is HTTP 400, both with a
`rpc-error.schema.json` body (-32600,
`mcp-context-serving.invalid-argument`); an absent version header is
accepted. `Accept` is not checked. Responses are
`application/json`; the server never opens an event stream.

**N-12 — HTTP status of JSON-RPC answers.**
`mcp-context-serving@v1` `errors` gives 413, 503, and 200 for four
codes. Default for the rest: a request answered with a result or a
tool error is 200; a notification or a client response is 202 without
a body; -32700 and -32600 for an unparsable or invalid message are
400; -32601 and -32602 are 200; -32603 is 500.

**N-13 — Lifecycle without sessions.** PK-SEC-024 forbids sessions;
the MCP lifecycle starts with `initialize`. Default: every POST is
independent. `initialize` answers with the briefing for the request's
principal; every other method is served without a preceding
`initialize`. Each POST that passes the limits counts once against
the rate limits, whatever its method (acc/J11 counts raw requests).

**N-14 — What "accepted" means for the rate limits.**
`limits.counts` ("accepted MCP requests ...; rejected requests ... are
not counted"). Default: a request counts when it passes every check
of `request_order` that is decided before the body is read: the two
per-principal limits, the server limit, `mcp.max-concurrent-requests`,
and a `Content-Length` above `mcp.max-request-bytes`. All are checked
before any counter changes. A request that fails later (chunked body
over the limit, invalid JSON, time limit) stays counted.
`Retry-After` is the whole number of seconds, at least 1, until the
oldest counted request leaves the window; for the concurrency limit
it is 1.

**N-15 — A connection over `transport.max-connections`.** PK-SEC-025
requires an HTTP 503 on a connection the server may not keep, which
needs a TLS handshake. Default: up to 16 connections over the limit
are handshaken at once, answered with 503 without reading a request,
and closed; further ones are closed without a handshake. Each writes
one `security.connection-limit` record.

**N-16 — Candidates of a decision record.** `decision_log.granularity`
("list, get_context, the briefing, resources/list, and prompts/list
decide every candidate item") does not define a candidate. Default:
every served item of the kinds and the namespace scope of the
operation, before selector, profiles, pin, matching, and paging; for
the briefing every item with verb `list` and every always-on Standard
with verb `get`; for a reference, the target with verb `get` only
when the target exists. A `get` whose kind is unknown or whose
namespace or name fails its pattern decides nothing and writes no
record. Records are written also when the result comes from the
cache.

**N-17 — Residual disclosure through references.** PK-ACC-024 returns
a reference to a forbidden item "as unresolved, without the target's
title, labels, or content". The referring item stays valid, while a
reference to a missing item makes it invalid, so a caller who may
read the referring item can tell a forbidden target from a missing
one. Default: as written; the item's validation outcome is not
changed. The reference text is content of an item the caller may
read. Recorded as a known limit in the threat model.

**N-18 — Diagnostics of a readable item that name another item.**
`filtering.surfaces` ("no diagnostic names or describes a forbidden
item"). Default: a diagnostic in `status.validation.diagnostics` of a
readable item is served only when every other item it names (file,
evidence) is readable with `get`; otherwise it is replaced by the same
code without file, evidence, and message facts of the other item.
Result-level diagnostics never come from an unreadable item.

**N-19 — Kinds of unreadable OntologyExtensions.**
`operation_declarations` covers the `ontology` tool only. Default:
for a non-local principal the kind table of a request holds the
release kinds and the kinds of OntologyExtensions the principal may
`get`; another kind token is `content-kinds.unknown-kind` in every
tool, resource, and prompt, and a `validate` draft is checked against
the items the principal may `get`.

**N-20 — Invalid items in the access set.** `access_set.content`
("every ... the principal may read") against
`access_set.local_principal` ("every valid item"); P3 item N-21.
Default: for a non-local principal every served item that a rule
allows is in the set, valid or not; for the local principal the P2
function stays (valid items).

**N-21 — Order of the granting Binding and the form of references.**
Default: the typed reference of an item is `<Kind>/<name>` in the root
Container and `<Kind>/<namespace>/<name>` elsewhere; Bindings are
ordered by that string; `grantedBy.rule` is the lowest matching rule
index of the bound Role; `grantedBy.role` is the Role's typed
reference, not the text of `spec.target`.

**N-22 — Rule sources with inheritance.** PK-INH-030, -031, -060.
Default: a grant counts only when its Binding and its Role are
declared by the same repository (the served repository, or one
imported lock entry). An item that is not restricted is readable when
any admitted source grants it. A restricted item is readable only
when its `restrictedBy` entry is imported, that repository's rules
grant it, and the served repository's rules grant it. An inherited
Role or Binding that a downstream override changed is not a rule of
either source and grants nothing. The decision record names the
served repository's granting Binding when both are needed.

**N-23 — `can-i` order of checks and records.** Default: unknown VERB
(exit 2) first; then the privilege check, which writes the
`access.impersonation` record; then root selection, TYPE, and `-n`
(`content-kinds.unknown-kind`, `access.unknown-namespace`, no
decision record); then the decision and its record. `--as-group`
values are deduplicated and sorted. Without NAME the record has
`name` null.

**N-24 — A decision record that cannot be written.** PK-ACC-026
("shall write every access decision"). Default: fail closed. If the
log sink fails, the request is answered with -32603
`cli.internal-error` (HTTP 500) and no content, and `can-i` exits
with code 5.

**N-25 — Listen address.** `--listen` form `HOST:PORT`. Default: HOST
is an IP literal or a host name; PORT is 1 to 65535 (0 is
`cli.invalid-option-value`, because the address must be known to the
operator); a name that resolves to several addresses binds the first.

**N-26 — Order of start-up refusals that the list does not name.**
Default: invocation errors; operator configuration; root selection
and project configuration (P3 N-10); `--profile` and
`mcp.group-profiles` names against the known profiles
(`mcp-context-serving.unknown-profile`, exit 2;
`cli.config-invalid-value`, exit 1); then the seven checks of
`startup_checks` in order. For check 3 the first missing key in the
order of `operator_configuration.keys` is reported.
`inheritance.import-unknown-upstream` is a warning on standard error
and in the log; the server starts.

**N-27 — TLS protocol versions.** Not stated. Default: TLS 1.2 and
1.3, the library's default cipher list, HTTP/1.1 only (no ALPN offer
of `h2`), no TLS compression, no renegotiation.

**N-28 — Identifier bounds.** `principal.schema.json` bounds user and
group values to 1 to 256 characters. Default: a credential that
asserts a value outside the bounds, or one with a control character,
is rejected (N-07); duplicates of a group are removed.

**N-29 — Health under load.** `/healthz` is unauthenticated and not
counted against limits; health is "evaluated when health is read".
Default: evaluated per request on the current snapshot through the
P3 probe; bounded only by the transport limits.

**N-30 — Shutdown.** Default: on SIGTERM or SIGINT the server stops
accepting, lets requests in progress finish within
`mcp.request-timeout-seconds`, closes, and exits with code 0.

**N-38 — Filters of operations declared `verb: none` (delta review
DR-05).** `operation_declarations` gives `validate` and the health
resource `verb: none`; both ask the access set which items the
principal may `get` (the draft is checked against readable items; the
health `content` code comes from a readable item). PK-ACC-026 and
PK-ACC-053 ask for a record per item and verb "that a request
decides". Default: such a filter is a projection, not a decision, and
writes no record: the operation returns nothing of a stored item, and
a record per served item on every `validate` call would bury the
decisions that release content. Proposed sentence for
`access-control@v2`: "An operation declared with verb none writes no
access decision record."

## 6. Blockers

E-01 to E-03 are essential; under the cycle standard they stop plan
approval (§5) until the owner decides or accepts the interim readings
as the contract. Reach: E-01 acceptance tests only; E-02 the request
pipeline (WP5-12) and two acceptance journeys; E-03 the issuer fetch
(WP5-09) and every OIDC journey. Waves 0 and 1 do not depend on them.

Dependency blockers:

- The PK1-P3 and PK1-P4 code must be on the phase branch before wave 0
  ends; WP5-01 starts with the landing check of `plan.md` section 3.
- Three new runtime dependencies (`plan.md` section 2) need owner
  approval before `pyproject.toml` changes.
- The hand-off table of section 2 needs the owner's confirmation.

## 7. Evidence required for completion

1. `traceability.md` complete: every in-scope row has a passing test
   or a recorded inspection; every deferred row is accepted by the
   owner.
2. `uv run pytest tests/unit tests/component tests/conformance` green,
   `ruff` clean, `uv run python tools/generate.py --check` green,
   freeze check green, `uv lock --check` green,
   `docs/dependencies.md` equal to `[project].dependencies`.
3. Acceptance suite, run by the integration owner only, green for the
   journeys of section 3 without skips other than a named later phase.
4. PK-TEST-006: the negative matrix of `plan.md` section 6
   (WP5-14) with one test per row: every authenticator's rejections,
   spoofed proxy headers, anonymous off, and non-disclosure through
   list, get, context, briefing, references, counts, errors, and
   timing (medians within 2 ms by the method of `filtering.timing`,
   host and numbers recorded).
5. Runtime proofs: no plain-HTTP listener; no response without the
   three security headers; no credential value in any output of a
   debug-level run; outbound connections only to the issuer's
   discovery and key URLs; no file written by the server; no listener
   and no outbound connection in stdio and CLI commands (P2 and P3
   proofs still green).
6. Architecture test: network, TLS, JWT, and certificate modules are
   imported only by the modules listed in `plan.md` section 4.1;
   adapters do not import the access evaluator.
7. Threat model of the shared server (*STRIDE*, *OWASP Top 10*) in
   `docs/reference/shared-server-security.md`; dependency advisory and
   license review recorded in the development note.
8. Smoke measurement with 50 concurrent principals (not a gate);
   host, seed, p50, p95, maximum.
9. Independent conformance review (§8), two rounds at most.
10. Development note `dev-notes/PK1-P5-shared-server-access-control.md`
    with the section 3 results and the defaults applied; `README.md`,
    `docs/reference/`, `CHANGELOG.md` updated; `roadmap.yaml` changes
    only with owner approval.
