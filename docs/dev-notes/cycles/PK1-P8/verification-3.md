# PK1-P8 — independent verification, round 3 (corrections after round 2)

> **Record note (integration owner, 2026-11-15).** Below this note is the
> verifier's report `verification-3-p8.md`, unchanged. It was run in a
> detached, clean worktree at `0aa6f25c` (the code of `9b453f70`); the PK1-P5
> part of the round is `../PK1-P5/verification-3.md`. The scratch paths the
> report names (under `/tmp/claude-1000/.../scratchpad/`, written `$S` or
> `$P`) and the scripts and logs in them are not kept and are not part of the
> repository.

Gate: §8 and §9 of `.standards/spec-driven-development-cycle.md`.
Scope: the corrections after PK1-P8 verification round 2 (V2-01,
V2-02, V2-03, OD-100) and the records of V2-04, as the product owner
decided on 2026-11-14 (`baseline.md` section 5, decision table). PK1-P5
is not part of this report.

- Verifier: Claude Opus 5.5 (`claude-opus-5-5`, Anthropic). Not an
  author of the code, tests, or records under review.
- Commit `0aa6f25c` in a detached, clean worktree; the code under test
  is that of `9b453f70`. Date: 2026-11-14.
- Host: the development container (Linux aarch64, Git 2.47.3).
- Interpreters: CPython 3.12.11, 3.13.5, and 3.14.10, each with
  `uv sync --frozen --extra server` into its own environment. For 3.14
  this is the final build at `scratchpad/p8b/py`, because
  `uv run --python 3.14` resolves to the installed 3.14.0b4 on this
  host.

Scripts and logs are under
`/tmp/claude-1000/-workspace/14787579-6889-4ce9-b1f4-35e1fe11af39/scratchpad/v3b-scratch/`
(written `$S` below). I treated implementation log section 11 as a set
of claims, and nothing below rests on it. The accepted OD-99 window (the
OD-99 row of `baseline.md` section 5) is not a finding here. The pre-fix
comparisons use `git archive bd829a15 src` in `$S/pre/src`, which is the
branch right before `8a6ef554`.

## Verdict

**The four corrections hold for the attacks of round 2. Round 3 found
no blocking finding and no major finding. It found seven minor
findings.** Three of them are variants of the round-2 findings that the
corrections did not reach (V3-01, V3-05, V3-06). One is a variant of
V2-03 (V3-07). The other three concern records and diagnostics (V3-02,
V3-03, V3-04).

- **V2-01 is closed.** Round 2's `read_race.py` and its variants
  reproduce no leak:
  - 7,200 racing CLI runs on three interpreters;
  - 99,564 deterministic in-process runs that swap a link in before
    every file-system call of 33 command and target pairs (an oracle
    on every opened descriptor);
  - 12,900 MCP stdio calls.

  No descriptor was ever opened outside the repository, and nothing
  outside was written. The harness found the round-2 leak in the
  pre-fix code (control).
- **V2-02 is closed for the listing of references, not for "any
  point"** (round 2's expected behaviour).
  - A signal while Git lists references ends with `cli.interrupted`,
    exit 130 or 143, on three interpreters. That holds for every run
    in which the signal reached the program after start-up.
  - A signal that arrives as `git ls-tree` ends is dropped: `fetch`
    then writes the cache and ends `succeeded`, exit 0, in 30 of 30
    runs.
  - A signal during the final Git call of `fetch`, `format`, or `lock`
    is dropped as well (V3-06, PK-CLI-029).
- **V2-03 is closed** for round 2's case and for the digest of another
  project and of another version (real index). A duplicated pin line
  still keeps a false digest out of the check, and `uv build` accepts
  that file (V3-07).
- **OD-100 is closed.** 3,000 racing runs on three interpreters, with
  the ancestor `processkit.toml` renamed, replaced by a directory, a
  FIFO, or a link, or truncated, gave no exit 5. The selected root's own
  `processkit.toml` vanishing gives `succeeded`, exit 0, with no
  diagnostic (V3-05, PK-CLI-008, pre-existing).
- **The new outcomes for linked `processkit.toml`, `processkit.lock`,
  and `.gitignore`** are what PK-STORE-013 and `paths.category`
  require: `storage.symlink-escape`, category validation, exit 1. They
  are documented accurately with three exceptions:
  - The plan says `create` for a path that exists (V3-02).
  - A FIFO lock gives `cli.io-error` (V3-04).
  - Other changed outcomes are not recorded (V3-03).
- **V2-04 is closed** for the wording that round 2 asked for. The
  statements now need the owner's 2026-11-14 decision and this round's
  results (section "Matrix rows").
