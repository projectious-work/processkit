# PK1-P8 — independent implementation verification, round 2 (last)

Gate: §8 and §9 of `.standards/spec-driven-development-cycle.md`.
Verifier: Claude Opus 5.5 (`claude-opus-5-5`, Anthropic), the round-1
verifier, not an author of the code, tests, or records. Branch
`feat/pk1-p8-beta` at `62291748`, worktree clean; the candidate is
`ef6b43a4` (it differs from `HEAD` by four record files). Date:
2026-11-13. Host: the development container (Linux aarch64, Git
2.47.3). Interpreters: CPython 3.12.11, 3.13.5, and 3.14.10 (the final
build at `scratchpad/p8b/py`). Baseline as in round 1
([`verification-1.md`](verification-1.md)); governing records as
there, plus `implementation-log.md` sections 9 and 10.

Scripts and logs (session storage) are under
`/tmp/claude-1000/-workspace/14787579-6889-4ce9-b1f4-35e1fe11af39/scratchpad/`:
`ver/repro/` (scripts, written `$R` below), `ver2/` (logs, the
candidate clone `ver2/gt`, the environments `ver2/v3.12`, `v3.13`,
`v3.14`, written `$V2`). PK1-P5's security design was not reviewed;
its rows are judged by its records only.

## Verdict

**Beta candidate ready: no.** Container work for it is nearly done;
what remains is mostly owner and host work.

- Every round-1 finding is closed: V1-01 (on Linux), V1-03 to V1-07,
  V1-08, V1-09, V1-10 to V1-13, and V1-B1 (the matrix now has 496
  rows built from verifier statements).
- The candidate `ef6b43a4` builds byte-identical artifacts in a fresh
  clone (23 of 23 gates). Its wheel passes the acceptance tests I ran
  from a runner that cannot import the source tree.
- **One major finding remains, V2-01.** It is OD-99, which the records
  already name. Reads of repository files check a path and then open
  it by path. A local writer can swap in a link between the check and
  the open, and a one-shot CLI command then returns content from
  outside the repository. I reproduced this for items and for
  Documents. A Document exposes any readable text file that has a
  Markdown heading. The MCP serving path (stdio, and by construction
  the shared server) caught every swap in 12,800 calls. This is a
  nonconformance with PK-STORE-013, not only a design question.
  `PK-STORE-013` must be "partially satisfied" until the owner
  decides.
- One minor nonconformance is classified as an owner decision although
  correcting it does not change the contract: OD-95. With
  `fetch` and PK-CLI-029, an interrupt during the reference listing
  ends with exit 3 instead of 130 or 143 (V2-02).
- Conditions 1, 2, 7, and 8 are not held:
  - Condition 2 waits on the owner (OD-76).
  - Condition 8 waits on the owner (A8-08).
  - Conditions 1 and 7 need six matrix row corrections (record work)
    and the owner's answer on OD-99. The platform rows need the host.

## Conditions of "beta candidate ready" (`baseline.md` section 3)

| # | Condition | State | Blocked by |
|---|---|---|---|
| 1 | Every row has one status and evidence; none partially satisfied or silently open | **not held** | The owner for PK-STORE-013 (OD-99). The integration owner and the implementation track for PK-CLI-029 (V2-02). The host for PK-CLI-016, -017, -018, -045 and PK-REL-002 (WP8-10, PK1-P9). Records: the six corrections of "Matrix corrections" |
| 2 | PK1-P1 to PK1-P7 verified; no blocking or major finding open | **not held** | The owner: PK1-P5 is corrected, not independently re-verified (OD-76). V2-01 (major) waits for the owner's OD-99 answer or a correction. V1-01 is closed on Linux; macOS is the host's (OD-96) |
| 3 | Suites pass from source and from the wheel, CPython 3.12 to 3.14, Linux arm64 | held | `artifact-verification.md`: logs and JUnit files in `scratchpad/p8av3`, re-read (3 × 1827, 1587, all sourced from `ef6b43a4`); my spot run, section "Artifact evidence" |
| 4 | Release build from a clean tree, fails closed | held | Minor V2-03; the residuals of OD-98 are recorded |
| 5 | PK-PERF-001 to -003 measured by the method on the development host | held | — (unchanged since round 1) |
| 6 | Documentation and notes describe observed behaviour | held, with one correction | V2-04: the OD-99 statement in the release notes and the list is too wide for MCP serving and too narrow for Documents |
| 7 | Verification accepts the matrix; dev note and roadmap links exist | **not held** | The matrix is accepted once the six rows of "Matrix corrections" carry the classifications of this report; no further round is needed for that. The dev note and both `devNote` links exist. Records only |
| 8 | Feature freeze declared | **not held** | The owner (A8-08). The dev note proposes it; it is not declared |
| 9 | Host handover names every check the container could not run | held | The security-boundary exception is stated (`host-handover.md` section 7); it waits for the owner |

