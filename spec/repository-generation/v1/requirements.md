# Repository generation — requirements

This specification defines how processkit writes the effective content of a
repository's upstreams into committed, harness-readable files: marked blocks
in agent instruction files and Agent Skills directories with symbolic links
for harnesses that look elsewhere. It also defines the drift check of
`processkit validate` for those files and the conversion of a repository that
vendors the company standards in `.standards/` (`migrate --from standards`).

It uses: the consumption set of `mcp-context-serving@v2` (PK-MCP-095 to
PK-MCP-101), the effective item set, provenance, classification, and lock of
`inheritance@v2`, the plan, confirmation, envelope, and diagnostic shape of
`cli@v2`, the write rules and file-change shape of `repository-storage@v2`,
and the content kinds Standard and Skill of `content-kinds@v1`. Every
identifier taken from those versions is cited, not redefined.

Conventions: requirements use EARS; "shall" is mandatory, "should"
recommended, "may" optional; IDs are stable and never reused. "Generated
upstream" means a declared upstream that `[generation] upstreams` selects
(PK-GEN-019). Diagnostic codes, categories, scopes, and evidence members are
those of `interfaces.yaml` (`errors`).

No requirement of this version depends on an open owner question; the
one open point (the delivery trigger model) is recorded in
`interfaces.yaml` (`open`).

## Product scope

- **PK-PROD-027:** processkit shall deliver the effective content of a
  repository's upstreams as committed files that agent harnesses read
  without processkit: marked blocks in agent instruction files and Agent
  Skills directories. This shall be the default route of upstream content
  into a repository; the MCP server of `mcp-context-serving@v2` shall stay
  an additional route over the same consumption set.
  <!-- owner 2026-11-14 #220 part 1; replaces mcp-context-serving@v1
       PK-PROD-023 (retired in mcp-context-serving@v2) -->

## Configuration

- **PK-GEN-001:** processkit shall read generation settings from the table
  `[generation]` of `processkit.toml` with the keys, types, and defaults of
  `interfaces.yaml` (`configuration.generation`) and
  `schemas/generation-config.schema.json`. If the table is absent, then
  processkit shall generate no file and `processkit validate` shall run no
  generation check (PK-GEN-018). A present table without keys shall mean
  every default. A value that violates the schema shall fail with
  `cli.config-invalid-value` (`cli@v2`).
  <!-- owner 2026-11-14 #220 part 1; default D-03 -->
- **PK-GEN-002:** processkit shall accept in `[generation]
  instruction-files` only the values `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`,
  and `.github/copilot-instructions.md`, each at most once. Every instruction
  file, every `skill-links` directory, and every path that generation would
  write or remove shall be a normalized relative path in the sense of
  `repository-storage@v2` PK-STORE-055, and shall not be or lie below
  `.git/`, `.processkit/`, `.github/workflows/`, or the content directory
  (`repository-storage@v2` PK-STORE-042). A `skill-links` directory shall
  not be `.agents/skills` or lie below it. If a configured path breaks one
  of these rules, then processkit shall report
  `generation.forbidden-path` for it and shall generate no file.
  <!-- owner 2026-11-14 #220 part 1; default D-04 -->
- **PK-GEN-019:** processkit shall generate for the declared upstreams
  (`inheritance@v2` PK-INH-001) that `[generation] upstreams` names, and
  for every declared upstream when the key is absent. An empty list shall
  mean that no upstream is generated. If the list names an upstream that
  `processkit.toml` does not declare, then processkit shall fail with
  `cli.config-invalid-value`. When an upstream stops being generated,
  generation shall remove its blocks (PK-GEN-004) and its Skills and links
  (PK-GEN-013).
  <!-- owner 2026-11-14 #220 part 1 -->

## Instruction-file blocks

- **PK-GEN-003:** processkit shall write the content of each generated
  upstream into each configured instruction file as exactly one block that
  starts with the BEGIN marker line and ends with the END marker line of
  `interfaces.yaml` (`markers.write`), each on a line of its own. The BEGIN
  line shall name the upstream (`source`), its `ref` (`version`), and the
  first 12 hexadecimal digits of its locked commit (`commit`). processkit
  shall recognize an existing block by the marker patterns of
  `interfaces.yaml` (`markers.recognize`), which depend only on the
  `source` value; the metadata of an existing BEGIN line shall not affect
  whether or where a block is found. Every byte outside the blocks shall
  stay unchanged.
  <!-- owner 2026-11-14 #220 part 1; owner 2026-11-14 marker metadata -->
