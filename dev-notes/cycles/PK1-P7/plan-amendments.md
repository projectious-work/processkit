# PK1-P7 — plan amendments after review (plan revision 2)

Integration owner: the primary session. Designated plan reviewer: Claude
Opus 5.5 (`claude-opus-5-5`, Anthropic), a separate agent without the
author's reasoning. Review: `plan-review.md`, verdict "approve with
amendments", 1 round.

This file amends `plan.md`, `baseline.md`, and `traceability.md`; where
it disagrees with them, this file governs. Findings 1 to 16 of
`plan-review.md` are accepted with the amendment stated there. The points
that change behavior most:

| Finding | Amendment |
|---|---|
| 2 | Golden corpora: the full `expected/` trees and `expected-diagnostics.json` are re-derived by an agent outside the implementation track that sees only the specification and `input/`; zero difference is an exit condition of checkpoint C1. The integration owner commits `tests/golden/v0-migration/GOLDEN.sha256` at C1 and a gate test enforces it. The corpus commit precedes every `core/migration/` file except `model.py`. The C1 checklist of the review applies. |
| 4 | Immediately before each delete: `lstat`, digest comparison with the bound digest, and the committed check for that path; a difference stops the run with `cli.plan-stale` or `storage.target-not-committed` and reports the changes so far. Deletes are accepted only for regular, tracked paths below the cleanup prefix. |
| 5 (E-06) | A target that collides with a deleted source by case folding or normalization is `migration.target-conflict` on every platform. |
| 6 | The v0 reader decides candidacy from the first bytes and applies size, UTF-8, and BOM rules only to candidates. |
| 7 | The reader checks every path component, opens without following links, and treats a mismatch with the index as unreadable. |
| 8 (N-28) | For a skill, `metadata.processkit.id` stands in for `metadata.id`. |
| 9 | The `fields` reading of E-04 is completed as the review states. |

## Blocked on owner decisions (finding 3)

No wave-1 work package starts before the owner decides:

| Item | Interim reading | Alternative |
|---|---|---|
| E-01 | A `SKILL.md` beside a `skill.json` is a v1 Skill, not a v0 source. | — |
| E-02 | `v0_directory` is part of the match; files inside a skill directory are never parsed; other candidates follow PK-MIG-011. | `v0-migration@v2` |
| E-03 | Golden corpora as in finding 2. | the owner names another author |
| E-04 | `fields` entries as in finding 9. | `v0-migration@v2` |
| E-05 | Literal PK-MIG-011: front matter with YAML anchors is `migration.unreadable-source`. Measured on the retired v0.28.4 install: 64 of 103 files in `context/artifacts/` block the migration. | `v0-migration@v2`: bounded alias expansion, or a warning outside process definitions |
| E-06 | See finding 5. | — |

Also for the owner: migration is all-or-nothing and needs a supplement
in every real v0 decision record, skill, and process definition (required
v1 fields without a v0 source: `triggers`, `sideEffects`, and for
processes `status`, `owner`, `workItemType`, `stateMachine`); moved skill
scripts lose the executable bit; deferrals of PK-COMPAT-002, -005, and
the release-notes half of -004 to PK1-P8; the starting branch (the
roadmap names PK1-P6 as dependency; the plan needs only the PK1-P4
code).

## Provisional defaults of the integration owner (2026-11-12)

The owner asked for every roadmap item up to the beta to be implemented
and has not yet answered the decisions above. So that work continues on
a local, unpushed branch, implementation proceeds on the interim readings
E-01 to E-06 (each the reading the contract hierarchy supports best) and
on the golden-corpus control of finding 2, with the re-derivation done by
an agent outside the implementation track. PK1-P7 starts from the PK1-P4
code, in parallel with PK1-P5. None of this is an owner approval; every
item stays open for the owner.

## Checkpoint C1 — golden corpora frozen (2026-11-12)

The implementation track authored the six corpora by hand before any
reader or converter code existed (commit `3cd34838`). A separate agent
(Claude Opus 5.5, `claude-opus-5-5`, Anthropic) that saw only the
specifications, the interim readings, and the `input/` trees re-derived
every `expected/` tree and every `expected-diagnostics.json`.

Result of the comparison by the integration owner: zero differences.
The three `expected/` trees (15, 14, and 17 files) are byte-identical,
all six diagnostics files are byte-identical, and both sides have no
`expected/` for the three blocked corpora.

The re-derivation named eleven points where the specification leaves a
choice (body after a rationale, body without a rationale, annotation of
`null` and `[]` values, front-matter framing, and the pointers of five
diagnostics). Both derivations chose the same result for each; they are
recorded in each corpus README and go to the owner as proposals for
`v0-migration@v2`.

`tests/golden/v0-migration/GOLDEN.sha256` freezes the 131 files. From
here on only a commit of the integration owner changes a golden file,
and it cites the `field_mapping` row or requirement.

## Readings and decisions added during integration and verification

Verification ran its two rounds (`verification-1.md`,
`verification-2.md`; verifier: Claude Opus 5.5, `claude-opus-5-5`,
Anthropic). Round 2: the phase conforms; 32 of 35 rows satisfied, 2
deferred to PK1-P8, 1 specification inconsistency (PK-MIG-016); no
blocking or major finding. Suites: 996 unit tests; 1587 acceptance tests
(all phases except the access directory, which belongs to PK1-P5), no
skips. The six corpora reproduce their golden trees through the CLI.

| Item | Interim reading or state | Proposed specification change |
|---|---|---|
| PK-MIG-016 | A number that the RFC 8785 annotation form cannot hold unchanged is not preservable: the item is blocked with `migration.field-not-preservable`. An integer beyond ±2^53 is kept only when its canonical text reads back as the same integer (2^60 is blocked). | `v0-migration@v2`: define number preservation. |
| Source changed mid-run | A source that changes between the first write and its delete stops the run with `cli.plan-stale` or `storage.target-not-committed` (outcome `refused`) and reports the files already changed. | `cli@v2`: `refused` with non-empty `changes`. |
| Unmerged index entry | Reported as `storage.target-not-committed`; the catalog has no code for a merge conflict. | `repository-storage@v2`: a code. |
| One dry run | Lists what validation lists; rules that need a well-formed item appear after the shape errors are fixed (PK-MIG-018, N-01). | `v0-migration@v2`: state it, or require all. |
| Eleven derivation choices | Body layout, annotation of `null` and `[]`, framing, and five diagnostic pointers, as in the corpus READMEs; both independent derivations agreed. | `v0-migration@v2`: state them. |
| Migration burdens | See the dev note: every real v0 item needs a supplement; anchors block; all or nothing. | Owner decides whether `v0-migration@v2` relaxes any of them. |

Owned follow-up (low severity, PK1-P8 hardening, implementation track):
R-02 — in a client dry run the committed-state finding for a conflicted
history file should be a warning, and two messages name the wrong
subject; R-03 — a flat skill's `SKILL.md` changed after the last write
is not detected (nothing is lost; `skill.json` reflects the older file).
