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
    findings of PK1-P5 verification (closed by OD-76); two are the
    rows of the findings V2-01 and V2-02 of PK1-P8 verification round
    2, the last round of the cycle (closed by the owner's acceptance or
    a later verification).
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