## Matrix corrections

I compared the regenerated matrix with my own extraction (`$R/../ids.py`).
It has 474 + 22 = 496 rows, all unique, none missing, none unknown.
I spot-checked 69 rows against their sources and this round's
evidence. These were every row that round 1 corrected, plus PK-ACC-001,
PK-MCP-088, PK-MCP-011, PK-INH-030, PK-SEC-019, PK-PROD-004, and
PK-REL-003. All 69 carry round 1's classification or the
"corrected, closure not independently verified" status that the
matrix explains. The 94 PK1-P5 rows carry the OD-76 qualifier.
Nothing reads as accepted. Six rows change now:

| ID | Matrix now | Correct status | Evidence |
|---|---|---|---|
| PK-STORE-013 | corrected (V1-01, V1-07), closure not independently verified | partially satisfied: writes and the `fetch` scratch directory satisfied (V1-01 and V1-07 verified on Linux); reads escape through a racing link (V2-01, OD-99); macOS fallback window open (OD-96) | This report, V2-01 and section "V1-01" |
| PK-CLI-029 | satisfied (with an unclassified note) | partially satisfied: `fetch` interrupted while listing references ends with exit 3 and outcome `failed` (V2-02, OD-95) | This report, V2-02 |
| PK-CLI-027 | corrected (V1-06), not independently verified | satisfied | No internal error in 2,250 racing runs over five commands on three interpreters, nor in 900 `fetch` runs; OD-100 not reproduced in 400 runs |
| PK-SEC-004 | corrected (V1-06), not independently verified; OD-76 | satisfied; PK1-P5 closure not independently verified (OD-76) | as PK-CLI-027 |
| PK-SEC-011 | corrected (V1-09), not independently verified; OD-76 | satisfied (minor V2-03); PK1-P5 closure not independently verified (OD-76) | gate `locked-digests` attacked: section "V1-09" |
| PK-ARCH-013 | corrected (V1-08), not independently verified | satisfied; a tag moved in the local repository is not detected (OD-98) | gate `spec-freeze` attacked: section "V1-08" |

Update the counts, the bottom line, and condition rows of the dev note
to match.

## Findings

### V2-01 — major — a read follows a link swapped in after its check (OD-99)

