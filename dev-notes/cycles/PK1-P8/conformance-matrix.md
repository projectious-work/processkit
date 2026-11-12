# PK1-P8 — conformance matrix

Cycle: roadmap phase PK1-P8, branch `feat/pk1-p8-beta` at `aea413e8`
(2026-11-12). One row for every normative requirement of the nine
frozen specifications (474) and for the 19 non-normative IDs of
`docs/v1` (PK-ARCH, PK-TEST, PK-REL): 493 rows. Baseline, owner
decisions (OD), and ambiguities (A8): [`baseline.md`](baseline.md). Work
packages (WP8) and follow-ups (FU): [`plan.md`](plan.md).

Bottom line: of 493 rows, 414 are satisfied, 37 are satisfied under an
interim reading that waits for the owner, 10 are partially satisfied,
12 are deferred to a PK1-P8 work package, 11 need the host, PK1-P9, or
PK1-P10, 7 are specification inconsistencies, and 2 are not applicable.
The matrix cannot be accepted before the 10 partially satisfied rows
are closed; 9 of them are findings of PK1-P5 verification round 1,
whose report and fix are not on this branch (baseline A8-01).

## 1. How this matrix was made

- IDs: extracted by script from `spec/<slug>/v1/requirements.md` (a
  list item that starts with `- **PK-<AREA>-<NNN>:**`; HTML comments
  removed first). Script assertions: 474 IDs, all unique; every ID has
  at least one row in the traceability matrices of PK1-P2, -P3, -P4,
  -P5, or -P7, and no traceability row has an unknown ID; 493 rows
  here.
- Nothing was re-verified. A status repeats the last statement of the
  cycle records: the verification report of the delivering phase, its
  closure, and the plan amendments. Where the record after the last
  verifier round is a re-check by the integration owner or evidence of
  the implementer only, the evidence column says so.
- **Delivered by:** the phases whose traceability matrix classifies the
  row "in scope" or "in scope (part)". The joint cycle of PK1-P1 and
  PK1-P2 is shown as P1 for `ontology@v1`, `repository-storage@v1`, and
  `content-kinds@v1`, and as P2 for `cli@v1` and `security@v1`.
- **Status:** one of seven values.
  - *satisfied*: the last verifier statement, or a recorded closure
    after it.
  - *satisfied under an interim reading*: satisfied only under the
    named reading, which waits for the owner (baseline section 5).
    Only readings that the plan amendments list for the owner are
    named; the defaults for non-essential ambiguities (N items of the
    baselines) are not.
  - *partially satisfied*: a finding is open on this branch.
  - *deferred to P8 work package*: the container can close it; the work
    package is named.
  - *deferred to P9, P10, or host*: this container cannot close it.
  - *specification inconsistency*: the frozen text contradicts itself;
    the implemented reading and the proposed change are in baseline
    section 5.
  - *not applicable*: nothing to build, with the rationale.
- **Evidence:** a note where the status needs one; the verification
  report; then the journeys of the row and the unit test directories
  that exist in the tree (the traceability matrices of PK1-P3 and
  PK1-P5 name some files that do not exist; only existing directories
  are cited). Reports are under `dev-notes/cycles/PK1-P<n>/`. The
  PK1-P5 report is `verification-1.md` at commit `8f797c29` on
  `feat/pk1-p5-access`; it judges `ad6d7dea`, which is an ancestor of
  this branch, but the file itself is not on this branch, and round 2
  has not run.
- Black-box evidence for every specification is the acceptance suite
  under `tests/acceptance/<area>/` (1827 tests pass at this commit, as
  reported by the integration owner); what it leaves out and why is in
  `tests/acceptance/DEFERRED-*.md`.

## 2. Counts

### By status

| Status | Rows |
|---|---|
| satisfied | 414 |
| satisfied under an interim reading | 37 |
| partially satisfied | 10 |
| deferred to P8 work package | 12 |
| deferred to P9, P10, or host | 11 |
| specification inconsistency | 7 |
| not applicable | 2 |
| **Total** | 493 |

### By specification

| Source | Rows | sat. | interim | partial | P8 WP | P9/P10/host | inconsist. | n/a |
|---|---|---|---|---|---|---|---|---|
| `ontology@v1` | 57 | 55 | 0 | 0 | 0 | 0 | 0 | 2 |
| `repository-storage@v1` | 38 | 34 | 3 | 0 | 0 | 0 | 1 | 0 |
| `content-kinds@v1` | 71 | 65 | 4 | 0 | 0 | 0 | 2 | 0 |
| `cli@v1` | 75 | 63 | 2 | 2 | 3 | 5 | 0 | 0 |
| `mcp-context-serving@v1` | 81 | 70 | 5 | 0 | 3 | 1 | 2 | 0 |
| `inheritance@v1` | 48 | 38 | 10 | 0 | 0 | 0 | 0 | 0 |
| `access-control@v1` | 45 | 34 | 4 | 6 | 0 | 0 | 1 | 0 |
| `security@v1` | 27 | 19 | 2 | 1 | 3 | 2 | 0 | 0 |
| `v0-migration@v1` | 32 | 21 | 7 | 0 | 3 | 0 | 1 | 0 |
| `docs/v1` architecture | 8 | 8 | 0 | 0 | 0 | 0 | 0 | 0 |
| `docs/v1` verification | 8 | 7 | 0 | 1 | 0 | 0 | 0 | 0 |
| `docs/v1` release | 3 | 0 | 0 | 0 | 0 | 3 | 0 | 0 |
| **Total** | 493 | 414 | 37 | 10 | 12 | 11 | 7 | 2 |

## 3. Summaries per matrix

The roadmap names seven matrices. Six of them partition the 493 rows;
the seventh, documentation, is a list of surfaces (below), because the
documentation gate comes from the company standards and not from
requirement rows.

- **ontology:** `ontology@v1` and PK-TEST-002.
- **security:** `security@v1` and PK-TEST-007.
- **access-control:** `access-control@v1` and PK-TEST-006.
- **inheritance:** `inheritance@v1` and PK-TEST-003.
- **platform:** PK-CLI-016 to -020, PK-CLI-045 to -047, PK-PERF-001 to
  -004, PK-REL-001 to -003, PK-ARCH-001.
- **contract:** every other row (`repository-storage@v1`,
  `content-kinds@v1`, `cli@v1`, `mcp-context-serving@v1`,
  `v0-migration@v1`, the other PK-ARCH and PK-TEST rows).

| Matrix | Rows | sat. | interim | partial | P8 WP | P9/P10/host | inconsist. | n/a |
|---|---|---|---|---|---|---|---|---|
| contract | 296 | 263 | 21 | 2 | 4 | 0 | 6 | 0 |
| ontology | 58 | 56 | 0 | 0 | 0 | 0 | 0 | 2 |
| security | 28 | 20 | 2 | 1 | 3 | 2 | 0 | 0 |
| access-control | 46 | 34 | 4 | 7 | 0 | 0 | 1 | 0 |
| inheritance | 49 | 39 | 10 | 0 | 0 | 0 | 0 | 0 |
| platform | 16 | 2 | 0 | 0 | 5 | 9 | 0 | 0 |
| **Total** | 493 | 414 | 37 | 10 | 12 | 11 | 7 | 2 |

What each matrix needs before it passes:

- **contract:** OD-19 (tool output schema) decided; PK-CLI-012 closed
  (FU-02); PK-OUT-008 closed with the PK1-P5 fix (WP8-00);
  `sourceCommit` stamped (WP8-01); the three PK-COMPAT rows closed by
  the release notes (WP8-04).
- **ontology:** nothing open in the container; OD-01 and OD-02 wait for
  the owner.
- **security:** PK-SEC-022 with the PK1-P5 fix (WP8-00); the build
  gates of WP8-01; PK-SEC-010 and -030 need A8-02 and the host.
- **access-control:** the three blocking findings of PK1-P5
  verification round 1 and its round 2 (WP8-00, OD-55).
- **inheritance:** nothing open in the container except evidence
  (FU-04, FU-06); eleven readings wait for the owner.
- **platform:** WP8-01 to WP8-04 in the container; x86_64 Linux and
  macOS on the host; the reference host (A8-03).

### Documentation matrix

Surfaces that the documentation standard and cycle §10 require for a
release, with their state at this commit. "Current" means: describes
the v1 implementation of this branch.

| Surface | State | Work |
|---|---|---|
| `README.md` (status, install, quick start, compatibility) | not current: describes the v0 line and `v1.0.0-alpha.5`; v1 sections are appended as "pre-release" | WP8-07 |
| Installation and verification guide | missing for the v1 package (`uv tool install`, version check); verified installation needs signed artifacts | WP8-07; signing part after A8-02 |
| Quick start to a first result | missing as a page; the README sections show commands | WP8-07 |
| The seven release journeys as user guides | missing; `docs/reference/process-example.md` and `examples/ticket-handling/` cover journeys 3, 5, 7 | WP8-07 |
| CLI reference | partial: `docs/reference/exit-codes.md`, `diagnostics.md`, `configuration.md`, `kinds.md`, `ontology.md` are generated; no command reference page | WP8-07 |
| MCP server and tools reference | current: `docs/reference/mcp-server.md`, `mcp-tools.md` (generated) | check only |
| MCP setup per harness | missing; `docs/harness-claude-code.md` points to the alpha site | WP8-07 |
| Inheritance reference | current: `docs/reference/inheritance.md` | check only |
| Shared-server operation | current: `docs/reference/shared-server.md`; operator notes of PK1-P5 verification open | WP8-07 |
| Security and threat model | partial: `docs/reference/shared-server-security.md` (shared server only); no page for the whole product (`security@v1` threat model) | WP8-07 |
| Migration guide with its burdens | partial: `docs/reference/migration.md`; two supplement cases missing (FU-12); no guide that states the burdens to a user | WP8-07 |
| `CHANGELOG.md` | partial: `Unreleased` has the v1 entries of PK1-P1 to PK1-P7; a second `[Unreleased]` heading and the alpha history follow | WP8-04 |
| Release notes `release-notes/v1.0.0-beta.1.md` | missing | WP8-04 |
| `SECURITY.md` (supported versions, reporting) | not current for the beta | WP8-07 |
| `MAINTENANCE.md`, `CONTRIBUTING.md` (release process, Python version, targets) | not current: alpha line | WP8-07 |
| `docs/dependencies.md` | current | WP8-01 checks it |
| `docs/v1/README.md` | not current: says the specifications are drafts | WP8-07 |
| Documentation site `docs-site/` | not current: alpha product; build not measured | A8-14, host |
| Roadmap evidence links | partial: PK1-P5 and PK1-P6 have no `devNote` | WP8-08 |
| Dev note of PK1-P8 | missing | WP8-08 |

Counts: 20 surfaces; current 4, partial 5, not current 5, missing 6.

## 4. Rows that are not "satisfied"

