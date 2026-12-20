# PK1-P1/P2 — integration loop 1: failure classification

Cycle standard §6, integration loop step 2. Phase branch `feat/pk1-p2-cli`
at `c3252088`. Acceptance run: 979 tests, 956 passed, 23 failed, 0 skipped.
The 23 failures form 11 findings. Nothing was fixed in this step.

Contract: the frozen versions `ontology@v1`, `repository-storage@v1`,
`content-kinds@v1`, `cli@v1`, `security@v1` and the consumed schemas, read
in the order schemas and fixtures, numbered requirements, journeys and
prose, together with the interim readings of `plan-amendments.md` (E-01,
E-02, N-03, F-07, N-21).

| Classification | Findings | Tests |
|---|---|---|
| implementation defect | 6 | 14 |
| test defect | 4 | 6 |
| contract defect | 1 | 3 |
| infrastructure failure | 0 | 0 |

## 1. Findings

Test paths are relative to `tests/acceptance/`.

| ID | Tests | Classification | Spec references | Rationale |
|---|---|---|---|---|
| IL1-01 | `cli/test_cli_apply.py::test_one_invalid_document_blocks_every_write`; `::test_apply_validates_documents_in_every_mode[--dry-run]`, `[--dry-run=server]`; `cli/test_cli_plans.py::test_signal_at_the_prompt_cancels_without_writing[SIGINT]`, `[SIGTERM]` | implementation defect | `cli@v1` `result-envelope.schema.json` (`changes`, `plan`); PK-CLI-029, PK-CLI-031; `interfaces.yaml` `result_envelope.members` | The schema makes `changes` "present exactly for writing commands". The envelope of `apply` that fails document validation, and of `format` interrupted at the prompt, has no `changes` member (and, when interrupted, no `plan` although one was computed). Exit codes, outcome, and diagnostics are right. |
| IL1-02 | `cli/test_cli_types_namespaces.py::test_api_resources_lists_the_registry` | test defect | `ontology@v1` J1 step 2, `interfaces.yaml` `inventory` (total 90), PK-MODEL-005; `cli@v1` `commands[api-resources].text_columns`; baseline N-07 | The test requires a concept named `Standard` in the registry. The registry holds exactly the 90 inventory concepts and `Standard` is not one of them (`content-kinds@v1`: "composition over Policy"). The text columns are concept name, plural, short name; a kind name in the text is not required, and how a kind that is no concept is shown is open (N-07). |
| IL1-03 | `cli/test_cli_types_namespaces.py::test_journey_13_create_in_a_namespace` | test defect | interim reading E-01; `content-kinds@v1` PK-CONT-020, `operations[create].templates` | The test expects `create container team-a --yes` to exit 0. Under E-01 it fails with `content-kinds.no-template`; the Container is arranged with a file write. |
| IL1-04 | `content_kinds/test_ck_process_decision.py::test_linear_process_with_gate_validates`; `::test_the_same_shortcut_is_fine_in_a_state_machine`; `::test_review_section_carries_the_full_gate` | contract defect | `content-kinds@v1` PK-PROC-012 and journey 10 steps 1 and 3 against `interfaces.yaml` `gates[].evidence[]`, `errors` `process-unknown-artifact`, and the `description` of `evidence[].artifact` in `process-specification.schema.json` | PK-PROC-012 fails gate evidence only when "no state of the process" declares the artifact, and journey 10 step 1 validates evidence `notes` on `review` to `published` with `notes` declared in `draft`. The interface catalog and a schema description say "of the transition's from state". Best reading: the numbered requirement (a schema description is not structure). Under it the implementation must change; the tests stand. The third test fails because the item is then served as invalid (PK-CONT-018). |
| IL1-05 | `ontology/test_ont_containers.py::test_duplicate_container_name_fails`; `ontology/test_ont_envelope.py::test_duplicate_name_in_one_namespace_fails`; `::test_name_is_stable_across_file_moves` | test defect | interim reading N-03 (F-03); `repository-storage@v1` PK-STORE-002, PK-STORE-045, PK-STORE-046, `kind_locations` | Each test places an item file in a subdirectory of a declared location and expects it to be read. Under N-03 locations are flat and a subdirectory holds no content. A second item of a name can only live in a file with another stem, which PK-STORE-046 also reports; ontology J3 step 3 is marked for correction. |
| IL1-06 | `ontology/test_ont_containers.py::test_container_requires_title_owner_and_lifecycle[title]`, `[owner]`, `[lifecycle]` | implementation defect | `ontology@v1` `interfaces.yaml` `errors.precedence`; `container.schema.json` (`spec.required`); PK-MODEL-046, PK-MODEL-064, PK-MODEL-061 | The precedence rule says that a missing required field that is also a schema violation is reported as `ontology.missing-field`. The CLI reports `ontology.schema-violation` at `/spec/<field>`. The row "missing envelope field" is narrower, but the precedence rule is unconditional and `relations.binding_fields` uses the code for non-envelope members too. |
| IL1-07 | `repository_storage/test_store_formats.py::test_yaml_outside_the_safe_subset_is_rejected[second-document]` | implementation defect | `repository-storage@v1` PK-STORE-052, `formats.markdown-front-matter.yaml_subset.forbidden` ("more than one document (--- or ... inside front matter)"); `security@v1` `input_limits.markdown_note` | A `...` line inside YAML front matter is a forbidden construct with the code `storage.unsafe-yaml`. The CLI reports `security.malformed-input`, which is for syntax errors only. |
| IL1-08 | `repository_storage/test_store_formats.py::test_text_rules_apply_to_project_configuration[bom]`, `[invalid-utf8]`, `[crlf]` | implementation defect | `repository-storage@v1` PK-STORE-048, PK-STORE-010, `formats.text.applies_to` ("and processkit.toml"); `security@v1` `input_limits.markdown_note` | The text rules apply to `processkit.toml`. A byte order mark and invalid UTF-8 are reported as `security.malformed-input` instead of `storage.invalid-encoding`; a carriage return is accepted without `storage.invalid-line-ending`. |
| IL1-09 | `repository_storage/test_store_layout.py::test_nested_repository_is_its_own_root` | test defect | `cli@v1` PK-CLI-008, PK-CLI-038, PK-CLI-039, PK-CLI-048, `root_selection`; `repository-storage@v1` journey 10 step 2 | The test runs `init` without `--root` inside a nested repository below an initialized root. PK-CLI-008 selects the nearest ancestor with `processkit.toml`, the outer root, so `cli.already-initialized` is the required result; discovery stops only at a device boundary. The journey only says the nested repository gets its own `processkit.toml`. |
| IL1-10 | `repository_storage/test_store_paths.py::test_symlink_to_a_file_outside_the_content_directory` | implementation defect | `repository-storage@v1` `interfaces.yaml` `paths.roots` ("item paths and names: the content directory"), `paths.rejected`, PK-STORE-013, PK-STORE-055 | The root of an item path is the content directory. A link in a declared location whose target is inside the repository but outside the content directory is `storage.symlink-escape`. The CLI reads and serves the target. |
| IL1-11 | `repository_storage/test_store_writes.py::test_results_are_attributed_to_the_head_commit[command5]` | implementation defect | `cli@v1` `result-envelope.schema.json` (`revision`), `commands[version].repository` (the only command with null root and revision); `repository-storage@v1` PK-STORE-041, PK-STORE-062, journey 9 | `revision` is null only "when the command selected no repository root". `config view -o json` in a repository reports the selected `root` and a null `revision`. |

