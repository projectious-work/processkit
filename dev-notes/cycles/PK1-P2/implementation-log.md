# PK1-P1/P2 — implementation log

Kept by the implementation track. One section per wave; per work package:
requirements addressed, files, tests, deviations, risks, proposed
specification changes. The acceptance suite is never read or run here
(amendment F-02); all tests of this track live under `tests/unit/`
(the task brief narrows the plan's `tests/component` and
`tests/conformance` directories to `tests/unit/`).

## Wave 0 — foundations (WP-01, WP-02, WP-03) and WP-06

### WP-01 Skeleton, tooling, architecture guard

- Requirements: PK-SEC-005 (part), PK-SEC-011/-031 (repository part),
  PK-ARCH-001, -002, -010, -011, -014, -015.
- Files: `pyproject.toml` (ruff, line length 80), `uv.lock`,
  `src/processkit/core/ports.py`, package skeleton, `tests/fakes/`,
  `tests/unit/test_architecture.py`, `docs/dependencies.md`.
- Deviation: the `Upstreams` port is `missing(names) -> names` and the
  `AccessPolicy` port is `readable(verb, kind, namespace, name)`; the
  plan's wider signatures arrive with P4 and P5. `Confirmer` gained
  `present(plan, dry_run)` so the plan is shown before the
  committed-target check (I-11 step 2).

### WP-02 Result and diagnostic kernel

- Requirements: PK-CLI-003, -027, -028; PK-OUT-004, -006, -007, -009;
  PK-SEC-022.
- Files: `src/processkit/core/kernel/*`; tests `tests/unit/kernel/`.
- Deviation: `storage.path-traversal`, `.symlink-escape`,
  `.special-file`, `.case-collision` take their category from the caller
  (`usage` from an argument, `validation` in the repository), as
  repository-storage@v1 `paths.category` states; I-01 named only the
  severity override.
- Risk: operator `redaction.patterns` are arbitrary regular expressions;
  facts are cut to 8192 characters before redaction to bound the cost.

### WP-03 Release data generator and catalogs

- Requirements: PK-MODEL-004; PK-STORE-030; PK-PROC-006; PK-ARCH-013.
- Files: `tools/generate.py`, `tools/gen/docs.py`, `ontology/source/
  {kinds,diagnostics,config-keys,release}.json`, `src/processkit/_data/`,
  `docs/reference/`, `src/processkit/adapters/release_data.py`.
- Notes: every schema of every frozen specification is packaged by
  `$id` (v0-migration included; harmless and needed by P7). Discriminator
  fixtures are packaged under `_data/fixtures/` (F-11). The catalog also
  lists the HTTP rejection codes of security@v1 (used from P5).
- Interim, non-contract values (F-18): `cli.command-unavailable`;
  `sourceCommit` of forty zeros in an unstamped tree.

### WP-06 Ontology source, registry, concept schemas

- Requirements: PK-PROD-003; PK-MODEL-001, -002, -005, -006, -016, -030,
  -051 to -056, -058 to -060; PK-STD-004.
- Files: `ontology/source/concepts.json`, `relation-types.json`,
  `tools/gen/ontology.py`, `fixtures/discriminators/`, tests
  `tests/unit/ontology/` (written by a sub-agent, gate re-run here).
- Agent proposals awaiting owner sign-off (N-08): all 90 descriptions
  and every authored concept schema and fragment.
- Readings chosen: a concept's `relations` lists only relation types
  that name it explicitly; Container and its discriminators list
  `hierarchy` (registry example entry) although Bindings of that type
  exclude Containers; the Lifecycle fragment is an object while the
  frozen Container schema uses a bare enum.

Tests after wave 0: `uv run pytest -q` 75 passed; `ruff` clean;
`tools/generate.py --check` clean; freeze check clean.

## Wave 1 — pure building blocks (WP-04, WP-05, WP-07)

