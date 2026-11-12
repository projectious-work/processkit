# PK1-P7 — implementation plan

Step 2 and 3 of the spec-driven development cycle. Baseline:
[`baseline.md`](baseline.md) (E-01 to E-04, N-01 to N-25). Inventory:
[`traceability.md`](traceability.md) (35 rows). Status: draft for the
plan review of §4. This plan describes product code; it contains none.
Paths without a prefix are below `src/processkit/`.

## 1. Result in one paragraph

After this cycle `processkit migrate --from v0` reads the Git-tracked
v0 files below `context/`, converts decision records, skills, and
process definitions by one data table, preserves every other value as
an annotation or stops with a manual action, validates the converted
items as `processkit validate` will see them, shows the plan, and
applies it only after confirmation and the committed-target check,
writing before deleting. `processkit migrate` without `--from` reports
that nothing needs a rewrite. Six hand-written golden corpora prove
the conversion. The v0 logic lives in one package that nothing else
imports.

## 2. Decisions

| # | Decision | Why |
|---|---|---|
| D-01 | No new dependency | YAML subset, JSON writer, RFC 8785, TOML reader, schema store exist in the P1 to P4 code |
| D-02 | The field mapping is data: `ontology/source/v0-mapping.json`, generated into `_data/` and into `docs/reference/migration.md`; the generator fails when the table differs from the frozen `field_mapping` | PK-ARCH-013, PK-MIG-026; the frozen rules are prose, so code needs a machine form, and the drift check ties both |
| D-03 | Transformations are a closed set of named pure functions; the table names one per row | PK-MIG-014 ("only by the rules"), PK-MIG-006 (no guessing) |
| D-04 | Deletes go through the existing write pipeline as a third action; no second writer | invariant I-11 of PK1-P2, PK-STORE-057 |
| D-05 | Converted items are validated by the existing engine over a read-only overlay with planned files added and deleted sources hidden | PK-MIG-018; PK-MIG-007 (no v1 rule in the adapter) |
| D-06 | The v0 reader has its own decoding and front-matter split and reuses only the YAML subset parser and the limits | `v0_sources.read_rules` differs from the v1 text rules (CR LF accepted, only `---`) |
| D-07 | Corpora are written by hand before the converter (baseline E-03) | a golden tree made by the converter proves nothing |
| D-08 | Format detection per v0 release is evidence, not a switch: the reader accepts the union of the three formats | PK-MIG-010 recognizes by front matter; the marker is optional |

## 3. Assumptions to re-check when the code lands

Checked against `feat/pk1-p4-inheritance-impl` at `88a69fca`. WP7-01
repeats the check on the phase branch and records differences.

| # | Assumption | Evidence at `88a69fca` | If different |
|---|---|---|---|
| A7-01 | `build_plan` makes only `create` and `replace` from a path-to-bytes map; `FileChange.action` is a string | `core/writes/plan.py` | adapt WP7-02 |
| A7-02 | `execute` runs: present, containment, committed-target check for every change that is not `create`, stop for `client`, checks, stop for `server`, confirm, staleness, check again, write in `plan.changes` order | `core/writes/pipeline.py` | adapt WP7-02 |
| A7-03 | `FileSystem` has no removing method; `write_atomic` is the only writer; `ReadOnlyFileSystem` (`core/serving/snapshot.py`) and `OverlayFS` (`core/writes/overlay.py`) wrap it; `OverlayFS` cannot hide a path | `core/ports.py` | adapt WP7-01, WP7-02 |
| A7-04 | `GitReader` has `toplevel`, `head_commit`, `status`; nothing lists tracked files; `GitCli` runs without a shell, with a 60 s limit | `core/ports.py`, `adapters/git_cli.py` | adapt WP7-01 |
| A7-05 | `validate_planned(ctx, contents)` validates the overlay and returns the diagnostics of items whose files are planned; `bound_inputs` binds `processkit.toml`, item files, and the lock | `core/operations/planned.py` | adapt WP7-07 |
| A7-06 | `migrate` is parsed: option `--from` with the only choice `v0`, `writing=True`, `needs_root=False`, `later_phase=True`; the dispatcher answers `cli.command-unavailable`; `release.json` lists it under `laterPhaseCommands`; a conformance test compares that list with the command table | `cli/table.py`, `cli/main.py`, `tests/unit/conformance/test_conformance.py` | adapt WP7-08 |
| A7-07 | The catalog has no `migration.*` code; it has `storage.target-not-committed`, `storage.write-failed`, `storage.not-a-working-copy`, `cli.plan-stale`, `cli.confirmation-required`, `content-kinds.invalid-name`, `ontology.missing-field`, `security.limit-exceeded`, `security.malformed-input` | `ontology/source/diagnostics.json` (146 codes) | adapt WP7-01 |
| A7-08 | Both `v0-migration` schemas are packaged; the envelope and plan schemas already list `migrate` | `_data/schemas/v0-migration/` | none |
| A7-09 | `parse_yaml(text, limits)` keeps timestamps as strings and raises `TextError` for the forbidden constructs; `decode_text` rejects CR; `join_json`, `dumps`, `canonical_bytes`, `parse_toml` exist | `core/text/`, `core/kernel/jcs.py` | adapt WP7-04 |
| A7-10 | The engine uses one schema per kind; `api_versions` only decides `storage.unsupported-api-version` | `core/validation/engine.py` | adapt WP7-09 |
| A7-11 | The loader reads every file with the kind's suffix in a flat location (so `context/decisions/INDEX.md` is an invalid item), ignores a `skills/` subdirectory without `skill.json`, and ignores files directly in `skills/` | `core/repository/loader.py` | re-derive baseline N-02 |
| A7-12 | A missing required field gives one diagnostic per field with the field's pointer | `core/validation/schemas.py` (`required`) | re-derive the `manual-actions` golden diagnostics |
| A7-13 | `version` reports the eight fields from `release.json` | `core/operations/version.py` | adapt WP7-09 |
| A7-14 | Tests live in `tests/unit/**` and `tests/fakes`; `pyproject.toml` `testpaths = ["tests/unit"]`; core layering is `CORE_ORDER` in `tests/unit/test_architecture.py` | worktree | if PK1-P5 added `tests/component` and `tests/conformance`, the corpus and proof tests move there |
| A7-15 | `Confirmer` has `present`, `note`, `confirm`; `lock` uses `note` for its summary | `core/ports.py`, `core/operations/lock.py` | adapt WP7-08 |
| A7-16 | `ruff` does not exclude `tests/golden`; no `.gitattributes` rule protects fixture bytes | `pyproject.toml` | adapt WP7-03 |
| A7-17 | Invariants are numbered to I-36 (P4) and I-49 (P5 plan) | cycle notes | renumber section 5 |
| A7-18 | PK1-P5 and PK1-P6 change none of the files of section 4.1 in a conflicting way | not checkable now | landing check decides |

