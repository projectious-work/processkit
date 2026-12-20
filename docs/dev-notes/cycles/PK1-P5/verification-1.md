# PK1-P5 — independent implementation verification, round 1

Gate: §8 of `.standards/spec-driven-development-cycle.md`. Verifier:
Claude Opus 5.5 (`claude-opus-5-5`), a separate agent that wrote
neither code nor tests. Branch `feat/pk1-p5-access` at `ad6d7dea`.
Date: 2026-11-12. Host: Linux, Python 3.12.11, OpenSSL 3.5.7, h11
0.16.0, pyjwt 2.15.1, cryptography 50.0.2.

Baseline: `access-control@v1` and the transport and server parts of
`security@v1` (both frozen, `sha256sum -c FREEZE.sha256` passes), the
handed-over rows of `traceability.md`, the interim readings of
`baseline.md` (E-01 to E-03, N-01 to N-38), `plan-amendments.md`
(F-02 to F-28, provisional defaults), `plan-review-delta.md` (DR-01
to DR-11) and the deviations D5-01 to D5-09 of
`implementation-log.md`. Only N-17 and N-34 count as recorded
residual disclosures.

## Verdict

**Not passed: return to the implementation track.** There are three
blocking findings:

- V-01: a client certificate issued by a revoked intermediate CA
  authenticates.
- V-02 and V-03: the validation outcome of a readable item discloses
  an unreadable item beyond N-17 and N-34.

There is no major finding and there are eight minor ones. No
authentication bypass through tokens, proxy headers, the chain order,
or the transport was found. No authorization bypass was found either:
no principal received an item, a name, or a count that its grants do
not allow.

## Counts (97 rows of `traceability.md`)

| Classification | Rows |
|---|---|
| satisfied | 81 |
| partially satisfied | 8 |
| not satisfied | 0 |
| not applicable | 6 (PK-SEC-002, -003, -018, -028 delivered earlier; PK-SEC-010, -030 deferred to PK1-P8 with recorded authority) |
| unverifiable | 1 |
| specification inconsistency | 1 |

## Requirements not "satisfied"

| ID | Classification | Evidence | Required closure |
|---|---|---|---|
| PK-ACC-014 | partially satisfied | V-01: revocation of an intermediate CA is not checked; only the leaf is checked against `auth.x509.revocation-list` | check revocation for every certificate of the presented chain; permanent negative test (PK-SEC-012) |
| PK-ACC-038 | partially satisfied | V-01: a presented certificate (the intermediate) listed in the revocation list does not fail the handshake. V-07: an intermediate without a list is caught only at handshake time | as PK-ACC-014; F-09 start-up rule for issuing CAs, or an explicit operator note |
| PK-PROD-011 | partially satisfied | V-02, V-03 (blocking); V-04 (minor change signal) | the filtered result of a readable item must not depend on unreadable items beyond N-17 and N-34, or the owner accepts each residual explicitly |
| PK-ACC-023 | partially satisfied | `filtering.surfaces` "errors and diagnostics": V-02 and V-03 diagnostics on readable items describe unreadable ones | as PK-PROD-011 |
| PK-ACC-026 | partially satisfied | V-05: records for decisions that were not made (verb-none `validate`, a `get` of an unknown kind or invalid name) | write records only for decisions of the operation's declared verb (N-16, N-38) |
| PK-ACC-053 | partially satisfied | V-05 (as above); every record is schema-valid and level-independent | as PK-ACC-026 |
| PK-OUT-008 | partially satisfied | V-06: a raw Python warning line (not a JSON record) reaches the operational log sink | only JSON log records on the sink |
| PK-SEC-022 | partially satisfied | V-06: the line carries library text and an absolute source path | as PK-OUT-008 |
| PK-ACC-039 | specification inconsistency | V-08: `interfaces.yaml` (trusted-proxy user: "absent, empty, or repeated rejects the request") against PK-ACC-035 (a reject does not end the chain); the implementation follows PK-ACC-035 | owner decision; `access-control@v2` states whether a trusted-proxy rejection on a proxy connection ends the chain |
| PK-PERF-003 | unverifiable | "should" requirement; measurement on the reference host is PK1-P8 (PK-PERF-004); the smoke number of the dev note (about 0.4 s median at 50 principals) was not compared with a bound in this phase | PK1-P8 measurement, as planned |

All other rows are classified satisfied. The evidence for them:

- unit suite: `uv run pytest -q`, 1050 passed and 1 skipped. The skip
  is `tests/unit/server/test_tls.py:282`, which needs Python 3.13 (the
  R-03 default).
- access acceptance suite: `uv run pytest tests/acceptance/access -q`,
  240 passed with no skip. Both suites were re-run by the verifier.
- the attacks listed below.
- inspection, for the rows marked component or inspection in
  `DEFERRED-p5.md`. PK-ACC-017: the architecture test
  `test_adapters_never_reach_the_access_evaluator`. PK-ACC-022 and
  PK-ACC-045: `tests/unit/access/test_operation_declarations.py`,
  which covers the dispatch table and fails closed. PK-ACC-043: the
  request-pipeline and evaluate tests. PK-ACC-044: hand-computed
  RFC 8785 vectors in `tests/unit/access/test_accessset.py`, checked
  by hand. PK-ACC-001: neither `mcp serve --help` nor the reference
  pages present stdio access rules as a confidentiality control.
  PK-ACC-010: the no-write architecture test.
- gate commands: `tools/generate.py --check` 0, `uv lock --check` 0,
  `ruff check src tests/unit tools` 0, `ruff format --check` 0.
  The repository-wide `ruff check` fails only in files unchanged
  since the PK1-P4 merge (`.standards/`, `tests/acceptance/`, and
  others); this is not a P5 regression.

## Findings

Every finding was reproduced at least twice; the blocking ones were
re-run by the verifier personally. Scripts are under the session
scratch directory
`/tmp/claude-1000/-workspace/14787579-6889-4ce9-b1f4-35e1fe11af39/scratchpad/probe/`
(written as `$P` below; `$P/pbase.py` wraps the acceptance helpers).
Run each from the worktree with `uv run python $P/<dir>/<script>.py`.

### V-01 — blocking — certificate from a revoked intermediate CA is accepted

