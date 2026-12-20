# PK1-P5 — Run the shared server with access control (development note)

Status (refreshed on 2026-11-12 under PK1-P8, FU-19): implemented and
merged into `feat/pk1-p8-beta`. Two independent verification rounds
ran and both ended "not passed"; every finding was corrected; the
corrections of round 2 were not verified again. **Closure state:
corrected, not independently re-verified** (plan amendments,
"Verification, corrections, and closure state"). A third round needs
the product owner's authorization (OD-76 of the PK1-P8 baseline). Not
merged to `main`; the roadmap status stays `planned` until the product
owner approves the merge (A8-12). The owner decisions of plan review
F-01 are still open; the provisional defaults of
`dev-notes/cycles/PK1-P5/plan-amendments.md` are implemented. The
earlier header said that the phase awaited the acceptance run and the
independent review.
Details per work package, the landing check, deviations, and contract
defects: `dev-notes/cycles/PK1-P5/implementation-log.md`.

## 2026-11-12 State of the phase

### What exists

- `processkit mcp serve --http --listen ADDRESS [--profile NAME]...`:
  one working copy, read-only, TLS 1.3 only, every request
  authenticated. Start-up runs the seven ordered checks and listens
  only when all pass; SIGTERM or SIGINT ends it with exit code 0.
- Authenticators from the operator file: `oidc` (PyJWT and
  `cryptography`; eight algorithms; keys by OpenID Connect discovery),
  `x509` (OpenSSL verification in the handshake, revocation list on
  every leaf), `trusted-proxy` (identity headers only from a
  configured proxy; removed everywhere else), and the anonymous
  principal when `auth.anonymous = true`.
- Authorization in the new core package `processkit.core.access`:
  Roles and `grants-role` Bindings scoped to Containers give the
  access set of a request and its digest; deny by default; rules of
  upstreams count only when the operator imports an entry below a
  declared upstream; restricted inherited items need both rule sets.
- Every read surface is filtered by the access set (list, get,
  explain, context, briefing, resources, prompts, references,
  diagnostics, kind names, namespaces, drafts, cursors, health).
- Decision records (`access.decision`) for every item and verb a
  request decides, written whatever the log level is, before the
  response; a record that cannot be written fails the request.
- HTTP: `/mcp` (POST, stateless Streamable HTTP), `GET /healthz`, the
  RFC 9728 metadata path; rejection bodies and statuses of
  `security@v1` and `access-control@v1`; per-principal, per-server,
  transport, and MCP request limits.
- `processkit auth whoami` and `processkit auth can-i`.
- Dependencies: the optional extra `processkit[server]`
  (`cryptography>=50.0.0`, `h11>=0.16.0`, `pyjwt>=2.15.0`); the base
  installation is unchanged. Advisory review: OSV database,
  2026-11-12, no advisory at the bounds or at the locked versions;
  the bound `pyjwt>=2.10.1` of the plan review has sixteen advisories
  and was raised (`docs/dependencies.md`).

### How to check it

```sh
uv sync
uv run pytest -q                                   # 1048 passed, 1 skipped
uv run python tools/generate.py --check
uv run ruff check src tools tests/unit tests/fakes
uv run python tools/perf/server_smoke.py           # not a gate
```

A session by hand uses the fixtures of `tests/fakes/identity.py` and
`tests/fakes/server.py` (test CA, in-process issuer, operator file);
`tests/unit/server/test_serve_process.py` is the scripted form.

### Negative matrix (PK-TEST-006) and where each cell is tested

| Cell | Test |
|---|---|
| `oidc`: no token, expired, not yet valid, wrong audience, wrong issuer, bad signature, HS256, no user claim, wrong groups type; unknown `kid`, key type mismatch, `crit`, `exp` as string, `true`, absent, `jku`, not a JWT, two `Authorization` headers | `test_serve_process.py::test_journey_2_oidc_rejects_invalid_tokens` (real process) |
| `oidc`: `none`, HS256 with the public key as secret, `x5u`, `jwk`, `x5c`, foreign key with a known `kid`, short and symmetric keys | `tests/unit/adapters/test_jwt_verifier.py` |
| `x509`: untrusted, expired, not yet valid, no client usage (two forms), revoked, two CN | `test_serve_process.py::test_journey_3_x509_rejects_certificates` |
| `x509`: resumption, TLS 1.2 and 1.1, issuer without a list, stale list, intermediate | `tests/unit/server/test_tls.py` |
| `x509`: certificate that expires on a kept-alive connection | `test_request_pipeline.py::test_an_expired_connection_certificate_closes_without_a_response` |
| `trusted-proxy`: headers without certificate, with a non-proxy certificate, with a valid token, proxy without user header; mixed case, repeated, empty; revoked proxy certificate with only `trusted-proxy` listed; proxy certificate with `x509` first | `test_serve_modes.py::test_journey_4_spoofed_proxy_headers`, `::test_a_proxy_certificate_before_trusted_proxy_in_the_chain`, `tests/unit/server/auth/test_chain.py` |
| anonymous: off, on with only the granted item, on with an invalid token | `test_serve_modes.py::test_journey_5_anonymous_and_journey_16_records` |
| `local` not accepted in `auth.authenticators` | `test_access_keys.py`, `test_serve_modes.py::test_journey_10_start_up_conditions` |
| list, counts, pages, cursors; get, resources, prompts; context; briefing; references; errors; namespaces; kinds and `ontology`; drafts; excluded-item reports; health | `tests/unit/serving/test_enforcement.py` (differential oracle, reduced-repository oracle, warm-cache isolation), `test_serve_process.py` |
| isolation: concurrent principals, cancellation with another caller's id, JSON array | `test_serve_process.py::test_concurrent_principals_never_share_results`, `::test_stateless_protocol_over_http` |
| timing | `test_serve_conformance.py::test_forbidden_and_missing_get_take_the_same_time` |
| undeclared lock entry as rule source | `tests/unit/access/test_sources.py::test_an_undeclared_lock_entry_never_contributes_an_access_rule` |

