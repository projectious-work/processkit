# PK1-P7 — integration loop, round 1

Phase branch `feat/pk1-p7-migration` (implementation and black-box
acceptance tests merged). Run:
`uv run pytest tests/acceptance/migration -q --tb=short`, 2026-11-12.

Result: 236 tests, 111 passed, 125 failed. Failures per file:
`test_mig_apply` 49, `test_mig_committed` 9, `test_mig_history` 18,
`test_mig_manual` 7, `test_mig_options` 5, `test_mig_plan` 19,
`test_mig_preservation` 17, `test_mig_version` 1. `test_mig_golden`
passes completely: every golden corpus yields its `expected/` tree and
its `expected-diagnostics.json`.

Counts per classification:

| Classification | Findings | Tests |
|---|---|---|
| implementation defect | 0 | 0 |
| test defect | 3 | 125 |
| contract defect | 0 | 0 |
| infrastructure failure | 0 | 0 |

How the classification was checked: the acceptance tests were copied to
a directory outside the worktree and run against the unchanged
implementation with three trial corrections of the tests only (IL7-01:
`spec.applicability` `{"profiles": ["*"]}` added to the supplement of
every decision-record and process-definition fixture and to the
expected converted documents; IL7-02: the name read from
`metadata.name`; IL7-03: the second file renamed so that it does not
equal the first target after case folding). All 125 tests then pass.
235 of 236 pass in that trial; the one failure is caused by the trial
itself (the blanket addition turns the deliberately empty supplement
`{"spec": {}}` of `test_supplement_of_another_shape_is_invalid[empty-spec]`
into a valid one) and that test passes unchanged on the phase branch.
Nothing in the worktree was changed, and the trial copy is not a
proposed patch: the acceptance-test track decides how it corrects its
fixtures.

## 1. Findings

All test paths are below `tests/acceptance/migration/`.

| Finding | Tests | Count | Classification | Spec references | Rationale |
|---|---|---|---|---|---|
| IL7-01 | `test_mig_apply.py`: every failing test except `test_converted_items_are_served_by_name_and_described` (48). `test_mig_committed.py`: all 9 failing. `test_mig_history.py`: all 18 failing. `test_mig_manual.py`: `test_dry_run_reports_every_manual_action`, `test_affected_items_are_blocked_and_the_rest_is_planned`, `test_open_manual_action_fails_without_confirmation_or_write[*]`, `test_name_longer_than_80_blocks_until_the_supplement_names_it` (6). `test_mig_options.py`: all 5 failing. `test_mig_plan.py`: all 19 failing. `test_mig_preservation.py`: all 17 failing. `test_mig_version.py::test_result_envelopes_carry_the_reported_result_contract` (1). Full list in section 3. | 123 | test defect | `content-kinds@v1` PK-CONT-021, PK-CONT-004; `v0-migration@v1` PK-MIG-018, PK-MIG-014, PK-MIG-021, `interfaces.yaml` `field_mapping` (DecisionRecord, ProcessSpecification_from_Process, ProcessSpecification_from_Artifact: no row sets `/spec/applicability`; only Skill has the fixed value), `supplement.members.spec`, `manual_actions.effect`; `implementation-log.md` WP7-03 "Contract consequences found"; frozen corpora `v0.8-flat`, `v0.24-nested`, `v0.28-v2`, `manual-actions` (inputs carry `applicability` in the supplement or valid labels) | The shared fixtures of `tests/acceptance/helpers_migration.py` build decision records and process definitions that have neither a valid v1 label nor `spec.applicability` in their supplement, and expect them to convert. Under PK-CONT-021 such a converted item fails validation with `content-kinds.applicability-missing`; PK-MIG-018 makes that a `migration.converted-item-invalid` manual action and PK-MIG-021 exit code 1 with no write. The observed behavior is the contract's. The fixtures are not convertible v0 inputs, and the expected converted documents (no labels, no `applicability`) are not valid v1 items. |
| IL7-02 | `test_mig_apply.py::test_converted_items_are_served_by_name_and_described` | 1 | test defect | `mcp-context-serving@v1` `interfaces.yaml` `tools` `get` (`data`: "the served item at the level"), `schemas/explain-result.schema.json` (`item` requires `kind`, `metadata`, `status`); `content-kinds@v1` `interfaces.yaml` `levels.common_level_0` (`metadata.name`); `cli@v1` PK-CLI-040 | The test reads the name of a single served item from `data.ref.name` (`get TYPE NAME`) and `data.item.ref.name` (`describe`). A served item carries its name in `metadata.name`; `ref` is a member of list and context entries only. The test fails first for IL7-01 (it uses the v0.28 fixture) and then for this cause. |
| IL7-03 | `test_mig_manual.py::test_supplement_and_fixes_resolve_the_manual_actions` | 1 | test defect | Interim reading E-06 (`plan-amendments.md` finding 5; `plan-review.md` finding 5); `v0-migration@v1` PK-MIG-019; `repository-storage@v1` PK-STORE-013, PK-STORE-055; corpus `manual-actions` README ("the source file names differ from the target name by `_`, so E-06 does not add a second reason") | After the fixes of the test, the source `context/decisions/DEC-Same_Name.md` has the target `context/decisions/dec-same-name.md`, which equals the path of the other, deleted source `context/decisions/DEC-same-name.md` after case folding. E-06 makes that `migration.target-conflict` on every platform, so the expected exit code 0 contradicts the interim reading. The test fails first for IL7-01 (fixtures without applicability) and then for this cause. |

