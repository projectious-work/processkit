# PK1-P4 — plan amendments after review (plan revision 2)

Integration owner: the primary session. Designated plan reviewer: Claude
Opus 5.5 (`claude-opus-5-5`, Anthropic), a separate agent without the
author's reasoning. Review: `plan-review.md`, verdict "approve with
amendments", 1 round.

This file amends `plan.md`, `baseline.md`, and `traceability.md`; where
it disagrees with them, this file governs. Every finding F-01 to F-19 of
`plan-review.md` is accepted with the amendment stated there, including
the new items N-33 (sources read from lock files are classified and never
echoed), N-34 (cache metadata fits the parser limits), and N-35 (an
outdated lock resolves the direct entries of the lock in use).

## Interim readings pending owner decision

| Item | Interim reading | Proposed specification change |
|---|---|---|
| E-01 | PK-INH-057 governs: an item may be in `added` and in `newlyConflicting`. | `inheritance@v2`: correct journey 5 step 3. |
| E-02 | PK-STORE-056 holds: fixtures commit the lock before a later `lock` run that changes it. | `inheritance@v2`: correct the preconditions of journeys 3, 4, and 11 and `cli` journey 4. |
| E-03 | Candidates are compared in the providing upstream's own frame, before re-framing (F-09); the merged item reports the first declared upstream in code-point order, or the winner. | `inheritance@v2`: state the comparison. |

## Deferral hand-off

PK-INH-030, -031, -060 and the P5 halves of PK-INH-059, -061,
PK-SEC-001, -005, -015 go to PK1-P5; the P7 halves of PK-CLI-004 and -052
go to PK1-P7. The roadmap lists `inheritance@v1` only for PK1-P4, so the
owner confirms this hand-off.
