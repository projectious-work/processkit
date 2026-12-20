# PK1-P7 — independent implementation verification, round 1

Gate: section 8 of `.standards/spec-driven-development-cycle.md`.
Verifier: Claude Opus 5.5 (`claude-opus-5-5`, Anthropic), a separate
agent that wrote neither the implementation nor the tests. Date:
2026-11-12. Branch `feat/pk1-p7-migration` at `e6bcbe80`, worktree
unchanged except for this file.

Baseline: frozen `spec/v0-migration/v1` (`sha256sum -c FREEZE.sha256`
passes), the `migrate` parts of `cli@v1` and `repository-storage@v1`,
the v0 formats the specification cites, `docs/v1/architecture.md`
(PK-ARCH-002), `roadmap.yaml` PK1-P7, and the interim readings E-01 to
E-06 and N-01 to N-34 (`plan-amendments.md`, `implementation-log.md`).
Rows: the 35 rows of `traceability.md`.

## Verdict

**Not complete; return to the implementation track.** No blocking
finding. Two major findings (F-01, F-02) and six minor findings.

Data safety, the point of highest weight, held in every probe: no run
lost content that Git cannot restore, no run wrote outside the
repository, and `.git` (HEAD, index, refs, config, objects) was
byte-identical after every run, including successful ones. F-02 is an
integrity defect (a run can report success after converting older
bytes than the ones it deletes), but the deleted bytes are always
committed and therefore restorable.

## Counts

| Classification | Rows |
|---|---|
| satisfied | 30 |
| partially satisfied | 2 |
| not satisfied | 0 |
| not applicable | 2 |
| unverifiable | 0 |
| specification inconsistency | 1 |
| **Total** | 35 |

The two "not applicable" rows are PK-COMPAT-002 and PK-COMPAT-005,
deferred to PK1-P8 with the authority stated in `traceability.md`.
PK-COMPAT-004 is counted as satisfied for its in-scope part (the
rewrite seam); its release-notes half is the same PK1-P8 deferral.

## Requirements not "satisfied"

| ID | Classification | Evidence | Required closure |
|---|---|---|---|
| PK-MIG-005 | partially satisfied | F-01: a v0 integer outside the IEEE 754 exact range (for example `12345678901234567890`, `9007199254740993`) is annotated as `12345678901234567000` and `9007199254740992`; the run succeeds and reports the field as `annotated` | implementation correction: stop with a manual action naming the field (PK-MIG-005 permits "stop and report") instead of storing a changed value; test with both boundary values |
| PK-MIG-013 | partially satisfied | F-02: the bytes converted and copied are read during recognition; the digests bound in the plan (`inputs`, `digest_before` of each delete) are read again later. A source committed with new content in between is deleted although the converted item holds the old content; outcome `succeeded` | implementation correction: bind the digest of exactly the bytes the conversion read (or re-read and compare before planning), so that a delete is executed only when the file still has the converted content |
| PK-MIG-016 | specification inconsistency | F-01: `preservation.value` prescribes RFC 8785 text, which serializes every number as an IEEE 754 double and is lossy for integers beyond 2^53; PK-MIG-016 and `preservation.check` require the value to be preserved | controlled specification change for `v0-migration@v2` (state the number range, or a lossless form); until then F-01's closure keeps the implementation conformant to PK-MIG-005 |

## What was checked

All probes ran on real temporary Git repositories built from the
golden `input/` trees, from the retired v0.28.4 install under
`archive/processkit-install-20261101/`, and from hand-made inputs,
with the installed `processkit` entry point. A few failure points were
injected in-process (wrapping `LocalFileSystem.write_atomic`,
`remove_file`, `v0reader.read`, or `build_plan`), because a real
process cannot be stopped deterministically between two files.

