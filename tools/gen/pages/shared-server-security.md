<!-- Copied by tools/generate.py from tools/gen/pages/shared-server-security.md; edit the source. -->

# Shared server: security model

Threat model of `processkit mcp serve --http` (company security
standard, "Security model"; agent-native interfaces standard,
"Transport and deployment"). Interface facts: [shared-server.md](shared-server.md).
The stdio transport is a local transport without a confidentiality
claim; none of its assumptions is exposed on a socket.

## Assets, actors, trust boundaries

| Asset | Why it matters |
|---|---|
| served content a caller may not read | confidentiality between principals of one server |
| integrity of served content | agents treat it as instructions |
| callers' credentials (tokens, client certificate keys) | reuse against other services |
| the server's TLS private key | impersonation of the server |
| availability | agents depend on the briefing and on `get_context` |

Actors: the operator (trusted: writes the operator file, owns the
host); repository authors (trusted for content through Git review,
not for server configuration); authenticated principals (trusted for
nothing beyond their grants); anonymous network peers (untrusted);
the OIDC issuer and the certificate authorities (trusted for identity
only); an authenticating reverse proxy (trusted for the identity
headers it sets, when configured).

Trust boundaries: network to listener (TLS); request to principal
(authenticator chain); principal to content (access set); repository
content to server behavior (content is data); server to issuer (one
outbound HTTPS path).

## Controls

| Topic | Control |
|---|---|
| Identities | consumed, never managed: `oidc`, `x509`, `trusted-proxy`, optional anonymous principal; one principal per request, from the request and its connection only; no tool argument, header, session, environment variable, or repository item changes it |
| Authorization | deny by default; additive Roles bound by `grants-role` Bindings scoped to Containers; one access set per request; every read surface filters before order, count, and page; `get` looks the key up in the access set first, so missing and forbidden take one path; the shared server can only wire the rule policy |
| TLS | TLS 1.3 only, operator-supplied certificate and key, no plain listener, no redirect; a client certificate is requested only while `x509` or `trusted-proxy` is listed, and verified by OpenSSL (chain, validity, purpose, revocation); trust anchors for client certificates come from `auth.x509.ca-bundle` and `auth.trusted-proxy.ca-bundle` only: the revocation-list file must hold revocation lists and nothing else, and the server starts only when the TLS context trusts exactly the certificates of the listed bundles; no session tickets, no renegotiation, no compression; certificate validity checked again on every request |
| Origins | a request with an `Origin` that is not listed in `transport.allowed-origins` is refused before authentication; no CORS headers are ever sent |
| Request isolation | stateless transport: no sessions, `Mcp-Session-Id` refused; no state keyed by a client-chosen JSON-RPC id; a cancellation notification has no effect; one frozen request context per request; caches keyed by the access-set digest and the pinned profiles |
| Rate and concurrency limits | per principal (authenticator and user) and per server in sliding 60-second windows; concurrency per principal and per server; header size, header timeout, idle timeout, connection count; request size and time; every bound has a ceiling and none can be switched off; limits come from the operator file only; memory per served state is bounded as well: the result cache (256 entries, 64 MiB) and the cache of principal views (64 views, 200 000 items in all, rebuilt on demand) |
| Tenant boundaries | one server serves one working copy; principals are separated by the access set; upstream rules count only when the operator imports an entry below an upstream that the served repository declares; a restricted inherited item needs an allow from both rule sets |
| Credential handling | bearer tokens only in the `Authorization` header (`access_token` in a URL is refused); tokens, certificates, and keys are never logged, returned, stored, or sent on; rejection bodies are constants; library exception texts never leave the adapters; the private key file must be owner-only; no credential on a command line |
| Audit | one `access.decision` record per item and verb a request decides, with principal, authenticator, outcome, and granting Binding, written whatever the log level is, before the response is released; a record that cannot be written fails the request; `access.impersonation` records for `auth can-i` |
| Deployment | the server is read-only: it writes log records and nothing else, creates no key or certificate, and holds identities, keys, and counters in memory only; the only outbound connections go to the issuer's discovery document and key set, without redirects or proxies |
| Revocation | `auth.x509.revocation-list` applies to every certificate of a client's chain, intermediates included, and must hold exactly one full, current list for every CA of the bundles and for every intermediate CA that clients send; a file with a delta list or with more than one list for one CA is refused at start (`access.file-unusable`), because the TLS library applies one full list per CA and a revocation in another list would be ignored; a chain with a CA without a list is refused (`access.certificate-rejected` with the cause `revocation-list-missing`, a list past its next update with `revocation-list-expired`); it is read at start, so a new list needs a restart; short-lived certificates are recommended; a Binding ends at its `validity.until` without a restart; a token ends at its expiry (60 seconds of skew) |
| Recovery | server key or certificate rotation: replace the files and restart; issuer key rotation: automatic through the refresh on an unknown key ID; compromised principal: remove or end its Binding in the repository (effective with the next served revision), revoke its certificate and restart, or disable it at the issuer; suspected disclosure: the decision log names every item and verb each principal was allowed |

