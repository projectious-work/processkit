# PK1-P5 — independent implementation verification, round 3

> **Record note (integration owner, 2026-11-15).** Below this note is the
> verifier's report `verification-3-p5.md`, unchanged. It was run in a
> detached, clean worktree at `0aa6f25c` (the code of `9b453f70`); the PK1-P8
> part of the round is `../PK1-P8/verification-3.md`. The scratch paths the
> report names (under `/tmp/claude-1000/.../scratchpad/`, written `$S` or
> `$P`) and the scripts and logs in them are not kept and are not part of the
> repository.

Gate: §8 of `.standards/spec-driven-development-cycle.md`, third round
authorized by the product owner on 2026-11-14 (OD-76). Verifier: Claude
Opus 5.5 (`claude-opus-5-5`), an agent that wrote neither the code nor
the tests and read the contract before any implementation record.
Worktree detached at `0aa6f25c`. Date: 2026-11-14. Host: Linux
aarch64; Python 3.12.11 with OpenSSL 3.0.16 (the project interpreter),
and Python 3.13.5 with OpenSSL 3.5.7 for the two-bundle path that the
earlier rounds could not run.

Contract: `access-control@v1`, `security@v1`, and the shared-server
parts of `mcp-context-serving@v1` (all frozen; `sha256sum -c
FREEZE.sha256` passes for the three). Inventory:
`dev-notes/cycles/PK1-P5/traceability.md` (97 rows). Open owner
decisions: `dev-notes/cycles/PK1-P8/baseline.md` section 5.

Scripts are under
`/tmp/claude-1000/-workspace/14787579-6889-4ce9-b1f4-35e1fe11af39/scratchpad/v3a-scratch/probe/`,
written `$P` below: the round-1 and round-2 scripts re-pointed at this
worktree, and the new round-3 scripts in `$P/R3/`. Run each from the
worktree with `uv run python $P/<dir>/<script>.py` (`$P/R3/
r3_twobundles.py` with the Python 3.13 environment `v3a-scratch/
venv313/bin/python`). Outputs are next to the scripts and in
`$P/R3out/`.

## Verdict

**Passed with minor findings; no blocking and no major finding.**

All three findings of round 2 are closed by reproduction:

- W-01 (blocking): the original attack and ten variants give results
  identical to the world without the unreadable items.
- W-02 (major): memory is flat at 100 distinct access sets, and at 70
  access sets over large items.
- W-03 (minor): a delta list now refuses the start.

All eight round-1 defects stay closed. V-08 and V-09 are the open owner
decision OD-55 and are not counted.

Four new minor findings:

- X-01: the W-03a start-up guard ("one list per CA") compares issuer
  names by DER bytes, while OpenSSL compares canonical names. A second
  list of one CA with a differently encoded issuer name passes the
  guard and is then ignored, so a revoked leaf or intermediate is
  served.
- X-02: an OIDC token with more than 1024 groups is rejected, a bound
  the contract does not state.
- X-03: an x509 bundle holding an intermediate CA starts without a
  warning and then trusts none of that CA's certificates.
- X-04: the conformance matrix still names three test files that do
  not exist (V-10 residual).

None of them admits a principal that the contract would refuse, except
X-01, which needs an operator-supplied list file with two
canonically-equal issuer names. That is why it is minor and not major.

## Counts (97 rows of `traceability.md`)

| Classification | Rows |
|---|---|
| satisfied | 84 |
| partially satisfied | 3 (PK-ACC-014, PK-ACC-036, PK-ACC-038) |
| not satisfied | 0 |
| blocked by an open owner decision | 4 (PK-PROD-011, PK-ACC-023, PK-ACC-039, PK-PERF-003) |
| not applicable (delivered earlier) | 4 (PK-SEC-002, -003, -018, -028) |
| deferred with recorded authority | 2 (PK-SEC-010, -030; PK1-P8/P10, A8-02 decided) |

Re-classification against round 2:

- PK-PROD-011 and PK-ACC-023: W-01 is closed, and no new disclosure
  was found. The rows still depend on the residuals that the owner has
  not accepted (OD-40: N-17, N-34; OD-78; OD-90). Round 2 called them
  partially satisfied for W-01. They are now blocked by those
  decisions, not by a defect.
- PK-ACC-038: still partially satisfied, now for X-01 and X-03; W-03
  is closed.