- Golden corpora: `sha256sum -c GOLDEN.sha256` passes (131 files, 131
  manifest lines). A real CLI run of every corpus (`migrate --from v0
  --yes -o json`) yields exactly the `expected/` tree (or the
  unchanged input) and exactly `expected-diagnostics.json`; HEAD and
  index unchanged.
- Gates: `uv run pytest -q tests/unit` 968 passed;
  `uv run pytest tests/acceptance/migration -q` 236 passed;
  `uv run python tools/generate.py --check` clean; spec freeze check
  clean.
- Data safety (see the list under F-02 for the full set of results):
  unstaged, staged-only, and unborn-HEAD changes of a source or of a
  skill file are refused with `storage.target-not-committed`, exit 4,
  tree and `.git` byte-identical. Untracked and ignored files inside a
  skill directory are neither read, copied, nor deleted, and their
  directory stays. An edit while the prompt waits (real pty) is
  `cli.plan-stale`, nothing written. An edit, or a staged mode change,
  of a source between the writes and its delete stops the run before
  that delete, with every earlier change in `changes`. SIGINT and
  SIGTERM during analysis, after planning, at the prompt, after the
  first write, after all writes, and after the first delete each stop
  at the next file boundary, report `cli.interrupted` (130/143) and
  list exactly the changed files. A failing write (read-only
  directory; injected `ENOSPC`) and a failing delete stop the run with
  `storage.write-failed`, no source deleted after a failed write.
  A symlink to outside in place of `context/processes` or of a target
  skill directory is `storage.symlink-escape` before any write, and
  nothing appears outside. A source, `context`, `context/skills`, or a
  skill directory replaced by a symlink, and a source or skill file
  replaced by a FIFO, are manual actions or refusals; no hang, no
  write. A tracked symlink or a submodule inside a skill directory is
  `migration.unsupported-source`. A target that exists as a file or a
  directory, a tracked file equal to a target after case folding, and
  two ids with one `name_from_id` are `migration.target-conflict`. A
  content directory outside the root (`../out`, `/tmp/x`,
  `context/../..`, `.git`) is refused. After a successful run,
  `git status` lists exactly the paths and actions of `changes` (58 of
  58 on the real-install subset), and `git checkout -- . && git clean
  -fd` restores the pre-run tree byte for byte (only `.git/index` is
  refreshed by Git itself).
- Analysis and dry runs: plain run without `--yes`, `--dry-run`,
  `--dry-run=client`, `--dry-run=server`, `--dry-run=none`: the whole
  directory tree including `.git` is byte-identical afterwards.
- History: logs, work items, notes, templates, ignored private notes,
  and an uncommitted edit of a log stay byte-identical after apply and
  are not reported as items; `data.untouched` counts tracked v0 items
  per kind (real install: 10 kinds, 1 186 items).
- Untrusted input, each in `context/decisions/` and in `context/logs/`:
  YAML alias bomb, merge key, `!!python/object/apply`, `!!binary`,
  5 000-deep flow nesting, 300-deep block nesting, 3 MiB file, binary
  bytes, invalid UTF-8, BOM, NUL, duplicate key, front matter without
  end, `1e400`, `.inf`/`.nan`. Each is `migration.unreadable-source`
  (error) in a converted directory and `migration.unreadable-file`
  (warning) elsewhere; nothing executed (`/tmp/pwned` absent), no
  crash, run time under 5 s. CR LF is read as LF. Hostile values:
  terminal escapes in `metadata.id`, in titles, and in file names are
  printed escaped (`\x1b`) in text output; `../` in an id cannot
  reach a path (`name_from_id`); a 300-character id is
  `migration.converted-item-invalid` (`/metadata/name`).
