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

Cache and memo inventory (review F-07):

| State | Where | Key | Class |
|---|---|---|---|
| result cache | `core/serving/cache.py` | cache key (release, tool, arguments with pinned profiles, generation, access-set digest) and source digest | keyed by digest and pins |
| served snapshot | `core/serving/snapshot.py` `SnapshotManager` | stamps of the inputs | principal-independent |
| file and Git answers | `RecordingFileSystem`, `FrozenGit` | path, method | principal-independent (file content, not a projection) |
| release data, schemas, kind table of the release | `Services` | none | principal-independent |
| upstream cache | `adapters/upstream_cache_fs.py` | source, commit | principal-independent |
| rule base (new) | `adapters/access_rules.py` | identity of the served item list | principal-independent |
| reduced kind table and registry (new) | `core/operations/common.py` | names of the readable OntologyExtensions | principal-independent key; equal sets give equal tables |
| issuer keys (new) | `adapters/oidc_http.py` | none | no caller data |
| parsed signing keys (new) | `adapters/jwt_pyjwt.py` | the JWK | no caller data |
| limiter windows (new) | `server/limits.py` | authenticator and user | per principal by design |

No cache stores a principal-dependent projection under a key without
the digest. The projections of N-17, N-18, N-19 and the health code
are computed per request after every cache without the digest; the
two cached tools (`list`, `get_context`) key by the digest and pins.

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