- Requirements: PK-STORE-010 to -013, -020, -040, -048, -049, -051 to
  -053, -055, -058, -059; PK-DOC-005; PK-SEC-004, -021; PK-CLI-006,
  -017; PK-MODEL-021, -044, -045, -067 to -069.
- Files: `core/text/*`, `core/paths.py`, `core/ontology/{selectors,
  references,registry,kinds}.py`, `adapters/*`; tests `tests/unit/{text,
  paths,selectors,adapters}/`.
- Deviations: the kind table is `core/ontology/kinds.py` (F-08).
  `git status` asks for ignored files only when target paths are given,
  so read commands do not walk ignored trees.
- Readings: a key or value token that breaks its syntax or length bound
  is reported at the token start (PK-MODEL-069); a selector over 4096
  code points is reported at offset 4096. Heading extraction handles
  top-level blocks; headings inside block quotes and list items are not
  indexed (risk: CommonMark container blocks).

## Wave 2 — repository model (WP-08, WP-09)

- Requirements: PK-STORE-001, -002, -041 to -047, -054, -062;
  PK-CONFIG-001 to -008; PK-SEC-017, -019, -020, -028; PK-CLI-008 to
  -011, -039, -048; PK-PROD-001.
- Files: `core/kernel/schemas.py` (schema store shared by configuration
  and validation), `core/config/*`, `core/repository/*`,
  `core/operations/context.py`; tests `tests/unit/{config,repository}/`.
- Readings: `inheritance.import-access-rules` in `processkit.toml` is
  `cli.config-unknown-key` (inheritance@v1 says "unknown key"; it is not
  an authenticator, credential, listen address, executable, or limit).
  The report of `config view` lists every project and operator key but
  not `schema-version`, which marks the file format and is not a setting.
  `storage.invalid-content-directory` keeps its catalog category `usage`
  although it is found in a file.
- Locations are read flat (amendment F-03); sub-directories of a
  location are not entered, except a Skill directory and
  `extensions/<Kind>/`.

## Wave 3 — validation (WP-10, WP-11)

- Requirements: the rows of plan WP-10 and WP-11.
- Files: `core/validation/{schemas,refs,engine}.py`, `core/kinds/*`;
  tests `tests/unit/{validation,kinds}/`.
- Deviations from the plan's file list: Container, relation, extension,
  and envelope rules live in `validation/engine.py`; Document rules too
  (no `kinds/document.py`), because they need the document source.
- Readings recorded (contract hierarchy: schema, requirement, journey):
  1. `jsonschema` reports no `$ref` and no `if` in a schema path; the
     absolute keyword location is computed by walking the packaged
     schemas and switching the base wherever a node only has `$ref`.
  2. An `anyOf`/`oneOf` whose branches hold only `required` (amending
     override, Standard reference) is one schema violation at the
     object, not a missing field (content-kinds journey 11 step 2).
  3. Missing `spec.title` and other non-envelope members of a Container
     are `ontology.schema-violation`; missing members of Role and
     Binding are `ontology.missing-field` (ontology@v1
     `relations.binding_fields`).
  4. A second file with the name of an existing item (ontology J3 step
     2, J4 step 4; storage journey 14) gets `storage.location-mismatch`
     and `ontology.duplicate-name` (`.duplicate-container`); the
     canonical file stays valid and served.
  5. Items with `ontology.missing-field`, an instance kind, a location
     mismatch, an unsupported `apiVersion`, an unknown namespace, or a
     duplicate name are not served at all; every other invalid item is
     shown as invalid (PK-CONT-018).
  6. Cross-field kind rules run only on items that pass their schema.
  7. PK-CONT-021 is not applied to an amending Standard, whose `spec`
     may contain only `overrides` (PK-STD-006).
  8. Gate ids are unique among the transitions that leave one state;
     artifact names are unique within one state (errors table wording).
  9. An unresolved Role capability is a warning (optional field of
     access-control@v1); Binding endpoints and scope are errors.
  10. An extension kind's `schema` must be a valid draft 2020-12 schema
      without references outside its own document, else
      `ontology.extension-invalid` (N-19, I-12).

