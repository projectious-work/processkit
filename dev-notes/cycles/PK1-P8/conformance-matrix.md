# PK1-P8 — conformance matrix

Cycle: roadmap phase PK1-P8, branch `feat/pk1-p8-beta`.

**This matrix describes the product code of the commit `ad763eb9`**.
It holds the implementation track's corrections for the findings V1-01
and V1-06 to V1-09 of the independent verification round 1 of PK1-P8
([`verification-1.md`](verification-1.md)), merged with `0c77171a`, and
the second correction for V1-06 (link resolution identical on CPython
3.12 to 3.14), merged with `ad763eb9`. That round judged the commit
`c147aa87`. Between `c147aa87` and `ad763eb9`, `spec/`,
`.standards/`, `tests/acceptance`, `tests/golden`, `pyproject.toml`,
`uv.lock`, `ontology/`, and `src/processkit/_data` are unchanged; five
product files, `tools/release/`, unit tests, and records changed
(`implementation-log.md` sections 9 and 10). The commits after
`ad763eb9` change records and documentation only. No verifier has
seen any commit after `c147aa87`.

**The statuses are taken from the verification records.** A status is
the last statement of the verifier of the delivering phase, or, for
the 136 rows that PK1-P8 verification round 1 names, the status of that
report. The integration owner classified no row by his own judgment
and re-verified nothing for this matrix. One exception is stated
openly: the five rows of the findings V1-01 and V1-06 to V1-09
(PK-STORE-013, PK-CLI-027, PK-SEC-004, PK-SEC-011, PK-ARCH-013) moved
to "corrected, closure not independently verified", because their
code changed after the verifier's statement. That status claims
nothing about the correction; verification round 2 decides it.

**PK1-P5 is "corrected, not independently re-verified".** Two
verification rounds of PK1-P5 each found a blocking defect; every
finding was corrected; the corrections of round 2 changed the design
and were not verified again. Every row that PK1-P5 delivers therefore
carries the qualifier "PK1-P5 closure not independently verified
(OD-76)". No PK1-P5 row is presented as accepted.

One row for every normative requirement of the nine frozen
specifications (474) and for the 22 non-normative IDs of `docs/v1`
(PK-PROD-002, -013, -024; PK-ARCH; PK-TEST; PK-REL): 496 rows.
Baseline, owner decisions (OD), and ambiguities (A8):
[`baseline.md`](baseline.md). Work packages (WP8) and follow-ups (FU):
[`plan.md`](plan.md) as amended by
[`plan-amendments.md`](plan-amendments.md).

Bottom line: of 496 rows, 419 are satisfied, 41 are satisfied under an interim
reading that waits for the owner, 9 are corrected without an independent
verification of the correction (4 of PK1-P5, 5 after PK1-P8 verification round
1), 6 are partially satisfied, 9 are blocked by an owner decision, 3 are
deferred to the host or to PK1-P10, 7 are specification inconsistencies, and 2
are not applicable. 94 rows are delivered by PK1-P5 and carry the qualifier
"closure not independently verified (OD-76)"; 74 of them are otherwise
satisfied and 11 satisfied under an interim reading. Every partially satisfied
row names who closes it (section 4). The matrix is not accepted: acceptance
needs the second verification round of PK1-P8, which has not seen the
corrections for V1-01 and V1-06 to V1-09, and the owner's answer on PK1-P5
(OD-76).

## 1. How this matrix was made

- Generator: `matrix-generator/p8-conformance-matrix-generator.py` in
  this directory. It reads its text fragments from its own directory
  and runs from any working directory.
- IDs: extracted by script from `spec/<slug>/v1/requirements.md` and
  from `docs/v1/*.md` (a list item that starts with
  `- **PK-<AREA>-<NNN>:**`; HTML comments removed first). Script
  assertions: 474 IDs in the specifications, all unique; 22 further IDs
  in `docs/v1` that no specification defines; every specification ID
  has at least one row in the traceability matrices of PK1-P2, -P3,
  -P4, -P5, or -P7; 496 unique rows here; no partially satisfied row
  without a named closer.
- **Delivered by:** the phases whose traceability matrix classifies the
  row "in scope" or "in scope (part)". The joint cycle of PK1-P1 and
  PK1-P2 is shown as P1 for `ontology@v1`, `repository-storage@v1`, and
  `content-kinds@v1`, and as P2 for `cli@v1` and `security@v1`.
- **Status:** one of eight values, followed by a qualifier where one
  applies.
  - *satisfied*: the last verifier statement of the delivering phase,
    or the classification of PK1-P8 verification round 1.
  - *satisfied under an interim reading*: satisfied only under the
    named reading, which waits for the owner (baseline section 5).
  - *corrected, closure not independently verified*: a finding of a
    verification was corrected after the last round; no verifier
    checked the correction. This is not "satisfied". Four rows are
    findings of PK1-P5 verification (closed by OD-76); five are the
    rows of the findings V1-01 and V1-06 to V1-09 of PK1-P8
    verification round 1 (closed by verification round 2).
  - *partially satisfied*: a part is shown and a part is open. Section
    4 names who closes it.
  - *blocked by an owner decision*: the row cannot be closed before
    the named decision (plan amendment F5). It is not deferred.
  - *deferred to host or P10*: only the human-controlled host or the
    publication phase can show it; the work package is named.
  - *specification inconsistency*: the frozen text contradicts itself;
    the implemented reading and the proposed change are in baseline
    section 5.
  - *not applicable*: nothing to build, with the rationale.
- **Qualifier "PK1-P5 closure not independently verified (OD-76)":**
  on each of the 94 rows that PK1-P5 delivers, alone or with another
  phase. The verification report lists 75 of them as evidence
  corrections; the other 19 are rows it names in its two other lists.
- **Evidence:** a note where the status needs one; the verification
  report; then the journeys of the row and the unit test directories
  that exist in the tree. Reports are under
  `dev-notes/cycles/PK1-P<n>/`. "P8 verification-1" is
  [`verification-1.md`](verification-1.md) of this directory. The
  PK1-P5 rows cite `verification-2.md` and the section "Verification,
  corrections, and closure state" of the PK1-P5 plan amendments; both
  are on this branch.
- Black-box evidence for every specification is the acceptance suite
  under `tests/acceptance/<area>/`: 1827 tests passed against the
  installed wheel on CPython 3.12, 3.13, and 3.14 on Linux arm64
  ([`artifact-verification.md`](artifact-verification.md), which
  names the commit of its runs; the runs at `5763ed60` precede the
  corrections for V1-01 and V1-06 to V1-09 and are repeated on the
  final candidate). What the
  suite leaves out and why is in `tests/acceptance/DEFERRED-*.md`.
- One difference to the verification report: it lists PK-CLI-036 among
  the rows whose status stays. The earlier matrix had it as
  "satisfied"; this matrix gives the status the report states,
  "satisfied under an interim reading: OD-05".

## 2. Counts

### By status

| Status | Rows | Of these with the OD-76 qualifier |
|---|---|---|
| satisfied | 419 | 74 |
| satisfied under an interim reading | 41 | 11 |
| corrected, closure not independently verified | 9 | 6 |
| partially satisfied | 6 | 0 |
| blocked by an owner decision | 9 | 1 |
| deferred to host or P10 | 3 | 0 |
| specification inconsistency | 7 | 2 |
| not applicable | 2 | 0 |
| **Total** | 496 | 94 |

### By specification

| Source | Rows | sat. | interim | corrected | partial | blocked | deferred | inconsist. | n/a | OD-76 |
|---|---|---|---|---|---|---|---|---|---|---|
| `ontology@v1` | 57 | 55 | 0 | 0 | 0 | 0 | 0 | 0 | 2 | 1 |
| `repository-storage@v1` | 38 | 33 | 3 | 1 | 0 | 0 | 0 | 1 | 0 | 0 |
| `content-kinds@v1` | 71 | 65 | 4 | 0 | 0 | 0 | 0 | 2 | 0 | 0 |
| `cli@v1` | 75 | 64 | 3 | 1 | 4 | 1 | 2 | 0 | 0 | 3 |
| `mcp-context-serving@v1` | 81 | 70 | 5 | 0 | 0 | 4 | 0 | 2 | 0 | 16 |
| `inheritance@v1` | 48 | 38 | 10 | 0 | 0 | 0 | 0 | 0 | 0 | 5 |
| `access-control@v1` | 45 | 35 | 6 | 3 | 0 | 0 | 0 | 1 | 0 | 45 |
| `security@v1` | 27 | 20 | 3 | 2 | 0 | 2 | 0 | 0 | 0 | 21 |
| `v0-migration@v1` | 32 | 23 | 7 | 0 | 0 | 1 | 0 | 1 | 0 | 0 |
| `docs/v1` product | 3 | 2 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 |
| `docs/v1` architecture | 8 | 7 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 2 |
| `docs/v1` verification | 8 | 7 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 1 |
| `docs/v1` release | 3 | 0 | 0 | 0 | 2 | 0 | 1 | 0 | 0 | 0 |
| **Total** | 496 | 419 | 41 | 9 | 6 | 9 | 3 | 7 | 2 | 94 |

Columns: satisfied; satisfied under an interim reading; corrected, closure
not independently verified; partially satisfied; blocked by an owner
decision; deferred to host or P10; specification inconsistency; not
applicable; rows with the qualifier "PK1-P5 closure not independently
verified (OD-76)".

## 3. Summaries per matrix

The roadmap names seven matrices. Six of them partition the 496 rows;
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
  `v0-migration@v1`, the three PK-PROD rows of `docs/v1`, and the
  other PK-ARCH and PK-TEST rows).

| Matrix | Rows | sat. | interim | corrected | partial | blocked | deferred | inconsist. | n/a | OD-76 |
|---|---|---|---|---|---|---|---|---|---|---|
| contract | 299 | 265 | 22 | 3 | 0 | 3 | 0 | 6 | 0 | 20 |
| ontology | 58 | 56 | 0 | 0 | 0 | 0 | 0 | 0 | 2 | 1 |
| security | 28 | 21 | 3 | 2 | 0 | 2 | 0 | 0 | 0 | 21 |
| access-control | 46 | 35 | 6 | 4 | 0 | 0 | 0 | 1 | 0 | 46 |
| inheritance | 49 | 39 | 10 | 0 | 0 | 0 | 0 | 0 | 0 | 5 |
| platform | 16 | 3 | 0 | 0 | 6 | 4 | 3 | 0 | 0 | 1 |
| **Total** | 496 | 419 | 41 | 9 | 6 | 9 | 3 | 7 | 2 | 94 |

What each matrix needs before it passes:

- **contract:** verification round 2 checks the corrections of
  PK-STORE-013 (findings V1-01, V1-07), PK-CLI-027 (V1-06, corrected
  twice), and PK-ARCH-013 (V1-08); the owner decides OD-99 (readers
  open a checked path by path), OD-19
  (output schema, release journey 5, PK-PROD-004), OD-60 (PK-CLI-012),
  OD-69 (PK-COMPAT-002), and OD-58 (PK-PROD-013), and answers the 22
  interim readings and the 6 specification inconsistencies.
- **ontology:** nothing open in the container; OD-01, OD-02, and OD-86
  wait for the owner.
- **security:** PK-SEC-010 and -030 need the signing decision (A8-02);
  three interim readings (PK-SEC-019, -021, -025); the PK1-P5 rows
  need OD-76. Verification round 2 checks the corrections of
  PK-SEC-011 (V1-09) and PK-SEC-004 (V1-06).