| ID | Matrix | Status | Basis |
|---|---|---|---|
| PK-MODEL-031 | ontology | not applicable | optional; no semantic-web projection ships in v1 (P2 traceability) |
| PK-MODEL-042 | ontology | not applicable | review criterion, nothing to build (P2 traceability) |
| PK-STORE-001 | contract | satisfied under an interim reading: nested repository target (P2 R-04) | P2 verification-2, verification-closure |
| PK-STORE-045 | contract | satisfied under an interim reading: N-03 (P2) | P2 verification-2, verification-closure |
| PK-STORE-046 | contract | satisfied under an interim reading: N-03 (P2) | P2 verification-2, verification-closure |
| PK-STORE-062 | contract | specification inconsistency: revision scope | item-set-wide flag against `revision.schema.json`; P2 verification-2 |
| PK-CONT-021 | contract | specification inconsistency: D-06 | rule skipped for amending Standards; P2 verification-2 |
| PK-STD-006 | contract | satisfied under an interim reading: D-06 (P2) | P2 verification-2, verification-closure; P4 verification-2 |
| PK-PROC-012 | contract | specification inconsistency: IL1-04 | implemented as any state of the process; P2 verification-2 |
| PK-CONT-011 | contract | satisfied under an interim reading: N-09, N-24 (P3) | questioned by proof finding F-01 (OD-59) |
| PK-CONT-018 | contract | satisfied under an interim reading: N-09, N-24 (P3) | questioned by proof finding F-01 (OD-59) |
| PK-CONT-020 | contract | satisfied under an interim reading: E-01 (P2) | P2 verification-2, verification-closure |
| PK-CLI-002 | contract | satisfied under an interim reading: E-02 (P2) | P2 verification-2, verification-closure |
| PK-CLI-049 | contract | satisfied under an interim reading: instance concept as TYPE (P3) | P2 verification-2, verification-closure |
| PK-CLI-012 | contract | partially satisfied | R-03 second half: `apply` binds `-f` sources outside the repository by absolute path; no closure recorded (P2 verification-2; FU-02) |
| PK-CLI-016 | platform | deferred to P9, P10, or host: host | arm64 Linux in WP8-02; x86_64 Linux and macOS on the host |
| PK-CLI-018 | platform | deferred to P9, P10, or host: host | arm64 Linux in WP8-02; x86_64 Linux and macOS on the host |
| PK-CLI-019 | platform | deferred to P9, P10, or host: host | needs macOS (case-insensitive filesystem) |
| PK-CLI-020 | platform | deferred to P9, P10, or host: host | needs macOS black-box runs |
| PK-CLI-045 | platform | deferred to P9, P10, or host: host | arm64 Linux in WP8-02; x86_64 Linux and macOS on the host |
| PK-CLI-046 | platform | deferred to P8 work package: WP8-04 | `Tested platforms` section |
| PK-CLI-047 | platform | deferred to P8 work package: WP8-01, WP8-04 | no Windows artifact; statement in the notes |
| PK-OUT-005 | contract | deferred to P8 work package: WP8-01 | `sourceCommit` is forty zeros; stamp at build |
| PK-OUT-008 | contract | partially satisfied | V-06: a raw library warning reaches the log sink on the shared server; fix `62276557` is not merged here (WP8-00) |
| PK-PROD-004 | contract | specification inconsistency: V-03 | frozen `outputSchema` cannot be resolved by a validating client; P3 verification-2 |
| PK-MCP-011 | contract | specification inconsistency: V-05 | fallback briefing can exceed the budget; P3 verification-2 |
| PK-MCP-042 | contract | satisfied under an interim reading: reload race, interim code (P3) | P3 verification-2; P4 verification-2 |
| PK-MCP-081 | contract | satisfied under an interim reading: E-04 (P3) | P3 verification-2; P5 verification-1 (round 1, at `8f797c29`) |
| PK-MCP-085 | contract | satisfied under an interim reading: E-01 (P3), IL3-04 | P3 verification-2 |
| PK-MCP-088 | contract | satisfied under an interim reading: IL3-06 (P3) | P3 verification-2; P5 verification-1 (round 1, at `8f797c29`) |
| PK-MCP-089 | contract | satisfied under an interim reading: O-4 (P4) | P3 verification-2; P4 verification-2 |
| PK-PERF-001 | platform | deferred to P8 work package: WP8-03 | smoke without upstreams only (P3 dev note); measure with two locked upstreams |
| PK-PERF-002 | platform | deferred to P8 work package: WP8-03 | smoke without upstreams only (P3 dev note); measure with two locked upstreams |
| PK-PERF-003 | platform | deferred to P8 work package: WP8-03 | smoke only, classified unverifiable in P5 verification-1; smoke of 2026-11-12 on this host: `get_context` p50 392 ms at 50 principals, so the cached objective is missed (OD-56) |
| PK-PERF-004 | platform | deferred to P9, P10, or host: P9, host (A8-03) | tool and development-host measurement in WP8-03; reference host and release evidence later |
| PK-INH-004 | inheritance | satisfied under an interim reading: N-09 after a mismatch (P4) | P4 verification-2 |
| PK-INH-033 | inheritance | satisfied under an interim reading: O-2 (P4) | P4 verification-2 |
| PK-INH-041 | inheritance | satisfied under an interim reading: store versus follow, F-02 (P4) | R-01 closed by `942e3d11` after round 2, not re-verified by the verifier |
| PK-INH-044 | inheritance | satisfied under an interim reading: E-02 (P4) | P4 verification-2 |
| PK-INH-045 | inheritance | satisfied under an interim reading: O-4 (P4) | P4 verification-2 |
| PK-INH-046 | inheritance | satisfied under an interim reading: store versus follow, F-02 (P4) | P4 verification-2 |
| PK-INH-047 | inheritance | satisfied under an interim reading: E-03 (P4) | P4 verification-2 |
| PK-INH-048 | inheritance | satisfied under an interim reading: IL4-06, O-3, D-06 (P4) | P4 verification-2 |
| PK-INH-053 | inheritance | satisfied under an interim reading: D-06 (P4) | P4 verification-2 |
| PK-INH-057 | inheritance | satisfied under an interim reading: E-01 (P4) | P4 verification-2 |
| PK-PROD-011 | access-control | partially satisfied | V-02, V-03 (blocking), V-04: results of a readable item depend on unreadable items; open (WP8-00) |
| PK-ACC-014 | access-control | partially satisfied | V-01 (blocking): a revoked intermediate CA is accepted; fix `62276557` is not merged here (WP8-00) |
| PK-ACC-034 | access-control | satisfied under an interim reading: N-01 (P3), E-01 (P5) | P5 verification-1 (round 1, at `8f797c29`) |
| PK-ACC-036 | access-control | satisfied under an interim reading: E-03 (P5) | P5 verification-1 (round 1, at `8f797c29`) |
| PK-ACC-038 | access-control | partially satisfied | V-01 (blocking): a revoked intermediate CA is accepted; fix `62276557` is not merged here (WP8-00) |
| PK-ACC-039 | access-control | specification inconsistency: V-08 | proxy rejection falls through the chain; P5 verification-1 |
| PK-ACC-023 | access-control | partially satisfied | V-02, V-03 (blocking), V-04: results of a readable item depend on unreadable items; open (WP8-00) |
| PK-ACC-024 | access-control | satisfied under an interim reading: N-17 (P5) | P5 verification-1 (round 1, at `8f797c29`) |
| PK-ACC-026 | access-control | partially satisfied | V-05: decision records for decisions not made; open (WP8-00) |
| PK-ACC-046 | access-control | satisfied under an interim reading: local access set, N-21 (P3) | P5 verification-1 (round 1, at `8f797c29`) |
| PK-ACC-053 | access-control | partially satisfied | V-05: decision records for decisions not made; open (WP8-00) |
| PK-SEC-019 | security | satisfied under an interim reading: N-01 (P3), E-01 (P5) | P2 verification-2, verification-closure; P3 verification-2; P5 verification-1 (round 1, at `8f797c29`) |
| PK-SEC-021 | security | satisfied under an interim reading: hostile values (P2) | P2 verification-2, verification-closure; P3 verification-2; P4 verification-2; P5 verification-1 (round 1, at `8f797c29`) |
| PK-SEC-022 | security | partially satisfied | V-06: a raw library warning reaches the log sink on the shared server; fix `62276557` is not merged here (WP8-00) |
| PK-SEC-010 | security | deferred to P9, P10, or host: P9, P10, owner (A8-02) | signing and verified installation |
| PK-SEC-011 | security | deferred to P8 work package: WP8-01 | lockfile and dependency-record build gate |
| PK-SEC-012 | security | deferred to P8 work package: WP8-01 | gate: advisory to test, `SECURITY.md` channel |
| PK-SEC-030 | security | deferred to P9, P10, or host: P9, P10, owner (A8-02) | signing and verified installation |
| PK-SEC-031 | security | deferred to P8 work package: WP8-01 | lockfile and dependency-record build gate |
| PK-MIG-010 | contract | satisfied under an interim reading: E-02 (P7) | P7 verification-2 |
| PK-MIG-011 | contract | satisfied under an interim reading: E-02, E-05 (P7) | P7 verification-2 |
| PK-MIG-016 | contract | specification inconsistency: number preservation | RFC 8785 cannot hold every number; P7 verification-2 |
| PK-MIG-018 | contract | satisfied under an interim reading: one dry run, N-01 (P7) | P7 verification-2 |
| PK-MIG-019 | contract | satisfied under an interim reading: E-01, E-06 (P7) | P7 verification-2 |
| PK-MIG-022 | contract | satisfied under an interim reading: E-04 (P7) | P7 verification-2 |
| PK-MIG-023 | contract | satisfied under an interim reading: E-01 (P7) | P7 verification-2 |
| PK-MIG-025 | contract | satisfied under an interim reading: E-03 (P7) | P7 verification-2 |
| PK-COMPAT-002 | contract | deferred to P8 work package: WP8-04 | break policy and classification in the notes |
| PK-COMPAT-004 | contract | deferred to P8 work package: WP8-04 | `migrate` seam satisfied (P7 verification-2); `Breaking changes` section open |
| PK-COMPAT-005 | contract | deferred to P8 work package: WP8-04 | break policy and classification in the notes |
| PK-TEST-006 | access-control | partially satisfied | negative matrix in the P5 dev note; V-01 to V-03 of P5 verification-1 add cases whose fixes are open or not merged (WP8-00) |
| PK-REL-001 | platform | deferred to P9, P10, or host: P9, P10, host | clean tree, checksums, and unsigned SBOM in WP8-01; tag and signatures later |
| PK-REL-002 | platform | deferred to P9, P10, or host: P9 | mechanism proven on arm64 Linux in WP8-02; candidates are P9 |
| PK-REL-003 | platform | deferred to P9, P10, or host: P10, owner | applies once a tag is published |

## 5. All rows

### `ontology@v1` (57 rows)