- **PK-GEN-004:** When processkit generates, it shall replace each existing
  block of a generated upstream in place, append each missing block at the
  end of the file in the order of `interfaces.yaml` (`placement`), remove
  every block whose `source` is not a generated upstream, and remove every
  block from each regular file of the closed set of PK-GEN-002 that
  `instruction-files` does not list; such a file that is a symbolic link
  shall not be read or changed. If a configured instruction file is
  absent, then processkit shall create it with the blocks only. If removing
  blocks leaves a file with zero bytes, then processkit shall delete that
  file.
  <!-- owner 2026-11-14 #220 part 1 -->
- **PK-GEN-005:** If an instruction file of the closed set contains a
  marker line that is malformed, unpaired, duplicated, nested, or out of
  order (`interfaces.yaml` `markers.invalid`), then processkit shall report
  `generation.marker-invalid` for that file with the reason and the
  1-based line number, and shall generate no file. If such a file is not
  valid UTF-8, starts with a byte order mark, or contains a carriage
  return, then processkit shall report `storage.invalid-encoding` or
  `storage.invalid-line-ending` (`repository-storage@v2` PK-STORE-048) for
  it and shall generate no file.
  <!-- owner 2026-11-14 #220 part 1 -->
- **PK-GEN-006:** processkit shall write the body of a block in exactly the
  format of `interfaces.yaml` (`block_format`): a header line, the
  always-on rules of the upstream, and a skills line. The always-on rules
  shall be the lines that the always-on renderer of the briefing
  (`mcp-context-serving@v2` `briefing.format`, section `## Always-on
  rules`) produces for the always-on Standards of the upstream's input set
  (PK-GEN-014, PK-GEN-015), with the rule filter of the selected profile
  set P (`mcp-context-serving@v2` PK-MCP-074, PK-MCP-097) and the
  one-line text rule of `mcp-context-serving@v2` (PK-MCP-070,
  `briefing.format.single_line_text`).
  processkit shall use one renderer for both, so that for the same
  Standards and the same P the lines are byte-identical.
  <!-- owner 2026-11-14 #220 part 1 -->
- **PK-GEN-007:** processkit shall count the UTF-8 bytes of all blocks of
  one instruction file together, from the first byte of each BEGIN line to
  the line feed after its END line, against `[generation]
  always-on-budget-bytes`. If the count exceeds the budget, then processkit
  shall report `generation.always-on-over-budget` for that file with the
  count and the budget, shall not shorten or summarize any block, and shall
  generate no file.
  <!-- owner 2026-11-14 #220 part 1; default D-05 -->

## Skills

- **PK-GEN-008:** A repository that provides Skills to repositories that
  generate them shall declare `[publish] skill-prefix` in its
  `processkit.toml` (`schemas/generation-config.schema.json`). processkit
  shall read the prefix of an upstream repository from that repository's
  `processkit.toml` at its locked commit. If a repository that is the
  origin (`inheritance@v2` PK-INH-055 `origin`) of a Skill in the input set
  declares no prefix, then processkit shall report
  `generation.skill-prefix-missing` for that repository. If two
  repositories with different lock-entry `source` values whose prefixes are
  owned (PK-GEN-013) declare equal prefixes, or one prefix starts with the
  other, then processkit shall report `generation.skill-prefix-conflict`.
  If the `metadata.name` of a Skill in the input set does not start with
  the prefix of its origin repository, then processkit shall report
  `generation.skill-prefix-mismatch` for that Skill. Each of these shall
  be a validation failure and processkit shall generate no file. Where a
  repository declares `[publish] skill-prefix`, `processkit validate` in
  that repository shall report `generation.skill-prefix-mismatch` for
  every local Skill whose name does not start with the prefix, whether or
  not `[generation]` is present.
  <!-- owner 2026-11-14 #220 part 1 -->
- **PK-GEN-009:** processkit shall generate one skill directory
  `.agents/skills/<name>`, where `<name>` is the Skill's `metadata.name`,
  for every Skill in the input set (PK-GEN-014, PK-GEN-015) and for no
  other item. If a Skill's name is longer than 64 characters, then
  processkit shall report `generation.skill-name-invalid` as a warning and
  shall leave the Skill out.
  <!-- owner 2026-11-14 #220 part 1; default D-06 -->