- Mapping on real v0 items (retired v0.28.4 install, 6 564 tracked
  files, 4 s): 149 sources recognized, every one blocked by manual
  actions as expected (89 `triggers`, 56 `deciders`, 59 `sideEffects`,
  20 `dependencies`, 7 `consequences`, 3 over-long titles, 4 skill
  versions that are not SemVer, 1 name over 80, 64 anchored
  artifacts). One real decision record and four real skills with
  supplements converted; every value and every `fields` entry was
  checked by hand against `field_mapping` (decision record: title to
  title and summary, state, `decided_at`, alternatives, consequences,
  rationale body, annotations; skill: name, stripped description,
  first heading, version, `uses`, fixed members, every file `kept`
  byte-identical). Further rule shapes: consequences list, alternatives
  with an extra key (annotated), `supersedes` resolved to the
  supplement name of the other record, invalid labels (annotated),
  `superseded_by: null`, `related_workitems`, rationale with white
  space, body after the rationale.
- Limits: value 4 096 annotated, 4 097 `field-not-preservable`; key
  317 annotated, 318 refused; 64 annotations annotated, 65 refused
  naming `/spec/u061`; a root member `body` of a process collides with
  the body annotation. JCS output checked for objects, floats, `-0.0`,
  timestamps, Unicode.
- Outcomes: `data` validates against `migrate-result.schema.json` and
  the envelope against `result-envelope.schema.json` for success,
  nothing-to-migrate, content API mode, manual actions, refusal,
  confirmation required, server dry run, and every release marker
  tried (`v0.7.0`, `v0.29.0`, `0.28.4`, `v0.28.4-rc.1`, `garbage`,
  `v1.0.0`, `v0.8.0`, `v0.9.0`, `v0.28.8`); `data` is null only when
  root selection fails first (`cli.root-not-found`,
  `storage.not-a-working-copy`). Exit codes 0, 1, 2, 3, 4, 130, 143
  observed where `migrate_steps` and `cli@v1` state them. `-o yaml`
  and text output checked; text output lists sources, targets,
  untouched counts, and manual actions.
- Idempotence: a second run before and after the commit is
  `migration.nothing-to-migrate`, exit 0, byte-identical tree;
  `migrate` without `--from` is nothing-to-migrate; `--from v1`,
  `--from V0`, `--from v0.28` are `cli.invalid-option-value`, exit 2.
  A create-only plan without `--yes` is `cli.confirmation-required`.
- Component and review rows: the unit tests named in DEFERRED-p7 for
  "component" rows exist and pass (write order and interruption in
  `test_pipeline_delete.py`; synthetic rewriter for PK-MIG-024 and
  PK-COMPAT-004 in `test_migrate.py`; declared `apiVersion` for
  PK-COMPAT-003; table versus frozen `field_mapping` and v0 field
  inventory for PK-MIG-026; corpus layout and manifest for PK-MIG-025).
  PK-MIG-007 by review: the label rule and the supplement shape come
  from the shared schemas, validation is the shared engine, and the
  only module importing `core.migration` is `core/operations/
  migrate.py` (architecture test). PK-ARCH-002: no three-line window
  of the v0 Python sources under `archive/` or `src/context/` occurs
  in `src/processkit`.

## Findings

### F-01 (major) — large integers are changed in annotations

Reproduction: in a copy of `tests/golden/v0-migration/v0.28-v2/input`,
add to the `spec` of the decision record the members
`n: 12345678901234567890` and `m: 9007199254740993`; `git init`, add,
commit; run `processkit migrate --from v0 --yes -o json`.

Observed: exit 0, outcome `succeeded`, `fields` reports both members
as `annotated`; the converted item holds
`v0.processkit.projectious.work/spec/n = "12345678901234567000"` and
`.../spec/m = "9007199254740992"`; the v0 source is deleted.

Expected: PK-MIG-005 "shall not drop any field"; PK-MIG-016 "preserve
every v0 field"; `preservation.check` "no run succeeds with the value
absent". The value is not preserved; the run should stop and report
the field (allowed by PK-MIG-005). The rule `preservation.value`
(RFC 8785) itself is lossy for such numbers: a specification
inconsistency to resolve in `v0-migration@v2`. Git can restore the
source, so no content is lost beyond recovery.

