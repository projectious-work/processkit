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

## Merge of the PK1-P3 integration fixes

`git merge feat/pk1-p3-mcp-impl` (merge commit `97665ece`) at the wave 2
boundary, no conflict. Applied to the P4 code as the integration owner
asked: every cache write is relative to a directory descriptor that is
opened component by component with `O_NOFOLLOW` (`_descend`), temporary
files are created exclusively, and files appear by a replace relative to
that descriptor; the lock is written only through the hardened write
pipeline; `lock` binds `processkit.toml`, the lock, and the cache files
it used, and `fetch` binds `processkit.toml` and the lock, as plan
inputs.

## Wave 3 — resolver and fetch (WP4-09, WP4-10)

### WP4-09 Resolver

- Requirements: PK-PROD-009; PK-INH-010, -011, -014, -046 to -049.
- Files: `core/inheritance/resolve.py`, `core/repository/itemset.py`
  (`upstream`, `provenance`, `override_files`, `shadow`, `amended_by`,
  `local_paths()`, `file_pairs()`); tests
  `tests/unit/inheritance/test_resolve.py` (the PK-TEST-003 matrix on
  fakes, with the order-shuffling property test).
- Design (A4-04): the resolver runs before the validation engine, over
  loaded documents. It attaches the inheritance findings, drops what is
  not served, and builds the served item of an `amend`; the engine then
  validates the effective set once, with the known profiles of the
  repository and its upstreams. The local amending item stays in the
  set as a `shadow`: it is checked as a file and never served; its
  findings are copied to the amended item.
- Readings:
  1. N-35 (F-05): the direct entries of the lock in use are resolved,
     not the declarations; entry names stand in for upstream names.
  2. E-03 (F-09): candidates are compared by their provenance in the
     providing upstream's own frame; the first upstream in code point
     order, or the winner, is reported; a winner for a merged item is
     not unused; an override may name any upstream of the merged group.
  3. PK-INH-048 read literally: a stale override in an upstream is an
     `inheritance.` error there, so the item is not served downstream
     and the upstream is reported invalid with that code.
  4. N-13: a conflict and a rejected override serve the local item as
     invalid; the inherited item is not served. A malformed override
     (the engine cannot rely on its members) is left to the schema of
     the kind and hides the inherited item too.
  5. N-17 with F-17: only an unparsable upstream `processkit.toml` or
     one with an unsupported `schema-version` (or a missing file, code
     `cli.root-not-found`) gives `inheritance.upstream-invalid`; every
     other finding in it changes nothing downstream.
  6. N-11: an upstream whose own lock cannot be used gives
     `inheritance.upstream-lock-invalid` and contributes only its own
     items; a serving lock whose entries below a name differ from that
     upstream's own lock is `inheritance.lock-outdated`.
  7. N-18: an item is restricted where a repository below marks it;
     in the marking repository itself `restricted` is false.
- Not done: the memo of unchanged upstream resolutions (plan section
  4.8). Every load reads the upstream trees again; the serving session
  loads only when a stamp moved.

### WP4-10 Fetch operation

- Requirements: PK-INH-004, -036, -037, -039; PK-CLI-052.
- Files: `core/operations/fetch.py`, `core/inheritance/fetchplan.py`,
  `core/ports.py` (`Confirmer.note`); tests
  `tests/unit/operations/test_fetch.py`.
- Readings: N-05 (`client` contacts nothing and lists the needed
  commits that are in the cache; `server` resolves refs and writes no
  cache file; the Git adapter still creates and removes its private
  directory under `.processkit/upstreams/v1/tmp/`); N-06, N-07, N-08 as
  written; a failed commit that several entries need gives one
  diagnostic that names the first entry name; a bound gives
  `security.limit-exceeded` with `evidence.limit` and
  `evidence.upstream`; an invalid serving lock is reported and the
  declared upstreams are still fetched; an outdated lock is not
  reported by `fetch`.
- F-01: sources of an upstream lock pass the classifier in the lock
  reader; a rejected one makes that lock `inheritance.upstream-lock-
  invalid` (reason `schema`), no process is started for it, and the
  value appears in no result, diagnostic, or argument vector (tested
  with a token, an option-like host, `ext::`, and `http`).

## Wave 4 — reads and the lock command (WP4-11, WP4-12, WP4-13)

### WP4-11 Inheritance service and read path

- Requirements: PK-INH-045, -059; PK-MODEL-041, -057, -066, -074;
  PK-CONT-021; PK-CLI-005, -042, -043.
