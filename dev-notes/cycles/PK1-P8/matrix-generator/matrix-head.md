Cycle: roadmap phase PK1-P8, branch `feat/pk1-p8-beta`.

**This matrix describes the product code of the commit
`@DESCRIBED@`**, the merge of the corrections after the independent
verification round 2 of PK1-P8 ([`verification-2.md`](verification-2.md),
the last round). Round 1 ([`verification-1.md`](verification-1.md))
judged `@VERIFIED@`; round 2 judged `@VERIFIED2@`. Between `@VERIFIED2@`
and `@DESCRIBED@`, `spec/`, `.standards/`, `tests/acceptance`,
`tests/golden`, `pyproject.toml`, `uv.lock`, `ontology/`,
`src/processkit/_data`, and `docs/` are unchanged; product files of
the file-system port and its callers, `tools/release/gates.py`, unit
tests, and records changed (`implementation-log.md` section 11). The
commits after `@DESCRIBED@` change records and documentation only. No
verifier has seen any commit after `@VERIFIED2@`.

**The statuses are taken from the verification records.** A status is
the last statement of the verifier of the delivering phase, or, for
the rows that PK1-P8 verification rounds 1 and 2 name, the status of
the later report; the six row corrections of round 2 are applied. The
integration owner classified no row by his own judgment and
re-verified nothing for this matrix. One exception is stated openly:
PK-STORE-013 and PK-CLI-029, which round 2 classified "partially
satisfied" (V2-01, V2-02), are "corrected, closure not independently
verified", because their code changed after the last round. That
status claims nothing about the correction; no verification round is
left in PK1-P8 to judge it.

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
