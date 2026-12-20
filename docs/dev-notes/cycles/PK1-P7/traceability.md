# PK1-P7 — traceability matrix

Cycle: roadmap phase PK1-P7 (migrate v0 governance content). Baseline
and ambiguities (E-01 to E-04, N-01 to N-25):
[`baseline.md`](baseline.md). Work packages (WP7-01 to WP7-10) and
waves: [`plan.md`](plan.md).

## Counts

| Source | Requirements | In scope | In scope (part) | Deferred | Not applicable |
|---|---|---|---|---|---|
| `v0-migration@v1` PK-MIG | 27 | 27 | 0 | 0 | 0 |
| `v0-migration@v1` PK-COMPAT | 5 | 2 | 1 | 2 | 0 |
| handed over from PK1-P2 and PK1-P4 (`cli@v1`) | 3 | 0 | 3 | 0 | 0 |
| **Total** | 35 | 29 | 4 | 2 | 0 |

Deferred rows go to PK1-P8 (release evidence). The three handed-over
rows are "in scope (part)" because PK1-P2 and PK1-P4 delivered the
halves for the other writing commands.

Rows per work package: WP7-01 2, WP7-02 2, WP7-03 1, WP7-04 5, WP7-05
3, WP7-06 3, WP7-07 4, WP7-08 8, WP7-09 4, WP7-10 1; 33 rows with a
work package, 2 deferred.

## How the IDs were extracted

- Source: `spec/v0-migration/v1/requirements.md` at commit `9c84ec0c`
  (frozen; `sha256sum -c FREEZE.sha256` passes).
- A requirement is a list item that starts with
  `- **PK-<AREA>-<NNN>:**`. HTML comments (basis markers) were removed
  first. IDs that the file only mentions (PK-STORE-056, PK-CLI-036,
  PK-MODEL-012, and others) are not rows.
- All 32 IDs of the file are rows, in file order (PK-MIG-027 stands
  between PK-MIG-019 and PK-MIG-020 in the file).
- Handed-over rows (3): the IDs the task names and that
  `../PK1-P2/traceability.md` and `../PK1-P4/plan-amendments.md` leave
  to PK1-P7: PK-CLI-004, PK-CLI-034, PK-CLI-052. Each exists in
  `spec/cli/v1/requirements.md`.
- Requirements of other versions that `migrate` only consumes are
  listed in the last table. They are not rows of this matrix; their
  owning cycles delivered them, and this cycle re-verifies them for
  `migrate`.
- Check (script, run on the written file on 2026-11-11): the row IDs
  of the first table equal the extracted list in order; 35 rows, 35
  distinct IDs; every handed-over ID exists in its owning file; a row
  has a work package exactly when it is in scope or in scope in part.
  The command is in `plan.md` section 6 ("Traceability check").

## Reading the columns

- Component: the module of `plan.md` section 4.1 that owns the
  behavior.
- Classification: "in scope"; "in scope (part)" with the part and the
  phase of the rest; "deferred to <phase>" with rationale and
  authority.
- Work package: the one owning package. Other packages may add tests.
- Verification: journeys (`mig/J<n>`) are run by the acceptance track
  only. Unit and component tests belong to the implementation track.
  "Component only" repeats the list at the end of `journeys.md`.

## `v0-migration@v1`

