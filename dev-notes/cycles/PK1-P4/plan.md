# PK1-P4 — implementation plan

Step 2 of the spec-driven development cycle. Baseline, consumed
contracts, and ambiguities (E-01 to E-03, N-01 to N-32):
[`baseline.md`](baseline.md). Requirement rows:
[`traceability.md`](traceability.md). This plan writes no product code.
It builds on [`../PK1-P2/plan.md`](../PK1-P2/plan.md) and
[`../PK1-P3/plan.md`](../PK1-P3/plan.md), each as amended by its
`plan-amendments.md` ("P2 plan", "P3 plan" below).

## 1. Result in one paragraph

The core gains one package, `processkit.core.inheritance`. It reads
upstream declarations, models the lock, computes content digests,
resolves the repository and its locked upstreams into one effective
item set, applies overrides, and builds provenance. It is pure: it
reaches upstream content only through a new `UpstreamCache` port, and
only `processkit fetch` holds the second new port, `UpstreamFetcher`.
Two adapters implement them: a cache store under `.processkit/` that
keeps each fetched commit as a manifest plus content-addressed files,
and a Git adapter that runs a small, fixed set of hardened `git`
commands in a private temporary repository. `processkit lock` is one
more operation on the P2 write pipeline. Every read operation of the
CLI and of the MCP server receives inherited items through the
`Upstreams` hook that P2 left, so both interfaces serve the same items
with the same provenance.

## 2. Decisions

### 2.1 The cache stores exported trees, not Git repositories

Decision: `fetch` copies each needed commit out of Git once, as a
manifest (`path`, `type`, SHA-256, size per tree entry) and
content-addressed files. Reads never start Git for upstream content.
The private Git repository of a fetch run is temporary.

| Criterion | Exported tree (chosen) | Bare Git repository per source in the cache | Checked-out working tree per commit |
|---|---|---|---|
| PK-INH-038 (digest independent of the object format) | the manifest is the digest input; SHA-1 and SHA-256 sources look the same afterwards | every read needs Git and the object format | needs a walk of the tree and care for file modes |
| PK-INH-003, PK-SEC-005 (reads offline, no process) | reads use files only | one Git process per file or a long-lived batch process in the server | reads use files only |
| PK-SEC-001, -003, PK-STORE-013 (containment, no execution) | no upstream path is ever a filesystem path; symbolic links are data | safe, but a repository with configuration and a hooks directory stays on disk | upstream paths, links, and `.git` files are created on disk; case-insensitive filesystems collide |
| PK-MCP-042, -092 (cheap change check per request) | one manifest file per lock entry to stat | pack and ref files | many files |
| PK-STORE-003, PK-ARCH-014 (disposable) | yes | yes | yes |
| Cost of a repeated fetch | a shallow fetch per missing commit | incremental | incremental |
| Disk use | every blob up to 16 MiB once (shared by digest) | packed | full tree per commit |

Cost: no incremental transfer, and whole trees are copied although
only governance files are read. Both are accepted for v1 (governing
repositories are small); the bounds of baseline N-22 stop a runaway
fetch. WP4-01 records the decision as
`docs/adr/0003-upstream-cache-stores-exported-trees.md` (status
"proposed") for the owner.

### 2.2 Git is used through the `git` program only

No Git library becomes a dependency (PK-SEC-011, -031; the user's
credential helpers and SSH setup work only with the real program,
PK-INH-034). Git 2.30 or later is an external runtime prerequisite of
`fetch` and is recorded in `docs/dependencies.md` under a separate
heading (security standard, "external runtime prerequisites").

### 2.3 Resolution is core logic

The P2 plan placed an `Upstreams` port with the adapter
`upstreams_none.py`. Resolution has no I/O of its own, and PK-TEST-003
asks for many resolution tests. The `Upstreams` protocol therefore
stays as the hook of `repository/itemset.py` and of the P3 health
check, but its implementation becomes `core/inheritance/service.py`;
the adapter `upstreams_none.py` is removed. I/O moves one level down,
behind `UpstreamCache`.

## 3. Assumptions about the P2 and P3 code, to re-check when it lands

WP4-01 starts with this check and records each result in the
development note. A difference is reported to the integration owner
before dependent work starts.

| # | Assumption | Used by |
|---|---|---|
| A4-01 | `Upstreams.resolve(local_items, project_config)` is called by `repository/itemset.py` for every operation that loads items, and `Upstreams.health()` by `serving/health.py` | WP4-11, WP4-12 |
| A4-02 | `ProjectConfig` exposes `[[upstream]]`, `[[winner]]`, `[downstream]` as typed values in the frozen shapes; a source with user information is `cli.config-forbidden-key` and is redacted in `config view`; whether duplicate names are checked (N-30) | WP4-02 |
| A4-03 | the loader can load a repository from any object that offers the read methods of `FileSystem` and a root, without root selection and without the Git top-level check; it returns per item the list of its files with digests | WP4-05, WP4-11 |
| A4-04 | the validation engine accepts an item set in which some items are already validated, and builds the kind table from the OntologyExtensions of that set | WP4-11 |
| A4-05 | `serving/status.py` has the complete provenance type (`origin`, `overrides`, `restricted`, `restrictedBy`) and a slot for `references[].origin`; views are built from the item value they are given | WP4-08, WP4-11 |
| A4-06 | the write pipeline takes a plan with one target, lets the operation return `data` (P2 amendment F-09 made `data` null for writing commands), and prints extra text with the plan before the prompt | WP4-13 |
| A4-07 | the envelope of a writing command can carry a plan with empty `changes` and no confirmation step (`fetch`) | WP4-10 |
| A4-08 | the command table has the full grammar of `lock [--update] [UPSTREAM...]` and `fetch`; UPSTREAM without `--update` is `cli.unexpected-argument`; both commands are on the stub list of `unavailable.py` | WP4-14 |
| A4-09 | `ontology/source/diagnostics.json` covers only the five `interfaces.yaml` files of P2 plus consumed codes; whether `cli.upstream-not-fetched` has `nextAction` `run-fetch` | WP4-01 |
| A4-10 | `Snapshot` has `lock_digest`, known profiles, the internal source digest (P3 N-16), and probe paths as members; a blocked snapshot serves `data` null (P3 N-10) | WP4-12 |
| A4-11 | the generation function takes items with their file digests and does not assume a local file | WP4-12 |
| A4-12 | the architecture test allows `subprocess` only in `adapters/git_cli.py` and forbids network modules everywhere | WP4-01 |
| A4-13 | `RepoPath` rejects paths under `.processkit/`, so the cache cannot use the item write path; only `writes/pipeline.py` calls `write_atomic` (I-11) | WP4-05 |
| A4-14 | `mcp serve` and `get context` wrap the `FileSystem` so that writes raise (I-19) | WP4-11 |
| A4-15 | `kernel/digest.py`, `kernel/jcs.py`, and the canonical JSON writer of `text/jsonio.py` are usable from a new core package | WP4-03, WP4-04 |
| A4-16 | the text renderer has a slot per command; `get TYPE` text can show an origin column | WP4-14 |
| A4-17 | `content-kinds.applicability-missing` (PK-CONT-021) is not raised for an amending item whose `spec` contains only `overrides` | WP4-07 |
| A4-18 | `revision.uncommitted` already considers `processkit.lock`; `GitReader.status` reports the lock file | WP4-12, WP4-13 |
| A4-19 | `_data/release.json` holds the lock format version `lock.processkit.projectious.work/v1` reported by `version` | WP4-03 |
| A4-20 | the P3 probe starts no process when nothing changed and accepts more paths | WP4-12 |
| A4-21 | owner decisions on the open items of P2 and P3 (E-02 of P2 for `validate` data; N-10, N-24 of P3) since their amendments | WP4-01 |

## 4. Module design

### 4.1 Layers and files

```text
processkit.cli / processkit.mcp        adapters (P2, P3); lock and fetch
        |                              rendering added
processkit.core.operations             lock.py, fetch.py (new); validate,
        |                              describe, list, get (unchanged API)
processkit.core.inheritance            declarations, lockfile, digest, refs,
        |                              overrides, provenance, resolve,
        |                              service, locking, changes, fetchplan
processkit.core.ports                  UpstreamCache, UpstreamFetcher (new)
        ^
processkit.adapters                    upstream_cache_fs.py, git_fetch.py
```

Rules added to the architecture test:

- `core/inheritance` imports kernel, text, paths, ontology, config,
  repository, validation, and kinds; nothing of the core below
  `operations` and `serving` imports it except through the `Upstreams`
  protocol. Packages stay acyclic.
- `subprocess` is allowed in exactly two modules:
  `adapters/git_cli.py` (P2, read-only) and `adapters/git_fetch.py`.
