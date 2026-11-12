# Corpus `unknown-fields`

Golden corpus of `v0-migration@v1` (`interfaces.yaml`
`verification.golden_corpora`). Synthetic data. `expected/` and
`expected-diagnostics.json` were written by hand from `field_mapping`
before the converter existed; they are never regenerated from converter
output. Common rules and the reading IDs: `../README.md`.

Content class: a decision record with unknown fields that fit
annotations, and one whose value exceeds 4096 characters. Format of
v0.28 (`apiVersion` v2), no provenance marker.

## Input

| File below `input/context/` | Case |
|---|---|
| `decisions/DEC-20260801_0900-BrightElk-conventional-commits.md` | unknown members `/owner_team` (root), `/metadata/reviewed_by`, and `/spec/related` (list of two strings); convertible |
| `decisions/DEC-20260802_1000-DeepFjord-archive-research.md` | unknown member `/spec/research_notes`: a string of 5120 characters (RFC 8785 text 5202 characters) |
| `skills/processkit/commit-messages/` | convertible skill |
| `artifacts/ART-20260803_0900-KindDove-hotfix-process.md` | convertible process definition |
| `logs/2026/08/`, `workitems/2026/08/`, `notes/2026/08/` | one untouched v0 item each |

## Journeys

Journey 5, journey 8.

## Expected

No `expected/`: the manual action stops the whole run (PK-MIG-021),
although journey 5 step 2 converts a reduced copy of the corpus. That
output is derived from `field_mapping` by the acceptance track; the
first record then carries the annotations
`v0.processkit.projectious.work/owner_team`,
`.../metadata/reviewed_by`, and `.../spec/related`.

Diagnostics: one `migration.field-not-preservable` for the second
record, pointer `/spec/research_notes`.

## Outputs that depend on a reading

| Output | Reading |
|---|---|
| the pointer is the pointer of the v0 field | N-32 |
| the second record gets no second diagnostic (it is not validated) | N-01 |
| no committed-target diagnostic with `--yes` | N-07 |