- PK-ACC-014 (X-01) and PK-ACC-036 (X-02): newly partially satisfied.
- PK-ACC-039: unchanged, specification inconsistency V-08 (OD-55).
- PK-PERF-003: blocked by OD-71 (load model) and A8-03 (reference
  host); W-02 no longer stands in the way.

Evidence run by the verifier:

- `uv run pytest -q tests/acceptance/access tests/unit`:
  **2012 passed, 1 skipped, 87 deselected**, in 8 min 39 s.
  - Collected: 240 access acceptance tests, plus 1773 of 1860 unit
    tests.
  - The 87 deselected tests are marked `slow` by `addopts = "-m 'not
    slow'"` of `pyproject.toml`.
  - The skip is `tests/unit/server/test_tls.py:288`, a Python 3.13
    case. Run under Python 3.13.5, `test_tls.py` gives 29 passed.
  - The suite ran while probes loaded the machine; nothing failed.
- Gate commands: `tools/generate.py --check` 0, `uv lock --check` 0,
  `ruff check src tools tests/unit tests/fakes` 0, `ruff format
  --check` (same paths) 0.
- `mcp serve --help` presents no access control for stdio
  (PK-ACC-001).

## Rows not satisfied

| ID | Classification | Evidence | Required closure |
|---|---|---|---|
| PK-ACC-014 | partially satisfied | X-01: with two lists for one CA whose issuer names are canonically equal, a revocation in the second list is ignored | apply every list or refuse the file, comparing names as OpenSSL does |
| PK-ACC-036 | partially satisfied | X-02: a valid token with 1025 groups gets 401 `invalid-token` | accept every array of strings, or record the bound as an owner decision |
| PK-ACC-038 | partially satisfied | X-01 (revoked certificate passes); X-03 (an intermediate CA in a bundle anchors nothing, without a warning) | as X-01; for X-03 accept chains to a bundle intermediate, or refuse or warn at start |
| PK-PROD-011 | blocked by owner decision | W-01 closed; differential oracle clean apart from N-34; residuals N-17, N-34, OD-78, OD-90 | OD-40, OD-78, OD-90 |
| PK-ACC-023 | blocked by owner decision | as PK-PROD-011 | as PK-PROD-011 |
| PK-ACC-039 | blocked by owner decision | V-08: a trusted-proxy rejection falls through (follows PK-ACC-035, contradicts `interfaces.yaml`) | OD-55 |
| PK-PERF-003 | blocked by owner decision | load model and reference host undecided; memory now bounded | OD-71, A8-03 |

The owner decisions that bear on rows judged satisfied are listed under
"For the owner".

## Findings

### X-01 — minor — the one-list-per-CA guard misses canonically equal names

- Requirements: PK-ACC-014 ("shall support a revocation list");
  PK-ACC-038 (a certificate "listed in `auth.x509.revocation-list`"
  fails the handshake). It also re-opens the claim of the W-03a closure
  ("every list of the file is one that is applied").
- Reproduction: `$P/R3/r3_canon.py`.
  - Chain `x509`; the bundle holds root R.
  - R issues I1, I1 issues I2, and I2 issues the leaf `CN=leafy`. The
    client sends the leaf, I2, and I1.
  - The file holds one exact list per CA. For I2 (and in a second
    case for R) it also holds a second list, signed by the same CA,
    whose issuer name is the CA's name in upper case or as a
    PrintableString.
- Observed. Each line gives the order of the two lists for one CA,
  then the result; the same on OpenSSL 3.0.16 and 3.5.7:

  ```text
  ctl-I2-exact-revokes          SSLError [certificate-rejected revoked]
  I2-only-UPPER-revokes         SSLError [certificate-rejected revoked]
  exact-clean + UPPER-revoking  200 principal x509 leafy
  UPPER-revoking + exact-clean  SSLError [certificate-rejected revoked]
  exact-clean + PRINT-revoking  200 principal x509 leafy
  R exact-clean + UPPER-rev-I1  200 principal x509 leafy
  ```

  The start passes in every case, with no `access.file-unusable`.
- Expected: start refused (two lists for one CA), or the revocation
  applied.
- Cause by inspection:
  - `adapters/x509_leaf.py` records `made.issuer.public_bytes()`.
  - `server/startup.py` (`issuers = {made.issuer for made in lists}`)
    compares the DER bytes.
  - OpenSSL looks lists up and scores them by the canonical name
    (case folded, string type ignored). It finds both lists, takes the
    first, and ignores the revocation in the other.