Notes for the integration owner:

- IL1-04 is a contract defect under cycle standard §7. The affected work
  is the gate-evidence rule only. The contract-terms text for the
  implementation track is at the end of section 2 and is held until the
  owner confirms the reading. Proposed specification change for
  `content-kinds@v2`: align `interfaces.yaml` (`gates[].evidence[]`,
  `errors` `process-unknown-artifact`) and the schema description with
  PK-PROC-012.
- IL1-06 rests on the precedence rule of the `ontology@v1` errors table.
  If the owner reads "missing envelope field" as the limit of
  `ontology.missing-field`, the finding becomes a contract defect and the
  tests change instead.
- IL1-05: the acceptance test
  `ontology/test_ont_envelope.py::test_same_name_in_another_container_is_valid`
  passes only because its second file is in a subdirectory and is not
  read. It asserts the opposite of N-03 and is returned with IL1-05.
- No failure was an infrastructure failure; every failure reproduces.

## 2. Return to implementation track

Expected and observed behaviour in contract terms. All commands run in an
initialized, committed repository unless stated.

### IL1-01 — `changes` is missing from envelopes of writing commands

Contract: `cli@v1` `schemas/result-envelope.schema.json` — `changes` is
"present exactly for writing commands ... Empty with a dry run and on
refusal"; `plan` is "present exactly for writing commands ... once a plan
was computed". PK-CLI-031: with `-o json` or `-o yaml` the envelope carries
the files actually changed in `changes`. PK-CLI-029: on SIGINT or SIGTERM
the command reports `cli.interrupted`, outcome `cancelled`, and every file
it already changed in `changes`. `interfaces.yaml` `result_envelope.members`
lists `changes (writing commands)`.

