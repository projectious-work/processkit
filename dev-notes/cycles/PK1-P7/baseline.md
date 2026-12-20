# PK1-P7 — baseline

Step 0 of the spec-driven development cycle
(`.standards/spec-driven-development-cycle.md`). Companion files:
[`traceability.md`](traceability.md) (requirement inventory) and
[`plan.md`](plan.md) (implementation plan). Status: draft for the plan
review of §4. Nothing here changes a specification.

State of the code on 2026-11-11: `/workspace` is on branch
`feat/pk1-p2-cli` at `9c84ec0c`. PK1-P1 to PK1-P4 are implemented on
branch `feat/pk1-p4-inheritance-impl` at `88a69fca` (core, CLI, write
pipeline, stdio MCP, inheritance); this baseline was written against
that code, read-only. PK1-P5 (shared server) is planned, not
implemented. PK1-P6 has no cycle notes. The assumptions to re-check
when the phase branch is cut are in `plan.md` section 3.

## 1. Frozen specification versions

Frozen in #212 (`status = "frozen"`, `FREEZE.sha256`, tag
`spec/v0-migration/v1`).

| Version | Role in this cycle |
|---|---|
| `v0-migration@v1` | contract, whole: 27 PK-MIG and 5 PK-COMPAT requirements, `interfaces.yaml`, 10 journeys, 2 schemas |
| `cli@v1` | consumed, with three handed-over halves: PK-CLI-004, PK-CLI-034, PK-CLI-052 (`migrate` clauses), and the `migrate` command entry |
| `repository-storage@v1` | consumed: writing, committed-target check, change shape, locations, serialization, front matter, YAML subset |
| `content-kinds@v1` | consumed: schemas and rules of DecisionRecord, Skill, ProcessSpecification |
| `ontology@v1` | consumed: item envelope, labels and annotations (PK-MODEL-012, -013, -015, -075) |
| `security@v1` | consumed: parser limits, containment, content is data |

Freeze check, run before wave 0 and at every integration checkpoint:

```sh
for s in v0-migration cli repository-storage content-kinds ontology \
    security inheritance mcp-context-serving access-control; do
  (cd spec/$s/v1 && sha256sum -c FREEZE.sha256 --quiet) || echo "DRIFT $s"
done
```

Result on 2026-11-11 at `9c84ec0c`: `v0-migration`, `cli`,
`repository-storage`, `content-kinds`, `ontology`, and `security`
checked, no drift. The other three were not checked in this session.

## 2. Scope

In scope:

- `processkit migrate --from v0`: provenance check, recognition of v0
  sources, field mapping, v1 supplement, annotations for unmapped and
  unknown fields, validation of converted items, target conflicts,
  leftovers, blocking manual actions, the reviewed plan with creates,
  replaces, and deletes, confirmation in every case, the three
  `--dry-run` modes, the committed-target check without backup or
  bypass, write order, removal of emptied directories, the per-run
  preservation report, `migration.nothing-to-migrate`,
  `migration.unsupported-v0-release`, idempotence of a second run, and
  v0 history left byte-identical.
- `processkit migrate` without `--from`: content API version rewrite
  as the specification defines it. v1 has one content API version, so
  the observable result is always `migration.nothing-to-migrate`.
- Golden corpora at `tests/golden/v0-migration/<corpus>/`, six
  corpora, authored by the implementation track (E-03).
- PK-COMPAT rules observable now: the five contract fields of
  `processkit version` (PK-COMPAT-001) and no silent reinterpretation
  of stored content (PK-COMPAT-003, rewrite half of PK-COMPAT-004).

Out of scope:

