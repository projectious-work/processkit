# Migration from v0

> **Prerelease.** This page describes `processkit migrate --from v0` of
> processkit v1, which is under development and not published. v0.x on
> `lts/v0` stays the supported line. Do not migrate a repository that
> you need to keep working with v0 tooling: try the migration on a
> clone.

`processkit migrate --from v0` converts the decision records, skills,
and process definitions of a processkit v0 repository (releases v0.8.0
to v0.28.8) to v1 content. Field by field mapping:
[migration.md](../reference/migration.md).

## What the migration does, and what it leaves

| v0 content | Result |
|---|---|
| Decision records (`context/decisions/`) | v1 DecisionRecords |
| Skills (`context/skills/.../SKILL.md`) | v1 Skills: `skill.json` plus the moved `SKILL.md` and its files, in a flat `context/skills/<name>/` |
| Process definitions (`context/processes/`, and process Artifacts) | v1 ProcessSpecifications |
| Work items, logs, notes, bindings, roles, and every other v0 kind | untouched, byte-identical, at their paths |
| v0 MCP servers, the gateway, hooks, the installer, harness files | not part of v1; the migration does not touch them |

It reads only files that Git tracks below `context/`. A value that no
mapping row carries becomes an annotation with the prefix
`v0.processkit.projectious.work/`, or the run stops; nothing is dropped
silently.

There is no migration from the abandoned v1 alpha line
(`v1.0.0-alpha.N`). That was another product; nothing of it carries
over.

## The burdens, with measured numbers

Read this before you plan a migration. These properties follow from
the frozen specification. Whether a later version relaxes any of them
is an open decision of the product owner.

1. **All or nothing.** One blocked item blocks the whole run. Nothing
   is written until every item converts.
2. **Every real v0 item needs a v1 supplement.** v1 requires values
   that v0 never had (for example `triggers`). You write them into the
   v0 source, in a member `v1`, and commit, before the run.
3. **YAML anchors block.** Front matter with anchors or aliases cannot
   be read (`migration.unreadable-source`). Below a directory of a
   converted type, that blocks the run.
4. **Moved skill scripts lose the executable bit.** After `git add`,
   `git diff --cached --summary` shows it as a mode change; restore it
   with `chmod +x` and commit.
5. **One dry run does not always list everything.** For one item it
   reports what validation reports: missing and wrong fields first,
   and the rules that need a well-formed item (for example
   `applicability`) only after those are corrected.

Measured for this guide on the retired v0.28.4 installation of the
processkit repository itself
(`archive/processkit-install-20261101/context`, 6564 tracked files),
with one dry run that took 2.2 seconds:

| Measure | Number |
|---|---|
| Items to convert | 149 |
| Items blocked | 149 (all) |
| Manual-action diagnostics (`migration.converted-item-invalid`) | 301 |
| Decision records without `triggers` | 89 of 90 (the 90th reports its name first) |
| Decision records without `deciders` | 56 of 90 |
| Decision records with a title over 120 characters | 3 |
| Decision records with a derived name over 80 characters | 1 |
| Skills without `triggers` and `sideEffects` | 59 of 59 |
| Skills without `dependencies` | 20 |
| Skills with a version that is not `X.Y.Z` | 4 |
| Files in `context/artifacts/` that cannot be read (YAML anchors) | 64 of 103 |
| Untouched items of other kinds | 1186 (840 log entries, 160 work items, 60 bindings, 51 roles, and others) |

So a real installation of this size needs about 150 supplements and
the removal of anchors from 64 files before the first file is
converted.

## Procedure

### 1. Prepare a clone

```sh
git clone /path/to/v0-repository migrate-trial && cd migrate-trial
git status --short        # must be empty
```

The repository needs a v1 `processkit.toml` at its top level:

```toml
schema-version = 1

[content]
directory = "context"
```

Commit it. The run needs every file it replaces or deletes to be
committed. processkit makes no backup; Git is the recovery mechanism.