- **access-control:** the owner's answer on PK1-P5 (OD-76: a third
  verification round, or written acceptance) for all 46 rows, four of
  which have no other status; OD-55 (V-08, V-09, PK-ACC-039); six
  interim readings.
- **inheritance:** ten interim readings wait for the owner (among them
  OD-89, the R-01 reading). `ssh` sources and a real remote are host
  evidence. The findings V1-01 and V1-07 concern `fetch`; their row is
  PK-STORE-013 in the contract matrix. `fetch` interrupted while Git
  lists references ends `failed` (OD-95).
- **platform:** x86_64 Linux and macOS on the host (WP8-10, after
  OD-75); the reference host and the load model (A8-03, OD-71); the
  tag and the signatures (A8-02); the release candidates (PK1-P9).

### Documentation matrix

Surfaces that the documentation standard and cycle §10 require for a
release, with their state on this branch after the corrections for
the verification findings V1-03, V1-04, V1-05, and V1-10 to V1-13.
"Current" means: describes the v1 implementation of this branch as
observed. Sources of the state: PK1-P8 verification round 1, section
"Documentation" (the guide's quick start and journeys 1, 2, 3, 4, 5,
and 7 ran from the installed wheel), and the corrections named in the
row. The corrections are not yet verified; that is verification round
2.

| Surface | State | Open, and who closes it |
|---|---|---|
| `README.md` (status, install, quick start, compatibility) | current: v0.x is the supported default, the v1 sections are labelled prerelease | — |
| Installation and verification guide, `docs/guide/install.md` | current for an unsigned build from a clone; no verified installation, because nothing is signed | owner: A8-02 |
| Quick start, `docs/guide/quick-start.md` | current; the Git identity prerequisite was added (V1-10) | — |
| The seven release journeys, `docs/guide/journeys.md` | current as documentation, corrected for V1-10 (journey 3, journey 4 setup, prerequisites); one run of an unsigned wheel on Linux arm64; a live harness session and a real identity provider were not run | PK1-P9: the journeys from candidate artifacts on every target |
| CLI reference, `docs/reference/cli.md` and the generated pages | current (generated; `tools/generate.py --check` passes) | — |
| MCP server and tools reference | current (generated) | — |
| MCP setup per harness, `docs/guide/mcp-setup.md` | current; harnesses were registered, no session ran | host or PK1-P9 |
| Inheritance reference, `docs/reference/inheritance.md` | current, regenerated with the correction of V1-01 and V1-07 (section "Private directory"; the remaining window on platforms without descriptor paths is stated); not verified | integration owner: verification round 2; host: the window on macOS (OD-96) |
| Shared-server operation, `docs/guide/shared-server.md`, `docs/reference/shared-server.md` | current, corrected for V1-03 (anonymous access is no authenticator) and V1-04 (performance) | — |
| Security and threat model, `docs/guide/security.md`, `docs/reference/shared-server-security.md` | current, corrected for V1-11: every residual is worded as open | owner: the residuals (OD-40, OD-55, OD-78, OD-81, OD-90) |
| Migration guide, `docs/guide/migration.md`, `docs/reference/migration.md` | partial: no page states that a `SKILL.md` changed after the last write of a run is not refused (FU-11, OD-87) | integration owner, before the final candidate |
| Troubleshooting, authoring, concepts (`docs/guide/`) | current, corrected for V1-10 | — |
| `CHANGELOG.md` | draft entry `Unreleased` for the beta; the alpha history below it keeps a second `[Unreleased]` heading | release commit (A8-07) |
| Release notes `release-notes/v1.0.0-beta.1.md` | draft, corrected for V1-04 and V1-12 | release commit (A8-07) |
| `SECURITY.md` (supported versions, reporting) | current for the prerelease | — |
| `MAINTENANCE.md`, `CONTRIBUTING.md` | current, corrected for V1-10: `MAINTENANCE.md` refers to the list of open decisions without a count; `CONTRIBUTING.md` says that the feature freeze is proposed and not declared | owner: the feature freeze (A8-08) |
| Release build description, `docs/release-build.md` | current: the gates `locked-digests` and `spec-freeze` (freeze tags) are described | — |
| `docs/dependencies.md` | current; checked by the release gate `dependency-record` | — |
| `docs/v1/README.md` | current | — |
| Documentation site `docs-site/` | not current: describes the alpha product | owner: A8-14; host |
| Roadmap evidence links | present for PK1-P0 to PK1-P8 with the dev note of PK1-P8; no status was changed | owner: statuses after the merge (A8-12) |
| Dev note of PK1-P8 | present: `dev-notes/PK1-P8-beta-conformance.md` | — |

Counts: 22 surfaces; current 18, draft 2, partial 1, not current 1.

## 4. Rows that are not plainly "satisfied"

Every row whose status is not "satisfied", with its basis and with the one who
closes it. No row is partially satisfied without a named closer: the
implementation track (a finding in progress), the integration owner, the host,
or the owner.

