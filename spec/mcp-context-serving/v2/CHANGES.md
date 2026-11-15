# mcp-context-serving@v2 — changes from mcp-context-serving@v1

Rationale: owner decision 2026-11-14 on issue #220 (generated repository
files are the default route; one selection per repository feeds MCP and
generation), OD-19 (self-contained tool schemas that validating clients
accept), and OD-71 (request-rate load model for the concurrency
objective).

## Requirements

Added:

- PK-MCP-093: per-tool self-contained `inputSchema` and `outputSchema`
  (`schemas/input-<tool>.schema.json`, `schemas/output-<tool>.schema.json`).
- PK-MCP-094: validating clients with an empty schema registry accept every
  result, including `isError` results.
- PK-MCP-095: `[selection]` keys `profiles`, `languages`,
  `[[selection.exclude]]` `item` and `reason`;
  `mcp-context-serving.selection-unknown-profile`.
- PK-MCP-096: the consumption set, used by stdio, the CLI, and
  `repository-generation@v1`.
- PK-MCP-097: stdio and the CLI pin the selected profiles;
  `mcp-context-serving.profile-outside-selection`.
- PK-MCP-098: `excluded.selection` (`count`, `digest`) and the reason
  `selection`.
- PK-MCP-099: `mcp-context-serving.exclusion-final` and
  `mcp-context-serving.exclusion-unknown-item`.
- PK-MCP-100: the shared server does not apply the selection.
- PK-MCP-101: the selection never changes what the repository provides
  downstream.

Changed:

- PK-MCP-058: each result validates against its tool's output schema
  (OD-19).
- PK-MCP-060: entry `status` in the shape of `ontology@v2`, whose
  provenance is that of `inheritance@v2` (adds `visibility`).
- PK-MCP-065: `explain` `applicability` adds `withinSelection` and
  `exclusionReason`.
- PK-MCP-070: every value the briefing takes from an item is rendered on
  one line by `briefing.format.single_line_text`, the home of the rule
  that `repository-generation@v1` cites.
- PK-MCP-073: an item that an applied exclusion names is reported with the
  reason `selection` instead of `profile` or `pinned-profile`; with
  `excluded` true, `list` also pages selection-excluded entries.
- PK-PERF-003: open-loop request rate, one `get_context` per second for
  each of 50 principals (OD-71).
- PK-MCP-059, PK-MCP-066, PK-MCP-071, PK-MCP-085, PK-MCP-087: citations
  only (`cli@v2`, `security@v2`); behaviour unchanged. The tool contract
  version becomes `mcp.processkit.projectious.work/v2` (`interfaces.yaml`
  `protocol`).

Retired:

- PK-PROD-023 (no generated harness outputs), replaced by
  `repository-generation@v1` PK-PROD-027. It stays listed under "Retired
  requirements" in `requirements.md`.

## Files

- `SPEC.toml`: version 2, draft, supersedes, roadmap PK1-P11 and PK1-P13,
  issues 220 and 219, decisions `owner 2026-11-14 #220`, OD-19, OD-71.
- `requirements.md`: the requirements above; scope and "Agent interface"
  text; new sections "Tool schemas", "Selection", "Retired requirements".
- `interfaces.yaml`: `schemas` list; `commands` (stdio `--profile` against
  the selection; shared server ignores it); `protocol` (contract version
  v2, `tool_schemas`, `validating_clients`); `briefing`, `tools`,
  `tool_results`, `entries`, `resources`, `prompts`, `matching`,
  `pinning`, `normalization`, `cache_key`, `pagination`,
  `briefing.format.single_line_text`,
  `configuration`, `health` (project-configuration check on stdio),
  `diagnostics`, `errors` (four new codes), `prohibitions`,
  `performance` (open-loop `method.concurrency`, objective text); new
  section `selection`; citations of the v2 versions.
- `journeys.md`: journeys 13 (validating client, release journey 5), 14
  (selection pin), 15 (exclusions), 16 (`--profile` and the selection);
  journeys 1, 3, 4, and 12 updated for the per-tool schemas, the new
  `explain` members, and the request-rate load model.
- `overview.md`: owner goal and purpose of version 2 (MCP as the
  additional route), boundaries citing the v2 versions, governing
  decisions, design notes.
- `schemas/context-result.schema.json`, `schemas/list-result.schema.json`,
  `schemas/explain-result.schema.json`: self-contained; `excluded.selection`
  and reason `selection`; `withinSelection` and `exclusionReason`;
  embedded `ontology@v2` status with `inheritance@v2` provenance and the
  `cli@v2` diagnostic; new `$id` under
  `https://schemas.projectious.work/processkit/v1/mcp-context-serving/v2/`.
- `schemas/project-config.schema.json`: `[selection]` table; new `$id`
  under the same prefix.
- New: `schemas/input-get_context.schema.json`,
  `schemas/input-list.schema.json`, `schemas/input-get.schema.json`,
  `schemas/input-explain.schema.json`,
  `schemas/input-validate.schema.json`,
  `schemas/input-ontology.schema.json`,
  `schemas/output-get_context.schema.json`,
  `schemas/output-list.schema.json`, `schemas/output-get.schema.json`,
  `schemas/output-explain.schema.json`,
  `schemas/output-validate.schema.json`,
  `schemas/output-ontology.schema.json`.
- Removed: `schemas/tool-inputs.schema.json` and
  `schemas/tool-result.schema.json`, replaced by the per-tool files.

Every other file is byte-identical to `mcp-context-serving@v1`.
