# PK1-P5 — traceability matrix

Cycle: roadmap phase PK1-P5 (run the shared server with access control).
Baseline and ambiguities (E-01 to E-03, N-01 to N-30):
[`baseline.md`](baseline.md). Work packages (WP5-01 to WP5-14) and waves:
[`plan.md`](plan.md).

## Counts

| Source | Requirements | In scope | In scope (part) | Deferred | Not applicable |
|---|---|---|---|---|---|
| `access-control@v1` | 45 | 45 | 0 | 0 | 0 |
| `security@v1` | 27 | 9 | 12 | 2 | 4 |
| handed over from PK1-P2, -P3, -P4 | 25 | 24 | 1 | 0 | 0 |
| **Total** | 97 | 78 | 13 | 2 | 4 |

Deferred rows go to PK1-P8 (release signing). "Not applicable" rows
were delivered whole by PK1-P2 to PK1-P4 and have no shared-server
remainder.

Rows per work package: WP5-01 6, WP5-02 5, WP5-03 13, WP5-04 2, WP5-05
9, WP5-06 2, WP5-07 9, WP5-08 6, WP5-09 2, WP5-10 4, WP5-11 5, WP5-12
15, WP5-13 4, WP5-14 9.

## How the IDs were extracted

- Source: `spec/access-control/v1/requirements.md` and
  `spec/security/v1/requirements.md` at commit `5f6f883b` (both frozen;
  `sha256sum -c FREEZE.sha256` passes).
- A requirement is a list item that starts with
  `- **PK-<AREA>-<NNN>:**`. HTML comments (basis markers) were removed
  first. IDs that a file only mentions are not rows.
- `access-control@v1`: every ID (45, including PK-PROD-011), in file
  order. `security@v1`: all 27 IDs, so that the rows already delivered
  are visible as "not applicable" instead of missing.
- Handed-over rows (25): the IDs the task names (PK-MODEL-050;
  PK-MCP-045, -054, -057, -091; PK-INH-030, -031, -059, -060, -061);
  every row of `../PK1-P3/traceability.md` whose classification or
  verification names P5 and that is not a `security@v1` row
  (PK-MCP-002, -040, -041, -044, -051, -071, -077, -080, -081, -088,
  PK-PROD-004, -005, PK-PERF-003); and the two `cli@v1` rows of
  `../PK1-P2/traceability.md` that leave the audit records to P5
  (PK-OUT-003, PK-OUT-008). The `security@v1` remainders of the earlier
  matrices (PK-SEC-001, -005, -015, -017, -019, -020) are in the
  security table and are not repeated.
- Check (script assertions, run when this file was generated): the
  row IDs of the first two tables equal the extracted ID lists in
  order; every handed-over ID exists in its owning `requirements.md`;
  97 rows, 97 distinct IDs, no duplicate;
  a row has a work package exactly when it is in scope or in scope in
  part. The check of the written file is repeated by the command in
  `plan.md` section 6 ("Traceability check").

## Reading the columns

- Component: the module or package of `plan.md` section 4.1 that owns
  the behavior.
- Classification: "in scope"; "in scope (part)" with the part and the
  phase of the rest; "deferred to <phase>" with rationale and
  authority; "not applicable" with rationale. "P5 remainder" marks a
  row whose other half an earlier cycle delivered.
- Work package: the one owning package. Other packages may add tests.
- Verification: journeys are run by the acceptance track only
  (`acc/` = access-control, `sec/` = security, `mcp/`, `inh/`, `ont/`).
  Unit and component tests belong to the implementation track. "Component
  only" repeats the list at the end of `journeys.md`.
- Correction after PK1-P8 verification round 3 (X-04): rows PK-ACC-055,
  PK-SEC-024, and PK-SEC-025 named the files `test_responses.py`,
  `test_routes.py`, and `test_listener.py`, which never existed. They now
  name the files that test those modules and the acceptance files that
  carry the requirement marker; every test file of this matrix exists.

## `access-control@v1`

