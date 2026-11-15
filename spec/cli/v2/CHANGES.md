# cli@v2 — changes from cli@v1

Rationale: owner decision 2026-11-14 on issue #220 (standards delivery by
pull request). The CLI gains `generate`, the provisional `deliver`, and
`migrate --from standards`; `validate` also checks generated files; the
result contract moves to `cli.processkit.projectious.work/v2`. Everything
about `deliver` is provisional until the owner decides the delivery trigger
model (Q4, `OPEN-cli-v2-01`).

## Requirements

Added:

- PK-CLI-056: `generate` command contract (no operands, `--dry-run`,
  `--yes`, plan and changes, generate-result data, no network, `-o name`
  not applicable).
- PK-CLI-057 (provisional): `deliver` command contract (`--release`
  required, `--target`, `--report-out`, no plan or changes, deliver-result
  data).
- PK-CLI-058: `migrate --from v0|standards`, `--ref` only with `--from
  standards`, one envelope `command` `migrate`.
- PK-CONFIG-010: key ownership per layer for the keys of `inheritance@v2`,
  `mcp-context-serving@v2`, `repository-generation@v1`, and (provisional)
  `pull-request-delivery@v1`; confidential values redacted in
  `config view`.

Changed:

- PK-CLI-004: `generate` writes repository files; `deliver` (provisional)
  writes remote state only; both support `--dry-run`.
- PK-CLI-006: no command stages, commits, merges, rebases, pushes, or
  switches branches in a working copy; only `deliver` (provisional) opens
  pull requests, in remote targets.
- PK-CLI-008, PK-CLI-048: `migrate --from standards` uses the current or
  named directory without `processkit.toml`, like `init`.
- PK-CLI-021: non-resource commands add `generate` and `deliver`.
- PK-CLI-034: `generate` confirms per PK-CLI-014; `deliver` (provisional)
  always confirms before its first forge write.
- PK-CLI-043: `validate` of the whole repository includes the generation
  check (`repository-generation@v1` PK-GEN-018).
- PK-CLI-052: `--dry-run` meanings for `deliver` (provisional).
- PK-OUT-006: envelope `apiVersion` `cli.processkit.projectious.work/v2`;
  `partial` outcome rule for `deliver` (provisional).
- PK-CLI-036, PK-CLI-038, PK-CLI-044, PK-CLI-049, PK-CLI-051,
  PK-CLI-053: citations only (`repository-storage@v2`, `inheritance@v2`,
  `ontology@v2`); behaviour unchanged.

Retired: none.

## Files

- `SPEC.toml`: version 2, draft, supersedes `cli@v1`, roadmap PK1-P11 and
  PK1-P12, issue 220, decision `owner 2026-11-14 #220`.
- `requirements.md`: the requirements above; command table rows
  `generate`, `deliver`, `validate`, `migrate`; new section "Generation,
  delivery, and migration from vendored standards"; configuration layer
  list; citations of the v2 versions.
- `interfaces.yaml`: `command_style` (non-resource commands, no `check`
  verb); `writing_options` (`generate`, `deliver`); `commands` (new
  entries `generate` and `deliver`, changed `validate`, `fetch`,
  `migrate`, `version` values); `writing_commands` (`generate`,
  `remote_only`); `git_boundary`; `offline_reads`; `result_envelope`
  (v2, `command_values`, `deliver` members and outcome); `plan`
  (`operations`); `diagnostics` (scope `target`, next action
  `run-generate`); `errors` requirement list; `interactivity`;
  `configuration` (keys added in v2, `delivery.*` keys); `root_selection`;
  `files` (`.gitignore` from `migrate --from standards`); `open`
  (`OPEN-cli-v2-01`); citations of the v2 versions.
- `journeys.md`: journey 1 reports the v2 contract versions; journeys 15
  (`generate`), 16 (`migrate --from standards`), and 17 (`deliver`,
  provisional) are new; citations of the v2 versions; component-test notes
  for PK-CLI-006 and the `deliver` outcome.
- `overview.md`: version 2 summary, boundaries citing the v2 versions and
  the two new slugs, governing decision of 2026-11-14, owner decisions
  applied, version 2 design notes, open questions.
- `schemas/diagnostic.schema.json`: `scope` adds `target`; `nextAction`
  adds `run-generate`; new `$id`
  `https://schemas.projectious.work/processkit/v1/cli/v2/diagnostic.schema.json`.
- `schemas/result-envelope.schema.json`: `apiVersion` const
  `cli.processkit.projectious.work/v2`; `command` adds `generate` and
  `deliver`; `plan` and `changes` descriptions; new `$id`
  `https://schemas.projectious.work/processkit/v1/cli/v2/result-envelope.schema.json`.
- `schemas/plan.schema.json`: `operation` adds `generate`; new `$id`
  `https://schemas.projectious.work/processkit/v1/cli/v2/plan.schema.json`.
- `schemas/version.schema.json`: `resultContractVersion` const
  `cli.processkit.projectious.work/v2`; descriptions name the v2 contract
  versions and `ontology@v2`; new `$id`
  `https://schemas.projectious.work/processkit/v1/cli/v2/version.schema.json`.

Every other file is byte-identical to `cli@v1`.
