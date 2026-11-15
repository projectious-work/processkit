# Repository generation — acceptance journeys

Every journey runs in temporary Git repositories with synthetic data, no
network, no ambient credentials, no user configuration, and no
`PROCESSKIT_` variables. Upstream sources are absolute local paths. Commands
are those of `cli@v2`; standard input is not a terminal unless a step says
otherwise, so a plan that needs confirmation needs `--yes`. Diagnostic codes,
categories, and evidence members are those of `interfaces.yaml` (`errors`);
exit codes follow from the categories (`cli@v2` PK-CLI-027, PK-CLI-028).
"Commit" means `git add -A && git commit` in the repository named.

## Fixtures

**Upstream `company`** (a Git repository, `processkit init --governing`),
with `processkit.toml`:

```toml
schema-version = 1
profiles = ["cli", "service"]

[publish]
skill-prefix = "standard-"

[downstream]
visibility = "public"
internal = ["Standard/internal-notes", "Skill/standard-internal"]
restricted = ["Skill/standard-restricted"]
```

and these items in the root namespace, each with `applicability.profiles`
`["*"]`:

- Standard `agent-communication`: `alwaysOn` true, title `Agent
  communication`, version `1.2.0`, rules `COMM-1` `MUST` "Answer in the
  language of the request." and `COMM-2` `SHOULD` "Prefer short answers."
  with `profiles: ["cli"]`.
- Standard `git-branching`: `alwaysOn` false, title `Git branching`, one
  rule `GIT-1` `MUST` "Branch from main.", sections `names` ("Branch names")
  and `merging` ("Merging").
- Standard `internal-notes`: `alwaysOn` true, title `Internal notes`, rule
  `INT-1` `MUST` "Keep notes internal." (classified internal).
- Skill `standard-git-branching`: `spec.dependencies` =
  `["Standard/git-branching"]`, `summary` "Company Git branching
  standard.", `SKILL.md` with front matter `name` and `description` and the
  body "# Git branching\n\nUse the reference.\n", and the additional file
  `scripts/check.py` starting with `#!/usr/bin/env python3`.
- Skill `standard-release`: no dependencies.
- Skill `standard-internal`: no dependencies (classified internal).
- Skill `standard-restricted`: no dependencies (classified restricted).

Tag `v2.3.0`. Then change `agent-communication` rule `COMM-1` text to
"Answer in the language of the request, briefly.", version `1.3.0`;
delete Skill `standard-release`; add Skill `standard-docs`; commit; tag
`v2.4.0`.

**Project `app`** (a Git repository, `processkit init --project`) whose
`processkit.toml` adds:

```toml
[[upstream]]
name = "company"
source = "<path of company>"
ref = "v2.3.0"

[generation]
skill-links = [".claude/skills"]
```

and the file `AGENTS.md` = `# App\n\nOwn text.\n`; committed after
`processkit fetch --yes` and `processkit lock --yes`.

## 1. First generation

Preconditions: `app`, committed.

Steps:

1. Run `processkit generate --dry-run -o json`.
2. Run `processkit generate --yes -o json`, then commit.
3. Run `processkit validate -o json`.
4. Run `processkit generate --dry-run -o json`.

Expected results:

- Step 1: exit 0; `plan.changes` creates
  `.agents/skills/standard-git-branching/SKILL.md`,
  `.agents/skills/standard-git-branching/scripts/check.py`,
  `.agents/skills/standard-git-branching/references/git-branching.md`,
  `.agents/skills/standard-release/SKILL.md`, and the symbolic links
  `.claude/skills/standard-git-branching` and
  `.claude/skills/standard-release` (`type` `symlink`), and replaces
  `AGENTS.md`; `changes` is empty; no file changed; `data` validates against
  `schemas/generate-result.schema.json`.
- Step 2: `changes` equals step 1's `plan.changes`. `AGENTS.md` equals
  `# App\n\nOwn text.\n\n` followed by the block of `interfaces.yaml`
  `block_format` for `company` with `version=v2.3.0`, the commit of `v2.3.0`
  (12 digits), the rule part `### Agent communication
  (Standard/root/agent-communication 1.2.0)` with only `COMM-1` and
  `COMM-2` (the selection is empty, so P is empty and no rule is filtered),
  and `Skills: .agents/skills/standard-* (full standards in each skill's
  references/).`