| ID | Gist | Component | Classification | Work package | Verification |
|---|---|---|---|---|---|
| PK-MIG-001 | convert v0 decision records, skills, and process definitions through an explicit, reviewable command | core.operations.migrate, cli | in scope | WP7-08 | journey mig/J1, mig/J2; unit/component: tests/unit/operations/test_migrate.py, tests/unit/cli/test_migrate_cli.py |
| PK-MIG-002 | v0 logs, events, work items, and memory are not converted and stay untouched as read-only history | core.migration.recognize | in scope | WP7-04 | journey mig/J3; unit/component: tests/unit/migration/test_recognize.py; history proof in tests/unit/conformance/test_migration_proofs.py |
| PK-MIG-003 | analysis and planning write no file; analysis and plan are in the versioned JSON envelope | core.operations.migrate | in scope | WP7-08 | journey mig/J1; unit/component: tests/unit/operations/test_migrate.py (recording file system); no-write proof in test_migration_proofs.py |
| PK-MIG-004 | committed-target check on every plan target, including deleted sources; on failure nothing written; no backup; no bypass | core.writes.pipeline, core.writes.plan | in scope | WP7-02 | journey mig/J4; unit/component: tests/unit/writes/test_pipeline_delete.py; baseline N-07 |
| PK-MIG-005 | an unknown field is preserved or the run stops and reports it; no field dropped to make content validate | core.migration.preserve | in scope | WP7-06 | journey mig/J5; unit/component: tests/unit/migration/test_preserve.py |
| PK-MIG-006 | unsupported or ambiguous transformation is a manual action; not complete while one is open; no guessing | core.migration.mapping, core.migration.transforms | in scope | WP7-05 | journey mig/J6; unit/component: tests/unit/migration/test_transforms.py (every rule with a value it does not apply to); baseline N-09 |
| PK-MIG-007 | compatibility adapter, not a source of v1 semantics; verified against golden corpora; field-level preservation report | conformance, architecture test | in scope | WP7-10 | journey mig/J2, mig/J6, mig/J8; component only (adapter half, by review); unit/component: tests/unit/conformance/test_migration_corpora.py, tests/unit/test_architecture.py |
| PK-MIG-008 | v0 content only from Git-tracked files below `context/`; not `context/templates/`; not untracked or ignored files | core.migration.recognize, adapters.git_cli | in scope | WP7-04 | journey mig/J1, mig/J3; unit/component: tests/unit/migration/test_recognize.py, tests/unit/adapters/test_adapters.py (`tracked`) |
| PK-MIG-009 | releases v0.8.0 to v0.28.8; another release in the provenance marker: `migration.unsupported-v0-release`, nothing written | core.migration.release | in scope | WP7-04 | journey mig/J1, mig/J9; unit/component: tests/unit/migration/test_release.py; baseline N-05 |
| PK-MIG-010 | a source is recognized by front-matter fields, not by `apiVersion` alone; a v0 item needs a string `metadata.id` | core.migration.recognize | in scope | WP7-04 | journey mig/J1; unit/component: tests/unit/migration/test_recognize.py; baseline E-01, E-02 |
| PK-MIG-011 | unreadable front matter in a converted directory: `migration.unreadable-source`; other `apiVersion`: `migration.unsupported-source`; unreadable elsewhere: `migration.unreadable-file` warning | core.migration.v0reader, core.migration.recognize | in scope | WP7-04 | journey mig/J3, mig/J6; unit/component: tests/unit/migration/test_v0reader.py, test_recognize.py; baseline E-02, N-10 |
| PK-MIG-012 | needs a root with `processkit.toml`; each converted item at its kind location in processkit's serialization | core.migration.targets | in scope | WP7-07 | journey mig/J2, mig/J9; unit/component: tests/unit/migration/test_targets.py, tests/unit/cli/test_migrate_cli.py (no root) |
| PK-MIG-013 | the plan deletes every source file; equal path and content is not listed; writes before deletes; emptied directories below `context/` removed | core.writes.plan, core.writes.pipeline | in scope | WP7-02 | journey mig/J2; component only (write order): tests/unit/writes/test_pipeline_delete.py (injected failure after the first create); baseline N-03, N-17 |
| PK-MIG-014 | every v1 field only by `field_mapping`: from the source, the supplement, or a stated fixed value; a rule that does not apply leaves the field unset | core.migration.mapping, core.migration.transforms | in scope | WP7-05 | journey mig/J2; unit/component: tests/unit/migration/test_mapping_table.py, test_transforms.py; baseline N-08, N-09 |
| PK-MIG-015 | v1 supplement at the named member, schema-shaped, replaces derived values; wrong shape: `migration.invalid-supplement` | core.migration.supplement | in scope | WP7-05 | journey mig/J2, mig/J6; unit/component: tests/unit/migration/test_supplement.py; baseline N-23 |
| PK-MIG-016 | every value not carried into a v1 field becomes an annotation by the `preservation` rules; no annotation for a Skill | core.migration.preserve | in scope | WP7-06 | journey mig/J2, mig/J5; unit/component: tests/unit/migration/test_preserve.py; baseline N-18 |
| PK-MIG-017 | annotation limit exceeded or two fields with one key: `migration.field-not-preservable` naming file and field | core.migration.preserve | in scope | WP7-06 | journey mig/J5; unit/component: tests/unit/migration/test_preserve.py (4096 and 4097 characters, 64 and 65 annotations, key 317 and 318, `body` collision) |
| PK-MIG-018 | each converted item validated as after apply; one `migration.converted-item-invalid` per validation error | core.migration.planner, core.operations.migrate, core.writes.overlay | in scope | WP7-07 | journey mig/J6; unit/component: tests/unit/migration/test_planner.py, tests/unit/operations/test_migrate.py; baseline N-01, N-14 |
| PK-MIG-019 | two sources with one target, or an existing target that is not a source file of the plan: `migration.target-conflict` for each source | core.migration.planner | in scope | WP7-07 | journey mig/J6; unit/component: tests/unit/migration/test_planner.py; baseline E-01, N-03 |
| PK-MIG-027 | a file left in place at a declared v1 location: `migration.leftover-in-content-location` warning; never moved or deleted | core.migration.planner | in scope | WP7-07 | journey mig/J10; unit/component: tests/unit/migration/test_planner.py; baseline N-02 |
| PK-MIG-020 | a manual action is a diagnostic: severity `error`, category `validation`, a `migration.*` code, the v0 source path in `file`, a fix | ontology/source/diagnostics.json, core.migration.model | in scope | WP7-01 | journey mig/J6; unit/component: tests/unit/conformance/test_conformance.py (catalog holds every code of `errors.owned` with severity, category, fix, `nextAction`) |
| PK-MIG-021 | with an open manual action: no confirmation, no write, exit 1; `--dry-run` still prints the plan of the other items | core.operations.migrate | in scope | WP7-08 | journey mig/J6; unit/component: tests/unit/operations/test_migrate.py (all three dry-run modes); baseline N-07 |
| PK-MIG-022 | `data` has the shape of `migrate-result.schema.json`: every source with the treatment of each field; untouched counts per v0 kind | core.migration.report | in scope | WP7-08 | journey mig/J1; unit/component: tests/unit/migration/test_report.py (schema validation, order); baseline E-04, N-13 |
| PK-MIG-023 | nothing to convert or rewrite: `migration.nothing-to-migrate` (info), no confirmation, no write, exit 0 | core.operations.migrate | in scope | WP7-08 | journey mig/J2, mig/J9; unit/component: tests/unit/operations/test_migrate.py; idempotence proof in test_migration_proofs.py; baseline N-06 |
| PK-MIG-024 | without `--from`: rewrite only items of an older supported content API version; `--from` accepts only `v0` | core.migration.contentapi, cli.table | in scope | WP7-09 | journey mig/J9; unit/component: tests/unit/migration/test_contentapi.py; tests/unit/cli/test_parser.py (existing, `--from v1`); baseline N-15, N-16 |
| PK-MIG-025 | golden corpora at the named location, at least the six listed, each with v0 input, golden v1 output, golden manual actions | tests/golden/v0-migration | in scope | WP7-03 | journey mig/J8; unit/component: tests/unit/conformance/test_corpus_layout.py; baseline E-03 |
| PK-MIG-026 | preservation report = `field_mapping` (every field of the v0 schemas) plus the per-run `fields` list | ontology/source/v0-mapping.json, tools.gen.migration | in scope | WP7-01 | journey mig/J8; unit/component: tests/unit/generator/test_migration_table.py (table equals `field_mapping`; schema inventory covered); per-run half tested in test_report.py; baseline N-21, N-22 |
| PK-COMPAT-001 | content `apiVersion`, ontology, MCP tool contract, CLI result contract, and lock format are versioned independently; `processkit version` reports each | core.operations.version, ontology/source/release.json | in scope | WP7-09 | journey mig/J7; unit/component: tests/unit/operations/test_version_contracts.py (five fields present, non-empty, own source keys, in the text output) |
| PK-COMPAT-002 | prereleases may break contracts with documented migration; after v1.0.0 a break needs a new major contract version | release process | deferred to PK1-P8: no release is cut in this phase; rationale and authority: `journeys.md` "Verified by component tests only" (the release gate checks it), `roadmap.yaml` PK1-P8 lists `v0-migration@v1` | — | component only (release gate, P8) |
| PK-COMPAT-003 | stored content is never silently reinterpreted under a newer schema; `migrate` rewrites explicitly and reports every change | core.validation.engine, core.migration.contentapi | in scope | WP7-09 | journey mig/J1, mig/J2, mig/J9; component only (schema half): tests/unit/validation/test_declared_api_version.py (synthetic second version) |
| PK-COMPAT-004 | a breaking release has a `Breaking changes` section per contract; a change to stored content is rewritten by `migrate` | core.migration.contentapi; release notes | in scope (part): the rewrite seam of `migrate`; the release-notes section is PK1-P8 (authority as PK-COMPAT-002) | WP7-09 | component only: tests/unit/migration/test_contentapi.py (a registered rewrite is planned, reported, and applied through the pipeline) |
| PK-COMPAT-005 | every contract change is classified compatible, conditionally compatible, or breaking by the listed rules | release process | deferred to PK1-P8: classification happens when a release compares its contracts with the previous release; authority as PK-COMPAT-002; this cycle only states the rules on the reference page | — | component only (release gate, P8) |