Expected: every envelope that `init`, `create`, `apply`, or `format`
writes has the member `changes`, an array, also when the command fails
before a plan exists; it is `[]` when no file was changed. `plan` is
present once the plan was computed, whatever happens afterwards.

Observed:

- `processkit apply -f VALID.json -f INVALID.json --yes -o json`, where
  the second document fails validation: exit code 1, outcome `failed`, no
  file written (correct), but the envelope has no `changes` member.
  Expected `"changes": []`.
- `processkit apply -f INVALID.json --dry-run -o json` and the same with
  `--dry-run=server`: exit code 1 (correct), no `changes` member. Expected
  `"changes": []`.
- `processkit format -o json` with standard input on a terminal and a plan
  that requires confirmation, SIGINT or SIGTERM delivered while the
  command waits at the prompt: exit code 130 or 143, outcome `cancelled`,
  `cli.interrupted` with category `cancelled`, no file written (all
  correct), but the envelope has neither `changes` nor `plan`. Expected
  `"changes": []` and the computed plan in `plan`.

The rule follows from the schema, not from these three invocations: check
every path on which a writing command writes an envelope without a plan,
including usage errors reported under amendment F-07.

### IL1-06 — a missing required member of a Container `spec`

Contract: `ontology@v1` `interfaces.yaml` `errors.precedence`: "when a
missing required field is also a schema violation, ontology.missing-field
is reported; a specific code always replaces ontology.schema-violation for
the same JSON pointer". `schemas/container.schema.json` requires
`spec.title`, `spec.owner`, and `spec.lifecycle` (PK-MODEL-046,
PK-MODEL-064). Diagnostics per PK-MODEL-061.

Input: a Container file `context/ontology/containers/unit.json` that is
valid except that `spec.title`, or `spec.owner`, or `spec.lifecycle` is
absent. Command: `processkit validate -o json`.

Expected: exit code 1; a diagnostic with code `ontology.missing-field`,
severity `error`, category `validation`, `file`
`context/ontology/containers/unit.json`, and `pointer` `/spec/title`
(`/spec/owner`, `/spec/lifecycle`).

Observed: exit code 1 with `ontology.schema-violation` at the same file
and pointer, and no `ontology.missing-field`. This is reading 3 of wave 3
in the implementation log; it does not hold against the precedence rule.
Other violations of the Container schema, for example a `spec.discriminator`
of another parent, stay `ontology.schema-violation`.

### IL1-07 — a document end marker inside YAML front matter