## 4. Module design

### 4.1 Layers and files

```text
cli/table.py, cli/main.py, cli/render/text.py      adapter (changed)
core/operations/migrate.py                         use case (new)
core/migration/                                    v0 adapter (new)
  model.py       frozen data classes
  v0reader.py    bounded decoding, front-matter split, YAML subset
  release.py     provenance marker, supported range, format table
  recognize.py   skills, sources, untouched, unreadable
  transforms.py  closed set of named pure rules, name_from_id
  mapping.py     interpreter of the mapping table
  supplement.py  locate, check shape, apply
  preserve.py    annotations: key, value, limits, collisions
  targets.py     target paths, serialization, kept skill files
  planner.py     conflicts, manual actions, leftovers, plan content
  report.py      `data` of the envelope
  contentapi.py  mode without --from
core/writes/plan.py, pipeline.py, overlay.py       changed
core/validation/engine.py                          changed (4.14)
core/ports.py                                      changed (4.2)
adapters/fs_local.py, adapters/git_cli.py          changed
ontology/source/v0-mapping.json                    new source
ontology/source/diagnostics.json, release.json     changed
tools/gen/migration.py, tools/generate.py          new, changed
tools/v0_field_inventory.py                        new (run once)
tests/golden/v0-migration/<corpus>/                new
tests/fixtures/v0-schemas/field-inventory.json     new
```

Dependency rules, added to `tests/unit/test_architecture.py`:

- `core.migration` stands in `CORE_ORDER` after `config`. It imports
  only `core.ports`, `core.kernel`, `core.text`, `core.paths`, and
  `core.ontology`. It imports no validation, kind, repository,
  inheritance, serving, or write module.
- Only `core/operations/migrate.py` imports `core.migration`.
- Only `core/writes/pipeline.py` calls `write_atomic`, `remove_file`,
  or `remove_dir`.

`core.migration` is pure: it receives bytes, the tracked list, limits,
the kind table, and the catalog, and returns values. It never holds a
file system that can write.

### 4.2 Ports

| Port | Change | Adapter | Fake |
|---|---|---|---|
| `FileSystem` | new `remove_file(path)`: removes a regular file, never follows a link; new `remove_dir(path)`: removes an empty directory, `OSError` otherwise | `LocalFileSystem` (relative to a directory descriptor, like `write_atomic`) | `MemoryFS`; `ReadOnlyFileSystem` and `OverlayFS` raise |
| `GitReader` | new `tracked(root, prefix) -> tuple[TrackedFile, ...]`: index entries below `prefix` as (`path`, `mode`), sorted by path; `GitError` when the list cannot be read or an entry is unmerged | `GitCli`: `git ls-files -z --stage -- <prefix>` | `FakeGit` |

`TrackedFile.mode` distinguishes regular files, links, and submodule
entries. No port gains a method that changes Git state. No other port
changes. `OverlayFS` gains a set of hidden paths (not a port change).

### 4.3 v0 reader

Input: the bytes of one tracked file, read with `limits.file-bytes`.

1. More bytes than the limit, invalid UTF-8, or a byte order mark:
   unreadable.
2. Replace every CR LF by LF.
3. The file is a candidate when its first line is exactly `---`. The
   front matter ends at the next line that is exactly `---`; none:
   unreadable. The body is everything after that line.
4. Parse the front matter with `parse_yaml` and the effective limits.
   A `TextError`, or a result that is not a mapping: unreadable.

Output: `V0File(path, front, body)`, `NotCandidate`, or
`Unreadable(path, code, evidence)`. The reader never raises for file
content and never evaluates content. Skill files other than `SKILL.md`
are kept as raw bytes and not decoded.

### 4.4 Release marker and format detection

`release.check(marker_bytes | None)` returns the reported `v0Release`
and an optional diagnostic by baseline N-05. The supported range is
two version triples compared numerically.

`release.FORMATS` is the table of `v0_sources.supported_releases.formats`
(release range, item `apiVersion`, skill layout, process form).
`release.detect(sources)` names the format the observed sources fit,
or `mixed`. The result goes to a debug log record
(`migration.format-detected`) and to tests (each corpus is detected as
its format). No conversion step branches on it (D-08).

### 4.5 Recognition

Input: the tracked list below `context/`, a read function, and an
existence function for `skill.json`. Order (baseline E-01, E-02,
N-13, N-20, N-24):

