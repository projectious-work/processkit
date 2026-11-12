# PK1-P4 — implementation verification, round 1

Gate §8 of `.standards/spec-driven-development-cycle.md`. Verifier: an
independent agent (Claude Opus 5.5) that wrote neither the code nor the
tests. Phase branch `feat/pk1-p4-inheritance` at `1e39e01b`. Date:
2026-11-12.

## Verdict

**Not accepted. Return to the implementation track.** No blocking
finding; 3 major and 4 minor findings (section 4). The three major
findings are conformance defects in `processkit fetch` and in the
resolution of nested lock entries; each one either lets a command report
success for a state that every read then rejects, or serves inherited
items without the diagnostic the contract requires. Everything else in
scope behaves as specified, including the security of the Git adapter
and of the cache, the Git boundary, offline reads, determinism, and
provenance on every surface.

## 1. Basis and method

Contract: the frozen `spec/inheritance/v1` (requirements, interfaces,
journeys, schemas), the upstream parts of `spec/security/v1`, the
handed-over requirements of `traceability.md`, `docs/v1/architecture.md`
(PK-ARCH), `docs/v1/verification-and-release.md` (PK-TEST-003), ADR
0002, `.standards/security-and-software-supply-chain.md`, roadmap
PK1-P4; the interim readings of the P2, P3, and P4 plan amendments
(E-01 to E-03, F-01 to F-19, N-33 to N-35) and the integration owner's
decision IL4-06. Summaries in the implementation log and the dev note
were read as claims and checked.

Evidence produced by this verifier (not taken from the tracks):

- `uv run pytest -q`: 710 passed. `uv run python tools/generate.py
  --check`: exit 0.
- `uv run pytest tests/acceptance/inheritance -q`: 158 passed.
- The whole acceptance suite, once: 1351 passed (section 7).
- About 30 probe scripts against the real CLI and the real stdio server,
  with temporary Git repositories: company → platform → project chains,
  diamonds reaching one repository at one and at two commits, absolute
  paths and `file://` sources, a SHA-256 object-format upstream,
  hostile sources and refs in `processkit.toml` and in upstream lock
  files, hostile upstream trees and configuration, hostile serving and
  user Git configuration, a `git` wrapper on `PATH` that records the
  argument vector, working directory, session, and Git environment of
  every Git process, cache tampering, concurrent fetches, interrupt and
  time-out with a slow SSH command, and byte-for-byte comparisons of the
  serving repository's `.git`, `HOME`, the upstreams' `.git`, and the
  working tree.
- An independent content-digest computation from `git ls-tree -r -z`
  and the blob bytes; it equals the lock digest for files,
  executables, links, a gitlink (excluded), and for one tree stored in
  a SHA-1 and in a SHA-256 repository.
- Every `status.provenance` and `status.references[].origin` returned
  by `describe`, `get TYPE NAME`, `get TYPE NAME --level 1`, `get TYPE
  -A`, and `get context` in a three-level world with `replace` and
  `amend` overrides, a stale override, a restricted item, a local item,
  and a reference to an inherited item (63 objects) validates against
  `provenance.schema.json`; `data` and `diagnostics` are equal to the
  MCP tools `explain`, `get`, `list`, and `get_context` for the
  equivalent arguments. `fetch`, `fetch --dry-run[=server]`, `lock
  --dry-run`, and `lock --update --dry-run` data validate against
  `fetch-result.schema.json` and `lock-result.schema.json`; the lock
  validates against `lock.schema.json`.

## 2. Counts

82 rows of `traceability.md` (48 of `inheritance@v1`, 34 handed over).

| Classification | `inheritance@v1` | Handed over | Total |
|---|---|---|---|
| satisfied | 38 | 31 | 69 |
| partially satisfied | 7 | 3 | 10 |
| not satisfied | 0 | 0 | 0 |
| not applicable (deferred to PK1-P5 by the accepted hand-off) | 3 | 0 | 3 |
| unverifiable | 0 | 0 | 0 |
| specification inconsistency | 0 | 0 | 0 |

Rows "in scope (part)" are classified for their PK1-P4 part; the
remainders stay with PK1-P5 and PK1-P7 as recorded.

## 3. Requirements that are not "satisfied"

