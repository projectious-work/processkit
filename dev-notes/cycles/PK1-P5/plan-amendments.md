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

## Verification, corrections, and closure state (2026-11-12)

Reviews: the delta plan review (`plan-review-delta.md`, DR-01 to DR-11,
all closed) and two verification rounds (`verification-1.md`,
`verification-2.md`; verifier: Claude Opus 5.5, `claude-opus-5-5`,
Anthropic). Both rounds ended "not passed": round 1 with three blocking
findings (a revoked intermediate CA accepted; two disclosures through
cross-item rules), round 2 with one blocking and one major finding (an
unreadable extension removing a readable item; unbounded memory beyond
16 access sets) and a revocation bypass through delta lists.

The implementation track corrected every finding (`62276557`,
`36b73c8b`, `e1129628`, `627c444f`, `7437460f`). The review gate had
used its two rounds, so the integration owner re-ran the verifier's own
reproduction scripts on the merged phase branch:

| Finding | Reproduction (verifier's script) | Result after the corrections |
|---|---|---|
| W-01 | `r01_extitem.py`: a principal reads `ext-a` and Runbook `rb-a`; a second repository adds an unreadable `ext-b` with the same kind | `list`, `get`, and `resources/list` are the same in both repositories |
| W-03a | `r5_delta_unrevoke.py`: a base list that revokes plus a newer delta list, four cases | the start is refused with `access.file-unusable` in all four |
| W-02 | `r3_mem.py`: about 410 items, 20 principals with distinct grants, six rounds | resident memory 60 MiB in every round (before: 48 to 319 MiB, linear) |

Suites after the corrections: 1091 unit tests (1 skipped: needs Python
3.13) and 1591 acceptance tests pass, without skips.

**Closure state: corrected, not independently re-verified.** Two
verification rounds each found a blocking defect in a security-critical
phase, and the corrections of round 2 (access rows by own-file defects,
the bounded view cache, the revocation-file refusal) changed the design
again. The integration owner does not accept residual security risk on
the owner's behalf: PK1-P5 is not presented as accepted. A third
independent verification round needs the owner's authorization (the
execution budget allows two) and is recommended before any beta.

## Withdrawn instruction (V-08, V-09)

The integration owner had told the implementation track to implement
V-08 and V-09 as restrictive interim readings, although the verifier had
marked both "for the owner". That instruction was wrong and was
withdrawn: both changes contradicted numbered requirements
(PK-ACC-012, -035, -037, -039). The contract behavior is restored
(`36b73c8b`) and verified in round 2.

## Open for the owner (in addition to the lists above)

| Item | State | Proposed change |
|---|---|---|
| V-08 | With one CA in the proxy bundle and the x509 bundle, a proxy connection without valid identity headers is served as the proxy certificate's own x509 subject (PK-ACC-035 fall-through). Mitigation for operators: separate CAs. | `access-control@v2`: reject, or refuse a shared CA. |
| V-09 | A remote credential may assert `system:anonymous` or `system:unauthenticated` and then matches Bindings to those names, also with anonymous access off. Mitigation: no Bindings to `system:` names. | `access-control@v2`: reserve the prefix. |
| D5-01 | TLS 1.3 only. | `security@v2`: state the protocol. |
| Revocation file | One full list per CA; a delta list or two lists for one issuer refuse the start. | `access-control@v2`: state it. |
| N-38 | A filter of a verb-none operation writes no decision record. | `access-control@v2`. |
| Residuals | N-17, N-34; one identity in several files; "readable" for the view means get or list; access depends on Containers, Roles, and Bindings the principal cannot read (PK-ACC-021). | `access-control@v2`. |
| View cache bounds | 64 views and 200 000 items; beyond that a view is rebuilt per request. | Operator keys in `access-control@v2`, if wanted. |
| `cli.server-extra-missing` | Interim code outside the contract. | `cli@v2`. |