- `adapters/git_fetch.py` is imported only by the composition code of
  `processkit fetch`; no module reachable from `processkit.mcp`, from
  a read operation, from `operations/validate.py`, or from
  `operations/lock.py` imports it. `UpstreamFetcher` is a parameter of
  `operations/fetch.py` only.
- No module under `src/` imports a network module (unchanged). Git
  does the network I/O.
- The write methods of `UpstreamCache` are called only from
  `operations/fetch.py`.

New and changed files:

```text
src/processkit/
  core/
    ports.py                    # changed: UpstreamCache, UpstreamFetcher,
                                #   TreeReader, value types; Upstreams
                                #   gains probe_paths()
    inheritance/
      __init__.py
      declarations.py           # UpstreamDecl, WinnerDecl, source and ref
                                #   classification, safety checks
      lockfile.py               # Lock, LockEntry, parse, serialize, states
      digest.py                 # manifest entry, content digest, stream
                                #   hashing
      refs.py                   # ref classification and resolution order
      overrides.py              # override checks and effects
      provenance.py             # Location, OverrideRecord, Provenance,
                                #   reframing, restricted marks
      resolve.py                # effective item set, winners, conflicts
      service.py                # InheritanceService (Upstreams), health,
                                #   lock states for reads
      locking.py                # new lock from declarations and cache
      changes.py                # change summary of two resolutions
      fetchplan.py              # which commits a fetch needs, and why
      access_import.py          # names of inheritance.import-access-rules
                                #   against the lock (PK-INH-059)
    operations/
      lock.py  fetch.py         # new
      unavailable.py            # changed: lock and fetch leave the list
      validate.py               # changed: lock-outdated severity, drafts
    config/project.py           # changed only if A4-02 fails
    repository/itemset.py       # changed: carries the resolution result
    validation/containers.py  extensions.py  refs.py   # changed: inherited
    serving/status.py           # changed: provenance and reference origin
                                #   from the resolution
    serving/snapshot.py  health.py  profiles.py        # changed
  adapters/
    upstream_cache_fs.py        # cache store and TreeReader
    git_fetch.py                # hardened Git child processes
    upstreams_none.py           # removed
    probe_local.py              # changed only if A4-20 fails
  cli/
    main.py  table.py  requests.py  render/text.py     # changed
ontology/source/diagnostics.json                       # changed
tools/perf/corpus.py                                   # changed: upstreams
docs/reference/inheritance.md                          # generated
docs/adr/0003-upstream-cache-stores-exported-trees.md  # proposed
docs/dependencies.md                                   # changed
tests/fakes/inheritance.py      # in-memory cache, fetcher, repository
                                #   chains (company, platform, project)
tests/unit/inheritance/  tests/unit/operations/test_lock.py, test_fetch.py
tests/component/upstream_cache/  tests/component/git_fetch/
tests/conformance/inheritance/
```

### 4.2 Ports

| Port | Operations | Adapter | Used by |
|---|---|---|---|
| `UpstreamCache` (new), read side | `resolution(source, ref) -> commit or None`; `record(source, commit) -> CommitRecord(digest, object_format) or None`; `tree(source, commit) -> TreeReader`; `paths(pairs) -> repository-relative cache paths` (for the probe and for plan inputs) | `upstream_cache_fs.py` | `service.py`, `locking.py`, `fetchplan.py` |
| `UpstreamCache`, write side | `stage(source, commit) -> StagedCommit` with `add(entry, chunks)`, `seal(digest)`, `discard()`; `put_resolution(source, ref, commit)`; `drop(source, commit)` | `upstream_cache_fs.py` | `operations/fetch.py` only |
| `TreeReader` (value of the port) | the read methods of `FileSystem` over one stored tree: `lstat`, `stat`, `read_bytes(path, limit)`, `list_dir`, `real_path` | `upstream_cache_fs.py` | the P2 loader (A4-03) |
| `UpstreamFetcher` (new) | `probe() -> Git version or failure`; `list_refs(source, names) -> advertised refs`; `export(source, commit) -> iterator of (TreeEntry, chunks)`, or a typed failure `unreachable` or `missing` | `git_fetch.py` | `operations/fetch.py` only |
| `Upstreams` (P2, changed) | `resolve(local_items, project_config) -> Resolution`; `health()` (P3); `probe_paths() -> tuple` (new) | `core/inheritance/service.py` (core, not an adapter) | `itemset.py`, `snapshot.py`, `health.py` |
| `FileSystem`, `GitReader`, `Confirmer`, `Interrupt` (P2) | unchanged | unchanged | lock file reads, write pipeline, cancel of a fetch |

Read operations and the MCP server receive an `UpstreamCache` whose
write methods raise (the same wrapper idea as P3 I-19).

### 4.3 Configuration keys

No new key. This cycle gives meaning to keys the P2 catalog already
holds:

| Key | Layer | Rule added in this cycle |
|---|---|---|
| `[[upstream]] name`, `source`, `ref` | project | names unique (N-30); source form and credential check (N-03); option-safety check (N-04); order has no effect |
| `[[winner]] item`, `upstream` | project | checked against the resolution (PK-INH-049) |
| `[downstream] restricted` | project | each name must be a local item (PK-INH-061) |
| `inheritance.import-access-rules` | operator | names checked against the lock (PK-INH-059); in `processkit.toml` it stays `cli.config-unknown-key` |
| `limits.file-bytes`, `limits.nesting-depth`, `limits.collection-items`, `limits.string-bytes` | operator | also bound every file read from an upstream copy and the lock file |

`declarations.py` turns the configuration into `UpstreamDecl(name,
source, ref, source_kind)` with `source_kind` one of `path`, `file`,
`https`, `ssh`, `scp`, and `WinnerDecl(identity, upstream)`.

### 4.4 Git fetch adapter

`adapters/git_fetch.py` is the only code that starts a process for
upstream content. Rules for every child process:

- The program is the absolute path of `git` found once on `PATH`. The
  call is an argument vector; no shell; no string is built from input
  except as one whole argument.
- Working directory: a private, empty directory under
  `.processkit/upstreams/v1/tmp/<random>/`, never the serving
  repository and never an upstream directory.
- Standard input is closed, except for `cat-file --batch`, where
  processkit writes validated object IDs. Standard output is read with
  a byte bound; standard error is read with a bound of 64 KiB and is
  never copied into a diagnostic or a result. At log level `debug` its
  first 2 KiB pass the `Redactor` into one log record.
- Every process has a time limit (N-22) and belongs to its own process
  group; on a time-out, on `Interrupt`, and on every error path the
  group is killed and the temporary directory is removed.
- Environment: the caller's environment minus the deny list, plus the
  fixed variables. processkit adds nothing else (N-23).

| Removed | Set |
|---|---|
| `GIT_DIR`, `GIT_WORK_TREE`, `GIT_INDEX_FILE`, `GIT_OBJECT_DIRECTORY`, `GIT_ALTERNATE_OBJECT_DIRECTORIES`, `GIT_COMMON_DIR`, `GIT_NAMESPACE`, `GIT_PREFIX`, `GIT_SHALLOW_FILE`, `GIT_GRAFT_FILE`, `GIT_REPLACE_REF_BASE`, `GIT_TEMPLATE_DIR`, `GIT_EXEC_PATH`, `GIT_TRACE*`, `GIT_CURL_VERBOSE`, `GIT_EDITOR`, `GIT_PAGER`, `GIT_EXTERNAL_DIFF`, every `PROCESSKIT_*` | `GIT_TERMINAL_PROMPT=0`, `GIT_OPTIONAL_LOCKS=0`, `GIT_ALLOW_PROTOCOL=file:https:ssh`, `LC_ALL=C` |

- Fixed configuration, given as `-c` arguments before the subcommand:
  `core.hooksPath=<empty directory in the temporary directory>`,
  `core.fsmonitor=false`, `protocol.version=2`,
  `fetch.fsckObjects=true`, `submodule.recurse=false`,
  `fetch.recurseSubmodules=false`, `gc.auto=0`,
  `maintenance.auto=false`, `http.followRedirects=false`,
  `http.lowSpeedLimit=1000`, `http.lowSpeedTime=60`. None is a
  credential. The user's own Git configuration stays in force, so
  credential helpers, SSH settings, and certificate settings work.

Commands (the only ones the adapter can build):