## Wave 4 — operations (WP-12 to WP-15)

- Requirements: the rows of plan WP-12 to WP-15.
- Files: `core/serving/*`, `core/writes/{plan,pipeline,gitignore,
  overlay}.py`, `core/operations/*`; tests `tests/unit/{writes,serving,
  operations}/`.
- Readings:
  1. E-02 as amended: `validate` data is `{outcome, items[{ref,
     status}]}`; writing commands return `data` null.
  2. `plan` and `changes` are in the envelope once a plan exists (I-05);
     a writing command that fails before planning has neither.
  3. Planned content of `create` and `apply` is validated through a
     read-only overlay of the repository; `apply` validates in every
     mode, `create` in `server` mode and in a real run (PK-CLI-052).
  4. `apply` writes JSON documents in deterministic serialization and
     Markdown documents as given; a document for an item of another
     namespace with the same kind and name fails with
     `ontology.duplicate-name` (F-03).
  5. `format` reports an unparsable file and still plans the others;
     the exit code is 1.
  6. A cursor of another generation is `cursor-stale` even when the
     access set changed with it; the generation is compared first.
  7. `init` on an initialized root computes the plan, then refuses
     (N-05).
  8. `create TYPE ../x` is `storage.path-traversal` (usage); any other
     bad name is `content-kinds.invalid-name`.

## Wave 5 — CLI adapter (WP-16, WP-17)

- Requirements: the rows of plan WP-16 and WP-17.
- Files: `cli/{table,parser,main,confirm,signals}.py`, `cli/render/*`,
  `__main__.py`; tests `tests/unit/cli/`.
- Deviations: request building is in `cli/main.py`; name and diagnostic
  rendering are in `cli/render/text.py` and `cli/main.py`.
- Readings: `-o name` writes lines only when the command succeeded or
  changed a file; `version --root` and a command with `--version` are
  `cli.option-not-applicable`; an invalid `PROCESSKIT_LOG_LEVEL` is
  `cli.invalid-option-value`; `apply -f - -f FILE` is accepted (only a
  second `-f -` conflicts); a short option may carry its value attached
  (`-ojson`, `-o=json`). Log events: `cli.command-started` and
  `cli.command-finished` (debug), one warning record per warning
  diagnostic, `cli.internal-error` (error).
- Smoke run by hand in temporary Git repositories: cli journeys 1, 2,
  3, 7 (non-terminal steps), 10, 11, 12, 13, 14 and storage journeys 1
  and 6 behave as the journeys state, with the interim readings.

## Wave 6 — conformance and closure (WP-18)

- Files: `fixtures/schemas/**`, `tests/unit/conformance/`, `README.md`,
  `CHANGELOG.md`, `dev-notes/PK1-P1-ontology-and-content-model.md`,
  `dev-notes/PK1-P2-cli-authoring-and-validation.md`.
- Tests: valid and invalid fixtures for every schema of the four content
  and CLI specifications and for the consumed result, provenance, Role,
  and Binding schemas; registry coverage; packaged discriminator
  fixtures; a run of every command with network calls patched to fail
  and started processes recorded (only `git`); no `.processkit/`, no
  decision record, no marker file; stub list.

## Contract defects and open readings for the owner