| Later phase | Owns | This cycle leaves |
|---|---|---|
| PK1-P8 | release evidence; PK-COMPAT-002, PK-COMPAT-005, and the release-notes half of PK-COMPAT-004 (contract comparison with the previous release, section `Breaking changes`); platform matrix | the rewrite seam of `migrate`, a reference page that states the classification rules |
| PK1-P9 | journeys from exact candidate artifacts | corpora and in-process corpus tests |
| — | conversion of v0 logs, events, work items, memory, and every other v0 kind | never (PK-MIG-002, decision C1) |

### Hand-off received

| ID | From | Part handed over |
|---|---|---|
| PK-CLI-004 | PK1-P2 `traceability.md` row; PK1-P4 `plan-amendments.md` | plan and `--dry-run` of `migrate` |
| PK-CLI-052 | same | the three dry-run modes of `migrate` |
| PK-CLI-034 | PK1-P2 `traceability.md` row | "`migrate` always requires confirmation, except with nothing to migrate" |
| `migrate` command entry (`cli@v1` `interfaces.yaml` `commands`) | PK1-P2 baseline ("grammar parsed; answers not available") | handler, `needs_root`, result data, text output |

The grammar (`--from` with the only value `v0`,
`cli.invalid-option-value`) exists in the P2 parser and stays.

## 3. Applicable files

`spec/v0-migration/v1/`:

| File | Use |
|---|---|
| `requirements.md` | 32 normative requirements; all are rows of `traceability.md` |
| `interfaces.yaml` | `commands`, `migrate_steps`, `apply_precondition`, `v0_sources`, `targets`, `name_from_id`, `field_mapping`, `supplement`, `preservation`, `manual_actions`, `result`, `without_from`, `errors`, `verification`, `compatibility`; `open: []` |
| `journeys.md` | journeys 1 to 10; "Verified by component tests only": PK-COMPAT-002, -004, -005, PK-COMPAT-003 (schema half), PK-MIG-007 (adapter half), PK-MIG-013 (write order) |
| `schemas/migrate-result.schema.json` | `data` of `migrate -o json` |
| `schemas/v0-supplement.schema.json` | the v1 supplement in a v0 source |
| `overview.md` | non-normative; read for contradiction |

Journeys, all whole (run by the acceptance track only): mig/J1
(analyse and plan), mig/J2 (convert three corpora, idempotence), mig/J3
(history untouched), mig/J4 (uncommitted target), mig/J5 (unknown
fields), mig/J6 (manual actions), mig/J7 (version contracts), mig/J8
(every corpus), mig/J9 (unsupported release, `--from v1`, no
`processkit.toml`, content-api mode), mig/J10 (leftovers).

### Consumed contracts of other frozen versions

| Consumed | From | Needed for |
|---|---|---|
| PK-CLI-006, -008, -012, -013, -014, -028, -029, -031, -033, -035, -036; `writing_commands.order_of_steps`; `plans`; `schemas/plan.schema.json`, `diagnostic.schema.json`, `result-envelope.schema.json`, `version.schema.json`; PK-OUT-005, -006, -007, -010 | `cli@v1` | plan binding, staleness, confirmation, streams, envelope, exit codes, version report |
| PK-STORE-020 to -022, -045, -046, -049, -051, -052, -054, -055 to -059, -061, -031, -040; `kind_locations`; `formats.markdown-front-matter.yaml_subset`; `serialization_written_by_processkit`; `writes`; `fields.apiVersion.never_assigned`; `schemas/file-change.schema.json` | `repository-storage@v1` | targets, serialization, YAML subset, write rules, the delete action |
| `decision-record`, `skill`, `process-specification`, `content-common`, `resource-metadata` schemas; reference and kind rules (PK-DEC-006, PK-SKILL-012) | `content-kinds@v1` | validation of converted items (PK-MIG-018) |
| PK-MODEL-012, -013, -015, -075 | `ontology@v1` | annotation limits, key prefix |
| PK-SEC-001, -003, -004, -021, -022; `limits` | `security@v1` | bounded parsing of v0 input, no execution of content |

### v0 source formats (evidence, read-only)

