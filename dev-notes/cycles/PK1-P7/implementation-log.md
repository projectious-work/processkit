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

## Checkpoint C1 passed (2026-11-12)

The integration owner froze the corpora (`fe42ca9f`,
`GOLDEN.sha256`). No golden file was edited by this track afterwards.
The first run of the converter over the six corpora agreed with every
`expected/` tree and every `expected-diagnostics.json`; no difference
had to be reported.

Interim reading of the integration owner on the tension recorded
under WP7-02 (the owner has not decided; OD-11): the catalog
categories stay. A source that changes between the first write and
its delete is reported with `cli.plan-stale` or
`storage.target-not-committed`, with every file already changed in
`changes`. Proposed clarification for `cli@v2`: the outcome `refused`
may carry non-empty `changes` when a writing command stops between
two files because a precondition no longer holds.

## WP7-04 — reader, release marker, recognition

Done. `core/migration/v0reader.py`, `release.py`, `recognize.py`;
tests `tests/unit/migration/test_reading.py`.

- Candidacy from the first bytes (finding 6): a file whose first line
  is not `---` is never decoded or measured. A byte order mark
  followed by `---` is a candidate and unreadable (N-27).
- The operation reads a tracked file only when no path component is a
  link and the file is regular, with `read_regular` (finding 7). A
  mismatch with the index is unreadable; a tracked file that is gone
  from the working tree is dropped.
- An unreadable `SKILL.md` claims its directory (finding 10). A
  directory with `skill.json` is a v1 Skill (E-01). A `SKILL.md`
  without `metadata.processkit.id` is no skill source (N-28).
- The marker is read only when Git tracks it (finding 14).
- `release.detect` names the format for a debug record
  (`migration.format-detected`); nothing branches on it (D-08).

## WP7-05, WP7-06 — mapping, transforms, supplement, preservation

Done. `transforms.py`, `mapping.py`; tests
`tests/unit/migration/test_conversion.py`.

Deviation from plan 4.1: `supplement.py` and `preserve.py` are not
separate modules. The supplement and the annotations are two short
passes of the one interpreter in `mapping.py`, which needs the set of
carried sources for both; splitting them would pass that state
through three modules.

- Explicit `annotated` rows always annotate; any other member is
  annotated when no row carried it (finding 9, N-08). A row whose
  target the supplement sets produces no entry.
- An item with an invalid supplement is blocked; its remaining fields
  are still mapped for the `fields` report, without the supplement.
- The label rule is decided by the shared `resource-metadata` schema,
  the supplement shape by `v0-supplement.schema.json`; the adapter has
  no rule of its own for either (I-67 as amended by finding 15).
- Reading recorded: a rationale that is empty after trimming does not
  apply (the field is annotated).

## WP7-07, WP7-08 — targets, planner, the command

Done. `targets.py`, `planner.py`, `report.py`,
`core/operations/migrate.py`, `core/operations/planned.py`
(`validate_overlay` with hidden paths), `cli/table.py`,
`cli/main.py`, `cli/render/text.py`, `ontology/source/release.json`;
tests `tests/unit/migration/test_planning.py`,
`tests/unit/operations/test_migrate.py`,
`tests/unit/cli/test_migrate_cli.py`.

- Conflicts (E-06, finding 5): a shared target, an existing target
  that is no source file of the plan, a target that collides with any
  other tracked path by NFC and case folding, and a target below a
  tracked file.
- Inputs bound by the plan (N-04): `processkit.toml`, the lock, the
  marker, every file of every recognized source, every local file the
  validation read, every target.
- A leftover is reported only for a tracked file that still exists in
  the working tree; otherwise the second run of journey 2 (before a
  commit) would name the deleted sources.
- Text mode: the review lines and the plan go through the confirmer
  (standard output with a dry run, standard error otherwise); the
  changes are printed after an apply.
- Three existing tests used `migrate` as their example of a stub and
  were changed to another command or to `--from v1`.

## WP7-09 — content API mode and compatibility

Done. `contentapi.py`, the `version_schemas` table of the engine;
tests in `test_migrate.py` (content API mode, synthetic rewriter) and
`tests/unit/validation/test_declared_api_version.py`.

Deviation from plan 4.14: the release table is not restructured to
"one entry per kind and version". The engine has an empty table
(kind, declared `apiVersion`) to schema id that overrides the kind's
schema; the release fills nothing in, so behavior is unchanged. This
keeps the change to `engine.py` to three lines while PK1-P5 works in
parallel.

## WP7-10 — conformance and proofs

Done. Each corpus runs through the CLI entry point in a temporary Git
repository (`test_migrate_cli.py`) and through the operation on a
recording file system (`test_migrate.py`): tree and diagnostics equal
the golden files; second run before and after a commit; digests of
every non-target; `HEAD`, index, and refs unchanged; two runs
byte-equal; zero write, delete, and directory calls for every dry
run, refusal, manual action, unsupported release, and
nothing-to-migrate; write order under an injected failure and an
interrupt; every member of every corpus source in `fields`.