| ID | Gist | Component | Classification | Work package | Verification |
|---|---|---|---|---|---|
| PK-PROD-011 | the shared server serves each caller only what its grants allow | core.access, core.serving | in scope | WP5-07 | journey acc/J1, acc/J6; unit/component: tests/unit/serving/test_enforcement.py, tests/unit/access/test_evaluate.py, tests/unit/server/test_serve_process.py, tests/unit/serving/test_cross_item_rules.py, tests/unit/serving/test_delta_review.py, tests/unit/test_architecture.py |
| PK-ACC-001 | stdio never presents access rules as a confidentiality control; the local principal sees every item | conformance, docs | in scope | WP5-14 | journey acc/J13; unit/component: tests/unit/access/test_records.py, tests/unit/server/test_serve_conformance.py; inspection of help and reference pages |
| PK-ACC-010 | no stored users, passwords, or group memberships; no issued, signed, or rotated credentials | conformance | in scope | WP5-14 | journey acc/J12; unit/component: tests/unit/server/test_serve_conformance.py, tests/unit/server/test_serve_process.py, tests/unit/test_architecture.py (tree and cache digest before and after a session) |
| PK-ACC-011 | authenticator configuration only from operator configuration; content cannot enable an authenticator, trust an issuer or CA, or define a principal | core.config, catalogs | in scope | WP5-01 | journey acc/J10 step 8; unit/component: tests/unit/config/test_access_keys.py |
| PK-ACC-012 | ordered chain; first accepting authenticator defines the principal; none accepts: reject; anonymous off unless configured | server.auth.chain | in scope | WP5-02 | journey acc/J1 to J5; unit/component: tests/unit/server/auth/test_chain.py |
| PK-ACC-013 | `oidc` validates issuer, audience, signature, expiry, not-before; acts as an OAuth protected resource | server.auth.oidc, adapters.jwt_pyjwt | in scope | WP5-09 | journey acc/J1, acc/J2; unit/component: tests/unit/server/auth/test_oidc_claims.py, tests/unit/adapters/test_jwt_verifier.py, tests/unit/server/http/test_http_rules.py, tests/unit/server/test_serve_process.py |
| PK-ACC-014 | `x509` verifies chain, validity, client-authentication usage; supports a revocation list | server.tls, server.auth.x509 | in scope | WP5-10 | journey acc/J1, acc/J3; unit/component: tests/unit/server/auth/test_chain.py, tests/unit/server/test_request_pipeline.py, tests/unit/server/test_serve_process.py, tests/unit/server/test_startup.py, tests/unit/server/test_tls.py |
| PK-ACC-015 | `trusted-proxy` accepts identity headers only from a configured proxy; strips them from every other connection | server.auth.proxy | in scope | WP5-02 | journey acc/J4; unit/component: tests/unit/server/auth/test_chain.py, tests/unit/server/test_serve_modes.py |
| PK-ACC-016 | no token or certificate passed to another service; bearer material redacted from every output | conformance, server.pipeline | in scope | WP5-14 | journey acc/J2, acc/J12, acc/J16; unit/component: tests/unit/access/test_records.py, tests/unit/adapters/test_oidc_http.py, tests/unit/server/test_request_pipeline.py, tests/unit/server/test_serve_modes.py, tests/unit/server/test_serve_process.py, tests/unit/server/test_tls.py |
| PK-ACC-017 | the principal is an input of every application operation; adapters make no access decision | core.serving.session, architecture test | in scope | WP5-07 | component only (journeys.md); unit/component: tests/unit/test_architecture.py, tests/unit/serving/test_enforcement.py |
| PK-ACC-018 | Actor and TeamMember items are no proof of identity; a subject names an identifier the authenticator asserts | core.access.evaluate | in scope | WP5-03 | journey acc/J7; unit/component: tests/unit/access/test_evaluate.py |
| PK-ACC-034 | shared-server configuration only from the operator keys of `interfaces.yaml`, with their types and defaults | core.config, catalogs | in scope | WP5-01 | journey acc/J1, acc/J10, acc/J11; unit/component: tests/unit/config/test_access_keys.py; baseline E-01, N-01 |
| PK-ACC-035 | accept, reject, abstain per authenticator; anonymous only when every authenticator abstains | server.auth.chain | in scope | WP5-02 | journey acc/J4, acc/J5; unit/component: tests/unit/server/auth/test_chain.py |
| PK-ACC-036 | bearer token from `Authorization`; user and groups claims; keys by discovery; listed algorithms only; 60 s skew; audience is the resource identifier | server.auth.oidc, adapters.oidc_http | in scope | WP5-09 | journey acc/J1, acc/J2; unit/component: tests/unit/server/auth/test_oidc_claims.py, tests/unit/adapters/test_jwt_verifier.py, tests/unit/adapters/test_oidc_http.py, tests/unit/server/test_serve_process.py; baseline E-03 |
| PK-ACC-037 | `local` asserts the login name and no groups; anonymous is `system:anonymous`; groups unique and sorted | core.ports (Principal), server.auth.principal | in scope | WP5-02 | journey acc/J5, acc/J14; unit/component: tests/unit/cli/test_auth_commands.py, tests/unit/server/auth/test_chain.py, tests/unit/server/test_serve_modes.py |
| PK-ACC-038 | client certificate requested, not required; an invalid presented certificate fails the handshake; `x509` uses the only CN and every O | server.tls, server.auth.x509 | in scope | WP5-10 | journey acc/J1, acc/J3; unit/component: tests/unit/server/auth/test_chain.py, tests/unit/server/test_request_pipeline.py, tests/unit/server/test_serve_modes.py, tests/unit/server/test_serve_process.py, tests/unit/server/test_startup.py, tests/unit/server/test_tls.py; baseline N-03 to N-06 |
| PK-ACC-039 | proxy = certificate from the proxy bundle with an allowed CN; user and group headers; headers removed elsewhere before any authenticator runs | server.auth.proxy | in scope | WP5-02 | journey acc/J4; unit/component: tests/unit/server/auth/test_chain.py, tests/unit/server/test_serve_modes.py, tests/unit/server/test_startup.py, tests/unit/server/test_tls.py |
| PK-ACC-020 | deny by default; additive rules; no deny rule | core.access.evaluate | in scope | WP5-03 | journey acc/J5, acc/J7, acc/J8; unit/component: tests/unit/access/test_evaluate.py |
| PK-ACC-021 | allow only by a valid `grants-role` Binding scoped to the item's Container or an ancestor, binding the principal to a Role with a matching rule | core.access.evaluate | in scope | WP5-03 | journey acc/J1, acc/J5, acc/J6, acc/J8, acc/J15; unit/component: tests/unit/access/test_evaluate.py |
| PK-ACC-022 | verbs `get` and `list`; every tool and command declares its verb and kinds | core.access.declarations | in scope | WP5-08 | journey acc/J9; component only (declaration part); unit/component: tests/unit/access/test_operation_declarations.py, tests/unit/cli/test_auth_commands.py, tests/unit/serving/test_delta_review.py |
| PK-ACC-023 | list, get_context, briefing filter before ordering, counting, truncation; a forbidden get equals a missing item | core.serving, core.operations | in scope | WP5-07 | journey acc/J1, acc/J6; unit/component: tests/unit/serving/test_enforcement.py, tests/unit/server/test_serve_conformance.py, tests/unit/server/test_serve_process.py, tests/unit/serving/test_briefing.py, tests/unit/serving/test_cross_item_rules.py, tests/unit/serving/test_delta_review.py, tests/unit/serving/test_listing_pin.py, tests/unit/serving/test_matching.py, tests/unit/test_architecture.py |
| PK-ACC-024 | a reference to a forbidden item is returned unresolved without title, labels, or content | core.serving.status | in scope | WP5-07 | journey acc/J1, acc/J6; unit/component: tests/unit/serving/test_enforcement.py; baseline N-17 |
| PK-ACC-025 | unknown Role, unknown Container scope, non-principal subject, invalid selector: validation error; grants nothing | core.validation, core.access.model | in scope | WP5-04 | journey acc/J7; unit/component: tests/unit/validation/test_access_content.py |
| PK-ACC-026 | every decision in the operational log with principal, authenticator, verb, kind, namespace, name, outcome, granting Binding; never repository content | core.access.records | in scope | WP5-08 | journey acc/J9, acc/J16; unit/component: tests/unit/access/test_records.py |
| PK-ACC-027 | `auth can-i` reports the decision and the granting Binding; impersonation needs a grant and is logged | core.operations.auth, cli | in scope | WP5-13 | journey acc/J9, ont/J7; unit/component: tests/unit/access/test_records.py, tests/unit/cli/test_auth_commands.py, tests/unit/serving/test_delta_review.py |
| PK-ACC-040 | Role shape; rule match by kinds AND verbs AND names AND selector; no wildcard; capabilities change no decision | core.access.model, core.access.evaluate | in scope | WP5-03 | journey acc/J7, acc/J15; unit/component: tests/unit/access/test_evaluate.py |
| PK-ACC-041 | Binding shape; principal subject, Role target, Container scope; `Container/root`; validity from <= t < until; `access.invalid-validity` | core.access.model, core.access.evaluate | in scope | WP5-03 | journey acc/J7, acc/J8; unit/component: tests/unit/access/test_evaluate.py; shape and code already in P2 (tests/unit/validation/) |
| PK-ACC-054 | codes of `validation_errors`; a Role or Binding with another error grants nothing; an invalid selector disables only its rule | core.validation, core.access.model | in scope | WP5-04 | journey acc/J7; unit/component: tests/unit/validation/test_access_content.py, tests/unit/access/test_evaluate.py, tests/unit/serving/test_cross_item_rules.py |
| PK-ACC-043 | one clock reading per request, at authorization, before assembly; used for token and Binding validity; never an assembly or cache-key input | core.access.evaluate, server.pipeline | in scope | WP5-03 | journey acc/J8; unit/component: tests/unit/access/test_accessset.py, tests/unit/access/test_evaluate.py, tests/unit/server/test_request_pipeline.py |
| PK-ACC-044 | the access set is computed once per request and used for the whole request; digest per `access_set` | core.access.accessset | in scope | WP5-03 | journey acc/J8; component only (digest); unit/component: tests/unit/access/test_accessset.py (hand-computed RFC 8785 vectors) |
| PK-ACC-045 | each operation requires the verb of `operation_declarations` | core.access.declarations, core.serving | in scope | WP5-08 | journey acc/J1, acc/J15; component only (declaration part); unit/component: tests/unit/access/test_evaluate.py, tests/unit/access/test_operation_declarations.py, tests/unit/server/test_serve_process.py, tests/unit/serving/test_delta_review.py |
| PK-ACC-046 | the local principal gets `get` and `list` on every item without evaluation and without records | adapters.access_local, core.access | in scope | WP5-03 | journey acc/J13; unit/component: tests/unit/access/test_evaluate.py |
| PK-ACC-049 | get resolves against the access set; forbidden and missing take one path; medians within the timing bound | core.operations.get_item, conformance | in scope | WP5-07 | journey acc/J6; unit/component: tests/unit/serving/test_enforcement.py, tests/unit/server/test_serve_conformance.py |
| PK-ACC-053 | one `access.decision` record per item and verb decided; first Binding by code point; written at every log level | core.access.records | in scope | WP5-08 | journey acc/J9, acc/J16; unit/component: tests/unit/access/test_records.py; baseline N-16, N-24 |
| PK-ACC-042 | impersonation is a separate privilege from `access.impersonators`; `access.impersonation-denied`; every attempt logged | core.operations.auth | in scope | WP5-13 | journey acc/J9; unit/component: tests/unit/access/test_records.py, tests/unit/cli/test_auth_commands.py |
| PK-ACC-047 | `can-i` evaluates the working copy offline; `--as` required; `-n`; TYPE as PK-CLI-049; result schema; exit 0 for both decisions | core.operations.auth, cli | in scope | WP5-13 | journey acc/J9; unit/component: tests/unit/access/test_evaluate.py, tests/unit/cli/test_auth_commands.py, tests/unit/serving/test_delta_review.py; baseline N-23 |
| PK-ACC-048 | `auth whoami` reports the principal of the invocation and writes nothing | core.operations.auth, cli | in scope | WP5-13 | journey acc/J14; unit/component: tests/unit/cli/test_auth_commands.py |
| PK-ACC-030 | `mcp serve --http` refuses to start without TLS or without an authenticator other than `local` | server.startup | in scope | WP5-12 | journey acc/J10; unit/component: tests/unit/server/test_startup.py, tests/unit/server/test_serve_modes.py, tests/unit/server/test_tls.py |
| PK-ACC-031 | the shared server serves exactly one working copy and reports its revision | server.serve | in scope | WP5-12 | journey acc/J1, acc/J10; unit/component: tests/unit/server/test_serve_process.py |
| PK-ACC-032 | TLS keys and certificates come from the operator; no CA is created and no certificate requested | server.startup, conformance | in scope | WP5-12 | journey acc/J10; unit/component: tests/unit/server/test_serve_conformance.py, tests/unit/server/test_serve_modes.py, tests/unit/server/test_tls.py, tests/unit/test_architecture.py (no file created, no outbound connection) |
| PK-ACC-033 | request limits per principal and per server; the health endpoint reveals no names, counts, or rules | server.limits | in scope | WP5-06 | journey acc/J10, acc/J11; unit/component: tests/unit/server/test_limits.py |
| PK-ACC-050 | ordered start-up checks; first failure reported with its code and exit category; nothing listens | server.startup | in scope | WP5-12 | journey acc/J10; unit/component: tests/unit/server/test_startup.py; baseline N-26 |
| PK-ACC-051 | three limits after authentication; principal = authenticator and user; 429 with `Retry-After`; a rejected request is not counted | server.limits | in scope | WP5-06 | journey acc/J11; unit/component: tests/unit/server/test_limits.py; baseline E-02, N-14 |
| PK-ACC-052 | `GET /healthz` without authentication; body of `health.schema.json`; 200 or 503 | server.http (routes, responses) | in scope | WP5-05 | journey acc/J1, acc/J10, mcp/J10; unit/component: tests/unit/server/http/test_http_rules.py, tests/unit/server/test_request_pipeline.py, tests/unit/server/test_serve_conformance.py, tests/unit/server/test_serve_process.py, tests/unit/serving/test_delta_review.py |
| PK-ACC-055 | `/mcp`; RFC 9728 metadata while `oidc` is listed; 401 `access.unauthenticated` with one body for every reason; 404 `access.unknown-path` | server.http (routes, responses) | in scope | WP5-05 | journey acc/J2, acc/J10; unit/component: tests/unit/server/http/test_http_rules.py (routes and responses), tests/unit/server/test_request_pipeline.py, tests/unit/server/test_serve_process.py; acceptance: tests/acceptance/access/test_acc_oidc.py, tests/acceptance/access/test_acc_startup.py, tests/acceptance/access/test_acc_transport.py |

