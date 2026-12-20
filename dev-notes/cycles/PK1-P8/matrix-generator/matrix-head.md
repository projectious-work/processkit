Cycle: roadmap phase PK1-P8, branch `feat/pk1-p8-beta`.

**This matrix describes the product code of the commit
`@DESCRIBED@`**, the merge of the corrections after the independent
verification round 3 (the last round). Round 3 has two reports, both
at `@VERIFIED3@`, whose code is that of the merge of the corrections
after round 2: the PK1-P5 part
([`../PK1-P5/verification-3.md`](../PK1-P5/verification-3.md)) and the
PK1-P8 part ([`verification-3.md`](verification-3.md)). Round 1
([`verification-1.md`](verification-1.md)) judged `@VERIFIED@`; round
2 ([`verification-2.md`](verification-2.md)) judged `@VERIFIED2@`.
Between `@VERIFIED3@` and `@DESCRIBED@`, `spec/`, `.standards/`,
`tests/acceptance`, `tests/golden`, `pyproject.toml`, `uv.lock`,
`ontology/`, and `src/processkit/_data` are unchanged; product files
of the shared server (X-01 to X-03), of the file-system and write
paths and the CLI (V3-01 to V3-06), `tools/release/gates.py` (V3-07),
`tools/gen/`, unit tests, the guide and reference pages of the shared
server, troubleshooting, and records changed (`implementation-log.md`
sections 12 and 13). The commits after `@DESCRIBED@` change records
only. No verifier has seen any commit after `@VERIFIED3@`, and no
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