| Source | Where | Note |
|---|---|---|
| `decisionrecord.yaml` | `src/context/schemas/` on the working branch | `additionalProperties: true`; 12 properties |
| `artifact.yaml` | `src/context/schemas/` | `known_kinds` includes `process-definition`; 17 properties |
| `process.yaml` | **not on the working branch**; `git show v0.24.0:src/context/schemas/process.yaml` and `v0.8.0:context/schemas/process.yaml` | N-21 |
| skill `FORMAT.md` | `src/context/skills/FORMAT.md` | `metadata.processkit` fields |
| samples | `archive/processkit-install-20261101/context/` (v0.28.4 install, 1781 tracked files outside `templates/`); tags `v0.8.0`, `v0.24.0`, `v0.28.8` | models for the corpora |
| `tests/fixtures/migration-v0-project/` | one LogEntry, one Scope with an unknown field | earlier fixture; not a corpus |

Tags in the supported range: `v0.8.0`, `v0.10.0` to `v0.28.8` (67
tags; `v0.9.0` does not exist).

## 4. Governing decisions and standards

- Product decisions `docs/v1/decisions.md`: C1 (context, not memory:
  history is not converted; Git is the recovery mechanism), C2 (the
  ontology is the definition language), C3 (decision records stay).
  Owner decision #213 finding 4 (committed-target check, no backup, no
  bypass). Owner decision 2026-11-11 (#212), CLI style B.
- Architecture `docs/v1/architecture.md`: PK-ARCH-002 (v0 code is not
  copied; retained behavior first becomes a requirement or a black-box
  fixture; the v0 converter is a compatibility adapter), PK-ARCH-010,
  PK-ARCH-011 (ports), PK-ARCH-012, PK-ARCH-013 (one source of truth,
  drift check), PK-ARCH-014.
- Verification `docs/v1/verification-and-release.md`: PK-TEST-001,
  PK-TEST-007 (traversal, link escape, oversized and malformed input),
  PK-TEST-008 (synthetic data, temporary repositories, no ambient
  credentials).
- Company standards v2.2.0, binding: spec-driven development cycle;
  software architecture and code design (ports and adapters);
  security and software supply chain (untrusted input, paths, fail
  closed); compatibility and machine interfaces (change
  classification, the basis of PK-COMPAT-004 and -005); application
  output, logging, and evidence; command-line interface design;
  software verification and release engineering; product roadmap and
  development evidence; agent execution budget (at most three
  sub-agents at once, both tracks).
- Cycle rules carried from PK1-P2 to PK1-P5: the primary session is
  integration owner; the implementation track never reads, lists, or
  runs `tests/acceptance` (only `tests/acceptance/conftest.py` was read
  for this baseline).

### User-facing behavior

The command, its options, the result data, and the codes are fixed by
the frozen versions. `migrate` extends the existing writing-command
model (plan, review, confirm), so one alternative is drawn. The text
layout is not a contract (`interfaces.yaml` `result.text_output`).

Chosen (A), grouped by item, shown with the plan before any prompt:

```text
Migration from v0 (release v0.28.8):
  convert DecisionRecord DEC-20260409_2102-GrandGlade-no-state
       -> DecisionRecord/dec-20260409-2102-grandglade-no-state
  convert Skill SKILL-decision-record -> Skill/decision-record
  blocked Process PROC-bug-fix (4 manual actions)
Untouched v0 items: LogEntry 841, Note 20, WorkItem 160
Plan for migrate in /repo:
  create context/decisions/dec-20260409-2102-grandglade-no-state.md
  delete context/decisions/DEC-20260409_2102-GrandGlade-no-state.md
```

Alternative (B): only the flat file plan of the other writing commands
(`<action> <path>` lines) and the diagnostics. It is shorter and equal
to `apply`, but the reviewer cannot see which v0 item became which v1
item, nor that history was counted and left alone. A wins for a
one-time, high-stakes command; B stays the fallback form of the plan
lines inside A.

- When `processkit migrate --from v0` computes a plan in text mode,
  the CLI shall print one line per recognized source with its v0 kind,
  its v0 id, and its target or its number of manual actions, then the
  untouched counts, then the plan lines, before any prompt.
- When a manual action is open, the CLI shall print every manual
  action with its file and fix on standard error and shall not prompt.

## 5. Ambiguities and contradictions

Reading rule: schemas, then numbered requirements, then journeys and
interface prose. "Essential" means the two tracks cannot settle the
contract without a decision, or the interim reading changes the exit
code on real v0 repositories. Every item states the interim reading
the plan uses. References without a version are to `v0-migration@v1`;
`if:` means `interfaces.yaml`.

### Essential

**E-01 — A converted skill is a v0 source again.** `if:
v0_sources.converted` (skill): "a file named SKILL.md whose front
matter has a mapping metadata.processkit with a string id", directory
`context/skills/`. `if: targets.paths`: the converted Skill keeps a
"byte-identical copy of the v0 SKILL.md" at
`<content>/skills/<name>/SKILL.md`. With the content directory
`context` (every journey), the copy matches the source rule on the
next run. Then `skill.json` "exists and is not a source file of the
plan" and PK-MIG-019 makes it `migration.target-conflict` (exit 1).
Against this: journey 2 step 6 ("reports
`migration.nothing-to-migrate`, writes no file, and exits with code
0") and PK-MIG-023. A v0.8 flat skill has the same path before and
after, so the defect is not limited to second runs.
Interim reading (journey and PK-MIG-023 are the only statements about
the second run; `repository-storage@v1` PK-STORE-054 makes a directory
with `skill.json` a v1 Skill): a `SKILL.md` whose directory holds a
file `skill.json` is a file of a v1 Skill. It is not a v0 source. No
file of that directory is a v0 item, is counted in `untouched`, or is
a leftover. Proposed change: `v0-migration@v2` adds this to the skill
match rule. Reach: `core/migration/recognize.py` (WP7-04), journeys 2
and 8, every corpus.

**E-02 — Which files are examined, and what "below a v0 directory"
decides.** PK-MIG-010 recognizes a source "by the fields of its front
matter, as listed in `interfaces.yaml` (`v0_sources`)". The list gives
each converted type a `match` and a `v0_directory`. It does not say
whether the directory is part of the match. `if:
v0_sources.read_rules.front_matter` makes every file whose first line
is `---` a candidate, whatever its extension. PK-MIG-011 turns
unreadable front matter "of a file below a v0 directory of a converted
type" into a blocking manual action. Three consequences on the retired
v0.28.4 install (measured, `archive/processkit-install-20261101`):

- `context/skills/processkit/binding-management/assets/binding.yaml`
  starts with `---` and has no closing line. Read literally, it blocks
  every migration of that repository.
- 17 more `.yaml` files below `context/skills/` have a closed `---`
  block; skill asset templates can carry `kind: DecisionRecord` and a
  `metadata.id`. Without the directory in the match, such a template
  is a decision record source and a skill file at once.
- 7 `.yaml` files in `context/schemas/` start with `---` without a
  closing line: 7 `migration.unreadable-file` warnings, and those
  Schema items are missing from `untouched`.

Interim reading: (a) a source of a converted type matches the
front-matter rule and lies below the `v0_directory` of that type, at
any depth; a matching file elsewhere below `context/` is an untouched
v0 item of its kind. (b) Skills are recognized first, in path order.
Every tracked regular file in and below a skill directory is a file of
that skill; its front matter is never read, so it cannot be a source,
an untouched item, or unreadable. (c) Every other candidate is read.
If its front matter cannot be read, the code is
`migration.unreadable-source` when the file lies below one of the four
v0 directories, else `migration.unreadable-file`. (c) is the literal
PK-MIG-011; (a) and (b) follow the catalog that PK-MIG-010 names. The
`context/schemas/` warnings stay (literal). Proposed change:
`v0-migration@v2` states the directory as part of the match, limits
candidates to `.md` files, and exempts skill files. Reach: WP7-04;
`data.untouched` of every journey; the exit code on real repositories.

**E-03 — The golden corpora are the oracle and are written by the
track they judge.** PK-MIG-025 and `if: verification.golden_corpora`
fix the location, layout, corpus names, and content classes. The
journeys name content that only the corpus author can choose: journey
3 ("an untracked note below `context/notes/private/` and an unreadable
log file"), journey 5 (`spec.related`), journey 6 (five cases),
journey 10 (`context/skills/_lib/processkit/__init__.py`,
`context/skills/INDEX.md`), journey 1 (`source.v0Release` `v0.28.8`,
`untouched` entries for `LogEntry`, `Note`, `WorkItem`). Journey 8
compares the run with `expected/` and `expected-diagnostics.json`. The
cycle standard keeps the acceptance track independent of the
implementation; a golden tree produced by the converter proves
nothing. Open points the specification leaves:

- who writes the corpora (this cycle: the implementation track);
- whether `expected/` holds untracked files and `.gitignore`;
- how `input/` carries an untracked file when the test commits the
  whole tree (`tests/acceptance/conftest.py` `commit_all` runs
  `git add -A`);
- which diagnostics `expected-diagnostics.json` lists.

Interim reading: the implementation track writes the corpora in wave 1
by hand from `field_mapping`, before the converter exists (WP7-03),
and never regenerates `expected/` from converter output. `plan.md`
section 7 is the corpus contract (file names, cases). `input/` of
`v0.28-v2` holds a `.gitignore` with `context/**/private/`, so
`git add -A` leaves the note untracked and ignored; in the processkit
repository that file is added with `git add -f`. `expected/` is the
complete working tree after apply without `.git/`, including
untracked files and `.gitignore`; comparison is by path and bytes, not
by mode. `expected-diagnostics.json` lists every diagnostic of the
envelope of `migrate --from v0 --yes -o json`, also warnings. The
integration owner reviews the corpora at checkpoint C1 and hands them
to the acceptance track as fixed data; acceptance tests find files by
front matter, and by name only where a journey states the name.
Proposed change: `v0-migration@v2` moves the corpora into the
specification as fixtures. Reach: WP7-03, WP7-10, journeys 1 to 6, 8,
9, 10.

**E-04 — Which members get an entry in `fields`.** The schema
describes `fields` as "one entry per source field and target" with
`source` "JSON pointer into the v0 front matter, 'body' ..., or a path
relative to the skill directory". Journey 8 step 2 collects "every
member of the front matter root, of `metadata`, of `spec`, and of
`metadata.processkit`" and requires an entry for each. The root
members `metadata` and `spec` are themselves members of the root, but
`field_mapping` has no row for them ("a deeper value travels with its
member"). `field_mapping` also has rows with `source: none` (fixed and
supplement-only targets), and the schema requires `source` to be a
string. An acceptance test that looks up `/metadata` fails against an
implementation that reports only `/metadata/id`.
Interim reading (`field_mapping` rows and its header comment): a
member that is a mapping and is expanded has no entry of its own; its
members have. Expanded are the root member `metadata`, the root member
`spec` (not for skills), and `metadata.processkit` (skills). If such a
member is not a mapping, it gets its own entry by the "any other
member" row. A row with `source: none` produces no entry. `body` has
an entry for every Markdown source, also when the body is empty. A
skill has one `kept` entry per file with the file's path relative to
the skill directory as `source`, besides the pointer entries of
`SKILL.md`. Entries are unique by (`source`, `target`); a `null`
target sorts first. Reach: `core/migration/report.py` (WP7-08),
journeys 1, 5, 8.

### Not essential (default stated)

**N-01 — Validation context and cascades.** PK-MIG-018: validate "as
`processkit validate` would validate it after the plan is applied".
The plan omits blocked items, and whether an item is blocked depends
on validation. Journey 6 lists only `migration.invalid-supplement` for
the decision record with the bad supplement, although that record also
lacks `triggers`. Default: an item that already has a manual action
from recognition, supplement, preservation, or target conflict is not
validated ("before processkit plans to write a converted item"). All
remaining items are validated once, together, against the repository
with every one of their targets laid over it and every one of their
sources hidden. No second pass runs. An item whose reference names a
blocked item therefore fails validation. The corpora avoid such
references between blocked and convertible items.

**N-02 — What a leftover is.** PK-MIG-027 and `if: targets.leftovers`:
"a file that the plan leaves in place at a declared location of a v1
kind". Read literally, every valid v1 item is a leftover on the second
run. Default: a leftover is a tracked file below `context/` (outside
`context/templates/`) that lies below a declared location directory of
the content directory, that the plan does not create, replace, delete,
or keep as a target, that is not a file of a recognized source or an
unreadable source, and that is not a file of a v1 item. A v1 item is
an item of the repository after the plan whose document declares a
supported `apiVersion` and has no string `metadata.id`. Leftovers are
reported in every run of mode `v0` that passes the provenance check.

**N-03 — A target that replaces a source file.** PK-MIG-019: conflict
when "a target path exists and the plan does not delete or keep it as
a source file". `if: targets.conflicts`: "exists and is not a source
file of the plan". `if: apply_precondition` expects "every existing
file it replaces". Default: a target path that equals a source path of
a convertible item with different content is one plan entry `replace`
and no conflict; equal content is not listed (PK-MIG-013). A source
file of a blocked item is not a source file of the plan.

**N-04 — Inputs a migration plan binds (PK-CLI-012, PK-CLI-013).**
Default: `processkit.toml`, `processkit.lock`, the provenance marker
(null digest when absent), every file of every recognized source,
every file the validation of N-01 read, and every target path. Files
that were only inspected and left alone (history) are not bound: they
change `data.untouched`, not the plan.

**N-05 — Provenance marker edge cases (PK-MIG-009).** The marker is
read from the working tree if it is a regular file, tracked or not
("exists"). A value is supported when it matches `^v0\.N\.N$` and lies
in the range by SemVer precedence (`v0.9.0` is in the range). Any
other string is "another release". `data.source.v0Release` carries the
value when it matches the schema pattern, else `null`. A missing key
or a value that is not a string counts as an absent marker. A marker
that cannot be parsed, is not valid UTF-8, or exceeds the size limit
is reported with the reader's existing code
(`security.malformed-input`, `storage.invalid-encoding`,
`security.limit-exceeded`) as an error; nothing is mapped or written.
On `migration.unsupported-v0-release`, `data` is present with empty
`items` and `untouched`, and no plan is computed.

**N-06 — When there is "nothing to migrate" (PK-MIG-023).** Default:
no recognized source and no manual action. Warnings and untouched
items do not prevent it. The envelope carries an empty plan
(`changes: []`, `confirmationRequired: false`).

**N-07 — Steps with an open manual action.** `if: migrate_steps` 6 to
8 and PK-MIG-021 against `cli@v1` `writing_commands.order_of_steps`
(plan, check, then stop). Default, following `migrate_steps`: the plan
of the convertible items is always printed and carried in `plan`. With
`--dry-run=client` the committed-target check runs on that plan at
severity `warning`. With `--dry-run=server` or a real run and an open
manual action, the command stops before the committed-target check;
`storage.target-not-committed` is not reported; exit code 1.

**N-08 — A source with several mapping rows.** `/spec/title` maps to
`/spec/title` and `/spec/summary`. `if: field_mapping` header: a field
"whose v1 field the supplement sets, is annotated instead of mapped".
Default: a source is annotated only when none of its rows carried its
value (PK-MIG-016: "whose value is not carried into a v1 field"). A
row whose target the supplement sets has no entry.

**N-09 — When a rule "does not apply to the type or shape"
(PK-MIG-014).** Defaults, each leaving the v1 field unset and the
source annotated:

- `decided_at`: applies only to a string that matches the RFC 3339
  `date-time` grammar with `T` or `t`; a space separator does not
  match.
- `alternatives`: applies only when every entry is a mapping with
  exactly the string members `option` and `rejected_because`.
- `consequences`: an empty list does not apply; `null` leaves the
  field unset and is annotated as `null`.
- `state`, `title`, `context`, `decision`, `version`, `name`: "copied"
  copies any value; validation rejects a wrong one.
- "White space" is U+0020, U+0009, U+000A, U+000D. An "empty line" has
  no character.

**N-10 — A source without `apiVersion`.** PK-MIG-011 names a source
that "declares an `apiVersion` other than" the two allowed. Default:
an absent or non-string `apiVersion` is also
`migration.unsupported-source`.

**N-11 — Executable bit of moved skill files.** `if: targets.paths`
requires a byte-identical copy. `repository-storage@v1`
`writes.per_file.permissions.create` gives new files default
permissions. Default: follow `repository-storage@v1`; a moved script
loses its executable bit, and `git diff` shows the mode change.
Recorded as risk R-06 with a proposed change (`repository-storage@v2`:
a copy keeps the mode of its source).

**N-12 — End of a converted Markdown file.** The body rules copy the
body; `processkit format` requires exactly one final LF. Default: the
body is written as mapped, without normalization. Corpus bodies end
with one LF, so both readings agree there.

**N-13 — `untouched`.** Default: counted are tracked files outside
skill directories whose front matter is readable and has a string
`metadata.id` and a non-empty string `kind`, and which are not
sources. Blocked sources are `items`, not untouched.

**N-14 — Items without a usable name.** An unreadable source has no
`items` entry (the schema requires `sourceId`). When the v1 name is
missing or invalid, `targetName` is the derived string or `null`,
`targetPaths` is empty, no path is built from the name, and the manual
action is `migration.converted-item-invalid` with `constraint`
`content-kinds.invalid-name` or `ontology.missing-field` and pointer
`/metadata/name`.

**N-15 — `content-api` mode cannot report most kinds.** The `item`
schema limits `sourceKind` and `targetKind` to the migration kinds.
v1 never rewrites, so `items` is always empty. The rewrite seam is
exercised by component tests only (PK-COMPAT-003).

**N-16 — `migrate` without `--from` and invalid content.** `if:
without_from.unsupported_apiVersion` leaves the report to validation.
Default: the command reads only each item's `apiVersion`, reports no
validation diagnostic, and exits 0.

**N-17 — Removing emptied directories (PK-MIG-013).** Default: after
the last delete, each directory below `context/` that contained a
deleted file is removed if empty, deepest first, then its parents up
to and excluding `context/`. Directories that were empty before stay.
A failed removal is `storage.write-failed` for the directory
(category `environment`); `changes` keeps the files changed.

**N-18 — Annotation keys and limits (PK-MIG-017).** Pointers use RFC
6901 escaping. The only possible key collision is a root member
`body` against the Markdown body. Lengths are counted in Unicode code
points. A string value is annotated as its JSON string, with quotes.

**N-19 — Size limits.** Every read uses `limits.file-bytes`. A source
or skill file above it cannot be read: unreadable front matter for a
candidate; for a kept skill file `migration.converted-item-invalid`
with `constraint` `security.limit-exceeded`.

**N-20 — Odd tracked entries.** Symbolic links, submodule entries, and
paths that are not valid UTF-8 below `context/` are not read as v0
content and stay untouched. A link inside a skill directory is
`migration.unsupported-source` (`if: errors.owned`).

**N-21 — The v0 schemas are not all in the working tree.** PK-MIG-026
and `if: verification.preservation_report.check` require a row for
"every field of the v0 schemas of the supported releases".
`process.yaml` exists only at tags up to `v0.24.0`. Default: a
committed inventory fixture, produced once from the tags by a script
and recorded with tag names and blob IDs, is the test input.

**N-22 — Artifact fields.** `field_mapping` covers 13 of the 17
`artifact.yaml` properties only through "any other member". Default:
that row counts as their row.

**N-23 — `name` in a Skill supplement.** The supplement schema allows
`name` for every source; its description and `if: supplement.members`
forbid it for a Skill. Default: `migration.invalid-supplement`.

**N-24 — Nested `SKILL.md`.** Default: skill directories are taken in
path order; a `SKILL.md` inside a recognized skill directory is a file
of that skill.

**N-25 — Root without Git.** `git ls-files` fails. Default: the
existing `storage.not-a-working-copy`; nothing is read as v0 content.

## 6. Blockers

E-01 to E-04 are essential; under the cycle standard they stop plan
approval (§5) until the owner decides or accepts the interim readings
as the contract. Reach: E-01 and E-02 recognition (WP7-04) and every
journey with a second run or a real repository; E-03 the corpora
(WP7-03) and nine journeys; E-04 the result data (WP7-08) and
journeys 1, 5, 8. Wave 0 and WP7-02 do not depend on them.

Dependency blockers:

- `roadmap.yaml` lists PK1-P6 as the dependency of PK1-P7. This plan
  needs only the PK1-P4 code. The owner confirms the starting branch;
  WP7-01 starts with the landing check of `plan.md` section 3.
- No new runtime dependency.

## 7. Evidence required for completion

1. `traceability.md` complete: every in-scope row has a passing test
   or a recorded inspection; both deferred rows are accepted by the
   owner.
2. The gate of `plan.md` section 6 green: `ruff`, `pytest`,
   `tools/generate.py --check`, the freeze check, `uv lock --check`.
3. Acceptance suite, run by the integration owner only, green for
   mig/J1 to mig/J10 without skips.
4. Corpus proof: each of the six corpora, copied into a temporary Git
   repository and committed, yields exactly its `expected/` tree and
   its `expected-diagnostics.json`; the `expected/` trees were written
   before the converter (commit order shows it).
5. Preservation proof: every member of every corpus source has an
   entry in `data.items[].fields`; every field of the v0 schema
   inventory has a row in the mapping table; the table equals
   `interfaces.yaml` `field_mapping` row by row.
6. No-write proof: with a file system that records writes, analysis,
   planning, every dry-run mode, every refusal, and every run with an
   open manual action perform zero write, delete, or directory
   operations; no file named like a backup or a temporary file exists
   afterwards.
7. History proof: for every corpus and every run mode, the digest of
   every file that is not a plan target is equal before and after;
   Git index, `HEAD`, and refs are unchanged.
8. Idempotence proof: a second run after apply reports
   `migration.nothing-to-migrate`, exit 0, empty `items`.
9. Determinism proof: two runs on equal input give byte-identical
   envelopes.
10. Write-order proof (PK-MIG-013): an injected failure after the
    first created file leaves every source file in place.
11. Architecture test: only `core/operations/migrate.py` imports
    `core.migration`; `core.migration` imports only ports, kernel,
    text, paths, and ontology; no file-removing call outside the
    write pipeline.
12. PK-COMPAT-003 component test with a synthetic second content API
    version.
13. Independent conformance review (§8), two rounds at most.
14. Development note `dev-notes/PK1-P7-v0-migration.md` with the
    landing check and the defaults applied; `README.md`,
    `docs/reference/migration.md`, `CHANGELOG.md` updated;
    `roadmap.yaml` changes only with owner approval.
