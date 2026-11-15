# PK1-P8 — conformance matrix

Cycle: roadmap phase PK1-P8, branch `feat/pk1-p8-beta`.

**This matrix describes the product code of the commit
`c85ae610`**, the merge of the corrections after the independent
verification round 3 (the last round). Round 3 has two reports, both
at `0aa6f25c`, whose code is that of the merge of the corrections
after round 2: the PK1-P5 part
([`../PK1-P5/verification-3.md`](../PK1-P5/verification-3.md)) and the
PK1-P8 part ([`verification-3.md`](verification-3.md)). Round 1
([`verification-1.md`](verification-1.md)) judged `c147aa87`; round
2 ([`verification-2.md`](verification-2.md)) judged `ef6b43a4`.
Between `0aa6f25c` and `c85ae610`, `spec/`, `.standards/`,
`tests/acceptance`, `tests/golden`, `pyproject.toml`, `uv.lock`,
`ontology/`, and `src/processkit/_data` are unchanged; product files
of the shared server (X-01 to X-03), of the file-system and write
paths and the CLI (V3-01 to V3-06), `tools/release/gates.py` (V3-07),
`tools/gen/`, unit tests, the guide and reference pages of the shared
server, troubleshooting, and records changed (`implementation-log.md`
sections 12 and 13). The commits after `c85ae610` change records
only. No verifier has seen any commit after `0aa6f25c`, and no
further verification round is authorized.

**The statuses are taken from the verification records.** A status is
the last statement of the verifier of the delivering phase, or, for
the rows that PK1-P8 verification rounds 1 to 3 name, the status of
the latest report; the six row corrections of round 2 and the row
classifications of round 3 are applied. The integration owner
classified no row by his own judgment and re-verified nothing for
this matrix. One rule is stated openly: a row that round 3 classified
"partially satisfied" and whose finding was corrected after the round
is "corrected, closure not independently verified". That status claims
nothing about the correction. A row that round 3 classified
"satisfied" with a minor finding stays "satisfied", as round 2 did for
V2-03; its evidence names the finding and its unverified correction.

**PK1-P5 was verified a third time.** The owner authorized the third
round on 2026-11-14 (OD-76). It closed the findings W-01 to W-03 of
round 2 by reproduction and found four minor findings (X-01 to X-04),
which were corrected after it. The qualifier "PK1-P5 closure not
independently verified (OD-76)" that every PK1-P5 row carried until
then is removed.