| ID | Specification | Delivered by | Status | Evidence |
|---|---|---|---|---|
| PK-PROD-003 | `ontology@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey ontology/J1, ontology/J2; `tests/unit/ontology/` |
| PK-MODEL-001 | `ontology@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey ontology/J1; `tests/unit/ontology/` |
| PK-MODEL-002 | `ontology@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey ontology/J1; `tests/unit/ontology/` |
| PK-MODEL-003 | `ontology@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey ontology/J2; `tests/unit/validation/` |
| PK-MODEL-004 | `ontology@v1` | P1 | satisfied | P2 verification-2, verification-closure; `tests/unit/generator/` |
| PK-MODEL-005 | `ontology@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey ontology/J1; `tests/unit/ontology/` |
| PK-MODEL-006 | `ontology@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey ontology/J9; `tests/unit/ontology/` |
| PK-MODEL-055 | `ontology@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey ontology/J1; `tests/unit/ontology/` |
| PK-MODEL-056 | `ontology@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey ontology/J1; `tests/unit/ontology/` |
| PK-MODEL-057 | `ontology@v1` | P1, P3, P4 | satisfied | P2 verification-2, verification-closure; P3 verification-2; P4 verification-2; journey ontology/J1, ontology/J8; `tests/unit/operations/`, `tests/unit/mcp/` |
| PK-MODEL-051 | `ontology@v1` | P1 | satisfied | P2 verification-2, verification-closure; `tests/unit/ontology/` |
| PK-MODEL-052 | `ontology@v1` | P1 | satisfied | P2 verification-2, verification-closure; `tests/unit/ontology/` |
| PK-MODEL-053 | `ontology@v1` | P1 | satisfied | P2 verification-2, verification-closure; `tests/unit/ontology/` |
| PK-MODEL-054 | `ontology@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey ontology/J1; `tests/unit/ontology/` |
| PK-MODEL-058 | `ontology@v1` | P1 | satisfied | P2 verification-2, verification-closure; `tests/unit/ontology/` |
| PK-MODEL-059 | `ontology@v1` | P1 | satisfied | P2 verification-2, verification-closure; `tests/unit/ontology/` |
| PK-MODEL-060 | `ontology@v1` | P1 | satisfied | P2 verification-2, verification-closure; `tests/unit/ontology/` |
| PK-MODEL-010 | `ontology@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey ontology/J3; `tests/unit/validation/` |
| PK-MODEL-011 | `ontology@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey ontology/J4; `tests/unit/validation/` |
| PK-MODEL-012 | `ontology@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey ontology/J3, ontology/J5, ontology/J7; `tests/unit/validation/` |
| PK-MODEL-013 | `ontology@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey ontology/J3; `tests/unit/validation/` |
| PK-MODEL-075 | `ontology@v1` | P1 | satisfied | P2 verification-2, verification-closure; `tests/unit/validation/` |
| PK-MODEL-014 | `ontology@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey ontology/J3; `tests/unit/validation/` |
| PK-MODEL-015 | `ontology@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey ontology/J3; `tests/unit/validation/` |
| PK-MODEL-016 | `ontology@v1` | P1 | satisfied | P2 verification-2, verification-closure; `tests/acceptance/ontology/` |
| PK-MODEL-061 | `ontology@v1` | P1, P3 | satisfied | P2 verification-2, verification-closure; P3 verification-2; journey ontology/J2, ontology/J3; `tests/unit/validation/`, `tests/unit/mcp/` |
| PK-MODEL-062 | `ontology@v1` | P1, P3 | satisfied | P2 verification-2, verification-closure; P3 verification-2; journey ontology/J3; `tests/unit/serving/`, `tests/unit/mcp/` |
| PK-MODEL-063 | `ontology@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey ontology/J3; `tests/unit/validation/` |
| PK-MODEL-046 | `ontology@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey ontology/J4; `tests/unit/validation/` |
| PK-MODEL-047 | `ontology@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey ontology/J4; `tests/unit/validation/` |
| PK-MODEL-048 | `ontology@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey ontology/J4; `tests/unit/validation/` |
| PK-MODEL-049 | `ontology@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey ontology/J4; `tests/unit/serving/` |
| PK-MODEL-050 | `ontology@v1` | P1, P5 | satisfied | P2 verification-2, verification-closure; P5 verification-1 (round 1, at `8f797c29`); journey ontology/J7, ont/J7 |
| PK-MODEL-064 | `ontology@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey ontology/J4; `tests/unit/validation/` |
| PK-MODEL-065 | `ontology@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey ontology/J4; `tests/unit/validation/` |
| PK-MODEL-066 | `ontology@v1` | P1, P4 | satisfied | P2 verification-2, verification-closure; P4 verification-2; journey ontology/J4; `tests/unit/validation/`, `tests/unit/inheritance/` |
| PK-MODEL-044 | `ontology@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey ontology/J5; `tests/unit/selectors/` |
| PK-MODEL-045 | `ontology@v1` | P1, P3 | satisfied | P2 verification-2, verification-closure; P3 verification-2; journey ontology/J5; `tests/unit/selectors/`, `tests/unit/mcp/` |
| PK-MODEL-067 | `ontology@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey ontology/J5; `tests/unit/selectors/` |
| PK-MODEL-068 | `ontology@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey ontology/J5; `tests/unit/selectors/` |
| PK-MODEL-069 | `ontology@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey ontology/J5; `tests/unit/selectors/` |
| PK-MODEL-020 | `ontology@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey ontology/J10; `tests/unit/validation/` |
| PK-MODEL-021 | `ontology@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey ontology/J6; `tests/unit/selectors/` |
| PK-MODEL-022 | `ontology@v1` | P4 | satisfied | P4 verification-2; journey ontology/J6; `tests/unit/inheritance/` |
| PK-MODEL-023 | `ontology@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey ontology/J6; `tests/unit/validation/` |
| PK-MODEL-070 | `ontology@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey ontology/J1, ontology/J10; `tests/unit/validation/` |
| PK-MODEL-071 | `ontology@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey ontology/J6; `tests/unit/validation/` |
| PK-MODEL-030 | `ontology@v1` | P1 | satisfied | P2 verification-2, verification-closure; `tests/unit/ontology/` |
| PK-MODEL-031 | `ontology@v1` | — | not applicable | optional; no semantic-web projection ships in v1 (P2 traceability); `tests/acceptance/ontology/` |
| PK-MODEL-040 | `ontology@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey ontology/J8; `tests/unit/validation/` |
| PK-MODEL-041 | `ontology@v1` | P1, P4 | satisfied | P2 verification-2, verification-closure; P4 verification-2; journey ontology/J8; `tests/unit/validation/`, `tests/unit/inheritance/` |
| PK-MODEL-042 | `ontology@v1` | — | not applicable | review criterion, nothing to build (P2 traceability); `tests/acceptance/ontology/` |
| PK-MODEL-043 | `ontology@v1` | P1 | satisfied | P2 verification-2, verification-closure; `tests/acceptance/ontology/` |
| PK-MODEL-072 | `ontology@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey ontology/J8; `tests/unit/validation/` |
| PK-MODEL-073 | `ontology@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey ontology/J8; `tests/unit/validation/` |
| PK-MODEL-074 | `ontology@v1` | P4 | satisfied | P4 verification-2; journey ontology/J8; `tests/unit/inheritance/`, `tests/unit/validation/` |
| PK-MODEL-076 | `ontology@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey ontology/J8; `tests/unit/validation/` |

### `repository-storage@v1` (38 rows)

| ID | Specification | Delivered by | Status | Evidence |
|---|---|---|---|---|
| PK-PROD-001 | `repository-storage@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey repository-storage/J1, repository-storage/J9; `tests/unit/repository/` |
| PK-PROD-020 | `repository-storage@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey repository-storage/J11 |
| PK-STORE-001 | `repository-storage@v1` | P1 | satisfied under an interim reading: nested repository target (P2 R-04) | P2 verification-2, verification-closure; journey repository-storage/J10; `tests/unit/repository/` |
| PK-STORE-002 | `repository-storage@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey repository-storage/J1, repository-storage/J2; `tests/unit/repository/` |
| PK-STORE-003 | `repository-storage@v1` | P1, P3, P4 | satisfied | P2 verification-2, verification-closure; P3 verification-2; P4 verification-2; journey repository-storage/J3; `tests/unit/serving/`, `tests/unit/inheritance/` |
| PK-STORE-004 | `repository-storage@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey repository-storage/J1, repository-storage/J3 |
| PK-STORE-042 | `repository-storage@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey repository-storage/J1, repository-storage/J10; `tests/unit/config/` |
| PK-STORE-043 | `repository-storage@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey repository-storage/J10; `tests/unit/repository/` |
| PK-STORE-044 | `repository-storage@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey repository-storage/J10; `tests/unit/repository/` |
| PK-STORE-045 | `repository-storage@v1` | P1 | satisfied under an interim reading: N-03 (P2) | P2 verification-2, verification-closure; journey repository-storage/J1; `tests/unit/repository/` |
| PK-STORE-046 | `repository-storage@v1` | P1 | satisfied under an interim reading: N-03 (P2) | P2 verification-2, verification-closure; journey repository-storage/J1, repository-storage/J11, repository-storage/J14; `tests/unit/repository/` |
| PK-STORE-047 | `repository-storage@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey repository-storage/J2; `tests/unit/repository/` |
| PK-STORE-010 | `repository-storage@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey repository-storage/J4, repository-storage/J13; `tests/unit/text/` |
| PK-STORE-011 | `repository-storage@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey repository-storage/J1, repository-storage/J5; `tests/unit/text/` |
| PK-STORE-012 | `repository-storage@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey repository-storage/J5; `tests/unit/text/` |
| PK-STORE-013 | `repository-storage@v1` | P1 | satisfied | R-01 re-checked by the integration owner; residual race FU-01; P2 verification-2, verification-closure; journey repository-storage/J6; `tests/unit/paths/` |
| PK-STORE-048 | `repository-storage@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey repository-storage/J13; `tests/unit/text/` |
| PK-STORE-049 | `repository-storage@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey repository-storage/J4, repository-storage/J5, repository-storage/J13; `tests/unit/text/` |
| PK-STORE-050 | `repository-storage@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey repository-storage/J4; `tests/unit/operations/` |
| PK-STORE-051 | `repository-storage@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey repository-storage/J5; `tests/unit/text/` |
| PK-STORE-052 | `repository-storage@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey repository-storage/J5; `tests/unit/text/` |
| PK-STORE-053 | `repository-storage@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey repository-storage/J1, repository-storage/J5; `tests/unit/text/` |
| PK-STORE-054 | `repository-storage@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey repository-storage/J1, repository-storage/J5; `tests/unit/repository/` |
| PK-STORE-055 | `repository-storage@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey repository-storage/J6; `tests/unit/paths/` |
| PK-STORE-020 | `repository-storage@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey repository-storage/J4; `tests/unit/paths/` |
| PK-STORE-021 | `repository-storage@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey repository-storage/J7, repository-storage/J12; `tests/unit/writes/` |
| PK-STORE-022 | `repository-storage@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey repository-storage/J7; `tests/unit/writes/` |
| PK-STORE-056 | `repository-storage@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey repository-storage/J12; `tests/unit/writes/` |
| PK-STORE-057 | `repository-storage@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey repository-storage/J4, repository-storage/J7; `tests/unit/writes/` |
| PK-STORE-058 | `repository-storage@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey repository-storage/J4; `tests/unit/paths/` |
| PK-STORE-059 | `repository-storage@v1` | P1 | satisfied | P2 verification-2, verification-closure; `tests/unit/paths/` |
| PK-STORE-060 | `repository-storage@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey repository-storage/J1; `tests/unit/operations/` |
| PK-STORE-030 | `repository-storage@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey repository-storage/J1; `tests/unit/generator/` |
| PK-STORE-031 | `repository-storage@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey repository-storage/J1, repository-storage/J8; `tests/unit/validation/` |
| PK-STORE-061 | `repository-storage@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey repository-storage/J8; `tests/unit/validation/` |
| PK-STORE-040 | `repository-storage@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey repository-storage/J9; `tests/unit/paths/` |
| PK-STORE-041 | `repository-storage@v1` | P1, P4 | satisfied | P2 verification-2, verification-closure; P4 verification-2; journey repository-storage/J9; `tests/unit/repository/`, `tests/unit/serving/` |
| PK-STORE-062 | `repository-storage@v1` | P1, P4 | specification inconsistency: revision scope | item-set-wide flag against `revision.schema.json`; P2 verification-2; P2 verification-2, verification-closure; P4 verification-2; journey repository-storage/J9; `tests/unit/repository/`, `tests/unit/serving/` |

### `content-kinds@v1` (71 rows)

| ID | Specification | Delivered by | Status | Evidence |
|---|---|---|---|---|
| PK-CONT-001 | `content-kinds@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey content-kinds/J1, content-kinds/J3; `tests/unit/serving/` |
| PK-CONT-002 | `content-kinds@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey content-kinds/J1; `tests/unit/kinds/` |
| PK-CONT-003 | `content-kinds@v1` | P1, P4 | satisfied | P2 verification-2, verification-closure; P4 verification-2; journey content-kinds/J3; `tests/unit/serving/`, `tests/unit/inheritance/` |
| PK-CONT-004 | `content-kinds@v1` | P1, P3 | satisfied | P2 verification-2, verification-closure; P3 verification-2; journey content-kinds/J6; `tests/unit/kinds/`, `tests/unit/serving/` |
| PK-CONT-013 | `content-kinds@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey content-kinds/J1, content-kinds/J3; `tests/unit/serving/` |
| PK-CONT-014 | `content-kinds@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey content-kinds/J1; `tests/unit/kinds/` |
| PK-CONT-015 | `content-kinds@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey content-kinds/J2; `tests/unit/serving/` |
| PK-CONT-016 | `content-kinds@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey content-kinds/J3; `tests/unit/serving/` |
| PK-CONT-021 | `content-kinds@v1` | P1, P4 | specification inconsistency: D-06 | rule skipped for amending Standards; P2 verification-2; P2 verification-2, verification-closure; P4 verification-2; journey content-kinds/J1, content-kinds/J6; `tests/unit/kinds/`, `tests/unit/inheritance/` |
| PK-STD-001 | `content-kinds@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey content-kinds/J1; `tests/unit/kinds/` |
| PK-STD-002 | `content-kinds@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey content-kinds/J3; `tests/unit/serving/` |
| PK-STD-003 | `content-kinds@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey content-kinds/J4, content-kinds/J5; `tests/unit/kinds/` |
| PK-STD-004 | `content-kinds@v1` | P1 | satisfied | P2 verification-2, verification-closure; `tests/unit/ontology/` |
| PK-STD-005 | `content-kinds@v1` | P3 | satisfied | P3 verification-2; journey content-kinds/J6; `tests/unit/serving/` |
| PK-STD-006 | `content-kinds@v1` | P1, P4 | satisfied under an interim reading: D-06 (P2) | P2 verification-2, verification-closure; P4 verification-2; journey content-kinds/J11; `tests/unit/kinds/`, `tests/unit/inheritance/` |
| PK-STD-007 | `content-kinds@v1` | P4 | satisfied | P4 verification-2; journey content-kinds/J11; `tests/unit/inheritance/` |
| PK-PROC-001 | `content-kinds@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey content-kinds/J2; `tests/unit/kinds/` |
| PK-PROC-002 | `content-kinds@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey content-kinds/J2; `tests/unit/kinds/` |
| PK-PROC-003 | `content-kinds@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey content-kinds/J2; `tests/unit/kinds/` |
| PK-PROC-004 | `content-kinds@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey content-kinds/J2 |
| PK-PROC-005 | `content-kinds@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey content-kinds/J2; `tests/unit/serving/` |
| PK-PROC-006 | `content-kinds@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey content-kinds/J2; `tests/unit/generator/` |
| PK-PROD-021 | `content-kinds@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey content-kinds/J2 |
| PK-PROC-007 | `content-kinds@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey content-kinds/J2; `tests/unit/kinds/` |
| PK-PROC-009 | `content-kinds@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey content-kinds/J10; `tests/unit/kinds/` |
| PK-PROC-010 | `content-kinds@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey content-kinds/J10 |
| PK-PROC-011 | `content-kinds@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey content-kinds/J10; `tests/unit/kinds/` |
| PK-PROC-012 | `content-kinds@v1` | P1 | specification inconsistency: IL1-04 | implemented as any state of the process; P2 verification-2; P2 verification-2, verification-closure; journey content-kinds/J10; `tests/unit/kinds/` |
| PK-SKILL-001 | `content-kinds@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey content-kinds/J1; `tests/unit/kinds/` |
| PK-SKILL-002 | `content-kinds@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey content-kinds/J1, content-kinds/J8; `tests/unit/serving/` |
| PK-SKILL-003 | `content-kinds@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey content-kinds/J8; `tests/unit/serving/` |
| PK-SKILL-004 | `content-kinds@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey content-kinds/J8; `tests/unit/kinds/` |
| PK-SKILL-005 | `content-kinds@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey content-kinds/J1; `tests/unit/kinds/` |
| PK-SKILL-006 | `content-kinds@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey content-kinds/J1; `tests/unit/kinds/` |
| PK-SKILL-007 | `content-kinds@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey content-kinds/J1; `tests/unit/kinds/` |
| PK-SKILL-008 | `content-kinds@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey content-kinds/J1; `tests/unit/kinds/` |
| PK-SKILL-009 | `content-kinds@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey content-kinds/J1; `tests/unit/kinds/` |
| PK-SKILL-010 | `content-kinds@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey content-kinds/J1; `tests/unit/kinds/` |
| PK-SKILL-011 | `content-kinds@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey content-kinds/J1; `tests/unit/kinds/` |
| PK-SKILL-012 | `content-kinds@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey content-kinds/J1; `tests/unit/kinds/` |
| PK-SKILL-013 | `content-kinds@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey content-kinds/J1; `tests/unit/kinds/` |
| PK-SKILL-014 | `content-kinds@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey content-kinds/J8; `tests/unit/serving/` |
| PK-SKILL-015 | `content-kinds@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey content-kinds/J8; `tests/unit/kinds/` |
| PK-SKILL-016 | `content-kinds@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey content-kinds/J8; `tests/unit/serving/` |
| PK-CAT-001 | `content-kinds@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey content-kinds/J7 |
| PK-CAT-002 | `content-kinds@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey content-kinds/J1, content-kinds/J4; `tests/unit/kinds/` |
| PK-CAT-003 | `content-kinds@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey content-kinds/J4; `tests/unit/kinds/` |
| PK-CAT-004 | `content-kinds@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey content-kinds/J7; `tests/unit/kinds/` |
| PK-CAT-005 | `content-kinds@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey content-kinds/J4; `tests/unit/kinds/` |
| PK-CAT-006 | `content-kinds@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey content-kinds/J7; `tests/unit/kinds/` |
| PK-PROD-010 | `content-kinds@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey content-kinds/J5; `tests/unit/kinds/` |
| PK-DEC-001 | `content-kinds@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey content-kinds/J5; `tests/unit/kinds/` |
| PK-DEC-002 | `content-kinds@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey content-kinds/J5; `tests/unit/serving/` |
| PK-DEC-003 | `content-kinds@v1` | P1 | satisfied | P2 verification-2, verification-closure; `tests/unit/kinds/` |
| PK-DEC-004 | `content-kinds@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey content-kinds/J5 |
| PK-DEC-005 | `content-kinds@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey content-kinds/J5; `tests/unit/kinds/` |
| PK-DEC-006 | `content-kinds@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey content-kinds/J5; `tests/unit/kinds/` |
| PK-DOC-001 | `content-kinds@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey content-kinds/J9; `tests/unit/kinds/` |
| PK-DOC-002 | `content-kinds@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey content-kinds/J9; `tests/unit/serving/` |
| PK-DOC-003 | `content-kinds@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey content-kinds/J9; `tests/unit/kinds/` |
| PK-DOC-004 | `content-kinds@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey content-kinds/J9; `tests/unit/kinds/` |
| PK-DOC-005 | `content-kinds@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey content-kinds/J9; `tests/unit/text/` |
| PK-CONT-010 | `content-kinds@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey content-kinds/J1, content-kinds/J4; `tests/unit/validation/` |
| PK-CONT-011 | `content-kinds@v1` | P1 | satisfied under an interim reading: N-09, N-24 (P3) | questioned by proof finding F-01 (OD-59); P2 verification-2, verification-closure; journey content-kinds/J4; `tests/unit/serving/` |
| PK-CONT-012 | `content-kinds@v1` | P1, P3 | satisfied | P2 verification-2, verification-closure; P3 verification-2; journey content-kinds/J2; `tests/unit/operations/`, `tests/unit/mcp/` |
| PK-CONT-017 | `content-kinds@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey content-kinds/J1; `tests/unit/validation/` |
| PK-CONT-018 | `content-kinds@v1` | P1 | satisfied under an interim reading: N-09, N-24 (P3) | questioned by proof finding F-01 (OD-59); P2 verification-2, verification-closure; journey content-kinds/J4; `tests/unit/serving/` |
| PK-CONT-019 | `content-kinds@v1` | P1, P3 | satisfied | P2 verification-2, verification-closure; P3 verification-2; journey content-kinds/J1; `tests/unit/validation/`, `tests/unit/serving/` |
| PK-CONT-020 | `content-kinds@v1` | P1 | satisfied under an interim reading: E-01 (P2) | P2 verification-2, verification-closure; journey content-kinds/J1; `tests/unit/operations/` |
| PK-CONT-022 | `content-kinds@v1` | P1, P3 | satisfied | P2 verification-2, verification-closure; P3 verification-2; journey content-kinds/J2; `tests/unit/operations/`, `tests/unit/mcp/` |
| PK-CONT-023 | `content-kinds@v1` | P1, P4 | satisfied | P2 verification-2, verification-closure; P4 verification-2; journey content-kinds/J11; `tests/unit/kinds/`, `tests/unit/inheritance/` |