- **PK-GEN-010:** processkit shall write into each skill directory: a
  `SKILL.md` rendered as `interfaces.yaml` (`skills.skill_md`) states,
  with the front matter `name` and `description`, the generated-skill
  marker line, and the body of the Skill's `SKILL.md` without its own front
  matter; and every additional file of the Skill item (`content-kinds@v1`
  PK-SKILL-002) at the same relative path with unchanged bytes.
  `skill.json` shall not be written. processkit shall create no generated
  file with an execute permission bit and shall never run a generated file;
  a script that a Skill ships (for example the spec-layout check of the
  standards repository's `standard-spec-driven-development` Skill) is
  copied as a file and nothing more.
  <!-- owner 2026-11-14 #220 part 1; owner Q1 2026-11-14; content-kinds@v1
       PK-SKILL-003 -->
- **PK-GEN-011:** processkit shall write, for every entry of a generated
  Skill's `spec.dependencies` that names a Standard in the input set, the
  file `references/<file name>.md` in the skill directory, with the file
  name and the content of `interfaces.yaml` (`standard_rendering`). A
  dependency on a Standard outside the input set shall produce no file and
  no diagnostic. If a reference path equals a path of an additional file
  of the Skill, then processkit shall report `generation.path-collision`.
  <!-- owner 2026-11-14 #220 part 1 -->
- **PK-GEN-012:** For every directory D in `[generation] skill-links` and
  every generated skill directory, processkit shall write the symbolic link
  `D/<name>` whose target is the relative path of `interfaces.yaml`
  (`links.target`), through the symbolic-link writes of
  `repository-storage@v2` PK-STORE-063.
  <!-- owner 2026-11-14 #220 part 1; default D-04 -->
- **PK-GEN-013:** Generation shall own the entries of `interfaces.yaml`
  (`ownership.owned`): every entry of `.agents/skills/` and of each
  `skill-links` directory whose name starts with an owned prefix, every
  directory of `.agents/skills/` whose `SKILL.md` carries the
  generated-skill marker line, and every link of a `skill-links` directory
  whose name is that of such a directory. processkit shall remove every
  owned entry that the generation does not produce and shall replace every
  owned entry that differs from what it produces. processkit shall not
  read, change, or remove any other entry of these directories. If a path
  that generation would write collides with an entry it does not own, with
  another generated path after the case normalization of
  `repository-storage@v2` PK-STORE-055, or has a parent that is not a
  directory, then processkit shall report `generation.path-collision` and
  shall generate no file.
  <!-- owner 2026-11-14 #220 part 1 -->

## Input

- **PK-GEN-014:** processkit shall form the input set of generation from
  the consumption set of the local principal (`mcp-context-serving@v2`
  PK-MCP-096) and shall take from it only the Standards and Skills whose
  `status.provenance.origin.upstream` (`ontology@v2` status,
  `inheritance@v2` PK-INH-055) is not null (inherited items) and
  that a generated upstream provides after winners apply (`inheritance@v2`
  PK-INH-049, PK-INH-050). Local items that override no inherited item
  shall not be generated. processkit shall attribute each item to the
  generated upstream that provides it; where several generated upstreams
  provide one merged item (`inheritance@v2` PK-INH-047), to the first of
  them in code-point order of the upstream name. If `processkit validate`
  would report a diagnostic of severity `error` whose scope is that item,
  then processkit shall leave the item out and shall report
  `generation.item-omitted` as a warning with that diagnostic's code in
  `evidence.code`.
  <!-- owner 2026-11-14 #220 parts 1 and 2; defaults D-07, D-08 -->
- **PK-GEN-015:** processkit shall take into the input set an item whose
  effective class (`inheritance@v2` PK-INH-065,
  `status.provenance.visibility` in the status of `ontology@v2`) is
  `public`, and an item whose effective class is `internal` only when
  `[generation] allow-internal` is `true`; otherwise it shall leave the
  `internal` item out and shall report `generation.internal-omitted` as a
  warning. processkit shall never take an item whose effective class is
  `restricted` into the input set, whatever `allow-internal` says, and
  shall report `generation.restricted-omitted` as a warning for it, so
  that a restricted item never leaves its repository as committed content.
  <!-- owner 2026-11-14 #220 part 4; owner decision Q3 2026-11-15 (classes
       public, internal, restricted); default D-13 -->
