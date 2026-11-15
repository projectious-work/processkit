# repository-storage@v2 — changes from repository-storage@v1

Rationale: owner decision 2026-11-14 on issue #220 (standards delivery by
pull request). `repository-generation@v1` writes symbolic links, removes
whole skill directories, and copies skill scripts that must never become
executable; consuming repositories may have no content directory; and the
Git boundary names its scope, with remote writes by `processkit deliver`
provisional until the owner decides the delivery trigger model (Q4).

## Requirements

Added:

- PK-STORE-063: symbolic-link writes only for generation plan entries of
  type `symlink`; relative target inside the root
  (`storage.symlink-escape` otherwise); atomic replace under a temporary
  name; never through a link; digest over the target string.
- PK-STORE-064: removal of generated directories as `delete` entries;
  deletes applied first; emptied directories removed up to the root.
- PK-STORE-065: an absent content directory means no local items and no
  diagnostic.
- PK-STORE-066: files of a generation plan never get an execute bit
  (created 0666 minus umask; replaced without execute bits).

Changed:

- PK-STORE-040: the Git rule covers the working copy of the selected root
  and every other working copy; remote branches, commits, and pull
  requests only by `processkit deliver` through the forge interface
  (provisional).
- PK-STORE-057: entries carry their type (`file`, `symlink`); a plan omits
  a path whose type, content, and link target stay the same.
- PK-STORE-047, PK-STORE-060: citations only (`cli@v2`); behaviour
  unchanged.

Retired: none.

## Files

- `SPEC.toml`: version 2, draft, supersedes `repository-storage@v1`,
  roadmap PK1-P11 and PK1-P12, issue 220, decision `owner 2026-11-14 #220`.
- `requirements.md`: version 2 paragraph; the requirements above; writing
  prose names migration and generation; citations of the v2 versions.
- `interfaces.yaml`: `files` (generated files); `configuration`
  (`absent_directory`); `paths.rejected` (link entries, link targets);
  `writes` (commands, `precondition.symbolic_links`, `multi_file`
  `entry_type`, digests, `execution_order`; new `symlinks`,
  `directory_removal`, `generated_file_permissions`); `git` (`scope`,
  provisional `remote_writes`); `errors` (`storage.symlink-escape` also
  for PK-STORE-063); `open` (`OPEN-repository-storage-v2-01`); citations of
  the v2 versions, `ontology@v2` included.
- `journeys.md`: journeys 15 (symbolic links and directory removal) and 16
  (absent content directory) are new; component-test notes for
  PK-STORE-063 and PK-STORE-066; citations of `cli@v2` and `ontology@v2`.
- `overview.md`: version 2 summary, boundaries citing the v2 versions and
  the two new slugs, governing decision of 2026-11-14, version 2 design
  notes, open questions.
- `schemas/file-change.schema.json`: required member `type` (`file`,
  `symlink`), optional `type_before` and `target`; digests of links;
  new `$id`
  `https://schemas.projectious.work/processkit/v1/repository-storage/v2/file-change.schema.json`.

Every other file is byte-identical to `repository-storage@v1`.