### `cli@v1` (75 rows)

| ID | Specification | Delivered by | Status | Evidence |
|---|---|---|---|---|
| PK-PROD-005 | `cli@v1` | P2, P3, P5 | satisfied | P2 verification-2, verification-closure; P3 verification-2; P5 verification-1 (round 1, at `8f797c29`); journey cli/J1, cli/J2, cli/J5; `tests/unit/mcp/` |
| PK-PROD-012 | `cli@v1` | P2 | satisfied | P2 verification-2, verification-closure; journey cli/J2, cli/J14; `tests/unit/operations/` |
| PK-CLI-001 | `cli@v1` | P2, P3 | satisfied | P2 verification-2, verification-closure; P3 verification-2; journey cli/J2, cli/J5; `tests/unit/operations/`, `tests/unit/conformance/` |
| PK-CLI-002 | `cli@v1` | P2 | satisfied under an interim reading: E-02 (P2) | P2 verification-2, verification-closure; journey cli/J1, cli/J2, cli/J12 |
| PK-CLI-003 | `cli@v1` | P2 | satisfied | P2 verification-2, verification-closure; journey cli/J2, cli/J3, cli/J4; `tests/unit/kernel/` |
| PK-CLI-004 | `cli@v1` | P2, P4, P7 | satisfied | P2 verification-2, verification-closure; P4 verification-2; P7 verification-2; journey cli/J1, cli/J2, cli/J4; `tests/unit/writes/`, `tests/unit/operations/` |
| PK-CLI-005 | `cli@v1` | P2, P4 | satisfied | P2 verification-2, verification-closure; P4 verification-2; journey cli/J4; `tests/unit/serving/`, `tests/unit/inheritance/` |
| PK-CLI-006 | `cli@v1` | P2 | satisfied | P2 verification-2, verification-closure; journey cli/J1; `tests/unit/paths/` |
| PK-CLI-007 | `cli@v1` | P3 | satisfied | P3 verification-2; journey cli/J5; `tests/unit/mcp/` |
| PK-CLI-044 | `cli@v1` | P4 | satisfied | P4 verification-2; journey cli/J4; `tests/unit/operations/`, `tests/unit/inheritance/` |
| PK-CLI-021 | `cli@v1` | P2 | satisfied | P2 verification-2, verification-closure; journey cli/J10; `tests/unit/cli/` |
| PK-CLI-022 | `cli@v1` | P2 | satisfied | P2 verification-2, verification-closure; journey cli/J3, cli/J10; `tests/unit/cli/` |
| PK-CLI-023 | `cli@v1` | P2 | satisfied | P2 verification-2, verification-closure; journey cli/J1, cli/J10; `tests/unit/cli/` |
| PK-CLI-024 | `cli@v1` | P2 | satisfied | P2 verification-2, verification-closure; journey cli/J10; `tests/unit/cli/` |
| PK-CLI-025 | `cli@v1` | P2 | satisfied | P2 verification-2, verification-closure; `tests/unit/cli/` |
| PK-CLI-026 | `cli@v1` | P2 | satisfied | P2 verification-2, verification-closure; journey cli/J10 |
| PK-CLI-049 | `cli@v1` | P2 | satisfied under an interim reading: instance concept as TYPE (P3) | P2 verification-2, verification-closure; journey cli/J12, cli/J13; `tests/unit/cli/` |
| PK-CLI-050 | `cli@v1` | P2 | satisfied | P2 verification-2, verification-closure; journey cli/J12, cli/J13, cli/J14 |
| PK-CLI-051 | `cli@v1` | P2 | satisfied | P2 verification-2, verification-closure; journey cli/J13; `tests/unit/cli/` |
| PK-CLI-052 | `cli@v1` | P2, P4, P7 | satisfied | P2 verification-2, verification-closure; P4 verification-2; P7 verification-2; journey cli/J4, cli/J11, mig/J4; `tests/unit/writes/`, `tests/unit/operations/` |
| PK-CLI-053 | `cli@v1` | P2 | satisfied | P2 verification-2, verification-closure; journey cli/J14; `tests/unit/operations/` |
| PK-CLI-054 | `cli@v1` | P2 | satisfied | P2 verification-2, verification-closure; journey cli/J2, cli/J14; `tests/unit/cli/` |
| PK-CLI-055 | `cli@v1` | P2 | satisfied | R-02 re-checked by the integration owner; P2 verification-2, verification-closure; journey cli/J10; `tests/unit/cli/` |
| PK-CLI-027 | `cli@v1` | P2 | satisfied | R-02 re-checked by the integration owner; P2 verification-2, verification-closure; journey cli/J3; `tests/unit/kernel/` |
| PK-CLI-028 | `cli@v1` | P2 | satisfied | P2 verification-2, verification-closure; journey cli/J3; `tests/unit/kernel/` |
| PK-CLI-029 | `cli@v1` | P2 | satisfied | P2 verification-2, verification-closure; `tests/unit/writes/` |
| PK-CLI-030 | `cli@v1` | P2 | satisfied | P2 verification-2, verification-closure; journey cli/J10; `tests/unit/cli/` |
| PK-CLI-031 | `cli@v1` | P2 | satisfied | P2 verification-2, verification-closure; journey cli/J1, cli/J7, cli/J11 |
| PK-CLI-040 | `cli@v1` | P2, P3 | satisfied | P2 verification-2, verification-closure; P3 verification-2; journey cli/J2, cli/J5, cli/J12; `tests/unit/operations/`, `tests/unit/mcp/` |
| PK-CLI-041 | `cli@v1` | P2, P3 | satisfied | P2 verification-2, verification-closure; P3 verification-2; journey cli/J5; `tests/unit/serving/`, `tests/unit/mcp/` |
| PK-CLI-042 | `cli@v1` | P2, P4 | satisfied | P2 verification-2, verification-closure; P4 verification-2; journey cli/J2; `tests/unit/operations/`, `tests/unit/inheritance/` |
| PK-CLI-043 | `cli@v1` | P2, P4 | satisfied | P2 verification-2, verification-closure; P4 verification-2; journey cli/J2; `tests/unit/operations/`, `tests/unit/inheritance/` |
| PK-CLI-008 | `cli@v1` | P2 | satisfied | P2 verification-2, verification-closure; journey cli/J1, cli/J3, cli/J6; `tests/unit/repository/` |
| PK-CLI-009 | `cli@v1` | P2 | satisfied | P2 verification-2, verification-closure; journey cli/J6; `tests/unit/repository/` |
| PK-CLI-010 | `cli@v1` | P2 | satisfied | P2 verification-2, verification-closure; journey cli/J6; `tests/unit/repository/` |
| PK-CLI-011 | `cli@v1` | P2 | satisfied | P2 verification-2, verification-closure; journey cli/J6; `tests/unit/repository/` |
| PK-CLI-038 | `cli@v1` | P2 | satisfied | P2 verification-2, verification-closure; journey cli/J6; `tests/unit/operations/` |
| PK-CLI-039 | `cli@v1` | P2 | satisfied | P2 verification-2, verification-closure; `tests/unit/repository/` |
| PK-CLI-048 | `cli@v1` | P2 | satisfied | P2 verification-2, verification-closure; journey cli/J6; `tests/unit/repository/` |
| PK-CLI-012 | `cli@v1` | P2 | partially satisfied | R-03 second half: `apply` binds `-f` sources outside the repository by absolute path; no closure recorded (P2 verification-2; FU-02); P2 verification-2, verification-closure; journey cli/J7; `tests/unit/writes/` |
| PK-CLI-013 | `cli@v1` | P2 | satisfied | R-01 re-checked by the integration owner; R-03 (`format`) fixed, implementer evidence only; P2 verification-2, verification-closure; journey cli/J7; `tests/unit/writes/` |
| PK-CLI-014 | `cli@v1` | P2 | satisfied | P2 verification-2, verification-closure; journey cli/J1, cli/J7, cli/J14; `tests/unit/writes/` |
| PK-CLI-015 | `cli@v1` | P2 | satisfied | P2 verification-2, verification-closure; journey cli/J7; `tests/unit/operations/` |
| PK-CLI-032 | `cli@v1` | P2 | satisfied | P2 verification-2, verification-closure; journey cli/J7 |
| PK-CLI-033 | `cli@v1` | P2 | satisfied | P2 verification-2, verification-closure; journey cli/J7 |
| PK-CLI-034 | `cli@v1` | P2, P7 | satisfied | P2 verification-2, verification-closure; P7 verification-2; journey cli/J1, cli/J7, mig/J2; `tests/unit/writes/`, `tests/unit/operations/` |
| PK-CLI-035 | `cli@v1` | P2 | satisfied | P2 verification-2, verification-closure; journey cli/J7; `tests/unit/writes/` |
| PK-CLI-036 | `cli@v1` | P2 | satisfied | P2 verification-2, verification-closure; journey cli/J11; `tests/unit/writes/` |
| PK-CLI-037 | `cli@v1` | P2 | satisfied | P2 verification-2, verification-closure; journey cli/J1, cli/J7; `tests/unit/operations/` |
| PK-CLI-016 | `cli@v1` | — | deferred to P9, P10, or host: host | arm64 Linux in WP8-02; x86_64 Linux and macOS on the host; journey cli/J1 |
| PK-CLI-017 | `cli@v1` | P2 | satisfied | P2 verification-2, verification-closure; journey cli/J1; `tests/unit/paths/` |
| PK-CLI-018 | `cli@v1` | — | deferred to P9, P10, or host: host | arm64 Linux in WP8-02; x86_64 Linux and macOS on the host; `tests/acceptance/cli/` |
| PK-CLI-019 | `cli@v1` | — | deferred to P9, P10, or host: host | needs macOS (case-insensitive filesystem); `tests/acceptance/cli/` |
| PK-CLI-020 | `cli@v1` | — | deferred to P9, P10, or host: host | needs macOS black-box runs; `tests/acceptance/cli/` |
| PK-CLI-045 | `cli@v1` | — | deferred to P9, P10, or host: host | arm64 Linux in WP8-02; x86_64 Linux and macOS on the host; `tests/acceptance/cli/` |
| PK-CLI-046 | `cli@v1` | — | deferred to P8 work package: WP8-04 | `Tested platforms` section; journey cli/J1 |
| PK-CLI-047 | `cli@v1` | — | deferred to P8 work package: WP8-01, WP8-04 | no Windows artifact; statement in the notes; `tests/acceptance/cli/` |
| PK-CONFIG-001 | `cli@v1` | P2 | satisfied | P2 verification-2, verification-closure; journey cli/J8; `tests/unit/config/` |
| PK-CONFIG-002 | `cli@v1` | P2 | satisfied | P2 verification-2, verification-closure; journey cli/J8; `tests/unit/config/` |
| PK-CONFIG-003 | `cli@v1` | P2 | satisfied | P2 verification-2, verification-closure; journey cli/J8; `tests/unit/config/` |
| PK-CONFIG-004 | `cli@v1` | P2 | satisfied | P2 verification-2, verification-closure; journey cli/J8; `tests/unit/config/` |
| PK-CONFIG-005 | `cli@v1` | P2 | satisfied | P2 verification-2, verification-closure; journey cli/J8; `tests/unit/config/` |
| PK-CONFIG-006 | `cli@v1` | P2 | satisfied | P2 verification-2, verification-closure; journey cli/J8; `tests/unit/config/` |
| PK-CONFIG-007 | `cli@v1` | P2 | satisfied | P2 verification-2, verification-closure; journey cli/J8; `tests/unit/config/` |
| PK-CONFIG-008 | `cli@v1` | P2 | satisfied | P2 verification-2, verification-closure; journey cli/J8; `tests/unit/config/` |
| PK-OUT-001 | `cli@v1` | P2 | satisfied | R-02 re-checked by the integration owner; P2 verification-2, verification-closure; journey cli/J1, cli/J2, cli/J9 |
| PK-OUT-002 | `cli@v1` | P2 | satisfied | P2 verification-2, verification-closure; journey cli/J2, cli/J9 |
| PK-OUT-003 | `cli@v1` | P2, P5 | satisfied | P2 verification-2, verification-closure; P5 verification-1 (round 1, at `8f797c29`); journey cli/J9, acc/J9, acc/J16; `tests/unit/access/` |
| PK-OUT-004 | `cli@v1` | P2 | satisfied | P2 verification-2, verification-closure; journey cli/J8, cli/J9; `tests/unit/kernel/` |
| PK-OUT-005 | `cli@v1` | P2 | deferred to P8 work package: WP8-01 | `sourceCommit` is forty zeros; stamp at build; P2 verification-2, verification-closure; journey cli/J1; `tests/unit/operations/` |
| PK-OUT-006 | `cli@v1` | P2 | satisfied | P2 verification-2, verification-closure; journey cli/J1, cli/J3, cli/J9; `tests/unit/kernel/` |
| PK-OUT-007 | `cli@v1` | P2 | satisfied | P2 verification-2, verification-closure; journey cli/J2, cli/J4; `tests/unit/kernel/` |
| PK-OUT-008 | `cli@v1` | P2, P5 | partially satisfied | V-06: a raw library warning reaches the log sink on the shared server; fix `62276557` is not merged here (WP8-00); P2 verification-2, verification-closure; P5 verification-1 (round 1, at `8f797c29`); journey cli/J9, acc/J9, acc/J16; `tests/unit/access/` |
| PK-OUT-009 | `cli@v1` | P2 | satisfied | P2 verification-2, verification-closure; journey cli/J8, cli/J9; `tests/unit/kernel/` |
| PK-OUT-010 | `cli@v1` | P2 | satisfied | P2 verification-2, verification-closure; journey cli/J1; `tests/unit/operations/` |