- **Suites:**
  - unit tests: 1772 passed and 1 skipped on 3.12.11, 1773 passed on
    3.13.5, 1773 passed on 3.14.10 (87 slow tests deselected in each
    run);
  - acceptance: 1827 passed (3.12.11, 49 min under load);
  - `tools/generate.py --check`: clean.

Classification of the requirements for the matrix: see "Matrix rows
whose status should change".

## Closure of the round-2 items

### V2-01 — a read follows a link swapped in after its check

Code read: `adapters/fs_local.py` `_open_file` and `_open_directory`,
plus every call site of `read_bytes`, `read_regular`, and `list_dir`
(`grep -rn` over `src/processkit`).

- Every repository read now passes `root`. These are: the loader (items
  and companions within the content directory, documents within the
  root, and every listing), `processkit.toml`, `processkit.lock` (state
  and digests), the plan digests, the write pipeline, the `migrate`
  sources, the `init` `.gitignore`, and the upstream cache.
- The reads that pass no `root` are these:
  - `apply -f` inputs (V3-01);
  - the operator configuration and the TLS files;
  - the ancestor `processkit.toml` during root selection, which only
    feeds `lenient_content_directory`;
  - `.git/HEAD` and `.git/commondir` of the serving probe, which only
    feed a stamp.
- The walk opens every component relative to its parent with
  `O_NOFOLLOW`. A link is resolved lexically against the components
  that were really opened. `..` above the root and absolute targets
  outside it are refused. The kind comes from `fstat`.

I found no way to make the walk open an object outside the root.

**Deterministic sweep** (`$S/sweep.py`, independent of
`tests/fakes/swap.py`):

- The harness counts every call of `os.open`, `stat`, `lstat`,
  `listdir`, `scandir`, `readlink`, `mkdir`, `replace`, `rename`,
  `unlink`, `rmdir`, and `subprocess.Popen`, whatever path it names.
- Before call N, it replaces the target with a link to a marked copy
  outside the repository, in one of three forms:
  - `link`: an absolute link;
  - `rlink`: a relative `../..` link;
  - `chain`: a link to an in-repository link that points outside;
  - `gone` instead removes the target.

  It puts the target back after `hold` calls, or never.
- It runs the CLI in-process (`processkit.cli.main.main`) once for
  each N from 1 to the number of calls (stride as stated).
- Oracles:
  - after every successful `os.open` or `io.open`, the descriptor's
    `/proc/self/fd` path must not lie in the outside copy;
  - a listing of a descriptor in it;
  - the marker in standard output or standard error;
  - a digest of the outside tree before and after (writes);
  - exit 5, `cli.internal-error`, or a traceback.
- Control: against `$S/pre/src` the same harness reports the round-2
  leak. `get std a` with the item file swapped leaks at call 380 of
  398; with `context/standards` swapped it leaks at calls 375 to 380;
  with the document file swapped it leaks at call 383. Every leak
  opened `OUTSIDE/...` and printed the marker.

| Interpreter | Command and target pairs | Swap modes (hold) | Runs | Problems |
|---|---|---|---|---|
| 3.13.5 | 33 | `link` (none, 1, 3), `rlink`, `chain` (2), `gone`; not every mode for every pair | 80,168 (149 sweeps) | 0 |
| 3.12.11 | 16 | `link` (none, 1); `rlink`, `chain` for `init` | 9,698 (34 sweeps; stride 2, `mcp` 4) | 0 |
| 3.14.10 | 16 | as 3.12 | 9,698 (34 sweeps; as 3.12) | 0 |

Command and target pairs:

- `get` (item: the file, `context/standards`, and `context`;
  Document: the file and `handbook`);
- `get context` (item file, document file), `describe`;
- `validate` (item file, `context/standards`, document file);
- `format --yes` (item file, `context/standards`) with an unformatted
  outside copy;
- `processkit.toml` under `get` and `validate`;
- `processkit.lock` under `get` and `lock --yes`;
- `apply -f DIR --yes` (item file, `context/standards`);
- `create --yes` (`context/standards`);
- `init --yes` (`.gitignore`, in an uninitialized repository);
- `migrate --from v0 --yes` (a v0 work item, `context/workitems`, and
  `context`, on the v0.24 golden corpus);
- inherited items from the upstream cache (`.processkit`,
  `.processkit/upstreams`, `…/v1/blobs`, `…/v1/sources`, under `get`
  and `validate`);
- a Skill (`SKILL.md`, the Skill directory);
- `mcp serve --stdio` in-process: three tool calls to `get` for a
  Document and an item, with the document file, the item file, or
  `context/standards` swapped.

