# PK1-P5 — independent implementation verification, round 2 (last)

Gate: §8 and §9 of `.standards/spec-driven-development-cycle.md`.
Verifier: Claude Opus 5.5 (`claude-opus-5-5`), the round-1 verifier,
not an author of the code or the tests. Branch `feat/pk1-p5-access`
at `984b9549`, which includes the corrections `62276557`, `57846f37`,
`36b73c8b`, and `e1129628`. Date: 2026-11-12. Host: Linux, Python
3.12.11, OpenSSL 3.5.7. Baseline as in round 1
([`verification-1.md`](verification-1.md)).

Scripts are under
`/tmp/claude-1000/-workspace/14787579-6889-4ce9-b1f4-35e1fe11af39/scratchpad/probe/`,
written `$P` below. Run them from the worktree with
`uv run python $P/<dir>/<script>.py`.

## Verdict

**Not passed.** Seven of the eight round-1 defects are fixed: V-01,
V-02, V-03, V-04, V-05, V-06, V-07, and V-10. V-08 and V-09 are open
owner decisions and are not counted. The fix of V-02 does not reach
the access set itself, which gives a new blocking finding (W-01).
The view design also has a major availability defect (W-02). This is
the last review round, so under §9 the phase cannot complete until
W-01 and W-02 are corrected and re-checked, or the owner decides
otherwise.

Authentication, the transport, the limits, audit completeness, and
the forbidden-versus-missing timing did not regress.

## Counts (97 rows of `traceability.md`)

| Classification | Rows |
|---|---|
| satisfied | 86 |
| partially satisfied | 3 (PK-PROD-011, PK-ACC-023, PK-ACC-038) |
| not satisfied | 0 |
| not applicable | 6 (as round 1) |
| unverifiable | 1 (PK-PERF-003) |
| specification inconsistency | 1 (PK-ACC-039, open owner decision V-08) |

Re-classification of the round-1 rows:

- PK-ACC-014, PK-ACC-026, PK-ACC-053, PK-OUT-008, PK-SEC-022: now
  satisfied.
- PK-ACC-038: partially satisfied, now for W-03 only.
- PK-PROD-011 and PK-ACC-023: still partially satisfied, now for
  W-01.
- PK-ACC-039: unchanged (inconsistency, owner).
- PK-PERF-003: unverifiable (PK1-P8); W-02 makes the target
  unreachable as built.

Evidence re-run by the verifier:

- unit suite: 1081 passed, 1 skipped (Python 3.13 case, R-03).
- gate commands: `tools/generate.py --check` 0, `uv lock --check` 0,
  `ruff check src tests/unit tools` 0, `ruff format --check` 0.
- restore check: `tests/acceptance/conftest.py` and the seven legacy
  test files reformatted by `62276557` are byte-identical to
  `8f797c29`, and `tests/acceptance/` has no change since round 1.
- V-10: every file named in the Verification column of
  `traceability.md` exists.

## Rows not satisfied

| ID | Classification | Evidence | Required closure |
|---|---|---|---|
| PK-PROD-011 | partially satisfied | W-01: an unreadable OntologyExtension removes a readable item from list, get, and resources | access rows must not depend on findings that other items cause |
| PK-ACC-023 | partially satisfied | W-01: an unreadable item changes counts and the get result of a readable item (not found) | as PK-PROD-011 |
| PK-ACC-038 | partially satisfied | W-03: a delta revocation list in the configured file that lists the leaf does not fail the handshake | treat every list of the file, or refuse delta lists at start |
| PK-ACC-039 | specification inconsistency | V-08, open owner decision; the code follows PK-ACC-035 | owner decision (`access-control@v2`) |
| PK-PERF-003 | unverifiable | reference-host measurement is PK1-P8; W-02 shows that 50 distinct access sets exhaust memory | W-02 first, then PK1-P8 |

## Findings

### W-01 — blocking — unreadable OntologyExtension hides a readable item

- Spec: PK-PROD-011; PK-ACC-023; `filtering.surfaces` (list: counts
  computed over allowed items only; get: forbidden equals missing).
- Reproduction: `$P/R2C/r01_extitem.py`.
  - Both worlds: alice (oidc, `engineering@example.com`) may read
    OntologyExtension `ext-a`, which adds kind `Runbook`, and the
    Runbook `rb-a` in `engineering`.
  - The second world adds `ext-b`, which alice cannot read and which
    adds the same kind.
- Observed in the second world: `list Runbook` returns `[]`;
  `get rb-a` returns `mcp-context-serving.item-not-found`; `rb-a` is
  missing from `resources/list`. In the first world `rb-a` is served
  on all three. The verifier re-ran this.
