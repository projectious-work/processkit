# Corpus `v0.28-v2`

Golden corpus of `v0-migration@v1` (`interfaces.yaml`
`verification.golden_corpora`). Synthetic data. `expected/` and
`expected-diagnostics.json` were written by hand from `field_mapping`
before the converter existed; they are never regenerated from converter
output. Common rules and the reading IDs: `../README.md`.

Content class: v0.28.8 format: `apiVersion` v2, a process-definition
Artifact, the provenance marker, sharded logs and work items, notes,
and `context/templates/`.

## Input

| File below `input/` | Case |
|---|---|
| `.gitignore` | ignores `context/**/private/` |
| `context/.processkit-provenance.toml` | `processkit_version = "v0.28.8"` |
| `context/decisions/DEC-20260701_0900-GrandGlade-no-state-directories.md` | v2 record without rationale and without body; supplement with `triggers` and `applicability` |
| `context/skills/processkit/decision-record/` | nested skill; `assets/decisionrecord.yaml` starts with `---`, has `kind: DecisionRecord` and `metadata.id`, and no closing line |
| `context/skills/processkit/event-log/` | nested skill without `uses` |
| `context/artifacts/ART-20260702_1000-CalmRiver-release-process.md` | Artifact with `spec.kind: process-definition`; supplement with `name` |
| `context/logs/2026/07/LOG-20260702_1010-CalmRiver-broken.md` | front matter without closing line (journey 3) |
| `context/logs/2026/07/`, `context/workitems/2026/07/`, `context/notes/2026/07/` | one readable untouched item each |
| `context/notes/private/NOTE-20260704_0600-ShyMole-private-thought.md` | ignored, so untracked in the test repository (journey 3) |
| `context/templates/processkit/v0.28.8/` | copies of the decision record and of the `event-log` `SKILL.md` |

## Journeys

Journey 1 (marker `v0.28.8`; untouched kinds exactly `LogEntry`,
`Note`, `WorkItem`, one each; every item `convertible`), journey 2,
journey 3, journey 8. No file stays at a v1 location, and no front
matter has an anchor.

## Expected

Sources deleted: the decision record, the Artifact (so
`context/artifacts/` disappears), and the three skill files below
`context/skills/processkit/`. Targets: the decision record,
`context/processes/release-process.json`,
`context/skills/decision-record/` (three files),
`context/skills/event-log/` (two files). Everything else, including the
ignored note and `context/templates/`, is byte-identical.

Diagnostics: one `migration.unreadable-file` for the broken log.

## Outputs that depend on a reading

| Output | Reading |
|---|---|
| `assets/decisionrecord.yaml` is moved as a skill file; it is no source, no untouched item, and gives no diagnostic | E-02 |
| the body of the decision record is empty: the file ends with the closing `---` line | N-12 |
| name `release-process` from the supplement; `/metadata/id` still annotated | `field_mapping` (no reading) |
| `/spec/kind` of the Artifact has no annotation (treatment `mapped`, no target) | `field_mapping`, E-04 |
| annotation values of strings carry JSON quotes; `body` is the raw text | N-18 |
| the broken log is a warning, not an error, and is not counted | E-02 (c) |
| the ignored note and the template copies are not read | PK-MIG-008 (no reading) |
| a second run reports nothing to migrate | E-01 |
| `file` of the warning, no `pointer` | N-32 |
