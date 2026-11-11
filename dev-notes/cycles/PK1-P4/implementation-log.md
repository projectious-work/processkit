# PK1-P4 — implementation log

Kept by the implementation track. One section per wave; per work
package: requirements addressed, files, tests, deviations, risks,
proposed specification changes. The acceptance suite is never read or
run here; all tests of this track live under `tests/unit/` (the task
brief narrows the plan's `tests/component` and `tests/conformance`
directories to `tests/unit/`, as in PK1-P2 and PK1-P3).

## Wave 0 — landing check and shared contracts (WP4-01)

### Landing check (plan section 3)

| # | Result against the P2 and P3 code |
|---|---|
| A4-01 | differs: the port is `Upstreams.missing(names)` and `health(names, lock_present)`; `itemset.py` holds values only and the hook is `operations/repository.open_snapshot`. The port becomes `Upstreams.cache(fs, root) -> UpstreamCache`; resolution is the core function `inheritance/service.resolve`, called by `open_snapshot` |
| A4-02 | holds in part: `ProjectConfig.upstreams` is a tuple of mappings; winners and restricted names are in `values`. Only `http(s)://` user information was checked; duplicate names were not. Added in `config/project.py` |
| A4-03 | holds: `Loader(fs, root, content_directory, ...)` needs only `lstat`, `stat`, `read_bytes`, `list_dir`, `real_path`; it returns `file_digests` per item |
| A4-04 | differs: the engine validates in place and has no notion of an already validated item. The resolver runs before the engine; the engine validates the effective set once (see wave 4) |
| A4-05 | differs: `serving/status.py` builds a local provenance only; no slot for `references[].origin`. Added |
| A4-06 | holds in part: the pipeline takes a plan with one target; `result()` accepts `data` with a plan. Extra text before the prompt needs a new `Confirmer.note` |
| A4-07 | holds: `result()` gives `changes: []` for a writing command; a plan with empty `changes` is accepted |
| A4-08 | holds in part: the grammar exists and both commands are stubs (`later_phase`, release data); UPSTREAM without `--update` was not checked (the stub ran first) |
| A4-09 | holds: no `inheritance.*` code existed; `cli.upstream-not-fetched` has `nextAction` `run-fetch` |
| A4-10 | differs: the source digest and the stamps come from a recording filesystem, not from members of `Snapshot`; serving depends on the presence of a snapshot, not on the health state, so F-06 needs no decoupling |
| A4-11 | holds: `revision.generation` takes items with `file_digests` |
| A4-12 | holds: `subprocess` only in `adapters/git_cli.py`; network modules forbidden |
| A4-13 | not applicable as assumed: no `RepoPath` type; the cache writes with `os` inside the adapter, never through the write pipeline |
| A4-14 | holds: `ReadOnlyFileSystem`, `RecordingFileSystem` |
| A4-15 | holds |
| A4-16 | holds in part: one renderer function with a branch per command; the listing has no origin column (added) |
| A4-17 | holds: `kinds/common.py` skips an item with `overrides` and no `summary` |
| A4-18 | holds: `revision_object` watches `processkit.toml` and `processkit.lock` |
| A4-19 | holds: `release.json` `lockFormatVersion` |
| A4-20 | holds: the probe stamps any path; every path a load reads is stamped, so cache files need no separate probe list |
| A4-21 | no owner decision since the P2 and P3 amendments is recorded in the repository; the interim readings stand |

### Work

- Requirements: PK-INH-054; PK-ARCH-010, -011, -013.
- Files: `core/ports.py` (`TreeEntry`, `CommitRecord`, `FetchFailure`,
  `StagedCommit`, `UpstreamCache`, `UpstreamFetcher`, `Upstreams.cache`),
  `core/kernel/sources.py` (source and ref classification, shared by the
  configuration loader, the lock reader, and the Git adapter: review
  F-01), `core/inheritance/__init__.py`,
  `ontology/source/diagnostics.json` (20 `inheritance.*` codes),
  regenerated `_data` and `docs/reference/diagnostics.md`,
  `docs/adr/0003-upstream-cache-stores-exported-trees.md`,
  `tests/unit/test_architecture.py`,
  `tests/unit/inheritance/test_catalog.py`.
- Architecture rules added: `inheritance` ranks between `kinds` and
  `serving`; `subprocess` only in `adapters/git_cli.py` and
  `adapters/git_fetch.py`; only `cli/main.py` imports the fetch adapter;
  only `core/operations/fetch.py` names `UpstreamFetcher` and calls the
  write side of the cache.
- Deviations: F-10 asked for the value types in WP4-01; the port values
  are in `core/ports.py`, `Lock` and `LockEntry` stay in `lockfile.py`
  (wave 1), provenance is a plain mapping in the schema's shape. The
  source classifier is in `core/kernel` instead of `declarations.py`,
  because `core/config` ranks below `core/inheritance` and the adapter
  may import only ports and kernel.
- N-19 as built: `inheritance.lock-outdated` has severity `warning` in
  the catalog; `validate` raises it to `error`. `inheritance.digest-
  mismatch` has `nextAction` `fix-content`; `lock` reports it with
  `run-fetch`.

## Wave 1 — pure building blocks (WP4-02, WP4-03, WP4-04)