- The generated `SKILL.md` has front matter `name: standard-git-branching`
  and `description: "Company Git branching standard."`, then the
  generated-skill marker line, then `# Git branching\n\nUse the
  reference.\n`. `scripts/check.py` has the upstream bytes and no execute
  bit. `references/git-branching.md` follows `standard_rendering` with the
  sections `## Branch names` and `## Merging`. No `skill.json` is written.
- Each link's target string is `../../.agents/skills/<name>`.
- No `internal-notes` rule and no `standard-internal` or
  `standard-restricted` directory appear; `data.omitted` lists
  `Skill/root/standard-internal` and `Standard/root/internal-notes` with
  `generation.internal-omitted` and `Skill/root/standard-restricted` with
  `generation.restricted-omitted`, and the diagnostics carry the same three
  warnings with `evidence.class` `internal`, `internal`, and `restricted`.
- Step 3: exit 0; no `generation.*` error.
- Step 4: `plan.changes` is empty.
- No Git state changed by steps 1 to 4 except through the commit step.

Covers: PK-PROD-027, PK-GEN-001, PK-GEN-003, PK-GEN-004, PK-GEN-006,
PK-GEN-009, PK-GEN-010, PK-GEN-011, PK-GEN-012, PK-GEN-014, PK-GEN-015,
PK-GEN-017, PK-GEN-018

## 2. Local edits fail the check; generate restores them

Preconditions: `app` after journey 1, committed.

Steps:

1. Change the text of `COMM-1` inside the block of `AGENTS.md`, append a
   line to `.agents/skills/standard-release/SKILL.md`, and add the file
   `.agents/skills/standard-release/notes.md`; commit.
2. Run `processkit validate -o json`.
3. Revert step 1's changes and commit; append the line `More own text.`
   at the end of `AGENTS.md`, outside the markers; commit.
4. Run `processkit validate -o json`.
5. Repeat the edits of step 1, commit, and run `processkit generate -o json`
   (no `--yes`).
6. Run `processkit generate --yes -o json`, then `processkit validate`.

Expected results:

- Step 2: exit 1; `generation.out-of-date` for `AGENTS.md` with `reason`
  `differs` and `blocks` `[{source: company, reason: differs}]`, for
  `.agents/skills/standard-release/SKILL.md` with `differs`, and for
  `.agents/skills/standard-release/notes.md` with `unexpected`.
- Step 4: exit 0; the own text after the block is not reported.
- Step 5: exit 4, `cli.confirmation-required`; no file changed.
- Step 6: the block, `SKILL.md`, and `notes.md` are restored or deleted;
  `More own text.` and every byte outside the block are unchanged;
  `validate` exits 0.

Covers: PK-GEN-003, PK-GEN-013, PK-GEN-017, PK-GEN-018

## 3. Marker handling

Preconditions: `app` after journey 1, committed.

Steps:

1. Configure `instruction-files = ["AGENTS.md", "CLAUDE.md"]`, create
   `CLAUDE.md` = `# Claude\n`, commit, run
   `processkit generate --yes`.
2. In `AGENTS.md`, replace the BEGIN line's metadata by
   `version=edited commit=000000000000`; commit; run `processkit validate
   -o json`, then `processkit generate --yes`.
3. Delete the END line of the block in `CLAUDE.md`; commit; run
   `processkit generate --yes -o json` and `processkit validate -o json`.
4. Restore `CLAUDE.md`; add a second copy of the whole block to
   `AGENTS.md`; commit; run `processkit generate --yes -o json`.
5. Restore `AGENTS.md`; add the line `<!-- BEGIN PROCESSKIT company -->`
   to `CLAUDE.md`; commit; run `processkit generate --yes -o json`.

Expected results:

- Step 1: `CLAUDE.md` = `# Claude\n\n` followed by the block; `AGENTS.md`
  unchanged.
- Step 2: `validate` reports `generation.out-of-date` for `AGENTS.md`
  (`differs`); no `generation.marker-invalid`; `generate` rewrites only the
  BEGIN line, in place.
- Step 3: both exit 1 with `generation.marker-invalid` for `CLAUDE.md`,
  `reason` `unpaired`, `line` the BEGIN line's number; `generate` writes no
  file at all (`AGENTS.md` unchanged too).
- Step 4: exit 1, `generation.marker-invalid` `duplicated` with the line of
  the second BEGIN; no file written.
- Step 5: exit 1, `generation.marker-invalid` `malformed`; no file written.

Covers: PK-GEN-003, PK-GEN-004, PK-GEN-005

## 4. Always-on budget

Preconditions: `app` after journey 1, committed.