| ID | Classification | Evidence | Required closure |
|---|---|---|---|
| PK-INH-004 | partially satisfied | `fetch` exits 0 while a transitive lock entry names a digest other than the stored commit's (F-01) | F-01 |
| PK-INH-037 | partially satisfied | the digest a serving lock names for a transitive entry is not compared; no `inheritance.digest-mismatch` from `fetch` (F-01) | F-01 |
| PK-INH-036 | partially satisfied | after a stored blob is damaged, `fetch` reports the commit `fetched` but does not make it usable (F-03) | F-03 |
| PK-INH-039 | partially satisfied | the fetch result reports `fetched` for a commit that is not usable from the cache (F-03) | F-03 |
| PK-INH-041 | partially satisfied | an upstream lock whose nested entries do not match the locks and declarations they derive from is accepted without `inheritance.upstream-lock-invalid` (F-02) | F-02 |
| PK-INH-046 | partially satisfied | items of a repository that the providing upstream does not declare are part of the effective set (F-02) | F-02 |
| PK-INH-033 | partially satisfied | `HTTPS://user:secret@…` is `cli.config-invalid-value`, not `cli.config-forbidden-key` (F-04); never echoed | F-04 |
| PK-SEC-028 | partially satisfied | same as PK-INH-033 for an `https` URL with user information written with an upper-case scheme (F-04) | F-04 |
| PK-CLI-005 | partially satisfied | the fix "Run processkit fetch." of `cli.upstream-not-fetched` does not restore reads in the states of F-01 and F-03 | F-01, F-03 |
| PK-CLI-052 | partially satisfied | `fetch --dry-run=server` creates `.processkit/upstreams/v1/tmp` when it is absent (F-05) | F-05 |
| PK-INH-030 | not applicable | deferred to PK1-P5 (hand-off in `plan-amendments.md`) | PK1-P5 |
| PK-INH-031 | not applicable | deferred to PK1-P5; P4 delivers `provenance.restricted` and `restrictedBy` (verified, also through `replace` and `amend` overrides) | PK1-P5 |
| PK-INH-060 | not applicable | deferred to PK1-P5 | PK1-P5 |

Satisfied rows, with the main evidence checked:

- Declarations and sources (PK-INH-001, -032, -034, -035; PK-SEC-015):
  of 23 hostile sources, the 19 that the contract rejects (credentials
  in user information, `http`, `git`, `ext::`, `fd::`, option-like
  values, `-oProxyCommand` in SCP and `ssh://` forms, control
  characters, 5000 characters, relative paths) are rejected with
  `cli.config-forbidden-key` or `cli.config-invalid-value` before any
  process starts (F-04 aside); the 4 accepted forms (`file://host/…`,
  a query token, an `ssh://` port starting with `-`, an SCP path with
  spaces) start no harmful process (O-2, O-6). No value with a secret
  in user information appears in output, logs (debug file sink), the
  lock, or cache metadata. 15 hostile refs (`--upload-pack=…`, `-c`,
  `a..b`, `x^{tree}`, `@{-1}`, `HEAD`, `x:path`, spaces, control
  characters, 3000 characters, globs, a tree ID, short and upper-case
  hex, a well-formed unknown commit ID) never reach Git as an option
  and end as `inheritance.upstream-missing`; control characters
  are escaped in text output. Tag before branch of one name and
  annotated tags peeled: verified. Argument vectors of every Git child:
  fixed table, `--`/`--end-of-options` before every value, no
  credential.
- Fetch and the Git adapter (PK-INH-003, -036 except F-03, -038;
  PK-SEC-003, -005, -015): every Git process runs in the private empty
  directory, in its own session and process group, with a private
  `--git-dir`, `GIT_CEILING_DIRECTORIES`, an empty hooks directory, and
  `GIT_ALLOW_PROTOCOL=file:https:ssh`; `GIT_DIR`, `GIT_WORK_TREE`,
  `GIT_INDEX_FILE`, `GIT_ALLOW_PROTOCOL`, and `GIT_TRACE*` set by the
  caller are removed. Nothing ran from: the serving repository's
  `core.fsmonitor`, `core.hooksPath`, `url.*.insteadOf` (to `ext::`),
  `core.sshCommand`; the user's global `core.fsmonitor`, `core.hooksPath`,
  `protocol.allow=always`, `url.*.insteadOf`; the upstream's hooks,
  `core.fsmonitor`, `uploadpack.packObjectsHook`, `filter.*`,
  `.gitattributes` filters and LFS attributes, `.gitmodules` with an
  `ext::` URL, a gitlink, an executable script, absolute and escaping
  symbolic links. A tree with `..` and `.git` entries is refused by
  Git's object check (reported as `upstream-unreachable`, reason
  `fetch`, as documented in the implementation log). Interrupt (SIGINT)
  and the 120 s time limit kill the whole process group of a slow SSH
  command (grandchildren included) and remove the private directory.
  Six concurrent `fetch` runs on an empty cache all succeed and leave a
  consistent cache. No module of `src/processkit` other than the two
  Git adapters imports `subprocess`, `socket`, `http`, or `ssl`; only
  `cli/main.py` constructs the fetcher.