1. Drop entries below `context/templates/`, links, submodule entries,
   paths that are not UTF-8, and entries without a file on disk.
2. Skills: every `SKILL.md` below `context/skills/`, in path order,
   not inside a skill directory found before. A directory that holds
   `skill.json` is a v1 Skill: all its tracked files leave the
   analysis. Otherwise read the file. Unreadable:
   `migration.unreadable-source`. A mapping `metadata.processkit` with
   a string `id`: a skill source; every tracked entry in and below the
   directory is its file; a link among them, or an `apiVersion`
   outside the allowed two: `migration.unsupported-source`.
3. Every remaining file: read. Not a candidate: untouched, silent.
   Unreadable: `migration.unreadable-source` below
   `context/decisions/`, `context/processes/`, `context/artifacts/`,
   or `context/skills/`, else `migration.unreadable-file`.
4. Readable `.md` file below the directory of its type that matches
   the rule of `v0_sources.converted`: a source; then the `apiVersion`
   check.
5. Any other readable file with a string `metadata.id` and a
   non-empty string `kind`: one count for `untouched[kind]`.

Output: sources (sorted by first path), untouched counts, diagnostics,
and the list of analysed paths for the leftover rule.

### 4.6 Mapping table and transforms

`ontology/source/v0-mapping.json`, one object per mapping
(`DecisionRecord`, `ProcessSpecification_from_Process`,
`ProcessSpecification_from_Artifact`, `Skill`):

```json
{"rows": [{"source": "/spec/decided_at", "treatment": "mapped",
           "target": "/spec/date", "transform": "date-prefix"}],
 "fixed": [{"target": "/apiVersion",
            "value": "processkit.projectious.work/v1"}],
 "supplementOnly": ["/spec/triggers"],
 "other": "annotated",
 "supplement": "/spec/v1"}
```

`tools/gen/migration.py` reads the frozen `field_mapping`, checks that
the rows of both agree in (`source`, `treatment`, `target`) and that
each frozen rule text has an entry in its rule-to-transform list, and
fails with `ontology.gen.drift` otherwise. It writes
`_data/v0-mapping.json` and the reference page.

Transforms (`transforms.py`), each `value -> Carried(value) | Skip`:
`const`, `copy`, `copy-string`, `strip`, `labels` (checked against the
`labels` subschema of `resource-metadata.schema.json`),
`date-prefix`, `nonempty-string-list`, `consequences`, `alternatives`,
`supersedes` (needs the id-to-name map of all sources),
`rationale-body`, `body-append`, `first-heading`, `name-from-id`,
`uses-to-dependencies`, `selects-mapping`. `Skip` leaves the v1 field
unset (PK-MIG-014). Shapes follow baseline N-09. No transform reads
anything but its argument and the id-to-name map.

`mapping.convert(source, table, names)` returns the v1 document
without annotations, the body, the set of carried sources, and the
field entries.

### 4.7 Supplement loader

`supplement.load(source, table)` takes the member the table names. If
present, it is validated against `v0-supplement.schema.json` through
the schema store; a `name` in a Skill supplement is rejected (N-23).
Failure: `migration.invalid-supplement` with the pointer of the
member; the item is blocked and not converted further. Success:
`name` replaces the derived name; each member of `spec` replaces the
derived field, and that row's source counts as not carried (N-08).
The member itself is reported with treatment `supplement`.

### 4.8 Preservation

`preserve.annotate(source, carried)` (not for skills): for every
member of the expanded mappings (baseline E-04) that is not carried
and not the supplement, the key
`v0.processkit.projectious.work/<pointer without leading />` and the
RFC 8785 text of the value; for an uncarried body the key
`v0.processkit.projectious.work/body` and the body text. Checks: key
at most 317 characters, value at most 4096, at most 64 annotations,
no key twice. Each violation is `migration.field-not-preservable`
with the file and the pointer of the field; the item is blocked. A
skill gets one `kept` entry per member and per file, no annotation.

### 4.9 Targets and serialization

`targets.place(converted, content_directory, kinds)`:

- The name must pass `is_name`; otherwise no path is built (N-14).
- DecisionRecord: `<content>/decisions/<name>.md` =
  `join_json(front, body)`.
- ProcessSpecification: `<content>/processes/<name>.json` =
  `dumps(document)`.
- Skill: `<content>/skills/<name>/skill.json` = `dumps(document)`;
  `SKILL.md` and every other skill file as raw bytes at the same
  relative path. Each relative path is normalized and must stay inside
  the skill directory.

Locations come from the kind table, not from literals in the adapter.

### 4.10 Planner

Pure functions over the converted items:

1. `conflicts`: two items with one target path (compared with the
   collision key of `core.paths`), or a target that exists and is not
   a source file of an unblocked item:
   `migration.target-conflict` for each source (N-03).
2. `candidates`: unblocked items with their target contents and the
   source paths to hide.
3. After the operation validated the candidates (4.12 step 5),
   `invalid_actions` turns each error diagnostic of a planned item
   into `migration.converted-item-invalid`: `file` the first source
   path, `pointer` and `constraint` from the validation diagnostic,
   `evidence` `{targetKind, targetPath}`.
4. `plan_content`: for the convertible items, the map of target bytes
   and the list of deletes = source paths that are no target path.
   Equal path and bytes are dropped by `build_plan`.
5. `leftovers`: baseline N-02, from the analysed paths, the location
   directories, the plan, and the set of v1 item files the operation
   passes in.

Status: `blocked` when a manual action names one of the item's source
paths, else `convertible`.

### 4.11 Write pipeline changes