## Handed over (`cli@v1`)

| ID | Gist | Component | Classification | Work package | Verification |
|---|---|---|---|---|---|
| PK-CLI-004 | a writing command prints its plan and supports `--dry-run`; only the listed commands write repository files | core.operations.migrate | in scope (part): P7 remainder, plan and `--dry-run` of `migrate`; the other commands were PK1-P2 and PK1-P4 | WP7-08 | journey mig/J1, mig/J4; unit/component: tests/unit/operations/test_migrate.py |
| PK-CLI-034 | `init` and `migrate` always require confirmation, also for a create-only plan, except when `migrate` has nothing to migrate | core.operations.migrate | in scope (part): P7 remainder, the `migrate` clause; `init` was PK1-P2 | WP7-08 | journey mig/J2, mig/J4; unit/component: tests/unit/operations/test_migrate.py (create-only plan without `--yes` is `cli.confirmation-required`) |
| PK-CLI-052 | `--dry-run=none\|client\|server`; client: plan, committed check as warnings, no write; server: every check of a real run, stop before confirmation | core.operations.migrate | in scope (part): P7 remainder, the three modes of `migrate`; the other commands were PK1-P2 and PK1-P4 | WP7-08 | journey mig/J4; unit/component: tests/unit/operations/test_migrate.py |