- Spec: PK-ACC-014 ("shall support a revocation list"); PK-ACC-038 (a
  presented certificate "listed in `auth.x509.revocation-list`" fails
  the handshake); `interfaces.yaml` `auth.x509.revocation-list`
  `applies_to: every client certificate`; reference page ("Clients
  send their intermediates").
- Reproduction: `$P/B/b5_intrev.py`.
  - Chain `x509` only; the bundle holds the root.
  - The root issues intermediate "Intermediate R", which issues the
    leaf `CN=via-int, O=ops`. The client sends leaf plus intermediate.
  - The revocation-list file holds the root's CRL listing the
    intermediate, plus the intermediate's own empty CRL.
- Observed: case `int-revoked-by-root` is HTTP 200 for principal x509
  `via-int`. There is no `access.certificate-rejected` record.
- Expected: handshake failure, no HTTP response, and one
  `access.certificate-rejected` record with reason `revoked`.
- Why blocking: an operator who revokes a compromised issuing CA
  still admits every certificate it issued. That is an authentication
  bypass of the revocation control.
- Cause by inspection: the server context sets only the leaf CRL
  check flag.

### V-02 — blocking — readable OntologyExtension reveals an unreadable one

- Spec: PK-PROD-011; PK-ACC-023; `filtering.surfaces` "errors and
  diagnostics" ("no diagnostic names or describes a forbidden item");
  review F-04 differential oracle.
- Reproduction: `$P/C/c06_residuals.py`, section "(1)".
  - Principal alice (oidc) may `get` OntologyExtension `ext-a`, which
    adds kind `Runbook`.
  - Unreadable `ext-b` adds the same kind. A second variant reuses
    only ext-a's concept name.
- Observed: `get OntologyExtension ext-a` returns outcome `invalid`
  with `ontology.extension-duplicate-name` ("The name runbook is
  added by more than one extension.") and three
  `ontology.extension-type-name-taken` errors.
  - Alice also loses the kind (`content-kinds.unknown-kind`), so her
    readable `Runbook` items stop being served.
  - Without ext-b, ext-a is valid and the kind works.
  - In the concept variant the message names `extaconcept`.
- Expected: alice's results are identical whether or not the
  unreadable ext-b exists.
- Disclosure: the existence of an unreadable item, and that it
  declares a given name.
- Not a recorded residual: the threat-model page lists it under
  "Residual risks", but the owner accepted only N-17 and N-34.

### V-03 — blocking — Container cycle reveals an unreadable parent

- Spec: as V-02.
- Reproduction: `$P/C/c08_containers.py`.
  - Principal `cr` may `get` the Containers `cyc1`, `sub`, and
    `company` only. `cyc1` has parent `cyc2`, which `cr` cannot read.
- Observed: with `cyc2.spec.parent = Container/cyc1`, `cyc1` is
  `invalid` with `ontology.container-cycle`. With
  `cyc2.spec.parent = Container/company`, `cyc1` is `valid`. Both
  references are shown `resolved: false`.
- Expected: no difference.
- Disclosure: a field (`spec.parent`) of an unreadable item. N-17
  covers only "target forbidden versus target missing" of a
  reference; the same experiment with `sub` (parent exists versus
  missing) is within N-17 and was not counted.
- Practical impact is low, but under the cycle's rule this is a
  disclosure beyond the residuals.

### V-04 — minor — `revision.uncommitted` signals a change to unreadable content

- Spec: PK-PROD-011; N-34 covers `generation`, cursor staleness, and
  health only.
- Reproduction: `$P/C/c06_residuals.py`, section "(2)": an
  uncommitted edit of the unreadable `fin-std.json`.
- Observed: every result alice receives shows
  `revision.uncommitted: true`, and the briefing says "(uncommitted)".
  The readable item's own `status.uncommitted` stays false.
- What it reveals: a change signal only, no name, count, or content.
  It is of the same class as N-34, but not covered by it.
- By inspection: `validate` computes the flag over readable items
  only, so it can differ from the other tools in one request.

### V-05 — minor — decision records for decisions not made

- Spec: PK-ACC-026, PK-ACC-053 ("one record per item and verb that a
  request decides"); N-16 (a `get` whose kind is unknown or whose
  name fails its pattern decides nothing); N-38 (verb-none operations
  write no record).
- Reproduction: `$P/C/c10_audit.py`, `$P/C/c13_cursor.py`.
- Observed: `validate`, a `get` with an invalid name, and a `get` of
  an unknown kind each write `access.decision` records (verb `get`)
  for every OntologyExtension. These come from the kind-table lookup.
  Every tool call adds them. All records are schema-valid.
- Expected: no record for those calls.

### V-06 — minor — raw library warning on the log sink

- Spec: `cli@v1` PK-OUT-008 (each log record one JSON line);
  PK-SEC-022; review F-23 (no library text in logs).
- Reproduction: `$P/B/b2_x509b.py`. The client certificate comes from
  the trusted CA with an empty CN, a 300-character CN, or an empty O.
- Observed: the request is correctly rejected (401, reason
  `invalid-token`), but standard error receives
  `<abs path>/src/processkit/adapters/x509_leaf.py:46: UserWarning:
  Attribute's length must be >= 1 and <= 64, but it was 0` plus the
  source line. It appears once per distinct message per process.
- Expected: JSON records only, without library text or file paths.

### V-07 — minor — intermediate CA without a list is not caught at start

- Spec: review F-09 ("a CA without a list fails start-up"); N-04.
- Reproduction: `$P/B/b5_intrev.py`, case `root-crl-only`.
- Observed: the server starts. Every leaf of the intermediate fails
  the handshake as `untrusted`.
- Expected: either a start-up refusal, or an operator note that a
  list is needed for every issuing CA, intermediates included (the
  reference page names only the CAs of the bundles).

### V-08 — minor — spec inconsistency: proxy rejection falls through

- Spec: `interfaces.yaml` `authenticators.kinds[trusted-proxy].user`
  against PK-ACC-035; review F-28.
- Reproduction: `$P/A/a4_proxy.py`, run "B": chain `["trusted-proxy",
  "x509", "oidc"]`, and the proxy certificate also chains to
  `auth.x509.ca-bundle`.
- Observed: the user header is absent, empty, repeated, 300
  characters long, or not UTF-8 on a proxy connection. The request is
  then served as x509 principal `proxy-p` with the proxy
  certificate's own grants.
- The start-up warning `access.proxy-bundle-shared` is logged only
  when `x509` precedes `trusted-proxy`, not for this order.
- Expected: an owner decision. In any case, the warning (or a
  refusal) for every order in which a proxy certificate is also
  accepted by `x509`.

### V-09 — minor — reserved anonymous identifiers can be asserted remotely

- Spec: PK-ACC-012, PK-ACC-037, `principal.binding_match`
  (authenticator not part of the match).
- Reproduction: `$P/A/a4_proxy.py` (rows "oidc sub system:anonymous",
  "oidc group system:unauthenticated", "proxy user system:anonymous")
  and `$P/B/b2_x509b.py` (`CN=system:anonymous`,
  `O=system:unauthenticated`).
- Observed: these principals receive the grants of Bindings written
  for the anonymous principal, also with `auth.anonymous = false`.
- This conforms to the frozen text. It is reported as a specification
  gap for the owner: reserve `system:*` identifiers, or match
  anonymous Bindings on the authenticator.

### V-10 — minor — the conformance matrix names test files that do not exist

- Spec: §10 ("the conformance matrix is accepted"); baseline section
  7 item 1.
- Reproduction:
  `grep -o 'tests/[a-z_/]*\.py' dev-notes/cycles/PK1-P5/traceability.md
  | sort -u | while read f; do [ -f "$f" ] || echo "$f"; done`
- Observed: 27 of the named files are missing, among them every
  `tests/component/…` and `tests/conformance/…` path,
  `tests/unit/server/test_pipeline.py`, and
  `tests/unit/operations/test_auth.py`. The tests exist under other
  names (implementation log A5-18).
- Expected: the Verification column names the files that hold the
  evidence.

### Observations (no finding)

- A CA bundle that also contains a private-key block is accepted at
  start (`$P/D/startup.py`). A bundle is not a credential file under
  PK-SEC-029, so no requirement is broken.
- User identifiers may contain zero-width, bidirectional, and
  confusable characters (N-28 rejects only Cc, Cs, and Cn). Matching
  is exact, so authorization is unaffected; records escape them.
- Uncommitted edits of Roles and Bindings take effect at once,
  because the working copy is served (PK-ACC-031). The reference page
  should say so.
- The dev note's "What remains" still says to run the acceptance
  suite, although `integration-loop-1.md` records that run.

## Attacked and found clean

Authentication (OIDC, JWT, JWKS):

- `alg` none/None/NONE → `rejected-algorithm`.
- HS256 keyed with the RSA PEM or the JWK bytes → `rejected-algorithm`.
- ES256 with an RSA kid, RS256 with an EC kid → `rejected-algorithm`.
- Missing, unknown, and non-string `kid`.
- `jku`, `x5u`, `jwk`, and `x5c` are ignored; `crit` is rejected.
- Tampered signature; a second issuer's key under the same kid.
- `exp`/`nbf` exactly around the 60-second skew; missing, string,
  bool, null, and huge `exp`.
- Audience as a string or an array (wrong, containing, mixed, with a
  trailing slash); wrong and non-string `iss`.
- Array, string, and nested-JWT payloads.
- Groups as a string, a list, or a wrong type; empty and 257-character
  values; sub of 257 characters and with control characters.
- Two Authorization headers; case of the scheme; extra spaces; a
  70 KiB token (431); `access_token` in the query, also
  percent-encoded (400).
- The 401 body is byte-identical across about 90 rejection causes.
  `WWW-Authenticate` is correct, with `error="invalid_token"` exactly
  when a token was presented.
- JWKS: RSA-1024, `oct`, duplicate kids, `use=enc`, alg mismatch,
  private members, `key_ops=sign`, and P-384 for ES256 are never used;
  the key set is bounded to 64.
- Key refresh: at most once per 60 seconds; a flood of unknown kids
  causes no fetch; rotation works; a failed refresh keeps the old
  keys and is logged.
- Discovery: redirects, issuer mismatch, http, `file:`, and userinfo
  `jwks_uri`, more than 1 MiB, an empty set, deep JSON, and a 15 s
  stall (timed out at 10.2 s) all refuse the start with exit 3.

Authentication (proxy, chain, anonymous, local):

- Trusted proxy: spoofed identity headers (any case, repeated, from
  no-certificate, x509, OIDC, and wrong-CN proxy connections) never
  become identity, under four chain orders. Group values are not
  split at commas.
- Anonymous: off by default. When on, the principal is exactly
  `system:anonymous` with `[system:unauthenticated]`. An invalid
  token is never anonymous.
- Local: no remote path yields authenticator `local` or the
  allow-all policy. Only `RuleAccess` is wired, and it raises on
  `local`. There is no `can-i` or impersonation over HTTP.

TLS and x509:

- Rejected in the handshake with the right reason record: untrusted,
  expired, not yet valid, serverAuth-only EKU, no EKU, revoked leaf,
  expired CRL.
- DR-01: a revocation file holding a CA (plain, `TRUSTED
  CERTIFICATE`, or under a CRL label), a private key, or junk refuses
  the start.
- A CA without a list refuses the start; so does a bundle with a CRL
  block.
- Multiple, absent, or multi-valued CNs → 401 `missing-user`.
- Several O values are deduplicated and sorted.
- A certificate that expires on a kept-alive connection gets a close
  without a response and an `expired` record (F-02).
- TLS 1.2 is refused (D5-01); no session resumption. Missing SNI is
  accepted; with ALPN h2 only, no protocol is selected.
- Plain HTTP on the TLS port gets a reset; a slow ClientHello is
  closed at the deadline.

HTTP transport:

- Smuggling and framing all give 400 with an empty body, close, and
  a record: CL plus TE in both orders, duplicate, conflicting, list,
  signed, hex, and 40-digit CL, TE codings, obs-fold, bare LF and CR,
  NUL, chunk-size overflow, bad chunk lines, missing or double Host,
  HTTP/0.9 and 2.0 lines.
- Routing gives 404: absolute-form, `*`, `//mcp`, `/mcp/`, `/MCP`,
  `/%6Dcp`, `/mcp%2f`, `/mcp;x`, `/./mcp`.
- Methods: 405 with the right `Allow`; OPTIONS is always 405.
- Pipelining is answered once, then closed; `Expect: 100-continue`
  works; HTTP/1.0 works.
- Origin: listed values accepted; others, `null`, several, and with a
  path → 403. `Mcp-Session-Id` in any case → 404.
- Size: 431 at the header limit; 413 for a declared and for a chunked
  oversized body.
- Bodies: a JSON array → 400 (-32600); invalid JSON or UTF-8, BOM,
  NaN, and huge numbers → 400 (-32700); depth 2000 → 400.
- Media type and version: a wrong content type → 415; an unsupported
  or repeated protocol version → 400; notifications → 202.
- Timeouts: header timeout and trickle with an absolute deadline;
  the idle close; D5-05; a slow body reaches -32001 with HTTP 200
  (E-02).
- Counting: requests rejected with 401, 415, 413, or 400 are not
  counted (F-14).
- Limits:
  - principal rate → 429 with an exact `Retry-After`;
  - server rate → 429 `access.server-limit`;
  - principal concurrency → 429 with `Retry-After: 1`;
  - server concurrency → 503 with -32000;
  - no slot leak after timeouts, mid-body resets, and bursts.
- A connection flood beyond `transport.max-connections` gets 503 with
  `Retry-After: 1`. Overflow beyond 16 is closed at once, and the
  server recovers.
- SIGTERM with requests in flight exits 0 within the timeout (N-30).
- `notifications/cancelled` across principals has no effect (F-03).
- Every response carries the three security headers and never
  `Server`, CORS headers, or `Mcp-Session-Id`.
- At debug level no response or log line carries a token, query
  value, certificate, stack trace, or library text (apart from V-06).

Authorization and non-disclosure:

- Differential oracle: two worlds that differ only in unreadable
  items, 311 requests per principal, for a partial principal and for
  a principal without a Binding. The only difference is the health
  state (N-34). The requests covered:
  - initialize/briefing and tools/list;
  - resources and prompts (list, read, get);
  - list across 12 kinds, 7 namespaces (unreadable and nonexistent,
    N-32), selectors, and cursor walks;
  - get, explain, and get_context in every level, section, and
    variant;
  - the ontology tool;
  - validate drafts with references, duplicates, namespaces, scopes,
    and extension kinds.
- The reduced-repository oracle shows only N-17 differences.
- Rule edge cases:
  - `get` without `list` and the reverse;
  - `names`, selectors, and an invalid selector (only its own rule is
    lost);
  - user, group, and string-group Bindings;
  - case and Cyrillic confusables do not match;
  - unknown Role or Container, an Actor subject, `from >= until`, a
    malformed date, and expired or future windows grant nothing;
  - cycles and orphans inherit nothing; child Containers inherit.
- Duplicate identity: an unreadable shadow file with a readable
  item's identity changes nothing.
- Cursors of another principal and forged cursors → `cursor-invalid`.
- Timing: the median difference between forbidden and missing is at
  most 0.003 ms (bound 2 ms).
- A warm cache interleaved over three principals gives the cold
  results.
- A Binding removed by a commit, and validity windows that end or
  start, take effect without a restart.
- Inheritance: no import grants nothing; malformed import names,
  downstream Bindings to upstream Roles, and conflicted Roles grant
  nothing.

Audit:

- Records are written at `--log-level error`.
- They are complete under load (160 concurrent requests, 10 records
  each).
- All are schema-valid and carry no item content or credential.
- The health resource writes no record.

Commands and configuration:

- Start-up refusals with code and exit code; nothing listens in any
  case:
  - missing TLS (exit 1);
  - no authenticator (1);
  - `local` or a duplicate listed (1);
  - a relative path (1);
  - a missing audience (1);
  - key modes 0644, 0640, and 0602, and a symbolic link to 0644
    (exit 3, path and mode, no content);
  - a missing key (3, `file-unusable`);
  - an encrypted key (no prompt);
  - a mismatched key;
  - a list file with a certificate or a key;
  - a list missing for a bundle CA;
  - the issuer down (3);
  - the port in use (3);
  - port 0 or 99999 (2).
- Project configuration:
  - `auth`, `tls`, `limits`, `transport`, and `mcp` limits →
    `cli.config-forbidden-key` (E-01);
  - `access`, `inheritance.import-access-rules`, and
    `mcp.group-profiles` → `cli.config-unknown-key`.
- `config view` echoes no secret.
- `auth can-i`:
  - without the privilege it gives exit 3 with
    `access.impersonation-denied` and one `access.impersonation`
    record;
  - with the privilege it gives impersonation and decision records
    of the N-33 shape, written also at `--log-level error`;
  - unknown verb, kind, and namespace are handled per N-23;
  - it writes nothing to the repository.
- `auth whoami` returns the local principal and writes no record.
- Without the `server` extra, every other command loads no server
  module and no extra package. `mcp serve --http` refuses with
  `cli.server-extra-missing`, exit 3.
- Architecture tests: the extra packages are imported only by their
  adapters, the server cannot wire `access_local`, and the server
  writes no file.

Not re-verified, no network: the OSV advisory claims of
`docs/dependencies.md`. The floors in `pyproject.toml` match the
page.

## Return to implementation track

Stated in contract terms:

1. **Revocation of issuing CAs (V-01, blocking; V-07).** When
   `auth.x509.revocation-list` is set, a client certificate whose
   chain contains any certificate listed in a revocation list fails
   the TLS handshake, with reason `revoked`. This includes an
   intermediate CA sent by the client. Each issuing CA needs a
   current list, intermediates included. Either the start-up check
   refuses a configuration where that is not certain, or the
   reference page states it. A permanent negative test is required
   (PK-SEC-012).
2. **Validation outcome on the shared server (V-02, V-03,
   blocking).** For a non-local principal, the validation outcome and
   diagnostics of a readable item must not depend on items the
   principal cannot read, except as recorded in N-17 and N-34. This
   covers duplicate names between OntologyExtensions, and Container
   cycles through an unreadable Container. The same holds for the
   kinds the principal may use. The alternative is that the owner
   records each case as an accepted residual and the threat model
   says so.
3. **Revision flag (V-04).** On the shared server, either compute
   `revision.uncommitted` over the items the principal may read,
   consistently across every tool, or have the owner record it as a
   residual next to N-34.
4. **Decision records (V-05).** Write no `access.decision` record:
   - for an operation declared with verb `none` (N-38);
   - for a `get` that decides nothing (N-16);
   - for a lookup that only builds the kind table.
5. **Log hygiene (V-06).** The operational log carries JSON records
   only. No library warning text and no source path may reach it,
   including when certificate attributes violate library length
   rules.
6. **Chain hazard warning (V-08).** Warn at start, or refuse, for
   every chain order in which a configured proxy's certificate can
   also be accepted by `x509`. The fall-through semantics are for the
   owner (`access-control@v2`).
7. **Evidence (V-10).** The Verification column of the conformance
   matrix names the test files that exist and hold the evidence.

For the owner (no implementation action until decided): V-08 (does a
trusted-proxy rejection end the chain?) and V-09 (reserve `system:*`
identifiers).

## Correction note (PK1-P8)

Added on 2026-11-12 under finding V1-11 of the PK1-P8 verification
round 1. The verifier's text above is unchanged. Finding V-02 says
"the owner accepted only N-17 and N-34". The product owner has not
accepted either residual: both are the open decision OD-40 of
`dev-notes/cycles/PK1-P8/baseline.md`, section 5. Until the owner
answers, N-17 and N-34 are residuals that the integration owner
recorded for the owner, not accepted risk.