| ID | Matrix | Status | Basis | Who closes it |
|---|---|---|---|---|
| PK-MODEL-031 | ontology | not applicable | optional; no semantic-web projection ships in v1 (P2 traceability) | — |
| PK-MODEL-042 | ontology | not applicable | review criterion, nothing to build (P2 traceability) | — |
| PK-STORE-001 | contract | satisfied under an interim reading: OD-04 (nested repository target, P2 R-04) | R-04 re-verified in P8 verification-1: `storage.undeclared-path`, category `usage`, exit 2 | owner: accepts the reading or schedules the `@v2` change |
| PK-STORE-045 | contract | satisfied under an interim reading: N-03 (P2) | P2 verification-2, verification-closure | owner: accepts the reading or schedules the `@v2` change |
| PK-STORE-046 | contract | satisfied under an interim reading: N-03 (P2) | P2 verification-2, verification-closure | owner: accepts the reading or schedules the `@v2` change |
| PK-STORE-013 | contract | corrected (V1-01, V1-07), closure not independently verified (PK1-P8 verification round 2) | FU-01 is closed for the write pipeline and for the blob and manifest writes of the upstream cache (re-verified in P8 verification-1). The private Git directory of `fetch` (finding V1-01, major) and the directories it left behind (V1-07) were corrected after that round (`763c17bb`, `4002c5d3`; implementation log section 9). A window remains on platforms without descriptor paths (OD-96). Open beside the findings: readers check a path and then open it by path, so a racing local writer can make processkit read through a link (OD-99); writes are not affected | integration owner: PK1-P8 verification round 2; host: the window on macOS (OD-96); owner: descriptor-based reads (OD-99) |
| PK-STORE-062 | contract | specification inconsistency: revision scope (OD-03) | item-set-wide flag against `revision.schema.json`; P2 verification-2 | owner: the proposed `@v2` change (baseline section 5) |
| PK-CONT-021 | contract | specification inconsistency: D-06 (OD-07) | rule skipped for amending Standards; P2 verification-2 | owner: the proposed `@v2` change (baseline section 5) |
| PK-STD-006 | contract | satisfied under an interim reading: D-06 (P2) | P2 verification-2, verification-closure; P4 verification-2 | owner: accepts the reading or schedules the `@v2` change |
| PK-PROC-012 | contract | specification inconsistency: IL1-04 (OD-06) | implemented as any state of the process; P2 verification-2 | owner: the proposed `@v2` change (baseline section 5) |
| PK-CONT-011 | contract | satisfied under an interim reading: N-09, N-24 (P3) | questioned by proof finding F-01 (OD-59) | owner: accepts the reading or schedules the `@v2` change |
| PK-CONT-018 | contract | satisfied under an interim reading: N-09, N-24 (P3) | questioned by proof finding F-01 (OD-59) | owner: accepts the reading or schedules the `@v2` change |
| PK-CONT-020 | contract | satisfied under an interim reading: E-01 (P2) | P2 verification-2, verification-closure | owner: accepts the reading or schedules the `@v2` change |
| PK-CLI-002 | contract | satisfied under an interim reading: E-02 (P2) | P2 verification-2, verification-closure | owner: accepts the reading or schedules the `@v2` change |
| PK-CLI-049 | contract | satisfied under an interim reading: instance concept as TYPE (P3) | P2 verification-2, verification-closure | owner: accepts the reading or schedules the `@v2` change |
| PK-CLI-027 | contract | corrected (V1-06), closure not independently verified (PK1-P8 verification round 2) | P2 R-02 re-verified in P8 verification-1 (closure verified); the minor finding V1-06 (an internal error under a racing swap) was corrected after that round (`71313b43`, `9925bfd1`; implementation log section 9). The candidate runs at `d25f0450` showed that the correction did not hold on CPython 3.13 and 3.14; corrected again (`9f0160fd`; implementation log section 10). Seen and not changed: a `processkit.toml` that vanishes during root selection would be `cli.internal-error` (OD-100) | integration owner: PK1-P8 verification round 2; implementation track: OD-100 |
| PK-CLI-012 | contract | blocked by an owner decision: OD-60 | second half of P2 R-03: `apply` binds a `-f` source outside the repository by its absolute path; FU-02 is not contract-neutral (P8 implementation log section 3) | owner: OD-60 (a correction, or `cli@v2`) |
| PK-CLI-036 | contract | satisfied under an interim reading: OD-05 | FU-10 (P7 R-02 as changed) re-verified in P8 verification-1 | owner: accepts the reading or schedules the `@v2` change |
| PK-CLI-016 | platform | partially satisfied: Linux arm64 done | `artifact-verification.md` section 2; x86_64 Linux and macOS not run | host: x86_64 Linux and macOS (WP8-10), after the owner's answer to OD-75 |
| PK-CLI-017 | platform | partially satisfied | artifact half shown on Linux arm64 with a `PATH` of `git` and `openssl` and an empty home directory (`artifact-verification.md`; `DEFERRED-part2.md`). A first-use run with a read-only home directory was done once, at `d25f0450`, with the base install on CPython 3.12 only, and passed; it was not run on 3.13 or 3.14, not with the extra `server`, and by no verifier. The other targets are open | integration owner: the read-only home directory on CPython 3.13 and 3.14; host: the other targets (WP8-10) |
| PK-CLI-018 | platform | partially satisfied: Linux arm64 done | `artifact-verification.md` section 2; x86_64 Linux and macOS not run | host: x86_64 Linux and macOS (WP8-10), after the owner's answer to OD-75 |
| PK-CLI-019 | platform | deferred to host (WP8-10) | needs macOS or a case-insensitive filesystem; not run | host: WP8-10, after the owner's answer to OD-75 |
| PK-CLI-020 | platform | deferred to host (WP8-10) | needs black-box runs on macOS (signals, terminal, file locking, file replacement); not run | host: WP8-10, after the owner's answer to OD-75 |
| PK-CLI-045 | platform | partially satisfied: CPython 3.12, 3.13, 3.14 on Linux arm64 | `artifact-verification.md` section 2; other targets not run | host: the other targets (WP8-10), after the owner's answer to OD-75 |
| PK-PROD-004 | contract | specification inconsistency: V-03 (OD-19); PK1-P5 closure not independently verified (OD-76) | frozen `outputSchema` cannot be resolved by a validating client; blocks release journey 5; P3 verification-2 | owner: the proposed `@v2` change (baseline section 5) |
| PK-MCP-011 | contract | specification inconsistency: V-05 (OD-20) | fallback briefing can exceed the budget; P3 verification-2 | owner: the proposed `@v2` change (baseline section 5) |
| PK-MCP-042 | contract | satisfied under an interim reading: reload race, interim code (P3) | P3 verification-2; P4 verification-2 | owner: accepts the reading or schedules the `@v2` change |
| PK-MCP-081 | contract | satisfied under an interim reading: E-04 (P3); PK1-P5 closure not independently verified (OD-76) | P3 verification-2; P5 verification-2; P5 plan amendments, closure state | owner: accepts the reading or schedules the `@v2` change |
| PK-MCP-085 | contract | satisfied under an interim reading: E-01 (P3), IL3-04 | P3 verification-2 | owner: accepts the reading or schedules the `@v2` change |
| PK-MCP-088 | contract | satisfied under an interim reading: IL3-06 (P3); PK1-P5 closure not independently verified (OD-76) | P3 verification-2; P5 verification-2; P5 plan amendments, closure state | owner: accepts the reading or schedules the `@v2` change |
| PK-MCP-089 | contract | satisfied under an interim reading: O-4 (P4) | P3 verification-2; P4 verification-2 | owner: accepts the reading or schedules the `@v2` change |
| PK-PERF-001 | platform | blocked by an owner decision: A8-03 | reference host missing; development host: met (`performance.md` section 1) | owner: A8-03 (reference host) |
| PK-PERF-002 | platform | blocked by an owner decision: A8-03 | reference host missing; development host: met in the steady state, not met for two seconds after a change of the working copy (`performance.md` sections 1 and 5.7; OD-93) | owner: A8-03, OD-93 |
| PK-PERF-003 | platform | blocked by an owner decision: A8-03 and OD-71; PK1-P5 closure not independently verified (OD-76) | reference host missing and load model undecided; development host: cached objective not met under the literal closed loop (p95 469 ms), met under a request-rate reading (`performance.md` section 1; raw `http-literal-up2.json`) | owner: A8-03 (reference host), OD-71 (load model) |
| PK-PERF-004 | platform | blocked by an owner decision: A8-03 | nothing measured on the reference host or recorded in release evidence (`performance.md`) | owner: A8-03 (reference host) |
| PK-INH-004 | inheritance | satisfied under an interim reading: N-09 after a mismatch (P4) | P4 verification-2 | owner: accepts the reading or schedules the `@v2` change |
| PK-INH-033 | inheritance | satisfied under an interim reading: O-2 (P4) | P4 verification-2 | owner: accepts the reading or schedules the `@v2` change |
| PK-INH-041 | inheritance | satisfied under an interim reading: the R-01 reading of the P4 implementation log (OD-89); store versus follow, F-02 (P4) | P4 R-01 (`942e3d11`) re-verified in P8 verification-1 | owner: accepts the reading or schedules the `@v2` change |
| PK-INH-044 | inheritance | satisfied under an interim reading: E-02 (P4) | P4 verification-2 | owner: accepts the reading or schedules the `@v2` change |
| PK-INH-045 | inheritance | satisfied under an interim reading: O-4 (P4) | P4 verification-2 | owner: accepts the reading or schedules the `@v2` change |
| PK-INH-046 | inheritance | satisfied under an interim reading: store versus follow, F-02 (P4) | P4 verification-2 | owner: accepts the reading or schedules the `@v2` change |
| PK-INH-047 | inheritance | satisfied under an interim reading: E-03 (P4) | P4 verification-2 | owner: accepts the reading or schedules the `@v2` change |
| PK-INH-048 | inheritance | satisfied under an interim reading: IL4-06, O-3, D-06 (P4) | P4 verification-2 | owner: accepts the reading or schedules the `@v2` change |
| PK-INH-053 | inheritance | satisfied under an interim reading: D-06 (P4) | P4 verification-2 | owner: accepts the reading or schedules the `@v2` change |
| PK-INH-057 | inheritance | satisfied under an interim reading: E-01 (P4) | P4 verification-2 | owner: accepts the reading or schedules the `@v2` change |
| PK-PROD-011 | access-control | corrected (W-01), closure not independently verified (OD-76) | V-02 to V-04 corrected, then W-01 of round 2 corrected; the integration owner re-ran the verifier's script only | owner: a third verification round of PK1-P5, or written acceptance (OD-76) |
| PK-ACC-034 | access-control | satisfied under an interim reading: N-01 (P3), E-01 (P5); PK1-P5 closure not independently verified (OD-76) | P5 verification-2; P5 plan amendments, closure state | owner: accepts the reading or schedules the `@v2` change |
| PK-ACC-036 | access-control | satisfied under an interim reading: E-03 (P5); PK1-P5 closure not independently verified (OD-76) | P5 verification-2; P5 plan amendments, closure state | owner: accepts the reading or schedules the `@v2` change |
| PK-ACC-038 | access-control | corrected (W-03), closure not independently verified (OD-76) | V-01 fixed in round 2; the revocation bypass through delta lists (W-03) corrected after it | owner: a third verification round of PK1-P5, or written acceptance (OD-76) |
| PK-ACC-039 | access-control | specification inconsistency: V-08 (OD-55); PK1-P5 closure not independently verified (OD-76) | a proxy rejection falls through the chain; the contract behaviour is restored (`36b73c8b`) | owner: the proposed `@v2` change (baseline section 5) |
| PK-ACC-023 | access-control | corrected (W-01), closure not independently verified (OD-76) | V-02 to V-04 corrected, then W-01 of round 2 corrected; the integration owner re-ran the verifier's script only | owner: a third verification round of PK1-P5, or written acceptance (OD-76) |
| PK-ACC-024 | access-control | satisfied under an interim reading: N-17 (P5); PK1-P5 closure not independently verified (OD-76) | P5 verification-2; P5 plan amendments, closure state | owner: accepts the reading or schedules the `@v2` change |
| PK-ACC-026 | access-control | satisfied under an interim reading: N-38 (OD-62); PK1-P5 closure not independently verified (OD-76) | V-05 fixed in round 2; P5 plan amendments, "Open for the owner" | owner: accepts the reading or schedules the `@v2` change |
| PK-ACC-046 | access-control | satisfied under an interim reading: local access set, N-21 (P3); PK1-P5 closure not independently verified (OD-76) | P5 verification-2; P5 plan amendments, closure state | owner: accepts the reading or schedules the `@v2` change |
| PK-ACC-053 | access-control | satisfied under an interim reading: N-38 (OD-62); PK1-P5 closure not independently verified (OD-76) | V-05 fixed in round 2; P5 plan amendments, "Open for the owner" | owner: accepts the reading or schedules the `@v2` change |
| PK-SEC-004 | security | corrected (V1-06), closure not independently verified (PK1-P8 verification round 2); PK1-P5 closure not independently verified (OD-76) | P2 R-02 re-verified in P8 verification-1 (closure verified); the minor finding V1-06 (an internal error under a racing swap) was corrected after that round (`71313b43`, `9925bfd1`; implementation log section 9). The candidate runs at `d25f0450` showed that the correction did not hold on CPython 3.13 and 3.14; corrected again (`9f0160fd`; implementation log section 10). The verifier's table of matrix corrections names V1-06 for PK-CLI-027 only; the finding itself and "Return to implementation track", item 2, name this row as well (a bounded diagnostic instead of an internal error), so it shares the status | integration owner: PK1-P8 verification round 2 |
| PK-SEC-019 | security | satisfied under an interim reading: N-01 (P3), E-01 (P5); PK1-P5 closure not independently verified (OD-76) | P2 verification-2, verification-closure; P3 verification-2; P5 verification-2; P5 plan amendments, closure state | owner: accepts the reading or schedules the `@v2` change |
| PK-SEC-021 | security | satisfied under an interim reading: hostile values (P2); PK1-P5 closure not independently verified (OD-76) | P2 verification-2, verification-closure; P3 verification-2; P4 verification-2; P5 verification-2; P5 plan amendments, closure state | owner: accepts the reading or schedules the `@v2` change |
| PK-SEC-010 | security | blocked by an owner decision: A8-02 | nothing is signed; build record `signatures.present: false` | owner: A8-02 (signing identity, or a recorded exception) |
| PK-SEC-011 | security | corrected (V1-09), closure not independently verified (PK1-P8 verification round 2); PK1-P5 closure not independently verified (OD-76) | gates `lock-check`, `immutable-inputs`, `dependency-record`, `license-review`; P8 verification-1, release build; the minor finding V1-09 (digests were checked for presence, not truth) was corrected after that round by the gate `locked-digests` (`7270a398`; implementation log section 9) | integration owner: PK1-P8 verification round 2 |
| PK-SEC-030 | security | blocked by an owner decision: A8-02 | nothing is signed; build record `signatures.present: false` | owner: A8-02 (signing identity, or a recorded exception) |
| PK-SEC-025 | security | satisfied under an interim reading: D5-05 (OD-54); PK1-P5 closure not independently verified (OD-76) | idle timeout until the first byte, header timeout from it (plan review finding 19) | owner: accepts the reading or schedules the `@v2` change |
| PK-MIG-010 | contract | satisfied under an interim reading: E-02 (P7) | P7 verification-2 | owner: accepts the reading or schedules the `@v2` change |
| PK-MIG-011 | contract | satisfied under an interim reading: E-02, E-05 (P7) | P7 verification-2 | owner: accepts the reading or schedules the `@v2` change |
| PK-MIG-016 | contract | specification inconsistency: number preservation (OD-47) | RFC 8785 cannot hold every number; P7 verification-2 | owner: the proposed `@v2` change (baseline section 5) |
| PK-MIG-018 | contract | satisfied under an interim reading: one dry run, N-01 (P7) | P7 verification-2 | owner: accepts the reading or schedules the `@v2` change |
| PK-MIG-019 | contract | satisfied under an interim reading: E-01, E-06 (P7) | P7 verification-2 | owner: accepts the reading or schedules the `@v2` change |
| PK-MIG-022 | contract | satisfied under an interim reading: E-04 (P7) | P7 verification-2 | owner: accepts the reading or schedules the `@v2` change |
| PK-MIG-023 | contract | satisfied under an interim reading: E-01 (P7) | P7 verification-2 | owner: accepts the reading or schedules the `@v2` change |
| PK-MIG-025 | contract | satisfied under an interim reading: E-03 (P7) | P7 verification-2 | owner: accepts the reading or schedules the `@v2` change |
| PK-COMPAT-002 | contract | blocked by an owner decision: OD-69 (A8-09) | no migration statement for the step from the v1 alpha line is decided; the draft notes mark it open ("Relative to the v1 alpha line") | owner: OD-69 |
| PK-PROD-013 | contract | blocked by an owner decision: OD-58 | dogfooding not done (P6 dev note); OD-68, A8-11 | owner: OD-58 (go-ahead, or split the dogfooding out of PK1-P6) |
| PK-ARCH-013 | contract | corrected (V1-08), closure not independently verified (PK1-P8 verification round 2) | `tools/generate.py --check`; P2 verification-1, risks item 6; the minor finding V1-08 (the `spec-freeze` gate trusted the manifest it checks) was corrected after PK1-P8 verification round 1: the gate also compares each frozen version with the tree of its tag (`19d8a6e4`; implementation log section 9) | integration owner: PK1-P8 verification round 2 |
| PK-TEST-006 | access-control | corrected, closure not independently verified (OD-76) | negative matrix in the P5 dev note; the cases of V-01 to V-03 and of round 2 were added with the corrections; P5 verification-2; P5 plan amendments, closure state | owner: a third verification round of PK1-P5, or written acceptance (OD-76) |
| PK-REL-001 | platform | partially satisfied: clean-tree build, checksums, and SBOM shown; tag and signatures blocked (A8-02) | P8 verification-1, release build | owner: the tag and the signatures (A8-02); PK1-P10 publishes |
| PK-REL-002 | platform | partially satisfied: mechanism shown on Linux arm64 for a development candidate | `artifact-verification.md`; P8 verification-1, artifact verification; the release candidates are PK1-P9 | integration owner: the artifact run on the final candidate; PK1-P9 with the host: the candidates on every target |
| PK-REL-003 | platform | deferred to P10 (owner) | applies once a tag is published | owner: PK1-P10, with the first published tag |