## 2. Return to implementation track

No implementation defect was found in this round. Nothing is returned.

For the record, in contract terms: for every input of this round the
observed codes, exit codes, outcomes, plans, and written bytes equal
what `v0-migration@v1`, the interim readings E-01 to E-06 and N-01 to
N-34, and the six frozen golden corpora state. In particular, a v0
decision record or process definition that converts to an item with
neither `spec.applicability` nor a valid label is reported with
`migration.converted-item-invalid` (constraint
`content-kinds.applicability-missing`), exit code 1, outcome `failed`,
empty `changes`, no file written (PK-MIG-018, PK-MIG-021,
`content-kinds@v1` PK-CONT-021).

## 3. Return to acceptance-test track

### IL7-01 — fixtures without applicability are not convertible

Test IDs (below `tests/acceptance/migration/`; `[*]` = every parameter
set that failed):

- `test_mig_apply.py`:
  `test_interactive_run_prints_plan_then_writes_after_confirmation[*]`,
  `test_interactive_run_declined_writes_nothing[*]`,
  `test_non_interactive_run_without_yes_is_refused[*]`,
  `test_source_changed_after_the_plan_makes_it_stale`,
  `test_yes_applies_the_plan_and_reports_every_change[*]`,
  `test_converted_items_are_at_their_kind_locations[*]`,
  `test_flat_skill_files_are_not_listed_and_stay_in_place`,
  `test_decision_record_front_matter_follows_the_field_mapping[*]`,
  `test_decision_record_body_starts_with_the_rationale`,
  `test_unmapped_fields_become_prefixed_annotations[*]`,
  `test_process_definition_follows_the_field_mapping[*]`,
  `test_skill_json_follows_the_field_mapping[*]`,
  `test_skill_files_are_byte_identical_copies[*]`,
  `test_converted_items_validate[*]`,
  `test_converted_items_are_served_by_get[*]`,
  `test_second_run_has_nothing_to_migrate[*]`,
  `test_run_after_commit_is_idempotent[*]`,
  `test_nothing_to_migrate_asks_no_confirmation_on_a_terminal`,
  `test_targets_follow_the_configured_content_directory`,
  `test_empty_and_null_values_leave_the_v1_field_unset`,
  `test_supersedes_uses_the_supplement_name_of_the_converted_item`
  (48), and also
  `test_converted_items_are_served_by_name_and_described` (see IL7-02).
- `test_mig_committed.py`:
  `test_client_dry_run_warns_about_the_uncommitted_target[*]`,
  `test_server_dry_run_and_real_run_are_refused[*]`,
  `test_refusal_comes_before_the_confirmation`,
  `test_staged_change_of_a_source_is_refused`,
  `test_every_failing_target_is_reported`,
  `test_after_commit_the_plan_applies_despite_untracked_notes`,
  `test_successful_apply_creates_no_backup` (9).
- `test_mig_history.py`:
  `test_apply_leaves_history_byte_identical`,
  `test_unreadable_file_elsewhere_is_a_warning`,
  `test_non_utf8_file_elsewhere_is_a_warning`,
  `test_untouched_counts_tracked_items_per_kind`,
  `test_every_other_v0_kind_is_counted_and_untouched`,
  `test_every_file_that_is_not_a_source_keeps_path_and_bytes[*]`,
  `test_templates_stay_byte_identical`,
  `test_no_v1_item_originates_from_history`,
  `test_history_is_not_reported_as_invalid_items`,
  `test_uncommitted_history_edit_neither_blocks_nor_changes` (18).