Steps:

1. Set `always-on-budget-bytes = 1024` and give `agent-communication` in a
   new upstream commit (tag `v2.3.1`) ten rules of 120 characters each;
   update `ref`, fetch, lock, commit.
2. Run `processkit validate -o json` and `processkit generate --yes -o
   json`.

Expected results:

- Both exit 1 with `generation.always-on-over-budget` for `AGENTS.md`,
  `evidence.bytes` greater than 1024 and `evidence.budget` 1024.
- No file changed; no block is shortened.

Covers: PK-GEN-007, PK-GEN-017

## 5. Upstream release

Preconditions: `app` after journey 1, committed.

Steps:

1. Set `ref = "v2.4.0"`; run `processkit fetch --yes` and `processkit lock
   --update company --yes`; commit.
2. Run `processkit validate -o json`.
3. Run `processkit generate --yes -o json`; commit; run `processkit
   validate`.

Expected results:

- Step 2: exit 1; `generation.out-of-date` for `AGENTS.md` (`differs`),
  `missing` for the `standard-docs` files and link, `unexpected` for
  `.agents/skills/standard-release/SKILL.md` and the link
  `.claude/skills/standard-release`.
- Step 3: the BEGIN line names `version=v2.4.0` and the new commit; the
  rule line of `COMM-1` has the new text and the heading version `1.3.0`;
  `standard-release` and its link are deleted and the directory
  `.agents/skills/standard-release` no longer exists; `standard-docs`
  exists with its link; `validate` exits 0.

Covers: PK-GEN-004, PK-GEN-013, PK-GEN-018

## 6. Skill prefixes

Preconditions: `app` after journey 1, committed; a second upstream
`tools` (a Git repository with Skill `tool-lint` and no `[publish]`
table), declared in `app` as `[[upstream]] name = "tools"`, fetched and
locked.

Steps:

1. Run `processkit generate --yes -o json`.
2. In `tools`, set `[publish] skill-prefix = "standard-x-"`; tag; update,
   fetch, lock; run `processkit generate --yes -o json`.
3. In `tools`, set `skill-prefix = "tool-"` and rename nothing, but add
   the Skill `lint-extra`; tag; update, fetch, lock; run `processkit
   generate --yes -o json`.
4. In `company`, add the local Skill `misc` and run `processkit validate
   -o json` there.

Expected results:

- Step 1: exit 1; `generation.skill-prefix-missing` with
  `evidence.upstream` `tools`; no file written.
- Step 2: exit 1; `generation.skill-prefix-conflict` naming `standard-` and
  `standard-x-`; no file written.
- Step 3: exit 1; `generation.skill-prefix-mismatch` for
  `Skill/root/lint-extra`; no file written.
- Step 4: exit 1; `generation.skill-prefix-mismatch` for `misc` in
  `company`'s own validation, although `company` has no `[generation]`.

Covers: PK-GEN-008

## 7. Internal and restricted items

Preconditions: `app` after journey 1, committed.

Steps:

1. Set `allow-internal = true`; commit; run `processkit generate --yes -o
   json`; commit.
2. Set `allow-internal = false`; commit; run `processkit validate -o json`,
   then `processkit generate --yes`.

Expected results:

- Step 1: the block holds `### Internal notes (Standard/root/internal-notes
  1.0.0)` with `INT-1`; `.agents/skills/standard-internal` exists; no
  `generation.internal-omitted`. `.agents/skills/standard-restricted` and
  its link do not exist, and `generation.restricted-omitted` is still
  reported for `Skill/root/standard-restricted`; no generated file contains
  the name `standard-restricted`.
- Step 2: `validate` reports `generation.out-of-date` (`unexpected`) for the
  `standard-internal` files and link and (`differs`) for `AGENTS.md`, and
  `generation.internal-omitted` for both items; `generate` removes them.

Covers: PK-GEN-015, PK-GEN-018

## 8. Push equals pull

Preconditions: `app` after journey 1 with `allow-internal = true` and
`[selection] profiles = ["service"]`, generated and committed.

Steps:

1. Start `processkit mcp serve --stdio`, read the `instructions` of the
   initialize result, and stop the server.
2. Run `processkit get context --kind Skill -o json`.

Expected results:

- The lines between the empty line after `## Always-on rules` and the empty
  line before `## Index` in the briefing equal, byte for byte, the rule
  part of the `company` block in `AGENTS.md` (Standards `agent-communication`
  with `COMM-1` only, because `COMM-2` is narrowed to `cli`, and
  `internal-notes`).
