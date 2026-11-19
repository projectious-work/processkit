# Drafter B: settled IDs and interface keys (final, 2026-11-14)

Numbering follows spec-architecture.md 3.1, 3.5, 3.6. Keys are paths in the
version's `interfaces.yaml`.

## repository-generation@v1 (branch spec/220-repository-generation-v1, commit 5d069e61)

- PK-PROD-027: committed harness-readable files (instruction-file blocks, Agent Skills) are the default route; MCP is additional. Keys: `product`.
- PK-GEN-001: `[generation]` table and keys `instruction-files` (default ["AGENTS.md"]), `skill-links` ([]), `always-on-budget-bytes` (4096, 1024..65536), `upstreams` (all declared), `allow-internal` (false); absent table = no generation, no drift check; present empty table = all defaults. Keys: `configuration.generation`, `schemas/generation-config.schema.json`.
- PK-GEN-002: closed instruction-file set AGENTS.md, CLAUDE.md, GEMINI.md, .github/copilot-instructions.md; path rules for instruction files, skill-links, every generated path -> `generation.forbidden-path`. Keys: `instruction_files`, `path_rules`.
- PK-GEN-003: marker lines `<!-- BEGIN PROCESSKIT source=<s> version=<ref-enc> commit=<12hex>; generated, do not edit -->` / `<!-- END PROCESSKIT source=<s> -->`; recognition by source only (metadata optional, any value); one block per generated upstream per file; outside text byte-identical. Keys: `markers`.
- PK-GEN-004: in-place update, append missing (upstream-name order, one empty line before each), remove stale blocks (also from unconfigured closed-set regular files; a symlinked unconfigured file is skipped), create absent file, delete a file left with zero bytes. Keys: `placement`, `instruction_files`.
- PK-GEN-005: `generation.marker-invalid` (evidence.reason unpaired|duplicated|nested|out-of-order|malformed, evidence.line); encoding failures use storage codes; generate writes nothing. Keys: `markers.invalid`.
- PK-GEN-006: block body bytes; rule lines = the always-on renderer of mcp-context-serving@v2 briefing for the upstream's Standards (one renderer, single-line text rule). Keys: `block_format`, `single_line_text`.
- PK-GEN-007: one budget per instruction file over all blocks; `generation.always-on-over-budget` {bytes, budget}; nothing truncated. Keys: `budget`.
- PK-GEN-008: `[publish] skill-prefix` (^[a-z][a-z0-9]*(-[a-z0-9]+)*-$, <=32); `generation.skill-prefix-missing|conflict|mismatch`; read from the origin repository's processkit.toml at its locked commit. Keys: `configuration.publish`, `skill_prefix`.
- PK-GEN-009: generated Skills = Skills of the input set; name > 64 chars -> `generation.skill-name-invalid` (warning, left out). Keys: `skills.selection`.
- PK-GEN-010: SKILL.md rendering (front matter name/description, generated-skill marker line with source/version/commit, body), extra files verbatim, no execute bit, never run (Q1 script). Keys: `skills.layout`, `skills.skill_md`.
- PK-GEN-011: `references/<name>.md` (or `<namespace>.<name>.md`) per Standard dependency in the input set. Keys: `standard_rendering`.
- PK-GEN-012: relative symbolic links `<link-dir>/<skill>` -> `../`*depth + `.agents/skills/<skill>`. Keys: `links`.
- PK-GEN-013: ownership (owned prefixes + marker-owned skill directories + their links); unexpected owned entries removed; `generation.path-collision`. Keys: `ownership`.
- PK-GEN-014: input set = consumption set (mcp-context-serving@v2 PK-MCP-096) restricted to inherited items of generated upstreams, attributed to the declared upstream that provides the item after winners; invalid -> `generation.item-omitted`. Keys: `input_set`.
- PK-GEN-015 (provisional, Q3): admitted classes: public always, others only with allow-internal = true; else `generation.internal-omitted`. Keys: `classification_filter`, `open[OPEN-repository-generation-01]`.
- PK-GEN-016: determinism; the generation operation is a function of a repository view + processkit.toml + lock + cached upstream commits; no Git state, clock, environment, network. Keys: `operation`.
- PK-GEN-017: `processkit generate` (offline, plan, committed-target check, confirmation on replace/delete, write; writes nothing on any error). Keys: `commands[generate]`.
- PK-GEN-018: `processkit validate` reports `generation.out-of-date` (evidence.reason differs|missing|unexpected; evidence.source for blocks). Keys: `commands[validate]`, `drift`.
- PK-GEN-019: `[generation] upstreams` subset; unknown name -> cli.config-invalid-value. Keys: `configuration.generation.keys[upstreams]`.
- PK-GEN-020: `migrate --from standards [--ref REF]`: detection, processkit.toml plan, `.standards/` removal, .gitignore block, always confirms; `generation.vendoring-not-found|invalid|modified`. Keys: `commands[migrate --from standards]`, `migration`.
- PK-GEN-021: legacy block -> placeholder PROCESSKIT block in place; skill-links [".claude/skills"] when standards.py links existed; standards.py skill dirs and links removed. Keys: `migration.legacy`.
- PK-GEN-022: existing processkit.toml: tables appended only; `generation.migration-conflict` when an upstream has the same source or the name `company`. Keys: `migration.existing_config`.