- `build_plan` gains `deletes` and `cleanup` (a directory prefix).
  A delete of an existing file is `FileChange(path, "delete", digest,
  None)`. `changes` stay sorted by path, each path once; a path that
  is both written and deleted is written only.
- `execute` writes creates and replaces in path order, then deletes
  in path order, checking the interrupt and the containment before
  each. Then it removes emptied directories below `cleanup` (N-17).
  The change report is sorted by path.
- A new `present_only(plan, confirmer)` shows a plan that will not be
  applied (open manual action, N-07).
- `OverlayFS(base, files, hidden)`: a hidden path does not exist.
- The committed-target check needs no change: it already covers every
  change that is not `create`.

### 4.12 Operation and step order

`core/operations/migrate.py`, `run(ctx, MigrateRequest(from_version,
dry_run, yes))`. Steps 1 to 6 use `ReadOnlyFileSystem(ctx.fs)`.

1. Root and `processkit.toml` are selected by the CLI layer
   (`needs_root=True`). Without `--from`: 4.14.
2. `git.tracked(root, "context/")`; `GitError`:
   `storage.not-a-working-copy`.
3. Marker check. Unsupported: result with `data` (empty lists) and
   the diagnostic; stop.
4. Recognize, convert, supplement, annotate, place, conflicts.
5. Validate the candidates with `validate_planned` (contents added,
   sources hidden); derive manual actions; collect v1 item files;
   leftovers.
6. Build `data`. No source and no manual action:
   `migration.nothing-to-migrate`, empty plan, stop, exit 0.
7. `build_plan(operation="migrate", always_confirm=True, deletes,
   cleanup="context", inputs of N-04)`; show the item summary with
   `confirmer.note`.
8. `--dry-run=client`: `execute` in client mode (plan shown,
   committed-target warnings); stop.
9. Open manual action: `present_only`; stop; exit 1.
10. Otherwise `execute(plan, dry_run, yes)`: committed-target check,
    stop for `server`, confirmation, staleness, writes, deletes,
    directory cleanup.

The exit code and outcome come from the diagnostics by the existing
rule (I-04).

### 4.13 Result model

`model.py` (frozen): `TrackedFile`, `V0File`, `V0Source(type, kind,
id, paths, front, body, files)`, `FieldEntry(source, treatment,
target)`, `Converted(source, target_kind, target_name, target_paths,
contents, fields, actions)`, `Analysis(mode, v0_release, items,
untouched, diagnostics)`.

`report.data(analysis)` gives exactly the members of
`migrate-result.schema.json`: `items` sorted by first source path,
`fields` sorted by source then target (`null` first), `sourcePaths`
and `targetPaths` sorted, `untouched` sorted by kind. A unit test
validates every produced `data` against the schema.

### 4.14 Content API mode and compatibility

- `contentapi.plan(items, versions, rewriters)`: for each local item
  whose `apiVersion` is a supported version before the last one, apply
  the registered rewriters in order. v1 registers none and has one
  version, so the result is empty and the command reports
  `migration.nothing-to-migrate` with `mode` `content-api` (N-15,
  N-16). The command reads items through the loader and reports no
  validation diagnostic.
- Engine seam for PK-COMPAT-003: the schema of an item is looked up by
  (`kind`, declared `apiVersion`). The release table holds one entry
  per kind. A component test adds a synthetic second version (not
  `.../v2`, see `repository-storage@v1` `fields.apiVersion`) with a
  stricter schema and proves: an item that declares the first version
  is still judged by the first schema; after a registered rewrite runs
  through the pipeline, the file declares the second version and the
  change is in `plan` and `changes`.
- PK-COMPAT-001: tests only. The five fields exist, are non-empty,
  come from five separate keys of `release.json`, and appear in the
  text output.
- The reference page states the classification rules of
  `compatibility.change_classification` for PK1-P8.

### 4.15 CLI and text

`cli/table.py`: `migrate` loses `later_phase`, gets `needs_root=True`;
its summary names both modes. `release.json` drops `migrate` from
`laterPhaseCommands`. `cli/main.py` dispatches to the operation.
`cli/render/text.py`: nothing but the change lines after an apply; the
review lines of baseline section 4 go through `Confirmer.note`, so
they are on standard output with a dry run and on standard error
otherwise, like the plan. All text passes `plain()`.

### 4.16 Diagnostics

Ten codes are added to `ontology/source/diagnostics.json` exactly as
`errors.owned` lists them (severity, category, message, fix,
`nextAction` `fix-content`; scope `item` for manual actions, `file`
for the two file warnings, `repository` for the release error and the
info). Messages take only bounded facts (path, pointer, release).

## 5. Cross-cutting invariants

Numbered after the P5 plan; renumbered at landing if needed (A7-17).

**I-60 Analysis and planning never write.** Until `execute` starts,
the operation holds a read-only file system. Dry runs, refusals, and
runs with a manual action end with zero write, delete, and directory
calls.

**I-61 One write path.** Files are created, replaced, and deleted only
by `writes/pipeline.py`; I-11 now covers `remove_file` and
`remove_dir`. No backup or copy of a source is made anywhere.

**I-62 History is untouched.** A file that is not a plan target is
never opened for writing. Plan targets are only files of convertible
sources and their targets.

**I-63 Write before delete.** No delete starts before every create
and replace of the plan succeeded.

**I-64 Nothing guessed.** A v1 value comes from a table row, the
supplement, or a fixed value of the table. A transform that does not
apply returns `Skip`. No default is invented for a required v1 field.