### `mcp-context-serving@v1` (81 rows)

| ID | Specification | Delivered by | Status | Evidence |
|---|---|---|---|---|
| PK-PROD-004 | `mcp-context-serving@v1` | P3, P5 | specification inconsistency: V-03 | frozen `outputSchema` cannot be resolved by a validating client; P3 verification-2; P3 verification-2; P5 verification-1 (round 1, at `8f797c29`); journey mcp/J1, acc/J1; `tests/unit/conformance/` |
| PK-PROD-014 | `mcp-context-serving@v1` | P3 | satisfied | P3 verification-2; journey mcp/J1, mcp/J3; `tests/unit/serving/` |
| PK-PROD-023 | `mcp-context-serving@v1` | P3 | satisfied | P3 verification-2; journey mcp/J1; `tests/unit/conformance/` |
| PK-PROD-025 | `mcp-context-serving@v1` | P3 | satisfied | P3 verification-2; journey mcp/J4; `tests/unit/conformance/` |
| PK-PROD-022 | `mcp-context-serving@v1` | P3 | satisfied | P3 verification-2; journey mcp/J4; `tests/unit/conformance/` |
| PK-MCP-001 | `mcp-context-serving@v1` | P3 | satisfied | P3 verification-2; journey mcp/J1; `tests/unit/mcp/` |
| PK-MCP-002 | `mcp-context-serving@v1` | P3, P5 | satisfied | P3 verification-2; P5 verification-1 (round 1, at `8f797c29`); journey mcp/J1, acc/J1; `tests/unit/mcp/` |
| PK-MCP-003 | `mcp-context-serving@v1` | P3 | satisfied | P3 verification-2; journey mcp/J4; `tests/unit/mcp/` |
| PK-PROD-008 | `mcp-context-serving@v1` | P3 | satisfied | P3 verification-2; journey mcp/J1, mcp/J3; `tests/unit/serving/` |
| PK-MCP-010 | `mcp-context-serving@v1` | P3 | satisfied | P3 verification-2; journey mcp/J1, mcp/J5; `tests/unit/serving/` |
| PK-MCP-011 | `mcp-context-serving@v1` | P3 | specification inconsistency: V-05 | fallback briefing can exceed the budget; P3 verification-2; P3 verification-2; journey mcp/J5; `tests/unit/serving/` |
| PK-MCP-012 | `mcp-context-serving@v1` | P3 | satisfied | P3 verification-2; journey mcp/J5; `tests/unit/serving/` |
| PK-MCP-020 | `mcp-context-serving@v1` | P3 | satisfied | P3 verification-2; journey mcp/J1; `tests/unit/serving/` |
| PK-MCP-021 | `mcp-context-serving@v1` | P3 | satisfied | P3 verification-2; journey mcp/J3; `tests/unit/mcp/` |
| PK-MCP-022 | `mcp-context-serving@v1` | P3 | satisfied | P3 verification-2; journey mcp/J4; `tests/unit/mcp/` |
| PK-MCP-023 | `mcp-context-serving@v1` | P3 | satisfied | P3 verification-2; journey mcp/J3; `tests/unit/serving/` |
| PK-MCP-024 | `mcp-context-serving@v1` | P3 | satisfied | P3 verification-2; journey mcp/J4; `tests/unit/kernel/`, `tests/unit/generator/` |
| PK-MCP-044 | `mcp-context-serving@v1` | P3, P5 | satisfied | P3 verification-2; P5 verification-1 (round 1, at `8f797c29`); journey mcp/J1, mcp/J6; `tests/unit/serving/` |
| PK-MCP-045 | `mcp-context-serving@v1` | P3, P5 | satisfied | P3 verification-2; P5 verification-1 (round 1, at `8f797c29`); journey mcp/J6; `tests/unit/serving/` |
| PK-MCP-043 | `mcp-context-serving@v1` | P3 | satisfied | P3 verification-2; journey mcp/J10; `tests/unit/mcp/` |
| PK-MCP-046 | `mcp-context-serving@v1` | P3 | satisfied | P3 verification-2; journey mcp/J10; `tests/unit/serving/` |
| PK-MCP-047 | `mcp-context-serving@v1` | P3 | satisfied | lock half closed in P4 (P4 verification-1 section 6); P3 verification-2; journey mcp/J10; `tests/unit/serving/` |
| PK-MCP-048 | `mcp-context-serving@v1` | P3 | satisfied | P3 verification-2; journey mcp/J10; `tests/unit/kernel/`, `tests/unit/generator/` |
| PK-MCP-049 | `mcp-context-serving@v1` | P3 | satisfied | P3 verification-2; journey mcp/J7; `tests/unit/serving/` |
| PK-MCP-050 | `mcp-context-serving@v1` | P3 | satisfied | P3 verification-2; journey mcp/J7; `tests/unit/serving/` |
| PK-PROD-006 | `mcp-context-serving@v1` | P3, P4 | satisfied | P3 verification-2; P4 verification-2; journey mcp/J2; `tests/unit/serving/` |
| PK-PROD-007 | `mcp-context-serving@v1` | P3 | satisfied | P3 verification-2; journey mcp/J2; `tests/unit/serving/` |
| PK-MCP-030 | `mcp-context-serving@v1` | P3, P4 | satisfied | P3 verification-2; P4 verification-2; journey mcp/J2; `tests/unit/serving/` |
| PK-MCP-031 | `mcp-context-serving@v1` | P3 | satisfied | P3 verification-2; journey mcp/J2; `tests/unit/serving/` |
| PK-MCP-032 | `mcp-context-serving@v1` | P3, P4 | satisfied | P3 verification-2; P4 verification-2; journey mcp/J2; `tests/unit/serving/` |
| PK-MCP-033 | `mcp-context-serving@v1` | P3 | satisfied | P3 verification-2; journey mcp/J1, mcp/J2; `tests/unit/serving/` |
| PK-MCP-034 | `mcp-context-serving@v1` | P3 | satisfied | P3 verification-2; `tests/unit/serving/` |
| PK-MCP-051 | `mcp-context-serving@v1` | P3, P5 | satisfied | P3 verification-2; P5 verification-1 (round 1, at `8f797c29`); journey mcp/J8; `tests/unit/mcp/` |
| PK-MCP-052 | `mcp-context-serving@v1` | P3 | satisfied | P3 verification-2; journey mcp/J1, mcp/J8; `tests/unit/serving/` |
| PK-MCP-053 | `mcp-context-serving@v1` | P3 | satisfied | P3 verification-2; journey mcp/J8; `tests/unit/serving/` |
| PK-MCP-054 | `mcp-context-serving@v1` | P3, P5 | satisfied | P3 verification-2; P5 verification-1 (round 1, at `8f797c29`); journey mcp/J8; `tests/unit/serving/` |
| PK-MCP-055 | `mcp-context-serving@v1` | P3 | satisfied | P3 verification-2; journey mcp/J8; `tests/unit/serving/` |
| PK-MCP-056 | `mcp-context-serving@v1` | P3 | satisfied | P3 verification-2; journey mcp/J8; `tests/unit/serving/` |
| PK-MCP-057 | `mcp-context-serving@v1` | P5 | satisfied | P5 verification-1 (round 1, at `8f797c29`); journey mcp/J8; `tests/unit/server/` |
| PK-MCP-040 | `mcp-context-serving@v1` | P3, P5 | satisfied | P3 verification-2; P5 verification-1 (round 1, at `8f797c29`); journey mcp/J11; `tests/unit/mcp/`, `tests/unit/server/` |
| PK-MCP-041 | `mcp-context-serving@v1` | P3, P5 | satisfied | P3 verification-2; P5 verification-1 (round 1, at `8f797c29`); journey mcp/J6, mcp/J11, sec/J6; `tests/unit/mcp/` |
| PK-MCP-042 | `mcp-context-serving@v1` | P3, P4 | satisfied under an interim reading: reload race, interim code (P3) | P3 verification-2; P4 verification-2; journey mcp/J2, mcp/J7, mcp/J9; `tests/unit/serving/` |
| PK-MCP-058 | `mcp-context-serving@v1` | P3 | satisfied | P3 verification-2; journey mcp/J1; `tests/unit/mcp/` |
| PK-MCP-059 | `mcp-context-serving@v1` | P3 | satisfied | P3 verification-2; journey mcp/J1; `tests/unit/mcp/` |
| PK-MCP-060 | `mcp-context-serving@v1` | P3 | satisfied | P3 verification-2; journey mcp/J1; `tests/unit/serving/` |
| PK-MCP-061 | `mcp-context-serving@v1` | P3 | satisfied | P3 verification-2; journey mcp/J3; `tests/unit/serving/` |
| PK-MCP-062 | `mcp-context-serving@v1` | P3 | satisfied | P3 verification-2; journey mcp/J7; `tests/unit/serving/` |
| PK-MCP-063 | `mcp-context-serving@v1` | P3 | satisfied | P3 verification-2; journey mcp/J7; `tests/unit/serving/` |
| PK-MCP-064 | `mcp-context-serving@v1` | P3 | satisfied | P3 verification-2; journey mcp/J4; `tests/unit/mcp/` |
| PK-MCP-065 | `mcp-context-serving@v1` | P3 | satisfied | P3 verification-2; journey mcp/J3; `tests/unit/serving/` |
| PK-MCP-066 | `mcp-context-serving@v1` | P3 | satisfied | P3 verification-2; journey mcp/J4; `tests/unit/mcp/` |
| PK-MCP-067 | `mcp-context-serving@v1` | P3 | satisfied | P3 verification-2; journey mcp/J3; `tests/unit/serving/` |
| PK-MCP-068 | `mcp-context-serving@v1` | P3 | satisfied | P3 verification-2; journey mcp/J3; `tests/unit/serving/` |
| PK-MCP-082 | `mcp-context-serving@v1` | P3 | satisfied | P3 verification-2; journey mcp/J1, mcp/J3; `tests/unit/serving/` |
| PK-MCP-083 | `mcp-context-serving@v1` | P3 | satisfied | P3 verification-2; journey mcp/J1; `tests/unit/serving/` |
| PK-MCP-084 | `mcp-context-serving@v1` | P3 | satisfied | P3 verification-2; journey mcp/J1; `tests/unit/serving/` |
| PK-MCP-078 | `mcp-context-serving@v1` | P3 | satisfied | P3 verification-2; journey mcp/J2; `tests/unit/serving/` |
| PK-MCP-079 | `mcp-context-serving@v1` | P3 | satisfied | P3 verification-2; `tests/unit/serving/` |
| PK-MCP-080 | `mcp-context-serving@v1` | P3, P5 | satisfied | P3 verification-2; P5 verification-1 (round 1, at `8f797c29`); journey mcp/J2, acc/J8; `tests/unit/serving/`, `tests/unit/access/` |
| PK-MCP-086 | `mcp-context-serving@v1` | P3 | satisfied | P3 verification-2; journey mcp/J2; `tests/unit/serving/` |
| PK-MCP-090 | `mcp-context-serving@v1` | P3, P4 | satisfied | P3 verification-2; P4 verification-2; journey mcp/J8; `tests/unit/serving/` |
| PK-MCP-074 | `mcp-context-serving@v1` | P3 | satisfied | P3 verification-2; journey mcp/J8; `tests/unit/serving/` |
| PK-MCP-075 | `mcp-context-serving@v1` | P3 | satisfied | P3 verification-2; journey mcp/J8; `tests/unit/serving/` |
| PK-MCP-076 | `mcp-context-serving@v1` | P3 | satisfied | P3 verification-2; journey mcp/J8; `tests/unit/serving/` |
| PK-MCP-077 | `mcp-context-serving@v1` | P3, P5 | satisfied | P3 verification-2; P5 verification-1 (round 1, at `8f797c29`); journey mcp/J8; `tests/unit/mcp/`, `tests/unit/server/` |
| PK-MCP-072 | `mcp-context-serving@v1` | P3 | satisfied | P3 verification-2; journey mcp/J8; `tests/unit/serving/` |
| PK-MCP-073 | `mcp-context-serving@v1` | P3 | satisfied | P3 verification-2; journey mcp/J8; `tests/unit/serving/` |
| PK-MCP-091 | `mcp-context-serving@v1` | P3, P5 | satisfied | P3 verification-2; P5 verification-1 (round 1, at `8f797c29`); journey mcp/J6; `tests/unit/serving/` |
| PK-MCP-069 | `mcp-context-serving@v1` | P3 | satisfied | P3 verification-2; journey mcp/J5; `tests/unit/serving/` |
| PK-MCP-070 | `mcp-context-serving@v1` | P3 | satisfied | P3 verification-2; journey mcp/J1, mcp/J5; `tests/unit/serving/` |
| PK-MCP-071 | `mcp-context-serving@v1` | P3, P5 | satisfied | P3 verification-2; P5 verification-1 (round 1, at `8f797c29`); journey mcp/J11; `tests/unit/mcp/`, `tests/unit/server/` |
| PK-MCP-081 | `mcp-context-serving@v1` | P3, P5 | satisfied under an interim reading: E-04 (P3) | P3 verification-2; P5 verification-1 (round 1, at `8f797c29`); journey mcp/J11; `tests/unit/mcp/`, `tests/unit/server/` |
| PK-MCP-085 | `mcp-context-serving@v1` | P3 | satisfied under an interim reading: E-01 (P3), IL3-04 | P3 verification-2; journey mcp/J10; `tests/unit/mcp/` |
| PK-MCP-088 | `mcp-context-serving@v1` | P3, P5 | satisfied under an interim reading: IL3-06 (P3) | P3 verification-2; P5 verification-1 (round 1, at `8f797c29`); journey mcp/J10; `tests/unit/serving/`, `tests/unit/server/` |
| PK-MCP-089 | `mcp-context-serving@v1` | P3, P4 | satisfied under an interim reading: O-4 (P4) | P3 verification-2; P4 verification-2; journey mcp/J10; `tests/unit/serving/` |
| PK-MCP-092 | `mcp-context-serving@v1` | P3, P4 | satisfied | P3 verification-2; P4 verification-2; journey mcp/J9; `tests/unit/serving/` |
| PK-MCP-087 | `mcp-context-serving@v1` | P3 | satisfied | P3 verification-2; journey mcp/J1; `tests/unit/serving/` |
| PK-PERF-001 | `mcp-context-serving@v1` | P3 | deferred to P8 work package: WP8-03 | smoke without upstreams only (P3 dev note); measure with two locked upstreams; P3 verification-2; journey mcp/J12; `tests/unit/conformance/` |
| PK-PERF-002 | `mcp-context-serving@v1` | P3 | deferred to P8 work package: WP8-03 | smoke without upstreams only (P3 dev note); measure with two locked upstreams; P3 verification-2; journey mcp/J12; `tests/unit/conformance/` |
| PK-PERF-003 | `mcp-context-serving@v1` | P5 | deferred to P8 work package: WP8-03 | smoke only, classified unverifiable in P5 verification-1; smoke of 2026-11-12 on this host: `get_context` p50 392 ms at 50 principals, so the cached objective is missed (OD-56); P5 verification-1 (round 1, at `8f797c29`); journey mcp/J12 |
| PK-PERF-004 | `mcp-context-serving@v1` | P3 | deferred to P9, P10, or host: P9, host (A8-03) | tool and development-host measurement in WP8-03; reference host and release evidence later; P3 verification-2; journey mcp/J12; `tests/unit/conformance/` |