## STRIDE

| Threat | Example | Control | Tests |
|---|---|---|---|
| Spoofing | a CA certificate inside the revocation-list file | the file is refused at start; the count of trusted certificates is compared with the bundles | `test_tls.py`, `test_startup.py`, `test_serve_modes.py` |
| Spoofing | forged token; algorithm confusion; token of another issuer or audience; client certificate of another CA; identity headers sent directly | signature verification by PyJWT and `cryptography` under an allow-list with key type checks; claim checks with the request time; OpenSSL chain verification; header removal on every connection that is no configured proxy | `test_jwt_verifier.py`, `test_oidc_claims.py`, `test_tls.py`, `test_chain.py`, `test_serve_process.py` |
| Tampering | request smuggling behind a proxy; oversized or malformed requests | `h11` parser plus refusal of both length headers, repeated `Content-Length`, other transfer codings, bare line feeds, folded lines; no pipelining; exact size limits | `test_http11.py` |
| Repudiation | a caller denies a read | decision records per item and verb with the correlation ID of the request | `test_records.py` |
| Information disclosure | counts, cursors, order, diagnostics, error texts, kind names, namespaces, references, health, timing, logs | section "Non-disclosure" below | `test_enforcement.py`, `test_serve_conformance.py` |
| Denial of service | slow headers, slow bodies, many connections, unknown key IDs, large tokens, a flood of health requests, a slow issuer | absolute deadlines, connection limit with bounded overflow handshakes, per-principal and server limits, one key refresh per 60 seconds without waiting callers, bounded key set and token size; concurrent `GET /healthz` requests share one change check, so they add at most one check at a time and still report the state of the working copy at the time of the request; one absolute deadline for each issuer response, headers included | `test_http11.py`, `test_limits.py`, `test_oidc_http.py`, `test_serve_modes.py` |
| Elevation of privilege | content that grants itself access; an upstream that adds rules; an invalid Role or Binding; impersonation | content has no authority over configuration; rule sources are admitted by the operator only; invalid access content grants nothing; impersonation is an operator-granted privilege of `auth can-i` and never changes a served request | `test_evaluate.py`, `test_sources.py`, `test_auth_commands.py` |

## OWASP Top 10 (2021) for the HTTP interface

| Category | Position |
|---|---|
| A01 Broken access control | deny by default; one enforcement point per read surface; differential non-disclosure tests; no write operation exists |
| A02 Cryptographic failures | TLS 1.3 only; HSTS; no own cryptography; RSA keys under 2048 bits and symmetric keys never verify a token |
| A03 Injection | no query language, no shell, no template evaluation; selectors are parsed by a bounded grammar; log fields pass the redactor |
| A04 Insecure design | this model; fixed check order; fail closed on every exception in authentication, authorization, and audit |
| A05 Security misconfiguration | start-up refuses missing TLS, missing authenticators, readable key files, unusable files, ambiguous bundles, incomplete revocation lists; `*` and `null` origins are invalid values |
| A06 Vulnerable components | three direct dependencies in an optional extra, pinned with digests, lower bounds without known advisories (`docs/dependencies.md`) |
| A07 Identification and authentication failures | no passwords, no sessions, no credential in URLs; every request authenticated; an invalid credential is never served as anonymous |
| A08 Software and data integrity failures | served content comes from one Git working copy and locked upstreams; release signing is PK1-P8 |
| A09 Logging and monitoring failures | rejection, limit, and decision records with correlation IDs; no secret in any record |
| A10 Server-side request forgery | the only outbound requests go to the configured issuer and its `jwks_uri`, `https` only, no redirect, no proxy, bounded size and time; no URL from a request or from content is ever fetched |