Contract: `repository-storage@v1` PK-STORE-052 and `interfaces.yaml`
`formats.markdown-front-matter.yaml_subset`: forbidden constructs include
"more than one document (--- or ... inside front matter)"; `on_forbidden`
is `storage.unsafe-yaml`, and nothing is expanded or executed.
`security@v1` `input_limits.markdown_note` keeps
`security.malformed-input` for a syntax error inside front matter.

Input: a DecisionRecord `context/decisions/<name>.md` whose YAML front
matter is otherwise valid and contains a line that is exactly `...`
followed by further mapping content (for example before the `spec:` key).
Command: `processkit validate -o json`.

Expected: exit code 1; one diagnostic `storage.unsafe-yaml`, category
`validation`, `file` the decision record, bounded as PK-SEC-022 requires;
the item is not served; other items are served unchanged.

Observed: exit code 1 with `security.malformed-input` for that file and no
`storage.unsafe-yaml`.

### IL1-08 — text rules for `processkit.toml`

Contract: `repository-storage@v1` PK-STORE-048: a text file that is not
valid UTF-8 or starts with a byte order mark is rejected with
`storage.invalid-encoding`; a text file that contains a carriage return
(U+000D) is rejected with `storage.invalid-line-ending`; both are
validation failures. `interfaces.yaml` `formats.text.applies_to`: "every
file processkit reads from a declared location, and processkit.toml".
`security@v1` `input_limits.markdown_note` assigns encoding failures to
the storage codes; PK-SEC-022 allows one diagnostic per failing input.

Command: `processkit validate -o json` after one of these changes to an
otherwise valid `processkit.toml`.

| Change to `processkit.toml` | Expected | Observed |
|---|---|---|
| the bytes EF BB BF are put before the content | exit 1, `storage.invalid-encoding`, category `validation` | exit 1, `security.malformed-input` |
| a comment line with the byte E9 (not valid UTF-8) is appended | exit 1, `storage.invalid-encoding`, category `validation` | exit 1, `security.malformed-input` |
| every LF is replaced by CR LF | exit 1, `storage.invalid-line-ending`, category `validation` | exit 0, no diagnostic |

### IL1-10 — a symbolic link that leaves the content directory

Contract: `repository-storage@v1` `interfaces.yaml` `paths.roots`: the
root of "item paths and names" is the content directory (the repository
root is the root only of document source matches, `processkit.toml`, and
`processkit.lock`). `paths.rejected`: "a symbolic link whose target
resolves outside the root" is `storage.symlink-escape`; `paths.allowed`:
"a symbolic link whose target is a regular file inside the root";
`paths.category.found_in_repository`: validation, and the file is not
read. PK-STORE-013, PK-STORE-055.

Input: `fixtures/link.json` at the repository root, a valid Standard named
`link`; `context/standards/link.json` is a symbolic link to it. Command:
`processkit validate -o json`.

Expected: exit code 1; `storage.symlink-escape`, category `validation`,
`file` `context/standards/link.json`; the target is not read, no content
of the target appears in the output, and the item is not served.

Observed: exit code 0, outcome `succeeded`; the Standard `link` is
validated and served through the link. A link whose target is outside the
repository is rejected correctly, and a link whose target is a regular
file inside the content directory is correctly allowed.

### IL1-11 — `config view` reports no revision

Contract: `cli@v1` `schemas/result-envelope.schema.json`: `revision` is
the working-copy revision "or null when the command selected no
repository root". `interfaces.yaml` `commands[version].repository`: "not
required; root and revision are null"; no other command has this
exemption. `repository-storage@v1` PK-STORE-041, PK-STORE-062,
`schemas/revision.schema.json`.

Command: `processkit config view -o json` in a clean, committed
repository.

Expected: exit code 0; `root` is the repository root; `revision` is
`{"commit": "<full object name of HEAD>", "uncommitted": false}`.