### `inheritance@v1` (48 rows)

| ID | Specification | Delivered by | Status | Evidence |
|---|---|---|---|---|
| PK-PROD-009 | `inheritance@v1` | P4 | satisfied | P4 verification-2; journey inh/J1; `tests/unit/inheritance/` |
| PK-PROD-026 | `inheritance@v1` | P4 | satisfied | P4 verification-2; journey inh/J1, inh/J7 |
| PK-INH-001 | `inheritance@v1` | P4 | satisfied | P4 verification-2; journey inh/J1, inh/J12; `tests/unit/inheritance/`, `tests/unit/config/` |
| PK-INH-002 | `inheritance@v1` | P4 | satisfied | P4 verification-2; journey inh/J1, inh/J5, inh/J6; `tests/unit/operations/`, `tests/unit/inheritance/` |
| PK-INH-003 | `inheritance@v1` | P4 | satisfied | P4 verification-2; journey inh/J1, inh/J7 |
| PK-INH-004 | `inheritance@v1` | P4 | satisfied under an interim reading: N-09 after a mismatch (P4) | P4 verification-2; journey inh/J6; `tests/unit/operations/` |
| PK-INH-032 | `inheritance@v1` | P4 | satisfied | P4 verification-2; journey inh/J12; `tests/unit/inheritance/`, `tests/unit/config/` |
| PK-INH-033 | `inheritance@v1` | P4 | satisfied under an interim reading: O-2 (P4) | P4 verification-2; journey inh/J12; `tests/unit/inheritance/`, `tests/unit/config/` |
| PK-INH-034 | `inheritance@v1` | P4 | satisfied | P4 verification-2; journey inh/J12 |
| PK-INH-035 | `inheritance@v1` | P4 | satisfied | P4 verification-2; journey inh/J6; `tests/unit/inheritance/` |
| PK-INH-036 | `inheritance@v1` | P4 | satisfied | P4 verification-2; journey inh/J1; `tests/unit/operations/` |
| PK-INH-037 | `inheritance@v1` | P4 | satisfied | P4 verification-2; journey inh/J6; `tests/unit/operations/` |
| PK-INH-038 | `inheritance@v1` | P4 | satisfied | P4 verification-2; journey inh/J6; `tests/unit/inheritance/` |
| PK-INH-039 | `inheritance@v1` | P4 | satisfied | P4 verification-2; journey inh/J1, inh/J6; `tests/unit/operations/` |
| PK-INH-040 | `inheritance@v1` | P4 | satisfied | P4 verification-2; journey inh/J1, inh/J9; `tests/unit/inheritance/` |
| PK-INH-041 | `inheritance@v1` | P4 | satisfied under an interim reading: store versus follow, F-02 (P4) | R-01 closed by `942e3d11` after round 2, not re-verified by the verifier; P4 verification-2; journey inh/J11; `tests/unit/operations/`, `tests/unit/inheritance/` |
| PK-INH-042 | `inheritance@v1` | P4 | satisfied | P4 verification-2; journey inh/J9; `tests/unit/operations/`, `tests/unit/inheritance/` |
| PK-INH-043 | `inheritance@v1` | P4 | satisfied | P4 verification-2; journey inh/J5; `tests/unit/operations/`, `tests/unit/inheritance/` |
| PK-INH-044 | `inheritance@v1` | P4 | satisfied under an interim reading: E-02 (P4) | P4 verification-2; journey inh/J4, inh/J9; `tests/unit/operations/`, `tests/unit/inheritance/` |
| PK-INH-045 | `inheritance@v1` | P4 | satisfied under an interim reading: O-4 (P4) | P4 verification-2; journey inh/J9; `tests/unit/inheritance/`, `tests/unit/validation/` |
| PK-INH-010 | `inheritance@v1` | P4 | satisfied | P4 verification-2; journey inh/J1, inh/J4, inh/J11; `tests/unit/inheritance/` |
| PK-INH-011 | `inheritance@v1` | P4 | satisfied | P4 verification-2; journey inh/J1, inh/J2; `tests/unit/inheritance/` |
| PK-INH-012 | `inheritance@v1` | P4 | satisfied | P4 verification-2; journey inh/J1, inh/J2, inh/J10; `tests/unit/inheritance/` |
| PK-INH-013 | `inheritance@v1` | P4 | satisfied | P4 verification-2; journey inh/J3; `tests/unit/inheritance/` |
| PK-INH-014 | `inheritance@v1` | P4 | satisfied | P4 verification-2; journey inh/J4, inh/J11; `tests/unit/inheritance/` |
| PK-INH-015 | `inheritance@v1` | P4 | satisfied | P4 verification-2; journey inh/J1; `tests/unit/inheritance/` |
| PK-INH-016 | `inheritance@v1` | P4 | satisfied | P4 verification-2; journey inh/J5; `tests/unit/inheritance/` |
| PK-INH-046 | `inheritance@v1` | P4 | satisfied under an interim reading: store versus follow, F-02 (P4) | P4 verification-2; journey inh/J1, inh/J11; `tests/unit/inheritance/` |
| PK-INH-047 | `inheritance@v1` | P4 | satisfied under an interim reading: E-03 (P4) | P4 verification-2; journey inh/J11; `tests/unit/inheritance/` |
| PK-INH-048 | `inheritance@v1` | P4 | satisfied under an interim reading: IL4-06, O-3, D-06 (P4) | P4 verification-2; journey inh/J11; `tests/unit/inheritance/` |
| PK-INH-049 | `inheritance@v1` | P4 | satisfied | P4 verification-2; journey inh/J4; `tests/unit/inheritance/` |
| PK-INH-050 | `inheritance@v1` | P4 | satisfied | P4 verification-2; journey inh/J1, inh/J2; `tests/unit/inheritance/` |
| PK-INH-051 | `inheritance@v1` | P4 | satisfied | P4 verification-2; journey inh/J3, inh/J10; `tests/unit/inheritance/` |
| PK-INH-052 | `inheritance@v1` | P4 | satisfied | P4 verification-2; journey inh/J3; `tests/unit/inheritance/` |
| PK-INH-053 | `inheritance@v1` | P4 | satisfied under an interim reading: D-06 (P4) | P4 verification-2; journey inh/J5; `tests/unit/inheritance/` |
| PK-INH-054 | `inheritance@v1` | P4 | satisfied | P4 verification-2; journey inh/J2; `tests/unit/generator/`, `tests/unit/inheritance/` |
| PK-INH-055 | `inheritance@v1` | P4 | satisfied | P4 verification-2; journey inh/J1, inh/J10; `tests/unit/inheritance/` |
| PK-INH-056 | `inheritance@v1` | P4 | satisfied | P4 verification-2; `tests/acceptance/inheritance/` |
| PK-INH-020 | `inheritance@v1` | P4 | satisfied | P4 verification-2; journey inh/J5; `tests/unit/operations/`, `tests/unit/inheritance/` |
| PK-INH-021 | `inheritance@v1` | P4 | satisfied | P4 verification-2; journey inh/J1, inh/J5, inh/J7 |
| PK-INH-057 | `inheritance@v1` | P4 | satisfied under an interim reading: E-01 (P4) | P4 verification-2; journey inh/J1, inh/J5, inh/J9; `tests/unit/operations/`, `tests/unit/inheritance/` |
| PK-INH-058 | `inheritance@v1` | P4 | satisfied | P4 verification-2; `tests/unit/operations/`, `tests/unit/inheritance/` |
| PK-INH-030 | `inheritance@v1` | P5 | satisfied | P5 verification-1 (round 1, at `8f797c29`); journey inh/J8; `tests/unit/access/` |
| PK-INH-031 | `inheritance@v1` | P5 | satisfied | P5 verification-1 (round 1, at `8f797c29`); journey inh/J8; `tests/unit/access/` |
| PK-INH-059 | `inheritance@v1` | P4, P5 | satisfied | P4 verification-2; P5 verification-1 (round 1, at `8f797c29`); journey inh/J8; `tests/unit/inheritance/`, `tests/unit/validation/` |
| PK-INH-060 | `inheritance@v1` | P5 | satisfied | P5 verification-1 (round 1, at `8f797c29`); journey inh/J8; `tests/unit/access/` |
| PK-INH-061 | `inheritance@v1` | P4, P5 | satisfied | P4 verification-2; P5 verification-1 (round 1, at `8f797c29`); journey inh/J8; `tests/unit/inheritance/`, `tests/unit/access/` |
| PK-INH-062 | `inheritance@v1` | P4 | satisfied | P4 verification-2; journey inh/J8; `tests/unit/inheritance/` |