- Expected: identical results.
- Disclosure: the existence of an unreadable item that defines the
  same kind. It also lets an author remove a readable item for any
  principal by adding an unreadable extension.
- Cause by inspection: the access set is computed over the state's
  items with their whole-state flags. In the whole state `rb-a`
  stops (no unambiguous kind), and an item that stops gives no
  access row. The view would serve `rb-a`, but the row is already
  gone.
- The same holds for every stop that the whole-state kind table
  causes, for example an extension namespace taken by an unreadable
  inherited extension (R11).

### W-02 — major — memory grows without bound beyond 16 access sets

- Spec: PK-ACC-033 (per-server limits), `mcp-context-serving@v1`
  PK-MCP-040, the security standard's availability control; the
  threat-model claim "every bound has a ceiling".
- Reproduction: `P=20 ROUNDS=6 uv run python $P/R2B/r3_mem.py`.
  - About 410 items, with 20 principals that each hold a distinct
    grant set.
  - They rotate `list` requests while the served state does not
    change.
- Observed (verifier's run): resident memory went 48, 99, 143, 187,
  231, 275, 319 MiB over six rounds, linear with no plateau.
  - The fork measured the same: 50 principals × 15 rounds went from
    49 to 1931 MiB; 17 principals leaked about 2.2 MiB per view
    rebuild.
  - At 10 principals, within the cache bound, memory stays flat.
  - At one principal with a state change per request it stays flat.
  - Threads are constant.
- Expected: memory bounded by the 16-view cache and the result
  cache.
- Impact: any deployment with more than 16 distinct grant sets at one
  revision exhausts memory in normal use. A rebuild costs about
  30 to 80 ms per request. The cause was not isolated: something
  keeps every evicted view, or its loads, alive.

### W-03 — minor — delta revocation lists are ignored

- Spec: PK-ACC-038 ("listed in `auth.x509.revocation-list`");
  `interfaces.yaml` ("one or more PEM certificate revocation lists").
- Reproduction: `$P/R2A/r1_chains.py`, case `delta-crl-revokes-leaf`.
- Observed: the leaf is listed only in a delta list of the file, and
  the request is served with HTTP 200.
- Expected: handshake failure with reason `revoked`, or a start-up
  refusal of delta lists.

### Not counted as defects (open owner decisions)

V-08 and V-09. The code now does what `access-control@v1` states:

- V-08: a trusted-proxy rejection falls through the chain
  (PK-ACC-035).
- V-09: `system:` names are ordinary names (pinned by unit tests;
  black-box: `$P/A/a4_proxy.py`, outputs in `$P/R2A/a4.out`).

`access.proxy-bundle-shared` is now logged in both chain orders. Both
decisions are recorded with their risk in `implementation-log.md` and
`docs/reference/shared-server-security.md`.

## Attacked and found clean

V-01 (round-1 reproduction and variants: `$P/B/b5_intrev.py`,
`$P/R2A/r1_chains.py`):

- revoked intermediates at each of two and three levels, a revoked
  leaf, and a revoked intermediate under `trusted-proxy`: handshake
  failure with reason `revoked`;
- an intermediate without a list: `revocation-list-missing`;
- an expired intermediate list: `revocation-list-expired`;
- a list signed by the wrong key, an indirect list, and a list with
  an unknown critical extension: fail closed as `untrusted`;
- a forged list placed beside a genuine one: the genuine revocation
  still applies;
- a missing root list: start refused;
- cross-signed intermediates: revoked by one root and valid through
  the other; correct path semantics.

Other round-1 defects:

- V-06: odd certificates leave no non-JSON line on standard error.
- V-02, V-03, V-04, V-05 reruns: ext-a stays valid; the Container
  cycle is not visible; `revision.uncommitted` is unaffected by
  unreadable edits; no record for kind-table lookups, `validate`,
  the health resource, or an invalid-name `get`.

Cross-item rules (`$P/R2C/`):

- An independent enumeration from the validation, kinds,
  inheritance, serving, and operations code agrees with R1 to R15,
  except the access-set path of W-01 and the rule-base residual
  below.
- Differential oracle: 311 requests per principal, only the N-34
  health state differs.
- Reduced-repository oracle: only N-17 differences.
- Inheritance and restricted items unchanged.

The view (`$P/R2B/`):

- No TOCTOU between the access check and the view build. A writer
  flipped labels every 20 ms for 60 s and alice received 0 leaks in
  126 responses. The view reads the sealed, memoized file answers of
  the state.
- Equal access sets share byte-identical results; warm results equal
  cold results.
- 1250 responses rotating 50 access sets through the cache were all
  correct.
- Concurrent readers through six Binding commits saw one outcome per
  generation.
- Validity windows and Binding commits take effect without a
  restart.
- Empty access sets work.
- A list-only principal gets a missing-equals-forbidden `get` and no
  rule text; a get-only principal gets the reverse.

Audit and timing:

- Records are complete under load (1280 of 1280), schema-valid, and
  written at log level error.
- Record counts follow N-16 and N-38.
- Forbidden versus missing `get` medians differ by 0.000 ms (bound
  2 ms).

Regression (`$P/R2A/*.out`):

- Forged tokens and JWKS variants.
- Proxy spoofing.
- Smuggling, framing, and routing.
- Bodies and timeouts.
- Rate, concurrency, and connection limits.
- SIGTERM.
- Response headers and secrets at debug level.

All unchanged from round 1. The 401 body is a single constant.

## Cost (fork measurement, about 410 items, this host)

| Distinct access sets | First request (cold view) p50 / p95 | Steady state p50 / p95 | Resident memory: start → after first requests → after 5 rounds |
|---|---|---|---|
| 1 | about 25 ms (after the state settled) | 3–4 ms | 63 → 69 → 80 MiB |
| 10 | 27 / 87 ms | 4 / 45 ms | 52 → 80 → 81 MiB |
| 50 | 71 / 119 ms (max 141) | 31 / 80 ms (every request rebuilds a view) | 52 → 198 → 832 MiB and growing (W-02) |

## Return to implementation track

Stated in contract terms:

1. **W-01.** For a non-local principal, whether an item is in its
   access set must not depend on items it cannot read. A finding that
   another item causes (for example an ambiguous kind) must not remove
   the access row of a readable item. Only a defect of the item's own
   file may. The non-disclosure surfaces must give identical results
   for two repositories that differ only in unreadable items,
   including kinds added by OntologyExtensions.
2. **W-02.** The server's memory must stay bounded under any number of
   distinct access sets at one revision. Views, and everything they
   hold, must be released on eviction. The bound must hold at the
   PK-PERF-003 load of 50 concurrent principals.
3. **W-03.** Every revocation list in the configured file applies to
   every certificate of a presented chain, delta lists included.
   Alternatively, the server refuses at start a file that holds a
   list it does not apply.

## For the owner

Residuals and open decisions, each with its risk:

| Item | Risk | Proposal |
|---|---|---|
| N-17 (accepted) | a reader of a referring item learns that its forbidden target exists; also the parent existence of a readable Container | `access-control@v2` |
| N-34 (accepted) | generation, cache keys, cursor staleness, and the health state change when unreadable content changes | `mcp-context-serving@v2` |
| One identity in several files (track residual) | a principal that may read one of two colliding files reads neither, and learns that a second file exists (no field); an author can deny an identity, as any invalid edit can | `access-control@v2`: decide per file |
| Readable for the view is get or list (track residual) | a field of a list-only item can change a finding of a get-readable item; low where the field is in the list projection, higher for fields outside level 0 (for example an extension's kinds) | `access-control@v2`: state which verb makes an item a validation peer |
| Access depends on unreadable Containers, Roles, and Bindings (new, `$P/R2C/r02_cycle_scope.py`) | a principal's own access reveals `spec.parent` of an unreadable Container (a cycle cuts its scope); this is inherent to PK-ACC-021, low risk | record in the threat model next to N-17 |
| Relation endpoints judged by the view's kind table (N-19 consequence) | a readable non-access Binding can get an endpoint error when the target kind comes from an unreadable extension | accept or `access-control@v2` |
| V-08 (open) | a proxy that fails to set identity headers is served with its certificate's own access when one CA is in both bundles | reject instead of falling through, or refuse a shared CA |
| V-09 (open) | a Binding for `system:anonymous` or `system:unauthenticated` also matches authenticated callers that assert those names | reserve the `system:` prefix |
| E-01, E-02, E-03, provisional defaults | as recorded in `plan-amendments.md` | as recorded |

## Correction note (PK1-P8)

Added on 2026-11-12 under finding V1-11 of the PK1-P8 verification
round 1. The verifier's text above is unchanged. The table "Residuals
and open decisions" marks N-17 and N-34 "(accepted)". The product
owner has not accepted either residual: both are the open decision
OD-40 of `dev-notes/cycles/PK1-P8/baseline.md`, section 5. The row
"Relation endpoints judged by the view's kind table (N-19
consequence)" is open in the same way (OD-90 there). Every row of that
table waits for the owner.