New codes beyond the design table: `generation.skill-name-invalid`
(warning/item), `generation.migration-conflict` (refused/configuration).

Schemas (`$id` base https://schemas.projectious.work/processkit/v1/repository-generation/):
generation-config, generate-result, migrate-standards-result, standards-lock.
Open: OPEN-repository-generation-01 (Q3), OPEN-repository-generation-02 (Q4).

## cli@v2 (branch spec/220-cli-v2, commit 0eacdd3b)

- Added PK-CLI-056: `generate` contract (no operands; --dry-run, --yes; plan operation `generate`; data generate-result; no network; -o name not applicable). Keys: `commands[generate]`, `writing_commands`.
- Added PK-CLI-057 (provisional, Q4): `deliver --release TAG [--target OWNER/NAME]... [--report-out PATH] [--dry-run] [--yes]`; --release required (cli.missing-argument); no plan/changes; data pull-request-delivery@v1 deliver-result. Keys: `commands[deliver]`.
- Added PK-CLI-058: `migrate --from v0|standards`, `--ref` only with `--from standards` (cli.option-not-applicable); envelope command `migrate`. Keys: `commands[migrate]`.
- Added PK-CONFIG-010: key ownership of v2 project keys and (provisional) `delivery.*` operator keys; confidential values `[REDACTED]` in config view. Keys: `configuration.layers`.
- Changed: PK-CLI-004, -006 (provisional deliver clause), -008 and -048 (root for `migrate --from standards` without processkit.toml), -021, -034 (deliver always confirms, provisional), -043 (validate includes generation check), -052 (deliver dry-run, provisional), PK-OUT-006 (apiVersion v2; deliver `partial`, provisional); citations only: PK-CLI-036, -038, -044, -053.
- Schemas changed ($id .../processkit/v1/cli/v2/<file>): result-envelope (apiVersion v2, command + generate, deliver), plan (operation + generate), version (resultContractVersion v2), diagnostic.
- Diagnostic shape change (A must copy into embedded `$defs/diagnostic`): `scope` enum adds `target` (after `server`); `nextAction` enum adds `run-generate` (after `run-fetch`); descriptions of both members extended; `$id` .../cli/v2/diagnostic.schema.json.
- Open: OPEN-cli-v2-01 (Q4).

## repository-storage@v2 (branch spec/220-repository-storage-v2, commit 6280ad7b)

- Added PK-STORE-063: symlink writes only for generation plan entries of type `symlink`; relative target inside root (`storage.symlink-escape`); atomic replace under temp name; digest = SHA-256 of target string. Keys: `writes.symlinks`, `paths.rejected`.
- Added PK-STORE-064: generated directory removal as delete entries; deletes first; emptied dirs removed up to root. Keys: `writes.directory_removal`, `writes.multi_file.execution_order`.
- Added PK-STORE-065: absent content directory = no local items, no diagnostic. Keys: `configuration[0].absent_directory`.
- Added PK-STORE-066: generated files never get an execute bit. Keys: `writes.generated_file_permissions`.
- Changed: PK-STORE-040 (scope; remote writes by deliver provisional), PK-STORE-057 (entry type); citations only: PK-STORE-047, -060.
- Schema file-change ($id .../processkit/v1/repository-storage/v2/file-change.schema.json): required `type` (file|symlink), optional `type_before`, `target`.
- Open: OPEN-repository-storage-v2-01 (Q4).

## Follow-up 2026-11-15

- repository-generation@v1 d8ad7870: PK-GEN-015 final (public always; internal only with allow-internal; restricted never) with `generation.internal-omitted` and new `generation.restricted-omitted` (warning, item, evidence.class); OPEN-repository-generation-01 closed; one-line rule cited from mcp-context-serving@v2 PK-MCP-070 `briefing.format.single_line_text`; ontology@v2 cited; PK-GEN-016 states order independence.
- cli@v2 052f9800: ontology@v2 citations (PK-CLI-049, -051 citation-only); allow-internal no longer provisional. OPEN-cli-v2-01 unchanged.
- repository-storage@v2 f4fcf78b: ontology@v2 citations only. OPEN-repository-storage-v2-01 unchanged.