### Runtime proofs

- No plain-HTTP listener, no response without the three security
  headers: `test_tls.py`, `test_http11.py`, `test_serve_process.py`.
- No credential value in any output of a debug-level run:
  `test_serve_process.py::test_journey_12_credentials_stay_private`.
- Outbound connections only to the issuer's discovery and key URLs,
  without a caller token: `test_oidc_http.py`, `test_serve_process.py`.
- No file written by the server, no identity stored:
  `test_serve_conformance.py::test_the_server_stores_nothing`.
- No server module and no package of the extra is loaded by any other
  command: `tests/unit/test_architecture.py`, and a clean environment
  without the extra (implementation log, wave 4).

### Deviations the owner should know

1. TLS 1.3 only (baseline N-27 said 1.2 and 1.3): TLS 1.2 session-ID
   resumption skips certificate verification and cannot be switched
   off through the public `ssl` API (review F-02).
2. Lower bounds of two dependencies raised above the review's values
   after the advisory check.
3. On Python 3.12, `x509` and `trusted-proxy` with different bundles
   are refused at start (provisional default R-03).
4. Imported access rules need the first segment of the entry name to
   be an upstream the served repository declares (after the PK1-P4
   merge).
5. `ontology.invalid-selector` of a Role rule is a validation error of
   the item; a `grants-role` subject given as a typed reference
   reports `ontology.relation-endpoint` only.
6. Two P2 and P3 tests changed with the behavior: the configuration
   journey no longer accepts an audience with user information; the
   later-phase stub list is `migrate` only.

### Open for the owner

- The decisions of review F-01 (dependencies as an extra, interim
  readings E-01 to E-03, R-03, hand-off rows, residual disclosure
  N-17 and N-34), and the deviations above.
- The landing check differs in A5-01 to A5-05 and A5-07; review F-11
  asks for a delta review of plan sections 4.2, 4.9, and 5.
- PK1-P4 area: reads still serve the items of a direct lock entry
  that the served repository does not declare (under
  `inheritance.lock-outdated`).
- Performance: 50 concurrent principals reach about 110 requests per
  second on this host with about 0.4 s median latency; one decision
  record per item and verb dominates (384 records per request on the
  corpus). A reduction needs a specification change.

### Delta plan review

The delta review of plan sections 4.2, 4.9, and 5
(`dev-notes/cycles/PK1-P5/plan-review-delta.md`) approved the adapted
design with one major and ten minor findings (DR-01 to DR-11). All
are fixed with a negative test each; DR-05 is a recorded reading
(baseline N-38). The major one: trust anchors for client certificates
come from the two CA bundles only; a revocation-list file with
anything but lists refuses the start, and the TLS context's trusted
certificates are counted against the bundles. Details and the loader
audit: implementation log, section "Delta plan review".

### Security verification round 1

Ten findings (V-01 to V-10), three of them blocking. Eight are fixed
with permanent negative tests; V-08 and V-09 are open owner
decisions and unchanged. Revocation is checked for every
certificate of a client's chain, and a CA without a current list
refuses the chain with a logged cause. A non-local principal is
served from a view: the items its access set may read, validated
among themselves, so no finding, kind, count, or revision flag
depends on an item it may not read (residuals N-17 and N-34 stay).
Every cross-item rule of the engine has one differential case in
`tests/unit/serving/test_cross_item_rules.py`. The kind-table lookup
writes no decision record; library warnings reach the log as
structured records only. Open for the owner, with tests that pin
today's contract behaviour: with one CA in both bundles a proxy
certificate without valid identity headers is served as its own
`x509` identity (V-08), and a credential may assert a name with the
prefix `system:` (V-09). Both carry a proposal for
`access-control@v2`. Details, the enumerated rules, and the readings:
implementation log, section "Security verification round 1".

### Security verification round 2

One blocking and one major finding, with three further ones. A
readable item no longer disappears when an unreadable
OntologyExtension adds its kind again: only a defect of an item's
own file removes its access row. Server memory is bounded: a
remembered read error had kept every request alive through its
traceback; the view cache now has a stated bound (64 views, 200 000
items) and shares the loaded files. A revocation-list file with a
delta list or with two lists of one CA refuses the start. A library
warning no longer decides whether a verified certificate is served.
Open for the owner: access depends on Containers, Roles, and
Bindings a principal cannot read (PK-ACC-021). Details and numbers:
implementation log, section "Security verification round 2".

### What remains

Acceptance run and loop (integration owner), independent conformance
and security review (two rounds at most), PK1-P8 measurements and
platform matrix. Next action: run `tests/acceptance` against this
branch and return failures in contract terms.