### `access-control@v1` (45 rows)

| ID | Specification | Delivered by | Status | Evidence |
|---|---|---|---|---|
| PK-PROD-011 | `access-control@v1` | P5 | partially satisfied | V-02, V-03 (blocking), V-04: results of a readable item depend on unreadable items; open (WP8-00); P5 verification-1 (round 1, at `8f797c29`); journey acc/J1, acc/J6; `tests/unit/serving/` |
| PK-ACC-001 | `access-control@v1` | P5 | satisfied | P5 verification-1 (round 1, at `8f797c29`); journey acc/J13 |
| PK-ACC-010 | `access-control@v1` | P5 | satisfied | P5 verification-1 (round 1, at `8f797c29`); journey acc/J12 |
| PK-ACC-011 | `access-control@v1` | P5 | satisfied | P5 verification-1 (round 1, at `8f797c29`); journey acc/J10; `tests/unit/config/` |
| PK-ACC-012 | `access-control@v1` | P5 | satisfied | P5 verification-1 (round 1, at `8f797c29`); journey acc/J1; `tests/unit/server/` |
| PK-ACC-013 | `access-control@v1` | P5 | satisfied | P5 verification-1 (round 1, at `8f797c29`); journey acc/J1, acc/J2; `tests/unit/server/` |
| PK-ACC-014 | `access-control@v1` | P5 | partially satisfied | V-01 (blocking): a revoked intermediate CA is accepted; fix `62276557` is not merged here (WP8-00); P5 verification-1 (round 1, at `8f797c29`); journey acc/J1, acc/J3 |
| PK-ACC-015 | `access-control@v1` | P5 | satisfied | P5 verification-1 (round 1, at `8f797c29`); journey acc/J4; `tests/unit/server/` |
| PK-ACC-016 | `access-control@v1` | P5 | satisfied | P5 verification-1 (round 1, at `8f797c29`); journey acc/J2, acc/J12, acc/J16 |
| PK-ACC-017 | `access-control@v1` | P5 | satisfied | P5 verification-1 (round 1, at `8f797c29`); `tests/unit/serving/` |
| PK-ACC-018 | `access-control@v1` | P5 | satisfied | P5 verification-1 (round 1, at `8f797c29`); journey acc/J7; `tests/unit/access/` |
| PK-ACC-034 | `access-control@v1` | P5 | satisfied under an interim reading: N-01 (P3), E-01 (P5) | P5 verification-1 (round 1, at `8f797c29`); journey acc/J1, acc/J10, acc/J11; `tests/unit/config/` |
| PK-ACC-035 | `access-control@v1` | P5 | satisfied | P5 verification-1 (round 1, at `8f797c29`); journey acc/J4, acc/J5; `tests/unit/server/` |
| PK-ACC-036 | `access-control@v1` | P5 | satisfied under an interim reading: E-03 (P5) | P5 verification-1 (round 1, at `8f797c29`); journey acc/J1, acc/J2; `tests/unit/server/` |
| PK-ACC-037 | `access-control@v1` | P5 | satisfied | P5 verification-1 (round 1, at `8f797c29`); journey acc/J5, acc/J14; `tests/unit/server/` |
| PK-ACC-038 | `access-control@v1` | P5 | partially satisfied | V-01 (blocking): a revoked intermediate CA is accepted; fix `62276557` is not merged here (WP8-00); P5 verification-1 (round 1, at `8f797c29`); journey acc/J1, acc/J3 |
| PK-ACC-039 | `access-control@v1` | P5 | specification inconsistency: V-08 | proxy rejection falls through the chain; P5 verification-1; P5 verification-1 (round 1, at `8f797c29`); journey acc/J4; `tests/unit/server/` |
| PK-ACC-020 | `access-control@v1` | P5 | satisfied | P5 verification-1 (round 1, at `8f797c29`); journey acc/J5, acc/J7, acc/J8; `tests/unit/access/` |
| PK-ACC-021 | `access-control@v1` | P5 | satisfied | P5 verification-1 (round 1, at `8f797c29`); journey acc/J1, acc/J5, acc/J6; `tests/unit/access/` |
| PK-ACC-022 | `access-control@v1` | P5 | satisfied | P5 verification-1 (round 1, at `8f797c29`); journey acc/J9; `tests/unit/access/` |
| PK-ACC-023 | `access-control@v1` | P5 | partially satisfied | V-02, V-03 (blocking), V-04: results of a readable item depend on unreadable items; open (WP8-00); P5 verification-1 (round 1, at `8f797c29`); journey acc/J1, acc/J6; `tests/unit/serving/` |
| PK-ACC-024 | `access-control@v1` | P5 | satisfied under an interim reading: N-17 (P5) | P5 verification-1 (round 1, at `8f797c29`); journey acc/J1, acc/J6; `tests/unit/serving/` |
| PK-ACC-025 | `access-control@v1` | P5 | satisfied | P5 verification-1 (round 1, at `8f797c29`); journey acc/J7; `tests/unit/validation/` |
| PK-ACC-026 | `access-control@v1` | P5 | partially satisfied | V-05: decision records for decisions not made; open (WP8-00); P5 verification-1 (round 1, at `8f797c29`); journey acc/J9, acc/J16; `tests/unit/access/` |
| PK-ACC-027 | `access-control@v1` | P5 | satisfied | P5 verification-1 (round 1, at `8f797c29`); journey acc/J9, ont/J7; `tests/unit/operations/` |
| PK-ACC-040 | `access-control@v1` | P5 | satisfied | P5 verification-1 (round 1, at `8f797c29`); journey acc/J7, acc/J15; `tests/unit/access/` |
| PK-ACC-041 | `access-control@v1` | P5 | satisfied | P5 verification-1 (round 1, at `8f797c29`); journey acc/J7, acc/J8; `tests/unit/access/`, `tests/unit/validation/` |
| PK-ACC-054 | `access-control@v1` | P5 | satisfied | P5 verification-1 (round 1, at `8f797c29`); journey acc/J7; `tests/unit/validation/`, `tests/unit/access/` |
| PK-ACC-043 | `access-control@v1` | P5 | satisfied | P5 verification-1 (round 1, at `8f797c29`); journey acc/J8; `tests/unit/access/` |
| PK-ACC-044 | `access-control@v1` | P5 | satisfied | P5 verification-1 (round 1, at `8f797c29`); journey acc/J8; `tests/unit/access/` |
| PK-ACC-045 | `access-control@v1` | P5 | satisfied | P5 verification-1 (round 1, at `8f797c29`); journey acc/J1, acc/J15; `tests/unit/access/` |
| PK-ACC-046 | `access-control@v1` | P5 | satisfied under an interim reading: local access set, N-21 (P3) | P5 verification-1 (round 1, at `8f797c29`); journey acc/J13; `tests/unit/access/` |
| PK-ACC-049 | `access-control@v1` | P5 | satisfied | P5 verification-1 (round 1, at `8f797c29`); journey acc/J6; `tests/unit/serving/` |
| PK-ACC-053 | `access-control@v1` | P5 | partially satisfied | V-05: decision records for decisions not made; open (WP8-00); P5 verification-1 (round 1, at `8f797c29`); journey acc/J9, acc/J16; `tests/unit/access/` |
| PK-ACC-042 | `access-control@v1` | P5 | satisfied | P5 verification-1 (round 1, at `8f797c29`); journey acc/J9; `tests/unit/operations/` |
| PK-ACC-047 | `access-control@v1` | P5 | satisfied | P5 verification-1 (round 1, at `8f797c29`); journey acc/J9; `tests/unit/operations/` |
| PK-ACC-048 | `access-control@v1` | P5 | satisfied | P5 verification-1 (round 1, at `8f797c29`); journey acc/J14; `tests/unit/operations/` |
| PK-ACC-030 | `access-control@v1` | P5 | satisfied | P5 verification-1 (round 1, at `8f797c29`); journey acc/J10; `tests/unit/server/` |
| PK-ACC-031 | `access-control@v1` | P5 | satisfied | P5 verification-1 (round 1, at `8f797c29`); journey acc/J1, acc/J10 |
| PK-ACC-032 | `access-control@v1` | P5 | satisfied | P5 verification-1 (round 1, at `8f797c29`); journey acc/J10 |
| PK-ACC-033 | `access-control@v1` | P5 | satisfied | P5 verification-1 (round 1, at `8f797c29`); journey acc/J10, acc/J11; `tests/unit/server/` |
| PK-ACC-050 | `access-control@v1` | P5 | satisfied | P5 verification-1 (round 1, at `8f797c29`); journey acc/J10; `tests/unit/server/` |
| PK-ACC-051 | `access-control@v1` | P5 | satisfied | P5 verification-1 (round 1, at `8f797c29`); journey acc/J11; `tests/unit/server/` |
| PK-ACC-052 | `access-control@v1` | P5 | satisfied | P5 verification-1 (round 1, at `8f797c29`); journey acc/J1, acc/J10, mcp/J10; `tests/unit/server/` |
| PK-ACC-055 | `access-control@v1` | P5 | satisfied | P5 verification-1 (round 1, at `8f797c29`); journey acc/J2, acc/J10; `tests/unit/server/` |

### `security@v1` (27 rows)