**I-65 Nothing dropped.** For a decision record or process
definition, every member of the expanded mappings and the body is
carried, annotated, or the supplement; otherwise the item is blocked.
A test checks the three-way partition for every corpus source.

**I-66 Determinism.** Equal tracked files and configuration give
byte-identical `data`, `plan`, diagnostics, and written files. No
clock, no random value, no locale, no dictionary order, no file-system
order is an input; every list has a stated order.

**I-67 The adapter owns no v1 rule.** `core.migration` validates
nothing about v1 content except the name syntax needed to build a
path. Validity of a converted item is decided only by the engine.

**I-68 Paths are built only from checked parts.** A target path is
built from a name that passed `is_name` and from normalized relative
paths that stay inside the skill directory.

**I-69 Bounded input.** Every v0 byte is read under
`limits.file-bytes`; every parse uses the depth, collection, and
string limits; every failure is a coded diagnostic, never an
exception.

**I-70 Git is read-only.** The new Git call lists the index and
changes nothing (I-10).

**I-71 Stored content keeps its declared version.** No read path
changes an item's `apiVersion` or judges it by another version's
schema; only a `migrate` plan does, and the plan lists the file.

## 6. Work packages

MECE rule as in the earlier plans: every in-scope row of
`traceability.md` and every file has one owning work package. A work
package is done when its tests, written first, pass and the gate
passes.

The gate:

```sh
uv run ruff format --check src tools tests/unit tests/fakes
uv run ruff check src tools tests/unit tests/fakes
uv run pytest tests/unit -q
uv run python tools/generate.py --check
uv lock --check
```

Traceability check (every ID once, none missing):

```sh
python3 - <<'EOF'
import re
def ids(p):
    t = re.sub(r"<!--.*?-->", "", open(p).read(), flags=re.S)
    return re.findall(r"^- \*\*(PK-[A-Z]+-\d+):\*\*", t, flags=re.M)
rows = re.findall(r"^\| (PK-[A-Z]+-\d+) \|",
    open("dev-notes/cycles/PK1-P7/traceability.md").read(), flags=re.M)
need = ids("spec/v0-migration/v1/requirements.md") \
    + ["PK-CLI-004", "PK-CLI-034", "PK-CLI-052"]
assert rows == need and len(set(rows)) == 35, len(rows)
print("ok", len(rows))
EOF
```

The implementation track never reads, lists, or runs
`tests/acceptance`.

### Wave 0 — landing check and shared contracts

#### WP7-01 Landing check, ports, catalog, mapping table, model

- Requirements: PK-MIG-020, PK-MIG-026.
- Files: `core/ports.py`, `adapters/fs_local.py`,
  `adapters/git_cli.py`, `tests/fakes/__init__.py`,
  `core/migration/__init__.py`, `core/migration/model.py`,
  `ontology/source/diagnostics.json`, `ontology/source/v0-mapping.json`,
  `tools/gen/migration.py`, `tools/generate.py`,
  `tools/v0_field_inventory.py`,
  `tests/fixtures/v0-schemas/field-inventory.json`, regenerated
  `_data/` and `docs/reference/migration.md`,
  `tests/unit/test_architecture.py`,
  `tests/unit/adapters/test_adapters.py`,
  `tests/unit/generator/test_migration_table.py`,
  `tests/unit/conformance/test_conformance.py`.
- Work: section 3, recorded. Ports of 4.2. Ten codes of 4.16. The
  table of 4.6 with its drift check. The inventory script reads the
  three schemas and `FORMAT.md` at every tag of the range and records
  tag and blob IDs. Architecture rules of 4.1.
- Tests first: the catalog holds every code of `errors.owned` with its
  severity and category; table rows equal `field_mapping`; a changed
  row or an unknown rule text fails generation; every inventory field
  has a row or the "other" row; `remove_file` refuses a link and a
  directory; `remove_dir` refuses a non-empty directory; `tracked`
  lists staged files, omits untracked and ignored ones, reports modes,
  and raises on an unmerged entry; each architecture rule with a
  failing sample.
- Validation: the gate; `git status --porcelain` empty after
  `tools/generate.py`.

### Wave 1 — independent parts (file-disjoint, may run in parallel)

#### WP7-02 Deletes in the write pipeline

- Requirements: PK-MIG-004, PK-MIG-013.
- Files: `core/writes/plan.py`, `core/writes/pipeline.py`,
  `core/writes/overlay.py`, `core/serving/snapshot.py` (read-only
  wrapper), `tests/unit/writes/test_pipeline_delete.py`.
- Work: section 4.11.
- Tests first: plan shape with a delete validates against
  `file-change.schema.json`; equal path and bytes is not listed; a
  path written and deleted is one `replace`; an injected failure after
  the first create leaves every source and reports one change; an
  uncommitted, staged, or untracked delete target refuses with exit
  category `refused` and writes nothing; the same as a warning in
  client mode; an untracked non-target does not count; no option or
  argument skips the check; interrupt between a write and a delete;
  a delete behind a link is refused; emptied directories are removed
  deepest first, `context/` and directories with an untracked file
  stay; the change report is sorted; no temporary or backup file
  remains; the existing pipeline tests stay green.
- Validation: the gate.

#### WP7-03 Golden corpora

- Requirements: PK-MIG-025.
- Files: `tests/golden/v0-migration/**`, `.gitattributes`,
  `pyproject.toml` (`ruff` exclusion only),
  `tests/unit/conformance/test_corpus_layout.py`.
