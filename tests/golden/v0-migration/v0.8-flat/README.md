# Corpus `v0.8-flat`

Golden corpus of `v0-migration@v1` (`interfaces.yaml`
`verification.golden_corpora`). Synthetic data. `expected/` and
`expected-diagnostics.json` were written by hand from `field_mapping`
before the converter existed; they are never regenerated from converter
output. Common rules and the reading IDs: `../README.md`.

Content class: v0.8.0 format: `apiVersion` v1, flat skills
(`context/skills/<name>/SKILL.md`), kind `Process` in
`context/processes/<name>.md`. No provenance marker.

## Input

| File below `input/context/` | Case |
|---|---|
| `decisions/DEC-20260410_0900-BoldHeron-use-postgres.md` | superseded record; rationale (block scalar); one alternative; string `consequences`; labels; `supersedes: null`; `superseded_by`; `related_workitems`; body with two leading empty lines |
| `decisions/DEC-20260512_1400-CalmOtter-use-sqlite.md` | supersedes the first by v0 id; list `consequences`; `alternatives: []`; no rationale; body; supplement with `triggers` and `applicability` |
| `skills/decision-record/` | flat skill with `uses`, `references/adr-template.md` |
| `skills/event-log/` | flat skill without `uses`; root member `license`; supplement sets `dependencies: []` |
| `processes/bug-fix.md` | kind `Process`; `triggers`, `roles`, `steps`, folded `definition_of_done`, `parallel`, `retryable`; supplement with a two-state machine |
| `processes/INDEX.md` | no front matter; stays |
| `ontology/roles/developer.json` | v1 Role that the supplement references (N-33) |
| `logs/`, `workitems/`, `notes/` | one untouched v0 item each |

## Journeys

Journey 2 (convert, second run) and journey 8.

## Expected

Sources deleted: both decision records, `processes/bug-fix.md`.
Targets: two decision records, `processes/bug-fix.json`, and
`skill.json` in both skill directories. `SKILL.md` and
`references/adr-template.md` have the same path and bytes before and
after, so the plan does not list them (PK-MIG-013).

Diagnostics: one `migration.leftover-in-content-location` for
`context/processes/INDEX.md`.

## Outputs that depend on a reading

| Output | Reading |
|---|---|
| no diagnostic for `ontology/roles/developer.json` | N-02, N-33 |
| annotation `spec/supersedes` = `null` (first record) and `spec/alternatives` = `[]` (second record) | N-09, N-31 |
| `/spec/title` not annotated although it has two rows | N-08 |
| body of the first record: rationale, one empty line, body without its two leading empty lines | `field_mapping` (no reading) |
| body of the second record starts with the empty line of the v0 body | N-12 |
| annotation values of strings carry JSON quotes; `body` of the process is the raw text with its leading LF | N-18 |
| `event-log/skill.json` has `dependencies: []` from the supplement, because the v0 skill has no `uses` | `field_mapping` (no reading) |
| `SKILL.md` files unchanged and not planned | N-03 |
| a second run reports nothing to migrate | E-01 |
| `file` of the warning, no `pointer` | N-32 |