## `security@v1`

| ID | Gist | Component | Classification | Work package | Verification |
|---|---|---|---|---|---|
| PK-SEC-001 | content is untrusted data and gains no authority over tools, configuration, access rules of other repositories | conformance | in scope (part): P5 remainder: repository and upstream content cannot enable an authenticator, change limits, or make upstream rules grant access; the rest was delivered in P2 to P4 | WP5-14 | journey sec/J4 (P3), inh/J8; unit/component: tests/unit/access/test_sources.py, tests/unit/mcp/test_endpoint.py, tests/unit/server/test_serve_conformance.py, tests/unit/serving/test_briefing.py |
| PK-SEC-002 | served content is labelled with kind and provenance | — | not applicable: delivered in P2 to P4; the HTTP transport calls the same endpoint, and the equivalence test of WP5-14 keeps the results equal | — | — |
| PK-SEC-003 | no execution of content, scripts, templates; no URL in content is followed | — | not applicable: delivered in P2 to P4; this cycle adds no code path that interprets content (the issuer URL is operator configuration) | — | — |
| PK-SEC-004 | size limits on inputs; malformed input fails with a bounded diagnostic | server.http11, server.pipeline | in scope (part): P5 remainder: the HTTP body is bounded before parsing and malformed JSON over HTTP gets the P3 error; file and stdio inputs were delivered in P2 and P3 | WP5-11 | journey mcp/J11; unit/component: tests/unit/adapters/test_jwt_verifier.py, tests/unit/mcp/test_endpoint.py, tests/unit/server/test_http11.py |
| PK-SEC-017 | limits configurable only through operator configuration | core.config, catalogs | in scope (part): P5 remainder: `transport.*` and the three access `limits.*` keys are read from operator configuration only; `mcp serve --http` has no limit option | WP5-01 | journey sec/J9, acc/J11; unit/component: tests/unit/config/test_access_keys.py |
| PK-SEC-019 | limits only from operator configuration; a project limit key fails with `cli.config-forbidden-key` | core.config, catalogs | in scope (part): P5 remainder: the same rule for `transport.*` and the access limits (already in the P2 catalog); baseline E-01 | WP5-01 | journey acc/J11, mcp/J11 step 3; unit/component: tests/unit/config/test_access_keys.py |
| PK-SEC-020 | each limit has a default and a ceiling; out of range fails, never clamped; no value disables a limit | server.http11, server.limits | in scope (part): P5 remainder: the server enforces the effective `transport.*` and access limit values; the range check was delivered in P2 | WP5-11 | journey sec/J9 step 5, acc/J11; unit/component: tests/unit/config/test_access_keys.py, tests/unit/server/test_serve_modes.py, tests/unit/serving/test_verification_round_1.py |
| PK-SEC-021 | size check before parsing; reading stops at the limit | server.http11 | in scope (part): P5 remainder: the HTTP body is read at most to `mcp.max-request-bytes` plus one byte | WP5-11 | journey mcp/J11; unit/component: tests/unit/mcp/test_endpoint.py |
| PK-SEC-022 | one bounded diagnostic per failing input; no input content quoted | server.http, server.pipeline | in scope (part): P5 remainder: HTTP rejection bodies and log records carry no request content and no header value other than a rejected Origin | WP5-11 | journey sec/J6, sec/J9; unit/component: tests/unit/server/test_http11.py, tests/unit/server/test_tls.py |
| PK-SEC-005 | no network and no telemetry by default; network only for `fetch` and the shared server | conformance, adapters.oidc_http | in scope (part): P5 remainder: the shared server listens only on `--listen` and connects only to the issuer's discovery and key URLs; every other command stays offline | WP5-14 | journey acc/J12, sec/J8 (P4); unit/component: tests/unit/adapters/test_oidc_http.py, tests/unit/server/test_serve_process.py, tests/unit/test_architecture.py |
| PK-SEC-018 | `lock` never accesses the network | — | not applicable: delivered in PK1-P4; the shared server never runs `lock` | — | — |
| PK-SEC-010 | releases are signed; documented installation verifies them | release | deferred to PK1-P8: release build and signing; authority: roadmap PK1-P8, PK1-P2 and PK1-P3 traceability | — | in PK1-P8 |
| PK-SEC-011 | committed lockfiles; no mutable dependency input; documented purpose and reviewed license per direct runtime dependency | pyproject.toml, docs/dependencies.md | in scope (part): three new runtime dependencies get purpose, license, and review rows and enter `uv.lock`; the build gate is PK1-P8 | WP5-01 | validation command `uv lock --check`; unit/component: tests/unit/generator/ (dependency record equals `[project].dependencies`); inspection at C0 |
| PK-SEC-012 | every security defect gets a permanent negative test; coordinated disclosure | tests | in scope (part): standing rule: a security defect found in this cycle gets a permanent negative test; the gate is PK1-P8 | WP5-14 | unit/component: tests/unit/server/test_tls.py, tests/unit/server/auth/test_chain.py, tests/unit/serving/test_cross_item_rules.py, tests/unit/serving/test_delta_review.py (regressions named in the development note) |
| PK-SEC-030 | Sigstore bundle per artifact; verified installation | release | deferred to PK1-P8: release build and signing; authority: roadmap PK1-P8, PK1-P2 and PK1-P3 traceability | — | in PK1-P8 |
| PK-SEC-031 | `uv.lock` committed; `docs/dependencies.md` has one row per direct runtime dependency | pyproject.toml, docs/dependencies.md | in scope (part): rows for the new dependencies; `uv lock --check` in the gate; the release-build failure is PK1-P8 | WP5-01 | validation command `uv lock --check`; unit/component: tests/unit/generator/ |
| PK-SEC-013 | Origin validation as the MCP specification requires; unaccepted Origin rejected without content | server.http.checks | in scope | WP5-05 | journey sec/J6; unit/component: tests/unit/server/http/test_http_rules.py, tests/unit/server/test_serve_process.py |
| PK-SEC-014 | request isolation; every HTTP request authenticated; a session identifier is never proof of identity | server.http.checks, server.pipeline | in scope | WP5-05 | journey sec/J6; unit/component: tests/unit/access/test_operation_declarations.py, tests/unit/server/http/test_http_rules.py, tests/unit/server/test_serve_process.py, tests/unit/server/test_tls.py |
| PK-SEC-023 | no Origin or a listed Origin accepted; checked before authentication and body; 403 `security.origin-rejected`; `*`, `null`, non-origins fail configuration | server.http.checks, core.config | in scope | WP5-05 | journey sec/J6; unit/component: tests/unit/server/http/test_http_rules.py, tests/unit/server/test_request_pipeline.py, tests/unit/server/test_serve_process.py, tests/unit/config/test_access_keys.py |
| PK-SEC-024 | stateless Streamable HTTP; no `Mcp-Session-Id` issued; a presented one is 404; non-POST on the MCP endpoint is 405 | server.http.checks, routes | in scope | WP5-05 | journey sec/J6; unit/component: tests/unit/server/http/test_http_rules.py (routes and checks), tests/unit/server/test_request_pipeline.py, tests/unit/server/test_serve_process.py; acceptance: tests/acceptance/access/test_acc_transport.py |
| PK-SEC-025 | transport limits: header bytes (431), header timeout and idle timeout (close), connections (503 with `Retry-After: 1`) | server.http11, server.listener | in scope | WP5-11 | journey sec/J9; unit/component: tests/unit/server/test_http11.py (HTTP/1.1 reader and listener), tests/unit/server/test_serve_modes.py, tests/unit/server/test_tls.py; acceptance: tests/acceptance/access/test_acc_transport.py |
| PK-SEC-026 | rejection body of `http-rejection.schema.json`; one warning record per rejection; three response headers on every response; no CORS headers; OPTIONS is 405 | server.http.responses | in scope | WP5-05 | journey sec/J6, sec/J9; unit/component: tests/unit/server/http/test_http_rules.py, tests/unit/server/test_http11.py, tests/unit/server/test_serve_modes.py, tests/unit/server/test_serve_process.py |
| PK-SEC-015 | no credential value as a command-line argument, in child-process arguments, or in an MCP discovery response | conformance | in scope (part): P5 remainder: argument vector of the server process, no child process, discovery responses over HTTP; the rest was delivered in P2 to P4 | WP5-14 | journey sec/J5 steps 2 and 3; unit/component: tests/unit/mcp/test_endpoint.py, tests/unit/server/test_serve_process.py |
| PK-SEC-016 | owner-only permissions on every credential file; refusal names path and reason, not content | server.credfile | in scope | WP5-10 | journey sec/J7, acc/J10 step 4; unit/component: tests/unit/server/test_serve_modes.py, tests/unit/server/test_tls.py |
| PK-SEC-027 | bearer credential only in `Authorization`; `access_token` in the URL is 400; header and query never logged | server.http.checks | in scope | WP5-05 | journey sec/J6; unit/component: tests/unit/server/auth/test_oidc_claims.py, tests/unit/server/http/test_http_rules.py, tests/unit/server/test_request_pipeline.py, tests/unit/server/test_serve_process.py |
| PK-SEC-028 | no credentials for upstream Git sources | — | not applicable: delivered in P2 and P4; the shared server starts no Git fetch | — | — |
| PK-SEC-029 | credential files are those operator keys mark; mode checked after following links; any group or other read or write bit refuses; directory not checked | server.credfile | in scope | WP5-10 | journey sec/J7; unit/component: tests/unit/server/test_serve_modes.py, tests/unit/server/test_startup.py, tests/unit/server/test_tls.py |