- Files: `core/inheritance/service.py`, `access_import.py`,
  `core/operations/repository.py` (`open_snapshot`, `inheritance_env`),
  `common.py` (`repository_diagnostics`), `validate.py`, `selection.py`,
  `planned.py`, `get_context.py`, `core/validation/engine.py`,
  `containers.py`, `extensions.py`, `relations.py`,
  `core/serving/status.py`, `matching.py`,
  `core/repository/revision.py`; `adapters/upstreams_none.py` removed;
  tests `tests/unit/inheritance/test_reads.py`.
- Readings:
  1. N-01 as the table states. One addition: with upstreams declared
     and no lock, and with an invalid lock, the override, conflict, and
     winner rules are not evaluated (local items only).
  2. Findings that no item carries (lock, winners, upstreams, the
     restricted list, the import list) are attached to every result
     that has a snapshot, in CLI and MCP alike; `validate` (every form
     and the MCP tool, F-07) reports `inheritance.lock-outdated` as an
     error, every other command as a warning.
  3. N-14: `validate` covers the effective set; a finding inside an
     upstream copy has `evidence.upstream` and a `file` relative to
     that upstream. A file selection (`-f`) selects files of the
     serving repository only.
  4. N-15: `status.references[].origin` is present when the target's
     origin is an upstream.
  5. N-27: the import list is checked when a snapshot is opened;
     the warning is a diagnostic of every result, not a separate log
     record at server start.