Contract: `repository-storage@v1` PK-STORE-013 ("If such a path ...
escapes through a symlink, ... then processkit shall reject it").
This requirement covers reads as well as writes; P2 F-01 and round 1
tested both. `security@v1` threat model: a local writer in the working
copy.

Code: `core/repository/loader.py` `read` calls `check_file` (`lstat`;
for a link `real_path` and `stat`), then `fs.read_bytes(path)`.
`read_bytes` opens by path without `O_NOFOLLOW` and without a
descriptor walk (`adapters/fs_local.py:127`). The same holds for
companions and document sources.

Reproduction (`$R/read_race.py`, wheel of `ef6b43a4`). A repository
has one committed Standard `a`. Outside the repository there is a
valid Standard `a` titled `SECRET-OUTSIDE`. A thread replaces the
target with a link to the outside copy and puts the real entry back
(holds and gaps of 0.2 to 2 ms). Meanwhile `processkit get std a -o
json` runs, 300 times per configuration.

| Target swapped | 3.12.11 | 3.13.5 | 3.14.10 |
|---|---|---|---|
| the item file `context/standards/a.json` (3 configurations) | 0 of 900 | 1 of 900 | 1 of 900 |
| the directory `context/standards` (1 configuration) | 4 of 300 | 0 of 300 | 5 of 300 |

Every leak ended `succeeded`, exit 0, with no diagnostic. Standard
output held the outside item's content.

Documents (`$R/read_race.py` on `handbook/onboarding.md` of a
`[[document-sources]]` table with `summary` and `triggers` set). The
outside file is plain text: a line `# credentials` and a token line,
with no front matter. With `get doc onboarding --section credentials
-o json`, 1 of 300 runs on 3.12 returned the token line, outcome
`succeeded`. Without a race the same file is accepted as a Document:
its heading index (level 1) names the sections, and a section returns
the text below its heading. Any file that the processkit user can read
and that has an ATX heading (Markdown, many configuration and shell
files with `# ` comment lines) can therefore be read. The `limits` and
the secret-pattern redaction apply.

MCP serving, not reproduced (`$R/stdio_race.py`, one long-lived `mcp
serve --stdio`, tool `get` for the Document every 10 ms; 3.13):

| Swap pattern | Calls | Leaks | Answers |
|---|---|---|---|
| continuous replace (copy and link) | 1,800 | 0 | `mcp-context-serving.working-copy-changing` |
| a 10 ms burst every 1.9 to 2.4 s | 8,000 | 0 | the real file (unknown section) |
| rename away and back (inode, mtime kept), gaps 0.5 ms and 50 ms | 3,000 | 0 | `working-copy-changing` or the real file |

`core/serving/snapshot.py` `SnapshotManager` stamps every file the load
touched and loads again until nothing moved. Otherwise it blocks the
request with `working-copy-changing` (PK-MCP-042). The shared server
uses the same manager (`server/serve.py:190`). I did not run the
shared server for this. By construction its exposure is that of stdio,
and to remote principals.

Characterisation for the owner (OD-99):

- **Window.** From the `lstat`/`stat` of the check to the `open` of
  the read, per file. It is microseconds, but every file of every load
  has one. With a tight swapper the win rate was 0 to 1.7 per cent
  per command on this host. An attacker who can re-run the swap while
  an agent or CI calls the CLI repeatedly will win.
- **Who.** A local process with write access to the working copy (the
  content directory, a document-source directory, or an item file).
  It needs no read access to the target file. processkit reads the
  file with its own user's rights, so this is a confused deputy when
  the two users differ.
- **Surfaces.**
  - Reproduced with `processkit get` for items and Documents.
  - `validate`, `get context`, `describe`, `format`, `apply`, and
    `migrate` read through the same loader (inspection). What they
    print differs: `get`, `get context`, and `describe` print content;
    `validate` prints names and diagnostics.
  - MCP stdio and the shared server detected every swap I made.
  - The upstream cache verifies by digest and is not affected.
- **What leaks.** An item file that parses as the kind and name
  expected at that location, or any text file with a heading through
  a Document source. Bounded by `limits.file-bytes`.
- **Fix size.** The write side already has a descriptor walk from the
  root (`fs_local._open_directory`). A read that walks the same way
  and opens the last component with `O_NOFOLLOW` closes the window
  without changing a code. Reading items with `O_NOFOLLOW` alone
  (`read_regular` exists) would close the file swap but not the
  directory swap. Whether this is "larger than a correction" is for
  the integration owner. It changes no code, category, exit code, or
  result shape.

Expected: reads that PK-STORE-013 governs never follow a link whose
target is outside its root, also under a racing writer. Alternatively,
the owner accepts the deviation in writing. In both cases the matrix
row is "partially satisfied" until then.

### V2-02 — minor — `fetch` interrupted while listing references (OD-95)

Reproduction: a project without a lock, one upstream, and a `git`
wrapper that sleeps 3 s on `ls-remote`. `processkit fetch -o json`
gets SIGINT or SIGTERM 1.2 s after its start.

Observed (3.13): exit 3, outcome `failed`,
`inheritance.upstream-unreachable` with evidence `{"reason":
"interrupted", "upstream": "company"}`, for both signals.

Expected (PK-CLI-029): `cli.interrupted`, outcome `cancelled`, exit
130 or 143. OD-95 records this accurately but routes it to the owner.
A correction toward a numbered requirement is not a contract change:
FU-10 was handled the same way. It belongs to the implementation
track.

### V2-03 — minor — `locked-digests` accepts a digest of another version

`$V2/attack.sh` changes the first digest of `hatchling==1.33.0` in
`tools/release/build-constraints.txt` to the digest of the
`hatchling-1.27.0` wheel (from the index). The full build passes all
23 gates, and the build record holds the false pairing. The gate
checks that a digest belongs to some file of the project, not to a
file of the pinned version. Installs are unaffected (`uv` needs a
matching digest of 1.33.0, and the other digest still matches). The
record can carry a digest of a file that is not the pinned version.
For `uv.lock` the gate compares by file name and catches this (section
"V1-09").

### V2-04 — minor — the OD-99 statements are too wide and too narrow

- `release-notes/v1.0.0-beta.1.md` ("Release integrity and
  platforms") says processkit can "read, and serve, a file outside the
  repository". `baseline.md` OD-99 says "served as an item".
  - The observed exposure is one-shot CLI output. The MCP surfaces
    detected every swap (V2-01).
  - Through a Document source the file need not be an item: any text
    with a heading is exposed.
- OD-99 is not in the "Decide first" table, but it has security
  weight. The dev note lists it as item 5 of what stands between the
  branch and the candidate. The owner should see it with the five
  publication gates.

### Observations (no finding)

- **Tag moved locally.** `spec-freeze` passes when a frozen file, its
  `FREEZE.sha256`, and the local tag `spec/cli/v1` are all moved to a
  new commit. This is recorded as OD-98. The host should compare the
  freeze tags with the remote's.
- **`--check-only`** passes with a false locked digest; it does not
  run `locked-digests` (documented).
- **A new untagged version directory** without `FREEZE.sha256`
  (`spec/cli/v2`) is not frozen and passes, as intended. A tag without
  files fails.
- **OD-100** (an ancestor `processkit.toml` that vanishes during root
  selection) was not reproduced. In 400 runs of `validate --root
  <repo>/context` against a toggling `processkit.toml`, the answers
  were `cli.root-normalized` (224), `cli.root-not-found` (175), and
  `cli.io-error` (1). There was no exit 5.
- **Git status with empty output and exit 0** still passes the
  committed-target check (round-1 observation; real Git does not do
  this).

## What was attacked and found clean

### V1-01 — `fetch` writes through a swapped ancestor

`$R/race.py` (the round-1 script, with a restore step that tolerates a
directory processkit re-creates while the link is absent). Settings:
`GAP=0.03 HOLD=0.003`, 100 runs per cell, blobs and sources of the
cache removed before each run.

| Ancestor swapped | 3.12.11 | 3.13.5 | 3.14.10 |
|---|---|---|---|
| `.processkit` | 0 escapes; 25 succeeded, 75 `upstream-unreachable` | 0; 23 / 77 | 0; 20 / 80 |
| `.processkit/upstreams` | 0; 29 / 71 | 0; 16 / 84 | 0; 25 / 75 |
| `.processkit/upstreams/v1/tmp` | 0; 30 / 70 | 0; 32 / 68 | 0; 38 / 62 |

There was no internal error and no file outside the repository.
Round 1 had 8 to 10 escapes per 120 runs.

### V1-06 — internal error under a racing swap

The same script, ancestor `context` (`.processkit` for `lock`), on
three interpreters:

| Command | Runs per interpreter | 3.12 / 3.13 / 3.14 |
|---|---|---|
| `create std u{i} --yes` | 200 | no exit 5, no escape |
| `apply -f DIR --yes` (one new item per run) | 150 | same |
| `format --yes` (one unformatted item per run) | 150 | same |
| `migrate --from v0 --yes` (v0.24 golden corpus, reset per run) | 100 | same |
| `lock --yes` | 150 | same |

That is 2,250 runs, plus the 900 `fetch` runs above. Every outcome
was a catalog code: `storage.*`, `migration.*`, `cli.plan-stale`,
`cli.io-error`, or `succeeded`. `migrate` ended `partial` with
`storage.write-failed` or `storage.atomic-replace-failed` in 9 runs.
Those are defined outcomes that report what was written.

Link resolution on 3.12, 3.13, and 3.14 (`$R/probes.sh`): I ran
fourteen static cases. They were the content directory as a link to
itself, dangling, inside, or outside; an item as a link to itself,
dangling, outside, or inside; `--root` as a link, self link, or
missing; `-f` as a self link or a link outside; and a link into
`.git`. Each case gave the same exit code and codes on all three
interpreters.

### V1-07 — leftover private directories

- Six `fetch` runs were killed with SIGKILL at 30 to 250 ms. They left
  `git-*` and `stage-*` directories.
  - A `fetch` within 60 s kept them.
  - A `fetch` after 62 s removed them.
- I planted aged entries under `tmp/`: a link `git-planted-link` to a
  directory outside, and a directory holding links to a file and a
  directory outside. A `fetch` removed them. The outside file and
  directory were untouched.

### V1-08 — `spec-freeze` (`attack.sh`, clone at `ef6b43a4`)

| Attack | Result |
|---|---|
| A frozen file and its `FREEZE.sha256` edited together (round 1's bypass) | fails: both differ from the tree of tag `spec/cli/v1` |
| `FREEZE.sha256` removed and a frozen file edited | fails |
| A new file in a frozen directory | fails ("not in tag") |
| The tag deleted locally | fails, naming `git fetch --tags` |
| A tag for a version directory that does not exist | fails |
| The tag moved locally with the change | passes (OD-98) |

### V1-09 — `locked-digests` (full builds)

| Attack | Result |
|---|---|
| The `pyyaml` source distribution digest in `uv.lock` (round 1's case) | fails before building; names both digests |
| The first wheel digest of `pyyaml` in `uv.lock` | fails |
| A digest in `build-constraints.txt` changed to no file's digest | fails |
| The last digest in `tools-requirements.txt` changed | fails |
| A file entry in `uv.lock` that the index does not list | fails |
| Another version's real digest in `build-constraints.txt` | passes (V2-03) |
| A false digest with `--check-only` | passes (documented) |

### Release build and artifact evidence

- **Clean clone.** In a fresh clone checked out at `ef6b43a4`,
  `uv run --frozen python -m tools.release.build` passed 23 gates in
  21 s. The wheel and source distribution are byte-identical to the
  ones recorded in `dist/release-evidence/.../ef6b43a4.../`, and
  `SHA256SUMS` verifies. A second build of the same commit is refused.
- **Installed wheel.** I installed the wheel with `[server]` and the
  hashed constraints into clean environments on 3.12.11, 3.13.5, and
  3.14.10. `version -o json` reports `sourceCommit` `ef6b43a4…` on all
  three.
- **Runner on 3.14.10.** It is built from the locked dev constraints
  with `pytest`, `jsonschema`, and `pyyaml` only; `import processkit`
  fails in it.
- **Spot run.** I ran `tests/acceptance/inheritance` and
  `tests/acceptance/migration` against the 3.14.10 wheel environment,
  using `env -i`, a `PATH` of `git` and `openssl`, and an empty home.
  394 passed in 311 s. A plugin confirmed at session end that
  `processkit` was neither importable nor imported.
- **Recorded runs.** The JUnit files in `scratchpad/p8av3/logs`
  confirm `artifact-verification.md`:
  - `server-3.12`, `server-3.13`, `server-3.14`: 1827 each, 0 failed,
    0 skipped.
  - `base-3.12` and `base-3.12-rerun`: 1587 each.
  - All six environments are stamped `ef6b43a4`.
  - The base run was repeated because of a wall-clock gap, with the
    suspend counter read; it was not a rerun of a failure. The record
    states this.
- **`Tested platforms`** in the release notes lists exactly these four
  runs, the unit counts (1745/1 skipped on 3.12; 1746 on 3.13 and
  3.14), and the read-only home run. It claims nothing more.

### Records

- **Round-1 records.** Re-checked and correct:
  - V1-03: `shared-server.md:30`.
  - V1-04: the release notes now give the measured table, both
    readings, the change window, and the open OD-71/OD-93/OD-94.
  - V1-10: the troubleshooting enum row, the journey Ticket/WorkItem
    text, the Git identity prerequisite, `--excluded`, `git-version`,
    the TITLE column (`authoring.md:133`), and the "61" counts.
  - V1-11: the residual heading reads "all open for the owner", and
    there are correction notes in the P4, P5, and P7 verification
    reports.
  - V1-12: OD-89 to OD-94 added; OD-12, -32, -54, -61, -71
    corrected; the omitted limitations are in the release notes.
  - V1-13: the security-boundary row is in `host-handover.md`.
- **New OD rows.** OD-95 to OD-100 state their sources accurately.
  - I reproduced OD-95 (V2-02).
  - OD-96, -97, and -98 match the implementation log.
  - OD-100 was not reproducible here (observation above).
  - OD-99 needs the precision of V2-04.
- **Nothing presented as decided.** Searching `docs/`, `README.md`,
  the release notes, `CHANGELOG.md`, and the dev note for decision
  wording finds only real owner decisions (#212, #213).
- **PK1-P5.** It is stated as "corrected, not independently
  re-verified" in the matrix (94 rows), the release notes, the
  changelog, the guide, the dev note, and the handover. Nothing
  presents it as accepted.
- **Dev note.** `dev-notes/PK1-P8-beta-conformance.md` states the
  conditions honestly ("not done"). Its table needs this round's
  outcome.

## Return to implementation track

In contract terms:

1. **PK-STORE-013, reads (V2-01).** A read of a repository file
   (item, companion, document source, `processkit.toml`, lock) does
   not follow a link whose target is outside its root, also when the
   link is swapped in after the check. Suggested: walk from the root
   by descriptor as `_open_directory` does, and open the last
   component with `O_NOFOLLOW`. No code, category, exit code, or
   result shape changes. This is the conformant alternative to the
   owner's written acceptance under OD-99; the owner chooses.
2. **PK-CLI-029 (V2-02).** `fetch` interrupted at any point, including
   the listing of references, ends with `cli.interrupted`, outcome
   `cancelled`, exit 130 or 143, and reports the files it changed.
3. **`locked-digests` (V2-03).** A digest in a requirements file must
   belong to a file of the pinned version.

## For the integration owner

1. Apply the six row corrections of "Matrix corrections" and update
   the counts, the bottom line, and the conditions of the dev note.
   With them the matrix is accepted; no further verification round is
   needed for the record change.
2. Re-route OD-95 to the implementation track as a conformance
   correction (V2-02), and keep the owner row only for "accept as a
   stated limitation", if that is wanted.
3. Make OD-99 precise (V2-04): one-shot CLI output, items and
   Documents (any text with a heading), MCP serving not reproduced
   because of the snapshot stamps. Add it to the "Decide first" table.
   Correct the release-notes sentence the same way.
4. If the implementation track corrects V2-01 or V2-02, the product
   code changes. A new candidate then needs the artifact runs again.
   The correction itself has no independent verification left in this
   cycle (this was the last round), so record it as "corrected,
   closure not independently verified".

## For the owner

1. **OD-76:** authorize a third verification round of PK1-P5, or
   accept its state in writing. Condition 2 depends on it.
2. **OD-99:** this is a nonconformance with PK-STORE-013, with
   security weight.
   - The choice: descriptor-based reads before the release candidate
     (contract-neutral, per the implementation suggestion above), or a
     written acceptance that write access to a working copy is trusted
     for every user whose processkit reads it.
   - If processkit runs under another user than the people who can
     write the working copy, a writer can read that user's text files
     through a Document source.
3. **A8-08:** declare the feature freeze, or not.
4. **The publication gates** of `baseline.md` section 5: A8-02
   (signing), OD-19, OD-75/A8-06 (partial platform matrix), and OD-71
   with A8-03. Also the host phase WP8-10 on x86_64 Linux and macOS,
   including the macOS window of `fetch` (OD-96), and the merge, tag,
   and publication. None was done or attempted here.
