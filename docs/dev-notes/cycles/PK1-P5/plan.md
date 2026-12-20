# PK1-P5 — implementation plan

Step 2 of the spec-driven development cycle. Baseline, consumed
contracts, and ambiguities (E-01 to E-03, N-01 to N-30):
[`baseline.md`](baseline.md). Requirement rows:
[`traceability.md`](traceability.md). This plan writes no product code.
It builds on the real P2 code and on `../PK1-P3/plan.md` and
`../PK1-P4/plan.md` as amended ("P3 plan", "P4 plan").

## 1. Result in one paragraph

`processkit mcp serve --http --listen ADDRESS` becomes a third driving
adapter, `processkit.server`, beside `processkit.cli` and
`processkit.mcp`. It terminates TLS itself, parses HTTP/1.1, runs the
fixed check order of `security@v1`, turns each request into a principal
through the operator's authenticator chain, applies the access limits,
and hands the JSON-RPC message with the principal to the transport-free
MCP endpoint of P3. The core gains `processkit.core.access`: it turns
the Roles and Bindings of the served snapshot, the principal, and one
clock reading into the access set, which every read operation already
takes as an input. Every decision is logged. `processkit auth whoami`
and `processkit auth can-i` call the same evaluator from the CLI.

## 2. Decisions

Evidence was gathered on 2026-11-11 in this environment (CPython 3.13.5
and 3.12.11, OpenSSL 3.5.7 and 3.0.16). The project environment has
`jsonschema` and `pyyaml` only; `cryptography`, `jwt`, `h11`, `mcp`,
`joserfc`, `authlib`, `uvicorn`, `starlette`, `httpx`, and `certifi` are
not importable. Library behavior below was measured in a throw-away
environment outside the repository; nothing was added to the project.

### 2.1 HTTPS server and MCP HTTP transport

In the package, on the standard library, with `h11` as the HTTP/1.1
parser.

Decision: `processkit.server` owns the listener (`socket`), TLS
(`ssl`), one thread per connection (`threading`), and the request
pipeline. HTTP/1.1 parsing and serialization is done by `h11`. The MCP
Streamable HTTP transport in its stateless form is one POST handler
that calls `McpEndpoint.handle` of P3; it needs no SDK.

| Criterion | In the package with `h11` | ASGI server (`uvicorn`, `hypercorn`) | `http.server` | `mcp` SDK transport |
|---|---|---|---|---|
| PK-ACC-038, -039: peer certificate per connection | `ssl` socket in hand | not exposed to the application (`uvicorn` 0.54.0 reads only the ALPN protocol from the TLS object) | reachable through the request handler | not exposed |
| `access.certificate-rejected` with a reason | the handshake is called by processkit; the error carries the verification code | handshake errors are handled inside the server | handshake is ours if wrapped per connection | no |
| PK-SEC-023, -024, -027: checks before authentication and before the body is read | processkit decides when to read | the framework reads and routes first | possible | SDK order |
| PK-SEC-025: 431, header timeout, idle timeout, 503 on the connection over the limit, each with our body and log record | every step is ours; `h11` reports 431 for a buffer over the limit | plain-text 503, no header timeout, no log hook | fixed internal limits and HTML error pages | no |
| PK-SEC-024: no sessions | nothing to switch off | n/a | n/a | session-oriented (P3 plan section 2) |
| Request smuggling behind a trusted proxy | maintained sans-I/O parser, rejects conflicting lengths | same parser | minimal checks; the Python documentation says it is not recommended for production | n/a |
| PK-SEC-011, -031 | one pure-Python package without dependencies | 3 to 20 packages | none | about 20 packages |
| PK-ARCH-010 | adapter imports no framework type | framework types in the adapter | none | SDK types |

A parser written for this product is rejected: with `trusted-proxy`
the server sits behind another HTTP implementation, where parsing
differences are a known attack path, and the security standard asks
for a maintained solution where a local one is not clearer.
`http.server` is rejected for the same reason and for its fixed limits.
An ASGI server is rejected because it hides exactly the three things
the contract makes observable: the peer certificate, the handshake
failure, and the order of the pre-authentication checks.