| # | Reference | Finding | Reading used |
|---|---|---|---|
| D-01 | ontology J3 step 2, J4 step 4 against PK-STORE-046 | a second item with an existing name needs a file whose stem differs, which is itself a location mismatch | both codes on the extra file |
| D-02 | security journey 1 step 3 against `document.schema.json` | a Document front matter key that names `../../outside.txt` is an unknown key, which the schema keeps and ignores; no diagnostic is defined | no diagnostic; nothing outside the root is read |
| D-03 | ontology J2 step 3 | `get WorkItem -A` names no kind; the journey only says that nothing is served | `content-kinds.unknown-kind`, exit 2 |
| D-04 | PK-CONFIG-007 | "every supported key" and the `schema-version` key of both files | key omitted from the report |
| D-05 | cli@v1 `errors.owned` | `cli.root-normalized` is info only, but the diagnostic schema requires a category | category `validation` |
| D-06 | PK-CONT-021 against PK-STD-006 | an amending Standard cannot declare applicability | rule skipped |
| D-07 | content-kinds `errors` `duplicate-id` | scope of a duplicate gate id | per `from` state |
| D-08 | PK-MCP-063 (consumed) | a repository change usually changes generation and access set together | `cursor-stale` |

## Not satisfied or only in part

- PK-TEST-001: no fixtures for the 66 generated concept schemas and
  fragments that are not discriminators, nor for the schemas of
  mcp-context-serving, inheritance, access-control, security, and
  v0-migration beyond the consumed ones; their phases own them.
- PK-CLI-045: the gate ran on CPython 3.13 only.
- PK-CLI-029: interruption is tested by injection (as the journeys
  state), not with real signals.
- PK-STORE-044 (content directory inside a nested repository) and
  PK-CLI-043 ("overrides, and the lock"): the first is implemented
  without a CLI-level test; the second arrives with P4.
- The acceptance suite was never read or run by this track (F-02).

Tests after wave 6: `uv run pytest -q` 343 passed; `ruff format --check`
and `ruff check` clean on `src`, `tools`, `tests/unit`, `tests/fakes`;
`tools/generate.py --check` clean; `uv lock --check` clean.

Incident: `ruff format` was run on `tests/` instead of `tests/unit` and
`tests/fakes`, which reformatted `tests/acceptance/conftest.py` and five
older test files in the working tree. The change was reverted with
`git checkout` before any commit; no content of `tests/acceptance` was
read, and no commit of this track touches it.

## Integration loop 1 — returned findings

| Finding | Fix | Test |
|---|---|---|
| IL1-01 | every envelope of a writing command (`init`, `create`, `apply`, `format`, and the stubs `lock`, `fetch`, `migrate`) carries `changes`, also for usage errors and failures before a plan; an interrupt at the prompt is caught in the write pipeline, so `plan` and `changes` stay in the envelope | `test_il1_01_*` |
| IL1-06 | a missing required member of an ontology-owned schema is `ontology.missing-field` (supersedes reading 3 of wave 3) | `test_il1_06_*` |
| IL1-07 | a `...` or `---` document marker line inside YAML front matter is `storage.unsafe-yaml` | `test_il1_07_*` |
| IL1-08 | `processkit.toml` is checked for UTF-8, byte order mark, and carriage returns before TOML parsing | `test_il1_08_*` |
| IL1-10 | the root of item paths is the content directory: a link from a declared location to a file outside the content directory is `storage.symlink-escape`; Documents keep the repository root | `test_il1_10_*` |
| IL1-11 | every result with a root carries a revision; without a snapshot it is the HEAD commit, and `uncommitted` is true when `processkit.toml`, `processkit.lock`, or a path below the content directory is uncommitted | `test_il1_11_*` |
| IL1-04 (released) | gate evidence may name an artifact that any state declares (PK-PROC-012 governs over the "from state" wording) | `test_gates_and_linear_processes` |

Remaining note for IL1-11: the revision without a snapshot cannot know
which items are served, so it treats every uncommitted path below the
content directory as relevant; Documents outside the content directory
are not counted on that path. Later-phase stubs select no root, so
`root` and `revision` are both null there.

Tests after loop 1: `uv run pytest -q` 355 passed; ruff and the drift
check clean.

## Verification round 1 — closure items