### 2. Dry run

```sh
processkit migrate --from v0 --dry-run
```

The example is one of the small test corpora (a v0.24 layout with four
convertible items), with the supplement of the decision record removed:

```text
Migration from v0 (no provenance marker):
  blocked DecisionRecord DEC-20260620_1030-MerryWren-squash-merge (manual action required)
  convert Process PROC-release -> ProcessSpecification/release
  convert Skill SKILL-changelog -> Skill/changelog
  convert Skill SKILL-release-notes -> Skill/release-notes
Untouched v0 items: LogEntry 1, Note 1, WorkItem 1
Plan for migrate in ~/migrate-trial:
  delete context/processes/PROC-release.md
  create context/processes/release.json
  ...
error: migration.converted-item-invalid: The item converted from context/decisions/DEC-20260620_1030-MerryWren-squash-merge.md is not valid: The required field /spec/triggers is missing.
  at: context/decisions/DEC-20260620_1030-MerryWren-squash-merge.md /spec/triggers
  constraint: content-kinds.missing-field
  fix: State the missing or wrong value in the v1 supplement of the v0 source; commit, then run the command again.
warning: migration.leftover-in-content-location: The file context/skills/INDEX.md stays at a location of v1 items and is not a v1 item.
  at: context/skills/INDEX.md
  fix: Move or delete the file.
```

The exit code is 1. Each `error` is one manual action: it names the v0
file, the v1 field, and the violated rule. The plan lists only the
items that convert; a real run in this state writes nothing.

Use `-o json` for a machine-readable list. `data.items[]` has one entry
per v0 item with `status` (`convertible` or `blocked`), the source paths,
and the target; `data.untouched` counts the kinds that stay.

### 3. Write the supplements

A supplement states the v1 values that v0 lacks. For a decision record
and a process definition it is `spec.v1` in the front matter; for a
skill it is `metadata.processkit.v1` in `SKILL.md`. It has the members
`name` (optional, not for skills) and `spec`.

The decision record of the example becomes convertible with:

```yaml
spec:
  title: Squash-merge every pull request
  state: accepted
  # ... the v0 fields stay as they are ...
  v1:
    spec:
      triggers:
        - Merging a pull request
```