### F-02 (major) — the plan binds re-read digests, not the converted bytes

Reproduction (in-process, because the window is the analysis): in a
repository of `v0.28-v2/input`, wrap `v0reader.read` so that right
after the decision record has been read its title is changed and the
change is committed (`git commit -am`); run `migrate --from v0 --yes
-o json` through `processkit.cli.main.main`.

Observed: exit 0, `succeeded`; the converted record carries the old
title, the committed source with the new title is deleted, and the
plan's `inputs` and the delete's `digest_before` state the digest of
the new content. A copied skill file behaves the same way (the copy is
made from the bytes of the first read).

Expected: PK-MIG-013 deletes "every v0 source file of a converted
item"; `cli@v1` PK-CLI-012 and PK-CLI-013 bind the inputs the plan was
computed from; plan review finding 4 (digest equal to the bound digest
immediately before each delete) is meant to guarantee that only the
converted bytes are deleted. The guarantee fails when the file
changes, committed, during the analysis (seconds on a large tree).
Recovery is possible through Git, so this is not blocking.

Data-safety probes that passed (for the record): every case listed
under "What was checked", data safety.

### F-03 (minor) — required supplement members are not documented

Observed: `docs/reference/migration.md` lists "Set only by the
supplement" members but does not say which are required for a valid
item: `applicability` (unless valid labels are copied), `deciders`
when the v0 record has none, `dependencies` for a skill without
`uses`, `triggers`, `sideEffects` and the process members; it has no
supplement example. On the retired install 56 of 90 decision records
lack `deciders`. The dev note's burden list omits `deciders`,
over-long titles, and non-SemVer skill versions, and says the command
"lists all of them in one dry run"; in fact
`content-kinds.applicability-missing` appears only after the schema
errors of the same item are fixed (reproduction: remove the supplement
of the `v0.28-v2` decision record: only `/spec/triggers` is reported;
add `triggers`: now `applicability-missing` is reported).

Expected: section 10 of the cycle standard, "user documentation
describes observed behavior"; the dev note captures the burdens.

### F-04 (minor) — a signal right after the prompt is printed can be lost

Reproduction: run `processkit migrate --from v0` in a pty in a
repository of `v0.28-v2/input`; send SIGTERM as soon as
`Apply this plan? [y/N]` has been read. 2 of 15 runs then block in the
prompt until a second signal arrives (that one is reported as
`cli.interrupted`, exit 143, nothing written).

Expected: `cli@v1` PK-CLI-029 (re-verified for `migrate`): an
interruption stops the command. Cause visible by inspection: the
prompt is flushed before the handler is switched to raising, so a
signal handled in between only records itself. Owned by the PK1-P2
confirmer; no data impact.

### F-05 (minor) — an occupied target parent is found only on write

Reproduction: in a repository of `v0.28-v2/input`, create an
untracked file `context/processes` (no commit); run
`--dry-run=server` (outcome `succeeded`), then `--yes`.