Thread per connection is chosen over `asyncio`: the core is synchronous,
the limits are small (256 connections by default, 4096 at most), and an
`asyncio` TLS server hides handshake failures (measured: for a
certificate from an untrusted CA neither the connection callback nor the
loop's exception handler is called). Measured: with `ssl.CERT_OPTIONAL`
a connection without a certificate is accepted; a blocking
`do_handshake()` raises `SSLCertVerificationError` with `verify_code` 20
(untrusted), 10 (expired), 9 (not yet valid), 26 (wrong purpose), 23
(revoked), and 3 (no revocation list for the issuer).

### 2.2 JWT verification and key discovery

`PyJWT` with `cryptography`; fetching on the standard library.

Decision: signatures are verified by `PyJWT` (`jwt.decode`) with the
`cryptography` backend, restricted to the eight algorithms of
`interfaces.yaml`. No signature, padding, or curve arithmetic is
written in this package. The discovery document and the key set are
fetched with `urllib.request` over `ssl.create_default_context()`;
that is transport code, not cryptography.

Measured with `PyJWT` 2.15.1 and `cryptography` 50.0.2: RS256, RS384,
RS512, PS256, PS384, PS512, ES256, and ES384 verify; a tampered token
is `InvalidSignatureError`; `HS256` and `none` are
`InvalidAlgorithmError` under the allow-list. Three findings shape the
adapter:

1. `jwt.decode` reads the system clock itself and has no parameter
   for the time. PK-ACC-043 requires the one request time. The adapter
   therefore switches off the library's `exp`, `nbf`, `iat`, `aud`, and
   `iss` checks and returns the verified claims; `server/auth/oidc.py`
   compares them with the request time and the configuration. These
   are integer and string comparisons, not cryptography.
2. A `PyJWK` object passed as the key is bound to one algorithm (an
   RSA key without `alg` is bound to RS256, so RS512 and PS256 fail).
   The adapter passes the key object of the JWK and checks the key
   type against the algorithm family itself.
3. A token whose algorithm does not fit the key type raises
   `TypeError`, not a `PyJWT` error. The adapter treats every
   exception of the library as a rejection (fail closed) and has a
   test for it.

`PyJWKClient` is not used: it follows redirects, has no response
bound, and honors proxy variables.

Alternatives: `joserfc` and `Authlib` (same backend, fewer users; one
maintainer), `python-jose` (weak maintenance record). All need
`cryptography`; none removes a dependency.

### 2.3 X.509 client certificates and revocation lists

OpenSSL through `ssl`; `cryptography` only to read the leaf
certificate.

Decision: chain building, signature checks, validity, purpose, and
revocation are done by OpenSSL inside the TLS handshake:
`SSLContext(PROTOCOL_TLS_SERVER)`, `verify_mode = CERT_OPTIONAL`,
`load_verify_locations` for each trusted bundle and for the revocation
list, and `VERIFY_CRL_CHECK_LEAF` when `auth.x509.revocation-list` is
set. No path validation is written here.

Measured (certificates made with the `openssl` program): a valid
certificate is accepted and `getpeercert()` returns every subject CN
and O in order; a certificate from another CA, an expired one, one not
yet valid, one with only `serverAuth`, and a revoked one fail the
handshake with the codes of section 2.1; with TLS 1.3 the client's own
handshake has already ended and the client sees the alert on its first
read; `load_cert_chain` fails for a key that does not match the
certificate; `load_verify_locations` fails for a file without a
certificate or list. Two gaps remain and are closed without
cryptographic code of our own:

1. OpenSSL accepts a client certificate without an extended key usage
   extension. The leaf is parsed with `cryptography.x509`
   (`getpeercert(binary_form=True)`); without `clientAuth` the
   connection is closed before a request is read (baseline N-03).
2. Deciding which bundle a certificate chains to (baseline N-06) uses
   the chain OpenSSL verified: `SSLSocket.get_verified_chain()`
   (public from Python 3.13) and a byte comparison of its certificates
   with the certificates of each bundle. On Python 3.12 only the
   private `_sslobj.get_verified_chain()` exists (measured). It is
   needed only when `x509` and `trusted-proxy` are both listed with
   different bundles. See risk R-03 and the unknowns.

`pyOpenSSL` would give a purpose setting and a verification callback
but replaces the standard socket type and adds a dependency for one
check; it is not chosen.

### 2.4 New runtime dependencies

Three direct runtime dependencies are added. Each gets a row in
`docs/dependencies.md` (PK-SEC-011, PK-SEC-031) and is pinned with
digests in `uv.lock`. Lower bounds are confirmed in WP5-01 against the
advisory databases; the versions below are those resolved on
2026-11-11.

| Package | Purpose | License | Maintenance and use | Transitive | Platform | Standard-library alternative |
|---|---|---|---|---|---|---|
| `cryptography` (50.0.2) | signature verification behind `PyJWT`; reading the extended key usage of a client certificate | Apache-2.0 OR BSD-3-Clause | Python Cryptographic Authority; the reference binding to audited primitives | `cffi` (MIT-0), `pycparser` (BSD-3-Clause) | compiled; wheels for the release targets (Linux, macOS) | none: the standard library has no public-key signature verification and no certificate parser |
| `pyjwt` (2.15.1) | JWS compact parsing, algorithm allow-list, signature verification of bearer tokens | MIT | widely used, active | none besides `cryptography` | pure Python | none; writing JOSE handling here is forbidden by the task and the security standard |
| `h11` (0.16.0) | HTTP/1.1 request parsing and response serialization of the shared server | MIT | python-hyper; the parser under `uvicorn` and `httpcore` | none | pure Python, about 230 KiB | `http.server` (not for production use), or a local parser (rejected, section 2.1) |

Consequences: the wheel is no longer installable from pure-Python
packages alone (`cryptography` is compiled; about 15 MiB installed).
The three packages are imported only by the modules named in section
4.1, which only `mcp serve --http` loads, so the start time of every
other command and the no-network proof of P2 and P3 are unchanged.
Alternative for the owner: an optional extra `processkit[server]`. It
keeps the base installation small but makes "the exact release
artifact" ambiguous for the journeys and splits the dependency record;
the plan uses plain dependencies. The `mcp` SDK stays a development
dependency (P3). Tests create their certificate authority, keys, and
tokens with `cryptography` and `PyJWT`; no test dependency is added.

## 3. Assumptions to re-check when the P3 and P4 code lands

WP5-01 starts with this check and records each result in the
development note. A difference is reported to the integration owner
before dependent work starts. Rows marked P2 were checked against the
code on the branch today and state what must change.

| # | Assumption or finding | Used by |
|---|---|---|
| A5-01 | P2 today: `AccessPolicy.readable(verb, kind, namespace, name)`, called from `operations/common.py` `find_item` and `serving/listing.py` `select` and `access_digest`. P3 changes it to `access_set(principal, items) -> AccessSet` with `may(...)` and `digest`. P5 needs a third argument, the request time, and the rule sources (section 4.2) | WP5-01, WP5-03 |
| A5-02 | P3 delivers `Principal` in the shape of `principal.schema.json`, `ServingSession.request(principal, correlation_id, interrupt)`, a frozen `RequestContext` with snapshot, access set, and pinned set, and one access-set computation per request | WP5-03, WP5-07 |
| A5-03 | P3 `McpEndpoint.handle(message bytes, principal) -> bytes or None` is free of stdio state; it can run with the lifecycle switched to "always ready" (baseline N-13) and reports the rpc code of its answer so that the HTTP status can be chosen | WP5-12 |
| A5-04 | P3 scheduler exposes admission (`mcp.max-concurrent-requests`), the deadline, and the cancel token as functions the HTTP pipeline can call around a body read (baseline E-02) | WP5-12 |
| A5-05 | P3 matching, listing, briefing, catalog, and `describe` read items only through the access set of the `RequestContext` with the verb of `operation_declarations`; P3 tests use a restricting fake policy | WP5-07 |
| A5-06 | P3 `PinPolicy.pinned_profiles(principal)`; `adapters/pin_static.py` for `--profile` | WP5-12 |
| A5-07 | P3 `session.health(rc)` returns the report of `health-report.schema.json`; the state can be read without a principal | WP5-05, WP5-12 |
| A5-08 | P3 and P4 keep the cache key formula of P2 `serving/listing.py` `cache_key` (`accessSetDigest` member) | WP5-03 |
| A5-09 | P4 gives every item a provenance with `origin.upstream` (lock entry name, null for local items), `restricted`, `restrictedBy`, and the override list; `core/inheritance/access_import.py` returns the checked list of imported entry names and the warning | WP5-03, WP5-12 |
| A5-10 | P4 puts inherited Roles, Bindings, and Containers into the effective item set with the Container tree of the effective set | WP5-03 |
| A5-11 | P2 today: `_data/config-keys.json` already holds every key of `access-control@v1`, the `transport.*` keys, `mcp.group-profiles`, and `inheritance.import-access-rules` with type, default, and range. Missing: `https` check of `auth.oidc.issuer` and `auth.oidc.audience`, "at least one" for `auth.trusted-proxy.allowed-names`, header-name syntax, and `access` in `forbiddenProjectTables` (baseline N-01) | WP5-01 |
| A5-12 | P2 today: `_data/diagnostics.json` has `access.invalid-validity`, `access.schema-violation`, `security.credential-file-permissions`, and the seven HTTP codes of `security@v1` (without `nextAction`); the fourteen other `access.*` codes are missing | WP5-01 |
| A5-13 | P2 today: `validation/engine.py` reports unknown Role and Container (`ontology.unresolved-reference`), a non-principal subject (`ontology.relation-endpoint`), and `access.invalid-validity`; it does not parse the selector of a Role rule | WP5-04 |
| A5-14 | P2 today: `auth whoami` and `auth can-i` are parsed in full (`--as` required, `--as-group` repeatable, `-n`), are stubs (`laterPhaseCommands`), and have `needs_root=False`; `mcp serve --http` needs `--listen` | WP5-12, WP5-13 |
| A5-15 | P2 today: `Clock.now_utc()` returns a string and `FileStat` carries `mode`; `Identity.login_name()` falls back to the numeric user ID. P3 adds `Timer.monotonic()` | WP5-01 |
| A5-16 | P2 today: `tests/unit/test_architecture.py` forbids `socket`, `ssl`, `http`, `urllib.request`, and `asyncio` in every module and lets adapters import only `core.ports` and `core.kernel`; `CORE_ORDER` is a fixed list. P3 adds `processkit.mcp`; P4 adds `core/inheritance` | WP5-01 |
| A5-17 | P2 today: log records are built by `kernel/logrecord.py` `make_record` and filtered by level in `cli/main.py`; there is no way to write a record past the level filter. P3 makes record creation safe from several threads | WP5-08 |
| A5-18 | P2 implementation log: all tests of the track live under `tests/unit`; the P3 and P4 plans use `tests/component` and `tests/conformance`. This plan follows P3 and P4; if the directories do not exist, the same files go under `tests/unit/` | all |
| A5-19 | Owner decisions on the open items of P2 to P4 since their amendments, in particular P3 N-01 (same as E-01 here), N-10 (blocked start), N-15 (limits), N-21 (invalid items in the local access set) | WP5-01 |

## 4. Module design

### 4.1 Layers and files

```text
processkit.cli      argv, envelope, exit code     (auth commands added)
processkit.mcp      JSON-RPC, MCP methods, McpEndpoint          (P3)
processkit.server   listener, TLS, HTTP/1.1, check order,
        |           authenticators, limits, pipeline -> McpEndpoint
        v
processkit.core.serving.session      (P3) one access set per request
processkit.core.access               rule model, sources, evaluation,
        |                            access set, declarations, records
processkit.core.operations           auth.py (whoami, can-i)
processkit.core.ports                Principal, AccessPolicy, ...
        ^
processkit.adapters                  access_rules, pin_groups,
                                     jwt_pyjwt, oidc_http, x509_leaf
```

Rules added to the architecture test:

- `socket`, `ssl`, and `threading.Thread` are imported only in
  `server/listener.py` and `server/tls.py`; `h11` only in
  `server/http11.py`; `jwt` only in `adapters/jwt_pyjwt.py`;
  `cryptography` only in `adapters/jwt_pyjwt.py` and
  `adapters/x509_leaf.py`; `urllib.request` only in
  `adapters/oidc_http.py`. The general rule "no module imports a
  network module" stays for every other module.
- The modules above are reachable only from `server/serve.py`.
  `cli/main.py` imports `server.serve` inside the branch of
  `mcp serve --http`. No module reachable from `mcp serve --stdio` or
  from another command imports them (test over the import graph).
- `processkit.server.auth.*`, `server/http/*`, `server/limits.py`,
  `server/startup.py`, and `server/pipeline.py` import no I/O module;
  they take ports and plain values.
- `processkit.cli`, `processkit.mcp`, and `processkit.server` do not
  import `core.access.evaluate`, `core.access.model`, or
  `core.access.sources` (PK-ACC-017). Only `adapters/access_rules.py`,
  `core/operations/auth.py`, and `core/serving` reach the evaluator.
- `core/access` is placed after `inheritance` and before `serving` in
  the package order; it imports kernel, ontology, and repository.
- No module of `processkit.server` or `core/access` writes a file.

New and changed files:

```text
src/processkit/
  core/
    ports.py                   # changed: AccessPolicy takes the request
                               #   time; Clock.now() epoch seconds;
                               #   TokenVerifier, IssuerKeys,
                               #   LeafCertificate, AuditLog
    access/
      __init__.py
      model.py                 # RoleRules, Grant from validated items
      sources.py               # rule sources: own, imported; restricted
      evaluate.py              # decisions, granting Binding, access set
      accessset.py             # AccessSet value and digest
      declarations.py          # operation -> verb and kinds (registry)
      records.py               # access.decision, access.impersonation
    operations/
      auth.py                  # whoami, can_i
      unavailable.py           # changed: auth and mcp serve --http leave
    validation/engine.py       # changed: Role rule selectors
    serving/…                  # changed: enforcement points (4.9)
    config/operator.py         # changed: value checks of A5-11
  adapters/
    access_rules.py            # AccessPolicy over core.access
    access_local.py            # changed only if A5-01 requires
    pin_groups.py              # PinPolicy for mcp.group-profiles
    jwt_pyjwt.py               # TokenVerifier (PyJWT, cryptography)
    oidc_http.py               # IssuerKeys: discovery, key set, refresh
    x509_leaf.py               # LeafCertificate: extended key usage
    clock_system.py            # changed: now()
    log_sinks.py               # changed: locked sink, write failure
  server/
    __init__.py
    serve.py                   # composition root of mcp serve --http
    startup.py                 # ordered start-up checks (pure)
    credfile.py                # credential file rule (pure over FileStat)
    listen.py                  # --listen ADDRESS parsing (pure)
    tls.py                     # SSLContext, handshake, failure reasons,
                               #   bundle membership
    listener.py                # accept loop, connection threads, limits
    http11.py                  # h11 connection: read head, body, write
    pipeline.py                # one request: checks -> auth -> limits
                               #   -> endpoint -> response (pure)
    limits.py                  # sliding windows, concurrency (pure)
    http/
      checks.py                # Origin, credential in URL, session
      routes.py                # paths, methods, health, metadata
      responses.py             # rejection bodies, headers, statuses
    auth/
      principal.py             # normalization, anonymous, bounds
      chain.py                 # accept, reject, abstain
      oidc.py                  # bearer extraction, claim checks
      x509.py                  # CN and O from the verified subject
      proxy.py                 # proxy test, header removal, identity
  cli/
    auth.py                    # requests of the auth commands
    main.py  table.py  render/text.py     # changed
ontology/source/diagnostics.json  config-keys.json  release.json  # changed
docs/dependencies.md                      # changed
docs/reference/shared-server.md           # generated: keys, paths, codes
docs/reference/shared-server-security.md  # threat model (hand-written)
tools/perf/server_smoke.py
tests/fakes/identity.py        # test CA, certificates, lists, issuer
                               #   keys, tokens, fake ports
tests/unit/access/  tests/unit/server/  tests/unit/operations/test_auth.py
tests/component/server/  tests/component/tls/  tests/component/oidc/
tests/component/cli/test_auth.py
tests/conformance/access/
```

### 4.2 Ports

| Port | Operations | Adapter | Fake |
|---|---|---|---|
| `AccessPolicy` (changed again after P3) | `access_set(principal, snapshot, request_time) -> AccessSet`; `explain(principal, snapshot, request_time, verb, kind, namespace, name) -> Decision` | `access_local.py` (local principal: everything, no evaluation); `access_rules.py` (calls `core.access` with the imported entry names) | restricting fake of P3 |
| `Clock` (changed) | adds `now() -> float`, seconds since the epoch, read once per request | `clock_system.py` | settable clock |
| `TokenVerifier` (new) | `verify(token, keys) -> claims`, or a typed failure `malformed`, `rejected-algorithm`, `unknown-key`, `bad-signature`; never checks time, issuer, or audience | `jwt_pyjwt.py` | table of tokens |
| `IssuerKeys` (new) | `load() -> KeySet or failure` (discovery and key fetch); `refresh(now) -> KeySet` at most once per 60 seconds, keeping the old set on failure | `oidc_http.py` | in-memory key sets, failing fetch |
| `LeafCertificate` (new) | `client_auth(der) -> bool` | `x509_leaf.py` | table |
| `AuditLog` (new) | `write(records)`: all records of one request in one call; raises on failure; not filtered by level | `log_sinks.py` | list |
| `PinPolicy` (P3) | unchanged | `pin_groups.py` (new), `pin_static.py` | P3 fake |
| `Timer`, `FileSystem`, `Identity`, `LogSink`, `Interrupt` | unchanged | unchanged | unchanged |

The TLS layer is not a port: `server/tls.py` hands the pipeline a plain
value `PeerFacts(subject_cns, subject_os, in_x509_bundle,
in_proxy_bundle)` or nothing, so everything above the socket is tested
without TLS.

### 4.3 Operator configuration keys

No key is invented. The keys are those of `interfaces.yaml`
(`operator_configuration`), `security@v1` (`limits.transport`,
`transport.allowed-origins`), `mcp-context-serving@v1`
(`mcp.group-profiles`, the four `mcp.*` limits), and `inheritance@v1`
(`inheritance.import-access-rules`). All are in the P2 catalog (A5-11).

| Key | Default | Checked where | Used by |
|---|---|---|---|
| `tls.certificate`, `tls.private-key` | none | type and absolute path at load; presence, permissions, usability at start (4.14) | `server/tls.py` |
| `auth.authenticators` | `[]` | values, uniqueness at load; not empty at start | `server/auth/chain.py` |
| `auth.anonymous` | `false` | type | chain |
| `auth.oidc.issuer`, `auth.oidc.audience` | none | `https` URL at load (new); presence at start | `oidc.py`, `routes.py` |
| `auth.oidc.user-claim`, `auth.oidc.groups-claim` | `sub`, `groups` | type | `oidc.py` |
| `auth.x509.ca-bundle`, `auth.x509.revocation-list` | none | absolute path; usability at start | `tls.py` |
| `auth.trusted-proxy.ca-bundle`, `.allowed-names` | none | absolute path; at least one name (new) | `tls.py`, `proxy.py` |
| `auth.trusted-proxy.user-header`, `.group-header` | `X-Remote-User`, `X-Remote-Group` | header-name syntax (new) | `proxy.py` |
| `access.impersonators` | `[]` | type | `operations/auth.py` |
| `limits.principal-requests-per-minute`, `limits.principal-concurrent-requests`, `limits.server-requests-per-minute` | 600, 8, 6000 | range (P2) | `limits.py` |
| `transport.max-header-bytes`, `.header-timeout-seconds`, `.idle-timeout-seconds`, `.max-connections` | 16384, 10, 60, 256 | range (P2) | `http11.py`, `listener.py` |
| `transport.allowed-origins` | `[]` | origin form (P2); `*`, `null`, path, query, user information rejected (verify) | `checks.py` |
| `mcp.group-profiles` | `[]` | shape (P2); profile names against known profiles at start | `pin_groups.py` |
| `inheritance.import-access-rules` | `[]` | names against the lock (P4) | `access_rules.py` |

The settings object gains one frozen `ServerSettings` value built from
these keys; modules never read the raw mapping.

### 4.4 Principal model

`Principal(user, groups, authenticator)` is the P3 value.
`server/auth/principal.py` is the only place that creates one on the
shared server: `make(authenticator, user, groups)` checks the bounds
of `principal.schema.json` (1 to 256 characters, no control character,
baseline N-28), removes duplicate groups, and sorts them by code point.
`ANONYMOUS` is `("system:anonymous", ("system:unauthenticated",),
"anonymous")`. The CLI and stdio create the local principal from
`Identity.login_name()` with no groups. A principal holds no token,
no certificate, and no header value other than the identifiers. The
limit identity is `(authenticator, user)`.

### 4.5 Authenticator chain

`chain.authenticate(request_facts, request_time) -> Accepted(principal)
| Rejected(reason)`, pure. `request_facts` holds the header list after
proxy-header removal, the `PeerFacts`, and a flag that identity headers
were removed.

1. `proxy.strip(headers, peer)`: unless the peer is a configured proxy
   (certificate in the proxy bundle and exactly one CN that is in
   `allowed-names`), every header line whose name equals the user or
   group header (case-insensitive) is removed. This runs before any
   authenticator and whatever the chain contains.
2. Each listed authenticator returns accept, reject with a reason, or
   abstain:
   - `oidc`: abstains without an `Authorization` header; rejects a
     header that is not `Bearer <token>`, and every failure of 4.6.
   - `x509`: abstains without a certificate in the x509 bundle;
     rejects unless the subject has exactly one CN; accepts with every
     O as a group.
   - `trusted-proxy`: abstains unless the peer is a configured proxy;
     rejects unless exactly one non-empty user header line is present;
     one group per group header line, not split at commas.
3. The first accept wins. With no accept and at least one reject the
   result is `Rejected` with the first reason in chain order. With
   every authenticator abstaining the result is `ANONYMOUS` when
   `auth.anonymous` is true, else `Rejected` (`untrusted-proxy-header`
   if headers were removed, else `no-credential`).

A rejected request is HTTP 401 with one fixed body. The reason exists
only in the `access.unauthenticated` log record.

### 4.6 OIDC

`oidc.authenticate(headers, keys, verifier, settings, request_time)`:

1. Take the token from the single `Authorization: Bearer` header.
2. `TokenVerifier.verify`: compact form with three parts, header `alg`
   in the allow-list (else `rejected-algorithm`), key selected by
   `kid` (baseline N-09); on an unknown `kid` call
   `IssuerKeys.refresh` once and retry; verify the signature
   (`bad-signature`).
3. Claims against configuration and request time t (baseline N-08):
   `iss` equal to `auth.oidc.issuer` (`wrong-issuer`); `aud` equal to,
   or an array containing, `auth.oidc.audience` (`wrong-audience`);
   `exp + 60 > t` (`expired`); `nbf - 60 <= t` when present
   (`not-yet-valid`); user claim a non-empty string (`missing-user`);
   groups claim absent, a string, or an array of strings
   (`invalid-token` otherwise).

`oidc_http.py`: `GET <issuer>/.well-known/openid-configuration`, then
the `jwks_uri`; `https` only; no redirect; no proxy; 10 seconds and
1 MiB per response; the JSON is read with the bounded reader of P2;
the document's `issuer` must equal the configured issuer. The request
carries no header derived from a caller. The key set is held in
memory only. A refresh is single-flight under a lock and runs at most
once per 60 seconds; a failed refresh keeps the previous keys and
writes one `warning` record. Trust store: baseline E-03.

The protected-resource metadata and the challenge are pure functions
in `server/http/routes.py` and `responses.py`: the metadata URL is the
origin of `auth.oidc.audience` plus
`/.well-known/oauth-protected-resource` plus its path; the body is
`{"resource", "authorization_servers", "bearer_methods_supported"}`;
the challenge is `Bearer resource_metadata="<URL>"`, with
`error="invalid_token"` exactly when an `Authorization` header was
present.

### 4.7 TLS, client certificates, proxy connections

`tls.build_context(settings)`: TLS 1.2 minimum, server certificate
chain and key from the operator's files, `CERT_OPTIONAL`, the bundles
of the listed authenticators (baseline N-05), the revocation list and
the leaf check flag when set, HTTP/1.1 only.

`tls.handshake(raw_socket, deadline) -> TlsConnection | Refused`:
blocking handshake under the header timeout. A verification error maps
to the reason of `access.certificate-rejected` (10 expired, 9
not-yet-valid, 26 usage, 23 revoked, every other code untrusted;
baseline N-04) and the connection is closed. After a successful
handshake with a certificate, `LeafCertificate.client_auth` must hold,
else reason `usage` and close. The record never contains certificate
content. `PeerFacts` is filled from `getpeercert()` and the verified
chain (section 2.3).

`credfile.check(stat)`: after following links, `mode & 0o066` must be
0; otherwise `security.credential-file-permissions` with
`evidence.path` and `evidence.mode` (octal string). The directory is
not checked. Applied to `tls.private-key` and to every key the catalog
marks `credentialFile`.

### 4.8 Roles, Bindings, evaluation, access set

`model.build(snapshot) -> RuleBase` reads validated items only:

- A Role yields its rules when it has no error diagnostic other than
  `ontology.invalid-selector`; a rule with an invalid selector is
  dropped (PK-ACC-054). Each rule keeps its index.
- A `grants-role` Binding yields a `Grant(binding_ref, subject_kind,
  subject_name, role_key, scope, valid_from, valid_until, source)`
  only when it has no error diagnostic. `source` is the declaring
  repository (null for the served repository) from the provenance.
- The Container tree gives, per Container, the set of itself and its
  ancestors. An item without a namespace, and every Container item,
  is in `root`.

`sources.admitted(rule_base, imported_entries)` keeps the grants whose
Binding and Role are declared by the same admitted repository
(baseline N-22).

`evaluate.decide(rule_base, principal, t, verb, item) -> Decision`:
allow when a grant exists with `from <= t < until`, a scope in the
item's ancestor set, a subject equal to the user (`User`) or to one
group (`Group`) by exact string equality, and a rule of its Role with
the item's kind in `kinds`, the verb in `verbs`, the name in `names`
when present, and the labels matching `selector` when present. The
granting Binding is the first by code point of its typed reference
(baseline N-21). A restricted item needs an allow from the marking
repository's grants and an allow from the served repository's grants.
There is no deny rule and no wildcard. `decide_kind` is the `can-i`
form without NAME: kind and verb only, scope against the Container of
`-n`.

`evaluate.access_set(rule_base, principal, t, items) -> AccessSet`:
every `[verb, kind, namespace, name]` allowed, for both verbs, over
the served items (baseline N-20). `AccessSet.may` is a set lookup.
`AccessSet.digest` is `sha256:` plus the SHA-256 of the RFC 8785 form
of the sorted array (the P2 `kernel/jcs.py` and `kernel/digest.py`).
The rule base is built once per snapshot and kept with it; the access
set is computed once per request (P3 I-14). The request time reaches
`decide` and nothing else.

The local principal never reaches `core.access` (PK-ACC-046).

### 4.9 Enforcement points

Every read goes through the access set of the `RequestContext`. The
table is the checklist of WP5-07; each row has a test with a principal
that may read one of two otherwise equal items.

| Surface | Verb | Rule |
|---|---|---|
| `list`, `get TYPE` | list | filter before selector, order, count, page, cursor; cursor and cache key bound to the digest |
| `get`, `get TYPE NAME`, `explain`, `describe` | get | lookup in the set of readable keys; unreadable and missing return the same `item-not-found` built from the request only |
| `get_context`, `get context` | get | entries, bases, exclusions, `excluded.pinned.count` over readable items only; pin and profiles after access |
| briefing (index, summaries, counts) | list | unreadable items absent from lines, kind and label counts |
| briefing (always-on rules) | get | as above |
| `resources/list`, `prompts/list` | list | as `list` |
| `resources/read`, `prompts/get` | get | as `get` |
| `processkit:health`, `GET /healthz` | none | state and checks only; no names, counts, rules |
| references in `status.references` | get | target not readable: `resolved` false and no other member of the target (N-17) |
| diagnostics in `status.validation` | get | diagnostics naming an unreadable item are reduced (N-18) |
| result-level diagnostics | — | never taken from an unreadable item; an invalid unreadable item adds nothing |
| kind resolution, `ontology`, `api-resources`, `explain` of a kind | get on the OntologyExtension | unreadable extension kinds are unknown kinds (N-19) |
| `validate` (draft) | none | the draft is checked against the items the principal may `get` |
| cache | — | key contains the digest; a cached value is used only under an equal key |
| timing | — | `get` does the same work for missing and unreadable: one set lookup, one decision record, one diagnostic |

The CLI commands use the same operations with the local principal.

### 4.10 Decision and audit records

`declarations.py` holds the table of `operation_declarations` (verb
and kinds per MCP operation and CLI command). The serving session
looks up the verb there; a registry test compares the table with
`interfaces.yaml` and with the tool manifest and the command table.

`records.py` builds records in the shape of
`access-log-record.schema.json`: `access.decision` (level `info`;
`principal`, `verb`, `kind`, `namespace`, `name`, `outcome`, `binding`,
and `impersonator` for `can-i`) and `access.impersonation` (`verb`
`impersonate`, `outcome`, `impersonated`). The session collects the
records of one request from the access set and the candidates
(baseline N-16) and hands them to `AuditLog.write` in one call before
the response is released. `AuditLog` ignores the configured level. A
write failure fails the request (baseline N-24). Nothing is written
for the local principal, except by `can-i`.

Other log events of this cycle, all through the P2 record builder and
the `Redactor`:

| Event | Level | Fields |
|---|---|---|
| `access.unauthenticated` | warning | `reason`, `status` 401 |
| `access.certificate-rejected` | warning | `reason` |
| `access.principal-limit`, `access.server-limit` | warning | `principal`, `status` 429 |
| `security.origin-rejected`, `.session-rejected`, `.method-not-allowed`, `.credential-in-url`, `.header-too-large`, `.connection-limit`, `.header-timeout` | warning | `status`; the rejected Origin for the first; never another header value |
| `access.unknown-path`, `security.malformed-input` (N-11) | warning | `status` |
| `access.oidc-refresh-failed`, `access.server-started`, `access.server-stopped` | warning, info, info | none with content |

No record contains the `Authorization` header, a token, a certificate,
a request path's query, a request body, or item content.

### 4.11 HTTP server and request pipeline

`listener.py`: binds the address of `--listen`, accepts, counts open
connections, starts one thread per connection, and implements
baseline N-15 for connections over the limit.

`http11.py` (one connection): TLS handshake; then per request: read
the head with `h11` and `max_incomplete_event_size =
transport.max-header-bytes` under the header timeout (431, or close
with `security.header-timeout`); between requests wait at most
`transport.idle-timeout-seconds` (close, no record); give the head to
the pipeline; read the body only when the pipeline asks, at most
`mcp.max-request-bytes` plus one byte, under the request deadline;
write the response; close after every rejection that leaves a body
unread.

`pipeline.handle(head, peer, read_body) -> Response`, pure, in the
fixed order (I-39):

1. Origin (`security.origin-rejected`, 403).
2. Query parameter `access_token` (`security.credential-in-url`, 400).
3. `Mcp-Session-Id` (`security.session-rejected`, 404).
4. Route and method (404 `access.unknown-path`; 405 with `Allow`).
   `GET /healthz` and the metadata path are answered here.
5. Read the clock once: request time t.
6. Authenticate (401).
7. Per-principal rate, per-principal concurrency, server rate (429),
   `mcp.max-concurrent-requests` (503), `Content-Length` over the
   limit (413), `Content-Type` and protocol version (N-11). All
   checked, then all counted (N-14).
8. Start the request deadline; read the body (413 when it exceeds the
   limit; -32001 when the deadline passes).
9. `session.request(principal, t)` and `McpEndpoint.handle`.
10. Write the decision records; release the counters; build the
    response with the status of N-12.

Every response passes `responses.finish`, which sets
`Cache-Control: no-store`, `X-Content-Type-Options: nosniff`,
`Strict-Transport-Security: max-age=31536000`, and
`Content-Type: application/json` for bodies, and removes every header
outside a fixed allow-list (no `Server`, no `Access-Control-*`, no
`Mcp-Session-Id`).

### 4.12 Limits and timeouts

`limits.py`: `SlidingWindow(limit, 60 s)` over a deque of monotonic
times per principal identity and one for the server; `Concurrency`
per principal. `admit(identity, now) -> Admitted(token) | Over(code,
retry_after)` checks every limit before it records anything, so a
rejected request counts nowhere. Entries of idle principals are
dropped after the window, so memory is bounded by the request rate.
All state is behind one lock. The `Timer` port gives the time.

| Limit | Enforced in | On exceed |
|---|---|---|
| `transport.max-header-bytes` | `http11.py` | 431 `security.header-too-large` |
| `transport.header-timeout-seconds` | `http11.py`, `tls.py` | close; `security.header-timeout` |
| `transport.idle-timeout-seconds` | `http11.py` | close |
| `transport.max-connections` | `listener.py` | 503, `Retry-After: 1`, `security.connection-limit` |
| `limits.principal-*`, `limits.server-requests-per-minute` | `limits.py` | 429 with `Retry-After` |
| `mcp.max-concurrent-requests`, `mcp.max-request-bytes`, `mcp.request-timeout-seconds` | P3 scheduler through `pipeline.py` | 503 with `Retry-After: 1`; 413; 200 with -32001 |
| issuer fetch | `oidc_http.py` | 10 s, 1 MiB (constants) |

### 4.13 Health

`GET /healthz` calls `session.health` on the current snapshot and
returns `{"state": <state>}` and nothing else: 200 for `healthy` and
`degraded`, 503 for `blocked`. It runs steps 1 to 4 of the pipeline,
needs no credential, and is not counted. `processkit:health` over
`/mcp` is the P3 resource and needs an authenticated principal.

### 4.14 Start-up

`startup.check(settings, fs, issuer_keys) -> first failure or None`,
after invocation, operator configuration, root, project
configuration, and pin checks (baseline N-26):

| # | Check | Code | Exit |
|---|---|---|---|
| 1 | `tls.certificate` and `tls.private-key` set | `access.tls-not-configured` | 1 |
| 2 | `auth.authenticators` not empty | `access.no-authenticator` | 1 |
| 3 | required keys of each listed authenticator | `access.config-missing-key` (`evidence.key`) | 1 |
| 4 | `tls.private-key` owner-only | `security.credential-file-permissions` | 3 |
| 5 | every configured file readable and usable; key matches certificate; bundles not ambiguous (N-06) | `access.file-unusable` (`evidence.key`, `evidence.path`) | 3 |
| 6 | discovery and key fetch when `oidc` is listed | `access.oidc-unavailable` | 3 |
| 7 | listen address bound | `access.listen-failed` | 3 |

Diagnostics go to standard error; nothing is written to standard
output; the exit code follows the category. After check 7 the server
logs `access.server-started` and serves until a signal (N-30). The
server creates no file, no key, and no certificate.

### 4.15 `auth` commands

`operations/auth.py`:

- `whoami(ctx)`: `data` is the local principal; needs no repository;
  writes nothing; no log record.
- `can_i(ctx, request)`: order of baseline N-23. The privilege is
  `ctx.identity.login_name() in access.impersonators`. Without it:
  one `access.impersonation` record with outcome `deny`,
  `access.impersonation-denied` (environment), `data` null. With it:
  the record with outcome `allow`, then `AccessPolicy.explain` for the
  impersonated principal (authenticator of the record: `local` for the
  impersonator; the impersonated principal has user and groups only),
  one `access.decision` record with `impersonator`, and `data` in the
  shape of `can-i-result.schema.json`. Exit code 0 for allow and deny.
  The request time is the invocation's clock reading. Imported rule
  sources apply as on the server.

`cli/auth.py` builds the requests; `cli/table.py` (WP5-12): both
commands leave the stub list; `can-i` needs a root; `VERB` outside
`get` and `list` is `access.unknown-verb`. Text output: one line
`allow` or `deny` with the Binding.

### 4.16 Pinned profiles

`adapters/pin_groups.py` implements `PinPolicy` from
`mcp.group-profiles`: the sorted union of the profiles of the
principal's listed groups; empty for a principal in no listed group.
With `--profile`, `pin_static.py` is used and the key is ignored. A
profile name that is not known fails the start with
`cli.config-invalid-value`. Pins are applied after access (P3 I-18).

## 5. Cross-cutting invariants

Invariants I-01 to I-36 of P2 to P4 stay in force. This cycle adds:

**I-37 Deny by default.** A non-local principal reads an item only
through `AccessSet.may`. The set is built only from grants. An error
while building a rule, a grant, or the set removes the grant; an
exception in authentication or authorization rejects the request. No
code path returns "allow" as a fallback.

**I-38 One identity per request, from the connection and the request
only.** The principal comes from the authenticator chain for this
request. Nothing in a tool argument, a session header, repository
content, or an environment variable changes it (PW-AGENT-040).

**I-39 Fixed check order.** Transport limits, Origin, credential in
URL, session header, route and method, authentication, per-principal
limits, server limit, MCP limits, body. No body byte is read before
step 8 of section 4.11. A test asserts the order with requests that
violate two checks at once.

**I-40 Non-disclosure.** For a non-local principal, every byte of a
response is a function of the readable items, the request, and release
data. Counts, cursors, cache keys, orders, diagnostics, and error
texts are computed after the access filter. The conformance suite
compares each result with the result of a repository from which the
unreadable items were removed (the cache key and digest excepted,
which are equal by construction of the access set).

**I-41 Same path for missing and unreadable.** `get`, `explain`,
`resources/read`, and `prompts/get` look the key up in the readable
set and do nothing else that depends on whether the item exists. The
timing test of `filtering.timing` is part of the gate.

**I-42 Time is an authorization input only.** The clock is read once
per request in `pipeline.py` (once per invocation in `can-i`). It
reaches token checks and `evaluate`. It is not in a result, a cache
key, or a cursor (extends P3 I-15).

**I-43 No secret leaves the process.** Tokens, the `Authorization`
header, certificates, private key content, and URL queries are never
logged, returned, stored, or sent on. Outbound requests carry nothing
of a caller. Every string of a record or a rejection passes the
`Redactor`. Rejection bodies are constants per code.

**I-44 TLS only.** The listener wraps every accepted socket before it
reads a byte. No plain-HTTP code path, redirect, or downgrade exists.
The server does not start without the operator's certificate and key
and never creates key material.

**I-45 Credential files.** A file marked as credential file is used
only after the permission check on its resolved path.

**I-46 Outbound connections.** The only outbound connections of the
process go to the discovery URL of `auth.oidc.issuer` and to its
`jwks_uri`, from `adapters/oidc_http.py`, without redirects and
without proxies. Every other command opens none.

**I-47 Read-only server.** The server writes only log records. It
holds identities, keys, and counters in memory only (PK-ACC-010).

**I-48 Adapters decide nothing.** `processkit.server`, `processkit.mcp`,
and `processkit.cli` pass the principal and render results. Only
`core.access` allows or denies.

**I-49 Bounded per-connection and per-principal state.** Header bytes,
body bytes, connections, handshakes over the limit, key-set size,
refresh rate, and limiter entries all have a bound that no
configuration value disables.

## 6. Work packages

MECE rule as in the earlier plans: every in-scope row of
`traceability.md` and every file has one owning work package. A work
package is done when its tests, written first, pass and the gate
passes.

The gate:

```sh
uv run ruff format --check src tools tests/unit tests/component \
  tests/conformance tests/fakes
uv run ruff check src tools tests/unit tests/component \
  tests/conformance tests/fakes
uv run pytest tests/unit tests/component tests/conformance -q
uv run python tools/generate.py --check
uv lock --check
```

Traceability check (every ID once, none missing):

```sh
python3 - <<'EOF'
import re
def ids(p):
    t = re.sub(r"<!--.*?-->", "", open(p).read(), flags=re.S)
    return re.findall(r"^- \*\*(PK-[A-Z]+-\d+):\*\*", t, flags=re.M)
rows = re.findall(r"^\| (PK-[A-Z]+-\d+) \|",
    open("dev-notes/cycles/PK1-P5/traceability.md").read(), flags=re.M)
need = ids("spec/access-control/v1/requirements.md") \
    + ids("spec/security/v1/requirements.md")
assert len(rows) == len(set(rows)) == 97, len(rows)
assert not set(need) - set(rows), set(need) - set(rows)
print("ok", len(rows))
EOF
```

The implementation track never reads, lists, or runs
`tests/acceptance`.

### Wave 0 — landing check and shared contracts

#### WP5-01 Landing check, dependencies, ports, catalogs, fixtures

- Requirements: PK-ACC-011, PK-ACC-034; PK-SEC-011, -017, -019, -031.
- Files: `pyproject.toml`, `uv.lock`, `docs/dependencies.md`,
  `core/ports.py`, `adapters/clock_system.py`,
  `core/config/operator.py`, `ontology/source/diagnostics.json`,
  `config-keys.json`, regenerated `_data`,
  `tests/unit/test_architecture.py`, `tests/fakes/identity.py`,
  `tests/fakes/` (fakes of the new ports).
- Work: run the check of section 3 and record it. Add the three
  dependencies after owner approval, with advisory and license review
  recorded. Add the fourteen missing `access.*` codes with category,
  scope, `nextAction`, and evidence keys; give the HTTP codes their
  record fields. Value checks of A5-11; N-01. Architecture rules of
  section 4.1. Test identity fixtures: a certificate authority made
  with `cryptography` (valid, expired, future, without usage, with
  server usage only, two CN, several O, a second CA, a revocation
  list), an issuer key set and signed tokens per algorithm, and an
  in-process HTTPS issuer for component tests.
- Tests first: the catalog holds every code of `interfaces.yaml`
  `errors.owned` of both versions; every operator key of
  `operator_configuration` exists with the listed type, default, and
  ceiling; `auth.authenticators = ["local"]`, a duplicate, a relative
  path, `http://` issuer, empty `allowed-names`, a limit of 0 and of
  ceiling + 1, `transport.allowed-origins` with `*`, `null`, and a
  path each fail with `cli.config-invalid-value`; `[auth]`, `[tls]`,
  `[limits]`, `[transport]` in `processkit.toml` are
  `cli.config-forbidden-key`, `[access]` and `[inheritance]` are
  `cli.config-unknown-key`; `config view -o json` lists every key with
  its source; the dependency record equals `[project].dependencies`;
  each architecture rule with a failing sample.
- Validation: the gate; `git status --porcelain` empty after
  `tools/generate.py`.

### Wave 1 — pure building blocks (file-disjoint, may run in parallel)

#### WP5-02 Principal and authenticator chain

- Requirements: PK-ACC-012, -015, -035, -037, -039.
- Files: `server/auth/principal.py`, `chain.py`, `proxy.py`.
- Tests first (`tests/unit/server/auth/`): principal validates against
  `principal.schema.json`; groups deduplicated and sorted with
  non-ASCII values; anonymous value; bounds and control characters
  reject. Chain table: every combination of accept, reject, abstain
  for chains of one to three; first accept wins also after a reject;
  none accepts and one rejects; all abstain with anonymous on and off;
  an invalid credential is never anonymous. Proxy: headers removed on
  a connection without certificate, with a certificate of the x509
  bundle, with a proxy-bundle certificate whose CN is not listed, with
  two CN; removed in any letter case and for repeated lines; kept for
  a configured proxy; user header absent, empty, repeated; groups one
  per line, commas kept; custom header names; after removal a valid
  token is accepted as its own principal (acc/J4 step 4).

#### WP5-03 Rule model, sources, evaluation, access set

- Requirements: PK-ACC-018, -020, -021, -040, -041, -043, -044, -046;
  PK-MCP-080; PK-INH-030, -031, -060, -061.
- Files: `core/access/model.py`, `sources.py`, `evaluate.py`,
  `accessset.py`, `adapters/access_rules.py`,
  `adapters/access_local.py`.
- Tests first (`tests/unit/access/`; the common fixture of
  `journeys.md` as an in-memory repository): the decisions of J1, J5,
  J8, and J15; no Binding means deny; user and group subjects; exact,
  case-sensitive match; an Actor named like the user grants nothing;
  scope equal, ancestor, sibling, child, `Container/root`; Container
  items are in `root`; validity `from` inclusive and `until`
  exclusive at the boundary second and with offsets; rule narrowing
  by `names` and `selector` and both; `get` without `list` and the
  reverse; several granting Bindings give the first by code point;
  an invalid Role or Binding grants nothing while a second valid rule
  of a Role with one invalid selector still grants; capabilities
  change nothing. Access set: hand-computed RFC 8785 serializations
  and digests for three fixed sets; equal sets at different times give
  equal digests; a Binding that ends changes the digest; the clock is
  read by the caller, never by the module (no clock import). Sources:
  the cases of inh/J8 steps 1 to 3; upstream rules grant nothing
  without import; a restricted item needs both; an overridden upstream
  Role grants nothing; transitive entry names. Property test: adding a
  grant never removes an entry from the access set.

#### WP5-04 Access content validation

- Requirements: PK-ACC-025, -054.
- Files: `core/validation/engine.py`.
- Tests first (`tests/unit/validation/test_access_content.py`): the
  seven additions of acc/J7 give the listed codes and pointers in
  order; `ontology.invalid-selector` at `/spec/access/<i>/selector`
  with the offset evidence of P2; the Role stays served as invalid;
  P2 validation tests still pass.

#### WP5-05 HTTP checks, routes, responses

- Requirements: PK-ACC-052, -055; PK-SEC-013, -014, -023, -024, -026,
  -027; PK-MCP-088.
- Files: `server/http/checks.py`, `routes.py`, `responses.py`.
- Tests first (`tests/unit/server/http/`): Origin absent, listed,
  listed with other case and default port, unlisted, `null`; query
  `access_token` present, empty, as a prefix of another name, percent
  encoded; `Mcp-Session-Id` in any case; routes and methods including
  `HEAD`, `OPTIONS` on every path, a trailing slash, a query on
  `/healthz`; metadata path derived from audiences with and without a
  path, absent without `oidc`; metadata body; challenge with and
  without a presented token; every rejection body validates against
  its schema and is byte-identical per code; the nine reasons of
  acc/J2 give one body; health body for the three states with 200,
  200, 503; `finish` adds the three headers to every response and
  drops `Server`, CORS, and session headers; two violations at once
  give the earlier check.

#### WP5-06 Access limits

- Requirements: PK-ACC-033, -051.
- Files: `server/limits.py`.
- Tests first (`tests/unit/server/test_limits.py`, fake `Timer`): the
  sequence of acc/J11 (5 and 8); the window slides; `Retry-After`
  values; a request rejected by the server limit does not count for
  the principal and the reverse; concurrency 1 with release on every
  exit path; identity is authenticator and user (same user through
  two authenticators is two); all anonymous requests share one
  identity; idle entries are dropped; 16 threads against one limiter
  never admit more than the limit.

### Wave 2 — enforcement and adapters (file-disjoint)

#### WP5-07 Enforcement points

- Requirements: PK-PROD-011; PK-ACC-017, -023, -024, -049; PK-MCP-044,
  -045, -054, -091. Needs WP5-03 and the C0 signature of WP5-08.
- Files: `core/serving/*` and `core/operations/*` as far as section
  4.9 requires changes after P3 (listed in the landing check),
  `core/serving/status.py` (references, diagnostics).
- Tests first (`tests/unit/serving/test_enforcement.py`; real
  evaluator, fixture of `journeys.md` plus `aa-secret` and an invalid
  `eng-secret`): one test per row of section 4.9; for each tool,
  resource, prompt, and the briefing, the result for principal A
  equals the result of a repository without the unreadable items;
  `list` with `limit=1` and a cursor; a selector that matches only
  unreadable items equals a selector that matches nothing; forbidden
  and missing `get` differ only in the requested name; the reference
  of `eng-std` to `fin-std`; mcp/J6 and mcp/J8 step 4 values; an
  extension kind of an unreadable OntologyExtension; a `validate`
  draft that refers to an unreadable item and to an unreadable
  Container; decision records are handed to the audit log once per
  request, also on a cache hit, and a failing audit log fails the
  request; the fake policy is never consulted by an adapter
  (architecture test).

#### WP5-08 Operation declarations and audit records

- Requirements: PK-ACC-022, -026, -045, -053; PK-OUT-003, -008. Needs
  WP5-03.
- Files: `core/access/declarations.py`, `records.py`,
  `adapters/log_sinks.py`. The call site in `core/serving/session.py`
  belongs to WP5-07; the signature `records.collect(request context,
  operation, candidates) -> records` is fixed at C0.
- Tests first (`tests/unit/access/test_declarations.py`,
  `test_records.py`): the registry equals `operation_declarations`
  and covers every tool of the manifest, every resource and prompt
  method, the briefing parts, and every command of the command table;
  records of acc/J16 (allow with Binding, deny for a missing name,
  one per Standard for `list`); every record validates against
  `access-log-record.schema.json`; the audit sink writes at log level
  `error`; none for the local principal; a failing sink raises; no
  record contains a token seeded into the request.

#### WP5-09 OIDC authenticator

- Requirements: PK-ACC-013, -036.
- Files: `server/auth/oidc.py`, `adapters/jwt_pyjwt.py`,
  `adapters/oidc_http.py`.
- Tests first: `tests/unit/server/auth/test_oidc_claims.py` (fake
  verifier, settable time): no header abstains; malformed header;
  expired at 61 s and accepted at 59 s; not-before the same; wrong
  audience, audience array, wrong issuer; no `sub`; custom claims;
  groups absent, string, array, number; missing `exp`.
  `tests/component/oidc/test_verifier.py` (real library): each of the
  eight algorithms accepted; HS256, HS384, HS512, `none`, an
  algorithm outside the list; RSA key with an EC algorithm (the
  `TypeError` case); tampered signature and payload; unknown `kid`;
  key with `use: enc`; three malformed tokens; a 1 MiB token.
  `tests/component/oidc/test_discovery.py` (in-process HTTPS issuer):
  success; unreachable; untrusted certificate; redirect; `http`
  `jwks_uri`; issuer mismatch; oversized and slow responses; refresh
  on an unknown `kid` once per 60 s; failed refresh keeps keys; the
  issuer never receives a caller's token; proxy variables ignored.

#### WP5-10 TLS, client certificates, credential files

- Requirements: PK-ACC-014, -038; PK-SEC-016, -029.
- Files: `server/tls.py`, `server/credfile.py`, `server/auth/x509.py`,
  `adapters/x509_leaf.py`.
- Tests first: `tests/unit/server/test_credfile.py` (modes 0600,
  0400, 0640, 0644, 0604, link to 0600, link to 0644).
  `tests/component/tls/test_client_certificates.py` (loopback): no
  certificate accepted; valid certificate gives CN and both O;
  untrusted, expired, future, server-usage-only, no usage extension,
  revoked: no HTTP response and the reason; issuer without a list
  while a list is set; two CN reaches the authenticator and is
  rejected there; proxy and x509 bundles equal and different, and
  membership for each; ambiguous bundles refuse start; TLS 1.1
  refused; plain HTTP bytes get no HTTP answer.
  `tests/component/tls/test_material.py`: key not matching, file not
  PEM, unreadable file.

#### WP5-11 HTTP/1.1 connections and transport limits

- Requirements: PK-SEC-004, -020, -021, -022, -025.
- Files: `server/http11.py`, `server/listener.py`, `server/listen.py`.
- Tests first: `tests/unit/server/test_listen.py` (address forms).
  `tests/component/server/test_http11.py`, `test_listener.py` (raw TLS
  client, fake pipeline): the steps of sec/J9; a head of exactly the
  limit and one byte more; head sent byte by byte within and beyond
  the timeout; keep-alive with two requests; idle close without
  record; third connection over a limit of 2 gets 503 and is closed;
  body of the limit and one byte more, with `Content-Length` and
  chunked; both length headers; two `Content-Length` headers; invalid
  request line; `Expect: 100-continue`; a slow body ends at the
  deadline; no response without the three headers; the server
  survives every case.

### Wave 3 — commands

#### WP5-13 `auth whoami` and `auth can-i`

- Requirements: PK-ACC-027, -042, -047, -048. Needs WP5-03, WP5-08.
  Runs first in wave 3.
- Files: `core/operations/auth.py`, `cli/auth.py` (request building
  and the call of the operation), `cli/render/text.py`.
- Tests first (`tests/unit/operations/test_auth.py`,
  `tests/unit/cli/test_auth_dispatch.py`): acc/J9 and acc/J14 values;
  `whoami` outside a repository; result data validate against their
  schemas; records at log level `error`; no record for a usage
  error; unknown TYPE and unknown `-n`; without NAME; missing NAME is
  deny; working tree unchanged; no socket created.

#### WP5-12 Shared-server command and request pipeline

- Requirements: PK-ACC-030, -031, -032, -050; PK-MCP-002, -040, -041,
  -051, -057, -071, -077, -081; PK-PROD-004, -005; PK-INH-059. Needs
  wave 2 and WP5-13.
- Files: `server/serve.py`, `startup.py`, `pipeline.py`,
  `adapters/pin_groups.py`, `cli/main.py`, `cli/table.py`,
  `core/operations/unavailable.py`, `ontology/source/release.json`
  (the three commands leave `laterPhaseCommands`). This package owns
  every change of the CLI composition root, also the dispatch of the
  `auth` commands to `cli/auth.py`.
- Tests first: `tests/unit/server/test_startup.py` (each check alone
  and the order with two failures); `test_pipeline.py` (fakes for
  every port: the order I-39; one clock read per request; statuses of
  N-12; counters released on every exit path; the E-02 slow body
  holds a slot and times out; 413 before and during the body);
  `test_pins.py` (mcp/J8 steps 4 to 6).
  `tests/component/server/test_serve_command.py` (real process,
  temporary repository, test CA and issuer): acc/J10 steps 1 to 9;
  nothing listens after a refusal; no file created; revision in
  results; `--profile`; import warning at start; SIGTERM ends with
  code 0 and no thread remains. `test_isolation.py`: interleaved
  requests of two principals with distinct diagnostics.
  `tests/component/cli/test_auth.py` (real process): acc/J9 and
  acc/J14 through the wired commands.

### Wave 4 — conformance and closure

#### WP5-14 Negative matrix, non-disclosure, proofs, documents

- Requirements: PK-ACC-001, -010, -016; PK-SEC-001, -005, -012, -015;
  PK-MODEL-050; PK-PERF-003. Also PK-TEST-006, -007, -008.
- Files: `tests/conformance/access/**`,
  `tests/component/server/test_nondisclosure.py`, `test_timing.py`,
  `tools/perf/server_smoke.py`, `docs/reference/shared-server.md`,
  `docs/reference/shared-server-security.md`, `README.md`,
  `CHANGELOG.md`, `dev-notes/PK1-P5-shared-server-access-control.md`.
- PK-TEST-006 matrix, end to end against the real process (one test
  per cell):

  | Authenticator | Negative cases |
  |---|---|
  | `oidc` | no token; expired; not yet valid; wrong audience; wrong issuer; bad signature; HS256; `none`; no user claim; wrong groups type |
  | `x509` | untrusted; expired; not yet valid; no client usage; revoked; two CN |
  | `trusted-proxy` | headers without certificate; with a non-proxy certificate; with a valid token (token wins); proxy without user header |
  | anonymous | off: 401; on: only the granted item; on with an invalid token: 401 |
  | `local` | not accepted in `auth.authenticators` |

  | Surface | Proof |
  |---|---|
  | list | absent; counts, pages, cursors over readable items |
  | get, resources, prompts | byte-equal to missing apart from the name |
  | context | absent from entries, exclusions, pinned count |
  | briefing | absent from rules, index, kind and label counts |
  | references | unresolved, no title, labels, content |
  | counts | every count member of every result |
  | errors | no diagnostic or rejection names an unreadable item |
  | timing | `filtering.timing.measurement`; medians within 2 ms |

- Proofs: credentials private (debug-level run of the whole matrix;
  no token, certificate, or key bytes in any output); outbound
  connections (only issuer URLs); no identity stored; argument vector
  and discovery responses without credential values; stdio makes no
  confidentiality claim; ont/J7 values and inspection; content cannot
  change authentication, limits, or imports.
- Smoke (not a gate): 50 principals, corpus of P3 and P4; p50, p95,
  maximum; decision-record volume per request.
- Closure: threat model page; development note; hand over to the
  independent conformance review.

## 7. Dependency graph and integration checkpoints

```text
W0  WP5-01
W1  WP5-02  WP5-03  WP5-04  WP5-05  WP5-06      (each needs W0 only)
W2  WP5-07 (03)  WP5-08 (03)  WP5-09 (02)  WP5-10 (02)  WP5-11 (05)
W3  WP5-13 (03, 08)  then  WP5-12 (06 to 11, 13)
W4  WP5-14 (everything)
```

| Checkpoint | After | Must hold | Integration owner does |
|---|---|---|---|
| C0 | wave 0 | the gate; section 3 recorded; dependencies approved and locked; catalogs generated | decides differences of the landing check; confirms E-01 to E-03 and the hand-off; approves the dependencies |
| C1 | wave 1 | the gate; journey decisions of J1, J5, J7, J8, J15 reproduced on fakes | — |
| C2 | wave 2 | the gate; a TLS connection with each certificate of the fixture behaves as section 2.3 states; tokens of all algorithms verify | reviews the invariants I-37 to I-49 against the code |
| C3 | wave 3 | the gate; a manual session over HTTPS returns the briefing and `get_context` for two principals | merges both tracks on the phase branch, runs `tests/acceptance`, classifies failures, returns implementation defects in contract terms |
| C4 | wave 4 | the gate; evidence list of `baseline.md` section 7 | runs the acceptance loop until green; starts the conformance review |

Rollback: one commit per work package on the phase branch
(Conventional Commits). Changed files of earlier phases each have one
owning work package. No persistent state and no migration exist. The
frozen `spec/` tree is never part of a commit. A specification defect
is recorded with its reference and reported to the integration owner;
affected work stops (§7).

## 8. Agents, ownership, models

- Integration owner: the primary session. It does not implement. It
  alone sees both tracks and runs `tests/acceptance` from C3 on.
- Implementation track: one implementing agent; waves 1 and 2 are
  file-disjoint and may use sub-agents. At most three agents work at
  once across both tracks.
- Acceptance track: owns `tests/acceptance/**`, including its test
  CA, issuer, and proxy; it does not read the phase branch.
- Model class: deep reasoning for WP5-03, WP5-07, WP5-09, WP5-10,
  WP5-11, and WP5-12 (authorization, non-disclosure, token and
  certificate handling, concurrency); a cost-efficient class for the
  catalog transcription of WP5-01, fixtures, and reference pages.
- Reviewer: the designated plan reviewer before approval (§4) and the
  independent conformance reviewer after wave 4 (§8), two rounds each
  at most. The conformance review includes a security review of
  `processkit.server` and `core.access`.
- Frozen shared interfaces after C0: `core/ports.py`, `PeerFacts`,
  `ServerSettings`, the diagnostic and key catalogs, the invariants of
  section 5.

## 9. Later phases

| Later need | What exists after this cycle | What the phase adds |
|---|---|---|
| Dogfooding (P6) | a shared server, `can-i`, the reference pages | real Roles, Bindings, operator files |
| Release (P8) | dependency rows, smoke script, threat model | build gate, signing, reference-host measurement of PK-PERF-003, platform matrix (Python 3.12 and 3.13, OpenSSL 3.0 and 3.5, macOS) |

## 10. Risks

| # | Risk | Consequence | Mitigation |
|---|---|---|---|
| R-01 | P3 or P4 code differs from section 3 (access set not threaded through every read; endpoint bound to stdio state) | rework in WP5-07 and WP5-12 | landing check first; ports frozen only at C0 |
| R-02 | A read path bypasses the access set | disclosure | one test per row of section 4.9; the comparison with the reduced repository over every tool (I-40); architecture rule that only `core.serving` reads `snapshot.items` for results; security review |
| R-03 | Bundle membership on Python 3.12 depends on a private method of the TLS object | wrong or missing attribution when `x509` and `trusted-proxy` are both listed | isolated in one function with a start-up self-test; if the method is missing and both authenticators are listed with different bundles, start fails with `access.file-unusable`; owner decides at C0 whether the shared server requires Python 3.13 |
| R-04 | OpenSSL verification codes or messages differ between versions | wrong `reason`, or a handshake accepted that should fail | the component tests assert behavior, not messages, on both tested versions; unknown codes map to `untrusted` and always fail |
| R-05 | `PyJWT` behavior changes (exception types, key binding) | a rejection becomes an internal error or an acceptance | every library exception is a rejection; component tests per algorithm and per negative case run on the locked version; upgrades rerun them |
| R-06 | One record per item and verb | large log volume and slow `get_context` and `initialize` on big repositories | one buffered write per request; volume measured in the smoke run and reported; no reduction without a specification change |
| R-07 | Access set computed over the whole repository on every request | latency against PK-PERF-002 and -003 | rule base built once per snapshot; evaluation is linear in items times grants; measured at C4; a memo keyed by snapshot, principal, and validity interval is an option that keeps the observable behavior |
| R-08 | The 2 ms timing bound on a loaded host | flaky gate | medians over 1000 pairs as specified; the test reruns once (execution budget) and reports numbers |
| R-09 | Thread per connection with 4096 connections | memory | bounded by the key's ceiling; stack size set for connection threads; measured in the smoke run |
| R-10 | `/healthz` is unauthenticated | load without limit accounting | bounded by transport limits; the probe is metadata only (P3 N-17) |
| R-11 | Trust of the issuer certificate depends on the host store (E-03) | start fails in a minimal container | documented; `SSL_CERT_FILE`; proposed key for v2 |
| R-12 | A compiled dependency | installation fails on a platform without a wheel | release targets have wheels; recorded for the P8 platform matrix |
| R-13 | A revocation list is read only at start | a revoked certificate is accepted until restart | documented; operators are told to use short-lived certificates (PK-ACC-014) |
| R-14 | Changes to P2, P3, and P4 files (`engine.py`, `serving/*`, `ports.py`, `cli/*`) | earlier tests break | their tests are part of the gate; one owner per changed file |
| R-15 | Residual disclosure of N-17 | existence of a referenced item can be inferred | recorded in the threat model; needs a specification change to close |

## 11. Unknowns

- Every row of section 3 that concerns P3 and P4 until their code is
  on the branch.
- Owner decisions on E-01 to E-03, on the three dependencies, on the
  hand-off table, and on R-03.
- The lower version bounds of the three dependencies: the advisory
  history was not checked against a database in this session; WP5-01
  does it.
- Whether MCP clients in use accept a plain JSON response to every
  POST and send `Content-Type: application/json` (N-11); checked with
  the SDK client in WP5-12.
- Whether the differences between protocol versions `2025-06-18` and
  `2025-11-25` affect the stateless HTTP transport (the version
  header, the authorization metadata); checked against the published
  revisions in WP5-05.
- Behavior of `get_verified_chain` with cross-signed or incomplete
  chains; WP5-10 tests an intermediate CA in a bundle and one sent by
  the client.
- macOS: the TLS library version of the supported Python builds and
  its verification codes; evidence is P8.