- Work: section 7.
- Tests first: the six names exist; each has `input/` with
  `processkit.toml` and `expected-diagnostics.json`; `expected/`
  exists exactly when no golden diagnostic has severity `error`; every
  corpus holds a decision record, a skill, a process definition, a log
  entry, a work item, and a note; the diagnostics file is sorted by
  file, then code; every JSON file under `expected/` is in
  deterministic serialization; the existing validator reports no error
  for the converted items of each `expected/` tree; the cases of
  section 7 are present (checked by front matter).
- Validation: the gate; review by the integration owner at C1.

#### WP7-04 v0 reader, release marker, recognition

- Requirements: PK-MIG-002, PK-MIG-008, PK-MIG-009, PK-MIG-010,
  PK-MIG-011.
- Files: `core/migration/v0reader.py`, `release.py`, `recognize.py`,
  `tests/unit/migration/test_v0reader.py`, `test_release.py`,
  `test_recognize.py`.
- Work: sections 4.3 to 4.5.
- Tests first: reader — CR LF, byte order mark, invalid UTF-8, no
  closing line, anchor, tag, duplicate key, depth and size limits,
  non-mapping front matter, `---json` first line, timestamps as
  strings. Marker — absent, `v0.8.0`, `v0.28.8`, `v0.9.0`, `v0.7.0`,
  `v0.28.9`, `v1.0.0`, `0.28.4`, missing key, non-string, broken TOML.
  Recognition — each match rule with and without a string id; `kind`
  alone is not enough; `apiVersion` v1, v2, v3, absent; flat and
  nested skills; a directory with `skill.json` (E-01); a skill asset
  with front matter and one with an unclosed block (E-02); a decision
  record outside `context/decisions/`; `context/templates/`; an
  untracked and an ignored file; a link; unreadable front matter in
  each of the four directories and elsewhere; untouched counts per
  kind; detection of the three formats.
- Validation: the gate.

### Wave 2 — conversion (WP7-05 then WP7-06; WP7-09 in parallel)

#### WP7-05 Mapping, transforms, supplement

- Requirements: PK-MIG-006, PK-MIG-014, PK-MIG-015.
- Files: `core/migration/transforms.py`, `mapping.py`,
  `supplement.py`, `tests/unit/migration/test_transforms.py`,
  `test_mapping_table.py`, `test_supplement.py`.
- Work: sections 4.6, 4.7.
- Tests first: one positive and one non-applying value per transform
  (baseline N-09 list); `name_from_id` with the specification example,
  an empty result, and 81 characters; `supersedes` with a converted
  target, a renamed target, and an unknown id; rationale and body
  joins with and without each part; every table row is exercised by
  at least one test (coverage check over the table); a document
  contains no member the table does not name; supplement absent,
  valid, unknown member, empty, `name` for a Skill, a `spec` member
  replacing a derived one.
- Validation: the gate.

#### WP7-06 Preservation

- Requirements: PK-MIG-005, PK-MIG-016, PK-MIG-017.
- Files: `core/migration/preserve.py`,
  `tests/unit/migration/test_preserve.py`.
- Work: section 4.8.
- Tests first: an unknown member at the root, in `metadata`, and in
  `spec`; values of every JSON type against hand-written RFC 8785
  text; pointer escaping; 4096 and 4097 characters; key 317 and 318;
  64 and 65 annotations; root member `body` against the body; a skill
  gets none; the partition of I-65.
- Validation: the gate.

#### WP7-09 Content API mode and compatibility

- Requirements: PK-MIG-024, PK-COMPAT-001, PK-COMPAT-003,
  PK-COMPAT-004 (rewrite half).
- Files: `core/migration/contentapi.py`, `core/validation/engine.py`,
  `tests/unit/migration/test_contentapi.py`,
  `tests/unit/validation/test_declared_api_version.py`,
  `tests/unit/operations/test_version_contracts.py`.
- Work: section 4.14.
- Tests first: those of 4.14; with the release table, the plan is
  empty and `data` has mode `content-api`, `v0Release` null, empty
  lists; an item with an unsupported `apiVersion` is not rewritten.
- Validation: the gate.

### Wave 3 — planning and the command (sequential)

#### WP7-07 Targets and planner

- Requirements: PK-MIG-012, PK-MIG-018, PK-MIG-019, PK-MIG-027.
- Files: `core/migration/targets.py`, `planner.py`,
  `core/operations/planned.py`,
  `tests/unit/migration/test_targets.py`, `test_planner.py`.
- Work: sections 4.9, 4.10; `validate_planned` gains hidden paths.
- Tests first: target path and bytes per kind against hand-written
  files; a name with `/`, `..`, upper case, or 81 characters builds no
  path; a skill file path that leaves its directory; two sources with
  one target; an existing foreign target; a target equal to its own
  source (replace); a flat skill (only `skill.json` planned); one
  manual action per validation error with pointer, constraint, and
  evidence; a blocked item is not validated; leftovers for
  `INDEX.md` and `_lib/`, none for a v1 item, none outside the
  content directory.
- Validation: the gate.

#### WP7-08 The `migrate` command

- Requirements: PK-MIG-001, PK-MIG-003, PK-MIG-021, PK-MIG-022,
  PK-MIG-023, PK-CLI-004, PK-CLI-034, PK-CLI-052.
- Files: `core/operations/migrate.py`, `core/migration/report.py`,
  `cli/table.py`, `cli/main.py`, `cli/render/text.py`,
  `ontology/source/release.json`,
  `tests/unit/operations/test_migrate.py`,
  `tests/unit/migration/test_report.py`,
  `tests/unit/cli/test_migrate_cli.py`.
