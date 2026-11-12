# PK1-P7 — implementation log

Implementation track. Branch `feat/pk1-p7-migration-impl`, started at
`14e8e4e8` (PK1-P4 code plus the cycle notes). The track never read,
listed, or ran `tests/acceptance` (only `conftest.py` exists in the
tree and was not opened).

## Landing check (plan section 3), 2026-11-12

Checked on the phase branch before the first change.

| # | Result |
|---|---|
| A7-01 | holds: `build_plan` makes `create` and `replace` only |
| A7-02 | holds, with one addition the plan did not list: the containment check runs before the committed-target check, again after confirmation, and again before each write (PK1-P2 verification round 2) |
| A7-03 | holds; a fourth wrapper exists: `core/inheritance/tree.py` (read-only upstream tree). It got the raising methods too |
| A7-04 | holds |
| A7-05 | holds |
| A7-06 | holds |
| A7-07 | holds; the catalog had 147 codes, not 146 |
| A7-08 | holds |
| A7-09 | holds |
| A7-10 | holds |
| A7-11 | holds; additionally a directory below `decisions/` is skipped, and every `.md` file directly in `decisions/` is loaded as a DecisionRecord |
| A7-12 | holds: one diagnostic per missing field, pointer `<parent>/<field>`, code `content-kinds.missing-field` below `spec` |
| A7-13 | holds |
| A7-14 | holds; no `tests/component` exists |
| A7-15 | holds |
| A7-16 | holds; WP7-03 adds the exclusion and `.gitattributes` |
| A7-17 | not renumbered; the invariants keep the numbers I-60 to I-71 |
| A7-18 | not checkable on this branch (PK1-P5 runs in parallel) |

Baseline before the first change: 710 unit tests pass, the generator
check and `ruff` are clean.

## WP7-01 — ports, catalog, mapping table, model

Done.

- Ports (`core/ports.py`): `FileSystem.remove_file`, `remove_dir`,
  `read_regular`; `GitReader.tracked`; `TrackedFile` with the index
  mode. `read_regular` is an addition to plan section 4.2: finding 7
  needs a read that follows no link, and the existing `read_bytes`
  follows links by contract. Adapters: `LocalFileSystem` (unlink
  relative to a directory descriptor opened without following a link;
  `O_NOFOLLOW` read), `GitCli.tracked` (`ls-files -z --stage` with a
  literal pathspec; unmerged entry and more than 1 000 000 entries
  fail closed, finding 16). The three read-only wrappers raise.
  Fakes: `MemoryFS` records `removed`, `removed_dirs`, `made_dirs` and
  can fail a removal; `FakeGit.index`.
- Catalog: the ten `migration.*` codes as `errors.owned` lists them;
  warnings and the info carry the category `validation` (the
  convention of PK1-P4 baseline N-19).
- Mapping table `ontology/source/v0-mapping.json`, generated into
  `_data/v0-mapping.json` and `docs/reference/migration.md`.
  `tools/gen/migration.py` compares rows (source, treatment, target),
  fixed values (parsed from the frozen rule text), supplement-only
  targets, the name rule, the treatment of other members, and the
  transformation of every frozen rule text; a difference is
  `ontology.gen.drift`. The reference page is owned by the generator
  alone (finding 15), including the classification rules and the
  recovery advice of finding 16 (R-04).
- Inventory `tests/fixtures/v0-schemas/field-inventory.json`, written
  once by `tools/v0_field_inventory.py` from the 67 tags (blob IDs
  recorded). `process.yaml` exists at 23 tags (to `v0.24.0`).
- `core/migration/model.py` and the architecture rules of plan 4.1.

Reading recorded: the table format differs from the sketch in plan
4.6 in three members (`expand`, `supplementName`, `files`), added so
that the interpreter needs no rule of its own for which mappings are
expanded, whether the supplement may set the name, and how skill
files are treated.

## WP7-02 — deletes in the write pipeline

Done (plan 4.11 as amended by review finding 4).

- `build_plan(deletes, cleanup, protected)`: a delete is accepted only
  for a normalized path strictly below `cleanup`, outside every
  `protected` directory, that exists as a regular file; anything else
  raises `ValueError` (a defect of the caller). Its digest is bound as
  an input. A path that is written and deleted is written only.
- `execute`: creates and replaces in path order, then deletes in path
  order, then the directories the deletes left empty, deepest first,
  up to and excluding the cleanup directory. Immediately before each
  unlink: cleanup prefix, containment (no link in the path), `lstat`
  regular file, digest equal to the bound digest (read without
  following a link), committed check for that path; an unknown Git
  state fails closed. The first failure stops the run; `changes`
  lists what was changed, sorted by path. A directory that still
  holds an entry, or that became a link, stays silently; only an
  error on an empty directory is `storage.write-failed`.