- Cache (PK-STORE-003, PK-SEC-021, PK-INH-037 read side): a changed,
  truncated, deleted, or link-replaced blob, a manifest entry pointing
  at another blob, a changed manifest digest, a garbage manifest, and
  `.processkit` as a link are refused on read (`cli.upstream-not-fetched`,
  nothing served), also by a running stdio server at the next request;
  a 20 MiB file, 100 000 nested arrays, malformed JSON, a 300-level deep
  tree, and a non-UTF-8 file name in an upstream are handled within the
  limits (`security.limit-exceeded`, `security.malformed-input`).
- Lock (PK-INH-002, -040, -042 to -045, -020, -021, -057, -058;
  PK-CLI-004, -044; PK-SEC-018): serialization, entry naming and order,
  keep and re-resolve rules, `--update [UPSTREAM...]`,
  `inheritance.unknown-upstream` (usage, nothing written),
  `cli.unexpected-argument` for UPSTREAM without `--update`, empty plan
  and untouched file (same mtime) when nothing changes, plan inputs
  (`processkit.toml`, the lock, refs and manifests of the cache),
  committed-target check (refused, warning with `client`, refused with
  `server`), confirmation (`cli.confirmation-required` without `--yes`
  in a non-interactive run), text summary before the plan,
  `previous-lock-unavailable`; `lock` and `lock --update` work with
  every source removed; lock bytes are identical after swapping the
  `[[upstream]]` tables and in a fresh clone whose files have other
  mtimes.
- Git boundary (PK-PROD-026, PK-INH-021): `.git` of the serving
  repository and of both upstreams, `HOME`, and the working tree are
  byte-identical (contents, mtimes, modes) after `validate`,
  `describe`, `get context`, a stdio session, `fetch`, `lock` without
  change, and every dry-run mode; after `lock --update --yes` only
  `processkit.lock` differs and it is not staged.
- Resolution (PK-PROD-009, PK-INH-010 to -016, -047 to -053,
  PK-STD-006, -007, PK-CONT-023): the PK-TEST-003 matrix of section 5.
- Provenance (PK-INH-015, -055, -056, PK-SEC-002, PK-CONT-003,
  PK-MODEL-022, PK-INH-062): section 1; no PROV serialization exists.
- Reads, health, serving (PK-INH-045, PK-CLI-005 except F-01/F-03,
  -042, -043, PK-PROD-006, PK-MCP-030, -032, -042, -089, -092,
  PK-STORE-041, -062): see the hand-off check in section 6; a lock or
  cache change between two requests of one stdio session gives a new
  cache key and the new item set; offline reads succeed with every
  source moved away.
- Operator import and restricted marks (PK-INH-059 and -061 for their
  P4 part): `inheritance.import-unknown-upstream` (warning) from
  `validate`, `get`, and the stdio server; the key in
  `processkit.toml` is `cli.config-unknown-key`;
  `inheritance.restricted-unknown-item` (warning).
- Handed-over ontology and kind rows (PK-MODEL-041, -057, -066, -074,
  PK-CONT-021, PK-MCP-090): covered by the acceptance journeys run in
  section 1 and the unit tests named in `traceability.md`; spot checks
  of draft validation against inherited items (`validate -f -` and the
  MCP tool `validate`) give `override-final-item` and
  `override-final-rule`.

## 4. Findings

### F-01 (major) — `fetch` misses a digest mismatch of a transitive entry