### Satisfied rows that carry the OD-76 qualifier

These 74 rows are "satisfied" in PK1-P5 verification round 2 or in the report
of another phase that delivers them with PK1-P5. They are not accepted: the
corrections after round 2 changed the design, and no verifier checked the
result. The owner closes the qualifier with a third verification round or a
written acceptance (OD-76).

| Source | Rows | IDs |
|---|---|---|
| `ontology@v1` | 1 | PK-MODEL-050 |
| `cli@v1` | 3 | PK-PROD-005, PK-OUT-003, PK-OUT-008 |
| `mcp-context-serving@v1` | 12 | PK-MCP-002, PK-MCP-044, PK-MCP-045, PK-MCP-051, PK-MCP-054, PK-MCP-057, PK-MCP-040, PK-MCP-041, PK-MCP-080, PK-MCP-077, PK-MCP-091, PK-MCP-071 |
| `inheritance@v1` | 5 | PK-INH-030, PK-INH-031, PK-INH-059, PK-INH-060, PK-INH-061 |
| `access-control@v1` | 35 | PK-ACC-001, PK-ACC-010, PK-ACC-011, PK-ACC-012, PK-ACC-013, PK-ACC-014, PK-ACC-015, PK-ACC-016, PK-ACC-017, PK-ACC-018, PK-ACC-035, PK-ACC-037, PK-ACC-020, PK-ACC-021, PK-ACC-022, PK-ACC-025, PK-ACC-027, PK-ACC-040, PK-ACC-041, PK-ACC-054, PK-ACC-043, PK-ACC-044, PK-ACC-045, PK-ACC-049, PK-ACC-042, PK-ACC-047, PK-ACC-048, PK-ACC-030, PK-ACC-031, PK-ACC-032, PK-ACC-033, PK-ACC-050, PK-ACC-051, PK-ACC-052, PK-ACC-055 |
| `security@v1` | 16 | PK-SEC-001, PK-SEC-017, PK-SEC-020, PK-SEC-022, PK-SEC-005, PK-SEC-012, PK-SEC-031, PK-SEC-013, PK-SEC-014, PK-SEC-023, PK-SEC-024, PK-SEC-026, PK-SEC-015, PK-SEC-016, PK-SEC-027, PK-SEC-029 |
| `docs/v1` architecture | 2 | PK-ARCH-010, PK-ARCH-011 |

## 5. All rows

### `ontology@v1` (57 rows)