- Requirements: PK-INH-001, -032, -033 (WP4-02); PK-INH-040 (WP4-03);
  PK-INH-035, -038 (WP4-04).
- Files: `core/inheritance/declarations.py`, `lockfile.py`, `digest.py`,
  `refs.py`, `core/config/project.py`; tests
  `tests/unit/inheritance/test_declarations.py`, `test_lockfile.py`,
  `test_digest_refs.py`.
- Readings: N-03 with F-14 (`http`/`https` with any user information
  and any URL with a password in the user information are
  `cli.config-forbidden-key`, and that is the only diagnostic for the
  key); N-04 (option-like user, host, or path, control characters, and
  outer spaces are `cli.config-invalid-value`); N-30 (duplicate name at
  the second table); N-33 (a lock source or ref that a declaration may
  not hold makes the lock invalid with reason `schema`; the value is
  never echoed); F-08 (an oversized or unparsable lock gives exactly
  one finding with the parser's code).
- Deviation: an `ssh://` URL may carry a port; `file://` needs an
  absolute path after the authority.

## Wave 2 — adapters and item rules (WP4-05 to WP4-08)

### WP4-05 Cache store

- Requirements: PK-STORE-003, PK-SEC-021 (PK-SEC-022 for cache files).
- Files: `adapters/upstream_cache_fs.py` (`FsUpstreamCache`,
  `LocalUpstreams`), `core/inheritance/tree.py` (`TreeReader`), fakes
  `tests/fakes/inheritance.py`; tests
  `tests/unit/adapters/test_upstream_cache.py`.
- Design: reads go through the `FileSystem` port that the caller
  passes, so a serving snapshot stamps and digests every cache file it
  used (A4-10, A4-20); writes use the local filesystem directly and
  raise unless the cache was opened writable (only `fetch`). The cache
  directories must be real directories: a link at `.processkit`,
  `upstreams`, or `v1` makes the cache absent for reads and refuses
  writes.
- F-04 (N-34): a manifest is JSON Lines (`commits/<commit>.jsonl`): one
  header line, one line per entry; bounds 16 384 bytes per line,
  200 000 entries, 256 MiB per manifest, 1 MiB and 4096 names for
  `refs.json`. A damaged or oversized file makes the commit absent.
- F-18: links are resolved lexically in every path component; a blob
  that is missing or does not have the SHA-256 of the manifest sets
  `TreeReader.damaged` (the commit then counts as not fetched).
- Deviations: no `source.json` is written (the source string is not
  needed to read the cache); the digest of a manifest is recomputed by
  the core (`content_digest`), not by the adapter, because adapters may
  import only ports and kernel.

### WP4-06 Git fetch adapter

- Requirements: PK-INH-034, PK-SEC-003, -015, -028.
- Files: `adapters/git_fetch.py`; tests
  `tests/unit/adapters/test_git_fetch.py` (real Git 2.47.3, local
  repositories, a recording `git` on `PATH`).
- As built against the plan and F-01, F-02, F-03, F-16: every command
  has `--git-dir=<private>/repo.git` (also `ls-remote`), runs in an
  empty private working directory, with `GIT_CEILING_DIRECTORIES`,
  `GIT_DISCOVERY_ACROSS_FILESYSTEM=0`, `GIT_NO_LAZY_FETCH=1`,
  `GIT_ALLOW_PROTOCOL=file:https:ssh`; `GIT_DEFAULT_HASH` is removed
  and `--object-format` is always given; a source and a commit are
  classified again before they become an argument; the size of the
  private directory is polled against 2 GiB; a tree is bounded to
  200 000 entries; standard output and standard error go to files in
  the private directory and never into a result.
- Readings: "no configuration or credentials from the serving
  repository or the user" is read as: the serving repository's
  configuration is never read, and processkit passes nothing that it
  took from the user or from content; the Git configuration of the
  operating-system user stays in force, as PK-INH-034 requires for
  credential helpers. Git floor: 2.47.0 (the version line of the
  development container; contains the 2.45.1 fixes). Whether that line
  still receives upstream security fixes could not be checked offline;
  the owner confirms the floor.
- Found with real Git: `ls-remote` lists the peeled value of an
  annotated tag only when the pattern `<name>^{}` is given too; the
  command table row gains these patterns. `ls-remote` from a SHA-1
  private repository lists a SHA-256 source.
- Not done: the credential-helper recording test of the plan (needs an
  authenticated source); a failed `fsck` is not told apart from an
  unreachable source (both are a failed fetch step; F-16 fourth item).

### WP4-07 Override engine, WP4-08 Provenance

- Requirements: PK-INH-012, -013, -016, -050 to -053; PK-STD-006, -007;
  PK-CONT-023 (WP4-07); PK-INH-015, -055, -061, -062 (WP4-08; the
  status integration is in wave 4).
- Files: `core/inheritance/overrides.py`, `provenance.py`; tests
  `tests/unit/inheritance/test_overrides.py`.
- Readings: the first failing check of plan section 4.9 rejects the
  override; an override whose shape the engine cannot rely on (a
  missing required member, an effect the kind does not allow) is left
  to the schema of the kind and the item is served as a local item;
  `spec.overrides.name` may be `<name>` or `<namespace>/<name>`.
