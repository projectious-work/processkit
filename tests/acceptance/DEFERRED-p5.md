# Deferred acceptance coverage — PK1-P5 (shared server and access control)

Scope of this track: `docs/specs/access-control/v1` (the shared server
`processkit mcp serve --http --listen ADDRESS [--profile NAME]...`,
operator configuration, TLS, the authenticators `local`, `oidc`, `x509`,
and `trusted-proxy`, Roles and `grants-role` Bindings, deny-by-default
authorization of every read, access log records, rejection shapes, the
health endpoint, `processkit auth whoami` and `auth can-i`), the
shared-server part of `docs/specs/security/v1` (PK-SEC-013, -014, -016, -023 to
-027, -029 and journeys 6, 7, and 9), and the requirements earlier phases
handed over because they need the shared server or a second principal
(`ontology@v1` PK-MODEL-050 and J7; `mcp-context-serving@v1` PK-MCP-045,
-054, -057, -091, journeys 6, 8 steps 4 to 6, 10 step 2, 11, and 12;
`inheritance@v1` PK-INH-060, the P5 parts of PK-INH-030, -031, -059, -061,
and journey 8 steps 1 to 4; `docs/v1` PK-TEST-006). Tests are in
`tests/acceptance/access/`; helpers in `tests/acceptance/helpers_access.py`.

Every requirement and journey step of `access-control@v1`, and every
handed-over ID, that these tests do not verify or verify only in part has
a row here. Every other requirement of `access-control@v1` is named by at
least one `@pytest.mark.req` marker.

Reasons: **P8** = owned by roadmap phase PK1-P8 (release evidence);
**component** = not black-box observable, or the specification assigns it
to component tests; **harness** = observable, but needs a capability the
black-box harness lacks (observed outbound connections, a hook that slows
a request); **ambiguous** = the contract does not fix the observable (see
the final report of this cycle).

All identity infrastructure is synthetic and local: a certificate
authority, certificates, and revocation lists made with `openssl` in a
temporary directory; an OpenID Connect issuer (discovery and JWKS over
HTTPS on 127.0.0.1) inside the test process; servers on 127.0.0.1 with
free ports. No test uses an external network. The server process trusts
the issuer's certificate through `SSL_CERT_FILE`.
`tests/acceptance/access/test_acc_harness_selftest.py` checks this
infrastructure against throwaway fake servers and needs no processkit.

## Requirements not tested

| ID | Reason | Note |
|---|---|---|
| PK-ACC-017 | component | The principal as an input of every application operation; adapters decide nothing (journeys.md, "Verified by component tests only"). |
| PK-PERF-003 | P8 | 50 concurrent principals on the reference host (`mcp-context-serving@v1` journey 12). |

## Requirements tested in part