Specification: `inheritance@v1` PK-INH-004 ("If an upstream … does not
match its locked content digest, then `processkit fetch` shall fail and
report the exact upstream and the reason"), PK-INH-037 ("When
`processkit fetch` stores a commit for which a lock names a content
digest, processkit shall compute … and compare … If they differ, then
processkit shall report `inheritance.digest-mismatch`"),
`interfaces.yaml` `commands[fetch].failures`; `cli@v1` PK-CLI-005.

Reproduction:

1. Governing repository `company` with one Standard, tag `v1.0.0`.
   Governing repository `platform` declares `company` at `v1.0.0`;
   `processkit fetch`, `processkit lock --yes`, commit.
2. Project declares `platform` (absolute path, ref `main`); `processkit
   fetch`, `processkit lock --yes`, commit.
3. In the project's `processkit.lock`, set the `digest` of entry
   `platform/company` to `sha256:abab…ab` (64 hex digits, valid against
   the schema). Commit.
4. `processkit fetch -o json` (with the cache as it is, and again after
   deleting `.processkit/`).

Observed: exit 0, outcome `succeeded`, no diagnostic;
`data.commits` reports the `platform/company` commit as `present` (or
`fetched`). Then `processkit get Standard -A` exits 3 with
`cli.upstream-not-fetched` and the fix "Run processkit fetch.", and
`processkit lock --yes` exits 3 with `inheritance.digest-mismatch`
(expected `sha256:abab…`, actual the true digest). Repeating `fetch`
changes nothing. The same edit on the direct entry `platform` is
reported correctly by `fetch` (exit 3, `inheritance.digest-mismatch`).

Expected: `fetch` exits 3 with one `inheritance.digest-mismatch` that
names `platform/company`, `evidence.expected` the digest in the serving
lock and `evidence.actual` the computed digest; the commit is not used
for that entry and its result is `failed`.

### F-02 (major) — undeclared nested lock entries are served silently

Specification: PK-INH-046 (an effective item set consists of the local
items and, "for every declared upstream", that upstream's effective set,
resolved "with that upstream's own `processkit.toml` and the lock entries
below its entry name, by the same rules"), PK-INH-041
(`inheritance.upstream-lock-invalid` when an upstream's lock "does not
match its own declarations"), PK-INH-045 (the matching rule: exactly one
direct entry per declaration "and no other direct entry"), PK-INH-048.

Reproduction:

1. Governing repository `company` without upstreams, one Standard,
   committed. Governing repository `extra` with Standard
   `extra-std`, committed.
2. Governing repository `platform` declares `company`; fetch, lock,
   commit. Then add to `platform/processkit.lock` an entry
   `{"name": "company/extra", "source": <extra path>, "ref": "main",
   "commit": <extra HEAD>, "digest": <true content digest of that
   commit>}` (entries sorted, canonical JSON) and commit.
3. Project declares `platform`; `processkit fetch`, `processkit lock
   --yes`, commit.
4. `processkit validate -o json`; `processkit get Standard -A -o json`.

Observed: `fetch` stores the `extra` commit; the project lock gains
`platform/company/extra`; `validate` exits 0 with no diagnostic; `get`
serves `extra-std` with `provenance.origin.upstream`
`platform/company/extra`. In `platform` itself, `validate` reports
`inheritance.lock-outdated` as an error for the same lock, so one lock
is judged outdated where it is the serving lock and accepted where it
is an upstream's lock.

Expected: `company` declares no upstream, so its effective set holds
only its local items and `extra-std` is not provided by `platform`. The
entries below `platform/company` do not match `company`'s declarations;
`validate` fails for upstream `platform` (`inheritance.upstream-lock-
invalid` with reason `outdated`, or `inheritance.upstream-invalid` with
that code in `evidence`), and no read serves `extra-std`.

Security note: the same mechanism lets any upstream lock direct the
downstream `fetch` to further sources (other local paths, SSH hosts
reached with the user's agent) and place their items in the effective
set under an entry name that no intermediate repository declared.
Digest pinning prevents the injection of content the upstream author
does not already know; it does not prevent the contact.

### F-03 (major) — `fetch` reports a damaged cached commit as fetched

Specification: PK-INH-036 ("shall store every locked commit in the local
cache"), PK-INH-039 ("shall keep in the local cache every commit that it
fetched and verified" and report what it "fetched" in `data`); `cli@v1`
PK-CLI-005 (the reported fix); `interfaces.yaml` `files[.processkit/]`
(fetch rebuilds what is lost); ADR 0003 ("A commit is visible only after
its digest is verified").

Reproduction:

1. A fetched and locked project (any chain).
2. Truncate the cache file that holds the bytes of one inherited item
   (for example remove the last 5 bytes), as an interrupted copy or a
   disk error would.
3. `processkit get Standard -A -o json`: exit 3,
   `cli.upstream-not-fetched`, fix "Run processkit fetch."
4. `processkit fetch -o json`; then step 3 again; repeat.

Observed: `fetch` exits 0 and reports the affected commit with result
`fetched`; reads still exit 3 with `cli.upstream-not-fetched`; the
stdio health check `upstreams-fetched` stays `failed`. Only deleting
`.processkit/` and fetching again restores reads.

Expected: after `fetch` reports a commit as `fetched` or `present`, the
commit is usable for reads; a damaged stored file is replaced by the
fetch, or the fetch reports a failure for that commit.

### F-04 (minor) — upper-case `HTTPS://` credential is not a forbidden key

Specification: PK-INH-033 ("If a `source` contains a password or token
in its user information … `cli.config-forbidden-key`"), `security@v1`
PK-SEC-028 ("If an upstream source is an `http` or `https` URL with user
information, then processkit shall fail with `cli.config-forbidden-key`");
URL schemes are case-insensitive (RFC 3986, section 3.1).

Reproduction: `source = "HTTPS://user:secret@example.invalid/x.git"`;
`processkit validate -o json`.

Observed: exit 1 with `cli.config-invalid-value` (the value is not
echoed; nothing is fetched). Expected: `cli.config-forbidden-key`, as
for `https://user:secret@…`. The same holds for `HTTP://user@…`.

### F-05 (minor) — `fetch --dry-run=server` writes to the local cache

Specification: `cli@v1` PK-CLI-052 (`server` "shall stop … before any
write"), `cli@v1` `interfaces.yaml` `writing_options[--dry-run].check`
("repository files and the local cache are byte-identical before and
after the command").

Reproduction: in a project with one declared upstream, delete
`.processkit/`; `processkit fetch --dry-run=server -o json`.

Observed: exit 0; `.processkit/upstreams/v1/tmp/` now exists (empty
directories). With a cache present the cache is unchanged.
Expected: no file or directory is created.

### F-06 (minor) — internal error when `.processkit` is a link

Specification: `cli@v1` exit codes (5 is reserved for internal errors,
that is defects); the same condition with an empty link target is
reported as `inheritance.upstream-unreachable`, reason
`cache-directory`, exit 3.

Reproduction: create a directory elsewhere with `upstreams/v1/tmp/`;
make `.processkit` in the project a symbolic link to it; `processkit
fetch -o json`.

Observed: exit 5, `cli.internal-error` ("PermissionError"). Nothing is
written through the link (verified). Expected: the environment failure
reported for an empty link target (exit 3, no internal error).

### F-07 (minor) — phase evidence is not current

Specification: cycle standard §10 (the development note captures
decisions, deviations, and validation; roadmap evidence links are
updated).

Observed: `dev-notes/PK1-P4-inheritance.md` still describes the state
before integration (status line names the implementation branch and
"awaiting the integration owner's acceptance run"); it does not record
the integration-loop-1 changes (IL4-01, -02, -05, -06), the owner's
decision IL4-06 and the reading applied for item-scoped findings, or
the acceptance results. `roadmap.yaml` has a `devNote` link for PK1-P1
to PK1-P3 but none for PK1-P4. Expected: both updated at closure.

### Observations (no closure required by this gate; for the owner)

- O-1: The serving repository's own `core.fsmonitor` command runs on
  every command (also `validate`) through the working-copy status of
  PK1-P2, not through the fetch adapter. It is local configuration,
  but the fetch adapter disables it and the status adapter does not.
- O-2: A token in the path or query of a URL (`…?access_token=…`) is
  not user information; the contract does not treat it as a credential
  and it appears in `fetch` data and diagnostics.
- O-3: `inheritance.upstream-invalid` that concerns one item of one
  upstream fails every read of the repository (exit 1, also `describe`
  of an unrelated item), the open point of the implementation log; it
  is the upstream-scoped analogue of IL4-06.
- O-4: Under an outdated or absent lock the stdio health is `blocked`
  while tools keep serving (reading D-07).
- O-5: Invalid values in an upstream's `processkit.toml` (for example
  `content.directory = "../x"`, operator keys) change nothing
  downstream and produce no downstream diagnostic (reading F-17); the
  upstream's own `validate` reports them.
- O-6: An `ssh://` source whose port starts with `-` passes the source
  classification; Git 2.47 rejects it, so it is not exploitable at the
  floor.
- O-7: `fetch --dry-run=server` resolves refs but lists in `commits`
  only commits already in the cache, not those a real run would fetch.
- O-8: The cache bounds are release constants; a 200 000-entry tree was
  not exercised (inspection only).

## 5. PK-TEST-003 matrix (observed black-box)

| Case | Result |
|---|---|
| multi-level (company → platform → project), provenance with `upstream` `platform/company` | as specified |
| `replace` override (served item, provenance chain, `declaredAt`) | as specified |
| `amend` at two levels (`ruleLevels`, `addRules` appended, `spec.version` of the upstream) | as specified |
| final item overridden by `replace` / `amend` | `inheritance.override-final-item`; the local item is served as invalid |
| final rule dropped, changed (absent `final`), or named in `ruleLevels` | `inheritance.override-final-rule` with `evidence.rule` |
| `amend` naming an unknown rule / adding an existing rule | `content-kinds.override-unknown-rule` / `-duplicate-rule` |
| local item with an inherited identity and no override | `inheritance.conflict` |
| override name mismatch / unknown upstream / nothing to override | `override-name-mismatch` / `override-target-not-found` |
| stale override | `inheritance.override-stale` (error), override still applied, `stale: true` |
| diamond to one commit | one item, no conflict; origin reports the first entry name in code-point order |
| diamond to two commits | `winner-missing` per item; `[[winner]]` resolves; `winner-invalid` (duplicate, undeclared, not provided), `winner-unused` |
| table order swapped | lock bytes and every result unchanged |
| upstream with an inheritance error | `inheritance.upstream-invalid` with `evidence.code`; the concerned item not served |
| digest mismatch, lock side | `lock` exit 3 `inheritance.digest-mismatch` (direct and transitive) |
| digest mismatch, fetch side | direct entry as specified; transitive entry not reported (F-01) |
| digest mismatch, cache side | every tampering refused on read; not repaired by `fetch` (F-03) |
| outdated / invalid / unparsable / absent lock | as specified (section 6) |
| unfetched upstream | `cli.upstream-not-fetched` (exit 3), nothing served |
| offline reads | every read, `lock`, `lock --update`, and the stdio server succeed with every source removed |
| rewritten upstream history | `fetch`: `inheritance.upstream-missing` for the locked commit; no other revision substituted |

## 6. Hand-off from PK1-P3 (PK-MCP-047, PK-MCP-089)

Stdio server, `processkit:health`, with upstreams declared and
fetched:

| `processkit.lock` | check `lock` | state |
|---|---|---|
| valid | passed | healthy |
| unparsable JSON | failed, `security.malformed-input` | blocked |
| empty file | failed, `security.malformed-input` | blocked |
| not UTF-8 | failed, `storage.invalid-encoding` | blocked |
| schema-invalid | failed, `inheritance.lock-invalid` | blocked |
| unsupported `apiVersion` | failed, `inheritance.lock-invalid` | blocked |
| outdated (ref changed) | failed, `inheritance.lock-outdated` | blocked |
| absent | failed, `inheritance.lock-outdated` | blocked |

The hand-off holds: the check is not `passed` in any state in which the
lock cannot be evaluated.

## 7. Architecture, documentation, and tests

- PK-ARCH: the core imports no process or network module
  (`urllib.parse` only, for schema identifiers); Git only through
  `adapters/git_fetch.py` (upstreams) and `adapters/git_cli.py`
  (working copy); `tools/generate.py --check` passes; the architecture
  unit tests pass.
- Documentation describes observed behavior: `docs/reference/
  inheritance.md` (lock states, cache, digest, Git argument table and
  environment, bounds, diagnostics, PROV mapping), `README.md`,
  `CHANGELOG.md`, `docs/dependencies.md` (Git 2.47.0 floor, probed;
  justified by the 2.45.1 fixes for untrusted local repositories; only
  the container's 2.47.3 was tested), ADR 0003 (proposed). Gaps: F-07.
- Requirements verified by component tests only (DEFERRED-p4
  "component"): PK-INH-056 (a unit test asserts no PROV term in code),
  PK-INH-054 (catalog test against `errors`), PK-INH-038 (digest
  vectors; mtime independence by inspection: the digest reads only path,
  type, and blob hash; and by the clone check of section 3), PK-INH-035
  (64-digit ID verified black-box here with a SHA-256 upstream),
  PK-INH-010 (seeded order-shuffling property test), PK-STORE-003
  (inspection), the race cases of PK-MCP-042 and -092 (inspection;
  sequential changes verified). Each has a unit test or is verifiable
  by inspection.
- Full acceptance suite, run once by this verifier: `uv run pytest
  tests/acceptance -q`, 1351 passed in 693 s, no skip. No acceptance
  test covers F-01 to F-06; a green suite does not close them.

## 8. Design risks for PK1-P5

- Identity for imports and restricted marks. `inheritance.import-
  access-rules` and `restrictedBy` use lock entry names, but one
  repository reached through two paths has two entry names, and a merged
  diamond item reports only the first (E-03). An operator who imports
  `security/company` but not `platform/company` may see a restricted
  item of `company` withheld or served depending on which path is
  reported. P5 needs a rule that does not depend on the reported path.
- F-02 must be closed before imports exist: otherwise an upstream lock
  can bring in a repository under an entry name that an operator
  imported for another purpose, and that repository's Roles and
  Bindings would grant access.
- Upstream Roles and Bindings are part of the effective set today and
  are served over stdio with provenance. P5 must exclude every item with
  an upstream origin from grant evaluation unless its marking repository
  is imported, including Roles and Bindings that reach the set through a
  winner or a merged diamond.
- Restricted items leak through diagnostics. `inheritance.winner-
  missing`, `inheritance.upstream-invalid`, `inheritance.conflict`, and
  the lock change summary name items in `evidence`; a shared server has
  to filter diagnostics and summaries, not only items, so that a direct
  get stays indistinguishable from a missing item.
- The cache key and the health check `content` must include the access
  set (PK-MCP-030, -032); today they depend on the lock and the cache
  only.
- Restricted marks survive `replace` and `amend` (verified); P5 must
  keep that when a downstream override changes the served content.

## 9. Return to implementation track

Phrased against the contract only.

1. F-01 — `processkit fetch` shall compare the digest that the serving
   repository's `processkit.lock` names for every entry, transitive
   entries included, with the digest computed for the stored commit.
   When they differ, `fetch` shall report `inheritance.digest-mismatch`
   (category `environment`) that names the lock entry, with
   `evidence.expected` the digest in the serving lock and
   `evidence.actual` the computed digest, shall exit 3, and shall
   report that commit with result `failed` for that entry. A digest that
   an upstream's own lock names for the same commit does not replace the
   digest of the serving lock (PK-INH-004, PK-INH-037).
2. F-02 — An upstream's effective item set shall contain its local items
   and the effective sets of the upstreams it declares, and nothing
   else (PK-INH-046). When the lock entries below an upstream's entry
   name do not match that upstream's declarations, at any depth,
   `validate` shall fail for the declared upstream with
   `inheritance.upstream-lock-invalid` (reason `outdated`) or
   `inheritance.upstream-invalid` carrying that code (PK-INH-041,
   PK-INH-045, PK-INH-048), and items of an undeclared repository shall
   not be served as provided by that upstream. The same lock shall not
   be judged differently where it is the serving lock and where it is an
   upstream's lock.
3. F-03 — After `processkit fetch` reports a commit as `fetched` or
   `present`, reads shall be able to use it: a stored file of that
   commit that does not match its recorded SHA-256 shall be replaced
   from the source, or the commit shall be reported with result
   `failed` and a diagnostic (PK-INH-036, PK-INH-039, PK-CLI-005).
4. F-04 — A `source` that is an `http` or `https` URL in any letter case
   of the scheme and carries user information shall be reported as
   `cli.config-forbidden-key` (PK-INH-033, PK-SEC-028).
5. F-05 — `processkit fetch --dry-run=server` shall leave the local
   cache byte-identical, also when it does not exist yet (PK-CLI-052).
6. F-06 — When `.processkit` or a directory of the cache layout is a
   symbolic link, `processkit fetch` shall report an environment
   failure (as for an empty link target), never an internal error.
7. F-07 — Update the development note to the integrated state
   (integration-loop-1 changes, IL4-06, acceptance results, this
   verification) and add the PK1-P4 `devNote` evidence link in the
   roadmap (cycle standard §10).

Repeat after correction: the reproductions of F-01 to F-06, the
PK-TEST-003 digest rows of section 5, and the acceptance suite of
`inheritance`.