What each kind needs is listed in the reference, section
[What a supplement must supply](../reference/migration.md#what-a-supplement-must-supply).
In short:

| Kind | Always | Often |
|---|---|---|
| Decision record | `triggers` | `deciders`; `applicability` unless valid labels exist; `title` when the v0 title is over 120 characters; `name` when the derived name is over 80 characters |
| Skill | `triggers`, `sideEffects` | `dependencies` when the skill has no `uses`; `version` when it is not `X.Y.Z` |
| Process definition | `status`, `owner`, `workItemType`, `stateMachine` | `triggers`, `summary`, `applicability`; every Role that a transition names must exist as a v1 Role before the run |

Write triggers as word sets, not sentences
([Authoring](authoring.md#triggers-are-word-sets)). The migration
accepts a sentence, and it will not match.

The two cases with a long title and a long name, as observed. A title
of 295 characters:

```text
error: migration.converted-item-invalid: The item converted from context/decisions/DEC-20260620_1030-MerryWren-squash-merge.md is not valid: The value violates the schema: keyword maxLength.
  at: context/decisions/DEC-20260620_1030-MerryWren-squash-merge.md /spec/title
  constraint: content-kinds.schema-violation
```

A v0 id from which a name of more than 80 characters is derived:

```text
error: migration.converted-item-invalid: The item converted from context/decisions/DEC-...-readable.md is not valid: the v1 name is not a valid name or a file path of the item cannot be built.
  at: context/decisions/DEC-...-readable.md /metadata/name
  constraint: content-kinds.invalid-name
```

Both are solved in the supplement:

```yaml
  v1:
    name: squash-merge
    spec:
      title: Squash-merge every pull request
      triggers:
        - Merging a pull request
```

The item then converts to `DecisionRecord/squash-merge`. The long v0
title stays as the `summary`, which may hold 600 characters.

Commit the supplements, and repeat the dry run until no `error` is
left.

### 4. Remove what cannot be read

- **YAML anchors and aliases** in front matter: write the values out.
- **Values that cannot be annotated**: an annotation holds at most 4096
  characters, and a number that a double cannot hold unchanged is not
  preserved (`migration.field-not-preservable`). Shorten or remove the
  field, or quote the number as a string.

### 5. Run

```sh
processkit migrate --from v0
```

The command always shows the plan and always asks for confirmation. In
a run that is not interactive it stops:

```text
error: cli.confirmation-required: The plan needs confirmation and the run is not interactive.
  fix: Review the plan and run the command again with --yes.
```

(exit code 4). After you reviewed the plan:

```sh
processkit migrate --from v0 --yes
```

```text
delete context/decisions/DEC-20260620_1030-MerryWren-squash-merge.md
create context/decisions/dec-20260620-1030-merrywren-squash-merge.md
delete context/processes/PROC-release.md
create context/processes/release.json
create context/skills/changelog/SKILL.md
create context/skills/changelog/skill.json
delete context/skills/engineering/changelog/SKILL.md
delete context/skills/process/release-notes/SKILL.md
delete context/skills/process/release-notes/scripts/collect.sh
create context/skills/release-notes/SKILL.md
create context/skills/release-notes/scripts/collect.sh
create context/skills/release-notes/skill.json
```

It writes before it deletes, and it removes the directories it
emptied.

### 6. Check and commit

```sh
processkit validate
git add -A
git diff --cached --summary
```

```text
valid ProcessSpecification/root/release
valid Skill/root/changelog
valid Skill/root/release-notes
valid DecisionRecord/root/dec-20260620-1030-merrywren-squash-merge
outcome: valid
```

The converted decision record keeps its v0 values as annotations:

```json
"annotations": {
  "v0.processkit.projectious.work/apiVersion": "\"processkit.projectious.work/v1\"",
  "v0.processkit.projectious.work/metadata/created": "\"2026-06-20T10:30:00+02:00\"",
  "v0.processkit.projectious.work/metadata/id": "\"DEC-20260620_1030-MerryWren-squash-merge\"",
  "v0.processkit.projectious.work/spec/supersedes": "[]"
}
```

A script that was executable in v0 shows up in the summary like this:

```text
 rename context/skills/{process => }/release-notes/scripts/collect.sh (100%)
 mode change 100755 => 100644
```

Then:

- Move or delete the files that the run reported as
  `migration.leftover-in-content-location` (for example
  `context/skills/INDEX.md`, the v0 `_lib` directory).
- Restore the executable bit of moved scripts where you need it.
- Commit. The v0 history stays in Git.

## Rollback

Before the commit, the migration is undone with Git (observed: the
tree was clean afterwards):

```sh
git restore --staged --worktree .   # bring back replaced and deleted files
git clean -fd context               # remove the created files
```

Check `git status --short` first, so that `git clean` removes only
what the run created. After the commit, revert the commit.

When a run stops between writing and deleting (for example because a
source file changed during the run), the result lists the files
already changed in `changes`. Restore those with Git, remove exactly
the created files that the result lists, and run the command again.
This case was not provoked for this guide.

## Known limitations

- The numbers above come from one installation. Run time and result
  size on a larger v0 tree were not measured.
- A flat v0 skill whose `SKILL.md` changed after its last write by v0
  tooling is not detected as changed; nothing is lost.
- A `SKILL.md` beside a `skill.json` is read as a v1 Skill, not as a v0
  source.
- `processkit migrate` without `--from` rewrites items of an older
  content API version. v1 has one version, so it reports
  `info: migration.nothing-to-migrate` and exits with 0. A second
  `migrate --from v0` on a migrated repository reports the same.
- macOS and Linux on x86_64: not verified in this release.