| Purpose | Arguments after the fixed prefix |
|---|---|
| version probe | `version` |
| list references | `ls-remote -- <source> <name>...` with at most the names `refs/tags/<ref>`, `refs/heads/<ref>`, or the full name; the output is filtered for exact names and peeled `^{}` lines by `core/inheritance/refs.py` |
| temporary repository | `init --quiet --bare --template= [--object-format=sha256] <tmp>/repo.git` |
| fetch one commit | `--git-dir=<tmp>/repo.git fetch --quiet --no-tags --no-recurse-submodules --no-write-fetch-head --no-auto-maintenance --depth=1 -- <source> <commit>` |
| fallback when the source refuses a commit ID | the same without `--depth=1` and with `+refs/heads/*:refs/pk/heads/*` `+refs/tags/*:refs/pk/tags/*` |
| confirm a commit | `--git-dir=... rev-parse --verify --quiet --end-of-options <commit>^{commit}` |
| list the tree | `--git-dir=... ls-tree -r -z --full-tree --end-of-options <commit>` |
| read blobs | `--git-dir=... cat-file --batch` |

Failure classes are decided by exit status and by which step failed,
never by parsing messages: a failed version probe or reference listing
is `unreachable`; a listing without the wanted name is `missing`; a
failed commit fetch followed by a successful fallback fetch in which
the commit does not exist is `missing`; a failed fallback fetch is
`unreachable`; a time-out is `unreachable` with reason `timeout`.

Tree entries: modes `100644` and `100664` are `file`, `100755` is
`executable`, `120000` is `symlink`, `160000` (submodule) is skipped,
any other mode fails the export. The adapter yields entries in the
order Git gives and streams blob bytes in chunks; hashing and the
digest are core code (`digest.py`), so the adapter cannot influence
the digest except through the bytes.

What the adapter never does: clone or check out a working tree, write
a remote, run in or change the serving repository, pass a URL with
user information (rejected in configuration), read or set a
credential, follow a redirect, fetch a submodule, or run a hook,
filter, or alias of an upstream.

### 4.5 Cache layout

Internal, not a contract (`repository-storage@v1`). Everything lives
under `.processkit/upstreams/v1/`; another layout version is ignored.

```text
.processkit/upstreams/v1/
  blobs/<2 hex>/<62 hex>          # file content named by its SHA-256
  sources/<sha256 of the source string>/
    source.json                   # {"source": "<as declared>"}
    refs.json                     # {"<ref>": "<commit>"}, the stored
                                  #   resolutions of N-06
    commits/<commit>.json         # manifest of one commit
  tmp/<random>/                   # private Git repository and staged
                                  #   files of one fetch run
```

A manifest holds `commit`, `objectFormat`, `digest` (computed when
stored), and `entries` sorted by path bytes, each with `path` (or
`pathHex` when the path is not UTF-8), `type`, `sha256`, `size`, and
`stored` (false above 16 777 216 bytes, N-28).

Rules:

- A commit exists in the cache exactly when its manifest file exists.
  Blobs are written first, each by exclusive creation of a temporary
  file and `os.replace`; the manifest is written last, the same way.
  A reader therefore sees a complete commit or none.
- A staged commit is promoted only after its digest is computed and
  compared (PK-INH-037). On a mismatch, an error, or an interrupt the
  staged files are removed; nothing of that commit stays.
- Files are created with the process defaults inside the repository;
  the cache holds no secret. No upstream path is used as a filesystem
  path: blobs are named by digest, sources by the digest of the source
  string, commits by their validated hexadecimal ID.
- `TreeReader` answers from the manifest. A symbolic link is an entry
  whose stored content is its target; `real_path` resolves it lexically
  inside the tree, and a target outside the tree, an absolute target,
  or a chain longer than 40 links is an escape, which the P2 loader
  reports as `storage.symlink-escape` (I-07). `read_bytes(path, limit)`
  stops at `limit + 1` bytes (I-08).
- Deleting `.processkit/` loses nothing: `fetch` rebuilds every commit
  from `processkit.toml` and the lock (PK-STORE-003). There is no
  garbage collection in v1; unused blobs stay until the directory is
  deleted.
- Two `fetch` runs at once are safe for readers; for `refs.json` the
  last writer wins.

### 4.6 Lock model and canonical serialization

`lockfile.py` (pure):

- `LockEntry(name, source, ref, commit, digest)`; `Lock(entries)` with
  entries sorted by `name` in Unicode code point order, names unique.
- `parse(bytes) -> Lock or findings`: bounded JSON reader of P2 with
  `limits.*` (I-08); then `schemas/lock.schema.json`; then uniqueness,
  order is not required on input. Findings: the parser diagnostic if
  any (N-32), then `inheritance.lock-invalid` with
  `evidence.reason` `schema` or `unsupported-version` and `constraint`
  as P2 computes it.
- `serialize(lock) -> bytes`: the object `{"apiVersion":
  "lock.processkit.projectious.work/v1", "kind": "Lock", "upstreams":
  [...]}` through the canonical writer of P2 (sorted keys, two-space
  indent, `ensure_ascii` false, one LF at the end, PK-STORE-049).
  `serialize(parse(b)) == b` for every file processkit wrote; a no-op
  `lock` run compares bytes, so a hand-formatted but equal lock is
  rewritten once and shown in the plan.
- `direct(lock)`: entries whose name has no `/`. `below(lock, name)`:
  the entries under `name/`, with that prefix removed.
- `matches(lock, declarations)`: exactly one direct entry with the same
  `name`, `source`, and `ref` for every declaration and no other
  direct entry (PK-INH-045, `on_read.matching_rule`). The same function
  judges an upstream's own lock (PK-INH-041, N-11).
- Bounds: at most 1024 entries and 16 name segments (N-22).

Lock states for reads (N-01): `none`, `valid`, `outdated`, `invalid`.

### 4.7 Content digest and ref resolution

`digest.py` (pure): for every entry, in ascending order of path bytes,
the bytes `<path> 0x00 <type> 0x00 <sha256 hex of the blob> 0x0A`;
the digest is `sha256:` plus the lowercase hex SHA-256 of that
manifest. The blob of a symbolic link is its target. Submodule entries
are not entries. A streaming helper hashes blob chunks while they are
written to the staged file, so every byte is read once.

`refs.py` (pure): `classify(ref)` gives `commit` for 40 or 64
lowercase hex digits, `full` for a value that starts with `refs/`,
else `short`. `wanted(ref)` gives the names to list. `resolve(ref,
advertised)` applies the order of PK-INH-035: the full name; else
`refs/tags/<ref>`; else `refs/heads/<ref>`; a peeled value wins over
the tag object. `valid_name(ref)` implements the reference-name rules
(N-04).

### 4.8 Resolver

`resolve.py` is a pure function over values:

```text
resolve(repo: RepoInput, lock_below: entries, trees: source, commit ->
        RepoInput) -> EffectiveSet

RepoInput     project configuration, local items with their structural
              validation status and file digests, Git facts (commit,
              uncommitted flags) of that repository
EffectiveSet  items by identity (kind, namespace, name), each with the
              served value, provenance, files, declaring entry name,
              status parts; diagnostics; known profiles; Containers
```

Steps, each over inputs sorted by code point:

1. For every declared upstream `u` with its lock entry: build the
   `RepoInput` of `u` from `trees(entry.source, entry.commit)` and
   resolve it with `below(lock, u)` (PK-INH-046). An upstream uses its
   own `processkit.toml` (winners, restricted marks, profiles) and the
   entries below its name; its own lock file is only compared (N-11).
2. Re-frame the result into the frame of `repo`: every entry name in a
   provenance gets the prefix `u/`, a null entry name becomes `u`, a
   null `source` becomes `entry.source`, a null `commit` becomes
   `entry.commit`. Apply the restricted marks of `u` to its own items
   (N-18).
3. Drop the items that an `inheritance.` error of `u` concerns and
   report `inheritance.upstream-invalid` for `u` (PK-INH-048, N-17).
4. Group the candidates of all upstreams by identity. Merge identical
   candidates (E-03). Where more than one candidate remains, apply the
   `[[winner]]` of that identity, or report
   `inheritance.winner-missing` with `evidence.upstreams` and serve
   none (PK-INH-014, -047).
5. Check the winners: undeclared upstream, upstream that does not
   provide the item, or two winners for one item are
   `inheritance.winner-invalid`; a winner for an item that fewer than
   two declared upstreams provide is `inheritance.winner-unused`
   (warning).
6. The result so far is the inherited view, which `changes.py` also
   uses (PK-INH-057).
7. For every local item: no inherited item of that identity and no
   `spec.overrides` gives a plain local item. An inherited item of
   that identity and no `spec.overrides`, or a kind without
   `spec.overrides`, is `inheritance.conflict` (PK-INH-011, -050).
   Otherwise the override engine decides (section 4.9).
8. Collect known profiles (the repository's and those of every
   upstream resolution) and Containers (PK-MODEL-066, PK-MCP-090).

