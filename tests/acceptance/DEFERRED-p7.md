# Deferred acceptance coverage — PK1-P7 (migrate v0 governance content)

Scope of this track: `docs/specs/v0-migration/v1` (`processkit migrate --from
v0`: analysis, reviewed plan, confirmation, dry-run modes, apply only over
committed targets, preservation of unknown fields, manual actions, v1
supplements, the per-run field report, nothing to migrate, idempotence,
untouched v0 history; `processkit migrate` without `--from`; the contract
fields of `processkit version`) and the `migrate` halves that earlier
phases handed over (`cli@v1` PK-CLI-004, -012, -013, -014, -034, -035,
-036, -052; `repository-storage@v1` PK-STORE-021, -040, -056;
`content-kinds@v1` PK-DEC-004 and journey 5 step 6). Tests are in
`tests/acceptance/migration/`; helpers in
`tests/acceptance/helpers_migration.py`.

Every requirement and journey step of `v0-migration@v1`, and every
handed-over ID, that these tests do not verify or verify only in part has
a row here. Every other requirement of `v0-migration@v1` is named by at
least one `@pytest.mark.req` marker.

Reasons: **P8** = owned by roadmap phase PK1-P8 (release evidence);
**component** = not black-box observable, or the specification assigns it
to component tests or review; **ambiguous** = the contract does not fix
the observable (see the final report of this cycle).

The v0 repositories are synthetic and built in temporary directories in
the three source formats of `interfaces.yaml` (`v0_sources`): v0.8 (flat
skills, `Process`), v0.24 (nested skills, `PROC-*`), and v0.28
(apiVersion v2, process-definition `Artifact`, provenance marker). The
golden corpora of `tests/golden/v0-migration/` are read as data by
`test_mig_golden.py` (journey 8); those tests fail until the corpora
exist.

## Requirements not tested, or tested in part

| ID | Not tested | Reason |
|---|---|---|
| PK-MIG-007 | "compatibility adapter, not a source of v1 semantics" | component: checked by review (journeys.md, "Verified by component tests only"). Tested: golden corpora (journey 8) and the per-run field report |
| PK-MIG-008, PK-MIG-011 | size and depth limits of `security@v1` when reading v0 files (`v0_sources.read_rules.limits`) | ambiguous: no code or severity is stated for a v0 file over a limit |
| PK-MIG-011 | front matter that cannot be read in a file of a skill directory other than `SKILL.md`; a special file in a skill directory | ambiguous (source or other file); a special file cannot be tracked by Git. Tested: unreadable `SKILL.md`, a symbolic link in a skill directory |
| PK-MIG-013 | created and replaced files are written before any delete | component: observable only when a write is interrupted (journeys.md) |
| PK-MIG-013 | "replace" entries of a plan | ambiguous: an existing target that is not a source is a conflict (PK-MIG-019), so no synthetic v0 repository yields a replaced file |
| PK-MIG-014 | every row of `field_mapping` with every value shape (for example `deciders` that is not a list of strings, `uses` entries without `skill`, `metadata.version` that is not SemVer) | component: golden corpora. Tested: every row once in the three formats, labels, `decided_at`, `state`, empty and null values, supplement precedence |
| PK-MIG-014, PK-MIG-016 | whether a v0 value whose rule leaves the v1 field unset (empty `alternatives`, null `supersedes`) is annotated; exact text of the `…/body` annotation (leading empty line) | ambiguous. Tested: the v1 field is unset; the body annotation equals the body up to surrounding white space |
| PK-MIG-015 | `name` in a Skill supplement ("not allowed") | ambiguous: the supplement schema accepts it; no code is stated |
| PK-MIG-017 | which field a count overflow (more than 64 annotations) names | ambiguous. Tested: the code, the file, and the 64/65 boundary |
| PK-MIG-022 | `target` of the `fields` row of `/spec/kind` of a process-definition Artifact (`target: none`) and of `kept` skill members other than files | ambiguous. Tested: their treatments |
| PK-MIG-024 | rewriting an item whose `apiVersion` is a supported older content API version | component: v1 supports one content `apiVersion`; needs a synthetic newer schema. Tested: nothing to migrate, no rewrite of v0 or unsupported content, `--from` values |
| PK-MIG-025 | corpora content beyond `input/`, `expected/`, `expected-diagnostics.json`, and the minimum item types | component: corpus review |
| PK-MIG-026 | `field_mapping` covers every field of the v0 schemas of all supported releases (v0.8.0 to v0.28.8) | component: static check of the specification against the v0 tags on `lts/v0`. Tested: every member of the synthetic and corpus sources appears in the per-run `fields` |
| PK-COMPAT-001 | the contracts are versioned independently (a change to one needs no change of another) | component: needs two releases. Tested: all five versions are reported by `processkit version` |
| PK-COMPAT-002 | break policy before and after v1.0.0 | P8: release gate compares published contracts with the previous release |
| PK-COMPAT-003 | stored content is not reinterpreted under a newer schema | component: v1 has one content `apiVersion`; needs a synthetic newer schema (journeys.md). Tested: `migrate` reports every change, converts only on `--from v0`, and leaves an item with an unsupported `apiVersion` byte-identical while validation reports it |
| PK-COMPAT-004 | `Breaking changes` section of the release notes | P8 |
| PK-COMPAT-005 | classification of contract changes | P8 / component: release gate |

## Handed-over IDs tested in part

| ID | Not tested | Reason |
|---|---|---|
| PK-CLI-052 | additional checks of `--dry-run=server` beyond the committed-target check and validation of the planned content | not applicable: `migrate` uses no network |
| PK-CLI-050 | `migrate -o yaml`, `migrate -o name` | out of scope: owned by `cli@v1`; `migrate` adds no rule |
| PK-CLI-035 | a plan is never saved or accepted as input | component / inspection of the option list. Tested: `cli.plan-stale` when a source changes after the plan was printed |
| PK-STORE-020, PK-STORE-058 | atomic replace and temporary-file naming during `migrate` | component. Tested: no temporary file is left after apply |

## Journey steps not tested

| Journey step | Reason |
|---|---|
| every journey: "from the exact release artifacts" | P8 (the harness runs `PROCESSKIT_TEST_CMD` when set) |
| v0-migration/J2 step 5, J6 "equal the corpus's `expected-diagnostics.json`" with the named corpora | tested through journey 8 on the corpora; journeys 2 and 6 run on synthetic repositories of the same formats |
| v0-migration/J3 precondition "the corpus `v0.28-v2`" | tested on a synthetic v0.28 repository with an untracked private note and an unreadable log file |
| v0-migration/J8 step 2: lookup of every member in `interfaces.yaml` `field_mapping` | component: static check of the specification. The lookup in the per-run `fields` is tested for sources without a manual action |
| v0-migration/J7 step 1 "an installed release candidate" | P8 |