- The pipeline itself refuses a delete outside the cleanup prefix
  before anything is shown to be written (`cli.internal-error`).
- `present_only`, `OverlayFS(hidden=...)`.

Contract tension recorded for the owner (not resolved here): when a
source changes between the first write and its delete, finding 4
requires `cli.plan-stale` or `storage.target-not-committed` with the
changes made so far. Both codes have the category `refused`, so the
envelope has exit code 4 and outcome `refused` although `changes` is
not empty (`cli@v1` describes `refused` as "nothing was written").
The catalog categories were kept; alternative: report this case with
the category `environment` (exit 3, outcome `partial`).

## WP7-03 — golden corpora (checkpoint C1 pending)

Done up to the C1 stop. Corpus commit: `3cd34838`. At that commit
`core/migration/` holds only `__init__.py` (a docstring) and
`model.py`; no reader, mapping, or converter code exists.

How the corpora were written: every input file and every expected
document is a literal typed by hand. The expected documents were
derived from `field_mapping` row by row. JSON was formatted with the
reference equivalence of `repository-storage@v1`
(`json.dumps(..., ensure_ascii=False, indent=2, sort_keys=True)` plus
one LF), as plan section 7 states. Files that are neither sources nor
targets were copied from `input/` to `expected/`. Two checks ran on
the result, both with code that existed before this cycle: the PK1-P2
validator (`processkit validate`) on each `expected/` tree (no
diagnostic), and a recomputation of every annotation value from the v0
front matter with the PK1-P1 RFC 8785 writer (no difference). Neither
produced or changed a golden file.

After C1 the implementation track does not edit a golden file. The
gate test `test_golden_files_equal_the_frozen_manifest` is skipped
until the integration owner commits
`tests/golden/v0-migration/GOLDEN.sha256` (`sha256sum` lines, paths
relative to that directory); from then on it fails on a changed,
missing, or added golden file.

Readings added while writing the corpora (each the reading the
contract hierarchy supports best; none essential by itself, all
listed in the corpus READMEs):

- **N-29 — rationale with an empty v0 body.** `field_mapping`: the
  body is "appended after the rationale and one empty line". Reading:
  with an empty body (or a body of empty lines only) nothing is
  appended; the v1 body is `## Rationale`, an empty line, the
  rationale, LF. Alternative: a trailing empty line. Used in
  `v0.24-nested`.
- **N-30 — `uses: []`.** The rule "each entry's skill becomes
  Skill/<skill>" applies to an empty list and gives
  `dependencies: []`; the rule has no "empty list leaves the field
  unset" clause, unlike `alternatives`. Used in `v0.24-nested`.
- **N-31 — values that leave a field unset.** `supersedes` `null` or
  `[]` and `alternatives` `[]` leave the v1 field unset; the value is
  not carried, so PK-MIG-016 annotates it (`null`, `[]`), as N-09
  already states for `consequences`. Used in `v0.8-flat` and
  `v0.24-nested`.
- **N-32 — `file` and `pointer` of the migration diagnostics.**
  `manual_actions.representation`: "pointer into the v0 front matter
  where one applies". Reading: `migration.invalid-supplement` the
  pointer of the supplement member (plan 4.7);
  `migration.unsupported-source` for an `apiVersion` the pointer of
  that member (`/apiVersion` or `/metadata/processkit/apiVersion`);
  `migration.field-not-preservable` the pointer of the v0 field;
  `migration.converted-item-invalid` the pointer into the converted
  item (`manual_actions.converted_item_invalid_fields`);
  `migration.target-conflict`, `migration.unreadable-source`,
  `migration.unreadable-file`, and
  `migration.leftover-in-content-location` no pointer;
  `migration.unsupported-v0-release` `file` the marker path, no
  pointer (the golden format requires `file`).
- **N-33 — Roles of a supplement state machine.** A transition needs
  at least one Role reference, and `ontology.unresolved-reference` is
  an error. A process-definition supplement with a transition
  therefore needs the Role as v1 content before the run.
  `v0.8-flat` holds `context/ontology/roles/developer.json` in
  `input/`; it is no leftover by N-02. The other corpora use a
  one-state machine without transitions.
- **N-34 — validation warnings.** PK-MIG-018 names only diagnostics
  with severity `error`. Reading: `migrate` does not report warnings
  of the validation of converted items. No corpus produces one, so
  no golden file depends on it.

Contract consequences found (not readings):

- A v0 skill without `uses` needs `dependencies` in its supplement
  (`skill.schema.json` requires the field); otherwise the item is
  blocked.
- A decision record or process definition without labels needs
  `applicability` in its supplement
  (`content-kinds.applicability-missing` is an error).
- `manual-actions` has ten golden diagnostics, one more than plan
  section 7: finding 1 adds the anchored Artifact.
- Every `input/` holds the `.gitignore` block of `processkit init`,
  because the journeys run in a repository where `init` ran.