**Owner decisions.** Where a decision of the product owner of
2026-11-14 or 2026-11-15 (`baseline.md` section 5, table "Decisions of
the product owner") resolves a row, the row cites it instead of
"blocked by an owner decision": A8-02 (signing), A8-03 and OD-71 (the
reference host and the request-rate load model), OD-19 (output schema
in `mcp-context-serving@v2`), OD-75 and A8-06 (a beta with a stated
partial platform matrix), OD-99 (the remaining window of repository
reads), OD-101 and OD-102 (behaviour accepted). The owner also holds
the beta until standards delivery (#220) is implemented
(`../PK1-P11/`).

One row for every normative requirement of the nine frozen
specifications (474) and for the 22 non-normative IDs of `docs/v1`
(PK-PROD-002, -013, -024; PK-ARCH; PK-TEST; PK-REL): 496 rows.
Baseline, owner decisions (OD), and ambiguities (A8):
[`baseline.md`](baseline.md). Work packages (WP8) and follow-ups (FU):
[`plan.md`](plan.md) as amended by
[`plan-amendments.md`](plan-amendments.md).

Bottom line: of 496 rows, 421 are satisfied, 40 are satisfied under an interim
reading that waits for the owner, 6 are corrected after verification round 3
without an independent verification of the correction (4 of the PK1-P5 part, 2
of the PK1-P8 part), 7 are partially satisfied, 6 are blocked by an owner
decision, 7 are deferred to the host, to PK1-P9, or to PK1-P10, 7 are
specification inconsistencies, and 2 are not applicable. 94 rows are delivered
by PK1-P5; verification round 3 judged them, so none carries the OD-76
qualifier any more. Every partially satisfied row names who closes it (section
4). No verification round is left: the rows corrected after round 3 stay
"closure not independently verified", and PK1-P9 verifies the release
candidates again. The beta is held for standards delivery (#220) by the
owner's decision of 2026-11-14.

## 1. How this matrix was made

- Generator: `matrix-generator/p8-conformance-matrix-generator.py` in
  this directory. It reads its text fragments from its own directory
  and runs from any working directory. With `--check` it writes
  nothing and fails when this file differs from its output.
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
    or the classification of PK1-P8 verification rounds 1 to 3. A
    minor finding that the verifier filed on a satisfied row, and its
    correction after the round, are named in the evidence.
  - *satisfied under an interim reading*: satisfied only under the
    named reading, which waits for the owner (baseline section 5).
  - *corrected, closure not independently verified (no verification
    round left)*: verification round 3 classified the row partially
    satisfied, and its finding was corrected after that round; no
    verifier checked the correction, and no further round is
    authorized. This is not "satisfied". Four rows are of the PK1-P5
    part (X-01 to X-03; one of them, PK-TEST-006, round 3 did not
    classify, but its negative tests changed with the corrections), two
    of the PK1-P8 part (V3-01, V3-04, V3-06). PK1-P9 verifies the
    release candidates again.
  - *partially satisfied*: a part is shown and a part is open. Section
    4 names who closes it.
  - *blocked by an owner decision*: the row cannot be closed before
    the named, still open decision (plan amendment F5). It is not
    deferred. A row whose decision the owner has taken cites it and
    has another status.
  - *deferred to host, P9, or P10*: only the human-controlled host,
    the reference host of PK1-P9, or the publication phase can show
    it; the phase or work package is named.
  - *specification inconsistency*: the frozen text contradicts itself;
    the implemented reading and the proposed change are in baseline
    section 5.
  - *not applicable*: nothing to build, with the rationale.
- **Rows delivered by PK1-P5:** 94, alone or with another phase
  (column "P5" in section 2). Until verification round 3 each carried
  the qualifier "PK1-P5 closure not independently verified (OD-76)".
  Round 3 classified the 97 rows of the PK1-P5 traceability matrix: 84
  satisfied, 3 partially satisfied (PK-ACC-014, -036, -038), 4 blocked
  by an owner decision (PK-PROD-011, PK-ACC-023, PK-ACC-039,
  PK-PERF-003), 4 not applicable (delivered earlier: PK-SEC-002, -003,
  -018, -028), and 2 deferred with recorded authority (PK-SEC-010,
  -030). 91 of the 97 are rows PK1-P5 delivers here; the other three
  of the 94 are the `docs/v1` rows PK-ARCH-010, -011, and PK-TEST-006.
  The qualifier is removed from every row. PK-ACC-039 keeps its status
  "specification inconsistency" (V-08, OD-55), as round 3 names it.
- **Evidence:** a note where the status needs one; the verification
  report; then the journeys of the row and the unit test directories
  that exist in the tree. Reports are under
  `dev-notes/cycles/PK1-P<n>/`. "P8 verification-1" is
  [`verification-1.md`](verification-1.md) of this directory; "P8
  verification-3" is its [`verification-3.md`](verification-3.md).
  The PK1-P5 rows cite "P5 verification-3", that is
  `../PK1-P5/verification-3.md`.
- Black-box evidence for every specification is the acceptance suite
  under `tests/acceptance/<area>/`: 1827 tests passed against the
  installed wheel on CPython 3.12, 3.13, and 3.14 on Linux arm64
  ([`artifact-verification.md`](artifact-verification.md), which
  names the commit of its runs; the runs at `75e761a1` precede the
  corrections after verification round 3 and are repeated on the
  final candidate). What the
  suite leaves out and why is in `tests/acceptance/DEFERRED-*.md`.
- One difference to the verification report: it lists PK-CLI-036 among
  the rows whose status stays. The earlier matrix had it as
  "satisfied"; this matrix gives the status the report states,
  "satisfied under an interim reading: OD-05".

## 2. Counts

### By status

| Status | Rows | Of these delivered by PK1-P5 |
|---|---|---|
| satisfied | 421 | 75 |
| satisfied under an interim reading | 40 | 10 |
| corrected, closure not independently verified | 6 | 4 |
| partially satisfied | 7 | 1 |
| blocked by an owner decision | 6 | 2 |
| deferred to host, P9, or P10 | 7 | 0 |
| specification inconsistency | 7 | 2 |
| not applicable | 2 | 0 |
| **Total** | 496 | 94 |

### By specification

| Source | Rows | sat. | interim | corrected | partial | blocked | deferred | inconsist. | n/a | P5 |
|---|---|---|---|---|---|---|---|---|---|---|
| `ontology@v1` | 57 | 55 | 0 | 0 | 0 | 0 | 0 | 0 | 2 | 1 |
| `repository-storage@v1` | 38 | 33 | 3 | 1 | 0 | 0 | 0 | 1 | 0 | 0 |
| `content-kinds@v1` | 71 | 65 | 4 | 0 | 0 | 0 | 0 | 2 | 0 | 0 |
| `cli@v1` | 75 | 64 | 3 | 1 | 4 | 1 | 2 | 0 | 0 | 3 |
| `mcp-context-serving@v1` | 81 | 70 | 5 | 0 | 1 | 1 | 2 | 2 | 0 | 16 |
| `inheritance@v1` | 48 | 38 | 10 | 0 | 0 | 0 | 0 | 0 | 0 | 5 |
| `access-control@v1` | 45 | 34 | 5 | 3 | 0 | 2 | 0 | 1 | 0 | 45 |
| `security@v1` | 27 | 22 | 3 | 0 | 0 | 0 | 2 | 0 | 0 | 21 |
| `v0-migration@v1` | 32 | 23 | 7 | 0 | 0 | 1 | 0 | 1 | 0 | 0 |
| `docs/v1` product | 3 | 2 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 |
| `docs/v1` architecture | 8 | 8 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 2 |
| `docs/v1` verification | 8 | 7 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 1 |
| `docs/v1` release | 3 | 0 | 0 | 0 | 2 | 0 | 1 | 0 | 0 | 0 |
| **Total** | 496 | 421 | 40 | 6 | 7 | 6 | 7 | 7 | 2 | 94 |

Columns: satisfied; satisfied under an interim reading; corrected, closure
not independently verified; partially satisfied; blocked by an owner
decision; deferred to host, P9, or P10; specification inconsistency;
not applicable; rows delivered by PK1-P5.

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

| Matrix | Rows | sat. | interim | corrected | partial | blocked | deferred | inconsist. | n/a | P5 |
|---|---|---|---|---|---|---|---|---|---|---|
| contract | 299 | 266 | 22 | 2 | 0 | 3 | 0 | 6 | 0 | 20 |
| ontology | 58 | 56 | 0 | 0 | 0 | 0 | 0 | 0 | 2 | 1 |
| security | 28 | 23 | 3 | 0 | 0 | 0 | 2 | 0 | 0 | 21 |
| access-control | 46 | 34 | 5 | 4 | 0 | 2 | 0 | 1 | 0 | 46 |
| inheritance | 49 | 39 | 10 | 0 | 0 | 0 | 0 | 0 | 0 | 5 |
| platform | 16 | 3 | 0 | 0 | 7 | 1 | 5 | 0 | 0 | 1 |
| **Total** | 496 | 421 | 40 | 6 | 7 | 6 | 7 | 7 | 2 | 94 |

What each matrix needs before it passes:

- **contract:** PK-STORE-013 (V3-01, V3-04) and PK-CLI-029 (V3-06)
  were corrected after verification round 3 and are not independently
  verified; no round is left, and PK1-P9 verifies the candidates
  again. The remaining window of rooted reads is accepted for the beta
  (OD-99); the macOS window of `fetch` is the host's (OD-96).
  PK-PROD-004 waits for `mcp-context-serving@v2` (OD-19, decided).
  The owner decides OD-60 (PK-CLI-012), OD-69 (PK-COMPAT-002), and
  OD-58 (PK-PROD-013), and answers the 22 interim readings and the 6
  specification inconsistencies.
- **ontology:** nothing open in the container; OD-01, OD-02, and OD-86
  wait for the owner.
- **security:** PK-SEC-010 and -030 are PK1-P10 work on the host
  (A8-02, decided: signed as `security@v1` requires); three interim
  readings (PK-SEC-019, -021, -025). Round 3 found PK-SEC-004 and
  PK-SEC-011 satisfied; the minor V3-07 of PK-SEC-011 was corrected
  after it and is not verified.
- **access-control:** round 3 judged all 46 rows. PK-ACC-014, -036,
  -038 and PK-TEST-006 were corrected after it (X-01 to X-03) and are
  not verified; the behaviour of X-02 and X-03 is accepted (OD-101,
  OD-102). PK-PROD-011 and PK-ACC-023 wait for OD-40, OD-78, and
  OD-90; OD-55 (V-08, V-09, PK-ACC-039); five interim readings.
- **inheritance:** ten interim readings wait for the owner (among them
  OD-89, the R-01 reading). `ssh` sources and a real remote are host
  evidence. The findings V1-01 and V1-07 concern `fetch`; their row is
  PK-STORE-013 in the contract matrix, verified on Linux in round 2.
  `fetch` interrupted while Git lists references (V2-02, OD-95) is
  closed in round 3; its residual V3-06 is corrected and not verified
  (PK-CLI-029).
- **platform:** x86_64 Linux and macOS on the host (WP8-10); the beta
  may name them as a recorded exception (OD-75, A8-06, decided). The
  reference host in PK1-P9 (A8-03, decided) and `mcp-context-serving@v2`
  with the request-rate model (OD-71, decided) for PK-PERF-003; OD-93
  for PK-PERF-002; the tag and the signatures in PK1-P10 (A8-02); the
  release candidates (PK1-P9).

### Documentation matrix

Surfaces that the documentation standard and cycle §10 require for a
release, with their state on this branch after the corrections for
the verification findings V1-03, V1-04, V1-05, and V1-10 to V1-13, and
of the findings of round 3 named in the rows.
"Current" means: describes the v1 implementation of this branch as
observed. Sources of the state: PK1-P8 verification round 1, section
"Documentation" (the guide's quick start and journeys 1, 2, 3, 4, 5,
and 7 ran from the installed wheel), PK1-P8 verification round 2
(records of V2-04) and round 3 ("Records (V2-04)"), and the corrections
named in the row. The corrections after round 3 are not verified.

| Surface | State | Open, and who closes it |
|---|---|---|
| `README.md` (status, install, quick start, compatibility) | current: v0.x is the supported default, the v1 sections are labelled prerelease | — |
| Installation and verification guide, `docs/guide/install.md` | current for an unsigned build from a clone; no verified installation, because nothing is signed | PK1-P10: signatures (A8-02, decided) |
| Quick start, `docs/guide/quick-start.md` | current; the Git identity prerequisite was added (V1-10) | — |
| The seven release journeys, `docs/guide/journeys.md` | current as documentation, corrected for V1-10 (journey 3, journey 4 setup, prerequisites); one run of an unsigned wheel on Linux arm64; a live harness session and a real identity provider were not run | PK1-P9: the journeys from candidate artifacts on every target |
| CLI reference, `docs/reference/cli.md` and the generated pages | current (generated; `tools/generate.py --check` passes) | — |
| MCP server and tools reference | current (generated) | — |
| MCP setup per harness, `docs/guide/mcp-setup.md` | current; harnesses were registered, no session ran | host or PK1-P9 |
| Inheritance reference, `docs/reference/inheritance.md` | current, regenerated with the correction of V1-01 and V1-07 (section "Private directory"; the remaining window on platforms without descriptor paths is stated); verified on Linux in round 2 | host: the window on macOS (OD-96) |
| Shared-server operation, `docs/guide/shared-server.md`, `docs/reference/shared-server.md` | current, corrected for V1-03 (anonymous access is no authenticator) and V1-04 (performance); the group bound (X-02) and the refusal of a bundle without a self-signed certificate (X-03) added after round 3, not verified; both behaviours accepted (OD-101, OD-102) | — |
| Security and threat model, `docs/guide/security.md`, `docs/reference/shared-server-security.md` | current, corrected for V1-11: every residual is worded as open | owner: the residuals (OD-40, OD-55, OD-78, OD-81, OD-90) |
| Migration guide, `docs/guide/migration.md`, `docs/reference/migration.md` | partial: no page states that a `SKILL.md` changed after the last write of a run is not refused (FU-11, OD-87) | integration owner, before the final candidate |
| Troubleshooting, authoring, concepts (`docs/guide/`) | current, corrected for V1-10; troubleshooting corrected for V3-03 after round 3, not verified | — |
| `CHANGELOG.md` | draft entry `Unreleased` for the beta; the alpha history below it keeps a second `[Unreleased]` heading | release commit (A8-07) |
| Release notes `release-notes/v1.0.0-beta.1.md` | draft, corrected for V1-04, V1-12, V2-04, and V3-03; held with the beta until #220 is implemented | release commit (A8-07) |
| `SECURITY.md` (supported versions, reporting) | current for the prerelease | — |
| `MAINTENANCE.md`, `CONTRIBUTING.md` | partial, corrected for V1-10: `MAINTENANCE.md` refers to the list of open decisions without a count; `CONTRIBUTING.md` still says that the feature freeze is proposed and not declared, although the owner declared it (A8-08, 2026-11-14) | integration owner: `CONTRIBUTING.md` |
| Release build description, `docs/release-build.md` | current: the gates `locked-digests` and `spec-freeze` (freeze tags) are described | — |
| `docs/dependencies.md` | current; checked by the release gate `dependency-record` | — |
| `docs/v1/README.md` | current | — |
| Documentation site `docs-site/` | not current: describes the alpha product | owner: A8-14; host |
| Roadmap evidence links | present for PK1-P0 to PK1-P8 with the dev note of PK1-P8; no status was changed | owner: statuses after the merge (A8-12) |
| Dev note of PK1-P8 | present: `dev-notes/PK1-P8-beta-conformance.md` | — |

Counts: 22 surfaces; current 17, draft 2, partial 2, not current 1.

## 4. Rows that are not plainly "satisfied"

Every row whose status is not "satisfied", with its basis and with the one who
closes it. No row is partially satisfied without a named closer: the
implementation track, the integration owner, the host, or the owner.

| ID | Matrix | Status | Basis | Who closes it |
|---|---|---|---|---|
| PK-MODEL-031 | ontology | not applicable | optional; no semantic-web projection ships in v1 (P2 traceability) | — |
| PK-MODEL-042 | ontology | not applicable | review criterion, nothing to build (P2 traceability) | — |
| PK-STORE-001 | contract | satisfied under an interim reading: OD-04 (nested repository target, P2 R-04) | R-04 re-verified in P8 verification-1: `storage.undeclared-path`, category `usage`, exit 2 | owner: accepts the reading or schedules the `@v2` change |
| PK-STORE-045 | contract | satisfied under an interim reading: N-03 (P2) | P2 verification-2, verification-closure | owner: accepts the reading or schedules the `@v2` change |
| PK-STORE-046 | contract | satisfied under an interim reading: N-03 (P2) | P2 verification-2, verification-closure | owner: accepts the reading or schedules the `@v2` change |
| PK-STORE-013 | contract | corrected (V3-01, V3-04), closure not independently verified (no verification round left) | writes, the `fetch` scratch directory, and reads under a racing writer: V2-01 closed in P8 verification-3 (99,564 swept runs, 7,200 racing runs, 12,900 MCP stdio calls, no outside descriptor). The remaining window of OD-99 (checks by path and serving stamps; links inside their boundary; the root opened by path; Git reading the working tree) was accepted for the beta (OD-99, owner decision of 2026-11-14, baseline section 5). P8 verification-3 classifies the row partially satisfied: an `apply -f` input inside the repository was read through a link out of it (V3-01), and a FIFO lock gave `cli.io-error` (V3-04). Corrected after that round (`7e5c0f6a`, `7a38d090`; implementation log section 13). The macOS window of `fetch` is open (OD-96) | PK1-P9: the release candidates are verified again; no further verification round of PK1-P8 is authorized; host: OD-96 (macOS) |
| PK-STORE-062 | contract | specification inconsistency: revision scope (OD-03) | item-set-wide flag against `revision.schema.json`; P2 verification-2 | owner: the proposed `@v2` change (baseline section 5) |
| PK-CONT-021 | contract | specification inconsistency: D-06 (OD-07) | rule skipped for amending Standards; P2 verification-2 | owner: the proposed `@v2` change (baseline section 5) |
| PK-STD-006 | contract | satisfied under an interim reading: D-06 (P2) | P2 verification-2, verification-closure; P4 verification-2 | owner: accepts the reading or schedules the `@v2` change |
| PK-PROC-012 | contract | specification inconsistency: IL1-04 (OD-06) | implemented as any state of the process; P2 verification-2 | owner: the proposed `@v2` change (baseline section 5) |
| PK-CONT-011 | contract | satisfied under an interim reading: N-09, N-24 (P3) | questioned by proof finding F-01 (OD-59) | owner: accepts the reading or schedules the `@v2` change |
| PK-CONT-018 | contract | satisfied under an interim reading: N-09, N-24 (P3) | questioned by proof finding F-01 (OD-59) | owner: accepts the reading or schedules the `@v2` change |
| PK-CONT-020 | contract | satisfied under an interim reading: E-01 (P2) | P2 verification-2, verification-closure | owner: accepts the reading or schedules the `@v2` change |
| PK-CLI-002 | contract | satisfied under an interim reading: E-02 (P2) | P2 verification-2, verification-closure | owner: accepts the reading or schedules the `@v2` change |
| PK-CLI-049 | contract | satisfied under an interim reading: instance concept as TYPE (P3) | P2 verification-2, verification-closure | owner: accepts the reading or schedules the `@v2` change |
| PK-CLI-029 | contract | corrected (V3-06), closure not independently verified (no verification round left) | real-signal tests `tests/unit/cli/test_real_signals.py` (`52cbcb87`); the listing of references (V2-02, OD-95) closed in P8 verification-3. P8 verification-3 classifies the row partially satisfied: a signal as `git ls-tree` ended let `fetch` write its cache and end `succeeded`, and a signal during the final Git call of `fetch`, `format`, or `lock` was dropped (V3-06). Corrected after that round (`dca38f18`, `f662269e`; implementation log section 13); a signal during the start of the interpreter remains (FU-03, OD-87) | PK1-P9: the release candidates are verified again; no further verification round of PK1-P8 is authorized |
| PK-CLI-012 | contract | blocked by an owner decision: OD-60 | second half of P2 R-03: `apply` binds a `-f` source outside the repository by its absolute path; FU-02 is not contract-neutral (P8 implementation log section 3) | owner: OD-60 (a correction, or `cli@v2`) |
| PK-CLI-036 | contract | satisfied under an interim reading: OD-05 | FU-10 (P7 R-02 as changed) re-verified in P8 verification-1 | owner: accepts the reading or schedules the `@v2` change |
| PK-CLI-016 | platform | partially satisfied: Linux arm64 done | `artifact-verification.md` section 2; x86_64 Linux and macOS not run; the beta may name the missing platforms as a recorded exception (OD-75, A8-06, owner decision of 2026-11-14, baseline section 5) | host: x86_64 Linux and macOS (WP8-10) |
| PK-CLI-017 | platform | partially satisfied | artifact half shown on Linux arm64 with a `PATH` of `git` and `openssl` and an empty home directory (`artifact-verification.md`; `DEFERRED-part2.md`). A first-use run with a read-only home directory passed at `ef6b43a4` on CPython 3.12 (base install), 3.13 and 3.14 (base and extra `server` each); run by the integration owner, not by a verifier. The other targets are open | host: the other targets (WP8-10) |
| PK-CLI-018 | platform | partially satisfied: Linux arm64 done | `artifact-verification.md` section 2; x86_64 Linux and macOS not run; the beta may name the missing platforms as a recorded exception (OD-75, A8-06, owner decision of 2026-11-14, baseline section 5) | host: x86_64 Linux and macOS (WP8-10) |
| PK-CLI-019 | platform | deferred to host (WP8-10) | needs macOS or a case-insensitive filesystem; not run | host: WP8-10; the beta names the missing platforms as a recorded exception (OD-75, A8-06) |
| PK-CLI-020 | platform | deferred to host (WP8-10) | needs black-box runs on macOS (signals, terminal, file locking, file replacement); not run | host: WP8-10; the beta names the missing platforms as a recorded exception (OD-75, A8-06) |
| PK-CLI-045 | platform | partially satisfied: CPython 3.12, 3.13, 3.14 on Linux arm64 | `artifact-verification.md` section 2; other targets not run; the beta may name the missing platforms as a recorded exception (OD-75, A8-06, owner decision of 2026-11-14, baseline section 5) | host: the other targets (WP8-10) |
| PK-PROD-004 | contract | specification inconsistency: V-03 (OD-19) | frozen `outputSchema` cannot be resolved by a validating client; blocks release journey 5; P3 verification-2. OD-19 decided (owner decision of 2026-11-14, baseline section 5): `mcp-context-serving@v2` gives tools a self-contained output schema; release journey 5 waits for that version | implementation track: `mcp-context-serving@v2` frozen and implemented (OD-19; roadmap proposal PK1-P13) |
| PK-MCP-011 | contract | specification inconsistency: V-05 (OD-20) | fallback briefing can exceed the budget; P3 verification-2 | owner: the proposed `@v2` change (baseline section 5) |
| PK-MCP-042 | contract | satisfied under an interim reading: reload race, interim code (P3) | P3 verification-2; P4 verification-2 | owner: accepts the reading or schedules the `@v2` change |
| PK-MCP-081 | contract | satisfied under an interim reading: E-04 (P3) | P3 verification-2; P5 verification-3 | owner: accepts the reading or schedules the `@v2` change |
| PK-MCP-085 | contract | satisfied under an interim reading: E-01 (P3), IL3-04 | P3 verification-2 | owner: accepts the reading or schedules the `@v2` change |
| PK-MCP-088 | contract | satisfied under an interim reading: IL3-06 (P3) | P3 verification-2; P5 verification-3 | owner: accepts the reading or schedules the `@v2` change |
| PK-MCP-089 | contract | satisfied under an interim reading: O-4 (P4) | P3 verification-2; P4 verification-2 | owner: accepts the reading or schedules the `@v2` change |
| PK-PERF-001 | platform | deferred to PK1-P9 on the reference host (A8-03) | A8-03 decided (owner decision of 2026-11-14, baseline section 5): the reference host stays the one in `performance.method`, its measurement is PK1-P9 work; development host: met (`performance.md` section 1) | host: PK1-P9, the measurement on the reference host |
| PK-PERF-002 | platform | blocked by an owner decision: OD-93 | reference host: PK1-P9 (A8-03, owner decision of 2026-11-14, baseline section 5); development host: met in the steady state, not met for two seconds after a change of the working copy (`performance.md` sections 1 and 5.7; OD-93) | owner: OD-93; host: the measurement on the reference host (PK1-P9, A8-03) |
| PK-PERF-003 | platform | partially satisfied: request-rate model decided (OD-71) | OD-71 decided (owner decision of 2026-11-14, baseline section 5): each of the 50 principals sends one request per second, stated by `mcp-context-serving@v2`; the reference host stays the one in `performance.method` (A8-03). Development host, request-rate reading: cached p95 23.8 ms, uncached 30.2 ms, both met; literal closed loop: cached p95 469 ms (`performance.md` section 1; raw `http-literal-up2.json`). P5 verification-3: W-02 closed, memory bounded. Open until `mcp-context-serving@v2` is implemented and measured | implementation track: `mcp-context-serving@v2` (OD-71; roadmap proposal PK1-P13); then the measurement on the reference host (PK1-P9) |
| PK-PERF-004 | platform | deferred to PK1-P9 on the reference host (A8-03) | A8-03 decided (owner decision of 2026-11-14, baseline section 5); nothing measured on the reference host or recorded in release evidence (`performance.md`) | host: PK1-P9, the measurement on the reference host and its release evidence |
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
| PK-PROD-011 | access-control | blocked by an owner decision: OD-40, OD-78, OD-90 | W-01 (round 2, blocking) closed in P5 verification-3 by reproduction (the original attack and ten variants); no new disclosure found. The row depends on the residuals that the owner has not accepted: N-17 and N-34 (OD-40), OD-78, OD-90 | owner: OD-40, OD-78, OD-90 (accept the residuals, or `access-control@v2`) |
| PK-ACC-014 | access-control | corrected (X-01), closure not independently verified (no verification round left) | V-01 fixed in round 2 and closed in P5 verification-3; P5 verification-3 classifies the row partially satisfied: two lists of one CA whose issuer names are canonically equal passed the start-up guard, and a revocation in the second list was ignored (X-01, minor). Corrected after that round (`5373927e`; implementation log section 12): names are compared in the canonical form of OpenSSL, and such a second list refuses the start (`access.file-unusable`) | PK1-P9: the release candidates are verified again; no further verification round of PK1-P8 is authorized |
| PK-ACC-034 | access-control | satisfied under an interim reading: N-01 (P3), E-01 (P5) | P5 verification-3 | owner: accepts the reading or schedules the `@v2` change |
| PK-ACC-036 | access-control | corrected (X-02), closure not independently verified (no verification round left) | interim reading E-03 (P5) for the issuer's trust store stays (OD-37). P5 verification-3 classifies the row partially satisfied: a valid token with more than 1024 groups was rejected as `invalid-token`, a bound the contract does not state (X-02, minor). Corrected after that round (`32eff168`; implementation log section 12): the bound is kept, documented, and logged with the cause `too-many-groups`; the bound was accepted as beta behaviour (OD-101, owner decision of 2026-11-15, baseline section 5) | PK1-P9: the release candidates are verified again; no further verification round of PK1-P8 is authorized |
| PK-ACC-038 | access-control | corrected (X-01, X-03), closure not independently verified (no verification round left) | W-03 (delta lists) closed in P5 verification-3 by refusal (OD-77 open); P5 verification-3 classifies the row partially satisfied for X-01 (a revoked certificate passed) and X-03 (an intermediate CA alone in a bundle anchored nothing, without a warning). Corrected after that round (`5373927e`, `d8bca17c`; implementation log section 12): canonical name comparison; a bundle without a self-signed certificate refuses the start (`access.file-unusable`), accepted as beta behaviour (OD-102, owner decision of 2026-11-15, baseline section 5) | PK1-P9: the release candidates are verified again; no further verification round of PK1-P8 is authorized |
| PK-ACC-039 | access-control | specification inconsistency: V-08 (OD-55) | a proxy rejection falls through the chain; the contract behaviour is restored (`36b73c8b`); unchanged in P5 verification-3 | owner: the proposed `@v2` change (baseline section 5) |
| PK-ACC-023 | access-control | blocked by an owner decision: OD-40, OD-78, OD-90 | W-01 (round 2, blocking) closed in P5 verification-3 by reproduction (the original attack and ten variants); no new disclosure found. The row depends on the residuals that the owner has not accepted: N-17 and N-34 (OD-40), OD-78, OD-90 | owner: OD-40, OD-78, OD-90 (accept the residuals, or `access-control@v2`) |
| PK-ACC-024 | access-control | satisfied under an interim reading: N-17 (P5) | P5 verification-3 | owner: accepts the reading or schedules the `@v2` change |
| PK-ACC-026 | access-control | satisfied under an interim reading: N-38 (OD-62) | V-05 fixed in round 2; P5 plan amendments, "Open for the owner" | owner: accepts the reading or schedules the `@v2` change |
| PK-ACC-046 | access-control | satisfied under an interim reading: local access set, N-21 (P3) | P5 verification-3 | owner: accepts the reading or schedules the `@v2` change |
| PK-ACC-053 | access-control | satisfied under an interim reading: N-38 (OD-62) | V-05 fixed in round 2; P5 plan amendments, "Open for the owner" | owner: accepts the reading or schedules the `@v2` change |
| PK-SEC-019 | security | satisfied under an interim reading: N-01 (P3), E-01 (P5) | P2 verification-2, verification-closure; P3 verification-2; P5 verification-3 | owner: accepts the reading or schedules the `@v2` change |
| PK-SEC-021 | security | satisfied under an interim reading: hostile values (P2) | P2 verification-2, verification-closure; P3 verification-2; P4 verification-2; P5 verification-3 | owner: accepts the reading or schedules the `@v2` change |
| PK-SEC-010 | security | deferred to P10 (signing, A8-02) | A8-02 decided (owner decision of 2026-11-14, baseline section 5): releases are signed as `security@v1` requires (Sigstore keyless, release workflow identity), no exception for an unsigned beta; signing is PK1-P10 work on the host. Nothing is signed yet; build record `signatures.present: false`; deferred with recorded authority in P5 verification-3 | host: PK1-P10, the release workflow identity and the signatures (A8-02) |
| PK-SEC-030 | security | deferred to P10 (signing, A8-02) | A8-02 decided (owner decision of 2026-11-14, baseline section 5): releases are signed as `security@v1` requires (Sigstore keyless, release workflow identity), no exception for an unsigned beta; signing is PK1-P10 work on the host. Nothing is signed yet; build record `signatures.present: false`; deferred with recorded authority in P5 verification-3 | host: PK1-P10, the release workflow identity and the signatures (A8-02) |
| PK-SEC-025 | security | satisfied under an interim reading: D5-05 (OD-54) | idle timeout until the first byte, header timeout from it (plan review finding 19) | owner: accepts the reading or schedules the `@v2` change |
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
| PK-TEST-006 | access-control | corrected (X-01, X-03), closure not independently verified (no verification round left) | negative matrix in the P5 dev note; the cases of V-01 to V-03 and of round 2 were added with the corrections and their findings closed in P5 verification-3; the permanent negative tests for X-01 and X-03 were added after that round (`5373927e`, `d8bca17c`; implementation log section 12), not verified | PK1-P9: the release candidates are verified again; no further verification round of PK1-P8 is authorized |
| PK-REL-001 | platform | partially satisfied: clean-tree build, checksums, and SBOM shown; tag and signatures PK1-P10 work (A8-02, decided 2026-11-14) | P8 verification-1, release build | host: PK1-P10, the tag and the signatures (A8-02) |
| PK-REL-002 | platform | partially satisfied: mechanism shown on Linux arm64 for a development candidate | `artifact-verification.md`; P8 verification-1, artifact verification; the release candidates are PK1-P9 | integration owner: the artifact run on the final candidate; PK1-P9 with the host: the candidates on every target |
| PK-REL-003 | platform | deferred to P10 (owner) | applies once a tag is published | owner: PK1-P10, with the first published tag |

### Satisfied rows delivered by PK1-P5

These 75 rows are "satisfied" in PK1-P5 verification round 3 (`0aa6f25c`), the
round the owner authorized on 2026-11-14 (OD-76), or in the report of another
phase that delivers them with PK1-P5. Until that round they carried the
qualifier "PK1-P5 closure not independently verified (OD-76)"; round 3 closed
it. PK-ACC-050 names the minor finding X-03, corrected after the round and not
verified.

| Source | Rows | IDs |
|---|---|---|
| `ontology@v1` | 1 | PK-MODEL-050 |
| `cli@v1` | 3 | PK-PROD-005, PK-OUT-003, PK-OUT-008 |
| `mcp-context-serving@v1` | 12 | PK-MCP-002, PK-MCP-044, PK-MCP-045, PK-MCP-051, PK-MCP-054, PK-MCP-057, PK-MCP-040, PK-MCP-041, PK-MCP-080, PK-MCP-077, PK-MCP-091, PK-MCP-071 |
| `inheritance@v1` | 5 | PK-INH-030, PK-INH-031, PK-INH-059, PK-INH-060, PK-INH-061 |
| `access-control@v1` | 34 | PK-ACC-001, PK-ACC-010, PK-ACC-011, PK-ACC-012, PK-ACC-013, PK-ACC-015, PK-ACC-016, PK-ACC-017, PK-ACC-018, PK-ACC-035, PK-ACC-037, PK-ACC-020, PK-ACC-021, PK-ACC-022, PK-ACC-025, PK-ACC-027, PK-ACC-040, PK-ACC-041, PK-ACC-054, PK-ACC-043, PK-ACC-044, PK-ACC-045, PK-ACC-049, PK-ACC-042, PK-ACC-047, PK-ACC-048, PK-ACC-030, PK-ACC-031, PK-ACC-032, PK-ACC-033, PK-ACC-050, PK-ACC-051, PK-ACC-052, PK-ACC-055 |
| `security@v1` | 18 | PK-SEC-001, PK-SEC-004, PK-SEC-017, PK-SEC-020, PK-SEC-022, PK-SEC-005, PK-SEC-011, PK-SEC-012, PK-SEC-031, PK-SEC-013, PK-SEC-014, PK-SEC-023, PK-SEC-024, PK-SEC-026, PK-SEC-015, PK-SEC-016, PK-SEC-027, PK-SEC-029 |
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
| PK-MODEL-050 | `ontology@v1` | P1, P5 | satisfied | P2 verification-2, verification-closure; P5 verification-3; journey ontology/J7, ont/J7; `tests/unit/server/` |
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
| PK-STORE-013 | `repository-storage@v1` | P1 | corrected (V3-01, V3-04), closure not independently verified (no verification round left) | writes, the `fetch` scratch directory, and reads under a racing writer: V2-01 closed in P8 verification-3 (99,564 swept runs, 7,200 racing runs, 12,900 MCP stdio calls, no outside descriptor). The remaining window of OD-99 (checks by path and serving stamps; links inside their boundary; the root opened by path; Git reading the working tree) was accepted for the beta (OD-99, owner decision of 2026-11-14, baseline section 5). P8 verification-3 classifies the row partially satisfied: an `apply -f` input inside the repository was read through a link out of it (V3-01), and a FIFO lock gave `cli.io-error` (V3-04). Corrected after that round (`7e5c0f6a`, `7a38d090`; implementation log section 13). The macOS window of `fetch` is open (OD-96); P2 verification-2, verification-closure; journey repository-storage/J6; `tests/unit/paths/` |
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
| PK-PROD-005 | `cli@v1` | P2, P3, P5 | satisfied | P2 verification-2, verification-closure; P3 verification-2; P5 verification-3; journey cli/J1, cli/J2, cli/J5; `tests/unit/mcp/` |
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
| PK-CLI-027 | `cli@v1` | P2 | satisfied | P2 R-02 re-verified in P8 verification-1; the minor finding V1-06 (an internal error under a racing swap) was corrected twice (implementation log sections 9 and 10) and verified in P8 verification-2: no internal error in 2,250 racing runs over five commands on three interpreters, nor in 900 `fetch` runs; OD-100 corrected after that round (`8a6ef554`) and closed in P8 verification-3: no exit 5 in 3,000 racing runs on three interpreters. P8 verification-3 records the minor finding V3-05, a pre-existing false success (exit 0) when the root's `processkit.toml` vanished after root selection; corrected after that round (`54d13c3d`, `cli.root-not-found`; not verified); P2 verification-2, verification-closure; journey cli/J3; `tests/unit/kernel/` |
| PK-CLI-028 | `cli@v1` | P2 | satisfied | P2 verification-2, verification-closure; journey cli/J3; `tests/unit/kernel/` |
| PK-CLI-029 | `cli@v1` | P2 | corrected (V3-06), closure not independently verified (no verification round left) | real-signal tests `tests/unit/cli/test_real_signals.py` (`52cbcb87`); the listing of references (V2-02, OD-95) closed in P8 verification-3. P8 verification-3 classifies the row partially satisfied: a signal as `git ls-tree` ended let `fetch` write its cache and end `succeeded`, and a signal during the final Git call of `fetch`, `format`, or `lock` was dropped (V3-06). Corrected after that round (`dca38f18`, `f662269e`; implementation log section 13); a signal during the start of the interpreter remains (FU-03, OD-87); P2 verification-2, verification-closure; `tests/unit/writes/` |
| PK-CLI-030 | `cli@v1` | P2 | satisfied | P2 verification-2, verification-closure; journey cli/J10; `tests/unit/cli/` |
| PK-CLI-031 | `cli@v1` | P2 | satisfied | P2 verification-2, verification-closure; journey cli/J1, cli/J7, cli/J11 |
| PK-CLI-040 | `cli@v1` | P2, P3 | satisfied | P2 verification-2, verification-closure; P3 verification-2; journey cli/J2, cli/J5, cli/J12; `tests/unit/operations/`, `tests/unit/mcp/` |
| PK-CLI-041 | `cli@v1` | P2, P3 | satisfied | P2 verification-2, verification-closure; P3 verification-2; journey cli/J5; `tests/unit/serving/`, `tests/unit/mcp/` |
| PK-CLI-042 | `cli@v1` | P2, P4 | satisfied | P2 verification-2, verification-closure; P4 verification-2; journey cli/J2; `tests/unit/operations/`, `tests/unit/inheritance/` |
| PK-CLI-043 | `cli@v1` | P2, P4 | satisfied | P2 verification-2, verification-closure; P4 verification-2; journey cli/J2; `tests/unit/operations/`, `tests/unit/inheritance/` |
| PK-CLI-008 | `cli@v1` | P2 | satisfied | P8 verification-3: the minor finding V3-05 (a non-`init` command ended `succeeded`, exit 0, with no diagnostic when the selected root's `processkit.toml` vanished after root selection); corrected after that round (`54d13c3d`; implementation log section 13): `cli.root-not-found`, exit 3; not verified; P2 verification-2, verification-closure; journey cli/J1, cli/J3, cli/J6; `tests/unit/repository/` |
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
| PK-CLI-016 | `cli@v1` | — | partially satisfied: Linux arm64 done | `artifact-verification.md` section 2; x86_64 Linux and macOS not run; the beta may name the missing platforms as a recorded exception (OD-75, A8-06, owner decision of 2026-11-14, baseline section 5); journey cli/J1 |
| PK-CLI-017 | `cli@v1` | P2 | partially satisfied | artifact half shown on Linux arm64 with a `PATH` of `git` and `openssl` and an empty home directory (`artifact-verification.md`; `DEFERRED-part2.md`). A first-use run with a read-only home directory passed at `ef6b43a4` on CPython 3.12 (base install), 3.13 and 3.14 (base and extra `server` each); run by the integration owner, not by a verifier. The other targets are open; P2 verification-2, verification-closure; journey cli/J1; `tests/unit/paths/` |
| PK-CLI-018 | `cli@v1` | — | partially satisfied: Linux arm64 done | `artifact-verification.md` section 2; x86_64 Linux and macOS not run; the beta may name the missing platforms as a recorded exception (OD-75, A8-06, owner decision of 2026-11-14, baseline section 5); `tests/acceptance/cli/` |
| PK-CLI-019 | `cli@v1` | — | deferred to host (WP8-10) | needs macOS or a case-insensitive filesystem; not run; `tests/acceptance/cli/` |
| PK-CLI-020 | `cli@v1` | — | deferred to host (WP8-10) | needs black-box runs on macOS (signals, terminal, file locking, file replacement); not run; `tests/acceptance/cli/` |
| PK-CLI-045 | `cli@v1` | — | partially satisfied: CPython 3.12, 3.13, 3.14 on Linux arm64 | `artifact-verification.md` section 2; other targets not run; the beta may name the missing platforms as a recorded exception (OD-75, A8-06, owner decision of 2026-11-14, baseline section 5); `tests/acceptance/cli/` |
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
| PK-OUT-003 | `cli@v1` | P2, P5 | satisfied | P2 verification-2, verification-closure; P5 verification-3; journey cli/J9, acc/J9, acc/J16; `tests/unit/access/` |
| PK-OUT-004 | `cli@v1` | P2 | satisfied | P2 verification-2, verification-closure; journey cli/J8, cli/J9; `tests/unit/kernel/` |
| PK-OUT-005 | `cli@v1` | P2 | satisfied | `version -o json` of the installed wheel reports the built commit as `sourceCommit`; the build record binds commit and tree; P8 verification-1; the deferral authorization is pending (OD-12) and the provenance after a squash merge is open (OD-70); P2 verification-2, verification-closure; journey cli/J1; `tests/unit/operations/` |
| PK-OUT-006 | `cli@v1` | P2 | satisfied | P2 verification-2, verification-closure; journey cli/J1, cli/J3, cli/J9; `tests/unit/kernel/` |
| PK-OUT-007 | `cli@v1` | P2 | satisfied | P2 verification-2, verification-closure; journey cli/J2, cli/J4; `tests/unit/kernel/` |
| PK-OUT-008 | `cli@v1` | P2, P5 | satisfied | V-06 fixed in round 2; P2 verification-2, verification-closure; P5 verification-3; journey cli/J9, acc/J9, acc/J16; `tests/unit/access/` |
| PK-OUT-009 | `cli@v1` | P2 | satisfied | P2 verification-2, verification-closure; journey cli/J8, cli/J9; `tests/unit/kernel/` |
| PK-OUT-010 | `cli@v1` | P2 | satisfied | P2 verification-2, verification-closure; journey cli/J1; `tests/unit/operations/` |

### `mcp-context-serving@v1` (81 rows)

| ID | Specification | Delivered by | Status | Evidence |
|---|---|---|---|---|
| PK-PROD-004 | `mcp-context-serving@v1` | P3, P5 | specification inconsistency: V-03 (OD-19) | frozen `outputSchema` cannot be resolved by a validating client; blocks release journey 5; P3 verification-2. OD-19 decided (owner decision of 2026-11-14, baseline section 5): `mcp-context-serving@v2` gives tools a self-contained output schema; release journey 5 waits for that version; P3 verification-2; P5 verification-3; journey mcp/J1, acc/J1; `tests/unit/conformance/`, `tests/unit/mcp/` |
| PK-PROD-014 | `mcp-context-serving@v1` | P3 | satisfied | P3 verification-2; journey mcp/J1, mcp/J3; `tests/unit/serving/` |
| PK-PROD-023 | `mcp-context-serving@v1` | P3 | satisfied | P3 verification-2; journey mcp/J1; `tests/unit/conformance/` |
| PK-PROD-025 | `mcp-context-serving@v1` | P3 | satisfied | P3 verification-2; journey mcp/J4; `tests/unit/conformance/` |
| PK-PROD-022 | `mcp-context-serving@v1` | P3 | satisfied | P3 verification-2; journey mcp/J4; `tests/unit/conformance/` |
| PK-MCP-001 | `mcp-context-serving@v1` | P3 | satisfied | P3 verification-2; journey mcp/J1; `tests/unit/mcp/` |
| PK-MCP-002 | `mcp-context-serving@v1` | P3, P5 | satisfied | P3 verification-2; P5 verification-3; journey mcp/J1, acc/J1; `tests/unit/mcp/`, `tests/unit/server/` |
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
| PK-MCP-044 | `mcp-context-serving@v1` | P3, P5 | satisfied | P3 verification-2; P5 verification-3; journey mcp/J1, mcp/J6; `tests/unit/serving/` |
| PK-MCP-045 | `mcp-context-serving@v1` | P3, P5 | satisfied | P3 verification-2; P5 verification-3; journey mcp/J6; `tests/unit/serving/` |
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
| PK-MCP-051 | `mcp-context-serving@v1` | P3, P5 | satisfied | P3 verification-2; P5 verification-3; journey mcp/J8; `tests/unit/mcp/`, `tests/unit/server/` |
| PK-MCP-052 | `mcp-context-serving@v1` | P3 | satisfied | P3 verification-2; journey mcp/J1, mcp/J8; `tests/unit/serving/` |
| PK-MCP-053 | `mcp-context-serving@v1` | P3 | satisfied | P3 verification-2; journey mcp/J8; `tests/unit/serving/` |
| PK-MCP-054 | `mcp-context-serving@v1` | P3, P5 | satisfied | P3 verification-2; P5 verification-3; journey mcp/J8; `tests/unit/serving/` |
| PK-MCP-055 | `mcp-context-serving@v1` | P3 | satisfied | P3 verification-2; journey mcp/J8; `tests/unit/serving/` |
| PK-MCP-056 | `mcp-context-serving@v1` | P3 | satisfied | P3 verification-2; journey mcp/J8; `tests/unit/serving/` |
| PK-MCP-057 | `mcp-context-serving@v1` | P5 | satisfied | P5 verification-3; journey mcp/J8; `tests/unit/server/` |
| PK-MCP-040 | `mcp-context-serving@v1` | P3, P5 | satisfied | P3 verification-2; P5 verification-3; journey mcp/J11; `tests/unit/mcp/`, `tests/unit/access/` |
| PK-MCP-041 | `mcp-context-serving@v1` | P3, P5 | satisfied | P3 verification-2; P5 verification-3; journey mcp/J6, mcp/J11, sec/J6; `tests/unit/mcp/`, `tests/unit/server/` |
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
| PK-MCP-080 | `mcp-context-serving@v1` | P3, P5 | satisfied | P3 verification-2; P5 verification-3; journey mcp/J2, acc/J8; `tests/unit/serving/`, `tests/unit/access/` |
| PK-MCP-086 | `mcp-context-serving@v1` | P3 | satisfied | P3 verification-2; journey mcp/J2; `tests/unit/serving/` |
| PK-MCP-090 | `mcp-context-serving@v1` | P3, P4 | satisfied | P3 verification-2; P4 verification-2; journey mcp/J8; `tests/unit/serving/` |
| PK-MCP-074 | `mcp-context-serving@v1` | P3 | satisfied | P3 verification-2; journey mcp/J8; `tests/unit/serving/` |
| PK-MCP-075 | `mcp-context-serving@v1` | P3 | satisfied | P3 verification-2; journey mcp/J8; `tests/unit/serving/` |
| PK-MCP-076 | `mcp-context-serving@v1` | P3 | satisfied | P3 verification-2; journey mcp/J8; `tests/unit/serving/` |
| PK-MCP-077 | `mcp-context-serving@v1` | P3, P5 | satisfied | P3 verification-2; P5 verification-3; journey mcp/J8; `tests/unit/mcp/`, `tests/unit/server/` |
| PK-MCP-072 | `mcp-context-serving@v1` | P3 | satisfied | P3 verification-2; journey mcp/J8; `tests/unit/serving/` |
| PK-MCP-073 | `mcp-context-serving@v1` | P3 | satisfied | P3 verification-2; journey mcp/J8; `tests/unit/serving/` |
| PK-MCP-091 | `mcp-context-serving@v1` | P3, P5 | satisfied | P3 verification-2; P5 verification-3; journey mcp/J6; `tests/unit/serving/` |
| PK-MCP-069 | `mcp-context-serving@v1` | P3 | satisfied | P3 verification-2; journey mcp/J5; `tests/unit/serving/` |
| PK-MCP-070 | `mcp-context-serving@v1` | P3 | satisfied | P3 verification-2; journey mcp/J1, mcp/J5; `tests/unit/serving/` |
| PK-MCP-071 | `mcp-context-serving@v1` | P3, P5 | satisfied | P3 verification-2; P5 verification-3; journey mcp/J11; `tests/unit/mcp/`, `tests/unit/server/` |
| PK-MCP-081 | `mcp-context-serving@v1` | P3, P5 | satisfied under an interim reading: E-04 (P3) | P3 verification-2; P5 verification-3; journey mcp/J11; `tests/unit/mcp/`, `tests/unit/server/` |
| PK-MCP-085 | `mcp-context-serving@v1` | P3 | satisfied under an interim reading: E-01 (P3), IL3-04 | P3 verification-2; journey mcp/J10; `tests/unit/mcp/` |
| PK-MCP-088 | `mcp-context-serving@v1` | P3, P5 | satisfied under an interim reading: IL3-06 (P3) | P3 verification-2; P5 verification-3; journey mcp/J10; `tests/unit/serving/`, `tests/unit/mcp/` |
| PK-MCP-089 | `mcp-context-serving@v1` | P3, P4 | satisfied under an interim reading: O-4 (P4) | P3 verification-2; P4 verification-2; journey mcp/J10; `tests/unit/serving/` |
| PK-MCP-092 | `mcp-context-serving@v1` | P3, P4 | satisfied | P3 verification-2; P4 verification-2; journey mcp/J9; `tests/unit/serving/` |
| PK-MCP-087 | `mcp-context-serving@v1` | P3 | satisfied | P3 verification-2; journey mcp/J1; `tests/unit/serving/` |
| PK-PERF-001 | `mcp-context-serving@v1` | P3 | deferred to PK1-P9 on the reference host (A8-03) | A8-03 decided (owner decision of 2026-11-14, baseline section 5): the reference host stays the one in `performance.method`, its measurement is PK1-P9 work; development host: met (`performance.md` section 1); P3 verification-2; journey mcp/J12; `tests/unit/conformance/` |
| PK-PERF-002 | `mcp-context-serving@v1` | P3 | blocked by an owner decision: OD-93 | reference host: PK1-P9 (A8-03, owner decision of 2026-11-14, baseline section 5); development host: met in the steady state, not met for two seconds after a change of the working copy (`performance.md` sections 1 and 5.7; OD-93); P3 verification-2; journey mcp/J12; `tests/unit/conformance/` |
| PK-PERF-003 | `mcp-context-serving@v1` | P5 | partially satisfied: request-rate model decided (OD-71) | OD-71 decided (owner decision of 2026-11-14, baseline section 5): each of the 50 principals sends one request per second, stated by `mcp-context-serving@v2`; the reference host stays the one in `performance.method` (A8-03). Development host, request-rate reading: cached p95 23.8 ms, uncached 30.2 ms, both met; literal closed loop: cached p95 469 ms (`performance.md` section 1; raw `http-literal-up2.json`). P5 verification-3: W-02 closed, memory bounded. Open until `mcp-context-serving@v2` is implemented and measured; P5 verification-3; journey mcp/J12 |
| PK-PERF-004 | `mcp-context-serving@v1` | P3 | deferred to PK1-P9 on the reference host (A8-03) | A8-03 decided (owner decision of 2026-11-14, baseline section 5); nothing measured on the reference host or recorded in release evidence (`performance.md`); P3 verification-2; journey mcp/J12; `tests/unit/conformance/` |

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
| PK-INH-030 | `inheritance@v1` | P5 | satisfied | P5 verification-3; journey inh/J8; `tests/unit/access/` |
| PK-INH-031 | `inheritance@v1` | P5 | satisfied | P5 verification-3; journey inh/J8; `tests/unit/access/` |
| PK-INH-059 | `inheritance@v1` | P4, P5 | satisfied | P4 verification-2; P5 verification-3; journey inh/J8; `tests/unit/inheritance/`, `tests/unit/validation/` |
| PK-INH-060 | `inheritance@v1` | P5 | satisfied | P5 verification-3; journey inh/J8; `tests/unit/access/` |
| PK-INH-061 | `inheritance@v1` | P4, P5 | satisfied | P4 verification-2; P5 verification-3; journey inh/J8; `tests/unit/inheritance/`, `tests/unit/access/` |
| PK-INH-062 | `inheritance@v1` | P4 | satisfied | P4 verification-2; journey inh/J8; `tests/unit/inheritance/` |

### `access-control@v1` (45 rows)

| ID | Specification | Delivered by | Status | Evidence |
|---|---|---|---|---|
| PK-PROD-011 | `access-control@v1` | P5 | blocked by an owner decision: OD-40, OD-78, OD-90 | W-01 (round 2, blocking) closed in P5 verification-3 by reproduction (the original attack and ten variants); no new disclosure found. The row depends on the residuals that the owner has not accepted: N-17 and N-34 (OD-40), OD-78, OD-90; P5 verification-3; journey acc/J1, acc/J6; `tests/unit/serving/`, `tests/unit/access/` |
| PK-ACC-001 | `access-control@v1` | P5 | satisfied | P5 verification-3; journey acc/J13; `tests/unit/access/`, `tests/unit/server/` |
| PK-ACC-010 | `access-control@v1` | P5 | satisfied | P5 verification-3; journey acc/J12; `tests/unit/server/` |
| PK-ACC-011 | `access-control@v1` | P5 | satisfied | P5 verification-3; journey acc/J10; `tests/unit/config/` |
| PK-ACC-012 | `access-control@v1` | P5 | satisfied | contract behaviour restored (`36b73c8b`); P5 verification-3; journey acc/J1; `tests/unit/server/` |
| PK-ACC-013 | `access-control@v1` | P5 | satisfied | P5 verification-3; journey acc/J1, acc/J2; `tests/unit/server/`, `tests/unit/adapters/` |
| PK-ACC-014 | `access-control@v1` | P5 | corrected (X-01), closure not independently verified (no verification round left) | V-01 fixed in round 2 and closed in P5 verification-3; P5 verification-3 classifies the row partially satisfied: two lists of one CA whose issuer names are canonically equal passed the start-up guard, and a revocation in the second list was ignored (X-01, minor). Corrected after that round (`5373927e`; implementation log section 12): names are compared in the canonical form of OpenSSL, and such a second list refuses the start (`access.file-unusable`); P5 verification-3; journey acc/J1, acc/J3; `tests/unit/server/` |
| PK-ACC-015 | `access-control@v1` | P5 | satisfied | P5 verification-3; journey acc/J4; `tests/unit/server/` |
| PK-ACC-016 | `access-control@v1` | P5 | satisfied | P5 verification-3; journey acc/J2, acc/J12, acc/J16; `tests/unit/access/`, `tests/unit/adapters/` |
| PK-ACC-017 | `access-control@v1` | P5 | satisfied | P5 verification-3; `tests/unit/serving/` |
| PK-ACC-018 | `access-control@v1` | P5 | satisfied | P5 verification-3; journey acc/J7; `tests/unit/access/` |
| PK-ACC-034 | `access-control@v1` | P5 | satisfied under an interim reading: N-01 (P3), E-01 (P5) | P5 verification-3; journey acc/J1, acc/J10, acc/J11; `tests/unit/config/` |
| PK-ACC-035 | `access-control@v1` | P5 | satisfied | contract behaviour restored (`36b73c8b`); P5 verification-3; journey acc/J4, acc/J5; `tests/unit/server/` |
| PK-ACC-036 | `access-control@v1` | P5 | corrected (X-02), closure not independently verified (no verification round left) | interim reading E-03 (P5) for the issuer's trust store stays (OD-37). P5 verification-3 classifies the row partially satisfied: a valid token with more than 1024 groups was rejected as `invalid-token`, a bound the contract does not state (X-02, minor). Corrected after that round (`32eff168`; implementation log section 12): the bound is kept, documented, and logged with the cause `too-many-groups`; the bound was accepted as beta behaviour (OD-101, owner decision of 2026-11-15, baseline section 5); P5 verification-3; journey acc/J1, acc/J2; `tests/unit/server/`, `tests/unit/adapters/` |
| PK-ACC-037 | `access-control@v1` | P5 | satisfied | contract behaviour restored (`36b73c8b`); P5 verification-3; journey acc/J5, acc/J14; `tests/unit/cli/`, `tests/unit/server/` |
| PK-ACC-038 | `access-control@v1` | P5 | corrected (X-01, X-03), closure not independently verified (no verification round left) | W-03 (delta lists) closed in P5 verification-3 by refusal (OD-77 open); P5 verification-3 classifies the row partially satisfied for X-01 (a revoked certificate passed) and X-03 (an intermediate CA alone in a bundle anchored nothing, without a warning). Corrected after that round (`5373927e`, `d8bca17c`; implementation log section 12): canonical name comparison; a bundle without a self-signed certificate refuses the start (`access.file-unusable`), accepted as beta behaviour (OD-102, owner decision of 2026-11-15, baseline section 5); P5 verification-3; journey acc/J1, acc/J3; `tests/unit/server/` |
| PK-ACC-039 | `access-control@v1` | P5 | specification inconsistency: V-08 (OD-55) | a proxy rejection falls through the chain; the contract behaviour is restored (`36b73c8b`); unchanged in P5 verification-3; P5 verification-3; journey acc/J4; `tests/unit/server/` |
| PK-ACC-020 | `access-control@v1` | P5 | satisfied | P5 verification-3; journey acc/J5, acc/J7, acc/J8; `tests/unit/access/` |
| PK-ACC-021 | `access-control@v1` | P5 | satisfied | P5 verification-3; journey acc/J1, acc/J5, acc/J6; `tests/unit/access/` |
| PK-ACC-022 | `access-control@v1` | P5 | satisfied | P5 verification-3; journey acc/J9; `tests/unit/access/`, `tests/unit/cli/` |
| PK-ACC-023 | `access-control@v1` | P5 | blocked by an owner decision: OD-40, OD-78, OD-90 | W-01 (round 2, blocking) closed in P5 verification-3 by reproduction (the original attack and ten variants); no new disclosure found. The row depends on the residuals that the owner has not accepted: N-17 and N-34 (OD-40), OD-78, OD-90; P5 verification-3; journey acc/J1, acc/J6; `tests/unit/serving/`, `tests/unit/server/` |
| PK-ACC-024 | `access-control@v1` | P5 | satisfied under an interim reading: N-17 (P5) | P5 verification-3; journey acc/J1, acc/J6; `tests/unit/serving/` |
| PK-ACC-025 | `access-control@v1` | P5 | satisfied | P5 verification-3; journey acc/J7; `tests/unit/validation/` |
| PK-ACC-026 | `access-control@v1` | P5 | satisfied under an interim reading: N-38 (OD-62) | V-05 fixed in round 2; P5 plan amendments, "Open for the owner"; P5 verification-3; journey acc/J9, acc/J16; `tests/unit/access/` |
| PK-ACC-027 | `access-control@v1` | P5 | satisfied | P5 verification-3; journey acc/J9, ont/J7; `tests/unit/access/`, `tests/unit/cli/` |
| PK-ACC-040 | `access-control@v1` | P5 | satisfied | P5 verification-3; journey acc/J7, acc/J15; `tests/unit/access/` |
| PK-ACC-041 | `access-control@v1` | P5 | satisfied | P5 verification-3; journey acc/J7, acc/J8; `tests/unit/access/`, `tests/unit/validation/` |
| PK-ACC-054 | `access-control@v1` | P5 | satisfied | P5 verification-3; journey acc/J7; `tests/unit/validation/`, `tests/unit/access/` |
| PK-ACC-043 | `access-control@v1` | P5 | satisfied | P5 verification-3; journey acc/J8; `tests/unit/access/`, `tests/unit/server/` |
| PK-ACC-044 | `access-control@v1` | P5 | satisfied | P5 verification-3; journey acc/J8; `tests/unit/access/` |
| PK-ACC-045 | `access-control@v1` | P5 | satisfied | P5 verification-3; journey acc/J1, acc/J15; `tests/unit/access/`, `tests/unit/server/` |
| PK-ACC-046 | `access-control@v1` | P5 | satisfied under an interim reading: local access set, N-21 (P3) | P5 verification-3; journey acc/J13; `tests/unit/access/` |
| PK-ACC-049 | `access-control@v1` | P5 | satisfied | P5 verification-3; journey acc/J6; `tests/unit/serving/`, `tests/unit/server/` |
| PK-ACC-053 | `access-control@v1` | P5 | satisfied under an interim reading: N-38 (OD-62) | V-05 fixed in round 2; P5 plan amendments, "Open for the owner"; P5 verification-3; journey acc/J9, acc/J16; `tests/unit/access/` |
| PK-ACC-042 | `access-control@v1` | P5 | satisfied | P5 verification-3; journey acc/J9; `tests/unit/access/`, `tests/unit/cli/` |
| PK-ACC-047 | `access-control@v1` | P5 | satisfied | P5 verification-3; journey acc/J9; `tests/unit/access/`, `tests/unit/cli/` |
| PK-ACC-048 | `access-control@v1` | P5 | satisfied | P5 verification-3; journey acc/J14; `tests/unit/cli/` |
| PK-ACC-030 | `access-control@v1` | P5 | satisfied | P5 verification-3; journey acc/J10; `tests/unit/server/` |
| PK-ACC-031 | `access-control@v1` | P5 | satisfied | P5 verification-3; journey acc/J1, acc/J10; `tests/unit/server/` |
| PK-ACC-032 | `access-control@v1` | P5 | satisfied | P5 verification-3; journey acc/J10; `tests/unit/server/` |
| PK-ACC-033 | `access-control@v1` | P5 | satisfied | P5 verification-3; journey acc/J10, acc/J11; `tests/unit/server/` |
| PK-ACC-050 | `access-control@v1` | P5 | satisfied | P5 verification-3: satisfied; the minor finding X-03 (an intermediate CA alone in a bundle started without a warning) names this row; corrected after that round (`d8bca17c`, the start is refused with `access.file-unusable`; not verified), accepted as beta behaviour (OD-102, owner decision of 2026-11-15, baseline section 5); P5 verification-3; journey acc/J10; `tests/unit/server/` |
| PK-ACC-051 | `access-control@v1` | P5 | satisfied | P5 verification-3; journey acc/J11; `tests/unit/server/` |
| PK-ACC-052 | `access-control@v1` | P5 | satisfied | P5 verification-3; journey acc/J1, acc/J10, mcp/J10; `tests/unit/server/`, `tests/unit/serving/` |
| PK-ACC-055 | `access-control@v1` | P5 | satisfied | P5 verification-3; journey acc/J2, acc/J10; `tests/unit/server/` |

### `security@v1` (27 rows)

| ID | Specification | Delivered by | Status | Evidence |
|---|---|---|---|---|
| PK-SEC-001 | `security@v1` | P2, P3, P4, P5 | satisfied | P2 verification-2, verification-closure; P3 verification-2; P4 verification-2; P5 verification-3; journey security/J1, security/J2, security/J4; `tests/unit/conformance/`, `tests/unit/access/` |
| PK-SEC-002 | `security@v1` | P2, P3, P4 | satisfied | P2 verification-2, verification-closure; P3 verification-2; P4 verification-2; journey security/J4; `tests/unit/serving/`, `tests/unit/mcp/` |
| PK-SEC-003 | `security@v1` | P2, P3, P4 | satisfied | P2 verification-2, verification-closure; P3 verification-2; P4 verification-2; journey security/J4; `tests/unit/conformance/` |
| PK-SEC-004 | `security@v1` | P2, P3, P5 | satisfied | P2 R-02 re-verified in P8 verification-1; the minor finding V1-06 (an internal error under a racing swap) was corrected twice (implementation log sections 9 and 10) and verified in P8 verification-2: no internal error in 2,250 racing runs over five commands on three interpreters, nor in 900 `fetch` runs; OD-100 corrected after that round (`8a6ef554`) and closed in P8 verification-3: no exit 5 in 3,000 racing runs on three interpreters; satisfied for the PK1-P8 part in P8 verification-3; P2 verification-2, verification-closure; P3 verification-2; P5 verification-3; journey security/J3, mcp/J11; `tests/unit/text/`, `tests/unit/mcp/` |
| PK-SEC-017 | `security@v1` | P2, P3, P5 | satisfied | P2 verification-2, verification-closure; P3 verification-2; P5 verification-3; journey security/J3, sec/J9, acc/J11; `tests/unit/config/`, `tests/unit/mcp/` |
| PK-SEC-019 | `security@v1` | P2, P3, P5 | satisfied under an interim reading: N-01 (P3), E-01 (P5) | P2 verification-2, verification-closure; P3 verification-2; P5 verification-3; journey security/J3, acc/J11, mcp/J11; `tests/unit/config/`, `tests/unit/mcp/` |
| PK-SEC-020 | `security@v1` | P2, P3, P5 | satisfied | P2 verification-2, verification-closure; P3 verification-2; P5 verification-3; journey security/J3, security/J9, sec/J9; `tests/unit/config/`, `tests/unit/mcp/` |
| PK-SEC-021 | `security@v1` | P2, P3, P4, P5 | satisfied under an interim reading: hostile values (P2) | P2 verification-2, verification-closure; P3 verification-2; P4 verification-2; P5 verification-3; journey security/J3, mcp/J11; `tests/unit/text/`, `tests/unit/mcp/` |
| PK-SEC-022 | `security@v1` | P2, P3, P5 | satisfied | V-06 fixed in round 2; P2 verification-2, verification-closure; P3 verification-2; P5 verification-3; journey security/J3, sec/J6, sec/J9; `tests/unit/kernel/`, `tests/unit/mcp/` |
| PK-SEC-005 | `security@v1` | P2, P3, P4, P5 | satisfied | P2 verification-2, verification-closure; P3 verification-2; P4 verification-2; P5 verification-3; journey security/J4, security/J8, acc/J12; `tests/unit/conformance/`, `tests/unit/adapters/` |
| PK-SEC-018 | `security@v1` | P4 | satisfied | P4 verification-2; journey security/J8; `tests/unit/operations/`, `tests/unit/inheritance/` |
| PK-SEC-010 | `security@v1` | — | deferred to P10 (signing, A8-02) | A8-02 decided (owner decision of 2026-11-14, baseline section 5): releases are signed as `security@v1` requires (Sigstore keyless, release workflow identity), no exception for an unsigned beta; signing is PK1-P10 work on the host. Nothing is signed yet; build record `signatures.present: false`; deferred with recorded authority in P5 verification-3; journey security/J8 |
| PK-SEC-011 | `security@v1` | P3, P5 | satisfied | gates `lock-check`, `immutable-inputs`, `dependency-record`, `license-review`, and `locked-digests` (V1-09, attacked in P8 verification-2); V2-03 (a digest of another version passed) corrected after round 2 (`7ce31611`) and closed in P8 verification-3 against the real index; P8 verification-3: satisfied with the minor finding V3-07 (a duplicated pin kept a false digest out of the check), corrected after that round (`b8df433c`, not verified); P3 verification-2; P5 verification-3; `tests/unit/kernel/`, `tests/unit/generator/` |
| PK-SEC-012 | `security@v1` | P3, P5 | satisfied | gate `security-policy`; `SECURITY.md`; P8 verification-1; P3 verification-2; P5 verification-3; `tests/unit/conformance/`, `tests/unit/server/` |
| PK-SEC-030 | `security@v1` | — | deferred to P10 (signing, A8-02) | A8-02 decided (owner decision of 2026-11-14, baseline section 5): releases are signed as `security@v1` requires (Sigstore keyless, release workflow identity), no exception for an unsigned beta; signing is PK1-P10 work on the host. Nothing is signed yet; build record `signatures.present: false`; deferred with recorded authority in P5 verification-3; journey security/J8 |
| PK-SEC-031 | `security@v1` | P3, P5 | satisfied | gate `lock-check` fails on a changed specifier; P8 verification-1. The finding V1-09 is filed on PK-SEC-011 only; its correction added the gate `locked-digests` and left `lock-check` and the dependency record unchanged, so the verifier's status stands; P3 verification-2; P5 verification-3; `tests/unit/kernel/`, `tests/unit/generator/` |
| PK-SEC-013 | `security@v1` | P5 | satisfied | P5 verification-3; journey security/J6, sec/J6; `tests/unit/server/` |
| PK-SEC-014 | `security@v1` | P5 | satisfied | P5 verification-3; journey security/J6, sec/J6; `tests/unit/access/`, `tests/unit/server/` |
| PK-SEC-023 | `security@v1` | P5 | satisfied | P5 verification-3; journey security/J6, sec/J6; `tests/unit/server/`, `tests/unit/config/` |
| PK-SEC-024 | `security@v1` | P5 | satisfied | P5 verification-3; journey security/J6, sec/J6; `tests/unit/server/` |
| PK-SEC-025 | `security@v1` | P5 | satisfied under an interim reading: D5-05 (OD-54) | idle timeout until the first byte, header timeout from it (plan review finding 19); P5 verification-3; journey security/J9, sec/J9; `tests/unit/server/` |
| PK-SEC-026 | `security@v1` | P5 | satisfied | P5 verification-3; journey security/J6, security/J9, sec/J6; `tests/unit/server/` |
| PK-SEC-015 | `security@v1` | P2, P3, P4, P5 | satisfied | P2 verification-2, verification-closure; P3 verification-2; P4 verification-2; P5 verification-3; journey security/J5, sec/J5; `tests/unit/cli/`, `tests/unit/conformance/` |
| PK-SEC-016 | `security@v1` | P5 | satisfied | P5 verification-3; journey security/J7, sec/J7, acc/J10; `tests/unit/server/` |
| PK-SEC-027 | `security@v1` | P5 | satisfied | P5 verification-3; journey security/J6, sec/J6; `tests/unit/server/` |
| PK-SEC-028 | `security@v1` | P2, P4 | satisfied | P2 verification-2, verification-closure; P4 verification-2; journey security/J5; `tests/unit/config/` |
| PK-SEC-029 | `security@v1` | P5 | satisfied | P5 verification-3; journey security/J7, sec/J7; `tests/unit/server/` |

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
| PK-ARCH-010 | `docs/v1` architecture | P2, P3, P5 | satisfied | `tests/unit/test_architecture.py`; P2 verification-1, risks item 6; P3 verification-1, architecture checks; P5 verification-3 |
| PK-ARCH-011 | `docs/v1` architecture | P2, P3, P4, P5 | satisfied | `tests/unit/test_architecture.py`; P2 verification-1, risks item 6; P5 verification-3 |
| PK-ARCH-012 | `docs/v1` architecture | P1 | satisfied | packaged schemas equal the frozen ones; P2 verification-1, risks item 6 |
| PK-ARCH-013 | `docs/v1` architecture | P1 | satisfied | `tools/generate.py --check`; P2 verification-1, risks item 6; the gate `spec-freeze` compares each frozen version with the tree of its tag (V1-08, attacked in P8 verification-2); a tag moved in the local repository is not detected (OD-98) |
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
| PK-TEST-006 | `docs/v1` verification | P5 | corrected (X-01, X-03), closure not independently verified (no verification round left) | negative matrix in the P5 dev note; the cases of V-01 to V-03 and of round 2 were added with the corrections and their findings closed in P5 verification-3; the permanent negative tests for X-01 and X-03 were added after that round (`5373927e`, `d8bca17c`; implementation log section 12), not verified |
| PK-TEST-007 | `docs/v1` verification | P2, P3 | satisfied | P2 verification-2 (hostile values, links); P3 verification-1 (hostile arguments) |
| PK-TEST-008 | `docs/v1` verification | P2 | satisfied | classified in P8 verification-1: temporary repositories and `clean_env` in both suites |

### `docs/v1` release (3 rows)

| ID | Specification | Delivered by | Status | Evidence |
|---|---|---|---|---|
| PK-REL-001 | `docs/v1` release | P8 | partially satisfied: clean-tree build, checksums, and SBOM shown; tag and signatures PK1-P10 work (A8-02, decided 2026-11-14) | P8 verification-1, release build |
| PK-REL-002 | `docs/v1` release | P8 | partially satisfied: mechanism shown on Linux arm64 for a development candidate | `artifact-verification.md`; P8 verification-1, artifact verification; the release candidates are PK1-P9 |
| PK-REL-003 | `docs/v1` release | — | deferred to P10 (owner) | applies once a tag is published |