Observed: exit code 0; `root` is the repository root; `revision` is
`null`. `validate`, `get`, `describe`, and `api-resources` report the
revision correctly.

The same schema sentence applies to every envelope with a non-null
`root`. Seen in passing and not otherwise judged here: the envelope of a
refused `init` on an initialized root, and of `validate` that fails on
`processkit.toml`, also carry a `root` with `revision` null.

### Held until the owner decides IL1-04 (contract defect) — gate evidence

Not released as an implementation defect. If the owner confirms the
reading below, this text applies as written.

Contract: `content-kinds@v1` PK-PROC-012: "If an input or a Gate's
evidence names an artifact that no state of the process declares, then
validation shall fail with `content-kinds.process-unknown-artifact`."
Journey 10 step 1 expects a process to validate whose Gate on the
transition `review` to `published` names the evidence artifact `notes`,
which only the state `draft` declares. Against it: `interfaces.yaml`
`gates[].evidence[]` and `errors` `process-unknown-artifact`, and the
description of `evidence[].artifact` in
`schemas/process-specification.schema.json`, which say "of the
transition's from state". Reading: the numbered requirement governs.

Input: the ProcessSpecification of journey 10 step 1 (states `draft`,
`review`, `published`; `draft` declares the produced artifact `notes`; the
Gate on `review` to `published` has evidence with `artifact` `notes`), a
Role `release-manager`, and the Standard the input references. Commands:
`processkit validate -o json`; `processkit get proc release-checklist
--section review -o json`.

Expected: `validate` exits with 0, with `shape` `linear` and equally with
`shape` `state-machine` and an added transition `draft` to `published`.
`get` returns `disclosure.section` with the state `review`, its outgoing
transition, and the full Gate (`content-kinds@v1` `levels`
ProcessSpecification level 2; journey 10 step 3). Evidence that names an
artifact no state declares still fails with
`content-kinds.process-unknown-artifact`.

Observed: `validate` exits with 1 and reports
`content-kinds.process-unknown-artifact` at
`/spec/stateMachine/transitions/1/gates/0/evidence/0/artifact`,
constraint PK-PROC-012; `get` then serves the item as invalid, with
`disclosure.level` only.

## 3. Return to acceptance-test track

Test IDs are relative to `tests/acceptance/`. Each test changes through
this route only and is not weakened.

### IL1-02 — the registry listing of `api-resources`

Test:
`cli/test_cli_types_namespaces.py::test_api_resources_lists_the_registry`

Spec: `ontology@v1` journey J1 step 2 and `interfaces.yaml` `inventory`
(total 90; PK-MODEL-005); `cli@v1` `interfaces.yaml`
`commands[api-resources]` (`mcp_equivalent: ontology()`, `text_columns`);
`content-kinds@v1` `interfaces.yaml` `kinds[Standard].ontology`.

