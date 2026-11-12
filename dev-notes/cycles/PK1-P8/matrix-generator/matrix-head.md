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