| Item | Status | Change | Tests |
|---|---|---|---|
| 1 link containment (blocking) | fixed | Reads: a link to a directory at the content directory, a location, an `extensions/<Kind>` directory, a Skill directory, or inside a Skill is `storage.symlink-escape` and is not entered; a content directory that resolves outside the working copy or into `.git`/`.processkit` is `storage.invalid-content-directory`. Writes: the pipeline walks every component of every target and of every planned directory; a link anywhere refuses the plan with `storage.symlink-escape` | `test_v1_01_*` (CLI, real links), `test_targets_behind_a_link_or_in_a_nested_repository_are_refused` |
| 2 fail closed | fixed | new `GitError`; the adapter raises it when `git status` fails or times out; the committed-target check then reports every existing target; items and `revision` are `uncommitted: true` | `test_v1_02_*` (corrupt index), `test_unknown_git_state_refuses_every_existing_target` |
| 3 hostile values | fixed | the JSON pre-scan rejects `NaN`, `Infinity`, integers over 4000 digits, and numbers outside the double range with line and column; unpaired surrogates and YAML/TOML equivalents are rejected after parsing; all are `security.malformed-input`, one per file; `format` uses the same reader, so it never writes such a value; an internal error keeps `root`, `revision`, `changes`, and the pipeline keeps the files already changed | `test_v1_03_*`, `test_a_defect_while_writing_keeps_the_change_report` |
| 4 control characters | fixed | text output, `-o name`, text diagnostics, and text plans replace C0 and C1 characters other than LF and TAB by `\xNN`; JSON and YAML are unchanged | `test_v1_04_*` |
| 5 plan inputs | fixed | `create` and `apply` bind `processkit.toml` and every repository file read for validation; `apply` binds each `-f` source (absolute path when outside the repository; standard input cannot be re-read and is not bound) | `test_v1_05_*` |
| 6 nested repositories | fixed | a target below a directory with a `.git` entry is refused with `storage.undeclared-path` (category validation) | `test_v1_06_*` |
| 7 case folding | fixed | `.GIT`, `.Processkit` | `test_v1_01_content_directory_*` |
| 8 hang-up | fixed | a read error at the prompt is `cli.confirmation-declined` | `test_v1_08_*` |
| 9 revision scope | reading kept | see below | — |
| 10 evidence | fixed in part | dev notes, README banner, the nested content directory test, the PK-MODEL-030 and -050 inspections, requirement markers on every unit test; the roadmap links are the integration owner's; `sourceCommit` is a proposed deferral that needs the owner's record | — |
| 11 owner decisions | no change | implementation follows the proposed readings | — |

Readings kept, with reasons:

- Item 9, `revision.uncommitted`: true when any servable item of the
  repository is uncommitted, or `processkit.toml`/`processkit.lock` is.
  Basis: PK-STORE-062 ("when any served item is uncommitted") read with
  `mcp-context-serving@v1` `generations`, where one revision object is
  part of the generation identifier of the whole served state; a value
  per result would give two results of one generation different
  revision objects. Per-item truth is in `status.uncommitted`. The owner
  decides whether "served" means the result's items instead.
- `sourceCommit`: not stamped; no specification says how a source tree
  learns its commit, and reading it from Git at run time would report
  the commit of whatever working copy the package sits in. Deferral to
  PK1-P8 proposed.
- Item 3 code choice: a JSON value that processkit cannot keep is
  `security.malformed-input` (format json), not `security.limit-exceeded`,
  because `evidence.limit` must name a configurable limit key and none
  exists for number size.
- Item 6 code choice: `storage.undeclared-path`, because a nested
  repository is not part of any declared location (PK-STORE-044); no
  specification names a code for this case.

Behaviour-neutral refactoring: `core/validation/engine.py` is split into
`base.py`, `extensions.py`, `containers.py`, `relations.py`, and the
orchestrating `engine.py`. Request building and port signatures are left
to P3 and P5.

Tests after verification round 1: `uv run pytest -q` 368 passed; ruff
and the drift check clean.

## Verification round 2 — closure items