The function has no access to declaration order, lock entry order, the
cache layout, or the clock (I-27). Depth is bounded by the entry-name
bound of section 4.6. `service.py` memoizes the resolution of an
upstream by the digests of its entry and of the entries below it, so
an unchanged upstream is not resolved again when the working copy
changes.

### 4.9 Override engine

`overrides.py` is a pure function `apply(local O, inherited I by
declared upstream, kind rules) -> served value or rejection,
diagnostics, OverrideRecord`. U is the inherited item after winners.

| Order | Check | Code | Then |
|---|---|---|---|
| 1 | `spec.overrides.name` (name or `namespace/name`) equals O's own | `inheritance.override-name-mismatch` | rejected |
| 2 | `spec.overrides.upstream` is a declared upstream that provides U | `inheritance.override-target-not-found` | rejected |
| 3 | `U.spec.final` is not true | `inheritance.override-final-item` | rejected |
| 4 | effect allowed for the kind (`amend` only for Standard) | schema violation of `content-kinds@v1` (P2) | rejected |
| 5 | `amend`: every `ruleLevels[].rule` is a rule of U; no `addRules[].id` is a rule of U | `content-kinds.override-unknown-rule`, `.override-duplicate-rule` | rejected |
| 6 | final rules, one diagnostic per rule in id order, `evidence.rule` | `inheritance.override-final-rule` | rejected |
| 7 | `spec.overrides.version` equals `U.spec.version` | `inheritance.override-stale`, `evidence.overrideVersion`, `.upstreamVersion` | applied, `stale` true |

Final rules (PK-INH-052): with `replace`, every rule of U with `final`
true must exist in O with the same `id` and be equal to U's rule as a
JSON value after an absent `final` is read as `false` on both sides;
with `amend`, `ruleLevels` must not name such a rule. U is the
effective upstream item, so a rule that a middle level added with
`final` true is final below it.

Effects (PK-INH-051): `replace` serves O complete. `amend` serves a
copy of U (metadata and `spec`) with the level of each named rule set
and the added rules appended in order; every other member is U's,
including `spec.version`. A rejected override and a conflict are
served as N-13 states. Kinds: Standard (`replace`, `amend`);
ProcessSpecification, Skill, MCPServer (`replace`); every other kind
has no override, so an equal identity is a conflict.

### 4.10 Provenance

`provenance.py` is the only module that creates provenance values:

- `Location(upstream, source, commit, path)`; `OverrideRecord(
  declaredAt, upstream, name, version, reason, effect, stale)`;
  `Provenance(origin, overrides, restricted, restrictedBy)`. The
  output object validates against `schemas/provenance.schema.json`.
- A local item: `origin` with `upstream` and `source` null, `commit`
  the head commit or null, `path` of the envelope file; no overrides;
  `restricted` false.
- An override appends one record to the overridden item's list, so the
  list is in the order applied, nearest to the origin first; `origin`
  stays the overridden item's origin.
- `reframe(provenance, entry)` is the only operation on existing
  values (section 4.8 step 2).
- `same(a, b)` implements E-03; `summary_key(p)` implements the
  comparison of PK-INH-057 (N-31).
- Reference targets: `status.references[].origin` is the target's
  `origin` when the target's `origin.upstream` is not null (N-15).
- `status.source`, `status.digest`, and `status.uncommitted` follow
  N-16.

Every item of every effective set has a provenance; `serving/status.py`
fails as an internal error if one is missing (I-34). The PROV mapping
of PK-INH-056 is documentation in `docs/reference/inheritance.md`; no
code emits PROV.

### 4.11 Validation rules and where they live

| Code | Condition | Module |
|---|---|---|
| `cli.config-invalid-value` | declaration violates the schema, duplicate upstream name, option-like source | `declarations.py` with `config/project.py` |
| `cli.config-forbidden-key` | credential in a source | `config/project.py` (P2), re-verified |
| `inheritance.lock-invalid` | lock fails the schema or `apiVersion` | `lockfile.py`, reported by `service.py` |
| `inheritance.lock-outdated` | lock does not match the declarations; error in `validate`, warning elsewhere | `lockfile.py`, severity in `service.py` by a flag of the request |
| `cli.upstream-not-fetched` | a needed commit is not in the cache or its recorded digest differs | `service.py` (reads), `locking.py` (lock) |
| `inheritance.upstream-lock-invalid` | an upstream's own lock is absent, of another version, invalid, or outdated | `locking.py`, `fetchplan.py`, `service.py` |
| `inheritance.upstream-invalid` | an upstream's resolution has an `inheritance.` error, or its configuration cannot be used | `resolve.py` |
| `inheritance.conflict`, `.winner-missing`, `.winner-invalid`, `.winner-unused` | sections 4.8 | `resolve.py` |
| `inheritance.override-*`, `content-kinds.override-*` | section 4.9 | `overrides.py` |
| `inheritance.restricted-unknown-item` | a name in `[downstream] restricted` is no local item | `provenance.py` |
| `inheritance.import-unknown-upstream` | a listed entry name is not in the lock | `access_import.py` |
| `ontology.extension-namespace-taken` | a local OntologyExtension declares a namespace of an inherited one | `validation/extensions.py` |
| `inheritance.unknown-upstream` | UPSTREAM is not declared | `operations/lock.py` |
| `inheritance.upstream-unreachable`, `.upstream-missing`, `.digest-mismatch` | section 4.12 | `operations/fetch.py`; `.digest-mismatch` also `locking.py` |
| `inheritance.previous-lock-unavailable` | a commit of the current lock is not in the cache | `changes.py` |

All codes enter `ontology/source/diagnostics.json` with category,
scope, default severity, `nextAction`, and evidence keys (N-19); a
test compares the catalog with `interfaces.yaml` `errors` (PK-INH-054).

### 4.12 `fetch` operation

`operations/fetch.py`, with the pure planning in `fetchplan.py`:

1. Load the configuration and the lock. An invalid lock is reported
   and the declared upstreams are still fetched.
2. Unless `--dry-run=client`: for every declared upstream, in name
   order, list references and resolve the ref (section 4.7). A commit
   ID ref needs no listing.
3. Needed commits, each with the entry names that need it (`for`) and
   the digests that locks name for it: the resolved commits; every
   commit of the current lock; and, for every commit stored for a
   declared upstream, every entry of the `processkit.lock` of that
   commit (PK-INH-036). An upstream whose own lock fails N-11 gets
   `inheritance.upstream-lock-invalid` with the reason.
4. For each needed `source` and `commit`, in that order: when it is in
   the cache, verify it (N-07) and report `present`; else export it
   through `UpstreamFetcher`, hash, compare with every named digest
   (PK-INH-037, N-08), promote it, and report `fetched`; on any
   failure report `failed` with one diagnostic and continue
   (PK-INH-039). Store a resolution after its commit is in the cache.
5. Return `data` in the shape of `schemas/fetch-result.schema.json`:
   `refs` by upstream name, `commits` by source then commit, `for`
   sorted. The envelope carries a plan with empty `changes`; there is
   no confirmation and no repository write.

`Interrupt` is checked before every upstream and every commit and is
passed to the adapter; verified commits stay. Exit code and outcome
follow P2 I-04 (an unreachable source is category `environment`).
Dry runs follow N-05. In text mode, each source is printed to standard
error before a process is started for it, so a reader sees where the
command connects.

### 4.13 `lock` operation and change summary

`operations/lock.py`, with pure parts `locking.py` and `changes.py`:

1. Every UPSTREAM operand must be a declared name, else
   `inheritance.unknown-upstream` per operand (usage); stop.
2. Read the current lock (absent is an empty lock; invalid stops,
   N-10).
3. `locking.new_lock(declarations, current, update set, cache)`:
   keep the entry, and the entries below it, of every declaration
   whose `source` and `ref` are unchanged and that is not in the
   update set (PK-INH-042). Resolve every other declaration to the
   stored resolution of its `source` and `ref`
   (`cli.upstream-not-fetched` when there is none or its commit is not
   in the cache), take the digest recorded for that commit, read the
   `processkit.toml` and `processkit.lock` of that commit from the
   cache, check that lock (N-11), and copy its entries under the
   declared name without resolving again (PK-INH-041). Every copied
   entry must be in the cache with an equal digest, else
   `cli.upstream-not-fetched` or `inheritance.digest-mismatch`. Drop
   entries of upstreams that are no longer declared. `--update`
   without UPSTREAM puts every declaration into the update set
   (PK-INH-043).
4. Resolve the repository with the current lock and with the new lock
   (the same `resolve` as reads). A commit of the current lock that is
   not in the cache makes its entry's items absent on the current side
   and gives `inheritance.previous-lock-unavailable` (PK-INH-058).