## Consumed, re-verified for `migrate` (not rows)

| Requirement | Owner cycle | What this cycle re-verifies | Work package |
|---|---|---|---|
| `cli@v1` PK-CLI-006 | PK1-P2 | index, `HEAD`, refs unchanged after every `migrate` run | WP7-10 |
| `cli@v1` PK-CLI-008 | PK1-P2 | `migrate` fails with `cli.root-not-found` without `processkit.toml` | WP7-08 |
| `cli@v1` PK-CLI-012, -013, -035 | PK1-P2 | bound inputs of a migration plan (baseline N-04); `cli.plan-stale` after confirmation | WP7-08 |
| `cli@v1` PK-CLI-014, -033 | PK1-P2 | prompt and `--yes` for a plan with deletes | WP7-08 |
| `cli@v1` PK-CLI-029 | PK1-P2 | interruption between writes and deletes reports `changes` | WP7-02 |
| `cli@v1` PK-CLI-031 | PK1-P2 | plan on standard output with a dry run, else standard error; `plan` and `changes` in the envelope | WP7-08 |
| `cli@v1` PK-CLI-036 | PK1-P2 | check before confirmation and before the first write; warning with `client` | WP7-02 |
| `cli@v1` PK-OUT-005, -010 | PK1-P2 | the union report of `processkit version` | WP7-09 |
| `repository-storage@v1` PK-STORE-020, -058, -059 | PK1-P2 | atomic write for every created and replaced file; no temporary file left | WP7-02 |
| `repository-storage@v1` PK-STORE-021, -022, -057 | PK1-P2 | plan and report with the `delete` action, sorted by path; stop at the first failure | WP7-02 |
| `repository-storage@v1` PK-STORE-056 | PK1-P2 | deleted and replaced targets are checked; untracked non-targets do not count | WP7-02 |
| `repository-storage@v1` PK-STORE-045, -046, -049, -054 | PK1-P1, PK1-P2 | target paths and serialization of converted items | WP7-07 |
| `repository-storage@v1` PK-STORE-031, -061 | PK1-P2 | validation under the declared `apiVersion` | WP7-09 |
| `repository-storage@v1` PK-STORE-052, `security@v1` PK-SEC-004, -021, -022 | PK1-P2 | the v0 reader uses the YAML subset and the parser limits | WP7-04 |
| `security@v1` PK-SEC-003 | PK1-P2 | no v0 content is executed or imported | WP7-10 |
| `ontology@v1` PK-MODEL-012, -013, -075 | PK1-P1 | annotation limits and the unreserved `v0.` key prefix | WP7-06 |