- Changed pre-P4 tests (they encoded the interim behavior "a declared
  upstream is never fetched"): `test_read_operations`, `test_snapshot`,
  `test_listing_pin` (health variants; a file that is not a lock now
  fails the check `lock`), `test_kind_rules` (a well-formed override
  without a target gets `inheritance.override-target-not-found`),
  `test_conformance`, `test_main` (stub lists).

### WP4-12 Serving integration

- Requirements: PK-PROD-006; PK-MCP-030, -032, -042, -089, -090, -092;
  PK-STORE-041, -062.
- Files: `core/operations/serve.py` (`load_state`),
  `core/serving/snapshot.py` (`known_profiles`), `mcp/serve.py`.
- As built: the cache is read through the recording filesystem of the
  snapshot, so its files are stamped and enter the internal source
  digest without a separate probe list; the generation formula is
  unchanged (inherited items enter with their upstream file pairs, an
  amended item also with the local override files, duplicates kept:
  F-13). N-02 with F-06: health reports `lock` failed and the state
  `blocked` for an outdated or invalid lock while tools keep serving;
  only an entry that is not usable from the cache gives `data` null.
  N-16 and N-26 as written; an inherited item is never `uncommitted`,
  an amended one is when its local override file is.

### WP4-13 Lock operation

- Requirements: PK-INH-002, -020, -041 to -044, -057, -058;
  PK-CLI-004, -044; PK-SEC-018.
- Files: `core/operations/lock.py`, `core/inheritance/locking.py`,
  `changes.py`; tests `tests/unit/operations/test_lock.py`.
- Readings: E-01 (an item may be in `added` and in
  `newlyConflicting`), E-02 (PK-STORE-056 without exception: tested as
  a refusal), F-11 (overrides compared whole), F-12 (`lock` with no
  declaration and no file plans `create` of an empty lock), N-09 to
  N-12 and N-25 as written. PK-INH-058: when a commit of a current
  direct entry is missing, everything that entry provided, also through
  the entries below it, counts as absent. `inheritance.digest-mismatch`
  in `lock` carries `nextAction` `run-fetch`.

## Wave 5 — CLI (WP4-14)

- Files: `cli/main.py`, `cli/table.py`, `cli/render/text.py`,
  `cli/confirm.py`, `ontology/source/release.json`; tests
  `tests/unit/cli/test_lock_fetch.py` (in-process `main` and one real
  stdio server process, real Git repositories: company, platform,
  project; journeys 1, 3, 4, 5, 6, 7, 9, 10, 11, 12).
- Deviations: there is no `cli/requests.py` and no
  `core/operations/unavailable.py` change (the stub list is release
  data); `lock UPSTREAM` without `--update` is checked by the operation
  (`cli.unexpected-argument`). The change summary is printed through
  `Confirmer.note` before the plan (standard error, standard output on
  a dry run); the wide listing has an `ORIGIN` column.
- Smoke test by hand with `python -m processkit` in temporary
  repositories: lock before fetch (exit 3), fetch, lock, `get -o wide`,
  validate, `lock --update --dry-run`; `git status` shows only
  `processkit.toml` and `processkit.lock`.

## Wave 6 — conformance and closure (WP4-15)

- Requirements: PK-PROD-026; PK-INH-003, -021, -056; PK-SEC-001, -005;
  PK-TEST-003, -004, -005, -007, -008.
- Files: `tools/gen/inheritance.py`, `tools/generate.py`,
  `docs/reference/inheritance.md` (generated, under the drift check),
  `docs/dependencies.md`, `README.md`, `CHANGELOG.md`,
  `dev-notes/PK1-P4-inheritance.md`; tests
  `tests/unit/inheritance/test_reference.py` and the tests named above.
- Not done:
  1. `tools/perf/corpus.py` with two locked upstreams and the smoke
     measurement on it.
  2. The plan's git stand-in "that refuses every network subcommand"
     for every command; instead the journey 7 test records every
     started process with sockets patched to fail, and the
     architecture tests prove that only `cli/main.py` can construct a
     fetcher.
  3. Security negatives inside an upstream copy cover traversal,
     link escape, oversized, malformed, and deeply nested files, and an
     operator key in an upstream `processkit.toml`; embedded
     instructions and a skill script inside an upstream copy have no
     test of their own (the P3 tests cover them for local content, and
     the read path is the same).

## Contract defects and open readings for the owner

| # | Reference | Finding | Reading used |
|---|---|---|---|
| D-01 | PK-INH-057 against journey 5 step 3 (E-01) | `added` in the journey leaves out an item that only the new lock provides | PK-INH-057: the lists are not disjoint |
| D-02 | PK-STORE-056 against journeys 3, 4, 11 (E-02) | the journeys run `lock` over an uncommitted lock | the lock must be committed first |
| D-03 | PK-INH-047 against `provenance.schema.json` `location.upstream` (E-03) | a diamond never merges if the entry name is compared | compared in the providing upstream's frame; reported entry: first name in code point order, or the winner |
| D-04 | `lock.schema.json` `entry.source` (N-33) | the schema does not constrain sources | the declaration rules apply; a rejected source makes the lock invalid |
| D-05 | PK-INH-045 against PK-INH-046 (N-35) | which upstreams are resolved under an outdated lock | the direct entries of the lock |
| D-06 | PK-INH-048 with PK-INH-053 | a stale override in an upstream removes the item downstream, although "the override still applies" in the upstream | literal reading of PK-INH-048 |
| D-07 | `health.checks` `lock` against PK-INH-045 (N-02) | `blocked` although reads serve | reported state only |
| D-08 | PK-INH-058 | whether items of entries below a missing entry count as absent | they do |
| D-09 | `files[processkit.lock].no_upstreams` (F-12) | `lock` without a declaration writes an empty lock in every repository | as amended |
| D-10 | `errors.owned` `inheritance.upstream-missing` category `environment` | a ref that is not a valid reference name is a configuration mistake, reported as an environment failure | as listed |
| D-11 | PK1-P3 code, not this contract | `mcp serve --stdio` sometimes ends with SIGABRT at interpreter shutdown ("could not acquire lock for <stdout> at interpreter shutdown, possibly due to daemon threads"), about 1 run in 20 under load; the P3 process tests are flaky for this reason | not changed here |

## Not satisfied or only in part

- PK-INH-030, -031, -060 and the shared-server halves of PK-INH-059,
  -061, PK-SEC-001, -005, -015: PK1-P5 (handed over). The plug points
  exist: `Item.upstream` (declaring entry name), `provenance.restricted`
  and `restrictedBy`, `access_import.imported`.
- PK-INH-034 with an authenticated source and a recording credential
  helper: not tested (needs a local TLS server); the adapter adds no
  credential and forwards the user's environment and Git configuration.
- PK-SEC-003 / F-03: the Git floor is tested with the container's
  version and a stand-in below it; no second real Git version was
  available.
- F-16 fourth item: a failed `fsck` during fetch is reported as
  `inheritance.upstream-unreachable`, not as a content failure.
- PK-PERF-002 with upstreams: not measured (corpus generator not
  extended).
- The plan's `tests/component` and `tests/conformance` directories are
  folded into `tests/unit` (task brief); the acceptance suite was never
  read or run by this track.

## Integration loop 1

Base: `git merge feat/pk1-p3-mcp-impl` (commit `e41ef9cf`; merge commit
`a3abbcad`); conflicts in `docs/dependencies.md` (both sides added
text; both kept) and the generated `MANIFEST.json` (regenerated). The
PK1-P3 defect D-11 (abort at shutdown) is closed by that branch.

| Finding | Status | Change | Tests (`tests/unit/inheritance/test_loop1.py`) |
|---|---|---|---|
| IL4-01 `lock` and a cached digest mismatch | fixed | `locking.new_lock` compares every kept entry, and the entries below it, with the digest recorded for its cached commit; a difference is `inheritance.digest-mismatch` (environment, `expected`, `actual`), `data` is null, nothing is written. An absent commit stays no failure for a kept entry (N-09) | `test_il4_01_*` (direct and transitive entry, real and dry run) |
| IL4-02 commit-ID ref the source lacks | fixed | `data.refs[].commit` is null when the ref is a commit ID and the commit could not be read at its source; no resolution is stored | `test_il4_02_*` |
| IL4-05 severity of `lock-outdated` in `validate` | fixed | `common.result` raises the severity for the command `validate` on every path, also without a snapshot (blocked state, serving session, draft) | `test_il4_05_*` (repository, draft, MCP tool; `list` keeps the warning) |
| IL4-06 item-scoped findings | fixed | `common.repository_diagnostics` with the addressed identity of `get TYPE NAME` and `describe` | `test_il4_06_*` |
| health check `lock` (PK1-P3 F-14) | verified | no change: the check comes from the lock state of the resolution | `test_the_lock_health_check_evaluates_the_lock` |

Reading for IL4-06, applied to every case:

- Findings an item carries (`inheritance.conflict`, a rejected or stale
  override) are in that item's `status.validation` and are result
  diagnostics only in `validate`. This was so before the loop.
- `inheritance.winner-missing` (scope `item`, no served item carries
  it): an error in `validate`; reported by `get TYPE NAME`, `describe`,
  and the MCP tools `get` and `explain` only when they address that
  identity (then next to `item-not-found`); a warning in results with
  many items (`get TYPE`, `get context`, the MCP tools `list` and
  `get_context`), so the missing item is not left out silently and the
  command succeeds.
- Repository-scoped findings keep their reporting on every command:
  lock invalid or outdated, upstream not fetched, and also
  `inheritance.upstream-invalid`, `inheritance.upstream-lock-invalid`,
  and `inheritance.winner-invalid` (scopes `upstream` and
  `configuration`). Open for the owner: an `upstream-invalid` that
  concerns one item of one upstream is still an error of every read.
- Reading for IL4-02: a commit-ID ref also resolves to null when its
  source is unreachable; `fetch --dry-run=server` contacts no source
  for a commit-ID ref and reports the ID.
- Health: an unparsable lock fails the check `lock` with the parser's
  code (`security.malformed-input`), as review F-08 gives one
  diagnostic per unusable lock.

## Verification round 1

Findings returned by the independent verification, with the decisions
of the integration owner on the observations. Tests:
`tests/unit/inheritance/test_verify1.py` (fakes) and the
`test_verify1_*` tests of `tests/unit/cli/test_lock_fetch.py` (real
temporary Git repositories).

| Finding | Status | Change |
|---|---|---|
| F-01 transitive digest of the serving lock in `fetch` | fixed | Cause: the digest that an upstream's own lock names for an entry overwrote the digest of the serving lock for the same entry name. `fetchplan.Need` now keeps the digests of the serving lock apart from those an upstream's lock names (`hints`); a hint never replaces a serving digest. Digests are judged once, when every entry that needs a commit is known (`_Fetch.finish`): each differing entry gets `inheritance.digest-mismatch` (`expected` from the serving lock), the commit is reported `failed` for it, and it is not kept when no named digest matches |
| F-02 undeclared lock entries | fixed | Resolver: at every depth only entries that the upstream declares (name, source, ref) are read; when the entries below an upstream differ from the own lock of one of its upstreams, that upstream is `inheritance.upstream-lock-invalid` (reason `outdated`) and contributes its own items only. `lock`: the own lock of a new upstream is checked recursively before anything is copied. `fetch`: commits are reached only by following declarations (`_Fetch.expand`); transitive entries of the serving lock are fetched only where the upstream on their path declares them. An entry that is never asked for is not reported as not fetched |
| F-03 damaged cache files | fixed | Cause: sealing a commit skipped a blob whose file name already existed, so a damaged stored blob survived a new fetch. The staged blob now always replaces the stored file (atomic, never through a link). `fetch` already verified the manifest and every blob of a commit it reports as `present` |
| F-04 scheme letter case | fixed | The credential rules apply to the scheme in any letter case; only lowercase schemes are accepted forms |
| F-05 `fetch --dry-run=server` | fixed | The Git adapter removes every cache directory that the run created and that is still empty; a dry run leaves no directory |
| F-06 linked cache directory | fixed | A cache directory that is a link, or cannot be used, gives `inheritance.upstream-unreachable` (environment, reason `cache-directory`) for each upstream; no internal error; nothing is written through the link |
| F-07 development note | done | `dev-notes/PK1-P4-inheritance.md` updated; `roadmap.yaml` is left to the integration owner, as instructed |
| O-2 query or fragment in a source | fixed | The contract's source forms allow a URL with a query, so it is accepted; `kernel.sources.display` and the `Redactor` replace the query and the fragment by `[REDACTED]` in `fetch` data, text notes, logs, diagnostics, `config view`, and `status.provenance`. The lock keeps the source exactly as declared (`lock.schema.json`) |
| O-3 item-scoped `inheritance.upstream-invalid` | fixed | A finding with `evidence.item` follows the IL4-06 rule: an error in `validate`; absent from a single-item read of another item; a warning on results with many items; for the item it concerns, an error when the item is not served and a warning when another upstream still provides it. An upstream error without an item stays an error of every command |
| O-6 URL components that start with `-` | fixed | user, host, port, and the first path segment are checked; a port must be a number |
| O-1, O-4, O-5, O-7 | not changed | owner items by decision of the integration owner; their text is in the verification report, which this track did not receive |

Readings added:

- Storing and following are different (decided by the integration
  owner after a regression of this round): `fetch` stores every commit
  that the serving lock names, each verified against the serving
  lock's digest for its entry, also below an entry that failed
  (PK-INH-036, PK-INH-039, journey 6 step 3). It follows only
  declarations: a source that appears only in an upstream's own lock
  without a declaration on its path is never contacted, and no
  undeclared entry is resolved, copied, or served. Test:
  `test_locked_commits_below_a_mismatching_entry_are_still_stored`
  (real Git).
- `lock` after such a `fetch`: the commit is not in the cache, so a
  kept entry is not compared (N-09) and the run changes nothing; the
  mismatch stays reported by `fetch` and reads stay
  `cli.upstream-not-fetched` for that entry.
- N-01 narrowed: `cli.upstream-not-fetched` is reported for the
  entries the resolution asked for, not for entries below a missing
  one.

## Verification round 2

| Finding | Status | Change |
|---|---|---|
| R-01 nested entries of the serving lock that contradict the upstreams' own locks | fixed | Resolver: where the entries below an upstream in the lock in use differ from that upstream's own valid lock, the lock in use is outdated (`inheritance.lock-outdated` for the serving lock, at every depth) and only the entries that both locks name alike (name, source, ref, commit) are resolved; the upstream is no longer reported as `inheritance.upstream-lock-invalid` for a difference that is not in its own lock. `lock`: for a kept entry the transitive entries are taken again from the lock at that upstream's locked commit when it is in the cache, so plain `processkit lock` removes a bogus entry and restores a swapped one |
| O-9 fix text for reason `cache-directory` | fixed | `inheritance.upstream-unreachable` with that reason carries a fix about `.processkit`, not about the source or the network |

Reading chosen for R-01 (PK-INH-041, -042, -044, -045, -054): PK-INH-042
keeps "every entry whose declared upstream still has the same source
and ref", which names the entry of the declared upstream; PK-INH-041
says the transitive entries are taken "from the `processkit.lock` at
that upstream's locked commit". So plain `lock` always derives the
transitive entries from the kept upstream's own lock, and the fix of
`inheritance.lock-outdated` ("run processkit fetch, then processkit
lock") works without `--update`. Limits, kept from earlier readings:

- When the kept upstream's commit or a usable own lock is not in the
  cache, the entries below it stay as they are (N-09).
- A digest that differs is not repaired silently: `lock` still fails
  with `inheritance.digest-mismatch` when a cached commit does not match
  a locked digest (IL4-01), and reads still treat that entry as not
  fetched. After `fetch` refused such a commit, plain `lock` reports
  `cli.upstream-not-fetched` for the entry (it needs the commit to
  compute the change summary); the lock is repaired from Git, as the
  fix of the mismatch says.
- A serving entry that names another source or commit than the
  upstream's own lock is not resolved; the items it would provide are
  not served until `lock` has run.

Tests: `test_verify2_r_01_*` (three variants) and `test_verify2_o_9_*`
in `tests/unit/cli/test_lock_fetch.py`, with real temporary Git
repositories.

## Correction note (PK1-P8)

Added on 2026-11-12 under finding V1-11 of the PK1-P8 verification
round 1. The text above is unchanged. Two phrases read as settled and
are not: "the decisions of the integration owner on the observations"
(section "Verification round 1") and "decided by the integration
owner" (reading "Storing and following are different"). Both name
interim readings of the integration owner, recorded for the product
owner as OD-29 and OD-61 of `dev-notes/cycles/PK1-P8/baseline.md`,
section 5. The product owner has decided neither.
