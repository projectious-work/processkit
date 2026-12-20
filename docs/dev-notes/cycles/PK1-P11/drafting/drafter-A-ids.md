# Drafter A: settled IDs and interface keys (interim, 2026-11-14)

Numbering follows spec-architecture.md 3.3 and 3.4 exactly.

## mcp-context-serving@v2

- PK-MCP-093: every tools/list `inputSchema`/`outputSchema` is self-contained (only same-document `#/...` `$ref`), published as `schemas/input-<tool>.schema.json` / `schemas/output-<tool>.schema.json`. Keys: `protocol.tool_schemas`, `tools[].input`, `tools[].output`.
- PK-MCP-094: a client that validates `structuredContent` against `outputSchema` offline with an empty schema registry accepts every result, also `isError` ones (journey: `mcp` Python SDK 2.3.0). Keys: `protocol.validating_clients`.
- PK-MCP-095: `[selection]` keys `profiles`, `languages` (lists of profile names, default `[]`), `[[selection.exclude]]` `item` (typed name), `reason` (1..600 chars); P = profiles union languages; unknown profile -> `mcp-context-serving.selection-unknown-profile` (validation/configuration). Keys: `selection.keys`, `schemas/project-config.schema.json` `selection`.
- PK-MCP-096: consumption set = effective item set (inheritance@v2 PK-INH-046), within P when P is not empty (PK-MCP-074), minus items named by an applied exclusion; used by stdio, the CLI read commands, and repository-generation@v1. Keys: `selection.consumption_set`.
- PK-MCP-097: stdio and CLI pin P when no `--profile` is given and P is not empty; `mcp serve --stdio --profile Q` with Q not a subset of non-empty P refuses to start with `mcp-context-serving.profile-outside-selection` (usage, exit 2). Keys: `selection.pin`, `commands[stdio].options.--profile`.
- PK-MCP-098: `excluded.selection` = `{count, digest}` in get_context/list results while the selection applies and declares at least one applied exclusion; `digest` = `sha256:` of RFC 8785 of the sorted array of applied exclusion typed names; `excluded.items[]` entries with reason `selection` only when `excluded` is true. Keys: `selection.reporting`, context-result `$defs/excluded/selection`.
- PK-MCP-099: exclusion naming a final item (spec.final true, or any rule final true) -> `mcp-context-serving.exclusion-final` (validation/configuration; error in validate, warning elsewhere) and not applied; exclusion naming no item -> `mcp-context-serving.exclusion-unknown-item` (warning/configuration). Keys: `errors.owned`.
- PK-MCP-100: the shared server (`--http`) applies no part of the selection. Keys: `selection.shared_server`.
- PK-MCP-101: the selection never changes the effective item set the repository provides downstream (inheritance@v2 PK-INH-046) nor what `validate` checks. Keys: `selection.downstream`.
- Changed: PK-MCP-058 (per-tool output schema), PK-MCP-065 (`applicability.withinSelection` boolean, `applicability.exclusionReason` string|null), PK-PERF-003 (open loop, 1 req/s per principal, 50 principals). Retired: PK-PROD-023.

## inheritance@v2

- PK-INH-063: `[[upstream]] track` = `major|minor|patch|pin`; absent -> `minor` if `ref` matches `^v(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)$`, else `pin`; meaning of each value as an "admits release R against locked release L" relation; given and not `pin` with a non-release ref -> `inheritance.track-ref-invalid` (validation/configuration; error in validate, warning elsewhere). fetch/lock/serving ignore `track`. Keys: `configuration.upstream_table.keys[track]`, `tracking`.
- PK-INH-064: `[downstream] visibility` (`public|internal`, default `internal`), `public`, `internal` (typed-name lists, default `[]`); classification of local items. Keys: `configuration.downstream_table.keys`, `classification`.
- PK-INH-065: effective visibility: origin classification at the locked commit, tightened by every `internal` list along the chain, restricted implies internal, override = most restrictive of overridden and overriding, merged identical candidates = most restrictive; reported as `status.provenance.visibility` (via changed PK-INH-055). Keys: `classification.effective`, `results.provenance.fields.visibility`.
- PK-INH-066: `inheritance.visibility-widened` (validation/configuration: `public` names an inherited item, an item an upstream classifies internal, or a restricted item; mark has no effect) and `inheritance.visibility-unknown-item` (warning/configuration). Keys: `errors.owned`.
- Changed: PK-INH-002 (deliver computes target locks by the same rules from data read through the forge port), PK-INH-003 (upstream reads only by `fetch` and, for its targets, `deliver`), PK-INH-034 (credential rule scoped to `fetch`; `deliver` uses pull-request-delivery@v1 credentials), PK-INH-055 (provenance `visibility`).

## Final (committed)

- mcp-context-serving@v2: 321ffe28 on spec/220-mcp-context-serving-v2. Also changed: PK-MCP-060 (provenance of inheritance@v2) and PK-MCP-073 (reason `selection` takes precedence); citation-only changes PK-MCP-059, -066, -071, -085, -087.
- inheritance@v2: 7760c630 on spec/220-inheritance-v2. Citation-only changes PK-INH-040, -044, -054. Open points: OPEN-inheritance-v2-01 (class set), OPEN-inheritance-v2-02 (trigger model).