## Non-disclosure

For a non-local principal every byte of a response is a function of
the items it may read, the request, and release data, with the
residuals listed below. Enforced and tested per surface: list pages,
counts, and cursors; `get`, `explain`, resources, and prompts (missing
equals forbidden); `get_context` entries, exclusions, and the pinned
count; the briefing with its kind and label summaries; references
(unresolved, nothing of the target); diagnostics (reduced when they
name another file or item; findings of the resolution that name an
item or the operator configuration are not shown); kind names and
ontology entries of OntologyExtensions the principal may not get;
namespaces (an unreadable one behaves like a missing one); drafts of
`validate` (checked against readable items only, after the
resolution); cursors (bound to the access-set digest); the health
resource (no code from an unreadable item); rejection bodies
(constants). The oracle of the tests compares results of two
repositories that differ only in unreadable items, apart from the
generation, the cache key, and the cursor string.

The server validates, for each access set, the items that set may
read (with `get` or `list`) among themselves, and serves a non-local
principal from that view. Every rule that judges one item by another
therefore sees readable items only, and only a defect of an item's
own file (wrong location, missing envelope member) keeps an item
from having an access row; whether its kind is known, its name is
taken, or its namespace exists is decided inside the view: duplicate names, duplicate
Containers, Container parents and cycles, names, kinds, and
namespaces of OntologyExtensions and the kind table they give,
relation cardinality, catalogued upstreams of an MCPServer, and
supersession of DecisionRecords. An item that is not readable is
treated as missing, with two exceptions that keep existence only and
never a field: a typed reference of a stored item to an existing
item resolves (residual N-17), and the Container of a readable item
is a known namespace. `revision.uncommitted` and the mark in the
briefing are those of the readable items and the two root files, the
same in every tool. `tests/unit/serving/test_cross_item_rules.py`
holds one differential case per rule.

A blocked server (for example an upstream that is not fetched) shows
a non-local principal the reason without any finding that names an
item or the operator configuration. A draft with `spec.overrides` is
resolved against its upstream target only when the principal may get
that target; otherwise the answer is the one for a target that does
not exist. `validate` and the health resource filter by the access
set without writing decision records (baseline N-38): they return
nothing of a stored item.

## Residual risks, all open for the owner

The product owner has accepted none of the residuals below. Every row
is behavior as built and waits for the owner's decision: to accept it
for a release, or to change it through the proposed specification
version. The rows marked OPEN name findings of the independent
verification; the unmarked rows are open in the same way.