Outcomes across all runs, from the logs `$S/logs/*.log` (`$S/summ.py`):
the most frequent results were exit 0 with no
diagnostic (52,487 runs), `storage.symlink-escape` with exit 1
(15,321), `item-not-found` (12,212 over CLI and MCP),
`cli.upstream-not-fetched` with exit 3 (5,587; cache swapped away),
`migration.*` (11,700), `storage.invalid-content-directory` (1,198),
`cli.plan-stale`, `storage.target-not-committed`,
`storage.write-failed`, `storage.atomic-replace-failed` (each below
360), and `cli.io-error` (8). Every refused read ended with a catalog
code. No run opened a descriptor outside the repository.

**Round 2's racing reproduction** (`$S/read_race.py`, round 2's
script with its `.keep` collision fixed; round 2's directory row had
run only once per interpreter for that reason). The configurations
are round 2's, plus `context`, `handbook`, `describe`, and
`get context --task T --level 1` (where an outside heading would show
in the index). `$S/readraces.sh`, 200 runs per row:

| Target swapped, hold/gap | Command | 3.12 | 3.13 | 3.14 |
|---|---|---|---|---|
| item file, 2/2 ms | `get std a` | 0 of 200 | 0 of 200 | 0 of 200 |
| item file, 0.2/0.2 ms | `get std a` | 0 | 0 | 0 |
| item file, 1/0.5 ms | `get std a` | 0 | 0 | 0 |
| `context/standards`, 2/2 ms | `get std a` | 0 | 0 | 0 |
| `context/standards`, 0.5/0.5 ms | `get std a` | 0 | 0 | 0 |
| `context`, 2/2 ms | `get std a` | 0 | 0 | 0 |
| document file, 2/2 ms | `get doc --section credentials` | 0 | 0 | 0 |
| document file, 0.5/0.5 ms | same | 0 | 0 | 0 |
| `handbook`, 2/2 ms | same | 0 | 0 | 0 |
| item file, 2/2 ms | `describe std a` | 0 | 0 | 0 |
| `handbook`, 2/2 ms | `get context --task T --level 1` | 0 | 0 | 0 |
| document file, 2/2 ms | same | 0 | 0 | 0 |

That is 7,200 runs with 2,068 to 5,431 swaps per row, and 0 leaks.
The outcomes were `item-not-found` (4,049), `succeeded` (2,711), and
`storage.invalid-content-directory` (440, `context` swapped). There
was no exit 5 and no traceback. Round 2 had 1 to 5 leaks per 300
runs in the item and directory rows.

**MCP stdio** (`$S/stdio_race.py`, round 2's script, Document file
swapped, `get` every 10 ms):

| Swap pattern | 3.12.11 | 3.13.5 | 3.14.10 | Leaks |
|---|---|---|---|---|
| continuous replace | 1,800 calls | 1,800 | 1,800 | 0 |
| rename away and back, gap 0.5 ms | 1,500 | 1,500 | 1,500 | 0 |
| rename, gap 50 ms | 1,000 | 1,000 | 1,000 | 0 |

The answers were `working-copy-changing`, the real file, or
`item-not-found`.

The accepted window was observed as stated: refusals show as
`item-not-found`, `storage.symlink-escape`, `migration.unreadable-file`
(warning), or another code. Static links at every path component
(content directory, location directory, item, document directory,
document file, Skill body, `processkit.toml` as an absolute, relative,
or chained link) never yield outside content. Before and after the
correction, a document-source directory that is a link outside is
skipped without a diagnostic. That is not new; see "Observations".

### V2-02 — `fetch` interrupted while listing references

Fixture `$S/fetch`: a local upstream and a downstream with
`[[upstream]]`. A `git` wrapper (`$S/fetch/bin/git`) sleeps 3 s on one
subcommand, and SIGINT or SIGTERM arrives 1.0 s after the start
(`$S/fetchint.py`, `$S/fetchints.sh`). Each cell has 6 runs per
interpreter, alternating the signals.