Rationale: the data of `api-resources` is the ontology registry, whose
`concepts` are exactly the 90 inventory concepts. `Standard` is a content
kind, "composition over Policy", and is not in the inventory, so the
assertion that `Standard` is a concept name contradicts J1 ("exactly 90
entries ... matching the inventory names"). The text columns are concept
name, plural, short name, and definition or instance; the contract does
not require a kind name that is no concept name to appear in the text
output, and how such a kind's row is labelled is open (baseline N-07).
The plural `standards` and the short name `std` are contract
(`type_names`) and may be asserted; `Policy` is a concept and may be
asserted.

### IL1-03 — journey 13 creates a Container with `create`

Test:
`cli/test_cli_types_namespaces.py::test_journey_13_create_in_a_namespace`

Spec: interim reading E-01 (`plan-amendments.md`); `content-kinds@v1`
PK-CONT-020 and `interfaces.yaml` `operations[create].templates`.

Rationale: `ontology@v1` publishes no Container template, so
`processkit create container team-a --yes` fails with
`content-kinds.no-template` (category usage, exit code 2). The interim
reading replaces journey 13 step 1: the test arranges the Container
`team-a` with a file write at `context/ontology/containers/team-a.json`.
The rest of the journey is unchanged. A separate assertion of the E-01
result is in order.

### IL1-05 — tests that rely on subdirectories of a declared location

Tests:

- `ontology/test_ont_containers.py::test_duplicate_container_name_fails`
- `ontology/test_ont_envelope.py::test_duplicate_name_in_one_namespace_fails`
- `ontology/test_ont_envelope.py::test_name_is_stable_across_file_moves`
- also, although it passes:
  `ontology/test_ont_envelope.py::test_same_name_in_another_container_is_valid`

Spec: interim reading N-03 with amendment F-03 (`plan-amendments.md`);
`repository-storage@v1` PK-STORE-002, PK-STORE-045, PK-STORE-046,
`interfaces.yaml` `kind_locations` and
`location_rules.name_matches_file.consequence`.

Rationale: under N-03 a declared location is flat: the item file of a
Standard is `standards/<name>.json`, of a Container
`ontology/containers/<name>.json`. A file in a subdirectory of a location
is at no declared path and is not content (PK-STORE-002), so it can
neither cause a duplicate nor be served.

- Duplicate Container and duplicate name: the second item must be a file
  directly in the location. Its stem then differs from `metadata.name`, so
  PK-STORE-046 requires `storage.location-mismatch` for that file as well.
  The test asserts `ontology.duplicate-container` or
  `ontology.duplicate-name` and must accept the location mismatch beside
  it.
- Name stable across file moves: ontology J3 step 3 (a move "to another
  path within the declared standards location") is the step N-03 marks for
  correction in `ontology@v2`. With flat locations no such move exists
  that keeps the stem. The test cannot assert that an item in a
  subdirectory is validated and served; the step has no acceptance test
  until the specification is corrected.
- Same name in another Container: N-03 states that the same kind and name
  in any namespace is `ontology.duplicate-name`. The test asserts the
  opposite (J3 step 2, second half, also marked for correction) and passes
  only because its second file is in a subdirectory. It must arrange the
  second file directly in the location and expect
  `ontology.duplicate-name`.

### IL1-09 — `init` without `--root` in a nested repository

Test:
`repository_storage/test_store_layout.py::test_nested_repository_is_its_own_root`

Spec: `cli@v1` PK-CLI-008, PK-CLI-038, PK-CLI-039, PK-CLI-048,
`interfaces.yaml` `root_selection`; `repository-storage@v1` journey 10
step 2, PK-STORE-001.

Rationale: the test runs `processkit init` without `--root` in a nested
repository whose parent directory is an initialized root. PK-CLI-008
selects, for every command, the nearest ancestor of the current directory
that contains `processkit.toml`; `init` uses the current directory only
when no ancestor has one. Discovery stops at a filesystem (device)
boundary only (PK-CLI-039), not at a Git boundary. The selected root is
therefore the outer repository, and PK-CLI-038 requires
`cli.already-initialized` (refusal, exit code 4). The arrangement
contradicts the contract. Journey 10 step 2 only says that `sub/` is
given its own `processkit.toml`: the test arranges it with
`processkit init --root <nested directory>` (an explicit `--root` is first
in the order of PK-CLI-008, and PK-CLI-048 exempts `init` from the
failure for a directory without `processkit.toml`) or with a file write.
The assertions of step 2 (`get Standard --root sub` reads only the nested
repository's content) are unchanged.

### IL1-04 — no change (contract defect, for information)

The tests `test_linear_process_with_gate_validates`,
`test_the_same_shortcut_is_fine_in_a_state_machine`, and
`test_review_section_carries_the_full_gate` of
`content_kinds/test_ck_process_decision.py` agree with
`content-kinds@v1` PK-PROC-012 and journey 10, which the hierarchy
supports against the "from state" wording of `interfaces.yaml`. They stay
as they are unless the owner decides the other reading.
