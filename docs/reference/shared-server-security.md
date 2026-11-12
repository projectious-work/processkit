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
| Rate and concurrency limits | per principal (authenticator and user) and per server in sliding 60-second windows; concurrency per principal and per server; header size, header timeout, idle timeout, connection count; request size and time; every bound has a ceiling and none can be switched off; limits come from the operator file only |
| Tenant boundaries | one server serves one working copy; principals are separated by the access set; upstream rules count only when the operator imports an entry below an upstream that the served repository declares; a restricted inherited item needs an allow from both rule sets |
| Credential handling | bearer tokens only in the `Authorization` header (`access_token` in a URL is refused); tokens, certificates, and keys are never logged, returned, stored, or sent on; rejection bodies are constants; library exception texts never leave the adapters; the private key file must be owner-only; no credential on a command line |
| Audit | one `access.decision` record per item and verb a request decides, with principal, authenticator, outcome, and granting Binding, written whatever the log level is, before the response is released; a record that cannot be written fails the request; `access.impersonation` records for `auth can-i` |
| Deployment | the server is read-only: it writes log records and nothing else, creates no key or certificate, and holds identities, keys, and counters in memory only; the only outbound connections go to the issuer's discovery document and key set, without redirects or proxies |
| Revocation | `auth.x509.revocation-list` applies to every client certificate and must hold a list for every CA of the bundles; it is read at start, so a new list needs a restart; short-lived certificates are recommended; a Binding ends at its `validity.until` without a restart; a token ends at its expiry (60 seconds of skew) |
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

A blocked server (for example an upstream that is not fetched) shows
a non-local principal the reason without any finding that names an
item or the operator configuration. A draft with `spec.overrides` is
resolved against its upstream target only when the principal may get
that target; otherwise the answer is the one for a target that does
not exist. `validate` and the health resource filter by the access
set without writing decision records (baseline N-38): they return
nothing of a stored item.

## Residual risks, accepted or open for the owner

| Residual | Why it remains | Proposed change |
|---|---|---|
| A referring item stays valid when its target is forbidden and becomes invalid when the target is missing, so a reader of the referring item can infer that the target exists (baseline N-17) | PK-ACC-024 fixes the result | `access-control@v2` |
| `generation`, cache keys, and cursor staleness change when unreadable content changes (review F-10, N-34) | the frozen generation formula covers every served item | `mcp-context-serving@v2` |
| `GET /healthz` and `processkit:health` report the state of the whole served set; an invalid unreadable item makes them `degraded` | PK-MCP-088 requires one state | `mcp-context-serving@v2` |
| `revision.uncommitted` is true when any served item is uncommitted | revision object of `cli@v1` | — |
| An OntologyExtension a principal may read carries a duplicate-name finding when an unreadable extension defines the same name | validity is not principal-dependent | — |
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
- When one CA is in both bundles and `x509` precedes `trusted-proxy`,
  a proxy connection is accepted as the proxy certificate's own
  identity; the server logs `access.proxy-bundle-shared` at start.
  List `trusted-proxy` first, or use separate CAs (different bundles
  need Python 3.13 or later).
- The proxy must remove `X-Remote-User` and `X-Remote-Group` (or the
  configured names) from requests of its clients.
- TLS 1.2 clients cannot connect: session-ID resumption would skip
  the verification of the client certificate.
- Raise the per-principal limits for load tests; the defaults allow
  600 requests of one principal per minute.