Observed: the real run creates the decision record, then fails with
`storage.write-failed` on `context/processes/release-process.json`,
outcome `partial`, one created file left behind; a second run then
reports `migration.target-conflict` for that file. With an untracked
nested Git repository at `context/skills/event-log/`, the analysis
reports `storage.undeclared-path` (category `usage`, message "outside
every declared content location") while the item is `convertible`.

Expected: PK-MIG-019 and `cli@v1` PK-CLI-052 (`server`: every check
of a real run) point to finding such a target before the
confirmation, as a `migration.target-conflict` manual action on the
source (the planner already does this for a tracked file on the
parent path).

### F-06 (minor) — misleading diagnostics in three fail-closed cases

- An unmerged index entry anywhere below `context/` (merge conflict in
  a log) gives `storage.not-a-working-copy` ("The repository root ...
  is not a working copy").
- A provenance marker that is a symbolic link gives
  `storage.invalid-encoding` for the marker.
- Messages of `migration.converted-item-invalid` end with "..".

All fail closed and write nothing; the code or text does not name the
cause (`cli@v1` diagnostic `fix` and message rules).

### F-07 (minor) — annotation limits duplicated in the adapter

`core/migration/mapping.py` hard-codes 64, 317, and 4 096, which are
owned by `ontology@v1` (`resource-metadata.schema.json`). The
generator drift check does not cover them. PK-MIG-007 (the adapter is
not a source of v1 semantics) and the plan's rule that the adapter
takes v1 rules from the shared schema (I-67 as amended) favor reading
them from the schema.

### F-08 (minor) — phase evidence not yet linked

`roadmap.yaml` PK1-P7 has no evidence link to the dev note or the
cycle record (section 10). Expected at phase close; listed so it is
not lost.

## Observations (no finding)

- A refusal after the first write reports outcome `refused` with
  non-empty `changes`; recorded as an interim reading of the
  integration owner (WP7-02; open for the owner, OD-11) with a
  proposed `cli@v2` clarification.
- Leftovers are reported only for tracked files (reading N-02); an
  untracked file left at a v1 location is silent.
- Two files of one skill that differ only by case or Unicode
  normalization are both planned on Linux; on a case-insensitive file
  system the committed-target check refuses the run, so no loss
  follows.
- `--from` followed by `-o` takes `-o` as its value (`cli@v1` parser).

## Return to implementation track

Stated in contract terms only.

1. PK-MIG-005, PK-MIG-016 (`preservation.check`): when a value that
   is not carried into a v1 field cannot be represented unchanged by
   the prescribed annotation text (an integer outside the range that
   an IEEE 754 double holds exactly), the run shall not report
   success with a changed value; it shall report the field as a
   manual action naming the file and the field, write nothing, and
   exit with code 1.
2. PK-MIG-013 with `cli@v1` PK-CLI-012, PK-CLI-013 and plan-review
   finding 4: a v0 source file shall be deleted only when its current
   bytes are the bytes from which its converted item or its copy was
   produced; the plan shall bind those bytes. A source whose bytes
   changed after it was read, committed or not, shall stop the run
   before its delete (or before any write) with `cli.plan-stale`.
3. Section 10 (documentation of observed behavior): the migration
   reference shall state which v1 supplement members a decision
   record, a process definition, and a skill need for the converted
   item to validate, including `applicability` unless valid labels
   are copied, `deciders`, and `dependencies`, with one supplement
   example; the dev note's burden list shall match the observed
   manual actions and shall not claim that one dry run lists every
   manual action.
4. `cli@v1` PK-CLI-029: a SIGINT or SIGTERM that arrives at any time
   after the confirmation prompt is shown shall end the prompt and
   the command as an interruption, without a second signal.
5. PK-MIG-019, `cli@v1` PK-CLI-052: a target whose parent path holds
   an existing non-directory entry or a nested repository shall be
   reported before confirmation (also with `--dry-run=server`) as a
   manual action on the source, not found while writing.
6. Diagnostics: an unmerged index entry and a provenance marker that
   is no regular file shall be reported with a code and message that
   name the cause.
7. PK-MIG-007: the annotation limits shall come from the `ontology@v1`
   definition rather than from constants of the adapter.
8. Section 10: link the phase evidence in the roadmap at phase close.

Re-verification after correction: repeat the reproductions of F-01,
F-02, F-04, F-05, the golden-corpus run, the data-safety probes, and
the dry-run byte comparison.

## Correction note (PK1-P8)

Added on 2026-11-12 under PK1-P8 plan review finding 6 (row 7 of "Owner
decisions missing from the list"). The first observation called a choice
of the integration owner an "owner decision". The product owner has not
decided OD-11 (outcome `refused` with non-empty `changes`). Until the
owner answers, it is an interim reading of the integration owner. Only
the wording was corrected; nothing else in this record was changed.
