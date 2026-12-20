# Corpus `manual-actions`

Golden corpus of `v0-migration@v1` (`interfaces.yaml`
`verification.golden_corpora`). Synthetic data. `expected/` and
`expected-diagnostics.json` were written by hand from `field_mapping`
before the converter existed; they are never regenerated from converter
output. Common rules and the reading IDs: `../README.md`.

Content class: missing supplement values, an invalid supplement,
unreadable front matter, a target conflict, an unsupported
`apiVersion`. Format of v0.24 (`apiVersion` v1, nested skills).

## Input

| File below `input/context/` | Case (journey 6) |
|---|---|
| `processes/PROC-code-review.md` | kind `Process` without supplement; everything else converts (labels give applicability) |
| `decisions/DEC-20260901_0900-AmberWolf-review-every-change.md` | supplement with the unknown member `triggers` at the top level of `spec.v1` |
| `decisions/DEC-20260902_1000-RustyGate-broken.md` | unreadable front matter: a double-quoted string without end |
| `decisions/DEC-20260903_1100-QuietFox-use-trunk.md`, `decisions/DEC-20260903_1100-QuietFox-use_trunk.md` | two ids that give the name `dec-20260903-1100-quietfox-use-trunk` |
| `skills/process/code-review/SKILL.md` | `metadata.processkit.apiVersion` `processkit.projectious.work/v3` |
| `artifacts/ART-20260904_1200-ModelSpec-small-model.md` | an Artifact that is no process definition, with a YAML anchor and alias (plan review, finding 1) |
| `decisions/DEC-20260905_1300-CalmOtter-keep-changelog.md`, `skills/process/event-log/` | convertible; they still appear in the plan |
| `logs/`, `workitems/`, `notes/` | one untouched v0 item each |

## Journeys

Journey 6, journey 8.

## Expected

No `expected/`: manual actions are open; nothing is written.

Diagnostics (10, all `error`): four
`migration.converted-item-invalid` for the process definition
(`/spec/owner`, `/spec/stateMachine`, `/spec/status`,
`/spec/workItemType`; pointers into the converted item), one
`migration.invalid-supplement` (pointer `/spec/v1`), two
`migration.unreadable-source` (the broken record and the anchored
Artifact), two `migration.target-conflict`, one
`migration.unsupported-source`.

This is one `migration.unreadable-source` more than `plan.md`
section 7 lists: finding 1 of the plan review adds the anchored
Artifact to this corpus.

## Outputs that depend on a reading

| Output | Reading |
|---|---|
| `migration.unreadable-source` for the anchored Artifact, although it is no process definition | E-05, E-02 (c) |
| exactly four diagnostics for the process definition: one per missing required field, no diagnostic of a kind rule | PK-MIG-018; code behavior of the PK1-P2 validator (A7-12) |
| the record with the invalid supplement has only `migration.invalid-supplement` (it also lacks `triggers`) | N-01 |
| the two conflicting records have only `migration.target-conflict` | N-01 |
| the source file names differ from the target name by `_`, so E-06 does not add a second reason | E-06 |
| pointer `/spec/v1` of the invalid supplement; pointer `/metadata/processkit/apiVersion` of the unsupported source; no pointer for conflicts and unreadable sources | N-32 |
| order of the four diagnostics of one file by pointer | N-26 |
| no committed-target diagnostic with `--yes` | N-07 |