- **PK-GEN-016:** processkit shall compute generation as one operation whose
  output (the planned file changes and the diagnostics) depends only on the
  inputs of `interfaces.yaml` (`operation.inputs`): a read-only view of the
  repository's files, its `processkit.toml` and `processkit.lock`, and the
  cached upstream commits that the lock names. The order of the
  `[[upstream]]` tables, of the lock entries, and of the values of
  `[generation] upstreams` shall have no effect on the output. The
  operation shall not read Git state, the clock, the environment, the
  host, or the network, and shall not write. For equal inputs it shall
  produce byte-identical output on every supported platform. The view
  shall not need a Git working copy, so that `pull-request-delivery@v1`
  can run the operation on a target repository's tree.
  <!-- owner 2026-11-14 #220 parts 1 and 3 -->

## Commands

- **PK-GEN-017:** When `processkit generate` runs, the processkit CLI shall
  compute the generation (PK-GEN-016) from committed files, the lock, and
  the local cache without network access, shall print the plan, shall run
  the committed-target check, shall ask for confirmation when the plan
  replaces or deletes an entry (`cli@v2` PK-CLI-014, PK-CLI-036,
  PK-CLI-056), and shall then write the plan. If `[generation]` is absent,
  then it shall refuse with `generation.not-configured`. If the generation
  reports any diagnostic of severity `error`, or the project configuration,
  the selection, or the lock fails validation, then it shall write no
  file. A second run after a successful run shall plan no change.
  <!-- owner 2026-11-14 #220 part 1 -->
- **PK-GEN-018:** While `[generation]` is present, `processkit validate`
  without TYPE and without `-f` shall compute the generation and shall
  report `generation.out-of-date` for every instruction-file block and
  every owned path whose bytes or link target differ from what `processkit
  generate` would write (`differs`), that `generate` would create
  (`missing`), or that `generate` would remove (`unexpected`), together
  with every other diagnostic of the generation. The check shall not tell a
  local edit from a stale generation.
  <!-- owner 2026-11-14 #220 part 1 ("check"); default D-02 -->

## Migration from vendored standards

- **PK-GEN-020:** When `processkit migrate --from standards [--ref REF]`
  runs, the processkit CLI shall read `.standards/lock.json` of the
  selected root (`schemas/standards-lock.schema.json`) and shall plan, as
  `interfaces.yaml` (`migration`) states: the declaration of an upstream
  named `company` with the lock's `source` and the ref `REF`, else the
  lock's `version`; the table `[generation]`; the deletion of every file
  below `.standards/`; and the `.gitignore` block of `cli@v2` PK-CLI-037.
  It shall always ask for confirmation (`cli@v2` PK-CLI-034). If
  `.standards/lock.json` does not exist, then it shall refuse with
  `generation.vendoring-not-found`. If the file does not have the shape of
  the schema, or `.standards/` holds an entry that is not a regular file
  or directory, then it shall fail with `generation.vendoring-invalid` and
  write no file. If a file below `.standards/` differs from its digest in
  `lock.json` or is not listed there, then it shall report
  `generation.vendoring-modified` as a warning and shall still delete it.
  The migration shall not read the network and shall not generate; the
  user runs `fetch`, `lock`, and `generate` afterwards.
  <!-- owner 2026-11-14 #220 part 6; default D-28 -->
- **PK-GEN-021:** When `processkit migrate --from standards` runs, the
  processkit CLI shall replace each legacy block (`interfaces.yaml`
  `migration.legacy.markers`) in a file of the closed set of PK-GEN-002
  in place by the placeholder block of `interfaces.yaml`
  (`migration.legacy.placeholder`) for the upstream `company`, so that the
  next `generate` fills it at the same position. It shall list in
  `instruction-files` `AGENTS.md` and every other file of the closed set
  that holds a legacy block. It shall delete every skill directory and
  every link that `.standards/standards.py` generated
  (`migration.legacy.generated_by_standards_py`), and shall set
  `skill-links = [".claude/skills"]` when it deletes at least one such
  link.
  <!-- owner 2026-11-14 #220 part 6 -->
- **PK-GEN-022:** If `processkit.toml` exists when `processkit migrate
  --from standards` runs, then the processkit CLI shall add the upstream
  declaration, and the `[generation]` table when the file has none, only by
  appending tables at the end of the file, and shall keep every existing
  byte. If the file already declares an upstream whose `source` equals the
  lock's `source` or whose `name` is `company`, then it shall refuse with
  `generation.migration-conflict` and write no file. If `processkit.toml`
  does not exist, then it shall create it with the content of
  `interfaces.yaml` (`migration.new_config`).
  <!-- owner 2026-11-14 #220 part 6 -->