| ID | Specification | Delivered by | Status | Evidence |
|---|---|---|---|---|
| PK-SEC-001 | `security@v1` | P2, P3, P4, P5 | satisfied | P2 verification-2, verification-closure; P3 verification-2; P4 verification-2; P5 verification-1 (round 1, at `8f797c29`); journey security/J1, security/J2, security/J4; `tests/unit/conformance/` |
| PK-SEC-002 | `security@v1` | P2, P3, P4 | satisfied | P2 verification-2, verification-closure; P3 verification-2; P4 verification-2; journey security/J4; `tests/unit/serving/`, `tests/unit/mcp/` |
| PK-SEC-003 | `security@v1` | P2, P3, P4 | satisfied | P2 verification-2, verification-closure; P3 verification-2; P4 verification-2; journey security/J4; `tests/unit/conformance/` |
| PK-SEC-004 | `security@v1` | P2, P3, P5 | satisfied | R-02 re-checked by the integration owner; P2 verification-2, verification-closure; P3 verification-2; P5 verification-1 (round 1, at `8f797c29`); journey security/J3, mcp/J11; `tests/unit/text/`, `tests/unit/mcp/` |
| PK-SEC-017 | `security@v1` | P2, P3, P5 | satisfied | P2 verification-2, verification-closure; P3 verification-2; P5 verification-1 (round 1, at `8f797c29`); journey security/J3, sec/J9, acc/J11; `tests/unit/config/`, `tests/unit/mcp/` |
| PK-SEC-019 | `security@v1` | P2, P3, P5 | satisfied under an interim reading: N-01 (P3), E-01 (P5) | P2 verification-2, verification-closure; P3 verification-2; P5 verification-1 (round 1, at `8f797c29`); journey security/J3, acc/J11, mcp/J11; `tests/unit/config/`, `tests/unit/mcp/` |
| PK-SEC-020 | `security@v1` | P2, P3, P5 | satisfied | P2 verification-2, verification-closure; P3 verification-2; P5 verification-1 (round 1, at `8f797c29`); journey security/J3, security/J9, sec/J9; `tests/unit/config/`, `tests/unit/mcp/` |
| PK-SEC-021 | `security@v1` | P2, P3, P4, P5 | satisfied under an interim reading: hostile values (P2) | P2 verification-2, verification-closure; P3 verification-2; P4 verification-2; P5 verification-1 (round 1, at `8f797c29`); journey security/J3, mcp/J11; `tests/unit/text/`, `tests/unit/mcp/` |
| PK-SEC-022 | `security@v1` | P2, P3, P5 | partially satisfied | V-06: a raw library warning reaches the log sink on the shared server; fix `62276557` is not merged here (WP8-00); P2 verification-2, verification-closure; P3 verification-2; P5 verification-1 (round 1, at `8f797c29`); journey security/J3, sec/J6, sec/J9; `tests/unit/kernel/`, `tests/unit/mcp/` |
| PK-SEC-005 | `security@v1` | P2, P3, P4, P5 | satisfied | P2 verification-2, verification-closure; P3 verification-2; P4 verification-2; P5 verification-1 (round 1, at `8f797c29`); journey security/J4, security/J8, acc/J12; `tests/unit/conformance/` |
| PK-SEC-018 | `security@v1` | P4 | satisfied | P4 verification-2; journey security/J8; `tests/unit/operations/`, `tests/unit/inheritance/` |
| PK-SEC-010 | `security@v1` | — | deferred to P9, P10, or host: P9, P10, owner (A8-02) | signing and verified installation; journey security/J8 |
| PK-SEC-011 | `security@v1` | P3, P5 | deferred to P8 work package: WP8-01 | lockfile and dependency-record build gate; P3 verification-2; P5 verification-1 (round 1, at `8f797c29`); `tests/unit/kernel/`, `tests/unit/generator/` |
| PK-SEC-012 | `security@v1` | P3, P5 | deferred to P8 work package: WP8-01 | gate: advisory to test, `SECURITY.md` channel; P3 verification-2; P5 verification-1 (round 1, at `8f797c29`); `tests/unit/conformance/` |
| PK-SEC-030 | `security@v1` | — | deferred to P9, P10, or host: P9, P10, owner (A8-02) | signing and verified installation; journey security/J8 |
| PK-SEC-031 | `security@v1` | P3, P5 | deferred to P8 work package: WP8-01 | lockfile and dependency-record build gate; P3 verification-2; P5 verification-1 (round 1, at `8f797c29`); `tests/unit/kernel/`, `tests/unit/generator/` |
| PK-SEC-013 | `security@v1` | P5 | satisfied | P5 verification-1 (round 1, at `8f797c29`); journey security/J6, sec/J6; `tests/unit/server/` |
| PK-SEC-014 | `security@v1` | P5 | satisfied | P5 verification-1 (round 1, at `8f797c29`); journey security/J6, sec/J6; `tests/unit/server/` |
| PK-SEC-023 | `security@v1` | P5 | satisfied | P5 verification-1 (round 1, at `8f797c29`); journey security/J6, sec/J6; `tests/unit/server/`, `tests/unit/config/` |
| PK-SEC-024 | `security@v1` | P5 | satisfied | P5 verification-1 (round 1, at `8f797c29`); journey security/J6, sec/J6; `tests/unit/server/` |
| PK-SEC-025 | `security@v1` | P5 | satisfied | P5 verification-1 (round 1, at `8f797c29`); journey security/J9, sec/J9 |
| PK-SEC-026 | `security@v1` | P5 | satisfied | P5 verification-1 (round 1, at `8f797c29`); journey security/J6, security/J9, sec/J6; `tests/unit/server/` |
| PK-SEC-015 | `security@v1` | P2, P3, P4, P5 | satisfied | P2 verification-2, verification-closure; P3 verification-2; P4 verification-2; P5 verification-1 (round 1, at `8f797c29`); journey security/J5, sec/J5; `tests/unit/cli/`, `tests/unit/conformance/` |
| PK-SEC-016 | `security@v1` | P5 | satisfied | P5 verification-1 (round 1, at `8f797c29`); journey security/J7, sec/J7, acc/J10; `tests/unit/server/` |
| PK-SEC-027 | `security@v1` | P5 | satisfied | P5 verification-1 (round 1, at `8f797c29`); journey security/J6, sec/J6; `tests/unit/server/` |
| PK-SEC-028 | `security@v1` | P2, P4 | satisfied | P2 verification-2, verification-closure; P4 verification-2; journey security/J5; `tests/unit/config/` |
| PK-SEC-029 | `security@v1` | P5 | satisfied | P5 verification-1 (round 1, at `8f797c29`); journey security/J7, sec/J7; `tests/unit/server/` |

### `v0-migration@v1` (32 rows)

| ID | Specification | Delivered by | Status | Evidence |
|---|---|---|---|---|
| PK-MIG-001 | `v0-migration@v1` | P7 | satisfied | P7 verification-2; journey mig/J1, mig/J2; `tests/unit/operations/`, `tests/unit/cli/` |
| PK-MIG-002 | `v0-migration@v1` | P7 | satisfied | P7 verification-2; journey mig/J3; `tests/unit/migration/`, `tests/unit/conformance/` |
| PK-MIG-003 | `v0-migration@v1` | P7 | satisfied | P7 verification-2; journey mig/J1; `tests/unit/operations/` |
| PK-MIG-004 | `v0-migration@v1` | P7 | satisfied | P7 verification-2; journey mig/J4; `tests/unit/writes/` |
| PK-MIG-005 | `v0-migration@v1` | P7 | satisfied | P7 verification-2; journey mig/J5; `tests/unit/migration/` |
| PK-MIG-006 | `v0-migration@v1` | P7 | satisfied | P7 verification-2; journey mig/J6; `tests/unit/migration/` |
| PK-MIG-007 | `v0-migration@v1` | P7 | satisfied | P7 verification-2; journey mig/J2, mig/J6, mig/J8; `tests/unit/conformance/` |
| PK-MIG-008 | `v0-migration@v1` | P7 | satisfied | P7 verification-2; journey mig/J1, mig/J3; `tests/unit/migration/`, `tests/unit/adapters/` |
| PK-MIG-009 | `v0-migration@v1` | P7 | satisfied | P7 verification-2; journey mig/J1, mig/J9; `tests/unit/migration/` |
| PK-MIG-010 | `v0-migration@v1` | P7 | satisfied under an interim reading: E-02 (P7) | P7 verification-2; journey mig/J1; `tests/unit/migration/` |
| PK-MIG-011 | `v0-migration@v1` | P7 | satisfied under an interim reading: E-02, E-05 (P7) | P7 verification-2; journey mig/J3, mig/J6; `tests/unit/migration/` |
| PK-MIG-012 | `v0-migration@v1` | P7 | satisfied | P7 verification-2; journey mig/J2, mig/J9; `tests/unit/migration/`, `tests/unit/cli/` |
| PK-MIG-013 | `v0-migration@v1` | P7 | satisfied | P7 verification-2; journey mig/J2; `tests/unit/writes/` |
| PK-MIG-014 | `v0-migration@v1` | P7 | satisfied | P7 verification-2; journey mig/J2; `tests/unit/migration/` |
| PK-MIG-015 | `v0-migration@v1` | P7 | satisfied | P7 verification-2; journey mig/J2, mig/J6; `tests/unit/migration/` |
| PK-MIG-016 | `v0-migration@v1` | P7 | specification inconsistency: number preservation | RFC 8785 cannot hold every number; P7 verification-2; P7 verification-2; journey mig/J2, mig/J5; `tests/unit/migration/` |
| PK-MIG-017 | `v0-migration@v1` | P7 | satisfied | P7 verification-2; journey mig/J5; `tests/unit/migration/` |
| PK-MIG-018 | `v0-migration@v1` | P7 | satisfied under an interim reading: one dry run, N-01 (P7) | P7 verification-2; journey mig/J6; `tests/unit/migration/`, `tests/unit/operations/` |
| PK-MIG-019 | `v0-migration@v1` | P7 | satisfied under an interim reading: E-01, E-06 (P7) | P7 verification-2; journey mig/J6; `tests/unit/migration/` |
| PK-MIG-027 | `v0-migration@v1` | P7 | satisfied | P7 verification-2; journey mig/J10; `tests/unit/migration/` |
| PK-MIG-020 | `v0-migration@v1` | P7 | satisfied | P7 verification-2; journey mig/J6; `tests/unit/conformance/` |
| PK-MIG-021 | `v0-migration@v1` | P7 | satisfied | P7 verification-2; journey mig/J6; `tests/unit/operations/` |
| PK-MIG-022 | `v0-migration@v1` | P7 | satisfied under an interim reading: E-04 (P7) | P7 verification-2; journey mig/J1; `tests/unit/migration/` |
| PK-MIG-023 | `v0-migration@v1` | P7 | satisfied under an interim reading: E-01 (P7) | P7 verification-2; journey mig/J2, mig/J9; `tests/unit/operations/` |
| PK-MIG-024 | `v0-migration@v1` | P7 | satisfied | P7 verification-2; journey mig/J9; `tests/unit/migration/`, `tests/unit/cli/` |
| PK-MIG-025 | `v0-migration@v1` | P7 | satisfied under an interim reading: E-03 (P7) | P7 verification-2; journey mig/J8; `tests/unit/conformance/` |
| PK-MIG-026 | `v0-migration@v1` | P7 | satisfied | P7 verification-2; journey mig/J8; `tests/unit/generator/` |
| PK-COMPAT-001 | `v0-migration@v1` | P7 | satisfied | P7 verification-2; journey mig/J7; `tests/unit/operations/` |
| PK-COMPAT-002 | `v0-migration@v1` | — | deferred to P8 work package: WP8-04 | break policy and classification in the notes; `tests/acceptance/migration/` |
| PK-COMPAT-003 | `v0-migration@v1` | P7 | satisfied | P7 verification-2; journey mig/J1, mig/J2, mig/J9; `tests/unit/validation/` |
| PK-COMPAT-004 | `v0-migration@v1` | P7 | deferred to P8 work package: WP8-04 | `migrate` seam satisfied (P7 verification-2); `Breaking changes` section open; P7 verification-2; `tests/unit/migration/` |
| PK-COMPAT-005 | `v0-migration@v1` | — | deferred to P8 work package: WP8-04 | break policy and classification in the notes; `tests/acceptance/migration/` |

### `docs/v1` architecture (8 rows)

| ID | Specification | Delivered by | Status | Evidence |
|---|---|---|---|---|
| PK-ARCH-001 | `docs/v1` architecture | P2 | satisfied | `pyproject.toml` `requires-python`; P2 baseline section 4; no verifier row |
| PK-ARCH-002 | `docs/v1` architecture | P2, P7 | satisfied | P2 baseline N-08; P7 verification-1 (adapter check); no verifier row |
| PK-ARCH-010 | `docs/v1` architecture | P2, P3, P5 | satisfied | `tests/unit/test_architecture.py`; P2 verification-1, risks item 6; P3 verification-1, architecture checks |
| PK-ARCH-011 | `docs/v1` architecture | P2, P3, P4, P5 | satisfied | `tests/unit/test_architecture.py`; P2 verification-1, risks item 6 |
| PK-ARCH-012 | `docs/v1` architecture | P1 | satisfied | packaged schemas equal the frozen ones; P2 verification-1, risks item 6 |
| PK-ARCH-013 | `docs/v1` architecture | P1 | satisfied | `tools/generate.py --check`; P2 verification-1, risks item 6 |
| PK-ARCH-014 | `docs/v1` architecture | P4 | satisfied | ADR 0003; P4 verification-1 section 7; no verifier row |
| PK-ARCH-015 | `docs/v1` architecture | P2 | satisfied | no import of another product; P2 and P3 baselines section 4; no verifier row |

### `docs/v1` verification (8 rows)

| ID | Specification | Delivered by | Status | Evidence |
|---|---|---|---|---|
| PK-TEST-001 | `docs/v1` verification | P1 | satisfied | `tests/unit/generator/`, release fixtures; P2 verification-1; no verifier row |
| PK-TEST-002 | `docs/v1` verification | P1 | satisfied | `tests/unit/ontology/`; P2 verification-1; no verifier row |
| PK-TEST-003 | `docs/v1` verification | P4 | satisfied | P4 verification-1 section 5 (matrix observed black-box) |
| PK-TEST-004 | `docs/v1` verification | P3 | satisfied | P3 verification-2, regression probes (determinism, cache) |
| PK-TEST-005 | `docs/v1` verification | P3 | satisfied | P3 verification-2 (CLI parity, 27 combinations); discovery against published schemas |
| PK-TEST-006 | `docs/v1` verification | P5 | partially satisfied | negative matrix in the P5 dev note; V-01 to V-03 of P5 verification-1 add cases whose fixes are open or not merged (WP8-00) |
| PK-TEST-007 | `docs/v1` verification | P2, P3 | satisfied | P2 verification-2 (hostile values, links); P3 verification-1 (hostile arguments) |
| PK-TEST-008 | `docs/v1` verification | P2 | satisfied | `tests/acceptance/conftest.py` (clean environment); no verifier row |

### `docs/v1` release (3 rows)

| ID | Specification | Delivered by | Status | Evidence |
|---|---|---|---|---|
| PK-REL-001 | `docs/v1` release | — | deferred to P9, P10, or host: P9, P10, host | clean tree, checksums, and unsigned SBOM in WP8-01; tag and signatures later |
| PK-REL-002 | `docs/v1` release | — | deferred to P9, P10, or host: P9 | mechanism proven on arm64 Linux in WP8-02; candidates are P9 |
| PK-REL-003 | `docs/v1` release | — | deferred to P9, P10, or host: P10, owner | applies once a tag is published |