- The names of the Skills in `data.items` other than the restricted
  `standard-restricted` equal the directory names below `.agents/skills/`
  that generation created (restricted items are served to the local
  principal but never generated).

Covers: PK-GEN-006, PK-GEN-009, PK-GEN-014

## 9. Selection exclusion

Preconditions: `app` after journey 1, committed.

Steps:

1. Add `[[selection.exclude]] item = "Skill/standard-release"`, `reason =
   "No releases here."` and `[[selection.exclude]] item =
   "Standard/agent-communication"`, `reason = "Local rules apply."`;
   commit.
2. Run `processkit generate --yes -o json`; commit; run `processkit
   validate`.

Expected results:

- `.agents/skills/standard-release` and its link are deleted.
- The `company` block has no rule part: the header line, one empty line,
  the skills line.
- `validate` exits 0.

Covers: PK-GEN-006, PK-GEN-013, PK-GEN-014

## 10. Migrate from vendored `.standards/`

Preconditions: a Git repository `legacy` without `processkit.toml` that
holds a copy of `.standards/` as `standards.py install` writes it for
release `v2.2.0` (with `lock.json`), an `AGENTS.md` with text before and
after the legacy block, `.agents/skills/standard-git-branching/SKILL.md`
generated by `standards.py`, the link `.claude/skills/standard-git-branching
-> ../../.agents/skills/standard-git-branching`, and the authored skill
directory `.agents/skills/my-skill`; committed. The synthetic `lock.json`
names as `source` the absolute path of the fixture `company` (processkit
form), which is additionally tagged `v3.0.0`.

Steps:

1. Run `processkit migrate --from standards --ref v3.0.0 -o json`.
2. Run `processkit migrate --from standards --ref v3.0.0 --yes -o json`;
   commit.
3. Run `processkit fetch --yes`, `processkit lock --yes`, `processkit
   generate --yes`; commit; run `processkit validate`.
4. In a repository without `.standards/lock.json`, run `processkit migrate
   --from standards --yes -o json`.

Expected results:

- Step 1: exit 4, `cli.confirmation-required`; nothing written; `data`
  validates against `schemas/migrate-standards-result.schema.json` with
  `from` `standards`, `upstream.ref` `v3.0.0`, `upstream.track` `minor`,
  `configCreated` true, `legacyBlocks` `["AGENTS.md"]`.
- Step 2: `processkit.toml` equals `interfaces.yaml`
  `migration.new_config` with `skill-links = [".claude/skills"]`; every
  file below `.standards/` is deleted and `.standards/` no longer exists;
  the legacy block is replaced in place by the placeholder block and the
  text before and after it is unchanged; the `standards.py` skill directory
  and link are deleted; `.agents/skills/my-skill` is unchanged; `.gitignore`
  holds the processkit block.
- Step 3: the placeholder block is replaced in place by the `company` block;
  the skills and links are generated; `validate` exits 0.
- Step 4: exit 4, `generation.vendoring-not-found`.

Covers: PK-GEN-020, PK-GEN-021, PK-GEN-022

## 11. Migration into an existing configuration

Preconditions: `legacy` from journey 10 before step 2, with a committed
`processkit.toml` = `schema-version = 1\n`; a second copy whose
`processkit.toml` also declares `[[upstream]] name = "company"`; a third
copy in which one vendored file was edited before the commit.

Steps:

1. In the first copy, run `processkit migrate --from standards --yes -o
   json`.
2. In the second copy, run the same command.
3. In the third copy, run the same command.

Expected results:

- Step 1: `processkit.toml` starts with its original bytes, followed by an
  empty line, the `[[upstream]]` table (ref `v2.2.0`, the `lock.json`
  `version`), an empty line, and the `[generation]` table;
  `generationTableAdded` true.
- Step 2: exit 4, `generation.migration-conflict`; no file changed.
- Step 3: exit 0; `generation.vendoring-modified` (warning) for the edited
  file with reason `modified`; the file is deleted with the rest.

Covers: PK-GEN-020, PK-GEN-022

## 12. Removing an upstream from generation

Preconditions: `app` after journey 1 with a second generated upstream
`tools` (prefix `tool-`, Skill `tool-lint`, one always-on Standard),
generated and committed; `AGENTS.md` holds the blocks `company` and
`tools` in that order.

Steps:

