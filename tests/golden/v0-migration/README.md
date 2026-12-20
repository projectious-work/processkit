# Golden corpora of the v0 migration

Location and layout are fixed by `spec/v0-migration/v1/interfaces.yaml`
(`verification.golden_corpora`); requirement PK-MIG-025.

| Corpus | Golden outcome |
|---|---|
| `v0.8-flat` | `expected/`; 1 warning |
| `v0.24-nested` | `expected/`; 2 warnings |
| `v0.28-v2` | `expected/`; 1 warning |
| `unknown-fields` | no `expected/`; 1 manual action |
| `manual-actions` | no `expected/`; 10 manual actions |
| `unsupported-release` | no `expected/`; 1 error |

## Rules of every corpus

- `input/` is a v0 repository after `processkit init`: it holds the
  `processkit.toml` and the `.gitignore` block that `init` writes
  (content directory `context`). A test copies `input/` into a fresh
  Git repository and commits it with `git add -A`.
- `expected/` is the complete working tree after
  `processkit migrate --from v0 --yes`, without `.git/`, including
  ignored files. It exists exactly when no golden diagnostic has the
  severity `error`. Comparison is by path and bytes, not by mode.
- `expected-diagnostics.json` lists every diagnostic of the envelope of
  `processkit migrate --from v0 --yes -o json` as
  `{code, severity, file, pointer?}`, sorted by `file`, then `code`,
  then `pointer` (absent first), then `severity` (reading N-26).
- JSON is in the deterministic serialization of
  `repository-storage@v1` (two-space indent, sorted keys, one final
  LF). Every file ends with one LF. No file has a CR.
  `.gitattributes` marks `tests/golden/**` as `-text`.
- `input/context/notes/private/` of `v0.28-v2` is ignored by the
  corpus's own `.gitignore`. In this repository the two copies of that
  note are added with `git add -f`.
- After checkpoint C1 a golden file changes only by a commit of the
  integration owner that cites the `field_mapping` row or requirement
  (`dev-notes/cycles/PK1-P7/plan-review.md`, finding 2).

## Readings the golden files depend on

E-01 to E-06 and N-01 to N-28 are defined in
`dev-notes/cycles/PK1-P7/baseline.md`, `plan-review.md`, and
`plan-amendments.md`; N-29 to N-34 in
`dev-notes/cycles/PK1-P7/implementation-log.md` (WP7-03). Each corpus
README lists the outputs that depend on a reading, so that a later
owner decision shows which golden files change.

| ID | Reading |
|---|---|
| E-01 | a directory with `skill.json` is a v1 Skill, not a v0 source |
| E-02 | the v0 directory is part of the match; files inside a skill directory are never parsed |
| E-03 | layout of `expected/` and of the diagnostics file as above |
| E-05 | front matter with a YAML anchor is unreadable |
| E-06 | a target that collides with a deleted source by case folding is a conflict |
| N-01 | an item with an earlier manual action is not validated |
| N-02 | a valid v1 item is no leftover |
| N-03 | a target equal to its own source file is no conflict; equal bytes are not listed |
| N-08 | a source with several rows is annotated only when no row carried it |
| N-09 | shapes a rule does not apply to; the value is then annotated |
| N-12 | the body is written as mapped, without normalization |
| N-14 | pointer and file of manual actions without a usable name |
| N-18 | a string is annotated as its JSON string; the body as its text |
| N-26 | tie-break of the diagnostics order |
| N-28 | a skill's `metadata.processkit.id` stands for `metadata.id` |
| N-29 | a rationale with an empty v0 body gives the rationale part only |
| N-30 | `uses: []` is mapped to `dependencies: []` |
| N-31 | `supersedes` `null` or `[]` and `alternatives` `[]` leave the field unset and are annotated |
| N-32 | `file` and `pointer` of each migration diagnostic |
| N-33 | a Role that a supplement references exists as v1 content before the run |
| N-34 | validation warnings of converted items are not reported by `migrate`; no corpus produces one |