- Why minor:
  - Only the operator writes the file, and a client cannot cause the
    condition.
  - It needs two lists of one CA whose names differ only in encoding
    or case. That can happen when CA software changes and old and new
    lists are concatenated.
  - When it happens, a revoked intermediate CA is admitted, which is
    the V-01 impact. Under PK-SEC-012 it needs a permanent negative
    test.

### X-02 — minor — a valid OIDC token with more than 1024 groups is rejected

- Requirements: PK-ACC-036 and `authenticators.kinds[oidc].groups` ("an
  array of strings is the groups; any other type rejects the token");
  `principal.schema.json` has no `maxItems`.
- Reproduction: `$P/R3/r3_groups.py`.
- Observed (alice, groups `g0 … g(n-2)` plus `engineering@example.com`):

  ```text
  groups=    1 token bytes=   594 status=200
  groups= 1024 token bytes= 10026 status=200
  groups= 1025 token bytes= 10037 status=401 reasons=['invalid-token']
  ```

- Cause: `server/auth/principal.py` `MAX_GROUPS = 1024`. Neither the
  contract nor the baseline reading N-28 states this bound, and no user
  page names it.
- Impact: fail closed. A principal in many groups is locked out, and
  the reason in the log (`invalid-token`) points elsewhere. A bound is
  defensible under PK-SEC-004, but it needs a recorded reading or an
  owner decision, and a documented value.

### X-03 — minor — an intermediate CA in a bundle starts silently and trusts nothing

- Requirements: PK-ACC-038 ("shall accept a certificate that chains to
  `auth.x509.ca-bundle`"); `operator_configuration` (`content: PEM CA
  certificates`); PK-ACC-050 (start-up checks).
- Reproduction: `$P/R3/r3_intbundle.py`. Root R issues the "Clients
  CA" I, I issues `CN=svc-1`, and the client sends the leaf and I.
- Observed:

  ```text
  bundle=root                started, no warning; client 200
  bundle=intermediate        started, no warning; client SSLError
                             [certificate-rejected untrusted]
  bundle=intermediate+lists  started, no warning; client SSLError
                             [certificate-rejected untrusted]
  bundle=root+intermediate   started, no warning; client 200
  ```

- Cause: the context does not set `VERIFY_X509_PARTIAL_CHAIN`, so only
  a self-signed certificate can anchor a chain.
  `docs/reference/shared-server.md` says "Bundles hold self-signed
  roots". This reading is in no baseline reading (N-xx) and no owner
  decision, and start-up neither refuses nor warns.
- Impact: fail closed. An operator who trusts only the issuing CA (a
  common way to keep server certificates of the same root out) gets a
  server that refuses every client, and only the reason `untrusted`
  explains it.

### X-04 — minor — the matrix names three test files that do not exist

- Requirement: §10 ("the conformance matrix is accepted"); a residual
  of V-10. The round-2 check matched only paths that start with
  `tests/`.
- Reproduction:

  ```sh
  grep -o 'test_[a-z_]*\.py' dev-notes/cycles/PK1-P5/traceability.md \
    | sort -u | while read f; do
      find tests -name "$f" | grep -q . || echo "MISSING $f"; done
  ```

- Observed: `test_listener.py` (row PK-SEC-025), `test_responses.py`
  (PK-ACC-055), `test_routes.py` (PK-SEC-024). The behaviour these rows
  name is covered by other files and passed the probes; only the
  evidence pointer is wrong.

## Closure of the earlier findings

| Finding | Round | Reproduction rerun | Result |
|---|---|---|---|
| W-01 blocking | 2 | `$P/R2C/r01_extitem.py`; variants `$P/R3/r3_extdiff.py`, `r3_docs.py` | closed |
| W-02 major | 2 | `P=100 ROUNDS=8 $P/R2B/r3_mem.py`; `$P/R3/r3_bigview.py` | closed |
| W-03 minor | 2 | `$P/R2A/r1_chains.py` (`delta-crl-revokes-leaf`, `delta-only-for-I2`) | closed by refusal (OD-77 open); see X-01 for the guard's own gap |
| V-01 blocking | 1 | `$P/R2A/r1_chains.py` (two and three levels, proxy) | closed |
| V-02, V-03 blocking | 1 | `$P/C/c06_residuals.py`, `$P/C/c08_containers.py` | closed |
| V-04 | 1 | `$P/C/c06_residuals.py` section (2) | closed |
| V-05 | 1 | `$P/C/c10_audit.py`, `$P/C/c13_cursor.py` | closed |
| V-06 | 1 | `$P/B/b2_x509b.py`, `$P/R2A/r1_chains.py` (`nonjson=[]`) | closed |
| V-07 | 1 | `$P/R2A/r1_chains.py` (`root-list-missing` refused; `3lvl-no-list-I2` names the cause) | closed |
| V-10 | 1 | grep above | open in part (X-04) |
| V-08, V-09 | 1 | `$P/A/a4_proxy.py`, `$P/B/b2_x509b.py` | unchanged; owner decision OD-55 |

W-01 in detail:

- The original world (unreadable `ext-b` adds the kind `Runbook` of
  the readable `ext-a`) now serves `rb-a` on `list`, `get`, and
  `resources/list`, as without `ext-b`.
- `r3_extdiff.py` compares 15 calls with the world without extra
  items:
  - the calls: initialize, `ontology` with and without a concept,
    `list` by kind and short name, `get`, `explain`, `get` of the
    extension, `validate` of a draft of the kind, `get_context`
    restricted to the kind, and `resources/list`;
  - the unreadable variants: the same kind, the same plural, the same
    short name, the same concept name, the same extension namespace,
    an extension that adds the release kind `Standard`, an invalid
    extension, an extension with an item that shares the readable
    item's name, and twin files of `rb-a` and of `eng-std` with other
    labels and namespaces;
  - zero differences in every variant.
- `r3_docs.py`: one Document identity in a readable and an unreadable
  source. The reader of either source sees exactly what the
  single-source world shows; the reader of both gets the collision.
- The differential oracle (`$P/C/c02_diff.py`, 311 requests per
  principal) shows 1 difference per principal, the health state
  (N-34). The reduced oracle (`c03_reduced.py`) shows 20 differences,
  all N-17.

W-02 in detail:

| Load | Resident memory | Mean per request |
|---|---|---|
| 100 distinct access sets (above the 64-view bound), ~410 items, 8 rounds | 50 MiB at start, then 91, 96, 96, 96, 97, 97, 97, 97 MiB | 18 to 33 ms |
| 70 distinct, nearly full access sets over 150 items of 150 kB each, `get_context`, 4 rounds | 88 MiB at start, then 152, 156, 157, 157 MiB | 108 to 151 ms (views rebuilt above the bound, OD-79) |

Threads stay at one per open connection.

## Attacked and found clean (round 3, new)

Authentication:

- Python 3.13 path (`get_verified_chain`), never run black-box before
  (`$P/R3/r3_twobundles.py`):
  - x509 bundle A and proxy bundle B, both chain orders, anonymous on
    and off.
  - An A certificate with the allowed proxy CN is x509 `proxy-p`, and
    its headers are removed.
  - A B certificate with the allowed CN and a header is trusted-proxy
    `bob`, also through an intermediate.
  - A B certificate with another CN: the headers are removed, x509
    abstains, and the request gets 401, or anonymous when enabled.
  - A B certificate with the allowed CN and no header gets 401
    `missing-user`.
- Revocation scoping (`r3_canon.py`): lists limited to some reasons,
  to CA certificates, or to user certificates fail closed
  (`untrusted`), never open.
- One keep-alive connection with alternating identities
  (`r3_keepalive.py`):
  - alice, none, ops, alice, a bad token, ops: every request is
    authenticated on its own;
  - a rejection closes the connection;
  - on an x509 connection a bearer of alice yields alice's view, per
    the chain order.

Per-principal views and caches:

- Equal access sets with different group-pinned profiles
  (`r3_pincache.py`, `mcp.group-profiles`): fred and wen (writers →
  `documentation`).
  - Briefing, `get_context`, and `list` with and without `excluded`
    are identical in both call orders.
  - Only wen's results carry `excluded.pinned` and the "Pinned
    profiles" line.

Health endpoint (`r3_health.py`):

- The body is exactly `{"state":"healthy"}`.
- HEAD, POST, PUT, DELETE, and OPTIONS get 405 with `Allow: GET`.
- `/healthz/`, `/HEALTHZ`, and `/healthz#a` get 404 `access.unknown-path`.
- With `access_token` in the query: 400. With a foreign Origin: 403.
  With `Mcp-Session-Id`: 404.
- Cost: 0.78 ms median on a kept-alive connection.
- A 16-thread unauthenticated flood (about 3350 requests per second)
  moved an authenticated `list` from 4.2 to 6.2 ms median (10 ms max).

Reruns of round 1 and round 2, unchanged against the stored outputs
(`$P/R2A/*.out` against `$P/R3out/*.out`):

- tokens, JWKS, and proxy spoofing (`a1`, `a2`, `a4`);
- HTTP framing, bodies, and errors (`b8`, `b9`, `b11`);
- limits, concurrency, connection flood, and SIGTERM (`b13` to `b16`);
  - `b13` is identical to round 2's complete run (`b13_run2.out`);
  - `b14` shows one more 429 in a burst, which is timing;
- rule edge cases, warm against cold cache, shadow identities, validity
  windows and Binding commits without a restart, and inheritance
  imports (`c04`, `c05`, `c07`, `c09`, `c12`);
- view checks:
  - a list-only principal (`r5`);
  - 13 generations under concurrent readers, with no inconsistency
    (`r6`);
  - no leak in 21 responses while labels flipped (`r1_toctou`);
  - a Document collision (`r04`);
  - `r02_cycle_scope` still differs: this is the OD-78 residual
    (access depends on unreadable Containers);
- x509 subjects and TLS options (`b1`, `b2`, `b7`);
- secrets at debug level (`b17`);
- audit completeness: 1280 of 1280 records, all schema-valid, written
  at level error (`c10`);
- cursors (`c13`);
- forbidden versus missing `get`: medians differ by 0.001 to 0.004 ms,
  against the 2 ms bound (`c11`).

## Owner decisions that bear on rows judged satisfied

| Decision | Rows | Note |
|---|---|---|
| OD-18 (E-01) | PK-ACC-034, PK-SEC-019 | `cli.config-forbidden-key` for a project limit key |
| OD-24 (E-02) | PK-MCP-040, PK-MCP-081 | slow body holds a slot |
| OD-37 (E-03) | PK-ACC-013, PK-ACC-036 | platform trust store for the issuer |
| OD-55 (V-09) | PK-ACC-012, PK-ACC-037 | `system:` names unreserved; contract behaviour |
| OD-62 (N-38) | PK-ACC-026, PK-ACC-053 | no record for verb-none operations |
| OD-77 | PK-ACC-038 | delta lists and two lists of one CA refuse the start |
| OD-79 | PK-ACC-033, PK-MCP-040 | view cache bound of 64 views and 200 000 items, not in the contract |
| OD-81 | PK-PROD-011 | an uncommitted grant is not marked |

## Not attacked in this round

- OD-99 (repository reads by descriptor) on the shared server. It
  belongs to the PK1-P8 part of round 3; the shared server uses the
  changed loader, and the differential oracle and view probes passed
  on it.
- macOS (OD-96), the reference host (A8-03), and release signing
  (PK-SEC-010, -030).
- The OSV advisory claims of `docs/dependencies.md` (no network).

## Return to implementation track

Stated in contract terms; all four are minor:

1. **X-01.** A revocation-list file must not hold two lists that
   OpenSSL treats as one CA's, whatever their encoding. Compare issuer
   names as the TLS library does (canonical form), or refuse a second
   list whose issuer matches a CA's subject under that comparison. Add
   a permanent negative test for the upper-case and PrintableString
   variants, at a leaf and at an intermediate (PK-SEC-012).
2. **X-02.** Accept a token whose groups claim is any array of strings
   within the request bounds, or record the 1024 bound as a reading
   for the owner and document it with its log reason.
3. **X-03.** For a bundle certificate that is not self-signed, either
   accept chains that end at it, or refuse or warn at start.
4. **X-04.** Name existing files in the Verification column of rows
   PK-ACC-055, PK-SEC-024, and PK-SEC-025.

## Cost

| Item | Amount |
|---|---|
| Verifier wall time | about 2.5 hours |
| Test suite | 8 min 39 s (3 min 33 s user CPU) |
| Probe server starts | about 120 |
| Largest probe | 70 principals × 4 rounds over 22 MB of item text |
| Extra environment | a Python 3.13 virtual environment in the scratch directory |

Nothing was committed or pushed, and no file of the worktree was
changed.