- `test_mig_manual.py`:
  `test_dry_run_reports_every_manual_action`,
  `test_affected_items_are_blocked_and_the_rest_is_planned`,
  `test_open_manual_action_fails_without_confirmation_or_write[*]`,
  `test_name_longer_than_80_blocks_until_the_supplement_names_it` (6),
  and also `test_supplement_and_fixes_resolve_the_manual_actions` (see
  IL7-03).
- `test_mig_options.py`:
  `test_converted_items_declare_the_current_content_api_version`,
  `test_dry_run_warns_about_each_leftover`,
  `test_apply_neither_moves_nor_deletes_leftovers`,
  `test_history_outside_v1_locations_is_not_a_leftover`,
  `test_no_leftover_when_context_is_not_the_content_directory` (5).
- `test_mig_plan.py`:
  `test_dry_run_text_prints_plan_to_stdout_and_writes_nothing`,
  `test_dry_run_json_carries_analysis_and_plan`,
  `test_items_name_kind_id_and_target`,
  `test_process_kind_and_legacy_api_version_are_recognized[*]`,
  `test_plan_binds_root_release_and_input_digests`,
  `test_plan_changes_carry_digests_of_sources_and_copies`,
  `test_every_dry_run_mode_plans_without_confirmation_or_write[*]`,
  `test_dry_run_modes_report_the_same_plan`,
  `test_dry_run_none_runs_the_command`,
  `test_templates_untracked_and_ignored_files_are_not_v0_content`,
  `test_artifact_of_another_kind_is_not_a_process_definition`,
  `test_supported_release_marker_is_reported[*]`,
  `test_absent_marker_is_reported_as_null`,
  `test_crlf_source_is_read_as_lf` (19).
- `test_mig_preservation.py`:
  `test_too_long_field_is_reported_and_short_field_is_annotated`,
  `test_unknown_field_is_kept_as_canonical_json_annotation`,
  `test_unknown_members_of_root_and_metadata_are_annotated`,
  `test_decision_record_fields_report_states_every_treatment[*]`,
  `test_process_fields_report`, `test_artifact_fields_report`,
  `test_skill_fields_report_and_no_annotations[*]`,
  `test_annotation_value_limit_is_4096_characters[4094-True]`,
  `test_annotation_key_limit_is_317_characters[281-True]`,
  `test_annotation_count_limit_is_64[62-True]`,
  `test_labels_that_are_not_valid_v1_labels_are_annotated`,
  `test_supplement_value_replaces_the_derived_value`,
  `test_supplement_name_replaces_the_derived_name`,
  `test_consequences_string_is_copied_and_body_kept_without_rationale`
  (17).
- `test_mig_version.py`:
  `test_result_envelopes_carry_the_reported_result_contract` (1).