## Handed over from PK1-P2, PK1-P3, and PK1-P4

| ID | Gist | Component | Classification | Work package | Verification |
|---|---|---|---|---|---|
| PK-MODEL-050 | visibility only through labels and access control; no separate taint-like mechanism | conformance | in scope: P5 remainder: label and access filtering on the shared server; inspection that no other setting or field hides items (P2 did the CLI inspection) | WP5-14 | journey ont/J7; unit/component: tests/unit/server/test_serve_conformance.py; inspection recorded in the development note |
| PK-OUT-003 | operational logs are structured records, default level `warning` | core.access.records, log sink | in scope: P5 remainder: the audit records of `access-control@v1`, written at every level | WP5-08 | journey acc/J9, acc/J16; unit/component: tests/unit/access/test_records.py |
| PK-OUT-008 | each log record is one JSON line in the shape of `log-record.schema.json` | core.access.records, log sink | in scope: P5 remainder: decision and impersonation records validate against `access-log-record.schema.json`; server records against `log-record.schema.json` | WP5-08 | journey acc/J9, acc/J16; unit/component: tests/unit/access/test_records.py |
| PK-MCP-002 | the shared server is the only network transport of the MCP server | server.serve | in scope: P5 remainder: the shared server exists and is the only listener | WP5-12 | journey acc/J1; unit/component: tests/unit/server/test_serve_process.py |
| PK-MCP-040 | size, concurrency, and time limits on requests; bounded error payloads | server.pipeline | in scope: P5 remainder: the P3 limits behind HTTP with the statuses of `errors` (413, 503, 200) | WP5-12 | journey mcp/J11; unit/component: tests/unit/access/test_operation_declarations.py, tests/unit/server/http/test_http_rules.py, tests/unit/server/test_http11.py, tests/unit/server/test_limits.py, tests/unit/server/test_request_pipeline.py, tests/unit/server/test_serve_modes.py, tests/unit/server/test_serve_process.py |
| PK-MCP-041 | no request context shared between concurrent requests; no leak between callers | server.pipeline, core.serving.session | in scope: P5 remainder: isolation between principals on one server | WP5-12 | journey mcp/J6, mcp/J11, sec/J6 step 6; unit/component: tests/unit/server/test_http11.py, tests/unit/server/test_limits.py, tests/unit/server/test_request_pipeline.py, tests/unit/server/test_serve_modes.py, tests/unit/server/test_serve_process.py, tests/unit/serving/test_cross_item_rules.py, tests/unit/serving/test_delta_review.py, tests/unit/serving/test_enforcement.py, tests/unit/serving/test_session.py |
| PK-MCP-044 | excluded items are reported for profile and applicability exclusions | core.serving | in scope: P5 remainder: mcp/J6 with real principals (rule delivered in P3) | WP5-07 | journey mcp/J6; unit/component: tests/unit/serving/test_enforcement.py |
| PK-MCP-045 | excluded items are reported only when the caller may read them | core.serving | in scope: P5 remainder: the rule against the real access set | WP5-07 | journey mcp/J6; unit/component: tests/unit/serving/test_enforcement.py |
| PK-MCP-051 | `--profile` pins profiles for the served instance on both transports | server.serve | in scope: P5 remainder: `--profile` on `--http` | WP5-12 | journey mcp/J8 steps 4, 6; unit/component: tests/unit/mcp/test_stdio_process.py, tests/unit/server/test_serve_modes.py |
| PK-MCP-054 | pinned profiles apply after access rules; pinning never grants access | core.serving | in scope: P5 remainder: mcp/J8 step 4 with a real access set | WP5-07 | journey mcp/J8 step 4; unit/component: tests/unit/serving/test_enforcement.py |
| PK-MCP-057 | operator configuration binds a group to default pinned profiles | adapters.pin_groups | in scope: handed over whole from PK1-P3 | WP5-12 | journey mcp/J8 step 5; unit/component: tests/unit/server/test_serve_modes.py |
| PK-MCP-071 | request limits only from operator keys; on the shared server after authentication and the access limits | server.pipeline | in scope: P5 remainder: the order after authentication and the access limits | WP5-12 | journey mcp/J11; unit/component: tests/unit/server/test_limits.py, tests/unit/server/test_request_pipeline.py, tests/unit/server/test_serve_modes.py |
| PK-MCP-077 | `mcp.group-profiles`; union over groups; `--profile` wins; stdio never applies it | adapters.pin_groups | in scope: P5 remainder: every shared-server clause | WP5-12 | journey mcp/J8 steps 5, 6; unit/component: tests/unit/mcp/test_stdio_process.py, tests/unit/server/test_serve_modes.py |
| PK-MCP-080 | access set and digest from `access-control@v1`; one set per request; request time only an authorization input | core.access.evaluate | in scope: P5 remainder: the request-time clock reading | WP5-03 | journey acc/J8, mcp/J2; unit/component: tests/unit/access/test_accessset.py, tests/unit/access/test_evaluate.py, tests/unit/server/test_request_pipeline.py, tests/unit/serving/test_cross_item_rules.py, tests/unit/serving/test_session.py |
| PK-MCP-081 | a request over a limit gets one bounded rpc-error and the server keeps serving | server.pipeline | in scope: P5 remainder: HTTP status and `Retry-After` | WP5-12 | journey mcp/J11; unit/component: tests/unit/mcp/test_endpoint.py, tests/unit/server/http/test_http_rules.py, tests/unit/server/test_request_pipeline.py, tests/unit/server/test_serve_modes.py, tests/unit/server/test_serve_process.py |
| PK-MCP-088 | health report as `processkit:health` on both transports; `GET /healthz` reports the same state | server.http.routes | in scope: P5 remainder: `GET /healthz` and the resource over HTTP | WP5-05 | journey mcp/J10 step 2; unit/component: tests/unit/mcp/test_endpoint.py, tests/unit/mcp/test_stdio_process.py, tests/unit/server/http/test_http_rules.py, tests/unit/server/test_request_pipeline.py, tests/unit/server/test_serve_conformance.py, tests/unit/serving/test_delta_review.py, tests/unit/serving/test_enforcement.py, tests/unit/serving/test_listing_pin.py |
| PK-MCP-091 | readable means the verb of `operation_declarations` for the reporting operation | core.serving | in scope: P5 remainder: the rule against the real access set | WP5-07 | journey mcp/J6; unit/component: tests/unit/serving/test_enforcement.py |
| PK-PROD-004 | MCP is the agent interface | server.serve | in scope: P5 remainder: the shared-server transport | WP5-12 | journey acc/J1; unit/component: tests/unit/mcp/test_stdio_process.py, tests/unit/server/test_serve_process.py |
| PK-PROD-005 | the CLI covers initialization, validation, inspection, composition, and serving | cli | in scope: P5 remainder: serving through the shared server | WP5-12 | journey acc/J10; unit/component: tests/unit/mcp/test_stdio_process.py |
| PK-PERF-003 | the shared server should sustain 50 concurrent principals with the stated latencies | tools/perf | in scope (part): design for concurrency and a smoke measurement; the measurement on the reference host is PK1-P8 (PK-PERF-004) | WP5-14 | tools/perf/server_smoke.py, numbers in the development note (not a gate); journey mcp/J12 (P8) |
| PK-INH-030 | upstream access rules, Roles, and Bindings grant nothing downstream unless imported | core.access.sources | in scope: handed over whole from PK1-P4 | WP5-03 | journey inh/J8 step 1; unit/component: tests/unit/access/test_sources.py |
| PK-INH-031 | a restricted inherited item is served only with the marking repository's rules imported and when both rule sets allow it | core.access.sources | in scope: handed over whole from PK1-P4 | WP5-03 | journey inh/J8 steps 1 to 3; unit/component: tests/unit/access/test_sources.py |
| PK-INH-059 | import only through the operator key `inheritance.import-access-rules`; unknown entry is a warning | server.serve, core.operations.auth | in scope: P5 remainder: the list reaches the evaluator; the warning is reported at shared-server start (the name check was delivered in P4) | WP5-12 | journey inh/J8 steps 2, 4; unit/component: tests/unit/access/test_sources.py, tests/unit/serving/test_delta_review.py |
| PK-INH-060 | imported: the upstream's own Roles and Bindings grant in addition to the downstream's | core.access.sources | in scope: handed over whole from PK1-P4 | WP5-03 | journey inh/J8 step 2; unit/component: tests/unit/access/test_sources.py; baseline N-22 |
| PK-INH-061 | `[downstream] restricted`; an item stays restricted in every downstream | core.access.sources | in scope: P5 remainder: the effect of the mark on a shared server (the mark was delivered in P4) | WP5-03 | journey inh/J8 steps 1 to 3; unit/component: tests/unit/access/test_sources.py |