| ID | Specification | Delivered by | Status | Evidence |
|---|---|---|---|---|
| PK-PROD-003 | `ontology@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey ontology/J1, ontology/J2; `tests/unit/ontology/` |
| PK-MODEL-001 | `ontology@v1` | P1 | satisfied | release-file half shown: `processkit/_data/ontology-registry.json` in the wheel, gate `artifact-content`; P8 verification-1; P2 verification-2, verification-closure; journey ontology/J1; `tests/unit/ontology/` |
| PK-MODEL-002 | `ontology@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey ontology/J1; `tests/unit/ontology/` |
| PK-MODEL-003 | `ontology@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey ontology/J2; `tests/unit/validation/` |
| PK-MODEL-004 | `ontology@v1` | P1 | satisfied | P2 verification-2, verification-closure; `tests/unit/generator/` |
| PK-MODEL-005 | `ontology@v1` | P1 | satisfied | release-file half shown: `processkit/_data/ontology-registry.json` in the wheel, gate `artifact-content`; P8 verification-1; P2 verification-2, verification-closure; journey ontology/J1; `tests/unit/ontology/` |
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
| PK-MODEL-050 | `ontology@v1` | P1, P5 | satisfied; PK1-P5 closure not independently verified (OD-76) | P2 verification-2, verification-closure; P5 verification-2; P5 plan amendments, closure state; journey ontology/J7, ont/J7; `tests/unit/server/` |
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
| PK-STORE-001 | `repository-storage@v1` | P1 | satisfied under an interim reading: OD-04 (nested repository target, P2 R-04) | R-04 re-verified in P8 verification-1: `storage.undeclared-path`, category `usage`, exit 2; P2 verification-2, verification-closure; journey repository-storage/J10; `tests/unit/repository/` |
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
| PK-STORE-013 | `repository-storage@v1` | P1 | corrected (V1-01, V1-07), closure not independently verified (PK1-P8 verification round 2) | FU-01 is closed for the write pipeline and for the blob and manifest writes of the upstream cache (re-verified in P8 verification-1). The private Git directory of `fetch` (finding V1-01, major) and the directories it left behind (V1-07) were corrected after that round (`763c17bb`, `4002c5d3`; implementation log section 9). A window remains on platforms without descriptor paths (OD-96). Open beside the findings: readers check a path and then open it by path, so a racing local writer can make processkit read through a link (OD-99); writes are not affected; P2 verification-2, verification-closure; journey repository-storage/J6; `tests/unit/paths/` |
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
| PK-STORE-030 | `repository-storage@v1` | P1 | satisfied | not a row of WP8-01 (plan review finding 4); P2 verification-2, verification-closure; journey repository-storage/J1; `tests/unit/generator/` |
| PK-STORE-031 | `repository-storage@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey repository-storage/J1, repository-storage/J8; `tests/unit/validation/` |
| PK-STORE-061 | `repository-storage@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey repository-storage/J8; `tests/unit/validation/` |
| PK-STORE-040 | `repository-storage@v1` | P1 | satisfied | P2 verification-2, verification-closure; journey repository-storage/J9; `tests/unit/paths/` |
| PK-STORE-041 | `repository-storage@v1` | P1, P4 | satisfied | P2 verification-2, verification-closure; P4 verification-2; journey repository-storage/J9; `tests/unit/repository/`, `tests/unit/serving/` |
| PK-STORE-062 | `repository-storage@v1` | P1, P4 | specification inconsistency: revision scope (OD-03) | item-set-wide flag against `revision.schema.json`; P2 verification-2; P2 verification-2, verification-closure; P4 verification-2; journey repository-storage/J9; `tests/unit/repository/`, `tests/unit/serving/` |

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
| PK-CONT-021 | `content-kinds@v1` | P1, P4 | specification inconsistency: D-06 (OD-07) | rule skipped for amending Standards; P2 verification-2; P2 verification-2, verification-closure; P4 verification-2; journey content-kinds/J1, content-kinds/J6; `tests/unit/kinds/`, `tests/unit/inheritance/` |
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
| PK-PROC-012 | `content-kinds@v1` | P1 | specification inconsistency: IL1-04 (OD-06) | implemented as any state of the process; P2 verification-2; P2 verification-2, verification-closure; journey content-kinds/J10; `tests/unit/kinds/` |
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
| PK-PROD-005 | `cli@v1` | P2, P3, P5 | satisfied; PK1-P5 closure not independently verified (OD-76) | P2 verification-2, verification-closure; P3 verification-2; P5 verification-2; P5 plan amendments, closure state; journey cli/J1, cli/J2, cli/J5; `tests/unit/mcp/` |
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
| PK-CLI-055 | `cli@v1` | P2 | satisfied | P2 R-02 re-verified in P8 verification-1 (closure verified); P2 verification-2, verification-closure; journey cli/J10; `tests/unit/cli/` |
| PK-CLI-027 | `cli@v1` | P2 | corrected (V1-06), closure not independently verified (PK1-P8 verification round 2) | P2 R-02 re-verified in P8 verification-1 (closure verified); the minor finding V1-06 (an internal error under a racing swap) was corrected after that round (`71313b43`, `9925bfd1`; implementation log section 9). The candidate runs at `d25f0450` showed that the correction did not hold on CPython 3.13 and 3.14; corrected again (`9f0160fd`; implementation log section 10). Seen and not changed: a `processkit.toml` that vanishes during root selection would be `cli.internal-error` (OD-100); P2 verification-2, verification-closure; journey cli/J3; `tests/unit/kernel/` |
| PK-CLI-028 | `cli@v1` | P2 | satisfied | P2 verification-2, verification-closure; journey cli/J3; `tests/unit/kernel/` |
| PK-CLI-029 | `cli@v1` | P2 | satisfied | real-signal tests `tests/unit/cli/test_real_signals.py` (`52cbcb87`); P8 verification-1. Observed after that round and not classified by a verifier: `fetch` interrupted while Git lists references ends `failed` with exit 3 (OD-95); P2 verification-2, verification-closure; `tests/unit/writes/` |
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
| PK-CLI-012 | `cli@v1` | P2 | blocked by an owner decision: OD-60 | second half of P2 R-03: `apply` binds a `-f` source outside the repository by its absolute path; FU-02 is not contract-neutral (P8 implementation log section 3); P2 verification-2, verification-closure; journey cli/J7; `tests/unit/writes/` |
| PK-CLI-013 | `cli@v1` | P2 | satisfied | P2 R-03 `format` half re-verified in P8 verification-1 (`cli.plan-stale` on `processkit.toml`); P2 verification-2, verification-closure; journey cli/J7; `tests/unit/writes/` |
| PK-CLI-014 | `cli@v1` | P2 | satisfied | P2 verification-2, verification-closure; journey cli/J1, cli/J7, cli/J14; `tests/unit/writes/` |
| PK-CLI-015 | `cli@v1` | P2 | satisfied | P2 verification-2, verification-closure; journey cli/J7; `tests/unit/operations/` |
| PK-CLI-032 | `cli@v1` | P2 | satisfied | P2 verification-2, verification-closure; journey cli/J7 |
| PK-CLI-033 | `cli@v1` | P2 | satisfied | P2 verification-2, verification-closure; journey cli/J7 |
| PK-CLI-034 | `cli@v1` | P2, P7 | satisfied | P2 verification-2, verification-closure; P7 verification-2; journey cli/J1, cli/J7, mig/J2; `tests/unit/writes/`, `tests/unit/operations/` |
| PK-CLI-035 | `cli@v1` | P2 | satisfied | P2 verification-2, verification-closure; journey cli/J7; `tests/unit/writes/` |
| PK-CLI-036 | `cli@v1` | P2 | satisfied under an interim reading: OD-05 | FU-10 (P7 R-02 as changed) re-verified in P8 verification-1; P2 verification-2, verification-closure; journey cli/J11; `tests/unit/writes/` |
| PK-CLI-037 | `cli@v1` | P2 | satisfied | P2 verification-2, verification-closure; journey cli/J1, cli/J7; `tests/unit/operations/` |
| PK-CLI-016 | `cli@v1` | — | partially satisfied: Linux arm64 done | `artifact-verification.md` section 2; x86_64 Linux and macOS not run; journey cli/J1 |
| PK-CLI-017 | `cli@v1` | P2 | partially satisfied | artifact half shown on Linux arm64 with a `PATH` of `git` and `openssl` and an empty home directory (`artifact-verification.md`; `DEFERRED-part2.md`). A first-use run with a read-only home directory was done once, at `d25f0450`, with the base install on CPython 3.12 only, and passed; it was not run on 3.13 or 3.14, not with the extra `server`, and by no verifier. The other targets are open; P2 verification-2, verification-closure; journey cli/J1; `tests/unit/paths/` |
| PK-CLI-018 | `cli@v1` | — | partially satisfied: Linux arm64 done | `artifact-verification.md` section 2; x86_64 Linux and macOS not run; `tests/acceptance/cli/` |
| PK-CLI-019 | `cli@v1` | — | deferred to host (WP8-10) | needs macOS or a case-insensitive filesystem; not run; `tests/acceptance/cli/` |
| PK-CLI-020 | `cli@v1` | — | deferred to host (WP8-10) | needs black-box runs on macOS (signals, terminal, file locking, file replacement); not run; `tests/acceptance/cli/` |
| PK-CLI-045 | `cli@v1` | — | partially satisfied: CPython 3.12, 3.13, 3.14 on Linux arm64 | `artifact-verification.md` section 2; other targets not run; `tests/acceptance/cli/` |
| PK-CLI-046 | `cli@v1` | — | satisfied: draft notes; the release commit finalizes | `release-notes/v1.0.0-beta.1.md` "Tested platforms" equals `artifact-verification.md`; P8 verification-1; journey cli/J1 |
| PK-CLI-047 | `cli@v1` | — | satisfied | one pure wheel, no Windows artifact; the notes state it; P8 verification-1; `tests/acceptance/cli/` |
| PK-CONFIG-001 | `cli@v1` | P2 | satisfied | P2 verification-2, verification-closure; journey cli/J8; `tests/unit/config/` |
| PK-CONFIG-002 | `cli@v1` | P2 | satisfied | P2 verification-2, verification-closure; journey cli/J8; `tests/unit/config/` |
| PK-CONFIG-003 | `cli@v1` | P2 | satisfied | P2 verification-2, verification-closure; journey cli/J8; `tests/unit/config/` |
| PK-CONFIG-004 | `cli@v1` | P2 | satisfied | P2 verification-2, verification-closure; journey cli/J8; `tests/unit/config/` |
| PK-CONFIG-005 | `cli@v1` | P2 | satisfied | P2 verification-2, verification-closure; journey cli/J8; `tests/unit/config/` |
| PK-CONFIG-006 | `cli@v1` | P2 | satisfied | P2 verification-2, verification-closure; journey cli/J8; `tests/unit/config/` |
| PK-CONFIG-007 | `cli@v1` | P2 | satisfied | P2 verification-2, verification-closure; journey cli/J8; `tests/unit/config/` |
| PK-CONFIG-008 | `cli@v1` | P2 | satisfied | P2 verification-2, verification-closure; journey cli/J8; `tests/unit/config/` |
| PK-OUT-001 | `cli@v1` | P2 | satisfied | P2 R-02 re-verified in P8 verification-1 (closure verified); P2 verification-2, verification-closure; journey cli/J1, cli/J2, cli/J9 |
| PK-OUT-002 | `cli@v1` | P2 | satisfied | P2 verification-2, verification-closure; journey cli/J2, cli/J9 |
| PK-OUT-003 | `cli@v1` | P2, P5 | satisfied; PK1-P5 closure not independently verified (OD-76) | P2 verification-2, verification-closure; P5 verification-2; P5 plan amendments, closure state; journey cli/J9, acc/J9, acc/J16; `tests/unit/access/` |
| PK-OUT-004 | `cli@v1` | P2 | satisfied | P2 verification-2, verification-closure; journey cli/J8, cli/J9; `tests/unit/kernel/` |
| PK-OUT-005 | `cli@v1` | P2 | satisfied | `version -o json` of the installed wheel reports the built commit as `sourceCommit`; the build record binds commit and tree; P8 verification-1; the deferral authorization is pending (OD-12) and the provenance after a squash merge is open (OD-70); P2 verification-2, verification-closure; journey cli/J1; `tests/unit/operations/` |
| PK-OUT-006 | `cli@v1` | P2 | satisfied | P2 verification-2, verification-closure; journey cli/J1, cli/J3, cli/J9; `tests/unit/kernel/` |
| PK-OUT-007 | `cli@v1` | P2 | satisfied | P2 verification-2, verification-closure; journey cli/J2, cli/J4; `tests/unit/kernel/` |
| PK-OUT-008 | `cli@v1` | P2, P5 | satisfied; PK1-P5 closure not independently verified (OD-76) | V-06 fixed in round 2; P2 verification-2, verification-closure; P5 verification-2; P5 plan amendments, closure state; journey cli/J9, acc/J9, acc/J16; `tests/unit/access/` |
| PK-OUT-009 | `cli@v1` | P2 | satisfied | P2 verification-2, verification-closure; journey cli/J8, cli/J9; `tests/unit/kernel/` |
| PK-OUT-010 | `cli@v1` | P2 | satisfied | P2 verification-2, verification-closure; journey cli/J1; `tests/unit/operations/` |

### `mcp-context-serving@v1` (81 rows)

| ID | Specification | Delivered by | Status | Evidence |
|---|---|---|---|---|
| PK-PROD-004 | `mcp-context-serving@v1` | P3, P5 | specification inconsistency: V-03 (OD-19); PK1-P5 closure not independently verified (OD-76) | frozen `outputSchema` cannot be resolved by a validating client; blocks release journey 5; P3 verification-2; P3 verification-2; P5 verification-2; P5 plan amendments, closure state; journey mcp/J1, acc/J1; `tests/unit/conformance/`, `tests/unit/mcp/` |
| PK-PROD-014 | `mcp-context-serving@v1` | P3 | satisfied | P3 verification-2; journey mcp/J1, mcp/J3; `tests/unit/serving/` |
| PK-PROD-023 | `mcp-context-serving@v1` | P3 | satisfied | P3 verification-2; journey mcp/J1; `tests/unit/conformance/` |
| PK-PROD-025 | `mcp-context-serving@v1` | P3 | satisfied | P3 verification-2; journey mcp/J4; `tests/unit/conformance/` |
| PK-PROD-022 | `mcp-context-serving@v1` | P3 | satisfied | P3 verification-2; journey mcp/J4; `tests/unit/conformance/` |
| PK-MCP-001 | `mcp-context-serving@v1` | P3 | satisfied | P3 verification-2; journey mcp/J1; `tests/unit/mcp/` |
| PK-MCP-002 | `mcp-context-serving@v1` | P3, P5 | satisfied; PK1-P5 closure not independently verified (OD-76) | P3 verification-2; P5 verification-2; P5 plan amendments, closure state; journey mcp/J1, acc/J1; `tests/unit/mcp/`, `tests/unit/server/` |
| PK-MCP-003 | `mcp-context-serving@v1` | P3 | satisfied | P3 verification-2; journey mcp/J4; `tests/unit/mcp/` |
| PK-PROD-008 | `mcp-context-serving@v1` | P3 | satisfied | P3 verification-2; journey mcp/J1, mcp/J3; `tests/unit/serving/` |
| PK-MCP-010 | `mcp-context-serving@v1` | P3 | satisfied | P3 verification-2; journey mcp/J1, mcp/J5; `tests/unit/serving/` |
| PK-MCP-011 | `mcp-context-serving@v1` | P3 | specification inconsistency: V-05 (OD-20) | fallback briefing can exceed the budget; P3 verification-2; P3 verification-2; journey mcp/J5; `tests/unit/serving/` |
| PK-MCP-012 | `mcp-context-serving@v1` | P3 | satisfied | P3 verification-2; journey mcp/J5; `tests/unit/serving/` |
| PK-MCP-020 | `mcp-context-serving@v1` | P3 | satisfied | P3 verification-2; journey mcp/J1; `tests/unit/serving/` |
| PK-MCP-021 | `mcp-context-serving@v1` | P3 | satisfied | P3 verification-2; journey mcp/J3; `tests/unit/mcp/` |
| PK-MCP-022 | `mcp-context-serving@v1` | P3 | satisfied | P3 verification-2; journey mcp/J4; `tests/unit/mcp/` |
| PK-MCP-023 | `mcp-context-serving@v1` | P3 | satisfied | P3 verification-2; journey mcp/J3; `tests/unit/serving/` |
| PK-MCP-024 | `mcp-context-serving@v1` | P3 | satisfied | P3 verification-2; journey mcp/J4; `tests/unit/kernel/`, `tests/unit/generator/` |
| PK-MCP-044 | `mcp-context-serving@v1` | P3, P5 | satisfied; PK1-P5 closure not independently verified (OD-76) | P3 verification-2; P5 verification-2; P5 plan amendments, closure state; journey mcp/J1, mcp/J6; `tests/unit/serving/` |
| PK-MCP-045 | `mcp-context-serving@v1` | P3, P5 | satisfied; PK1-P5 closure not independently verified (OD-76) | P3 verification-2; P5 verification-2; P5 plan amendments, closure state; journey mcp/J6; `tests/unit/serving/` |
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
| PK-MCP-051 | `mcp-context-serving@v1` | P3, P5 | satisfied; PK1-P5 closure not independently verified (OD-76) | P3 verification-2; P5 verification-2; P5 plan amendments, closure state; journey mcp/J8; `tests/unit/mcp/`, `tests/unit/server/` |
| PK-MCP-052 | `mcp-context-serving@v1` | P3 | satisfied | P3 verification-2; journey mcp/J1, mcp/J8; `tests/unit/serving/` |
| PK-MCP-053 | `mcp-context-serving@v1` | P3 | satisfied | P3 verification-2; journey mcp/J8; `tests/unit/serving/` |
| PK-MCP-054 | `mcp-context-serving@v1` | P3, P5 | satisfied; PK1-P5 closure not independently verified (OD-76) | P3 verification-2; P5 verification-2; P5 plan amendments, closure state; journey mcp/J8; `tests/unit/serving/` |
| PK-MCP-055 | `mcp-context-serving@v1` | P3 | satisfied | P3 verification-2; journey mcp/J8; `tests/unit/serving/` |
| PK-MCP-056 | `mcp-context-serving@v1` | P3 | satisfied | P3 verification-2; journey mcp/J8; `tests/unit/serving/` |
| PK-MCP-057 | `mcp-context-serving@v1` | P5 | satisfied; PK1-P5 closure not independently verified (OD-76) | P5 verification-2; P5 plan amendments, closure state; journey mcp/J8; `tests/unit/server/` |
| PK-MCP-040 | `mcp-context-serving@v1` | P3, P5 | satisfied; PK1-P5 closure not independently verified (OD-76) | P3 verification-2; P5 verification-2; P5 plan amendments, closure state; journey mcp/J11; `tests/unit/mcp/`, `tests/unit/access/` |
| PK-MCP-041 | `mcp-context-serving@v1` | P3, P5 | satisfied; PK1-P5 closure not independently verified (OD-76) | P3 verification-2; P5 verification-2; P5 plan amendments, closure state; journey mcp/J6, mcp/J11, sec/J6; `tests/unit/mcp/`, `tests/unit/server/` |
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
| PK-MCP-080 | `mcp-context-serving@v1` | P3, P5 | satisfied; PK1-P5 closure not independently verified (OD-76) | P3 verification-2; P5 verification-2; P5 plan amendments, closure state; journey mcp/J2, acc/J8; `tests/unit/serving/`, `tests/unit/access/` |
| PK-MCP-086 | `mcp-context-serving@v1` | P3 | satisfied | P3 verification-2; journey mcp/J2; `tests/unit/serving/` |
| PK-MCP-090 | `mcp-context-serving@v1` | P3, P4 | satisfied | P3 verification-2; P4 verification-2; journey mcp/J8; `tests/unit/serving/` |
| PK-MCP-074 | `mcp-context-serving@v1` | P3 | satisfied | P3 verification-2; journey mcp/J8; `tests/unit/serving/` |
| PK-MCP-075 | `mcp-context-serving@v1` | P3 | satisfied | P3 verification-2; journey mcp/J8; `tests/unit/serving/` |
| PK-MCP-076 | `mcp-context-serving@v1` | P3 | satisfied | P3 verification-2; journey mcp/J8; `tests/unit/serving/` |
| PK-MCP-077 | `mcp-context-serving@v1` | P3, P5 | satisfied; PK1-P5 closure not independently verified (OD-76) | P3 verification-2; P5 verification-2; P5 plan amendments, closure state; journey mcp/J8; `tests/unit/mcp/`, `tests/unit/server/` |
| PK-MCP-072 | `mcp-context-serving@v1` | P3 | satisfied | P3 verification-2; journey mcp/J8; `tests/unit/serving/` |
| PK-MCP-073 | `mcp-context-serving@v1` | P3 | satisfied | P3 verification-2; journey mcp/J8; `tests/unit/serving/` |
| PK-MCP-091 | `mcp-context-serving@v1` | P3, P5 | satisfied; PK1-P5 closure not independently verified (OD-76) | P3 verification-2; P5 verification-2; P5 plan amendments, closure state; journey mcp/J6; `tests/unit/serving/` |
| PK-MCP-069 | `mcp-context-serving@v1` | P3 | satisfied | P3 verification-2; journey mcp/J5; `tests/unit/serving/` |
| PK-MCP-070 | `mcp-context-serving@v1` | P3 | satisfied | P3 verification-2; journey mcp/J1, mcp/J5; `tests/unit/serving/` |
| PK-MCP-071 | `mcp-context-serving@v1` | P3, P5 | satisfied; PK1-P5 closure not independently verified (OD-76) | P3 verification-2; P5 verification-2; P5 plan amendments, closure state; journey mcp/J11; `tests/unit/mcp/`, `tests/unit/server/` |
| PK-MCP-081 | `mcp-context-serving@v1` | P3, P5 | satisfied under an interim reading: E-04 (P3); PK1-P5 closure not independently verified (OD-76) | P3 verification-2; P5 verification-2; P5 plan amendments, closure state; journey mcp/J11; `tests/unit/mcp/`, `tests/unit/server/` |
| PK-MCP-085 | `mcp-context-serving@v1` | P3 | satisfied under an interim reading: E-01 (P3), IL3-04 | P3 verification-2; journey mcp/J10; `tests/unit/mcp/` |
| PK-MCP-088 | `mcp-context-serving@v1` | P3, P5 | satisfied under an interim reading: IL3-06 (P3); PK1-P5 closure not independently verified (OD-76) | P3 verification-2; P5 verification-2; P5 plan amendments, closure state; journey mcp/J10; `tests/unit/serving/`, `tests/unit/mcp/` |
| PK-MCP-089 | `mcp-context-serving@v1` | P3, P4 | satisfied under an interim reading: O-4 (P4) | P3 verification-2; P4 verification-2; journey mcp/J10; `tests/unit/serving/` |
| PK-MCP-092 | `mcp-context-serving@v1` | P3, P4 | satisfied | P3 verification-2; P4 verification-2; journey mcp/J9; `tests/unit/serving/` |
| PK-MCP-087 | `mcp-context-serving@v1` | P3 | satisfied | P3 verification-2; journey mcp/J1; `tests/unit/serving/` |
| PK-PERF-001 | `mcp-context-serving@v1` | P3 | blocked by an owner decision: A8-03 | reference host missing; development host: met (`performance.md` section 1); P3 verification-2; journey mcp/J12; `tests/unit/conformance/` |
| PK-PERF-002 | `mcp-context-serving@v1` | P3 | blocked by an owner decision: A8-03 | reference host missing; development host: met in the steady state, not met for two seconds after a change of the working copy (`performance.md` sections 1 and 5.7; OD-93); P3 verification-2; journey mcp/J12; `tests/unit/conformance/` |
| PK-PERF-003 | `mcp-context-serving@v1` | P5 | blocked by an owner decision: A8-03 and OD-71; PK1-P5 closure not independently verified (OD-76) | reference host missing and load model undecided; development host: cached objective not met under the literal closed loop (p95 469 ms), met under a request-rate reading (`performance.md` section 1; raw `http-literal-up2.json`); P5 verification-2; P5 plan amendments, closure state; journey mcp/J12 |
| PK-PERF-004 | `mcp-context-serving@v1` | P3 | blocked by an owner decision: A8-03 | nothing measured on the reference host or recorded in release evidence (`performance.md`); P3 verification-2; journey mcp/J12; `tests/unit/conformance/` |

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
| PK-INH-041 | `inheritance@v1` | P4 | satisfied under an interim reading: the R-01 reading of the P4 implementation log (OD-89); store versus follow, F-02 (P4) | P4 R-01 (`942e3d11`) re-verified in P8 verification-1; P4 verification-2; journey inh/J11; `tests/unit/operations/`, `tests/unit/inheritance/` |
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
| PK-INH-030 | `inheritance@v1` | P5 | satisfied; PK1-P5 closure not independently verified (OD-76) | P5 verification-2; P5 plan amendments, closure state; journey inh/J8; `tests/unit/access/` |
| PK-INH-031 | `inheritance@v1` | P5 | satisfied; PK1-P5 closure not independently verified (OD-76) | P5 verification-2; P5 plan amendments, closure state; journey inh/J8; `tests/unit/access/` |
| PK-INH-059 | `inheritance@v1` | P4, P5 | satisfied; PK1-P5 closure not independently verified (OD-76) | P4 verification-2; P5 verification-2; P5 plan amendments, closure state; journey inh/J8; `tests/unit/inheritance/`, `tests/unit/validation/` |
| PK-INH-060 | `inheritance@v1` | P5 | satisfied; PK1-P5 closure not independently verified (OD-76) | P5 verification-2; P5 plan amendments, closure state; journey inh/J8; `tests/unit/access/` |
| PK-INH-061 | `inheritance@v1` | P4, P5 | satisfied; PK1-P5 closure not independently verified (OD-76) | P4 verification-2; P5 verification-2; P5 plan amendments, closure state; journey inh/J8; `tests/unit/inheritance/`, `tests/unit/access/` |
| PK-INH-062 | `inheritance@v1` | P4 | satisfied | P4 verification-2; journey inh/J8; `tests/unit/inheritance/` |

### `access-control@v1` (45 rows)

| ID | Specification | Delivered by | Status | Evidence |
|---|---|---|---|---|
| PK-PROD-011 | `access-control@v1` | P5 | corrected (W-01), closure not independently verified (OD-76) | V-02 to V-04 corrected, then W-01 of round 2 corrected; the integration owner re-ran the verifier's script only; P5 verification-2; P5 plan amendments, closure state; journey acc/J1, acc/J6; `tests/unit/serving/`, `tests/unit/access/` |
| PK-ACC-001 | `access-control@v1` | P5 | satisfied; PK1-P5 closure not independently verified (OD-76) | P5 verification-2; P5 plan amendments, closure state; journey acc/J13; `tests/unit/access/`, `tests/unit/server/` |
| PK-ACC-010 | `access-control@v1` | P5 | satisfied; PK1-P5 closure not independently verified (OD-76) | P5 verification-2; P5 plan amendments, closure state; journey acc/J12; `tests/unit/server/` |
| PK-ACC-011 | `access-control@v1` | P5 | satisfied; PK1-P5 closure not independently verified (OD-76) | P5 verification-2; P5 plan amendments, closure state; journey acc/J10; `tests/unit/config/` |
| PK-ACC-012 | `access-control@v1` | P5 | satisfied; PK1-P5 closure not independently verified (OD-76) | contract behaviour restored (`36b73c8b`); P5 verification-2; P5 plan amendments, closure state; journey acc/J1; `tests/unit/server/` |
| PK-ACC-013 | `access-control@v1` | P5 | satisfied; PK1-P5 closure not independently verified (OD-76) | P5 verification-2; P5 plan amendments, closure state; journey acc/J1, acc/J2; `tests/unit/server/`, `tests/unit/adapters/` |
| PK-ACC-014 | `access-control@v1` | P5 | satisfied; PK1-P5 closure not independently verified (OD-76) | V-01 fixed in round 2; P5 verification-2; P5 plan amendments, closure state; journey acc/J1, acc/J3; `tests/unit/server/` |
| PK-ACC-015 | `access-control@v1` | P5 | satisfied; PK1-P5 closure not independently verified (OD-76) | P5 verification-2; P5 plan amendments, closure state; journey acc/J4; `tests/unit/server/` |
| PK-ACC-016 | `access-control@v1` | P5 | satisfied; PK1-P5 closure not independently verified (OD-76) | P5 verification-2; P5 plan amendments, closure state; journey acc/J2, acc/J12, acc/J16; `tests/unit/access/`, `tests/unit/adapters/` |
| PK-ACC-017 | `access-control@v1` | P5 | satisfied; PK1-P5 closure not independently verified (OD-76) | P5 verification-2; P5 plan amendments, closure state; `tests/unit/serving/` |
| PK-ACC-018 | `access-control@v1` | P5 | satisfied; PK1-P5 closure not independently verified (OD-76) | P5 verification-2; P5 plan amendments, closure state; journey acc/J7; `tests/unit/access/` |
| PK-ACC-034 | `access-control@v1` | P5 | satisfied under an interim reading: N-01 (P3), E-01 (P5); PK1-P5 closure not independently verified (OD-76) | P5 verification-2; P5 plan amendments, closure state; journey acc/J1, acc/J10, acc/J11; `tests/unit/config/` |
| PK-ACC-035 | `access-control@v1` | P5 | satisfied; PK1-P5 closure not independently verified (OD-76) | contract behaviour restored (`36b73c8b`); P5 verification-2; P5 plan amendments, closure state; journey acc/J4, acc/J5; `tests/unit/server/` |
| PK-ACC-036 | `access-control@v1` | P5 | satisfied under an interim reading: E-03 (P5); PK1-P5 closure not independently verified (OD-76) | P5 verification-2; P5 plan amendments, closure state; journey acc/J1, acc/J2; `tests/unit/server/`, `tests/unit/adapters/` |
| PK-ACC-037 | `access-control@v1` | P5 | satisfied; PK1-P5 closure not independently verified (OD-76) | contract behaviour restored (`36b73c8b`); P5 verification-2; P5 plan amendments, closure state; journey acc/J5, acc/J14; `tests/unit/cli/`, `tests/unit/server/` |
| PK-ACC-038 | `access-control@v1` | P5 | corrected (W-03), closure not independently verified (OD-76) | V-01 fixed in round 2; the revocation bypass through delta lists (W-03) corrected after it; P5 verification-2; P5 plan amendments, closure state; journey acc/J1, acc/J3; `tests/unit/server/` |
| PK-ACC-039 | `access-control@v1` | P5 | specification inconsistency: V-08 (OD-55); PK1-P5 closure not independently verified (OD-76) | a proxy rejection falls through the chain; the contract behaviour is restored (`36b73c8b`); P5 verification-2; P5 plan amendments, closure state; journey acc/J4; `tests/unit/server/` |
| PK-ACC-020 | `access-control@v1` | P5 | satisfied; PK1-P5 closure not independently verified (OD-76) | P5 verification-2; P5 plan amendments, closure state; journey acc/J5, acc/J7, acc/J8; `tests/unit/access/` |
| PK-ACC-021 | `access-control@v1` | P5 | satisfied; PK1-P5 closure not independently verified (OD-76) | P5 verification-2; P5 plan amendments, closure state; journey acc/J1, acc/J5, acc/J6; `tests/unit/access/` |
| PK-ACC-022 | `access-control@v1` | P5 | satisfied; PK1-P5 closure not independently verified (OD-76) | P5 verification-2; P5 plan amendments, closure state; journey acc/J9; `tests/unit/access/`, `tests/unit/cli/` |
| PK-ACC-023 | `access-control@v1` | P5 | corrected (W-01), closure not independently verified (OD-76) | V-02 to V-04 corrected, then W-01 of round 2 corrected; the integration owner re-ran the verifier's script only; P5 verification-2; P5 plan amendments, closure state; journey acc/J1, acc/J6; `tests/unit/serving/`, `tests/unit/server/` |
| PK-ACC-024 | `access-control@v1` | P5 | satisfied under an interim reading: N-17 (P5); PK1-P5 closure not independently verified (OD-76) | P5 verification-2; P5 plan amendments, closure state; journey acc/J1, acc/J6; `tests/unit/serving/` |
| PK-ACC-025 | `access-control@v1` | P5 | satisfied; PK1-P5 closure not independently verified (OD-76) | P5 verification-2; P5 plan amendments, closure state; journey acc/J7; `tests/unit/validation/` |
| PK-ACC-026 | `access-control@v1` | P5 | satisfied under an interim reading: N-38 (OD-62); PK1-P5 closure not independently verified (OD-76) | V-05 fixed in round 2; P5 plan amendments, "Open for the owner"; P5 verification-2; P5 plan amendments, closure state; journey acc/J9, acc/J16; `tests/unit/access/` |
| PK-ACC-027 | `access-control@v1` | P5 | satisfied; PK1-P5 closure not independently verified (OD-76) | P5 verification-2; P5 plan amendments, closure state; journey acc/J9, ont/J7; `tests/unit/access/`, `tests/unit/cli/` |
| PK-ACC-040 | `access-control@v1` | P5 | satisfied; PK1-P5 closure not independently verified (OD-76) | P5 verification-2; P5 plan amendments, closure state; journey acc/J7, acc/J15; `tests/unit/access/` |
| PK-ACC-041 | `access-control@v1` | P5 | satisfied; PK1-P5 closure not independently verified (OD-76) | P5 verification-2; P5 plan amendments, closure state; journey acc/J7, acc/J8; `tests/unit/access/`, `tests/unit/validation/` |
| PK-ACC-054 | `access-control@v1` | P5 | satisfied; PK1-P5 closure not independently verified (OD-76) | P5 verification-2; P5 plan amendments, closure state; journey acc/J7; `tests/unit/validation/`, `tests/unit/access/` |
| PK-ACC-043 | `access-control@v1` | P5 | satisfied; PK1-P5 closure not independently verified (OD-76) | P5 verification-2; P5 plan amendments, closure state; journey acc/J8; `tests/unit/access/`, `tests/unit/server/` |
| PK-ACC-044 | `access-control@v1` | P5 | satisfied; PK1-P5 closure not independently verified (OD-76) | P5 verification-2; P5 plan amendments, closure state; journey acc/J8; `tests/unit/access/` |
| PK-ACC-045 | `access-control@v1` | P5 | satisfied; PK1-P5 closure not independently verified (OD-76) | P5 verification-2; P5 plan amendments, closure state; journey acc/J1, acc/J15; `tests/unit/access/`, `tests/unit/server/` |
| PK-ACC-046 | `access-control@v1` | P5 | satisfied under an interim reading: local access set, N-21 (P3); PK1-P5 closure not independently verified (OD-76) | P5 verification-2; P5 plan amendments, closure state; journey acc/J13; `tests/unit/access/` |
| PK-ACC-049 | `access-control@v1` | P5 | satisfied; PK1-P5 closure not independently verified (OD-76) | P5 verification-2; P5 plan amendments, closure state; journey acc/J6; `tests/unit/serving/`, `tests/unit/server/` |
| PK-ACC-053 | `access-control@v1` | P5 | satisfied under an interim reading: N-38 (OD-62); PK1-P5 closure not independently verified (OD-76) | V-05 fixed in round 2; P5 plan amendments, "Open for the owner"; P5 verification-2; P5 plan amendments, closure state; journey acc/J9, acc/J16; `tests/unit/access/` |
| PK-ACC-042 | `access-control@v1` | P5 | satisfied; PK1-P5 closure not independently verified (OD-76) | P5 verification-2; P5 plan amendments, closure state; journey acc/J9; `tests/unit/access/`, `tests/unit/cli/` |
| PK-ACC-047 | `access-control@v1` | P5 | satisfied; PK1-P5 closure not independently verified (OD-76) | P5 verification-2; P5 plan amendments, closure state; journey acc/J9; `tests/unit/access/`, `tests/unit/cli/` |
| PK-ACC-048 | `access-control@v1` | P5 | satisfied; PK1-P5 closure not independently verified (OD-76) | P5 verification-2; P5 plan amendments, closure state; journey acc/J14; `tests/unit/cli/` |
| PK-ACC-030 | `access-control@v1` | P5 | satisfied; PK1-P5 closure not independently verified (OD-76) | P5 verification-2; P5 plan amendments, closure state; journey acc/J10; `tests/unit/server/` |
| PK-ACC-031 | `access-control@v1` | P5 | satisfied; PK1-P5 closure not independently verified (OD-76) | P5 verification-2; P5 plan amendments, closure state; journey acc/J1, acc/J10; `tests/unit/server/` |
| PK-ACC-032 | `access-control@v1` | P5 | satisfied; PK1-P5 closure not independently verified (OD-76) | P5 verification-2; P5 plan amendments, closure state; journey acc/J10; `tests/unit/server/` |
| PK-ACC-033 | `access-control@v1` | P5 | satisfied; PK1-P5 closure not independently verified (OD-76) | P5 verification-2; P5 plan amendments, closure state; journey acc/J10, acc/J11; `tests/unit/server/` |
| PK-ACC-050 | `access-control@v1` | P5 | satisfied; PK1-P5 closure not independently verified (OD-76) | P5 verification-2; P5 plan amendments, closure state; journey acc/J10; `tests/unit/server/` |
| PK-ACC-051 | `access-control@v1` | P5 | satisfied; PK1-P5 closure not independently verified (OD-76) | P5 verification-2; P5 plan amendments, closure state; journey acc/J11; `tests/unit/server/` |
| PK-ACC-052 | `access-control@v1` | P5 | satisfied; PK1-P5 closure not independently verified (OD-76) | P5 verification-2; P5 plan amendments, closure state; journey acc/J1, acc/J10, mcp/J10; `tests/unit/server/`, `tests/unit/serving/` |
| PK-ACC-055 | `access-control@v1` | P5 | satisfied; PK1-P5 closure not independently verified (OD-76) | P5 verification-2; P5 plan amendments, closure state; journey acc/J2, acc/J10; `tests/unit/server/` |

### `security@v1` (27 rows)

| ID | Specification | Delivered by | Status | Evidence |
|---|---|---|---|---|
| PK-SEC-001 | `security@v1` | P2, P3, P4, P5 | satisfied; PK1-P5 closure not independently verified (OD-76) | P2 verification-2, verification-closure; P3 verification-2; P4 verification-2; P5 verification-2; P5 plan amendments, closure state; journey security/J1, security/J2, security/J4; `tests/unit/conformance/`, `tests/unit/access/` |
| PK-SEC-002 | `security@v1` | P2, P3, P4 | satisfied | P2 verification-2, verification-closure; P3 verification-2; P4 verification-2; journey security/J4; `tests/unit/serving/`, `tests/unit/mcp/` |
| PK-SEC-003 | `security@v1` | P2, P3, P4 | satisfied | P2 verification-2, verification-closure; P3 verification-2; P4 verification-2; journey security/J4; `tests/unit/conformance/` |
| PK-SEC-004 | `security@v1` | P2, P3, P5 | corrected (V1-06), closure not independently verified (PK1-P8 verification round 2); PK1-P5 closure not independently verified (OD-76) | P2 R-02 re-verified in P8 verification-1 (closure verified); the minor finding V1-06 (an internal error under a racing swap) was corrected after that round (`71313b43`, `9925bfd1`; implementation log section 9). The candidate runs at `d25f0450` showed that the correction did not hold on CPython 3.13 and 3.14; corrected again (`9f0160fd`; implementation log section 10). The verifier's table of matrix corrections names V1-06 for PK-CLI-027 only; the finding itself and "Return to implementation track", item 2, name this row as well (a bounded diagnostic instead of an internal error), so it shares the status; P2 verification-2, verification-closure; P3 verification-2; P5 verification-2; P5 plan amendments, closure state; journey security/J3, mcp/J11; `tests/unit/text/`, `tests/unit/mcp/` |
| PK-SEC-017 | `security@v1` | P2, P3, P5 | satisfied; PK1-P5 closure not independently verified (OD-76) | P2 verification-2, verification-closure; P3 verification-2; P5 verification-2; P5 plan amendments, closure state; journey security/J3, sec/J9, acc/J11; `tests/unit/config/`, `tests/unit/mcp/` |
| PK-SEC-019 | `security@v1` | P2, P3, P5 | satisfied under an interim reading: N-01 (P3), E-01 (P5); PK1-P5 closure not independently verified (OD-76) | P2 verification-2, verification-closure; P3 verification-2; P5 verification-2; P5 plan amendments, closure state; journey security/J3, acc/J11, mcp/J11; `tests/unit/config/`, `tests/unit/mcp/` |
| PK-SEC-020 | `security@v1` | P2, P3, P5 | satisfied; PK1-P5 closure not independently verified (OD-76) | P2 verification-2, verification-closure; P3 verification-2; P5 verification-2; P5 plan amendments, closure state; journey security/J3, security/J9, sec/J9; `tests/unit/config/`, `tests/unit/mcp/` |
| PK-SEC-021 | `security@v1` | P2, P3, P4, P5 | satisfied under an interim reading: hostile values (P2); PK1-P5 closure not independently verified (OD-76) | P2 verification-2, verification-closure; P3 verification-2; P4 verification-2; P5 verification-2; P5 plan amendments, closure state; journey security/J3, mcp/J11; `tests/unit/text/`, `tests/unit/mcp/` |
| PK-SEC-022 | `security@v1` | P2, P3, P5 | satisfied; PK1-P5 closure not independently verified (OD-76) | V-06 fixed in round 2; P2 verification-2, verification-closure; P3 verification-2; P5 verification-2; P5 plan amendments, closure state; journey security/J3, sec/J6, sec/J9; `tests/unit/kernel/`, `tests/unit/mcp/` |
| PK-SEC-005 | `security@v1` | P2, P3, P4, P5 | satisfied; PK1-P5 closure not independently verified (OD-76) | P2 verification-2, verification-closure; P3 verification-2; P4 verification-2; P5 verification-2; P5 plan amendments, closure state; journey security/J4, security/J8, acc/J12; `tests/unit/conformance/`, `tests/unit/adapters/` |
| PK-SEC-018 | `security@v1` | P4 | satisfied | P4 verification-2; journey security/J8; `tests/unit/operations/`, `tests/unit/inheritance/` |
| PK-SEC-010 | `security@v1` | — | blocked by an owner decision: A8-02 | nothing is signed; build record `signatures.present: false`; journey security/J8 |
| PK-SEC-011 | `security@v1` | P3, P5 | corrected (V1-09), closure not independently verified (PK1-P8 verification round 2); PK1-P5 closure not independently verified (OD-76) | gates `lock-check`, `immutable-inputs`, `dependency-record`, `license-review`; P8 verification-1, release build; the minor finding V1-09 (digests were checked for presence, not truth) was corrected after that round by the gate `locked-digests` (`7270a398`; implementation log section 9); P3 verification-2; P5 verification-2; P5 plan amendments, closure state; `tests/unit/kernel/`, `tests/unit/generator/` |
| PK-SEC-012 | `security@v1` | P3, P5 | satisfied; PK1-P5 closure not independently verified (OD-76) | gate `security-policy`; `SECURITY.md`; P8 verification-1; P3 verification-2; P5 verification-2; P5 plan amendments, closure state; `tests/unit/conformance/`, `tests/unit/server/` |
| PK-SEC-030 | `security@v1` | — | blocked by an owner decision: A8-02 | nothing is signed; build record `signatures.present: false`; journey security/J8 |
| PK-SEC-031 | `security@v1` | P3, P5 | satisfied; PK1-P5 closure not independently verified (OD-76) | gate `lock-check` fails on a changed specifier; P8 verification-1. The finding V1-09 is filed on PK-SEC-011 only; its correction added the gate `locked-digests` and left `lock-check` and the dependency record unchanged, so the verifier's status stands; P3 verification-2; P5 verification-2; P5 plan amendments, closure state; `tests/unit/kernel/`, `tests/unit/generator/` |
| PK-SEC-013 | `security@v1` | P5 | satisfied; PK1-P5 closure not independently verified (OD-76) | P5 verification-2; P5 plan amendments, closure state; journey security/J6, sec/J6; `tests/unit/server/` |
| PK-SEC-014 | `security@v1` | P5 | satisfied; PK1-P5 closure not independently verified (OD-76) | P5 verification-2; P5 plan amendments, closure state; journey security/J6, sec/J6; `tests/unit/access/`, `tests/unit/server/` |
| PK-SEC-023 | `security@v1` | P5 | satisfied; PK1-P5 closure not independently verified (OD-76) | P5 verification-2; P5 plan amendments, closure state; journey security/J6, sec/J6; `tests/unit/server/`, `tests/unit/config/` |
| PK-SEC-024 | `security@v1` | P5 | satisfied; PK1-P5 closure not independently verified (OD-76) | P5 verification-2; P5 plan amendments, closure state; journey security/J6, sec/J6; `tests/unit/server/` |
| PK-SEC-025 | `security@v1` | P5 | satisfied under an interim reading: D5-05 (OD-54); PK1-P5 closure not independently verified (OD-76) | idle timeout until the first byte, header timeout from it (plan review finding 19); P5 verification-2; P5 plan amendments, closure state; journey security/J9, sec/J9; `tests/unit/server/` |
| PK-SEC-026 | `security@v1` | P5 | satisfied; PK1-P5 closure not independently verified (OD-76) | P5 verification-2; P5 plan amendments, closure state; journey security/J6, security/J9, sec/J6; `tests/unit/server/` |
| PK-SEC-015 | `security@v1` | P2, P3, P4, P5 | satisfied; PK1-P5 closure not independently verified (OD-76) | P2 verification-2, verification-closure; P3 verification-2; P4 verification-2; P5 verification-2; P5 plan amendments, closure state; journey security/J5, sec/J5; `tests/unit/cli/`, `tests/unit/conformance/` |
| PK-SEC-016 | `security@v1` | P5 | satisfied; PK1-P5 closure not independently verified (OD-76) | P5 verification-2; P5 plan amendments, closure state; journey security/J7, sec/J7, acc/J10; `tests/unit/server/` |
| PK-SEC-027 | `security@v1` | P5 | satisfied; PK1-P5 closure not independently verified (OD-76) | P5 verification-2; P5 plan amendments, closure state; journey security/J6, sec/J6; `tests/unit/server/` |
| PK-SEC-028 | `security@v1` | P2, P4 | satisfied | P2 verification-2, verification-closure; P4 verification-2; journey security/J5; `tests/unit/config/` |
| PK-SEC-029 | `security@v1` | P5 | satisfied; PK1-P5 closure not independently verified (OD-76) | P5 verification-2; P5 plan amendments, closure state; journey security/J7, sec/J7; `tests/unit/server/` |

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
| PK-MIG-016 | `v0-migration@v1` | P7 | specification inconsistency: number preservation (OD-47) | RFC 8785 cannot hold every number; P7 verification-2; P7 verification-2; journey mig/J2, mig/J5; `tests/unit/migration/` |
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
| PK-COMPAT-002 | `v0-migration@v1` | — | blocked by an owner decision: OD-69 (A8-09) | no migration statement for the step from the v1 alpha line is decided; the draft notes mark it open ("Relative to the v1 alpha line"); `tests/acceptance/migration/` |
| PK-COMPAT-003 | `v0-migration@v1` | P7 | satisfied | P7 verification-2; journey mig/J1, mig/J2, mig/J9; `tests/unit/validation/` |
| PK-COMPAT-004 | `v0-migration@v1` | P7 | satisfied: draft notes | notes "Breaking changes" and "Relative to v0.x"; P8 verification-1; `migrate` seam; P7 verification-2; `tests/unit/migration/` |
| PK-COMPAT-005 | `v0-migration@v1` | — | satisfied: draft notes | the notes classify every change as breaking; P8 verification-1; `tests/acceptance/migration/` |

### `docs/v1` product (3 rows)

| ID | Specification | Delivered by | Status | Evidence |
|---|---|---|---|---|
| PK-PROD-002 | `docs/v1` product | P1, P8 | satisfied | the wheel holds `processkit/` only (ontology, schemas, templates, validation, serving) and no governance content; gate `artifact-content`; P8 verification-1, release build |
| PK-PROD-013 | `docs/v1` product | — | blocked by an owner decision: OD-58 | dogfooding not done (P6 dev note); OD-68, A8-11 |
| PK-PROD-024 | `docs/v1` product | P1 to P7 | satisfied | inspection in P8 verification-1: dependencies `jsonschema`, `pyyaml` (with the extra `cryptography`, `h11`, `pyjwt`); no model runtime, no agent loop |

### `docs/v1` architecture (8 rows)

| ID | Specification | Delivered by | Status | Evidence |
|---|---|---|---|---|
| PK-ARCH-001 | `docs/v1` architecture | P2 | satisfied | classified in P8 verification-1: `requires-python >=3.12`, only Python in the package |
| PK-ARCH-002 | `docs/v1` architecture | P2, P7 | satisfied: weak evidence | classified in P8 verification-1: no file of `src/processkit` is byte-identical to a Python file under `archive/`; nothing stronger was checked |
| PK-ARCH-010 | `docs/v1` architecture | P2, P3, P5 | satisfied; PK1-P5 closure not independently verified (OD-76) | `tests/unit/test_architecture.py`; P2 verification-1, risks item 6; P3 verification-1, architecture checks; P5 verification-2; P5 plan amendments, closure state |
| PK-ARCH-011 | `docs/v1` architecture | P2, P3, P4, P5 | satisfied; PK1-P5 closure not independently verified (OD-76) | `tests/unit/test_architecture.py`; P2 verification-1, risks item 6; P5 verification-2; P5 plan amendments, closure state |
| PK-ARCH-012 | `docs/v1` architecture | P1 | satisfied | packaged schemas equal the frozen ones; P2 verification-1, risks item 6 |
| PK-ARCH-013 | `docs/v1` architecture | P1 | corrected (V1-08), closure not independently verified (PK1-P8 verification round 2) | `tools/generate.py --check`; P2 verification-1, risks item 6; the minor finding V1-08 (the `spec-freeze` gate trusted the manifest it checks) was corrected after PK1-P8 verification round 1: the gate also compares each frozen version with the tree of its tag (`19d8a6e4`; implementation log section 9) |
| PK-ARCH-014 | `docs/v1` architecture | P4 | satisfied | classified in P8 verification-1: the cache under `.processkit/` is rebuilt by `fetch`; ADR 0003 |
| PK-ARCH-015 | `docs/v1` architecture | P2 | satisfied | classified in P8 verification-1: the journeys run in a clean environment without any other product |

### `docs/v1` verification (8 rows)

| ID | Specification | Delivered by | Status | Evidence |
|---|---|---|---|---|
| PK-TEST-001 | `docs/v1` verification | P1, P8 | satisfied | fixtures for every published schema (`f6d534d5`, `tests/unit/generator/test_schema_fixtures.py`, passes); P8 verification-1 |
| PK-TEST-002 | `docs/v1` verification | P1 | satisfied | classified in P8 verification-1: ontology generator and registry tests in `tests/unit/ontology/` |
| PK-TEST-003 | `docs/v1` verification | P4 | satisfied | P4 verification-1 section 5 (matrix observed black-box) |
| PK-TEST-004 | `docs/v1` verification | P3 | satisfied | P3 verification-2, regression probes (determinism, cache) |
| PK-TEST-005 | `docs/v1` verification | P3 | satisfied | P3 verification-2 (CLI parity, 27 combinations); discovery against published schemas |
| PK-TEST-006 | `docs/v1` verification | P5 | corrected, closure not independently verified (OD-76) | negative matrix in the P5 dev note; the cases of V-01 to V-03 and of round 2 were added with the corrections; P5 verification-2; P5 plan amendments, closure state |
| PK-TEST-007 | `docs/v1` verification | P2, P3 | satisfied | P2 verification-2 (hostile values, links); P3 verification-1 (hostile arguments) |
| PK-TEST-008 | `docs/v1` verification | P2 | satisfied | classified in P8 verification-1: temporary repositories and `clean_env` in both suites |

### `docs/v1` release (3 rows)

| ID | Specification | Delivered by | Status | Evidence |
|---|---|---|---|---|
| PK-REL-001 | `docs/v1` release | P8 | partially satisfied: clean-tree build, checksums, and SBOM shown; tag and signatures blocked (A8-02) | P8 verification-1, release build |
| PK-REL-002 | `docs/v1` release | P8 | partially satisfied: mechanism shown on Linux arm64 for a development candidate | `artifact-verification.md`; P8 verification-1, artifact verification; the release candidates are PK1-P9 |
| PK-REL-003 | `docs/v1` release | — | deferred to P10 (owner) | applies once a tag is published |