Specification reference: `content-kinds@v1` PK-CONT-021 ("processkit
shall require every item to declare `spec.applicability`, at least one
label, or both. If an item declares neither, then validation shall fail
with `content-kinds.applicability-missing`"); `v0-migration@v1`
PK-MIG-018 (each validation error of a converted item is a
`migration.converted-item-invalid` manual action), PK-MIG-021 (an open
manual action: no confirmation, no write, exit code 1; the other items
still appear in the plan), PK-MIG-014 and `interfaces.yaml`
`field_mapping` (a value comes only from the v0 source, the supplement,
or a fixed value; the DecisionRecord and both ProcessSpecification
mappings have no row with the target `/spec/applicability`, only the
Skill mapping fixes it to `{"profiles": ["*"]}`; `/metadata/labels` is
copied only "when every key and value is a valid v1 label"),
`supplement.members.spec`. The frozen golden corpora state the decided
reading: every convertible decision record and process definition in
`v0.8-flat`, `v0.24-nested`, `v0.28-v2`, and `manual-actions` carries
either valid `metadata.labels` or `applicability` in its supplement
(for example `spec.v1.spec.applicability.profiles: ["*"]`).

Rationale: the shared fixtures of `tests/acceptance/helpers_migration.py`
and the test-local sources built from them are expected to convert, but
their converted items would declare neither `spec.applicability` nor a
label:

- the superseded decision record (`dec_old_text`, expected document
  `expected_dec_old`): no labels; the supplement holds only `triggers`;
- `simple_dec`: no labels; the default supplement holds only
  `triggers`. The same holds for test-local supplements passed to it
  (for example one that sets only `name` and `triggers`) and for a
  record whose only labels are not valid v1 labels: those labels are
  annotated, not copied, so the item has no label;
- the process definitions (`process_text`, `artifact_text`, expected
  documents `expected_process`, `expected_artifact`): no labels; the
  supplements of `process_supplement` and `artifact_supplement` hold
  `status`, `owner`, `workItemType`, `stateMachine` (and `summary`,
  `triggers`, `name` for the Artifact) but no `applicability`.

The decision record with `labels: {area: storage}` and both skills are
not affected. Because one such source is in every repository that
`build` creates, and in most repositories of `minimal`, each run reports
`migration.converted-item-invalid` (constraint
`content-kinds.applicability-missing`, pointer `/spec` of the converted
item) for those sources and exits with code 1. Tests that expect exit
code 0 or 4, a confirmation prompt, written files, or
`migration.nothing-to-migrate` on a second run therefore fail; tests
that expect an exact list of manual actions or a `convertible` status
of the unaffected items fail on the additional manual actions.

What the contract requires of the fixtures: every v0 decision record
and process definition that a test expects to convert shall give its
converted item applicability, either by valid v1 labels in
`metadata.labels` or by `applicability` in the `spec` member of its
supplement; the expected converted documents and the expected `fields`
entries shall follow from `field_mapping` for the chosen form (a
supplement value is part of the converted `spec`; copied labels are a
`mapped` row `/metadata/labels`). A source that a test wants blocked
for exactly one stated reason shall not also lack applicability, unless
the missing applicability is the stated reason.

### IL7-02 — name of a single served item

Test ID:
`test_mig_apply.py::test_converted_items_are_served_by_name_and_described`.

Specification reference: `mcp-context-serving@v1` `interfaces.yaml`
`tools` entry `get` (`data`: "the served item at the level
(content-kinds@v1 levels, members `disclosure.*`) with full `status`");
`mcp-context-serving@v1` `schemas/explain-result.schema.json` (`item`:
"The served item at level 0 with its full status", required `kind`,
`metadata`, `status`); `content-kinds@v1` `interfaces.yaml`
`levels.common_level_0` (`kind`, `metadata.name`, `metadata.namespace`,
...); `cli@v1` PK-CLI-040 (the CLI `data` is the tool's `data`).

Rationale: the test asserts `data.ref.name` for
`processkit get TYPE NAME -o json` and `data.item.ref.name` for
`processkit describe TYPE NAME -o json`. The contract gives a single
served item no `ref` member; its name is `metadata.name` (`data` for
`get TYPE NAME`, `data.item` for `describe`). `ref` belongs to the
entries of list and context results. The test also depends on the
fixtures of IL7-01.

### IL7-03 — fixture collides with a deleted source by case folding

Test ID:
`test_mig_manual.py::test_supplement_and_fixes_resolve_the_manual_actions`.

Specification reference: interim reading E-06
(`dev-notes/cycles/PK1-P7/plan-amendments.md`, finding 5: "A target that
collides with a deleted source by case folding or normalization is
`migration.target-conflict` on every platform";
`dev-notes/cycles/PK1-P7/plan-review.md`, finding 5);
`v0-migration@v1` PK-MIG-019; `repository-storage@v1` PK-STORE-013,
PK-STORE-055. The frozen corpus `manual-actions` avoids the case on
purpose (its README: "the source file names differ from the target name
by `_`, so E-06 does not add a second reason").

Rationale: the journey-6 fixture holds the two sources
`context/decisions/DEC-Same_Name.md` and
`context/decisions/DEC-same-name.md`. The test resolves their shared
target by giving the second source the supplement name
`dec-same-name-two` and expects exit code 0. The first source still
maps to `context/decisions/dec-same-name.md`, which equals the path of
the second source, a source that the plan deletes, after case folding.
Under E-06 that is `migration.target-conflict` for the first source,
exit code 1, on every platform. The expectation of a successful run
contradicts the interim reading. A fixture in which no target equals
another source path after case folding and NFC normalization (as in the
golden corpus) does not have this second reason. The test also depends
on the fixtures of IL7-01.

## 4. Contract defects for the integration owner

None in this round. No failure needed a decision between two readings:
PK-CONT-021 with PK-MIG-018, the `get` and `explain` result shapes, and
E-06 are each stated without contradiction, and the frozen golden
corpora agree with them.

One point is repeated here because IL7-01 shows its weight; it is
already recorded for the owner (`plan-amendments.md`, "Also for the
owner"; `implementation-log.md`, WP7-03) and is not a defect of this
round: every real v0 decision record and process definition without
valid labels needs `applicability` in its supplement before it
converts. The specification states it only through PK-CONT-021; neither
`field_mapping` nor the supplement example names `applicability`. A
sentence in `v0-migration@v2` (`supplement` or `field_mapping`: a row
"none -> /spec/applicability, supplement only, unless labels are
copied") would have prevented this round's 123 failures.
