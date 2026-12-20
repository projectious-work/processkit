# Corpus `v0.24-nested`

Golden corpus of `v0-migration@v1` (`interfaces.yaml`
`verification.golden_corpora`). Synthetic data. `expected/` and
`expected-diagnostics.json` were written by hand from `field_mapping`
before the converter existed; they are never regenerated from converter
output. Common rules and the reading IDs: `../README.md`.

Content class: v0.24.0 format: `apiVersion` v1, nested skills
(`context/skills/<category>/<name>/SKILL.md`), kind `Process` in
`context/processes/PROC-*.md`. No provenance marker.

## Input

| File below `input/context/` | Case |
|---|---|
| `decisions/DEC-20260620_1030-MerryWren-squash-merge.md` | rationale as a quoted string with outer spaces; no body; two labels; `supersedes: []`; `decided_at` with offset |
| `skills/process/release-notes/` | nested skill with a second tracked file `scripts/collect.sh`; folded `description`; root member `compatibility`; text before the first `# ` line |
| `skills/engineering/changelog/` | nested skill with `uses: []`; heading line with trailing spaces |
| `skills/_lib/processkit/__init__.py`, `skills/INDEX.md` | stay (journey 10) |
| `processes/PROC-release.md` | kind `Process` without v0 `triggers`; unknown member `spec.cadence`; labels; supplement with a one-state machine (no Role needed) |
| `logs/`, `workitems/`, `notes/` | one untouched v0 item each |

## Journeys

Journey 2, journey 4 (modify a tracked skill file, for example
`skills/process/release-notes/scripts/collect.sh`), journey 8,
journey 10 (`_lib/` and `INDEX.md`).

## Expected

Sources deleted: the decision record, `PROC-release.md`, and the three
files below `skills/process/` and `skills/engineering/`; both category
directories disappear. Targets: the decision record,
`processes/release.json`, `skills/release-notes/` (three files), and
`skills/changelog/` (two files).

Diagnostics: `migration.leftover-in-content-location` for
`context/skills/INDEX.md` and
`context/skills/_lib/processkit/__init__.py`.

## Outputs that depend on a reading

| Output | Reading |
|---|---|
| body of the decision record is `## Rationale`, an empty line, the rationale, LF, and nothing more | N-29 |
| annotation `spec/supersedes` = `[]` | N-09, N-31 |
| `changelog/skill.json` has `dependencies: []` from `uses: []` | N-30 |
| title `Changelog` without the trailing spaces; title `Release Notes` from the first `# ` line, not the first line | `field_mapping` (no reading) |
| annotation `spec/cadence` | `field_mapping` "any other member" |
| `scripts/collect.sh` copied; mode not compared | N-11, E-03 |
| a second run reports nothing to migrate, and the two leftovers again | E-01, N-02 |
| `file` of the warnings, no `pointer` | N-32 |
