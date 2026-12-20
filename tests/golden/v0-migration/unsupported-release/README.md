# Corpus `unsupported-release`

Golden corpus of `v0-migration@v1` (`interfaces.yaml`
`verification.golden_corpora`). Synthetic data. `expected/` and
`expected-diagnostics.json` were written by hand from `field_mapping`
before the converter existed; they are never regenerated from converter
output. Common rules and the reading IDs: `../README.md`.

Content class: provenance marker `v0.7.0`. The name states one case
only; the corpus still holds a decision record, a skill, a process
definition, a log entry, a work item, and a note, all of which would
convert under a supported release (format of v0.8).

## Journeys

Journey 9 (steps 1 and 4), journey 8.

## Expected

No `expected/`: nothing is mapped or written (PK-MIG-009).

Diagnostics: one `migration.unsupported-v0-release`.

## Outputs that depend on a reading

| Output | Reading |
|---|---|
| `file` is the marker path `context/.processkit-provenance.toml`; no `pointer` | N-32 |
| no other diagnostic (no analysis after the marker check) | N-05 |
| the marker is tracked in the test repository | finding 14 |
