Cycle: roadmap phase PK1-P8, branch `feat/pk1-p8-beta`.

**This matrix describes the product code of the commit `@DESCRIBED@`**.
It holds the implementation track's corrections for the findings V1-01
and V1-06 to V1-09 of the independent verification round 1 of PK1-P8
([`verification-1.md`](verification-1.md)), merged with `0c77171a`, and
the second correction for V1-06 (link resolution identical on CPython
3.12 to 3.14), merged with `@DESCRIBED@`. That round judged the commit
`@VERIFIED@`. Between `@VERIFIED@` and `@DESCRIBED@`, `spec/`,
`.standards/`, `tests/acceptance`, `tests/golden`, `pyproject.toml`,
`uv.lock`, `ontology/`, and `src/processkit/_data` are unchanged; five
product files, `tools/release/`, unit tests, and records changed
(`implementation-log.md` sections 9 and 10). The commits after
`@DESCRIBED@` change records and documentation only. No verifier has
seen any commit after `@VERIFIED@`.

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
