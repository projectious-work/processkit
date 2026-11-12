# PK1-P5 — plan amendments after review (plan revision 2)

Integration owner: the primary session. Designated plan reviewer: Claude
Opus 5.5 (`claude-opus-5-5`, Anthropic), a separate agent without the
author's reasoning. Review: `plan-review.md`, verdict "approve with
amendments", 1 round.

This file amends `plan.md`, `baseline.md`, and `traceability.md`; where
it disagrees with them, this file governs. Findings F-02 to F-28 of
`plan-review.md` are accepted with the amendment stated there, including
the new items N-31 to N-37. The points that change behavior most:

| Finding | Amendment |
|---|---|
| F-02 | No session tickets, no renegotiation; the leaf certificate's validity is checked against the request time on every request, also on proxy connections. |
| F-03 | On HTTP, `notifications/cancelled` has no effect across principals; no endpoint state is shared through client ids; a JSON array body is rejected; a method without an operation declaration fails closed. |
| F-04 | The non-disclosure oracle is defined (reduced repository, masked members) and a mask-free differential oracle is added. |
| F-05 (N-32) | For a non-local principal, a namespace it cannot see behaves exactly like a nonexistent one. |
| F-06 (N-33) | The `can-i` decision record carries the impersonated user with authenticator `local` and the invoking principal as impersonator. |
| F-07 | Every cache is principal-independent or keyed by the access-set digest and pins; the shared server wires only the rule-based policy. |
| F-08 | The PK-TEST-006 matrix gains the listed surfaces and authentication negatives. |
| F-09 | The revocation list applies to every client certificate, also with only `trusted-proxy` listed; a CA without a list fails start-up. |
| F-10 (N-34) | Health reports the global state; for non-local principals the `content` check carries a code only from readable items. The generation formula stays as frozen (recorded residual). |
| F-11 | A delta plan review is requested if the landing check differs in A5-01 to A5-10 or in the cache inventory. |

## Blocked on owner decisions (F-01)

PK1-P5 implementation does not start before the owner decides:

1. the three runtime dependencies `h11`, `pyjwt`, `cryptography`, as
   plain dependencies or as an optional extra `processkit[server]`;
2. the interim readings below;
3. R-03: for Python 3.12, the private `ssl` call behind feature
   detection, Python 3.13 required when `x509` and `trusted-proxy` use
   different bundles, or the `cryptography` client verifier;
4. the hand-off of rows from specifications the roadmap does not list
   for PK1-P5;
5. the residual non-disclosure limits (N-17, N-34).

| Item | Interim reading | Proposed specification change |
|---|---|---|
| E-01 | A limit key in `processkit.toml` is `cli.config-forbidden-key` (PK-SEC-019). | `access-control@v2`, `mcp-context-serving@v2`: correct journey 11 and `reused_codes`. |
| E-02 | No test hook in the product; a request is in progress from the end of its head until its response, so a slow body holds a slot and reaches -32001. | Both specifications: define how journeys make a request slow. |
| E-03 | The issuer's HTTPS uses the platform trust store, honouring `SSL_CERT_FILE` and `SSL_CERT_DIR`. | `access-control@v2`: operator key `auth.oidc.ca-bundle`. |

## Provisional defaults of the integration owner (2026-11-12)

The owner asked for every roadmap item up to the beta to be implemented
and has not yet answered the decisions above. So that work continues on
a local, unpushed branch, the integration owner chose the options that
commit the product least. Each is reversible and stays open for the
owner; none is an owner approval.

| Decision | Provisional default | Why this option |
|---|---|---|
| Dependencies | `h11`, `pyjwt`, `cryptography` as the optional extra `processkit[server]`; the base install keeps `jsonschema` and `pyyaml` only. `mcp serve --http` without the extra fails at start with an environment diagnostic that names the extra. | The CLI and stdio users get no new dependency. |
| R-03 (Python 3.12) | No private `ssl` API. On Python 3.13 or later the public `get_verified_chain()` is used. On 3.12, a configuration that lists `x509` and `trusted-proxy` with different bundles is refused at start with a diagnostic; every other configuration works. | No reliance on interpreter internals in a security path. |
| E-01, E-02, E-03 | The interim readings above. | Best supported by the contract hierarchy. |
| Residual disclosure (N-17, N-34) | Recorded as residual limits in the threat model page. | The frozen formulas stay unchanged. |
| Hand-off rows | Implemented as listed in `traceability.md`. | Otherwise requirements would be lost between phases. |