- Work: sections 4.12, 4.13, 4.15.
- Tests first, on fakes with a recording file system: every step of
  4.12 in order; zero writes for client, server, refusal, manual
  action, nothing to migrate, unsupported release; create-only plan
  without `--yes` is `cli.confirmation-required`; declined prompt;
  `--yes`; stale plan after confirmation; exit codes 0, 1, 4; with a
  manual action the plan of the other items is shown and no
  committed-target error appears (N-07); `data` validates against the
  schema in every case; entries of E-04; `--from v1` is exit 2; no
  `processkit.toml` is `cli.root-not-found`; plan stream by mode; the
  envelope is one document.
- Validation: the gate.

### Wave 4 — conformance and closure

#### WP7-10 Corpus conformance, proofs, documents

- Requirements: PK-MIG-007.
- Files: `tests/unit/conformance/test_migration_corpora.py`,
  `tests/unit/conformance/test_migration_proofs.py`, `README.md`,
  `CHANGELOG.md`, `dev-notes/PK1-P7-v0-migration.md`,
  `dev-notes/cycles/PK1-P7/implementation-log.md`.
- Work: run each corpus in a temporary Git repository through the CLI
  entry point; evidence items 4 to 11 of `baseline.md` section 7;
  review note for the adapter half of PK-MIG-007 (every v1 rule the
  conversion relies on is cited by requirement ID). A difference
  between a run and a golden file is a defect of the converter or of
  the corpus; it is decided against `field_mapping`, never by
  regenerating the golden file.
- Tests first: the corpus comparison (tree by path and bytes,
  diagnostics by `{code, severity, file, pointer}`); second run;
  digests of non-targets; Git state unchanged; two runs byte-equal;
  every member of every corpus source in `fields`.
- Validation: the gate; the traceability check; the freeze check.

## 7. Golden-corpus authoring plan

Rules for all corpora:

- `input/processkit.toml` is the file `processkit init` writes
  (content directory `context`).
- Data is synthetic. Shapes follow the tags `v0.8.0`, `v0.24.0`,
  `v0.28.8`; no text is copied from them.
- `expected/` is written by hand from `field_mapping`; JSON is
  formatted with the reference equivalence of `repository-storage@v1`
  (`json.dumps(..., ensure_ascii=False, indent=2, sort_keys=True)`
  plus one LF), not with processkit.
- Every source of a corpus with `expected/` carries the supplement it
  needs; references between sources resolve; no blocked item is
  referenced by a convertible one (N-01).
- Files end with one LF; no CR; `.gitattributes` marks
  `tests/golden/**` as `-text`.
- Each corpus holds at least one decision record, skill, process
  definition, log entry, work item, and note.

| Corpus | `input/` must contain | Golden outcome |
|---|---|---|
| `v0.8-flat` | `apiVersion` v1; two decision records, one superseding the other by v0 id, with rationale, alternatives, a list and a string `consequences`; flat skills `context/skills/<name>/SKILL.md`, one using the other, one with a `references/` file; `context/processes/bug-fix.md` (kind `Process`); `context/processes/INDEX.md` | `expected/`; one leftover warning; skills plan only `skill.json` |
| `v0.24-nested` | `apiVersion` v1; skills at `context/skills/<category>/<name>/`, one with a second file (journey 4 modifies a tracked skill file); `context/skills/_lib/processkit/__init__.py`; `context/skills/INDEX.md`; `context/processes/PROC-bug-fix.md`; no marker | `expected/`; leftover warnings for `_lib/` and `INDEX.md` |
| `v0.28-v2` | `apiVersion` v2; marker with `processkit_version = "v0.28.8"`; a process-definition Artifact in `context/artifacts/`; sharded logs and work items (`context/logs/2026/07/`, `context/workitems/2026/07/`); notes; a log file with an unclosed front matter; `.gitignore` with `context/**/private/` and a note below `context/notes/private/` (added with `git add -f`); `context/templates/processkit/v0.28.8/` with copies of a decision record and a skill; untouched kinds exactly `LogEntry`, `Note`, `WorkItem`; no file left at a v1 location | `expected/`; one `migration.unreadable-file` warning; every item `convertible` |
| `unknown-fields` | a decision record with `spec.related` (short list) and unknown members at the root and in `metadata`; a second decision record with one unknown member whose RFC 8785 text exceeds 4096 characters; everything else convertible | no `expected/`; `migration.field-not-preservable` for the second record |
| `manual-actions` | a `Process` without supplement; a decision record whose supplement has an unknown member; a file in `context/decisions/` with unreadable front matter; two decision records whose ids give one name; a skill with `metadata.processkit.apiVersion` `processkit.projectious.work/v3` | no `expected/`; four `migration.converted-item-invalid` (`/spec/status`, `/spec/owner`, `/spec/workItemType`, `/spec/stateMachine`), one `migration.invalid-supplement`, one `migration.unreadable-source`, two `migration.target-conflict`, one `migration.unsupported-source` |
| `unsupported-release` | marker with `processkit_version = "v0.7.0"`; otherwise convertible content | no `expected/`; `migration.unsupported-v0-release` |

`expected-diagnostics.json`: an array of `{code, severity, file,
pointer?}` for every diagnostic of the run with `--yes -o json`,
sorted by file, then code, in deterministic serialization.

Order of work: inputs first, then `expected/`, then the layout test,
then a second person or agent re-derives one decision record, one
skill, and one process definition per corpus from `field_mapping`
without looking at `expected/` and compares.

## 8. Dependency graph and integration checkpoints

```text
W0  WP7-01
W1  WP7-02  WP7-03  WP7-04                  (each needs W0 only)
W2  WP7-05 (04)  then  WP7-06 (05);  WP7-09 (01)
W3  WP7-07 (02, 05, 06)  then  WP7-08 (04, 07, 09)
W4  WP7-10 (everything)
```

