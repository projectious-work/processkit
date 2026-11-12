Cycle: roadmap phase PK1-P8, branch `feat/pk1-p8-beta`.

**This matrix describes the commit `@VERIFIED@`**, the commit that the
independent verification round 1 of PK1-P8 judged
([`verification-1.md`](verification-1.md)). Between `@VERIFIED@` and
the commit that holds this file, `src/`, `tests/`, `spec/`,
`pyproject.toml`, `uv.lock`, and `tools/release/` are unchanged; the
later commits correct records and documentation only. The corrections
of the implementation track for the findings V1-01 and V1-06 to V1-09
are on another branch and are not described here.

**The statuses are taken from the verification records.** A status is
the last statement of the verifier of the delivering phase, or, for
the 136 rows that PK1-P8 verification round 1 names, the status of that
report. The integration owner classified no row by his own judgment
and re-verified nothing for this matrix.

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