## Merge of the PK1-P4 fixes (2026-11-12)

`git merge feat/pk1-p4-inheritance-impl` at the wave boundary after
WP7-10 (`323a7146`), without conflict. Gate after the merge: 967 unit
tests pass; generator check, `ruff`, `uv lock --check`, and the
freeze check of the six consumed specifications are clean; the golden
manifest gate passes.

## State at the end of wave 4

Not done by this track: the per-row evidence column of
`traceability.md` (the tests named there exist under the file names
of this log, where two planned files were merged into
`test_reading.py`, `test_conversion.py`, and `test_planning.py`); the
interactive prompt through a real terminal (the prompt path is tested
with the fake confirmer); run time on a large v0 tree.

## Verification round 1 — corrections (2026-11-12)

Merged `feat/pk1-p4-inheritance-impl` again first (no conflict).

- **F-01 (major), fixed.** A value that the RFC 8785 annotation text
  cannot represent unchanged is `migration.field-not-preservable`
  for that field; the item is blocked and nothing is written. Rule
  (`mapping.exact`): an integer beyond ±2^53 is preserved only when
  its canonical text reads back as the same integer (10^20 passes;
  12345678901234567890, 9007199254740993, and 2^60 do not); a decimal
  whose YAML text has more digits than a double keeps is marked by
  the reader (`v0reader.inexact_floats`) and is not preserved.
  Quoting the number as a string in the v0 source preserves it.
  **Specification inconsistency for `v0-migration@v2`:** PK-MIG-016
  and `preservation.value` prescribe the RFC 8785 serialization of
  the value, RFC 8785 serializes every number as an IEEE 754 double,
  and `preservation.check` requires "the field's canonical JSON
  value" with "no run succeeds with the value absent". For a number
  outside the exact range the prescribed text is a different number.
  `preservation.not_preservable` names only the limits and key
  collisions as reasons. Proposal: add "a value that RFC 8785 cannot
  represent unchanged" to `not_preservable`, or prescribe a string
  form for such numbers.
- **F-02 (major), fixed.** The reader of the operation reads every
  tracked file once and records the digest of those bytes.
  `build_plan(known=...)` binds that digest for every source file
  (as plan input and as `digest_before` of its delete) instead of a
  second read. A source that changed after the analysis read it,
  committed or not, fails the staleness check before the first write
  (`cli.plan-stale`); the check before each delete compares with the
  same digest. A flat skill file whose path is also a target is bound
  the same way, so newer bytes are not replaced by the bytes read.
- **F-03 (minor), fixed as documentation.** The reference page has
  the section "What a supplement must supply" with one example per
  kind and "What cannot be preserved"; the dev note's list is
  corrected. Reporting all manual actions of one item in one dry run
  was not implemented: it needs kind rules to run on an item whose
  shape is invalid, which contradicts PK-MIG-018 ("as `processkit
  validate` would validate it") and N-01.
- **F-04 (minor), fixed.** `TerminalConfirmer.confirm` lets signals
  raise from before the prompt is written until the answer is read
  and ends at once when a signal is already pending.
- **F-05 (minor), fixed.** A target whose parent path holds an entry
  that is no directory (tracked or not, a link included), or a
  directory with `.git` (the target skill directory included), is
  `migration.target-conflict` for the source at planning; the item
  is `blocked` and `--dry-run=server` exits with code 1.
- **F-06 (minor), fixed.** An unmerged index entry is
  `storage.target-not-committed` for the conflicted path (category
  `refused`): the port raises `UnmergedIndex` with the path. A
  provenance marker that is a link is `storage.symlink-escape`, one
  that is another non-regular entry `storage.special-file`. The
  reason of `migration.converted-item-invalid` no longer ends with a
  second full stop. Reading recorded: no catalog code names a merge
  conflict, and this cycle adds no code outside `errors.owned`;
  `storage.target-not-committed` states the fact (the file has
  uncommitted changes) and its fix applies.
- **F-07 (minor), fixed.** The annotation limits are read from the
  packaged `resource-metadata` schema (`AnnotationLimits.from_schema`);
  `mapping.py` holds no limit constant. The generator compares the
  schema values with the frozen `preservation.limits` text
  (`ontology.gen.drift` on a difference) and prints them on the
  reference page.
- Item 8 of the return (link the evidence in `roadmap.yaml`) is left
  to the integration owner by instruction.

## Correction note (PK1-P8)

Added on 2026-11-12 under PK1-P8 plan review finding 6 (row 7 of "Owner
decisions missing from the list"). The paragraph after the golden-corpus
check of WP7-03 called a choice of the integration owner an "owner
decision". The product owner has not decided OD-11 (outcome `refused`
with non-empty `changes`). Until the owner answers, it is an interim
reading of the integration owner. Only the wording was corrected;
nothing else in this record was changed.