| Checkpoint | After | Must hold | Integration owner does |
|---|---|---|---|
| C0 | wave 0 | the gate; section 3 recorded; catalog and table generated | decides differences of the landing check; decides E-01 to E-04; confirms the starting branch |
| C1 | wave 1 | the gate; corpora complete and layout test green | reviews the corpora against `field_mapping`; hands `tests/golden/` to the acceptance track |
| C2 | wave 2 | the gate; each corpus source converts in a unit test to its golden document | reviews I-64, I-65, I-67 against the code |
| C3 | wave 3 | the gate; a manual run on a copy of `v0.24-nested` shows plan, prompt, and changes | merges both tracks on the phase branch, runs `tests/acceptance`, classifies failures, returns implementation defects in contract terms |
| C4 | wave 4 | the gate; evidence list of `baseline.md` section 7 | runs the acceptance loop until green; starts the conformance review |

Rollback: one commit per work package on the phase branch
(Conventional Commits). The pipeline change (WP7-02) is additive; the
existing commands pass no deletes. No persistent state exists. The
frozen `spec/` tree is never part of a commit. A specification defect
is recorded with its reference and reported to the integration owner;
affected work stops (§7).

## 9. Agents, ownership, models

- Integration owner: the primary session. It does not implement. It
  alone sees both tracks and runs `tests/acceptance` from C3 on.
- Implementation track: one implementing agent; wave 1 is
  file-disjoint and may use two sub-agents. At most three agents work
  at once across both tracks.
- Acceptance track: owns `tests/acceptance/**`; it reads
  `tests/golden/` after C1 and does not read the phase branch.
- Model class: deep reasoning for WP7-02, WP7-04, WP7-05, WP7-07, and
  WP7-08 (write safety, recognition, no-guessing rules, step order); a
  cost-efficient class for the catalog and table transcription of
  WP7-01, the corpus inputs of WP7-03, and the documents of WP7-10.
  The `expected/` trees of WP7-03 need deep reasoning and a second
  derivation.
- Reviewer: the designated plan reviewer before approval (§4) and the
  independent conformance reviewer after wave 4 (§8), two rounds each
  at most. The conformance review includes a security review of
  `core.migration` and of the delete path.
- Frozen shared interfaces after C0: `core/ports.py`,
  `core/migration/model.py`, the mapping table format, the ten codes,
  the invariants of section 5.

## 10. Later phases

| Later need | What exists after this cycle | What the phase adds |
|---|---|---|
| Release (P8) | the rewrite seam, the reference page with the classification rules, corpora | contract comparison with the previous release, `Breaking changes` section, platform matrix |
| Candidates (P9) | in-process corpus tests | the journeys from exact artifacts |

## 11. Risks

| # | Risk | Consequence | Mitigation |
|---|---|---|---|
| R-01 | An interim reading of E-01 to E-04 is rejected | rework in recognition, corpora, or `fields` | decided at C0, before wave 1; each reading is isolated in one module |
| R-02 | Golden files drift toward converter output | the corpora stop proving anything | D-07; commit order; second derivation; no regeneration tool exists |
| R-03 | The delete path removes a file that is not a source | data loss before the user commits | deletes come only from the source lists of convertible items; I-62 test; committed-target check guarantees Git recovery; security review |
| R-04 | A failure between writes and deletes leaves old and new files; the next run reports target conflicts | confusing recovery | documented on the reference page: restore with Git, run again; `changes` lists what was written |
| R-05 | Real v0 repositories hit many manual actions (every skill needs `triggers` and `sideEffects`; bodies over 4096 characters cannot be annotated) | migration is laborious | by specification; the dry run lists all actions at once; recorded for `v0-migration@v2` |
| R-06 | Moved scripts lose the executable bit (N-11) | broken scripts after migration | stated on the reference page; proposed specification change |
| R-07 | The 7 `context/schemas/*.yaml` warnings and similar noise (E-02) | users distrust the output | literal reading kept; proposed change |
| R-08 | The ignored fixture note is dropped by a plain `git add` | corpus `v0.28-v2` incomplete, journey 3 fails | layout test asserts the file; WP7-03 note; `git add -f` |
| R-09 | Validation of the whole repository per run on large v0 trees | slow dry run | one pass; only declared locations are loaded; history is read once for recognition; measured at C4 |
| R-10 | Changes to P2 files (`pipeline.py`, `plan.py`, `overlay.py`, `ports.py`, `engine.py`) | earlier tests break | their tests are in the gate; one owner per changed file |
| R-11 | PK1-P5 or PK1-P6 lands with conflicting changes | merge work | landing check; ports frozen only at C0 |
| R-12 | v0 schema paths differ between tags | the inventory script misses fields | the script fails when a tag has no file for a schema name; the result lists tag and blob IDs |

## 12. Unknowns

- Owner decisions on E-01 to E-04 and on the starting branch (the
  roadmap names PK1-P6 as dependency).
- Every row of section 3 on the real phase branch, and A7-18.
- Whether the v1 kind rules accept the hand-written corpus items
  (state machine rules, reference rules); WP7-03 runs the validator on
  each `expected/` tree.
- Where the v0 schemas and `FORMAT.md` lie at each of the 67 tags, and
  whether any release has a field that no row covers; WP7-01 records
  it.
- Freeze state of `inheritance@v1`, `mcp-context-serving@v1`, and
  `access-control@v1` (not checked in this session).
- Run time and envelope size on a tree like the retired install (1781
  tracked files); measured at C4.
- What the acceptance track assumes about `fields` and `untouched`
  beyond the journeys; visible only at C3.