1. Set `[generation] upstreams = ["company"]`; commit.
2. Run `processkit generate --yes -o json`; commit; run `processkit
   validate`.

Expected results:

- The `tools` block and the empty line before it are removed; the
  `company` block and the own text are unchanged.
- `.agents/skills/tool-lint` and `.claude/skills/tool-lint` are deleted.
- `validate` exits 0.

Covers: PK-GEN-004, PK-GEN-013, PK-GEN-019

## 13. Ownership, collisions, and path rules

Preconditions: `app` after journey 1, committed, with the authored
directory `.agents/skills/my-skill` (no marker) and the link `CLAUDE.md ->
AGENTS.md` (not configured).

Steps:

1. Run `processkit generate --yes -o json`.
2. Set `skill-links = [".git/hooks"]`; run `processkit validate -o json`.
3. Restore `skill-links`; create `.claude/skills/Standard-release` as a
   regular file; commit; run `processkit generate --yes -o json` on a
   case-sensitive file system.
4. Remove that file; configure `instruction-files = ["AGENTS.md",
   "CLAUDE.md"]`; commit; run `processkit generate --yes -o json`.

Expected results:

- Step 1: plans no change; `my-skill` and the link `CLAUDE.md` are not
  read or changed.
- Step 2: exit 1, `generation.forbidden-path` with `evidence.key`
  `skill-links`.
- Step 3: exit 1, `generation.path-collision` `case` for
  `.claude/skills/standard-release`; no file written.
- Step 4: exit 1, `generation.path-collision` `not-a-regular-file` for
  `CLAUDE.md`; no file written.

Covers: PK-GEN-002, PK-GEN-004, PK-GEN-013

## 14. Not configured, offline, and invalid items

Preconditions: `app` after journey 1, committed.

Steps:

1. Remove `[generation]`; commit; run `processkit generate -o json` and
   `processkit validate -o json`.
2. Restore `[generation]`; delete `.processkit/`; run `processkit generate
   -o json`.
3. Run `processkit fetch --yes`. In `company`, give Skill
   `standard-release` the dependency `Standard/missing` (an unresolved
   reference, `content-kinds@v1` PK-SKILL-012); tag `v2.3.1`. In `app`,
   set `ref = "v2.3.1"`, fetch, lock, commit; run `processkit generate
   --yes -o json`.

Expected results:

- Step 1: `generate` exits 4 with `generation.not-configured`; `validate`
  reports no `generation.*` diagnostic, although generated files exist.
- Step 2: exit 3, `cli.upstream-not-fetched`; no file changed; no network
  access occurred.
- Step 3: `generation.item-omitted` (warning) for
  `Skill/root/standard-release` with `evidence.code` the code that
  `processkit validate` reports for that Skill; its skill directory and
  link are deleted; the run exits 0.

Covers: PK-GEN-001, PK-GEN-014, PK-GEN-016, PK-GEN-017

## Verified by component tests only

- PK-GEN-016 (operation on a repository view): the generation operation is
  called with an in-memory view and an in-memory upstream store and must
  return the same plan as the CLI computes for the same tree; the test
  asserts that the operation calls no Git, clock, environment, or network
  port. Byte-identical output across platforms is checked by comparing
  plan digests from the release-target matrix (`cli@v2` PK-CLI-018).
- PK-GEN-003 (`version` encoding): refs with `%`, a space, `>`, and
  non-ASCII characters are encoded as `markers.write` states; a full
  commit ID of 64 hex digits gives its first 12.
- PK-GEN-004 (placement edge cases): a file without a final line feed, an
  empty file, a block as the first line followed by an empty line, and
  removal of the only block (the file is deleted).
- PK-GEN-005 (every `markers.invalid` reason): `nested`, `out-of-order`,
  and an END line with another source, each with the expected `line`.
- PK-GEN-006 (one-line text rule of `mcp-context-serving@v2` PK-MCP-070):
  control characters, U+2028, and U+2029 inside titles and rule texts,
  compared with the briefing renderer.
- PK-GEN-009 (`generation.skill-name-invalid`): a Skill whose name has 65
  characters is left out.
- PK-GEN-011 (file names and collisions): a Standard in a non-root
  namespace is rendered as `<namespace>.<name>.md`; a Skill that ships
  `references/git-branching.md` reports `generation.path-collision`
  `reference-file`.
- PK-GEN-020 (`generation.vendoring-invalid`): `lock.json` that is not
  JSON, has a missing member, or a `source` with `http://`, and a symbolic
  link below `.standards/`.