| ID | Not tested | Reason |
|---|---|---|
| PK-ACC-001 | that no output or documentation presents access rules as a confidentiality control | component (inspection); tested: stdio and the CLI serve every item whatever the Roles and Bindings say, and write no decision record |
| PK-ACC-010 | "shall not issue, sign, or rotate credentials" | component; tested: nothing about users, groups, tokens, or certificates is stored in the working copy, the cache, or the home directory |
| PK-ACC-013 | full conformance with the MCP authorization specification | component; tested: issuer, audience, signature, expiry, not-before, RFC 9728 metadata, and the `WWW-Authenticate` challenge |
| PK-ACC-016, PK-ACC-047, PK-SEC-005 | outbound connections other than those the test issuer receives; "without network access" for `auth can-i` | harness: connections are not observed; tested: the issuer receives only discovery and key requests without a caller's token, and no credential appears in any response, log record, or stored file |
| PK-ACC-022, PK-ACC-045 | that every tool and command declares its verb and kinds | component (registry test); tested: the verbs of `list`, `get`, `explain`, `get_context`, `resources/list`, `resources/read`, the briefing index and rules, reference resolution, and the health resource |
| PK-ACC-032 | certificate requests over the network | harness; tested: no key or certificate material appears in the repository or the home directory, and the issuer receives no request before TLS is configured |
| PK-ACC-033, PK-ACC-051 | `limits.principal-concurrent-requests` | harness: needs two requests of one principal in progress at once; the contract defines no black-box way to make a request slow (journey J11). Tested: both rate limits, `Retry-After`, the log record, the principal identity, rejected and unauthenticated requests not counted |
| PK-ACC-036 | key refresh for an unknown key ID ("at most once per 60 seconds", "a failed refresh keeps the previous keys"); RS384, RS512, PS384, PS512, ES384; the exact 60-second boundary | ambiguous (whether the start-up fetch counts toward the 60 seconds), and slow; tested: RS256, PS256, ES256 accepted; `none` and HS256 rejected; 30 seconds inside and 120 seconds outside the skew |
| PK-ACC-043 | "shall read the clock once" | component; tested: its effect on Binding validity and on the cache key |
| PK-ACC-044 | the digest computation | component (journeys.md); tested: equal access sets give equal cache keys and byte-identical results, a changed access set changes the cache key |
| PK-ACC-050 | the order of every pair of checks | tested: the documented order for adjacent checks (TLS before authenticator, missing key before permissions, permissions before unusable file, unusable file before OIDC), and each code with its exit code |
| PK-ACC-053 | the record count for `get_context`, the briefing, `resources/list`, and `prompts/list` | ambiguous ("candidate item" is not defined per operation); tested: exactly one record for `get`, one per Standard for `list`, at least one per Standard for `get_context` |
| PK-ACC-055 | the RFC 9728 path for audiences with another path | tested for the audience `https://pk.test/mcp` |
| PK-ACC-018 | TeamMember items | tested for an Actor item and for a Binding subject `Actor/alice` |
| PK-SEC-013, PK-SEC-014 | each supported MCP protocol version separately | the client sends `2025-11-25`; the rules of PK-SEC-023 and PK-SEC-024 are version-independent |
| PK-SEC-025 | a connection that never sends a byte | ambiguous: `transport.header-timeout-seconds` counts "from connection", but security journey 9 holds two idle connections open and expects an idle kept-alive connection to close without a rejection record; tested: half a header block, the idle close, 431, 503 |
| PK-SEC-015 | the argument vectors of the server process and its children | harness; tested: discovery responses carry no credential |
| PK-MCP-002 | that the shared server is the only network transport | component; tested in PK1-P3: the stdio server holds no socket |
| PK-MCP-040, PK-MCP-081 | `mcp.max-concurrent-requests` (HTTP 503) and `mcp.request-timeout-seconds` (-32001) | harness: needs the test hook that slows assembly (`mcp-context-serving@v1` journey 11); tested: HTTP 413 for an oversized request, the unknown tool, the order after authentication |
| PK-MCP-088 | variant (c), the working copy removed after start | tested for healthy, degraded, and blocked (variants a, d, b) |
| PK-INH-061 | "only the import of the access rules of the repository that marked it" along a chain of three repositories | not part of journey 8; tested: the import of the marking repository, and an import that names another entry |
| PK-MODEL-050 | "no other setting or field hides items" (ontology J7 step 3) | component (inspection); tested: steps 1 and 2 |
| PK-TEST-006 | - | every listed negative case is tested, including the timing bound of `interfaces.yaml` (`filtering.timing`) |

## Journey steps not tested

| Journey step | Reason |
|---|---|
| access-control/J2: the `fields.reason` of each rejection | ambiguous: the journey requires "a `fields.reason`"; the mapping from case to reason is not stated. Tested: one record per rejection with a reason of the listed set |
| access-control/J6: "`get_context` ... omit the forbidden items" for the bare name `fin-std` at level 1 | interim reading, pending access-control@v2 / mcp-context-serving@v2: the reference text `Standard/finance/fin-std` of the readable `eng-std` is its own content (PK-ACC-024 withholds the target's title, labels, and content); the test asserts that the name occurs only inside that reference text |
| access-control/J6 and J15: `resources/list` "contain `eng-std` and `fin-std` only" | interim reading, pending access-control@v2 / mcp-context-serving@v2: `processkit:health` is an entry of `resources/list` for every authenticated principal, at an unspecified position; the tests compare the item resources with the items the principal may list and allow at most one `processkit:health` entry |
| access-control/J7: where the Actor item is stored | ambiguous: Actor is an instance concept without a storage location; the test writes `context/ontology/actors/alice.json` and asserts only that nothing is granted |
| access-control/J8: the waiting times (two minutes, 30 seconds, one minute) | shortened to 14, 3, and 8 seconds; the order of events is the journey's |
| access-control/J10 step 7: "inspect the network for certificate requests" | harness |
| access-control/J11: `limits.principal-concurrent-requests = 1` with two concurrent slow requests | harness (see PK-ACC-051) |
| access-control/J11: the project configuration "fails with `cli.config-unknown-key`" | interim reading: `cli.config-forbidden-key` is asserted (security@v1 PK-SEC-019) |
| access-control/J12: outbound connections other than to the test issuer | harness |
| access-control/J13: `processkit mcp serve --help` and the claim that no output presents access rules as a confidentiality control | component (inspection) |
| ontology/J7 step 3 | component (inspection) |
| mcp-context-serving/J10 step 2 for variant (c) | see PK-MCP-088 |
| mcp-context-serving/J11 step 1: the slowed request and three concurrent slowed requests | harness (test hook) |
| mcp-context-serving/J11 step 3 | tested in PK1-P3 (`[mcp]` in `processkit.toml`, `mcp.max-request-bytes = 0`) |
| mcp-context-serving/J12 | P8 |
| inheritance/J8 steps 5 to 7 | tested in PK1-P4 |
| security/J5 step 2 | harness (argument vectors of child processes) |
| security/J9 step 3 with `transport.header-timeout-seconds = 2` | the test uses 60 seconds for this step, so that the two idle connections stay open (see PK-SEC-025) |