| Item | Status | Change | Tests |
|---|---|---|---|
| R-01 containment after confirmation | fixed | the pipeline repeats the link and nested-repository check for every target and planned directory after confirmation, again around the creation of each parent directory, and before each write; `write_atomic` opens the destination directory without following a link and creates, stats, and replaces relative to that descriptor, and refuses a destination that is a link | `test_r01_*`, `test_containment_is_checked_again_after_confirmation` |
| R-02 non-UTF-8 names and arguments | fixed | a file or Skill directory in a declared location, a file inside a Skill, and a file matched by a document source whose name is not valid UTF-8 get one `storage.invalid-encoding` diagnostic and are not read; the reported name shows the bytes as `\xNN`. An argument that is not valid UTF-8 is `cli.unknown-command` (first operand), `cli.unknown-option` (option name), `cli.invalid-option-value` (option value, `PROCESSKIT_ROOT`, `PROCESSKIT_CONFIG`), or `cli.unexpected-argument` (other operand) | `test_r02_*` |
| R-03 plan binding of `format` | fixed | `format` binds `processkit.toml` | `test_r03_*` |
| R-04 category | fixed | `storage.undeclared-path` keeps its category `usage` (exit 2) for a target in a nested repository | `test_v1_06_*` |
| Git status parsing | fixed | output that does not parse raises `GitError`, so the check fails closed | `test_git_status_fails_closed` |

Remaining exposure of R-01: between the last check and the write, an
ancestor directory above the destination directory can still be swapped
for a link; the destination directory itself and the file cannot. A
`processkit`-only fix needs `openat` on every component.

## Interim readings for the owner (complete list)

| Item | Reference | Reading used | Proposed change or deferral |
|---|---|---|---|
| E-01 | cli journey 13 against PK-CONT-020 | `create container` fails with `content-kinds.no-template` | `cli@v2`: the journey writes the Container file |
| E-02 | `result-envelope.schema.json` `data` | `validate` data `{outcome, items[{ref, status}]}`; writing commands `data` null | `cli@v2`: add the schema |
| N-03 | PK-STORE-045 against ontology J3 | flat locations; same kind and name in any namespace is `ontology.duplicate-name` | `ontology@v2`: correct J3 steps 2 and 3 |
| IL1-04 | PK-PROC-012 against `interfaces.yaml` `gates[].evidence[]` and the schema description | gate evidence may name an artifact of any state | `content-kinds@v2`: align the interface text and the schema description with PK-PROC-012 |
| D-06 | PK-CONT-021 against PK-STD-006 | the applicability rule is not applied to an amending Standard | `content-kinds@v2`: exempt amending overrides in PK-CONT-021 |
| Revision scope | PK-STORE-062, `revision.schema.json` | `revision.uncommitted` covers every servable item of the repository | `repository-storage@v2`: say "any item of the served item set", or decide per-result scope |
| R-04 | PK-STORE-001, PK-STORE-044 | a write target inside a nested repository is `storage.undeclared-path`, category `usage` | `repository-storage@v2`: name the code for this case |
| Plan inputs outside the repository | `plan.schema.json` `inputs[].path` ("repository-relative") against PK-CLI-012 ("every input") | an `apply` source outside the repository is bound with its absolute path; standard input is not bound | `cli@v2`: allow absolute paths for sources outside the root, or define a marker |
| Hostile values | PK-SEC-022 `evidence.limit` | numbers and strings that cannot be kept are `security.malformed-input` | `security@v2`: name the code for values outside the representable range |
| `sourceCommit` | PK-OUT-005, `version.schema.json` | forty zeros in an unstamped tree | deferral of the stamp to PK1-P8, to be recorded by the owner in `release-deferrals/` |
| D-01 to D-05, D-07, D-08 | see "Contract defects and open readings" above | as listed there | as listed there |

The owner's decisions, the roadmap `devNote` links, and the recorded
deferral of PK-OUT-005 are the integration owner's actions; this track
cannot record them.

Tests after verification round 2: `uv run pytest -q` 375 passed; ruff
and the drift check clean.