| Residual | Why it remains | Proposed change |
|---|---|---|
| A referring item stays valid when its target is forbidden and becomes invalid when the target is missing, so a reader of the referring item can infer that the target exists (baseline N-17) | PK-ACC-024 fixes the result | `access-control@v2` |
| `generation`, cache keys, and cursor staleness change when unreadable content changes (review F-10, N-34) | the frozen generation formula covers every served item | `mcp-context-serving@v2` |
| `GET /healthz` and `processkit:health` report the state of the whole served set; an invalid unreadable item makes them `degraded` | PK-MCP-088 requires one state | `mcp-context-serving@v2` |
| OPEN FOR THE OWNER (verification round 2). Access itself depends on Containers, Roles, and Bindings a principal cannot read: the rule base and the Container tree are those of the whole served set (PK-ACC-021). For example a Container cycle through an unreadable Container, or an invalid unreadable Binding or Role, changes the scope or the grants of a principal, which it can observe as items that appear or disappear | inherent to PK-ACC-021: rules are operator content and are evaluated over the whole repository | `access-control@v2`: state it as accepted, or define what a principal may infer about the rule base |
| Two files with one identity of which a principal may read only one: it is served the file it may read; the access-set digest is that of the identity rows and does not show the difference, so results of such an access set are not cached | `access_set.digest` of `access-control@v1` is frozen | `access-control@v2`: decide per file, or state the rule |
| An item a principal may `list` but not `get` takes part in the validation of its view, so a finding of an item it may `get` can depend on a field of an item it may only `list` | `access-control@v1` does not say which verb makes an item a peer in validation; `list` shows the item's validity already | `access-control@v2` |
| OPEN OWNER DECISION (verification V-08). Observed: when one CA is in both bundles, a certificate of a configured proxy is also an `x509` credential. With `x509` first it is always served as the certificate's own subject; with `trusted-proxy` first it is served as that subject whenever its identity headers are missing or invalid, because the chain falls through to the next authenticator. Risk: a proxy that fails to set the headers, or a request that makes them invalid, is served with the proxy certificate's own access instead of being refused. The server only warns at start (`access.proxy-bundle-shared`) | PK-ACC-035: the first authenticator that accepts defines the principal; PK-ACC-039 | `access-control@v2`: reject a proxy connection without valid identity headers instead of falling through, or refuse a CA shared by both bundles |
| OPEN OWNER DECISION (verification V-09). Observed: an OIDC claim, a proxy header, or a certificate CN or O may assert a user or group that starts with `system:`, for example the user `system:anonymous` or the group `system:unauthenticated`; the principal keeps the authenticator that accepted it. Risk: a Binding written for `system:unauthenticated` or `system:anonymous` also matches an authenticated caller whose issuer, proxy, or CA asserts that name, and decision records show the name with another authenticator | `access-control@v1` reserves no prefix (PK-ACC-012, PK-ACC-037, `binding_match`) | `access-control@v2`: reserve the prefix `system:` for the server |
| A request of an access set whose view was dropped validates its items again (about the cost of one validation of the readable items; the loaded and resolved files are shared by all views of a served state) | the view cache is bounded: 64 views and 200 000 items in all views together, of the current served state only | — |
| `jwks_uri` may be on another origin than the issuer | OpenID Connect discovery; bounded to `https`, no redirect, what the issuer names | — |
| The issuer's certificate is trusted through the process environment (`SSL_CERT_FILE`) (interim reading E-03) | no operator key names a bundle | `access-control@v2`: `auth.oidc.ca-bundle` |
| A revocation list is read at start | no reload in v1 | — |
| Response time depends on the size of the readable result | only missing versus forbidden `get` is bounded (2 ms) | — |
| Decision records name items a principal was denied | the log is operator data; protect it like the repository | — |

## Operator notes

- A client certificate without an extended key usage extension is
  refused, although RFC 5280 treats absence as any usage.
- `auth.x509.revocation-list` must hold `X509 CRL` blocks only. A
  file that concatenates CA certificates with their lists is refused:
  the TLS library would trust those certificates.
- CA bundles must hold self-signed roots; a bundle with only an
  intermediate trusts nothing. Clients send their intermediates.
- When one CA is in both bundles, a proxy's certificate is also
  accepted by `x509` as the certificate's own identity: always when
  `x509` precedes `trusted-proxy`, and otherwise when the identity
  headers are missing or invalid. The server logs
  `access.proxy-bundle-shared` at start in both orders. Use separate
  CAs (different bundles need Python 3.13 or later), and give a
  proxy certificate's own subject no Binding.
- Every intermediate CA that clients send needs a current list in
  `auth.x509.revocation-list`; without it their certificates are
  refused. Give one full list for each CA: a delta list, or a second
  list of a CA, refuses the start.
- A certificate's CN is the user and each O a group, within the
  bounds of an identifier (1 to 256 characters). A CN outside them,
  or none, is answered with HTTP 401. What the certificate library
  finds unusual in a verified certificate (a long attribute, a
  three-letter country, a serial number that is not positive)
  decides nothing and is not logged.
- Names that start with `system:` are not reserved: do not let the
  issuer, the proxy, or the client CA assert them, and write
  Bindings for `system:unauthenticated` knowing that.
- The proxy must remove `X-Remote-User` and `X-Remote-Group` (or the
  configured names) from requests of its clients.
- TLS 1.2 clients cannot connect: session-ID resumption would skip
  the verification of the client certificate.
- Raise the per-principal limits for load tests; the defaults allow
  600 requests of one principal per minute.