## Journey coverage by work package

| Journey | Work packages |
|---|---|
| acc/J1 (release journey 6) | WP5-03, -07, -09, -10, -12 |
| acc/J2 | WP5-05, -09 |
| acc/J3 | WP5-10 |
| acc/J4 | WP5-02, -10 |
| acc/J5 | WP5-02, -03 |
| acc/J6 | WP5-07, -14 (timing) |
| acc/J7 | WP5-03, -04 |
| acc/J8 | WP5-03 |
| acc/J9 | WP5-08, -13 |
| acc/J10 | WP5-05, -10, -12 |
| acc/J11 | WP5-06, -12 |
| acc/J12 | WP5-09, -14 |
| acc/J13, acc/J14 | WP5-13, -14 |
| acc/J15 | WP5-03, -07, -08 |
| acc/J16 | WP5-08 |
| sec/J5 steps 2, 3 | WP5-14 |
| sec/J6 | WP5-05, -12 |
| sec/J7 | WP5-10 |
| sec/J9 | WP5-11 |
| mcp/J6, mcp/J8 steps 4 to 6 | WP5-07, -12 |
| mcp/J10 step 2 | WP5-05 |
| mcp/J11 | WP5-11, -12 |
| inh/J8 steps 1 to 4 | WP5-03, -12 |
| ont/J7 | WP5-13, -14 |