5. `changes.summary`: `upstreams` (entries added, moved to another
   commit, or removed), `added`, `changed`, `removed`,
   `newlyConflicting`, each sorted and unique, by PK-INH-057, E-01,
   and N-31. With N-09, a run that changes no entry skips steps 3
   and 4 and has an empty summary.
6. Serialize the new lock. Bytes equal to the file give an empty plan
   and no write (PK-INH-044). Otherwise the plan has one change for
   `processkit.lock` (`create`, or `replace` with confirmation), the
   inputs of N-25, and runs through the P2 pipeline: print plan and
   summary, committed-target check (PK-STORE-056), dry-run stops,
   confirmation, staleness check, atomic write. The planned content is
   validated against the lock schema in every mode.
7. `data` is the summary in every mode, also on a dry run and on a
   refusal after the plan exists (PK-INH-057). Text mode prints one
   line per list entry, `<added|changed|removed|newly-conflicting>
   <typed name>`, in that group order, with the plan.

`lock` receives no `UpstreamFetcher` and no network-capable object
(PK-CLI-044, PK-SEC-018).

### 4.14 Read path, snapshot, health, generation

- `service.py` implements `Upstreams.resolve`: read `processkit.lock`
  through `FileSystem`, decide the lock state, check every entry
  against the cache (recorded digest equal to the entry's digest),
  and either return the blocking diagnostics of N-01 or call
  `resolve` and return the effective set with its diagnostics.
- `repository/itemset.py` hands the effective set to validation and
  serving. Set rules of P2 (references, Containers, extensions, kind
  rules) run over the effective set; structural findings of inherited
  items come from their own repository (N-15). The kind table and the
  registry include the kinds and concepts of inherited
  OntologyExtensions (PK-MODEL-041, -057); a local extension that
  declares an inherited namespace fails (PK-MODEL-074).
- `serving/snapshot.py` (P3): the probe paths gain the cache paths of
  every lock entry (`Upstreams.probe_paths()`); the internal source
  digest gains the lock bytes and every entry's name, commit, and
  recorded digest; known profiles come from the resolution. The
  published generation keeps its formula; inherited items enter
  `items` with the files of N-16. A rebuilt cache with equal content
  therefore gives an equal generation (mcp/J9).
- `serving/health.py` (P3): `lock` passes for the states `none` and
  `valid`; it fails with `inheritance.lock-outdated` or
  `inheritance.lock-invalid` (N-02). `upstreams-fetched` fails with
  `cli.upstream-not-fetched` when an entry is not usable from the
  cache and is `unavailable` after a failed `lock` check.
- `operations/validate.py`: asks for `inheritance.lock-outdated` as an
  error (N-20), covers the effective set (N-14), and places a draft
  into the item set before resolution (N-21).

## 5. Cross-cutting invariants

P2 invariants I-01 to I-13 and P3 invariants I-14 to I-24 stay in
force. This cycle adds:

**I-25 Offline reads.** Only `operations/fetch.py` receives an
`UpstreamFetcher`. Read operations, `validate`, `lock`, the serving
session, and the MCP adapter cannot reach one; the architecture test
and a runtime test (sockets blocked, a `git` stand-in on `PATH` that
records and refuses every network subcommand) prove it.

**I-26 Locked content only.** Inherited content is read only through
`UpstreamCache.tree(source, commit)` for a `source`, `commit`, and
`digest` of the lock in use, and only when the digest recorded for the
stored commit equals the entry's digest. No read uses a ref, a
resolution, or "the newest" commit. No other revision replaces a
missing one.

**I-27 Deterministic resolution.** The effective set is a function of
the local items, the project configuration, the lock entries, and the
trees of the locked commits. The order of `[[upstream]]` tables, of
lock entries, of files in a directory, of hash containers, and the
cache layout do not reach a result. Every loop runs over values sorted
by Unicode code point; every list in a result has a stated order.

**I-28 Fetched content is contained.** An upstream tree is stored as
data: a manifest and files named by digest. No path, link target, or
file name of an upstream is used as a filesystem path. Nothing is
checked out. Reads go through `TreeReader`, which applies lexical
containment and the size limit before parsing. Parser limits of
`security@v1` apply to every upstream file, to an upstream's
`processkit.toml`, and to every lock file.

**I-29 Nothing of an upstream runs.** No hook, filter, alias,
submodule, script, or template of an upstream is run, evaluated, or
followed. Git runs only in a private bare repository that is created
without a template and removed after the run. An upstream's
`processkit.toml` supplies only its content directory, document
sources, profiles, declarations, winners, and restricted marks;
operator keys, limits, and unknown keys in it change nothing
downstream (PK-SEC-001, -003, -017).

**I-30 No credentials.** processkit reads, stores, logs, and passes no
credential. A source with a credential is rejected before any process
starts and is shown as `[REDACTED]`. The argument vectors, the
variables processkit sets, and the configuration it adds are the fixed
lists of section 4.4. Output of Git never enters a diagnostic or a
result; the debug log record passes the `Redactor` and is cut.

**I-31 Git boundary.** `fetch`, `lock`, and every read leave the refs,
`HEAD`, index, configuration, remotes, and `FETCH_HEAD` of the serving
repository byte-identical. No Git process for upstream content has the
serving repository as working directory or repository.

**I-32 One cache writer.** Only `operations/fetch.py` calls the write
side of `UpstreamCache`; it writes only under
`<root>/.processkit/upstreams/`. A commit becomes visible only after
its digest is verified; a failed commit leaves nothing; a reader never
sees a partial commit.

**I-33 One lock writer.** Only `operations/lock.py` writes
`processkit.lock`, through the P2 pipeline (I-11), in the canonical
serialization. An unchanged lock is never written. Serving, `validate`,
`fetch`, and every read command never write it.

**I-34 Provenance is complete.** Every item of every effective set has
a provenance created by `provenance.py`. A served item without one is
an internal error. Re-framing only prefixes entry names and fills
`source` and `commit`.

**I-35 Upstream findings name the upstream.** Every diagnostic with
scope `upstream`, and every item finding inside an upstream copy,
carries `evidence.upstream` (the lock entry name or the declared
name); `file` is relative to that upstream's root.

**I-36 Bounded child processes.** Every Git process has a time limit,
bounded output, a private working directory, and is killed with its
group on a time-out, an interrupt, or an error. The number of
processes per fetched commit is constant.

## 6. Work packages

MECE rule as in the P2 and P3 plans: every in-scope row of
`traceability.md` and every file has one owning work package. A work
package is done when its tests, written first, pass and the gate
passes.

The gate:

```sh
uv run ruff format --check src tools tests/unit tests/component \
  tests/conformance
uv run ruff check src tools tests/unit tests/component tests/conformance
uv run pytest tests/unit tests/component tests/conformance -q
uv run python tools/generate.py --check
uv lock --check
```

The implementation track never reads, lists, or runs `tests/acceptance`.
Component tests that need Git create temporary repositories with a
clean environment (no user configuration, no credential helper, no SSH
agent), as PK-TEST-008 requires.

### Wave 0 — landing check and shared contracts

#### WP4-01 Landing check, ports, catalog, architecture guard

- Requirements: PK-INH-054. Also PK-ARCH-010, -011, -013.
- Files: `core/ports.py`, `core/inheritance/__init__.py`,
  `tests/fakes/inheritance.py`, `tests/unit/test_architecture.py`,
  `ontology/source/diagnostics.json`, regenerated `_data` (catalog and
  the schemas `lock`, `fetch-result`, `lock-result` if P2 did not
  package them), `docs/adr/0003-upstream-cache-stores-exported-trees.md`.
- Work: run the check of section 3 and record it. Add the two ports
  and their value types. Write the fakes: an in-memory `UpstreamCache`,
  a scripted `UpstreamFetcher`, and a builder for repository chains
  (the common fixture of `journeys.md`: `company`, `platform`,
  `payments-api`; `team-a`, `team-b`; `security`; `loose`) that yields
  trees, locks, and digests without Git. Enter the 20 `inheritance.*`
  codes with category, scope, severity, `nextAction`, and evidence
  keys (N-19).
- Tests first: the architecture rules of section 4.1, each with a
  failing sample (a read operation that imports `git_fetch`, a third
  module that imports `subprocess`, a cycle through
  `core/inheritance`); the catalog equals `interfaces.yaml` `errors`
  of `inheritance@v1` in code, category, scope, and severity
  (`tests/unit/inheritance/test_catalog.py`); every code has a
  `nextAction`; the fake cache never exposes a staged commit; the
  chain builder gives equal digests for equal content.
- Validation: the gate; `git status --porcelain` empty after
  `tools/generate.py`.

### Wave 1 — pure building blocks (file-disjoint, may run in parallel)

#### WP4-02 Declarations and sources

- Requirements: PK-INH-001, -032, -033.
- Files: `core/inheritance/declarations.py`; `core/config/project.py`
  only where A4-02 fails.
- Tests first (`test_declarations.py`, `tests/unit/config/`): journey
  12 steps 1 to 3 (duplicate name, `http://`, credential in an
  `https://` source with the secret in no diagnostic and no
  `config view` value); each accepted source form; `git://` and a
  relative path rejected; N-03 cases (`https://user@host/`,
  `ssh://user@host/`, `ssh://user:pw@host/`, `git@host:repo.git`);
  N-04 cases (option-like user, host, path; control characters);
  name pattern and 63 characters; zero upstreams; two files that
  differ only in table order give equal declarations; winner and
  restricted names in both typed-name forms; `[inheritance]
  import-access-rules` in `processkit.toml` is
  `cli.config-unknown-key` (journey 8 step 5).

#### WP4-03 Lock model

- Requirements: PK-INH-040.
- Files: `core/inheritance/lockfile.py`.
- Tests first (`test_lockfile.py`): the example of `interfaces.yaml`
  parses and serializes to equal bytes; serialization rules (sorted
  keys, two spaces, one LF, entries by code point with `platform`
  before `platform/company`); an empty lock; every schema violation
  one by one (missing `apiVersion`, another `apiVersion`, short
  commit, uppercase commit, bad digest, unknown member, duplicate
  name) gives `inheritance.lock-invalid`; malformed and oversized
  input (N-32) gives one parser finding first; `matches` for added,
  removed, renamed, re-sourced, and re-reffed declarations and for
  swapped table order; `below`; the entry and depth bounds;
  `version` reports the same `apiVersion` (A4-19).

#### WP4-04 Content digest and ref rules

- Requirements: PK-INH-035, -038.
- Files: `core/inheritance/digest.py`, `refs.py`.
- Tests first (`test_digest.py`, `test_refs.py`): digest vectors
  written by hand from the manifest rule (one file, executable,
  symbolic link, nested paths, a path with a non-ASCII byte, an empty
  tree); order by path bytes, not by code point or locale; a
  submodule entry changes nothing; equal trees with different object
  IDs give one digest; streaming over chunk sizes 1, 4096, and the
  whole blob gives one hash. Refs: a 40-digit and a 64-digit value are
  commits, uppercase hex is a name; `refs/heads/release`; a tag and a
  branch of one name resolve to the tag; an annotated tag resolves to
  its peeled commit; only a branch; nothing found is missing; names
  that fail the reference-name rules are missing without a listing.

### Wave 2 — adapters and item rules (file-disjoint)

At most three of the four run at once (execution budget).

#### WP4-05 Cache store

- Requirements: PK-STORE-003, PK-SEC-021.
- Files: `adapters/upstream_cache_fs.py`.
- Tests first (`tests/component/upstream_cache/`, real temporary
  directory; `test_tree_reader.py` with a fake store): a staged commit
  is invisible until sealed; a discarded one leaves no file; a kill
  between blob and manifest (injected failure) leaves no commit; two
  commits share equal blobs; `record` returns the digest computed at
  storage; `resolution` survives a failed later write; a second
  layout version directory is ignored; nothing is written outside
  `.processkit/upstreams/`; a store with a deleted blob reports the
  commit as absent on verification. `TreeReader`: directory listing in
  code point order; a link inside the tree resolves; a link to
  `../outside`, an absolute link, and a link loop are escapes; a path
  with `..` is refused; `read_bytes` stops at `limit + 1`; an entry
  above 16 MiB is not readable (N-28); a non-UTF-8 path is not
  listed; the P2 loader loads the common fixture from a `TreeReader`
  (A4-03) and reports `storage.symlink-escape` for the security
  journey 2 link.

#### WP4-06 Git fetch adapter

- Requirements: PK-INH-034, PK-SEC-003, -015, -028.
- Files: `adapters/git_fetch.py`.
- Tests first (`tests/component/git_fetch/`, real Git, local
  repositories as sources, a `git` wrapper on `PATH` that records
  argument vectors and environments): resolve and export a branch, a
  lightweight tag, an annotated tag, a full reference name, a commit
  ID; the tag-before-branch case with real Git; a SHA-256 source; the
  exported entries give the digest that a test computes from
  `git ls-tree -r` and `git cat-file` (PK-INH-038 check); a missing
  ref, a missing commit, a missing path, and a path that is no
  repository give `missing` or `unreachable` as section 4.4 states; a
  source that refuses a commit ID is served by the fallback; a hook
  directory, a `filter` and `core.fsmonitor` setting, and a
  `.gitmodules` file in the source leave no marker file and fetch no
  submodule; an upstream file named like an option or with a newline
  in its name is exported as data; every recorded argument vector
  equals one row of the command table, has no shell, and has `--`
  before source and commit; no recorded vector or added variable
  holds a credential (journey 12 step 4); the removed variables are
  absent and a `GIT_DIR` of the caller has no effect; with a
  recording credential helper configured for the test user, processkit
  adds nothing to its calls (the helper path is the user's
  configuration); a slow source (a stand-in that sleeps) ends at the
  time limit with the group killed and the temporary directory gone;
  an interrupt does the same; standard error of Git with a marker
  string appears in no diagnostic; the serving repository's `.git` is
  byte-identical afterwards; Git older than 2.30 (stand-in) gives
  reason `git-version`.

#### WP4-07 Override engine

- Requirements: PK-INH-012, -013, -016, -050, -051, -052, -053;
  PK-STD-006, -007; PK-CONT-023.
- Files: `core/inheritance/overrides.py`.
- Tests first (`test_overrides.py`, values only): every row of the
  table of section 4.9 alone and in pairs, with the stated order;
  journey 2 steps 3 to 5; journey 3 steps 1 to 5 (changed final rule,
  removed `final` member, unchanged final rule with another rule
  changed, `amend` naming a final rule, final item); journey 10 steps
  1 to 5 (`addRules` order, `ruleLevels`, unknown rule, duplicate
  rule, `replace` with other texts); journey 5 step 5 (stale, still
  applied, evidence versions); `content-kinds@v1` journey 11 steps 1
  to 4; a rule made final by a middle level; `replace` for
  ProcessSpecification, Skill, MCPServer and no override for the other
  kinds; the amended value has U's metadata and `spec.version`; the
  input values are not mutated.

#### WP4-08 Provenance and restricted marks

- Requirements: PK-INH-015, -055, -061, -062; PK-MODEL-022;
  PK-CONT-003; PK-SEC-002.
- Files: `core/inheritance/provenance.py`, `core/serving/status.py`.
- Tests first (`test_provenance.py`): every output validates against
  `provenance.schema.json`, including null `commit` before the first
  commit; the values of journey 1 step 8 (`platform`,
  `platform/company`, one override with `declaredAt.upstream` null,
  `stale` false); two overrides on the way in applied order;
  re-framing over two and three levels; `same` for a diamond at one
  commit and at two commits (E-03); `summary_key` (N-31); restricted
  marks: journey 8 steps 6 and 7 (`restricted` true, `restrictedBy`
  `company`; unknown name warning), false in the marking repository,
  kept through an override, nearest mark wins (N-18); reference
  origin present only for an inherited target (ontology journey J6
  step 1); status parts of N-16 for inherited, replaced, and amended
  items.

### Wave 3 — resolver and fetch (independent of each other)

#### WP4-09 Resolver

- Requirements: PK-PROD-009; PK-INH-010, -011, -014, -046, -047, -048,
  -049. Needs WP4-02, -03, -07, -08.
- Files: `core/inheritance/resolve.py`.
- Tests first (`test_resolve.py`; `test_resolution_matrix.py` is the
  PK-TEST-003 matrix): journey 1 step 6 (four inherited Standards over
  two levels); journey 2 step 1 (conflict); journey 4 steps 1 to 5
  (winner missing with both names, winner, swapped tables, undeclared
  winner upstream, unused winner); journey 11 steps 1 to 3 and 5
  (diamond merged, diamond at two commits, winner for one of two
  items, upstream invalid with evidence `inheritance.conflict`); two
  winners for one item; winner for an item its upstream does not
  provide; a local Container named like an inherited one; an upstream
  with an unusable `processkit.toml` (N-17); nested upstream-invalid;
  three levels with an override at each level; a property test that
  shuffles declaration order, lock entry order, and file order and
  compares the canonical bytes of the effective set; the depth bound.

#### WP4-10 Fetch operation

- Requirements: PK-INH-004, -036, -037, -039; PK-CLI-052. Needs
  WP4-02, -03, -04 and the fakes of WP4-01.
- Files: `core/operations/fetch.py`, `core/inheritance/fetchplan.py`.
- Tests first (`tests/unit/operations/test_fetch.py`, fake fetcher and
  cache): journey 1 step 3 (first fetch without a lock: `refs`,
  `commits` with `for` `platform` and `platform/company`, `fetched`);
  journey 1 step 5 (deleted cache, locked commits `fetched`); a second
  run reports `present`; journey 6 steps 1 to 3 (missing ref with the
  locked commits `present`; unreachable source; digest mismatch with
  expected and actual, commit not kept); journey 11 step 4 (upstream
  lock absent); one failing upstream does not stop the others and
  gives exactly one diagnostic; a commit named with two digests
  (N-08); a present commit with a damaged blob is fetched again
  (N-07); a resolution is stored only with its commit (N-06); `data`
  validates against the schema and is sorted; the three dry-run modes
  (N-05) with a fetcher that fails when called in `client` mode and a
  cache that fails on any write in both dry modes; `cli@v1` journey 4
  step 3; an interrupt after the first commit keeps it; no repository
  file is written (the fake `FileSystem` records no write); bounds of
  N-22.

### Wave 4 — integration into reads and the lock command

WP4-11 first; then WP4-12 and WP4-13, which are file-disjoint.

#### WP4-11 Inheritance service and read path

- Requirements: PK-INH-045, -059; PK-MODEL-041, -057, -066, -074;
  PK-CONT-021; PK-CLI-005, -042, -043. Needs WP4-05, -09.
- Files: `core/inheritance/service.py`, `access_import.py`,
  `core/repository/itemset.py`, `core/validation/containers.py`,
  `extensions.py`, `refs.py`, `core/operations/validate.py`,
  `adapters/upstreams_none.py` (removed), `cli/main.py` and
  `mcp/serve.py` wiring of the read-only cache.
- Tests first (`test_service.py`, `tests/unit/validation/
  test_inherited.py`): every row of the N-01 table for `get TYPE`,
  `get TYPE NAME`, `describe`, `validate`, and `get context`; journey
  9 steps 2 and 4; journey 1 step 5 and `cli@v1` journey 4 steps 1
  and 4 (`nextAction` `run-fetch`, the upstream named); journey 7
  step 1 with a cache whose fetcher does not exist; a lock entry whose
  recorded digest differs is not fetched; ontology journeys J4 step
  12, J6 step 1, J8 steps 6 and 7; profiles of an upstream are known
  and an unknown one still fails; `validate` covers the effective set
  with `evidence.upstream` on upstream findings (N-14); a draft with
  an override (N-21); the read-only cache wrapper raises on a write;
  equal inputs give equal results twice; the memo is not consulted
  across different digests; `access_import`: a listed name that is not
  a lock entry gives the warning, and nothing else changes (N-27).

#### WP4-12 Serving integration

- Requirements: PK-PROD-006; PK-MCP-030, -032, -042, -089, -090, -092;
  PK-STORE-041, -062. Needs WP4-11.
- Files: `core/serving/snapshot.py`, `health.py`, `profiles.py`,
  `adapters/probe_local.py` only where A4-20 fails.
- Tests first (`test_snapshot_upstreams.py`,
  `test_health_upstreams.py`): each of these gives a new generation
  and a new cache key: lock moved to another commit with other
  content, an override added, a winner changed; a rebuilt cache with
  equal content gives the equal generation and keeps no stale entry
  (mcp journey 9); a lock moved to a commit with equal item bytes
  changes `lockDigest` and therefore the generation; a request that
  started before a lock change keeps its snapshot; the probe token
  changes when a manifest is replaced and when the cache is deleted;
  health variants: all fetched (`healthy`), one entry not fetched
  (`blocked`, `upstreams-fetched` `failed` with
  `cli.upstream-not-fetched`, `content` `unavailable`), lock outdated
  and lock invalid (N-02); the report has no upstream name;
  `revision.uncommitted` with an uncommitted lock; inherited items are
  never `uncommitted`; a pin on an upstream profile is accepted when
  fetched and refused when blocked (N-26); mcp journey 2 step 2b on
  fakes.

#### WP4-13 Lock operation

- Requirements: PK-INH-002, -020, -041, -042, -043, -044, -057, -058;
  PK-CLI-004, -044; PK-SEC-018. Needs WP4-05, -09, -11.
- Files: `core/operations/lock.py`, `core/inheritance/locking.py`,
  `changes.py`.
- Tests first (`tests/unit/operations/test_lock.py`,
  `test_changes.py`): journey 1 steps 2 and 4 (not fetched; first
  lock with two entries, `added` with four items, plan `create`
  without confirmation); journey 4 step 3 (swapped tables, empty
  plan); journey 5 steps 2 to 4 and 7 (no newer resolution, the four
  lists under E-01, `upstreams` with both commits, dry run leaves the
  file byte-identical, the summary is printed before the prompt,
  unknown upstream with exit code 2); journey 6 (`lock` after a failed
  fetch); journey 9 steps 1, 3, 5, 6 (kept entries, added entry,
  refusal with `storage.target-not-committed`, removed entry with a
  null commit); journey 11 steps 1 and 2 (transitive entries copied,
  diamond, `--update security` moves `security/company` only);
  PK-INH-058 through a cache that lacks the previous commit; N-09,
  N-10, N-11, N-12 cases; `--update` with two names; a kept entry
  keeps its commit although a newer resolution exists; a copied entry
  whose digest differs from the cache is `inheritance.digest-mismatch`
  and nothing is written; the written bytes equal
  `serialize(parse(bytes))`; plan inputs (N-25) and a staleness
  failure when a manifest changes after the plan; the three dry-run
  modes; a `lock` constructed without any fetcher runs every case
  (PK-SEC-018).

### Wave 5 — CLI adapter

#### WP4-14 Commands `lock` and `fetch` in the CLI

- Requirements: none owned; contributes to PK-INH-020, -057 (text
  form), PK-CLI-004, -052. Needs WP4-10, -13.
- Files: `cli/table.py`, `cli/requests.py`, `cli/main.py` (wiring of
  `GitFetcher` for `fetch` only), `cli/render/text.py`,
  `core/operations/unavailable.py`.
- Tests first (`tests/component/cli/test_lock_fetch.py`, in-process
  `main(argv)` with a temporary Git repository and local upstream
  repositories): the envelope of `fetch` and of `lock` validates, with
  `command`, `plan`, `changes`, and `data` as sections 4.12 and 4.13
  state; text lines of the summary in group order on standard error
  before the prompt and on standard output for a dry run;
  `lock example` without `--update` is `cli.unexpected-argument`;
  `fetch --yes` is accepted and never prompts; `-o yaml` equals the
  JSON value; exit codes 0, 1, 2, 3, 4 for the cases of journeys 1,
  5, 6, and 9; `get TYPE -o json` entries and `describe -o json`
  carry upstream provenance; the stub list no longer has `lock` and
  `fetch`.

### Wave 6 — conformance and closure

#### WP4-15 Conformance, resolution suite, security negatives, evidence

- Requirements: PK-PROD-026; PK-INH-003, -021, -056; PK-SEC-001,
  -005. Also PK-TEST-003, -004, -005, -007, -008.
- Files: `tests/conformance/inheritance/**`, `tools/perf/corpus.py`,
  `docs/reference/inheritance.md`, `docs/dependencies.md`, `README.md`
  (inheritance section), `CHANGELOG.md`,
  `dev-notes/PK1-P4-inheritance.md`.
- Tests: the PK-TEST-003 matrix end to end with real Git and the real
  cache: two and three levels, `replace` and `amend`, final item and
  final rule, conflicting upstreams with and without a winner, stale
  override, digest mismatch in `fetch` and in `lock`. No-network
  proof (I-25) for every command except `fetch`, including `lock` and
  `mcp serve --stdio`, with sockets blocked and the refusing `git`
  stand-in. `fetch` connects only to declared and locked sources: the
  recorded argument vectors name no other location. Git boundary
  (I-31) and absence checks over a full session: no commit, branch,
  remote, or ref; only `processkit.lock` and `.processkit/` change;
  serving never changes the lock (byte-identical, same modification
  time). Security negatives inside an upstream copy: traversal path,
  link out of the copy (security journey 2), oversized and malformed
  item, deep nesting, embedded instructions that change neither the
  tool manifest nor `config view`, a skill script that leaves no
  marker, an operator key in an upstream `processkit.toml` that
  changes nothing. Equivalence suite of P3 extended with inherited,
  overridden, and restricted items: CLI `data` equals the MCP result,
  and every served entry of `get_context`, `list`, `get`, `explain`,
  and the resources carries kind and provenance. No PROV output
  exists (PK-INH-056). The corpus generator builds two local
  upstreams, fetches, and locks; the smoke measurement of P3 runs on
  it (not a gate).
- Closure: checkpoint C6; development note with the landing check,
  the defaults applied, and the decisions; hand over to the
  independent conformance review.

## 7. Dependency graph and integration checkpoints

```text
W0  WP4-01
W1  WP4-02   WP4-03   WP4-04                  (each needs W0 only)
W2  WP4-05 (needs 04)   WP4-06 (needs 04)
    WP4-07 (needs 01)   WP4-08 (needs 03)
W3  WP4-09 (needs 02, 03, 07, 08)   WP4-10 (needs 02, 03, 04)
W4  WP4-11 (needs 05, 09) -> WP4-12 (needs 11)   WP4-13 (needs 05, 09, 11)
W5  WP4-14 (needs 06, 10, 13)
W6  WP4-15 (needs everything)
```

| Checkpoint | After | Must hold | Integration owner does |
|---|---|---|---|
| C0 | wave 0 | the gate; section 3 recorded; catalog generated; ADR 0003 drafted | decides differences found by the landing check; confirms the route for E-01 to E-03 and the hand-off table; tells the acceptance track the E-02 reading |
| C1 | wave 1 | the gate; the `interfaces.yaml` lock example round-trips; digest vectors pass | — |
| C2 | wave 2 | the gate; a real local repository is exported and its digest equals the independent computation; journey 3 and 10 values on fakes | reviews the command table and the environment lists of section 4.4 (security) |
| C3 | wave 3 | the gate; journey 1 step 3 and journey 11 values on fakes | — |
| C4 | wave 4 | the gate; journeys 1, 5, and 9 reproduced on fakes through the operations | — |
| C5 | wave 5 | the gate; journey 1 by hand in temporary repositories: `fetch`, `lock`, `get`, `describe`, and a stdio session with inherited items | merges both tracks on the phase branch, runs `tests/acceptance`, classifies failures, returns implementation defects in contract terms |
| C6 | wave 6 | the gate; evidence list of `baseline.md` section 7 | runs the acceptance loop until green; starts the conformance review |

Rollback: one commit per work package on the phase branch
(Conventional Commits, for example `feat(inheritance): add the
resolver`). The changed P2 and P3 files are listed in section 4.1 and
each has one owning work package, so a revert of one commit is safe.
The lock format is the only persistent interface; it is frozen at
`lock.processkit.projectious.work/v1` and is recovered through Git
like every repository file. The cache is disposable: a layout change
uses a new directory `v2` and ignores `v1`, so no migration exists.
The frozen `spec/` tree is never part of a commit. A specification
defect is recorded with its reference and reported to the integration
owner; affected work stops (§7).

## 8. Agents, ownership, models

- Integration owner: the primary session. It does not implement. It
  alone sees both tracks and runs `tests/acceptance` from checkpoint
  C5 on.
- Implementation track: one implementing agent for all waves, because
  the resolver, the lock rules, and the read path share one model.
  Waves 1 and 2 are file-disjoint and may use sub-agents; the
  implementing agent re-runs the gate itself before it accepts a
  result. The execution budget counts both tracks: at most three
  agents at once; while the acceptance track runs, at most two
  implementation sub-agents.
- Acceptance track: owns `tests/acceptance/**`; it does not read the
  phase branch.
- Model class: deep reasoning for WP4-06 (process and credential
  safety), WP4-07 and WP4-09 (resolution semantics), WP4-11 and
  WP4-13 (lock states, change summary), WP4-12 (generations); a
  cost-efficient class for the catalog transcription and the fakes in
  WP4-01, digest vectors in WP4-04, fixtures, reference pages, and
  the corpus generator.
- Reviewer: the designated plan reviewer before approval (§4) and the
  independent conformance reviewer after wave 6 (§8), two rounds each
  at most. The conformance review includes a security reading of
  `adapters/git_fetch.py` and `adapters/upstream_cache_fs.py`.
- Frozen shared interfaces after C0: `core/ports.py`, the value types
  of `provenance.py` and `lockfile.py`, the `Resolution` value, the
  command table and the environment lists of section 4.4, the
  invariants of section 5.
- Security consequences: untrusted input enters through upstream
  trees, upstream locks and configuration, and the output of Git; it
  is handled only by WP4-04, -05, -06 and the bounded readers of P2.
  STRIDE notes: tampering is answered by the digest (I-26); spoofed
  sources by the transport allow list and the refusal of redirects;
  information disclosure by I-30 and by containment (a link cannot
  reach files of the user); elevation by I-29; denial of service by
  I-36 and N-22. Compatibility: the lock is a versioned machine
  interface; an unknown `apiVersion` fails closed. Migration and
  recovery: none beyond the rollback paragraph above.

## 9. Later phases

| Later need | What exists after this cycle | What the phase adds |
|---|---|---|
| Access rules of upstreams (P5) | the declaring entry name on every item; `provenance.restricted` and `restrictedBy`; `access_import.py` with the checked list of imported entry names | Role and Binding evaluation that leaves out upstream rules unless imported, filtering of restricted items, the warning at shared-server start, journey 8 steps 1 to 4 |
| Shared server (P5) | the read path is the same for both transports; the cache wrapper is read-only | nothing for inheritance beyond access |
| Dogfooding (P6) | `fetch` and `lock` usable on real repositories | content |
| `migrate` (P7) | unchanged | — |
| Release (P8) | corpus with two upstreams; Git prerequisite recorded; bounds documented | reference-host measurement, platform matrix (Windows paths and process groups, macOS case folding), supported Git versions tested |

## 10. Risks

| Risk | Consequence | Mitigation |
|---|---|---|
| P2 or P3 code differs from section 3 (loader not reusable over a `TreeReader`, pipeline cannot return `data`) | rework in waves 2 to 4 | landing check first; ports frozen only at C0 |
| A source refuses a shallow fetch of a commit ID | a locked commit cannot be stored | fallback fetch of all branches and tags; a commit reachable from no ref is `missing`, which is recorded as a known limit |
| Git behavior differs between versions (`--template=`, protocol 2, `--no-write-fetch-head`) | failed or unsafe fetch | minimum version 2.30 probed; component tests assert the absence of a hooks directory and of `FETCH_HEAD`; supported versions tested in P8 |
| The deny list of the environment misses a variable | Git reads another repository or writes a trace with secrets | the list is reviewed at C2 and in the conformance review; a test sets every listed variable; standard error never reaches output |
| A credential helper or SSH prompt waits for input | `fetch` hangs | closed standard input, `GIT_TERMINAL_PROMPT=0`, time limit, group kill |
| A committed `processkit.toml` of a cloned project names a local path or a foreign host | `fetch` copies local data into the cache or connects to an unexpected host | `fetch` is explicit and prints every source first; redirects off; transports limited; documented in the reference page |
| Large upstream trees | slow fetch, large cache | bounds of N-22; blobs above 16 MiB not stored; recorded as a v1 limit |
| Resolution cost per request (PK-PERF-002) | slow first request after a change | memo by entry digests; trees are read once per digest; measured on the corpus at C6 |
| E-01 undecided at wave 4 | `data.added` differs between tracks | the rule sits in one function of `changes.py` with one test table |
| Readings N-13 and N-14 (what is served for a rejected override; reach of `validate`) | acceptance assertions differ | recorded as defaults; decided at C0 with the P2 behavior for invalid items |
| Two `fetch` runs at once | lost resolution in `refs.json` | atomic replace; last writer wins; a later `fetch` repairs it |
| Removal of `upstreams_none.py` and changes to `itemset.py`, `snapshot.py`, `health.py` | P2 and P3 tests break | their tests are part of the gate; one owner per changed file; the no-upstream case is a test of `service.py` |
| The security journey 5 step 4 needs an authenticated HTTPS source | the acceptance track needs a local TLS server and a recording helper | not an implementation risk; the adapter forwards the user's Git configuration and certificate variables; flagged to the integration owner |

## 11. Unknowns

- Every row of section 3 until the P2 and P3 code is on the branch.
- Owner decisions on E-01 to E-03 and on the hand-off table of
  `baseline.md` section 2.
- Whether protocol version 2 sources accept a fetch by commit ID in
  every hosting product; the fallback covers the negative case.
- Whether `git init --template=` leaves no hooks directory on every
  supported Git version; WP4-06 asserts it and sets `core.hooksPath`
  in any case.
- Windows behavior of process groups, of `os.replace` on open files,
  and of long cache paths; evidence is P8 (`cli@v1` PK-CLI-019).
- The size of real governing repositories; the bounds of N-22 are
  estimates.
