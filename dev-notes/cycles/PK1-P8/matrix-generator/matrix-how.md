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