| Git step slowed | Without lock | With lock | Result, 3.12 / 3.13 / 3.14 |
|---|---|---|---|
| `version` | 6 | 6 | `cli.interrupted`, 130/143 |
| `ls-remote` (round 2's case) | 6 | 6 | `cli.interrupted` + `inheritance.upstream-unreachable` (reason `interrupted`), 130/143, `changes` empty |
| `fetch` | 6 | 6 | as `ls-remote` (one run each on 3.13 and 3.14 under load: `succeeded`, V3-06) |
| `ls-tree`, `cat-file` | 6 each | 6 each | as `ls-remote` |
| `rev-parse` | 6 | 6 | `cli.interrupted`, 130/143 |
| `status` (last Git call) | 6 | 6 | **`succeeded`, exit 0, 36 of 36** (V3-06) |

Under load, start-up took about 1 s. One `ls-remote` run on 3.14 was
therefore killed by the signal before the handlers existed (−15,
documented: FU-03). One `fetch`-step run each on 3.13 and 3.14 ended
`succeeded`, exit 0 (V3-06).

**Signal between Git steps.** A second wrapper (`$S/fetch/bin2/git`)
runs the real Git step and then sends the signal to processkit:
during a 0.3 s pause before it exits (`SIG_WAIT=0.3`), or right before
it exits (`SIG_WAIT=0`). The cache was empty, and `sent=` confirms
that the signal was sent.

| Step after which the signal arrives | Signal sent while Git still runs | Signal sent as Git exits |
|---|---|---|
| `version`, `rev-parse`, `ls-remote`, `fetch` | `cancelled`, 130/143 (3.12, 3.13, 3.14; lock and no lock) | `cancelled`, 130 (10 of 10 each, 3.13) |
| `ls-tree` | `cancelled`, 130/143 | **`succeeded`, exit 0, 5 cache files written: 30 of 30** (10 on 3.13, 10 each on 3.12 and 3.14, SIGINT and SIGTERM) |
| `status` | **`succeeded`, exit 0: 18 of 18** | — |

Round 2's case (the listing) is closed. Round 2's expectation, "fetch
interrupted at any point", is not met. That is V3-06.

### V2-03 — `locked-digests` accepts a digest of another version

`$S/gate.py` calls `gates.locked_digests` on a copy of `uv.lock` and
the two requirement files against the real index
(`https://pypi.org/simple`):

| Change | Result |
|---|---|
| none | pass (459 locked files, 635 requirement digests) |
| `hatchling==1.33.0` digest → the 1.27.0 wheel (round 2) | fails: "a digest of no file of hatchling version 1.33.0" |
| `packaging==26.3` digest → a `hatchling` 1.33.0 file (another pinned project) | fails |
| `pyyaml==6.0.3` digest (tools file) → a `pyyaml` 6.0.2 file | fails |
| duplicate pin: a first `hatchling==1.33.0` line with a false digest, then the real line | **passes** (V3-07) |
| duplicate pin: a first `hatchling==1.27.0` line with its real digest | **passes** |
| duplicate pin: a first `hatchling==1.33.0` line with the 1.27.0 digest | **passes** |

Round 2's case and the cross-version and cross-project cases are
closed. The duplicate is V3-07.

### OD-100 — an ancestor `processkit.toml` during root selection

`$S/od100b.py`, 200 runs per mode and interpreter. Half of the runs
used `validate --root <repo>/context` and half used discovery from
`<repo>/context`.

- Modes:
  - `rename`: away and back, as in round 2;
  - `dir`: replaced by a directory;
  - `fifo`: replaced by a FIFO;
  - `link`: replaced by a link to an outside file;
  - `trunc`: rewritten in place with a prefix.
- The fixture's `processkit.toml` lacks `schema-version`. Without a
  race, every run therefore ends with exit 1
  (`cli.config-version-unsupported`).

Static checks of the ancestor `processkit.toml`: `directory` holding
a number, a list, or `../x`; `content = 5`; invalid UTF-8; and 5,000
nested brackets. Each gives a catalog code (`cli.root-not-found` or
`cli.root-normalized`) and no exit 5.

| Mode | 3.12 exit 0 / 1 / 3 | 3.13 | 3.14 |
|---|---|---|---|
| rename | 35 / 30 / 135 | 40 / 36 / 124 | 37 / 39 / 124 |
| dir | 13 / 9 / 178 | 15 / 13 / 172 | 10 / 9 / 181 |
| fifo | 14 / 13 / 173 | 11 / 16 / 173 | 12 / 9 / 179 |
| link | 23 / 40 / 137 | 35 / 47 / 118 | 38 / 49 / 113 |
| trunc | 0 / 168 / 32 | 0 / 166 / 34 | 0 / 172 / 28 |

- No exit 5, no non-JSON output, and the outside file's marker never
  appeared. OD-100 is closed.
- The 323 runs with exit 0 are V3-05: in each of them, the config was
  never read.

## Findings

### V3-01 — minor — `apply -f` reads an in-repository input via a link

Contract: `repository-storage@v1` PK-STORE-013 ("every path derived
from names or input ... escapes through a symlink ... reject it");
`interfaces.yaml` `paths.category.found_in_repository`: "the file is
not read".

Reproduction (`$S/static`, 3.12, 3.13, and 3.14 alike):

```sh
cd repo                        # tpl: Standard a, committed
mkdir inbox
ln -s /…/outleak.json inbox/leak.json  # a valid Standard "leak"
git add -A && git commit -qm inbox     # outside the repository
processkit apply -f inbox --dry-run -o json
processkit apply -f inbox --yes -o json
```

Observed:

- The dry run ends `succeeded`. Its plan is `create
  context/standards/leak.json`, and `plan.inputs` holds `inbox/leak.json`
  (a repository-relative path) with the digest of the outside file.
- `--yes`, and the interactive run on a pseudo-terminal, are refused
  with `cli.plan-stale` ("inbox/leak.json changed after the plan was
  computed"), exit 4, and write nothing.
- `validate -f inbox/bad.json`, with a link to an outside non-JSON
  file, reports `security.malformed-input` for it.

Before the correction (`$S/pre/src`) the same `--yes` wrote the outside
content into `context/standards/leak.json`, and `get std leak` printed
it.

Impact:

- Nothing is written now.
- The plan and the diagnostics disclose facts about a file outside the
  repository that the processkit user can read: whether it parses, its
  kind and name (the planned path), and its digest. That is content of
  that file. It is narrower than the round-2 leak, but it is not in the
  accepted OD-99 window: the window covers checks by path, not a read
  path that does not walk.
- The refusal names the wrong cause (`cli.plan-stale`, not
  `storage.symlink-escape`). It holds only because the plan re-reads
  the bound input through the rooted walk.

Expected: an `apply -f` or `validate -f` input below the repository
root is read by the walk from the root. A link out of the root is
`storage.symlink-escape` and is not read. Inputs outside the
repository stay OD-60.

### V3-02 — minor — a plan lists `create` for a path that exists

Contract: `repository-storage@v1` `interfaces.yaml`
`writes.precondition.plan_targets`: "create targets do not exist by
definition". The confirmation rule (`writes.overwrite`) and the
committed-target check apply only to `replace` and `delete`.

Reproduction:

- `init --dry-run`, in a Git repository without `processkit.toml`
  whose `.gitignore` is a link to an outside file. The plan is `create
  .gitignore`, then `storage.symlink-escape`, exit 1.
- `apply -f DIR --dry-run`, where `context/standards/a.json` is a
  committed link to an outside file. The plan is `create
  context/standards/a.json`, then `storage.symlink-escape`, exit 1.
- With a link to a file inside the root, the same commands plan
  `replace`.

Before the correction both plans said `replace`, with the digest of the
outside file. That leaked a digest, and the correction rightly removed
it. The run is refused in both cases and nothing is written, so this is
a wrong plan entry, not a write.

Expected: an existing link is planned as `replace` with no outside
digest (or `digest_before` null), or the plan is refused before it is
shown. The CHANGELOG, the release notes, and the troubleshooting row
document `create .gitignore` as observed; they would follow the code.

### V3-03 — minor — changed outcomes that the records do not list

Records: the implementation log section 11 ("No other case without a
race changed"); the release notes ("Two outcomes changed without a
race"); the CHANGELOG.

Observed with `$S/pre/src` against the current code (3.13):

| Case, no race | Before (`bd829a15`) | Now |
|---|---|---|
| `apply` over an item that links outside | plan `replace` with the outside digest, then `storage.symlink-escape` | plan `create`, then `storage.symlink-escape` (V3-02) |
| `apply -f` of an in-repository link to an outside item | writes the outside content, exit 0 | `cli.plan-stale`, exit 4 (V3-01) |
| `processkit.lock` is a FIFO | `cli.internal-error`, exit 5 | `cli.io-error`, exit 3 (V3-04) |

Also, the release-notes sentence for a linked lock says "for the lock
this is the same as an unreadable lock". An unreadable lock (mode 000)
gives `cli.io-error`, category environment, exit 3. A linked lock gives
`storage.symlink-escape`, category validation, exit 1. Only the "lock
is broken" state is the same.

Expected: the records list these changes, and the lock sentence names
the code and exit code.

### V3-04 — minor — a `processkit.lock` that is a FIFO is `cli.io-error`

Contract: PK-STORE-013 and `paths.rejected`: a special file (FIFO,
socket, device) is `storage.special-file`. Found in the repository,
that is category validation, exit 1.

Reproduction: `mkfifo processkit.lock` in the template repository, then
`processkit get std a -o json`. The result is `cli.io-error` ("cannot be
read: NotRegularFile"), category environment, exit 3, on 3.13.

The loader maps `NotRegularFile` to `storage.special-file`;
`inheritance/service.py` `read_lock` does not. Before the correction
this case was exit 5, so the correction improved it. A lock that is a
directory gives `cli.io-error` as well, which is not a special file
under the contract's definition.

### V3-05 — minor — the root's `processkit.toml` vanishing gives `succeeded`

Contract: `cli@v1` PK-CLI-008 ("shall fail for every other command
that requires a repository"), PK-CLI-027 (0 only for success).

Code: `core/operations/context.py` `read_project`. When `lstat` of the
selected root's `processkit.toml` is None, it returns `for_init`, which
is False, and adds no diagnostic. The command then stops without a
diagnostic, and the exit code is 0.

Reproduction:

- **Deterministic** (`$S/atmap.py tpl toml-validate gone none`, 3.13).
  When `processkit.toml` is removed before call 316 to 328 of 336,
  `validate` and `get std a` end with `"outcome": "succeeded"`,
  `"data": null`, no diagnostics, and exit 0. Before call 316 the
  result is `cli.root-not-found`; from call 329 the config is already
  read.
- **Real processes** (`$S/od100b.py`, section OD-100): 323 of 3,000
  runs on three interpreters ended with exit 0 on a configuration that
  is invalid in every steady state.
- **Pre-existing:** `$S/pre/src` gives the same map.

Impact: a CI step `processkit validate` can pass without validating
when a concurrent checkout removes and restores the file. This is in
OD-100's area (a file that vanishes during start-up), but it is not
OD-100's internal error.

Expected: a non-`init` command whose configuration vanished after
root selection fails with `cli.root-not-found` or `cli.io-error`.

### V3-06 — minor — `fetch`, `format`, `lock` drop an unobserved signal

Contract: `cli@v1` PK-CLI-029 ("If the processkit CLI receives SIGINT
or SIGTERM, then it shall stop before it starts another file write,
shall report `cli.interrupted` with outcome `cancelled`"). Round 2
asked for this at any point of `fetch`.

Code:

- `cli/main.py` lines 553–565. A pending signal becomes
  `cli.interrupted` only when the result has no changes, no
  `cancelled` diagnostic, **and `result.plan is None`**. Every planning
  command has a plan, so a signal that no step observed is dropped.
- `core/operations/fetch.py`: after `ls-tree` nothing checks the
  interrupt before the export writes the cache.

Reproduction 1, between Git steps (section V2-02, `$S/fetch/bin2/git`
with `SIG_AFTER=ls-tree SIG_WAIT=0`, empty cache):

- `processkit fetch -o json` writes the blobs and the manifest
  (5 files below `.processkit/upstreams/v1`) after it received the
  signal.
- It ends `succeeded` with no diagnostic and exit 0.
- This held in 30 of 30 runs: SIGINT and SIGTERM, CPython 3.12, 3.13,
  and 3.14.

Reproduction 2, the final Git call: the `git` wrapper sleeps 3 s on
`status` (the last Git call, for the envelope's `revision`), and the
signal arrives 1.2 s after the start (`$S/sigrepo`, 3.13):

| Command | SIGINT | SIGTERM | SIGINT to the process group |
|---|---|---|---|
| `fetch` (no lock and with lock; 3.12, 3.13, 3.14) | exit 0 `succeeded` | exit 0 `succeeded` | — |
| `format --yes` (nothing to format) | exit 0 `succeeded` | exit 0 `succeeded` | exit 0 `succeeded` |
| `lock --yes` (lock current) | exit 0 `succeeded` | exit 0 `succeeded` | exit 0 `succeeded` |
| `validate`, `get std a`, `create std x --yes` | 130 `cancelled` | 143 `cancelled` | 130 `cancelled` |

- `fetch`: 36 of 36 runs in `$S/fetchint-3.1*.log`. The same outcome
  showed up in some runs of the random-delay sweep and in the two
  `fetch`-step runs under load.
- Signals during interpreter start-up end the process by the signal
  (−2, −15, a `KeyboardInterrupt` traceback). That is documented
  (`docs/reference/exit-codes.md`, FU-03/OD-87) and is not counted.

Expected: a run that received SIGINT or SIGTERM reports
`cli.interrupted`, outcome `cancelled`, exit 130 or 143, with the files
it changed in `changes`, and `fetch` writes no cache file after it.

- For reproduction 2 alone, the integration owner could instead state
  the reading "a signal after the last step is no interruption", and
  the exit-code page would document it.
- Reproduction 1 is not covered by such a reading: files are written
  after the signal.
- As built, the outcome differs by command for the same moment.

### V3-07 — minor — `locked-digests` skips the digests of a duplicated pin

Contract: PK-SEC-011 (gate `locked-digests`, "every digest of the
hashed requirement files is compared with the index"; implementation
log section 11: "each digest ... must be the digest of a file of
exactly the pinned project and version").

Code: `tools/release/gates.py` `parse_requirements` keys entries by
name (`entries[normalize(name)] = ...`), so a later line for the same
project replaces an earlier one. `immutable_inputs` and the toolchain
record parse the file the same way.

Reproduction (`$S/gate.py`, real index): put a line
`hatchling==1.33.0 --hash=sha256:000…0` before the real
`hatchling==1.33.0` entry of `tools/release/build-constraints.txt`.

- The gate passes, still counting 635 requirement digests.
- `uv build --require-hashes --build-constraints <that file>` of a
  minimal hatchling project builds a wheel and an sdist (`$S/dupbuild`,
  uv 0.7.22).
- The same false digest without a duplicate fails the build.

Impact: as V2-03. Installs are unaffected, but the committed
constraints file can carry a digest of no file of the pinned version,
and the build record's `buildConstraintsSha256` vouches for it.

Expected: a project pinned twice in one requirements file is a gate
failure, or every line's digests are checked.

### Observations (no finding)

- **Document-source directory as a link outside.** `handbook` as a link
  to an outside directory is skipped silently by `validate`, `get`, and
  `get context`. The outcomes are exit 0 and `item-not-found`. Nothing
  is read. The behaviour is the same before the correction.
- **Item link to a file inside the root but outside the content
  directory** (`fixtures/a.json`) gives `storage.symlink-escape` ("its
  target is outside its root"). The behaviour is unchanged, and the
  acceptance suite (journey repository-storage/J6) passes. The record
  does not say whether the content directory or the repository root is
  "its root".
- **Hard links** are outside PK-STORE-013, which names symbolic links.
  This host has `fs.protected_hardlinks = 1`, so a writer cannot link a
  file that they could not read.
- **Racy migrate outcome.** `migrate` with a v0 source swapped to a
  link ends with exit 0 and `migration.unreadable-file` (warning) for
  that file, and leaves it untouched. That is a defined outcome.

## What was attacked and found clean

- **Rooted reads** (section V2-01). No outside descriptor, no outside
  write, no internal error, and no traceback in 99,564 swept runs and
  7,200 racing runs.
  - Every path component was tried, and directories were swapped for
    links.
  - Links were absolute, relative, and chained through an in-repository
    link.
  - The commands were `get`, `get context`, `describe`, `validate`,
    `format`, `apply`, `create`, `init`, `lock`, `migrate`, the
    upstream cache, Skills, and `mcp serve --stdio`.
- **New outcomes without a race.**
  - **Linked `processkit.toml`** (absolute, relative, chained, to an
    outside file): `storage.symlink-escape`, validation, exit 1. This
    holds for `get`, `get context`, `get doc`, `describe`, `validate`,
    `lock`, `fetch`, `format`, `create`, `apply`, `migrate`, and
    `init`. `mcp serve --stdio` exits 1 with the diagnostic on
    standard error.
  - **Linked lock:** the same outcome for `get`, `validate`, `lock`,
    and `fetch`.
  - **Links inside the root** are read as before. A `.gitignore` linked
    inside the root is refused by `init` with a `replace` plan.
  - **Linked `.gitignore`:** `init` writes nothing, and the outside
    file is unchanged.
  - **Documentation:** this matches the contract's `paths.category`
    and the CHANGELOG, release-notes, and troubleshooting rows, except
    for V3-02 and V3-03.
- **Pattern escapes** for document sources (`../`, absolute, `..` in the
  middle) give `cli.config-invalid-value`. A link to an outside content
  directory gives `storage.invalid-content-directory`.
- **`fetch` interrupts while a Git step runs** (`version`, `ls-remote`,
  `fetch`, `ls-tree`, `cat-file`, and `rev-parse`), with and without
  a lock, on three interpreters: `cli.interrupted`, 130 or 143,
  `changes` empty.
- **`locked-digests`**: another version, another project, and the
  tools file are refused against the real index.

## Records (V2-04)

| Record | Statement | Observed | State |
|---|---|---|---|
| `baseline.md` OD-99 row | correction; remaining window: checks by path, links inside the boundary, the root by path, Git | matches V2-01 above | accurate; the owner accepted it (decision table). V3-01 is outside the window |
| `baseline.md` OD-100, OD-95 rows | corrected, not verified | closed here; V3-05 and V3-06 are new | update with this round |
| `conformance-matrix.md` PK-STORE-013 | corrected (V2-01), not independently verified; window as above | V2-01 closed; V3-01, V3-04 open | change (section "Matrix rows") |
| `conformance-matrix.md` PK-CLI-029 | corrected (V2-02), not independently verified | V2-02 closed; V3-06 open | change |
| release notes, OD-99 paragraph | one-shot CLI output; items and any text with a heading; stdio caught every swap; correction not verified; window open | accurate as history. "Not independently verified" and "open owner decision" are now stale (owner decision of 2026-11-14 and this round) | update |
| release notes, "Two outcomes changed without a race" | `processkit.toml`/lock and `.gitignore` | accurate for those; incomplete (V3-03); the lock sentence is imprecise | correct |
| CHANGELOG, troubleshooting | linked config/lock exit 1; `init` plans `create .gitignore` | observed as written | accurate (see V3-02) |
| `dev-notes/PK1-P8-beta-conformance.md` | corrections "not independently verified"; OD-99 "open, nothing accepted" | stale after this round and the owner's decision | update |

Round 2's V2-04 items are done. The release notes no longer say "read,
and serve", the Documents exposure is stated, and OD-99 was in "Decide
first" until the owner decided it.

## Matrix rows whose status should change

| ID | Matrix now | Correct status | Evidence |
|---|---|---|---|
| PK-STORE-013 | corrected (V2-01), closure not independently verified | partially satisfied: reads and writes under a racing writer verified on Linux (V2-01 closed; accepted OD-99 window); open: `apply -f`/`validate -f` inputs inside the root read through a link (V3-01), FIFO lock code (V3-04); macOS window OD-96 | this report |
| PK-CLI-029 | corrected (V2-02), closure not independently verified | partially satisfied: the listing (V2-02) is closed; a signal as `git ls-tree` ends lets `fetch` write the cache and end `succeeded`, and a signal during the final Git call of `fetch`, `format`, `lock` is dropped (V3-06) | this report |
| PK-CLI-027 | satisfied (OD-100 corrected, not verified) | satisfied for OD-100 (no exit 5 in 3,000 runs); V3-05 recorded (pre-existing false success) | this report |
| PK-CLI-008 | (as now) | add V3-05 (minor) to its evidence; the false success when the root's config vanishes | V3-05 |
| PK-SEC-011 | satisfied (minor V2-03, corrected, not verified) | satisfied with minor V3-07; V2-03 closed | V2-03, V3-07 |
| PK-SEC-004 | satisfied; OD-100 corrected, not verified | satisfied for the PK1-P8 part (OD-100 verified); PK1-P5 qualifier per the PK1-P5 round | OD-100 |

If the owner prefers precedent over the requirement text, there is an
alternative. Round 2 classified the minor V2-03 as "satisfied (minor)",
but the minor V2-02 as "partially satisfied". V3-01 and V3-06 are
behaviour against the requirement text, like V2-02. I classify them the
same way.

## Return to implementation track

In contract terms:

1. **PK-STORE-013, `apply -f`/`validate -f` (V3-01).** An input below
   the repository root is read by the walk from the root. A link out of
   the root is `storage.symlink-escape` and is not read.
2. **Plan entries (V3-02).** An existing path is never planned as
   `create`.
3. **Special lock (V3-04).** A FIFO `processkit.lock` is
   `storage.special-file`.
4. **PK-CLI-008/-027 (V3-05).** A vanished `processkit.toml` after root
   selection is a failure with a diagnostic, never `succeeded`.
5. **PK-CLI-029 (V3-06).** `fetch` interrupted at any point,
   including between Git steps, stops before its next cache write
   and ends `cli.interrupted`. A pending signal is reported for
   planning commands too.
6. **PK-SEC-011 (V3-07).** A duplicated pin fails `locked-digests`.
7. **Records (V3-03).** List the changed outcomes and correct the lock
   sentence.

All seven are minor. None changes a code, category, or exit code of
the contract.

## Test runs

| Run | Command | Result |
|---|---|---|
| Unit, 3.12.11 | `uv run python -m pytest -q tests/unit` (own environment) | 1772 passed, 1 skipped, 87 deselected (206.7 s) |
| Unit, 3.13.5 | same | 1773 passed, 87 deselected (203.2 s) |
| Unit, 3.14.10 | same | 1773 passed, 87 deselected (205.4 s) |
| Acceptance, 3.12.11 | `uv run python -m pytest -q tests/acceptance` | 1827 passed (3.12.11, 49 min under load) |
| Generator | `uv run python tools/generate.py --check` | exit 0, no output |

The unit counts equal the implementation log's. The acceptance suite
ran concurrently with the sweeps, so its duration says nothing about
performance. The release build was not run (artifact evidence exists
for the round).

## Cost

- About 2.5 hours of wall clock in one session, on 8 cores shared
  with the runs.
- About 217 sweep processes (99,564 in-process CLI and MCP runs), 7,200
  racing CLI runs, 12,900 MCP stdio calls, 3,000 OD-100 runs, about
  420 `fetch` signal runs, one acceptance run (49 min), and three
  unit runs (3.5 min each).
- The index was queried for about 60 projects (`gate.py`), and one
  minimal `uv build` was run three times.
- No release build was run. Nothing was committed or pushed, and no
  file of the worktree was changed.
