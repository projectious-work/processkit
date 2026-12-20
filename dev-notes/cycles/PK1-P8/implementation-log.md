# PK1-P8 — implementation log, WP8-05 and WP8-06

Track: implementation agent B (product code), branch
`feat/pk1-p8-hardening`, started at `58ae4886`. Governing records:
`plan.md` sections 2 (WP8-05, WP8-06), 4, and 5, as amended by
`plan-amendments.md` (F11) and `plan-review.md` (findings 11 and 18).

This track did not read, list, or run `tests/acceptance`, and did not
change `spec/`, `.standards/`, `tests/golden`, `roadmap.yaml`,
`pyproject.toml`, `tools/release/`, `src/processkit/server`,
`core/access`, or the tests of the PK1-P5 track.

Bottom line:

1. Done: FU-01, FU-04 (`https` and an authenticated source), FU-10,
   FU-13 (H-S), the real-signal test of PK-CLI-029, fixtures for every
   published schema, H-04 (local principal), H-05, H-08, the changelog
   line, and the wording of earlier records.
2. Documented, not changed: FU-03.
3. Not done, with reason and owner: FU-02, FU-07, FU-11, the `fsck`
   code, H-03, the TITLE column of `get roles`, H-04 on the shared
   server.

## 1. Gates

Run after each group and at the end (`36859876`):

| Gate | Result |
|---|---|
| `uv run pytest -q` | 1488 passed, 1 skipped (start: 1331 passed, 1 skipped) |
| `uv run python tools/generate.py --check` | exit 0 |
| `uv run ruff check src tools tests/unit tests/fakes` | clean |
| `uv run ruff format --check src tools tests/unit tests/fakes` | clean |
| `uv lock --check` | clean |

The skipped test is `tests/unit/server/test_tls.py:282`, "needs Python
3.13 (R-03)"; the environment runs CPython 3.12.11.

## 2. Items done

Each item is one commit with its test. The test was written first and
seen to fail before the change for FU-01, FU-10, the fixtures, FU-03,
H-08, H-05, and H-S. For H-04 the test file was written before the
module, but both were first run together. Where the item is evidence
only (real signals, FU-04), no product code changed and the test passed
at once, which is the finding.

| Item | Source | Commit | What changed | Test |
|---|---|---|---|---|
| FU-01 | PK1-P2 `verification-closure.md`, "Residual risk" | `ced0a67e` | The file-system port takes the repository root on `make_dirs`, `write_atomic`, `remove_file`, `remove_dir`. The local adapter opens the root and every component below it relative to the descriptor of its parent, without following a link. The write pipeline names the root on every call | `tests/unit/adapters/test_adapters.py` (`test_fu01_*`, real directory tree), `tests/unit/writes/test_pipeline.py` (`test_fu01_*`), `tests/unit/cli/test_main.py::test_fu01_an_ancestor_swapped_at_the_write_is_not_followed` (the reproduction: before the change the file landed in the outside directory) |
| FU-10 (R-02) | PK1-P7 `verification-2.md` R-02; plan amendments "Owned follow-up" | `b01d0c07` | With `--dry-run=client` an unmerged index entry is `storage.target-not-committed` at severity `warning`, the analysis and the plan are reported, exit code 0. A real run and `--dry-run=server` refuse as before (exit 4). The Git adapter hands over the index listing with the unmerged path. Two messages: an unmerged file is no longer called "the target"; a tracked file that is no regular file is no longer "not a regular file or directory" | `tests/unit/operations/test_migrate.py` (`test_fu10_*`), `tests/unit/cli/test_migrate_cli.py::test_fu10_a_merge_conflict_in_a_history_file` (real merge conflict, R-02's reproduction), `tests/unit/adapters/test_adapters.py::test_tracked_fails_closed_on_an_unmerged_entry`, `tests/unit/kernel/test_kernel.py::test_a_variant_changes_only_the_message_and_the_fix` |
| PK-CLI-029, real signals (review finding 18, second item) | PK1-P2 implementation log, "Not satisfied or only in part" | `52cbcb87` | No product code. A child process runs the real entry point, writes the first of three files, and receives SIGINT or SIGTERM from the operating system | `tests/unit/cli/test_real_signals.py`: exit 130 and 143, outcome `cancelled`, `cli.interrupted`, `changes` holds exactly the written file, the other two targets are absent; seven repeated runs, no flake |
| PK-TEST-001 fixtures | PK1-P2 implementation log, "Not satisfied or only in part" | `f6d534d5` | `tools/gen/fixtures.py` derives a valid and an invalid fixture from a schema; `tools/generate.py` writes them to `fixtures/generated/` for every published schema without reviewed or discriminator fixtures (66 generated concept and fragment schemas, 16 frozen schemas of later phases) and for each definition of the two schemas that hold only definitions (`content-common`, `tool-inputs`). The drift check covers the tree. Reviewed fixtures were added for two access-control schemas whose conditions the deriver cannot follow | `tests/unit/generator/test_schema_fixtures.py`: each of the 137 published schemas has a valid and an invalid fixture; every derived fixture is checked with the product's validator; a stray or changed file is drift |
| FU-03 (documented) | PK1-P3 `verification-2.md` R2-02 | `831f5b13` | No product code. `docs/reference/exit-codes.md` and `docs/reference/mcp-server.md` (both generated) state the start-up window | `tests/unit/generator/test_generate.py::test_the_reference_states_the_signal_window_at_start_up`. Measured: signals 0, 20, and 50 ms after the start end the process with status -2 or -15; SIGINT at 20 ms and later prints a traceback |
| H-08 (F-08) | PK1-P6 dev note, F-08 | `d2753b19` | `validate` and `format`: when TYPE and NAME read like a path, the fix of `content-kinds.unknown-kind` names `-f PATH` | `tests/unit/operations/test_hardening_texts.py` (`test_h08_*`) |
| H-05 (F-05) | PK1-P6 dev note, F-05 | `a0e9fc10` | `create` of a release kind without a template: the fix of `content-kinds.no-template` names the file to write, the `apiVersion`, and the members the kind's published schema requires | same file (`test_h05_*`), for Role, Container, Binding, OntologyExtension |
| H-04 (F-04, message half) | PK1-P6 dev note, F-04; plan review finding 11 | `6b32ecc8` | The message of a generic schema violation adds the fixed set its keyword states (`enum`, `const`, `not`, `oneOf`, `anyOf` over `required`). Local principal only; see section 4 | `tests/unit/validation/test_schema_hints.py` |
| H-S (FU-13) | PK1-P2 dev note, "Interim, non-contract values"; baseline N-12 | `d087ca3c` | Removed `core/operations/unavailable.py`, `Command.later_phase` and its branch, the release-data key `laterPhaseCommands`, the catalog code `cli.command-unavailable` and its row in `docs/reference/diagnostics.md` | `tests/unit/conformance/test_conformance.py::test_no_later_phase_stub_mechanism_is_left`; see section 5 |
| Changelog line | task D | `651d9591` | The entry for PK1-P1 and PK1-P2 no longer says that commands of later phases report that they are not available | — |
| "Owner decision" wording | plan review finding 6, rows 3, 7, 9; plan amendments, "Owner-decision list" | `90440b34` | Five records reworded; four end with a correction note. See section 6 | — |
| FU-04 (`https`, authenticated source) | PK1-P4 plan amendments, "Open evidence gaps, owned by PK1-P8" | `36859876` | No product code. `tests/fakes/githttps.py`: `git http-backend` behind a TLS listener on 127.0.0.1 with a certificate of the test authority | `tests/unit/adapters/test_git_fetch_https.py` (three tests), `tests/unit/cli/test_lock_fetch.py::test_fu04_fetch_and_lock_from_an_https_upstream` |

### Notes on single items

FU-01. Codes are unchanged. A link that the write meets is
`storage.write-failed`, as it already was for the destination
directory. A link met while a directory is created was followed before
and then reported by the check after it as `storage.symlink-escape`;
the walk now fails first, and the pipeline reports the same code
through the same check. The root itself is trusted and may be reached
through a link. The four signature lines of the read-only wrappers
(`core/inheritance/tree.py`, `core/serving/snapshot.py`,
`core/writes/overlay.py`) changed with the port.

FU-10. The catalog gained variants: another `message`, and optionally
another `fix`, for one code. Code, severity, category, scope, pointer,
and next action have one value per code; the kernel test checks this
for every variant. The unmerged variant keeps the fix that PK-CLI-036
names (commit or stash). A conflicted file that the plan also deletes
is reported once. When the index listing cannot be completed, the run
is refused in every mode, as before.

Fixtures. `fixtures/generated/` is a new directory in the source tree,
not in the package: no file under `src/processkit/_data` changed with
it. The release build (WP8-01) decides whether the source distribution
carries it.

FU-04. The fixed Git environment of `fetch` passes `GIT_SSL_CAINFO`
on, so a test authority can be trusted; the condition under which the
plan would have moved the item to the host does not apply. With a
credential helper in the user's own Git configuration the
authenticated source is fetched, and neither the environment that
processkit gives Git nor its debug output holds the password
(PK-INH-034, PK-SEC-028). This is also the credential-helper test the
PK1-P4 log listed as not done. `ssh` and a real remote stay with the
host handover.

## 3. Items not done

| Item | Source | Reason | Owner |
|---|---|---|---|
| FU-02, PK-CLI-012 second half | PK1-P2 `verification-2.md` R-03 | Not contract-neutral. PK-CLI-012 binds every input; the plan schema describes `inputs[].path` as repository-relative. A source outside the repository cannot satisfy both. Reading recorded: `apply -f` binds such a source by its absolute path, and the plan stays structurally valid. Each correction (drop it, a `../` path, another member) changes `plan.inputs` | Product owner, OD-60; `cli@v2` |
| FU-11 (R-03) | PK1-P7 `verification-2.md` R-03 | Does not follow from PK-CLI-013. That requirement refuses "and shall write no file", and PK-CLI-035 places the check before the first write. A `SKILL.md` that changes after the last write cannot be refused without written files; `cli.plan-stale` with non-empty `changes` is the open question OD-11. Nothing is lost | Product owner (accept as is, or `cli@v2`); stated in the migration guide (WP8-07) |
| `fsck` during `fetch` (review finding 18, first item) | PK1-P4 implementation log, F-16 fourth item | The contract names no such code. `inheritance@v1` `errors` gives `fetch` three codes: `upstream-unreachable`, `upstream-missing`, `digest-mismatch` (locked digest only). Another code or another use of `digest-mismatch` is an observable change | Product owner; `inheritance@v2` |
| FU-07 | PK1-P5 implementation log | Needs `tests/unit/server`, which the PK1-P5 track owns until E0 | This track, after E0 |
| H-03 (F-03) | plan review finding 11 | Not a text change: the code for a well-formed reference of a kind the field does not allow is in question (M-08) | Verifier, then product owner |
| H-04 for a remote principal | plan review finding 11 | Needs the differential non-disclosure oracle of the PK1-P5 suite | This track, after E0 |
| TITLE column of `get roles` | PK1-P6 dev note, smaller observations | The frozen Role schema has no `title` member (`spec`: `responsibilities`, `capabilities`, `access`). Filling the column would invent a value | None; stated in the guide (WP8-07) |
| FU-03 as a code change | PK1-P3 `verification-2.md` R2-02 | Documented only, by instruction. Handlers cannot exist before the interpreter runs; the remaining window after that is import time | Product owner, if a change is wanted |

Not in this track's scope and unchanged: FU-05, FU-15 (WP8-03); FU-06,
FU-08, FU-14, FU-18, FU-19 (WP8-08, WP8-02); FU-09 (E0); FU-12, FU-16
(WP8-07); FU-20 and the folded PK-MCP-040 item (known issues, WP8-04);
the two PK1-P5 evidence items of review finding 18 (after E0).

## 4. H-04: what is shown to whom

The words are computed by `core/validation/hints.py` from two inputs
only: the `constraint` member of the diagnostic and the schema store of
the release.

- The offending value is never an input (PK-SEC-022).
- A schema that an OntologyExtension contributes is not in the store
  of the release; for it no words are produced. A test builds such a
  schema and checks both sides.
- The words are bounded at 180 characters; a test walks every `enum`,
  `const`, `not`, `oneOf`, and `anyOf` of every published schema and
  checks the size of the resulting diagnostic.
- `constraint`, code, pointer, and every other member are unchanged.

They are added in `operations/common.result` when the request is not
remote: the CLI and a stdio session, which act for the `local`
principal. The two surfaces therefore still return equal diagnostics
for equal calls. A remote principal gets the message as before; a test
pins that. Extending it to the shared server is recorded as "after
E0". Diagnostics that a result carries inside `data` are not touched.

## 5. H-S: the three checks and the evidence

1. No frozen contract names the mechanism:
   `grep -rn "command-unavailable\|laterPhaseCommands" spec/` exits 1.
   The new unit test repeats the search on every run.
2. No command reported the code: `laterPhaseCommands` was `{}` and no
   command had `later_phase` set.
3. The search of `tests/acceptance` is the integration owner's.

Evidence, taken before and after the removal in one working tree:

- `--help` and `-h` of the program and of all 19 commands, and the
  short help of five usage errors: byte-identical, sha256
  `08f14e16016452813bf4d7b59232cf39053904047500694e554c9162b97efa96`
  for both dumps (32 244 bytes).
- Generated reference pages: only `diagnostics.md` differs, by the
  removed row. There is no generated CLI reference yet (WP8-07).
- `src/processkit/_data/release.json`: one removed key.
- `tools/generate.py --check`: exit 0.

## 6. Records reworded

A choice of the integration owner is an interim reading or a
provisional default until the product owner answers.

| File | Was | Is |
|---|---|---|
| `cycles/PK1-P7/verification-2.md` | "(owner decision)", "The owner accepted over-blocking", "closed, owner decision", "follows the owner decision", "The owner decision on the code stands" | interim reading of the integration owner; OD-47 and OD-05 named |
| `cycles/PK1-P7/implementation-log.md` | "Owner decision on the tension recorded under WP7-02" | interim reading of the integration owner; OD-11 |
| `cycles/PK1-P7/verification-1.md` | "recorded as an owner decision (WP7-02)" | recorded as an interim reading; OD-11 |
| `cycles/PK1-P4/verification-2.md` | "the integration owner's decisions for this round" | the integration owner's interim readings; OD-61 |
| `PK1-P3-mcp-context-serving.md` | "Owner decisions recorded in" (under "Remaining") | "Open owner decisions, recorded in" |

Checked and left: the phrases that name a real owner decision (#212,
#213 in the ADRs and the frozen specifications) and those that already
say "pending", "open", or "awaits".

## 7. Proof that the contract did not move

- `git diff 58ae4886..HEAD` is empty for `spec/`, `.standards/`,
  `tests/golden`, `tests/acceptance`, `roadmap.yaml`, `pyproject.toml`,
  `uv.lock`, `src/processkit/server`, `src/processkit/core/access`,
  and for the packaged schemas, templates, kind table, configuration
  keys, MCP tool manifest, and ontology registry under
  `src/processkit/_data`.
- Catalog, compared by script against `58ae4886`: no code added; one
  removed (`cli.command-unavailable`); no code changed any member of
  its own. Four codes gained `variants`, which hold `message` or `fix`
  only.
- Each changed text has a test that builds the plain diagnostic of the
  code and compares every member except `message` and `fix`.
- Exit codes and outcomes: unchanged for every case that existed. Two
  cases changed on purpose, each towards the requirement: a client dry
  run with an unmerged index now ends with a warning (PK-CLI-036), and
  a write through a swapped ancestor now fails (PK-STORE-013).
- The six golden corpora still reproduce through the CLI
  (`tests/unit/cli/test_migrate_cli.py::test_corpus_conformance`).

## 8. For the integration owner

1. Search `tests/acceptance` for `command-unavailable` before the
   merge (H-S, check 3).
2. Acceptance tests that pin a message or fix text of the four codes
   with variants, or "keyword enum" as the whole reason, would fail;
   texts are no contract (`cli@v1` `diagnostic.text_form`).
3. An acceptance test that expects exit 4 for `migrate --from v0
   --dry-run` with an unmerged index would fail; PK-CLI-036 requires
   the warning.
4. `operations/common.py` gained three lines and one import. The
   PK1-P5 track edits that file; a conflict would be textual only.
5. `fixtures/generated/` is new; agent A's source-distribution list
   does not know it yet.

## 9. Corrections after verification round 1

Source: `verification-1.md`, sections "Findings" and "Return to
implementation track". Branch `feat/pk1-p8-hardening`, started at
`b4d61ef4`. Each finding is one commit with its tests; the tests were
written first and seen to fail on the code before the change. This
track did not read, list, or run `tests/acceptance`, and changed
nothing under `spec/`, `.standards/`, `tests/golden`, `roadmap.yaml`,
`pyproject.toml`, or `uv.lock`.

| Finding | Commit | Result |
|---|---|---|
| V1-01 (major) | `763c17bb`, `1d0a9298` (test only) | fixed on Linux; a window remains on platforms without descriptor paths (below) |
| V1-06 (minor) | `71313b43`, `9925bfd1` | fixed; two causes |
| V1-07 (minor) | `4002c5d3` | fixed |
| V1-08 (minor) | `19d8a6e4` | fixed |
| V1-09 (minor) | `7270a398` | fixed for the full build; `--check-only` does not run the new gate (below) |

### Gates

Run after each commit; totals of `uv run pytest -q`:

| After | Passed | Skipped |
|---|---|---|
| start (`b4d61ef4`) | 1694 | 1 |
| V1-01 | 1701 | 1 |
| V1-06 | 1713 | 1 |
| V1-07 | 1718 | 1 |
| V1-08 | 1722 | 1 |
| V1-09 | 1732 | 1 |
| V1-06, second cause | 1735 | 1 |

`uv run python tools/generate.py --check`, `ruff check` and `ruff
format --check` on `src tools tests/unit tests/fakes`, and `uv lock
--check` were clean after each commit. `uv run pytest -q -m slow
tests/unit` at the end (`1d0a9298`): 60 passed in 447 seconds (10
before this track's tests and the two new groups of release tests).

The first run at `b4d61ef4`, before any change, had 7 failures in
`tests/unit/server/test_serve_process.py`; the file passed alone and
in every later full run. Not caused by this track; the cause was not
looked for.

### V1-01: `fetch` writes through a swapped ancestor

Source: `verification-1.md` V1-01; PK-STORE-013; FU-01.

Change (`adapters/git_fetch.py`):

1. The cache layout (`.processkit/upstreams/v1/tmp`), the private
   directory `git-<random>` (mode 0700), `hooks`, `work`, `repo.git`,
   and every output file are created and opened relative to the
   descriptor of their parent, starting at a descriptor of the root,
   with `O_NOFOLLOW`. No path below the root is used by processkit.
2. `git init` is no longer called. It resolves its directory to a
   real path and creates everything by that path (measured: with the
   real path made unusable, `git --git-dir=/proc/<pid>/fd/<n> init`
   fails with "Invalid path"). processkit writes `HEAD`, `config`,
   `objects/{info,pack}`, and `refs/{heads,tags}` itself, the same
   files `git init --bare --template=` writes, for both object
   formats.
3. Git gets `--git-dir`, `core.hooksPath`, and its working directory
   as `/proc/<pid of processkit>/fd/<n>`. A test makes `.processkit`
   unsearchable while each Git process runs: listing, fetch, and
   export still succeed, so Git creates nothing by the real path
   there. The fallback fetch (all branches and tags) starts
   `git rev-list --all`, which resolves the real path and fails
   when it is unusable; that command reads only.
4. Without such paths (no `/proc`, or one that does not lead to the
   directory) the child changes to the opened Git directory with
   `fchdir` and names it `.`, hooks `../hooks`.
5. Before and after every Git process the path from the root to the
   private directory is walked again by descriptor; if it is not the
   opened directory, the upstream fails.
6. Every operating-system error of the private directory is
   `inheritance.upstream-unreachable` with reason `cache-directory`,
   the code and reason of the existing linked-cache case.

Remaining window, stated in `docs/reference/inheritance.md`:

- Platforms without descriptor paths (macOS): Git turns `.` into the
  absolute path of its working directory at its start and writes its
  lock files (`shallow.lock`, reference locks) by that path. A
  component that becomes a link after that moment and while that Git
  process runs can redirect those writes, if the directories of the
  path exist behind the link. The check of item 5 then fails the run
  afterwards; it does not prevent the write. Not tested on macOS;
  the fallback is tested on Linux by forcing it.
- Both ways: a writer who renames the private directory itself, or
  who may write inside it, moves or changes what is in it. Mode 0700
  keeps other users out; the same user can write outside the
  repository without processkit.
- Reads of the cache (`lock`, serving) check the directories with
  `lstat` and then read by path. Not a write; blob content is
  verified by digest. Unchanged.

Tests:

- `tests/unit/adapters/test_git_fetch_pinned.py`: the ancestor
  (`.processkit`, `.processkit/upstreams`, `.processkit/upstreams/v1`)
  becomes a link to a mirror outside the repository, or disappears,
  before each file-system call and each start of Git in turn
  (`tests/fakes/swap.py`). Default run: three combinations, every
  third or seventh call. Marked `slow`: every second call (about 320
  calls per run), 3 ancestors, link and removal, both ways of
  pinning. Run once with every call for all twelve combinations
  while the change was made: no escape.
- `tests/unit/cli/test_fetch_race.py` (`slow`): the race of
  `repro/race.py` with real `processkit fetch` processes and a
  swapping process, 60 runs per ancestor.
- `tests/unit/adapters/test_git_fetch.py`: the command table without
  `init`; Git directory, hooks path, and working directory resolve
  into the private directory.

Evidence:

| Run | Before | After |
|---|---|---|
| `repro/race.py`, `.processkit`, `GAP=0.03 HOLD=0.003`, 120 runs | 11 escapes, 15 internal errors (this track's rerun; the verifier: 10 escapes) | 0 escapes, 0 internal errors |
| the same, `.processkit/upstreams`, 120 runs | verifier: 8 escapes | 0, 0 |
| the same, `.processkit`, `GAP=0.004 HOLD=0.004`, 150 runs | verifier: 6 escapes | 0, 0 |
| stress test, 2 × 60 runs per execution | escapes in both ancestors (5 runs of 120) | 0 escapes in 480 runs (4 executions) |
| private directories left under `tmp/` | 313 after the reruns | 0 |

The generated page `docs/reference/inheritance.md` changed and was
regenerated with `tools/generate.py`: the row "private repository"
(`init ...`) is gone, the section "Private directory" is new.

### V1-06: internal error under a racing swap

Source: `verification-1.md` V1-06; PK-CLI-027; PK-SEC-004.

Cause outside `fetch`: `os.path.realpath` reads a link after it
tested for one. When the racing writer has turned the link back into
a directory (`EINVAL`) or removed it (`ENOENT`) in between, the error
left `LocalFileSystem.real_path`, whose callers expect no error
(`operations/context.py`, content directory). Found by replaying the
command with the directory swapped at call n and put back at call
n + 1, for every n.

Change, first cause: `real_path` resolves again, up to eight times,
and never raises; a path that still cannot be resolved resolves to `/`, which
is inside no repository, so each caller reports what it reports for
a path outside (`storage.invalid-content-directory`,
`storage.symlink-escape`, `storage.not-a-working-copy`,
`cli.root-not-found`). No new code. The `fetch` half is item 6 of
V1-01.

Second cause, found by the `slow` sweep of `migrate` and not in the
verification report: `build_plan` raised `ValueError` ("delete of a
path that is no file") when a v0 source that `migrate` had read was
gone, or no regular file any more, when the plan was built; the CLI
reported it as `cli.internal-error` (`ValueError`). With `context`
removed for good this happened at 342 of the 494 calls of the run.
Change (`core/writes/plan.py`): a delete whose path the caller read
and bound with its digest (`known`) is planned with that digest also
when the file is gone; the pipeline then refuses the run with the
codes it already has for such a target (`cli.plan-stale`,
`storage.target-not-committed`, `storage.symlink-escape` for a
link) and changes nothing. A delete of a path that was never read and
is no file stays a defect of the caller (`ValueError`), as the
existing test requires.

Tests: `tests/unit/cli/test_racing_swap.py` runs `create`, `apply`,
`format`, `migrate`, `lock`, and `fetch` through the real entry
point with `context` or `.processkit` replaced by a link, or removed,
before a file-system call, optionally put back one to three calls
later. Per run: nothing new behind the link, exit code not 5, no
`cli.internal-error`, only codes of `storage.*`, `inheritance.*`,
`migration.*`, `content-kinds.*`, `ontology.*`, `cli.plan-stale`,
`cli.io-error`, `cli.upstream-not-fetched`. Default run: 10 sweeps
with a stride; `slow`: every call (`migrate` every eleventh, `fetch`
every fifth), 8 cases, link and removal, kept or put back one call
later. Run once while the change was made, every call: `create`,
`apply`, `format`, `lock` (kept, and put back after 1, 2, 3, 5,
and 9 calls), `migrate` (494 calls; kept, and put back after 1 and
3), `fetch` (481 and 479 calls for the two ancestors; kept, and put
back after 1), each with
the link and with the removal. After both changes: no internal
error. `tests/unit/writes/test_pipeline_delete.py` holds the unit
test of the planner.
`tests/unit/adapters/test_adapters.py` holds the unit test of
`real_path`.

Evidence: `repro/race.py`, `create`, ancestor `context`, 750 runs:
0 internal errors (the verifier: 2 of 750); outcomes
`storage.invalid-content-directory` 373, `storage.symlink-escape`
264, `succeeded` 62, `cli.plan-stale` 32, `cli.plan-stale` with
`storage.symlink-escape` 18, `storage.write-failed` 1.
`fetch`: 0 of 390 (before: 15 of 120).

### V1-07: `fetch` leaves private directories behind

Source: `verification-1.md` V1-07.

Change: the run empties its private directory through the descriptor
it holds and removes it relative to the descriptor of `tmp`
(`_Run.close`), on every exit: success, failure, time limit,
interrupt, and an error raised by the consumer of the export. No link
is followed: a link put in place of the directory stays, and its
target is not touched. A process that is killed removes nothing.
Therefore each private directory of `tmp` (`git-*` and `stage-*`) is
locked with `flock` while its run lives, and `FsUpstreamCache.clean`,
which `fetch` calls at its start, removes every directory that is
older than 60 seconds and whose lock is free, besides every entry
older than one hour as before. A directory of a live run is never
removed by the new rule; the 60 seconds cover the moment between
creating a directory and locking it. Where `flock` is not available,
only the one-hour rule applies.

Tests: `test_git_fetch_pinned.py` (`test_v107_*`: every exit, a
renamed cache, a link in place of the directory, a killed and a live
run); `test_fetch_race.py`: SIGINT and SIGTERM delivered to a real
`processkit fetch` while Git runs.

### V1-08: `spec-freeze` trusts the manifest it checks

Source: `verification-1.md` V1-08; PK-ARCH-013.

Change (`tools/release/gates.py`): besides the digest files, the gate
compares every frozen version directory with the tree of its tag
`spec/<slug>/v<N>`: each file by its Git blob ID, files that only one
side has included. A version counts as frozen when it has a
`FREEZE.sha256` or a tag, so dropping the digest file does not leave
the gate. A missing tag fails the gate with the reason and `git fetch
--tags`. The evidence gains `tags` (version to tagged commit). On
this repository: 9 versions, 100 files, pass.

Not covered: a tag that is moved in the local repository. Tags are
the freeze record; who can move them can refreeze.

Tests: `tests/unit/release/test_release_gates.py` (`test_v108_*`);
`tests/unit/release/test_release_build.py` (`slow`): the attack of
`attack.sh` builds nothing, a checkout without the tags builds
nothing.

### V1-09: a false digest in `uv.lock` passes

Source: `verification-1.md` V1-09; PK-SEC-011; PK-SEC-031.

Measured first: the build and the artifact environments already
install with `--require-hashes`, and `uv` rejects a package whose
digests are all false, also when they come from the constraints file
and the file is in its cache. The verifier's false digest passed
because it belongs to a source distribution that no environment
installs. Installing cannot check those digests; downloading every
locked file (459 files, about 830 MB) is not reasonable for a build.

Change: new gate `locked-digests` (`gates.locked_digests`). It asks
the index of the lock (`https://pypi.org/simple`, JSON form of the
simple repository API) for the SHA-256 of every file it lists, and
compares every file of `uv.lock` by name, and every digest of
`tools/release/build-constraints.txt` and
`tools/release/tools-requirements.txt`. A differing digest, a file
the index does not list, and an index that cannot be read each fail
the gate. It runs in the full build after the source gates and
before anything is built, so a false digest reaches no bill of
materials and no export. On this repository: 459 locked files, 635
requirement digests, 83 projects, about 4 seconds, pass.

`--check-only` does not run it: that mode is documented as source
gates only and works without the index. `docs/release-build.md`
needs a row for the gate and a new text for `spec-freeze`; that file
is not this track's.

Tests: `test_release_gates.py` (`test_v109_*`, a tampered copy of the
lock against a fake index); `test_release_build.py` (`slow`): the
verifier's change of the `pyyaml` source distribution digest fails
`locked-digests` and builds nothing; a constraints file with false
digests of an installed package creates no environment.

### Observed, not changed

`processkit fetch` in a repository without a lock, interrupted by
SIGINT or SIGTERM while Git lists the references of its only
upstream, ends with `inheritance.upstream-unreachable` (reason
`interrupted`), outcome `failed`, exit 3, not with `cli.interrupted`
and 130 or 143. Same with the wheel of `c147aa87`. With a lock the
run is `cancelled`. `core/operations/fetch.py` looks for an interrupt
only at the start of an upstream and of a commit. The correction
changes an exit code and is not part of these findings (PK-CLI-029).

### Proof that the contract did not move

- `git diff b4d61ef4..HEAD` is empty for `spec/`, `.standards/`,
  `tests/golden`, `tests/acceptance`, `roadmap.yaml`,
  `pyproject.toml`, `uv.lock`, `ontology/`, and `src/processkit/_data`.
- Changed product files: `adapters/git_fetch.py`,
  `adapters/upstream_cache_fs.py`, `adapters/fs_local.py`, one
  condition of `core/writes/plan.py`, and documentation lines of
  `core/ports.py`. No operation, catalog, schema, or renderer
  changed; no code was added or removed.
- Nine `fetch` cases without a race (success, text output, both dry
  runs, a linked cache, a file in place of a cache directory, a
  linked `tmp`, an absent source, a missing ref) give byte-identical
  standard output, standard error, exit code, and file tree with the
  wheel of `c147aa87` and with this branch.
- Existing unit tests changed: the command table of the fetch adapter
  (`test_git_fetch.py`), the reference page test, and the fixture of
  the release gates (a freeze tag). Every other existing test passes
  unchanged.
- A racing swap that ended with `cli.internal-error` (exit 5) now
  ends with the code of the non-racing case; these are the only
  outcomes that changed, and the change is the finding.
- The build record gains the gate `locked-digests` and the member
  `tags` in the evidence of `spec-freeze`. The record is no frozen
  contract (`tools/release`).
- Generated pages: only `docs/reference/inheritance.md` differs.

### For the integration owner

1. An acceptance test that pins the Git command table of `fetch`
   would fail: there is no `init` call, and `--git-dir`,
   `core.hooksPath`, and the working directory are descriptor paths.
2. `docs/release-build.md`: add `locked-digests`, reword
   `spec-freeze` (tags). `docs/guide/security.md` may name the new
   containment of the private directory.
3. A release build now needs the freeze tags in the repository it
   builds from (`git fetch --tags`) and the package index for the
   full build.

## 10. V1-06 on CPython 3.13 and 3.14

Source: the final-candidate runs. The unit test of `real_path`
(`test_v106_real_path_survives_a_component_that_changes`) failed from
source on CPython 3.13.5 and 3.14.10 and passed on 3.12.11. Branch
`feat/pk1-p8-hardening`, started at `28be975f`; commit `9f0160fd`.

### Cause

Confirmed, with one addition. `os.path.realpath` (not strict) gives
the same answers on the three interpreters for a tree that does not
change: a missing component, a dangling link, a link to itself, a
component whose directory cannot be searched (measured, ten cases).
It differs in one case: a component that `lstat` reports as a link
and that `readlink` then cannot read. 3.12.11 raises (`ENOENT`,
`EINVAL`, and `EACCES` alike); 3.13.5 and 3.14.10 answer the path
with the link left in it, as if the link were a directory or file of
that name. The V1-06 correction of section 9 retried on the
exception, so on 3.13 and 3.14 it never retried and never answered
`/`.

The addition: on 3.13 and 3.14 this was not only a missing retry. A
link in the content directory that leads to a file outside the
repository, examined while its target could not be read, was taken
for a file inside the content directory; `check_file` then followed
it with `stat`, found a regular file, and the file outside was read
and served as an item. `validate` reported nothing. This needs a
writer who replaces the link at that moment and puts it back; it is
a read, not a write. Reproduced by the new test, which fails on 3.13
before the change and passes on 3.12.

### Change

`adapters/fs_local.py`: `real_path` no longer calls
`os.path.realpath`. `_resolve` walks the path component by component
with `lstat` and `readlink`:

- a link whose target cannot be read, a path with a NUL, and links
  nested deeper than can be followed raise inside the adapter; the
  resolution starts again, eight times at most, and then answers `/`,
  which is inside no repository;
- a component that does not exist or cannot be examined stays as it
  is named, with what follows it; a link that leads back to itself
  stays in the answer, unresolved. These are the answers of all three
  interpreters, kept on purpose: answering `/` for them changes the
  code and exit code of cases without a race (a content directory
  that is a link to itself: `storage.symlink-escape`, exit 1, would
  become `storage.invalid-content-directory`, exit 2; an item that is
  such a link: `storage.special-file` would become
  `storage.symlink-escape`). Each caller examines the answer again
  and refuses the link; a test pins every such case.

No code, category, exit code, or result shape changed on 3.12. On
3.13 and 3.14 the racing cases now end as on 3.12.

### Call sites

Every use of `os.path.realpath`, `Path.resolve`, `os.readlink`, and
`os.path.abspath` under `src/processkit` and `tools`:

| Place | Call | On 3.12, 3.13, 3.14 |
|---|---|---|
| `adapters/fs_local.py` `real_path` | was `os.path.realpath`; now `_resolve` (`os.lstat`, `os.readlink`) | identical by construction; before: differed for a link that cannot be read |
| `adapters/git_fetch.py` | `os.path.abspath` of the `git` program found on `PATH` | lexical, no link is read; identical |
| `core/inheritance/tree.py` `real_path` | own resolution over the stored manifest of an upstream commit | no file-system call; identical |
| `core/writes/overlay.py`, `core/serving/snapshot.py` `real_path` | pass the call on to the port | as `fs_local` |
| `tools/release/gates.py` `source_identity` | `Path.resolve()` of the Git top level and of the repository | paths that exist; compared for equality; identical |
| `tools/release/gates.py` `_freeze_tag` | `os.readlink` of a link in a frozen directory | an error fails the gate through `source-input`; identical |
| `tools/release/artifact_env.py`, `tools/release/build.py`, `tools/generate.py`, `tools/gen/server.py`, `tools/perf/*`, `tools/v0_field_inventory.py` | `Path.resolve()` of the tool's own file, of arguments, of the installed module | build tooling on paths that exist; no decision depends on raising; identical |

No other module of `src/processkit` resolves links; the core may not
import `os` or `pathlib` (`tests/unit/test_architecture.py`).

### Callers of `real_path`

What each did on 3.13 and 3.14 with an unresolved answer (the path
with the unreadable link left in it), before the change:

| Caller | Use | With the unresolved answer | Safe |
|---|---|---|---|
| `repository/loader.py` `check_file` (items, companions, document sources) | a link is accepted when its resolution is inside the content directory (documents: the root), then `stat`, then the read by path | the link's own path is inside, `stat` follows the link, the file outside is read | **no**; fixed, test `test_an_item_link_that_cannot_be_resolved_is_never_read` |
| `operations/context.py` `read_project` (content directory) | must resolve inside the working copy, not into `.git` or `.processkit` | passes; the loader then finds the link with `lstat` and reports `storage.symlink-escape` | yes, but another code and exit code than on 3.12 (1 instead of 2); fixed, test `test_a_content_directory_link_that_cannot_be_resolved_is_outside` |
| `operations/context.py`, `operations/serve.py` (working copy) | the resolved Git top level must equal the root | unequal or equal; the root itself was resolved before | yes |
| `repository/root.py` `select_root` (`--root`, `PROCESSKIT_ROOT`, discovery) | the resolved directory becomes the root | the link's path becomes the root; the comparison with the Git top level then fails (`storage.not-a-working-copy`) | yes |
| `operations/selection.py` (`-f FILE`) | used only when the lexical path is outside the root | still outside: `storage.undeclared-path` | yes |
| `server/startup.py` (private key) | the mode of the resolved file must be owner-only | `stat` follows the link and checks the file that is used | yes |
| upstream cache (`adapters/upstream_cache_fs.py`) | does not call `real_path`; checks each cache directory with `lstat` | not affected | yes |

After the change the eight cases without a race of
`scratchpad/p8h/rp/callers.py` (content directory, item, `--root`,
and `-f` as a link to itself, a dangling link, a link inside) give
the same codes and exit codes on 3.12.11, 3.13.5, and 3.14.10.

Not changed, on every interpreter: a reader checks a path (`lstat`,
`real_path`, `stat`) and then opens it by path. A writer who replaces
a checked file or directory by a link after the check and before the
open makes processkit read through it. Writes go through descriptors
(section 9, FU-01); reads do not. The upstream cache verifies what it
reads by digest; repository items are not verified against anything.
Closing this needs reads through descriptors in the file-system port
and is larger than a correction.

Also seen, not changed: `repository/root.py` reads `processkit.toml`
of an ancestor after it tested that the file exists, without a
handler for `OSError` (`--root` naming a content directory). A file
that disappears in between would be `cli.internal-error`.

### Tests

- `tests/unit/adapters/test_adapters.py`: the walk against fifteen
  paths of a tree that does not change, each also compared with
  `os.path.realpath`; a link that cannot be read (`ENOENT`, `EINVAL`,
  `EACCES`) answers `/` after eight attempts; a component that cannot
  be examined; the V1-06 test, unchanged.
- `tests/unit/cli/test_main.py`: the item link, the content
  directory link, and the links that lead nowhere, through the real
  entry point.

### Gates

| Interpreter | `pytest -q` |
|---|---|
| CPython 3.12.11 | 1745 passed, 1 skipped |
| CPython 3.13.5 | 1746 passed |
| CPython 3.14.10 | 1746 passed |

Before the change, 3.13.5 and 3.14.10: the V1-06 test and seven new
tests failed; 3.12.11 passed them all. The skipped test
on 3.12 is the one that needs 3.13 (`tests/unit/server/test_tls.py`).
`pytest -q -m slow tests/unit` on 3.13.5: 60 passed in 454 seconds.
`tools/generate.py --check`, `ruff check` and `ruff format --check`
on `src tools tests/unit tests/fakes`, and `uv lock --check`: clean.

## 11. Corrections after verification round 2

Source: `verification-2.md`, V2-01, V2-02, V2-03, and "Return to
implementation track"; for V2-01 the decision of the integration
owner that it is a defect against PK-STORE-013 and is corrected now.
Branch `feat/pk1-p8-hardening`, started at `e3bab95e`. Each finding is
one commit with its tests; the tests were run against the code before
the change and failed there.

| Finding | Commit | Result |
|---|---|---|
| V2-03 (minor) | `7ce31611` | fixed |
| V2-02 (minor) | `bd829a15` | fixed |
| V2-01 (major), with OD-100 | `8a6ef554` | fixed for content; metadata checks stay path based (below) |

### V2-03: `locked-digests` accepts a digest of another version

Change (`tools/release/gates.py`): each digest of
`tools/release/build-constraints.txt` and
`tools/release/tools-requirements.txt` must be the digest of a file
of exactly the pinned project and version. Name and version come from
the file name (`file_version`: PEP 427 for wheels, `name-version` for
source distributions). The comparison of `uv.lock` was already by file
name.

Tests: `test_release_gates.py` (`test_v203_*`, both files, a fake index
that lists 1.27.0 next to 1.33.0). Evidence: the verifier's change (the
digest of the wheel of hatchling 1.27.0 under `hatchling==1.33.0`, from
the real index) fails the gate on a copy of the repository: "sha256
d3a2…937b is a digest of no file of hatchling version 1.33.0 in the
index". The real repository passes (635 requirement digests).

### V2-02: `fetch` interrupted while listing references

Change (`core/operations/fetch.py`): a fetch failure with reason
`interrupted` (the adapter stopped Git for a signal) is reported as
before and then ends the run with `cli.interrupted`, as the interrupt
check between steps does. Before, nothing looked for the interrupt
again when no commit was left to fetch.

Tests: `tests/unit/operations/test_fetch.py`
(`test_v202_an_interrupt_inside_git_is_the_outcome`: probe, listing,
export); `tests/unit/cli/test_fetch_race.py` (real SIGINT and SIGTERM
while Git lists references; now asserts exit 130 and 143, outcome
`cancelled`, `cli.interrupted`, `changes` empty). Evidence: the
verifier's case (no lock, Git sleeping on `ls-remote`): exit 130 and
143, outcome `cancelled`, diagnostics `cli.interrupted` and
`inheritance.upstream-unreachable` (reason `interrupted`), `changes`
empty. With a lock the run already ended so, with both diagnostics.

### V2-01: a read follows a link swapped in after its check

Change:

1. Port (`core/ports.py`): `read_bytes`, `read_regular`, and `list_dir`
   take `root` (and `read_bytes` `within`), as the writing calls do
   since FU-01. New exceptions `LinkRefused` and `NotRegularFile`
   (both `OSError`).
2. Local adapter (`adapters/fs_local.py`, `_open_file`): with `root`
   the read starts at a descriptor of the root and opens every
   component relative to its parent with `O_NOFOLLOW`, the last one
   with `O_NONBLOCK`. The kernel follows no link. A link that the walk
   meets is read with `readlink` relative to its directory and
   resolved by the walk itself against the real location reached so
   far; the file opened at the end must lie inside `within`.
   `read_bytes` follows such links, as the contract allows
   (`paths.allowed`: a link whose target is a regular file inside the
   root); `read_regular` refuses every link. The kind comes from
   `fstat` of the opened descriptor. `list_dir` opens the directory
   by the walk of the write side (`_open_directory`) and lists the
   descriptor.
3. Every repository read names the root: the loader (items,
   companions and Skill files with the content directory as boundary,
   document sources with the root, every directory listing),
   `processkit.toml`, `processkit.lock` (reads and digests), the plan
   digests of repository files, the delete checks and directory
   cleanup of the write pipeline, the v0 sources of `migrate`,
   `.gitignore` of `init`, and the upstream cache. Inputs outside the
   repository (`apply -f`, the operator configuration, TLS files)
   are not repository reads and are read as before.
4. Diagnostics: `LinkRefused` is `storage.symlink-escape`,
   `NotRegularFile` `storage.special-file`, any other failure the
   read-failed code the caller already had (`cli.io-error`). These
   are the codes the check gives for the same state without a race.
5. Wrappers pass the options on (`OverlayFS`, the read-only and the
   recording file system of serving; the memo of the recording file
   system keeps one answer per path). The upstream tree is resolved
   from its manifest and ignores them.
6. OD-100 (`core/repository/root.py`): a `processkit.toml` of an
   ancestor that cannot be read any more during root selection is
   treated as absent (`cli.root-not-found`), not raised.

Tests:

- `tests/unit/adapters/test_adapters.py` (`test_v201_*`): links inside
  and outside the boundary, absolute and relative, chains, `..`, a
  loop, a FIFO (no blocking), a directory, a missing file; the rooted
  reads that follow no link; and a swap of `content`, `content/sub`,
  or the file before each system call of the read, kept or put back
  after one or two calls: the outside bytes are never returned.
- `tests/unit/cli/test_read_race.py`: `processkit get` for an item and
  a Document with the item file, the location directory, or the
  document file replaced by a link to an outside copy titled
  `SECRET-OUTSIDE`, or removed, before each file-system call
  (`tests/fakes/swap.py`, which now swaps files too), kept or put back.
  Before the change 4 of the 6 default sweeps leaked
  (`item link` at call 46 of 52, `location link` at calls 45 and 46,
  `document link` at call 48); after it none. Marked `slow`: every
  call, three targets, link and removal, put back after 0, 1, 2, 5
  calls; and real processes against a swapping thread (150 runs per
  target). Also: every repository read of `fetch`, `lock`,
  `validate`, `get`, `get context`, `create`, `apply`, and `format`
  names the root (structural); `processkit.toml` and `processkit.lock`
  that link out of the root.
- `tests/unit/repository/test_root.py`: OD-100.

Evidence, the verifier's `read_race.py` (300 runs per row, `get std a
-o json` or `get doc onboarding --section credentials -o json`):

| Target, hold/gap | Before, 3.12.11 | After, 3.12.11 | After, 3.13.5 | After, 3.14.10 |
|---|---|---|---|---|
| item file, 2/2 ms | 1 | 0 | 0 | 0 |
| item file, 0.2/0.2 ms | 0 | 0 | 0 | 0 |
| item file, 1/0.5 ms | 1 | 0 | 0 | 0 |
| `context/standards`, 2/2 ms | 11 | 0 | 0 | 0 |
| document file, 2/2 ms | 0 | 0 | 0 | 0 |

"Before" is the source of `bd829a15` (this branch before the change).
After the change the runs that lost the race end with
`mcp-context-serving.item-not-found` (exit 2) or, for the document,
`content-kinds.unknown-section`, the answers for a file that is
absent or refused; none ended with an internal error.

Changed outcomes without a race (towards PK-STORE-013):

- `processkit.toml` or `processkit.lock` that is a link to a file
  outside the root was read; it is now `storage.symlink-escape`
  (`processkit.toml`: the command stops, exit 1; the lock: the lock is
  broken, as for an unreadable lock). A link to a file inside the root
  is read as before.
- `init` with a `.gitignore` that links out of the root merged the
  outside file into its plan (`replace .gitignore` with the outside
  digest); it now plans `create .gitignore`. Both refuse the run with
  `storage.symlink-escape` and write nothing.

No other case without a race changed: items, companions, Skill files,
and documents had their links checked before the read already.

Remaining window:

- Checks by path: `lstat`, `stat`, and `real_path` before the read,
  and the snapshot stamps, still go by path. A swap between them
  gives other metadata (whether an outside target is a directory or a
  file, its size) or another diagnostic, never content.
- A link inside the boundary may be redirected by a racing writer to
  another file inside the same boundary; that is content of the
  repository that the contract allows to be linked.
- The root itself is trusted and opened by path, as on the write
  side.
- Git reads the working tree itself (`status`, `ls-files`); that is
  Git's own behaviour and unchanged.

### Gates

| Interpreter | `pytest -q` |
|---|---|
| CPython 3.12.11 | 1772 passed, 1 skipped |
| CPython 3.13.5 | 1773 passed |
| CPython 3.14.10 | 1773 passed |

`pytest -q -m slow tests/unit` on 3.12.11: 87 passed in 561 seconds;
the slow tests of
`tests/unit/cli/test_read_race.py` also on 3.13.5 and 3.14.10 (27
passed each).
`tools/generate.py --check` (no generated page describes the read
path), `ruff check` and `ruff format --check` on `src tools tests/unit
tests/fakes`, and `uv lock --check`: clean.

### Proof that the contract did not move

- `git diff e3bab95e..HEAD` is empty for `spec/`, `.standards/`,
  `tests/golden`, `tests/acceptance`, `roadmap.yaml`, `pyproject.toml`,
  `uv.lock`, `ontology/`, `src/processkit/_data`, and `docs/`.
- No code, category, or exit code was added; every diagnostic of a
  refused read is one the same state gives without a race. Result
  shapes are unchanged.
- The non-racing changes are the two listed above.

## 12. Corrections after PK1-P5 verification round 3

**State: corrected, closure not independently verified.**

Source: `verification-3-p5.md` (PK1-P5 verification round 3; in the
repository `../PK1-P5/verification-3.md`), findings X-01 to X-04, all
minor, and the corrections chosen by the integration owner. Branch
`fix/pk1-p8-r3-p5`, started at `d081a44e`. Each finding is one commit
with its tests; every new test was run against the code before the
change and failed there.

| Finding | Commit | Result |
|---|---|---|
| X-02 (PK-ACC-036) | `32eff168` | bound kept, cause logged, bound documented; interim reading OD-101 |
| X-01 (PK-ACC-014, PK-ACC-038) | `5373927e` | fixed |
| X-03 (PK-ACC-038, PK-ACC-050) | `d8bca17c` | start refused; interim reading OD-102 |
| X-04 (V-10 residual) | `3861a244` | fixed |

The verifier's reproduction scripts were copied to a scratch directory
and pointed at this worktree; the originals are unchanged. "Before" is
`d081a44e`, "after" is the branch tip.

### X-01: the one-list-per-CA guard missed canonically equal names

Change: `adapters/x509_leaf.py` gives a bundle subject
(`CaFacts.subject`) and a list issuer (`CrlFacts.issuer`) in the form
in which OpenSSL compares names (`X509_NAME_cmp` over the canonical
encoding): every value of a string type (UTF8, BMP, Universal,
Printable, T61, IA5, Visible) as UTF-8, without leading and trailing
ASCII white space, inner runs of it as one space, ASCII letters in
lower case; values of other types with their type and bytes; the
attributes of one relative name as a set. The start-up checks of
`server/startup.py` are unchanged and now compare these forms, so a
second list of one CA in another encoding is refused like any
duplicate (`access.file-unusable`, "more than one revocation list for
one CA"). Side effect, in line with OpenSSL: a single list whose
issuer is a bundle CA's name in another encoding now counts as that
CA's list; before, the start was refused as "no revocation list for a
CA of a bundle". The N-06 check (one CA name with different keys in
the two bundles) uses the same form, which is how OpenSSL looks the
names up.

Tests (`tests/unit/server/test_tls.py`, permanent negative tests under
PK-SEC-012): `test_x_01_names_compare_as_the_tls_library_compares_them`;
`test_x_01_a_second_list_of_one_ca_in_another_encoding_is_refused`,
for upper case and PrintableString, root and intermediate, both list
orders (8 cases); `test_x_01_a_single_list_in_another_encoding_is_applied`
(root and intermediate; the real TLS library revokes with that list).
Before the change 10 of these 11 failed; the intermediate single-list
case passed, as expected.

Reproduction `r3_canon.py`:

| Case | Before (3.12/OpenSSL 3.0.16 and 3.13/OpenSSL 3.5.7) | After (3.12, 3.13, and 3.14.0b4/OpenSSL 3.0.16) |
|---|---|---|
| exact-clean + UPPER-revoking (I2) | 200, leaf served | start refused, `access.file-unusable` |
| UPPER-revoking + exact-clean (I2) | revoked | start refused |
| exact-clean + PRINT-revoking (I2) | 200, leaf served | start refused |
| PRINT-revoking + exact-clean (I2) | revoked | start refused |
| R exact-clean + UPPER-rev-I1 | 200, leaf served | start refused |
| R UPPER-rev-I1 + exact-clean | revoked | start refused |
| single list in another encoding (I2, upper and printable) | revoked | revoked (unchanged) |
| scoped lists (reasons, CA only, user only) | untrusted | untrusted (unchanged) |

### X-02: a valid token with more than 1024 groups

Reading (interim, OD-101): the contract states no bound on the groups
of a principal. `MAX_GROUPS = 1024` (`server/auth/principal.py`) stays
as a resource bound under PK-SEC-004. The reason catalog of
`access.unauthenticated` has no reason for it, so the reason stays
`invalid-token` and no public code was added. The log record keeps the
contract's level (warning) and gets the field `cause:
too-many-groups`, as `access.certificate-rejected` carries a `cause`
(V-07); the `fields` object of `cli@v1` `log-record.schema.json` is
open. The HTTP response is unchanged. The same bound and cause apply
to x509 subject O values and to proxy group header lines. Documented
in `docs/reference/shared-server.md` (generator `tools/gen/server.py`)
and `docs/guide/shared-server.md`.

Change: `principal.TooManyGroups` (a subclass of `InvalidIdentifier`),
`chain.Rejected.cause`, the three authenticators, and the record of
`pipeline.py`.

Tests: `test_x_02_the_group_bound_is_a_named_cause`
(`auth/test_oidc_claims.py`), `test_x_02_the_group_bound_names_its_cause_for_x509_and_proxy`
(`auth/test_chain.py`), `test_x_02_the_cause_of_a_rejection_is_logged_only`
(`test_request_pipeline.py`); all three failed before.

Reproduction `r3_groups.py` (and a copy that also prints level and
cause):

```text
before: groups= 1025 status=401 reasons=['invalid-token']
after:  groups= 1024 status=200
        groups= 1025 status=401 [('warning', 'invalid-token', 'too-many-groups')]
        groups= 1500 status=401 [('warning', 'invalid-token', 'too-many-groups')]
```

### X-03: a bundle with only an intermediate CA

Reading (interim, OD-102): partial-chain verification stays off, so
only a self-signed certificate of a bundle anchors a chain. A bundle
of `auth.x509.ca-bundle` or `auth.trusted-proxy.ca-bundle` that holds
no self-signed certificate refuses the start with the contract's code
for an unusable configured file, `access.file-unusable` (exit 3,
evidence key and path), reason "it holds no self-signed CA
certificate; a bundle needs the root CA, an intermediate CA alone
anchors no chain". A bundle with the root and an intermediate starts.
"Self-signed" is decided as OpenSSL decides it without a signature
check: issuer equals subject in the canonical form of X-01, and, when
both identifiers are present, the authority key identifier names the
certificate's own key (`CaFacts.self_signed`). Documented on both
pages.

Tests: `test_x_03_a_bundle_without_a_root_refuses_the_start`
(`test_tls.py`, x509 and trusted-proxy); both failed before.
`test_startup.py` marks its fake CAs as self-signed.

Reproduction `r3_intbundle.py`:

| Bundle | Before | After |
|---|---|---|
| root | started; client 200 | started; client 200 |
| intermediate | started, no warning; client `untrusted` | start refused, `access.file-unusable`, key `auth.x509.ca-bundle` and its path |
| intermediate + lists | started, no warning; client `untrusted` | start refused, same |
| root + intermediate | started; client 200 | started; client 200 |

### X-04: matrix rows named files that do not exist

`dev-notes/cycles/PK1-P5/traceability.md`: rows PK-ACC-055,
PK-SEC-024, and PK-SEC-025 now name the unit files that test the
`responses`, `routes`, and `listener` modules
(`tests/unit/server/http/test_http_rules.py`,
`tests/unit/server/test_http11.py`) and the acceptance files that carry
the requirement marker (`tests/acceptance/access/test_acc_transport.py`,
and for PK-ACC-055 also `test_acc_oidc.py` and `test_acc_startup.py`).
The verifier's grep and a check of every path-like name of the file
find nothing missing; the other bare names (`baseline.md`, `plan.md`,
schema and spec file names) resolve relative to the file or the
contract.

### Gates

| Interpreter | Suite | Result |
|---|---|---|
| CPython 3.12.11, OpenSSL 3.0.16 | `pytest -q tests/unit` | 1788 passed, 1 skipped, 87 deselected |
| CPython 3.12.11 | `pytest -q tests/acceptance/access` | 240 passed |
| CPython 3.13.5, OpenSSL 3.5.7 | `pytest -q tests/unit` | 1789 passed, 87 deselected |
| CPython 3.14.0b4, OpenSSL 3.0.16 | `pytest -q tests/unit` | 1787 passed, 2 failed, 87 deselected |

The two failures on 3.14 are
`tests/unit/mcp/test_stdio_process.py::test_the_sdk_client_can_use_the_server`
(both protocol versions): pydantic of the MCP SDK cannot evaluate a
type annotation on this beta interpreter (`_eval_type() got an
unexpected keyword argument 'prefer_fwd_module'`). They fail the same
way at `d081a44e`; they are unrelated to this branch. The only 3.14
on this machine is 3.14.0b4 (section 11 ran 3.14.10), and it links
OpenSSL 3.0.16, not 3.5; OpenSSL 3.5 was covered by 3.13.5. The 3.13
and 3.14 runs used separate project environments
(`UV_PROJECT_ENVIRONMENT`) so as not to replace the worktree's 3.12
environment.

`tools/generate.py --check`, `ruff check` and `ruff format --check` on
`src tools tests/unit tests/fakes`: clean.

### Proof that the contract did not move

- `git diff d081a44e..HEAD` is empty for `spec/`, `.standards/`,
  `.devcontainer/`, `tests/acceptance`, `tests/golden`,
  `pyproject.toml`, `uv.lock`, and `src/processkit/_data`.
- No code, category, exit code, or reason was added. X-01 and X-03 use
  `access.file-unusable`; X-02 keeps `invalid-token` and adds a log
  field.
- Behaviour changes, each a refusal at start or a log field: X-01 (a
  file refused at start, and a list in another encoding accepted as
  OpenSSL accepts it), X-02 (`cause` field), X-03 (a bundle refused at
  start). Under the feature freeze (A8-08), OD-101 and OD-102 ask the
  owner to accept the two readings or move them to `access-control@v2`.

## 13. Corrections after verification round 3 (PK1-P8 part)

Status: **corrected, closure not independently verified.**

Source: `verification-3-p8.md` (in the repository `verification-3.md`),
V3-01 to V3-07, and "Return to implementation track". Branch
`fix/pk1-p8-r3-p8`, started at
`3ff5ac74`. Section 12 (PK1-P5 corrections) is written on another
branch; this section does not touch `server/`, authentication, or
TLS. Each finding is one commit with its tests; each new test was run
against the code before its commit and failed there (counts below).

| Finding | Commit | Result |
|---|---|---|
| V3-07 (minor) | `b8df433c` | fixed |
| V3-05 (minor) | `54d13c3d` | fixed |
| V3-04 (minor) | `7a38d090` | fixed |
| V3-02 (minor) | `bd0e4860` | fixed |
| V3-01 (minor) | `7e5c0f6a` | fixed for `apply -f`; `validate -f` was not affected (below) |
| V3-06 (minor) | `dca38f18`, `f662269e` | fixed; a signal during the start of the interpreter remains (FU-03) |
| V3-03 (records) | the commit of this section | CHANGELOG, release notes, troubleshooting |

Scratch: scripts and logs in
`/tmp/claude-1000/-workspace/14787579-6889-4ce9-b1f4-35e1fe11af39/scratchpad/r3fix2-scratch/`
(`$R` below): copies of the verifier's `sweep.py`, `atmap.py`,
`od100b.py`, `gate.py`, and of the fixtures `tpl`, `fetch`, and
`sigrepo`, repointed to this worktree; new `static.py` (the non-racing
cases), `sigcases.py` (the V3-06 cases, the verifier's drivers
were not kept), and `sweeptime.py` (an instrumented random-delay
sweep). "Before" is `git archive 3ff5ac74 src` in `$R/pre/src`.
Interpreters: CPython 3.12.11, 3.13.5, and 3.14.10 (the final build in
`scratchpad/p8b/py`), each in its own environment.

### V3-07: `locked-digests` and a duplicated pin

Change (`tools/release/gates.py`): `requirement_lines` returns every
pinned line in order; `locked-digests` checks the digests of every
line, and `locked-digests` and `immutable-inputs` fail with "NAME is
pinned on more than one line". `parse_requirements` keeps its shape
(last line wins) for the build's other callers.

Tests: `test_release_gates.py` `test_v307_*` (both files; a first line
with a false digest, with the digest of another version, and with the
real digest): 7 failed before, pass after.

Reproduction, the verifier's `gate.py` against the real index
(`$R/v307-gate.log`, `$R/v307-gate-after.log`):

| Change | Before | After |
|---|---|---|
| none | pass (459 locked files, 635 requirement digests) | pass (same counts) |
| round 2, other project, other version | fail | fail (same messages) |
| duplicate, first line false digest | **pass** | fail: duplicate, and "sha256 000…0 is a digest of no file of hatchling version 1.33.0" |
| duplicate, first line `hatchling==1.27.0` with its real digest | **pass** | fail: duplicate |
| duplicate, first 1.33.0 line with the 1.27.0 digest | **pass** | fail: duplicate and the false digest |

### V3-05: `processkit.toml` vanishing after root selection

Change (`core/operations/context.py` `read_project`): when the
selected root's `processkit.toml` is gone, every command but `init`
reports `cli.root-not-found` for the root (category environment,
exit 3). That is the catalog code of the same state before
selection, and the code the serving probe already used for it. No
code was added.

Tests: `tests/unit/cli/test_storage_outcomes.py`
`test_v305_*` (`validate`, `get`, `config view`): 3 failed before.

Reproduction, the verifier's deterministic map (`atmap.py tpl
toml-validate|toml gone none`, `$R/v305-atmap-*.log`), identical on
3.12, 3.13, and 3.14:

| Removal before call | Before | After |
|---|---|---|
| 1–315 | `cli.root-not-found`, exit 3 | same |
| 316–328 | **exit 0, `succeeded`, no diagnostic** | `cli.root-not-found`, exit 3 |
| 329–331 | `cli.io-error`, exit 3 | same |
| 332– | exit 0 (configuration already read) | same |

Real processes (`od100b.py`, mode `rename`, 200 runs per interpreter,
`$R/od100-after-*.log`): 0 runs with exit 0 of 600 (the verifier had
35, 40, and 37 with exit 0 in this mode). Outcomes: `cli.root-not-found`
or `cli.io-error` (exit 3) and `cli.config-version-unsupported`
(exit 1, the fixture's steady state), with or without
`cli.root-normalized`.

### V3-04: a `processkit.lock` that is a FIFO

Change: `read_lock` (`core/inheritance/service.py`) maps
`NotRegularFile` to `storage.special-file`. The local adapter raises
`NotRegularFile` with `EISDIR` for a directory, which is no special
file under `paths.rejected` and stays `cli.io-error`.

Tests: `test_v304_a_lock_that_is_no_regular_file` (FIFO: failed
before; directory: control).

Reproduction (`static.py`, 10 runs per case and interpreter,
`$R/static.log`): FIFO lock, `get std a`: before `cli.io-error`,
exit 3 (10 of 10); after `storage.special-file`, category validation,
exit 1 (30 of 30). Unchanged: lock is a directory `cli.io-error`,
exit 3; mode 000 `cli.io-error`, exit 3; link out
`storage.symlink-escape`, exit 1.

### V3-02: no `create` for a path that exists

Change:

- `build_plan` (`core/writes/plan.py`): a target that exists (`lstat`)
  but whose digest cannot be read by the walk from the root is not a
  change; it is listed in `Plan.blocked`.
- `execute` (`core/writes/pipeline.py`) refuses a blocked plan before
  it is presented: `blocked_targets` gives `storage.symlink-escape`
  for a link on the path (the write-side check), `storage.special-file`
  for a special file, `cli.io-error` for any other unreadable file.
- `result` (`core/operations/common.py`) omits the plan of a blocked
  plan and, when the pipeline did not run, adds the same diagnostics.

The verifier offered a `replace` without the outside digest or a
refusal before the plan is shown; the refusal was implemented. It
also closes a case the report did not name: an existing file that
cannot be read (mode 000) was planned as `create` and replaced
without confirmation and without the committed-target check (seen
with `$R/pre/src`: `apply --yes` replaced it, outcome `succeeded`).

Tests: `test_v302_*` (`apply` over an item that links out, `init`
over a `.gitignore` that links out, both `--dry-run` and `--yes`; an
unreadable target): 3 failed before.

Reproduction (`static.py`): `init --dry-run` with `.gitignore` linked
out: before plan `create .gitignore`, `create processkit.toml`, then
`storage.symlink-escape`, exit 1; after `storage.symlink-escape`,
exit 1, no plan (30 of 30). `apply -f DIR --dry-run` over
`context/standards/a.json` linked out: before plan `create
context/standards/a.json`, then the same code; after the code, exit
1, no plan (30 of 30).

### V3-01: `apply -f` inputs inside the repository

Change (`core/operations/apply.py` `_collect`): an input below the
root is read with `root=` (the walk). `LinkRefused` is
`storage.symlink-escape`: category validation when `apply` found the
file in a directory, usage when it is named on the command line
(`paths.category`). A directory below the root whose real path leaves
it is reported the same way and not listed; other directories below
the root are listed by the walk over their real path. Inputs outside
the repository are read by their path (OD-60).

`validate -f` was not affected: it selects items of the snapshot,
which the loader reads by the walk. `validate -f inbox/bad.json` (not
in a declared location) is `storage.undeclared-path`, before and
after; a declared file that links out is `storage.symlink-escape`,
before and after. The report's `security.malformed-input` for
`inbox/bad.json` is what `apply -f inbox/bad.json` gave before
(reproduced, 10 of 10); after it is `storage.symlink-escape`, exit 2.

Tests: `test_v301_*` (dry run and `--yes` over a directory; a named
file and a linked directory; inside and outside inputs still apply;
structural: every read and listing of an input below the root names
the root): 4 failed before.

Reproduction (`static.py`, the verifier's fixture): `apply -f inbox
--dry-run`: before `succeeded`, plan `create
context/standards/leak.json` (10 of 10); after `storage.symlink-escape`,
exit 1, no plan, outside digest and name absent (30 of 30). `--yes`:
before `cli.plan-stale`, exit 4; after `storage.symlink-escape`, exit
1; nothing written in either.

### V3-06: signals no step observed

Change:

- `cli/main.py`: `_settle` turns a pending signal into
  `cli.interrupted` (outcome `cancelled`, exit 130 or 143) for every
  result, immediately before it is emitted, also for a result with a
  plan or with changes (the changes stay) and for the early usage
  failures. A result that already has a `cancelled` diagnostic keeps
  it.
- `core/operations/fetch.py`: the interrupt is checked before every
  cache write: cleaning, staging, each staged blob, sealing (the
  staged files are discarded), dropping, and storing a resolution.
- `core/writes/pipeline.py`: checked before the plan's directories are
  created.
- `__main__.py`: the entry point installs the handlers before it
  imports the CLI. After the result, it sets both signals to
  `SIG_IGN`: during shutdown CPython (`_PySignal_Fini`) puts back
  the default action of every signal with a Python handler, but not
  of an ignored one. Before, the handlers were restored when `main`
  returned. A signal that arrived after that point, or while the
  interpreter shut down, ended the process by the signal (-15 or -2)
  after it had written a `succeeded` result. In-process callers of
  `cli.main.main` keep the install-and-restore behaviour.

Tests:

- `tests/unit/operations/test_fetch.py`
  `test_v306_a_signal_that_git_did_not_see_stops_the_cache_writes`
  (listed, streamed, exported).
- `tests/unit/cli/test_real_signals.py`
  `test_v306_a_signal_at_the_last_git_call_is_the_outcome` (real
  SIGINT and SIGTERM from inside `GitCli.status`: `format`, `lock`,
  `fetch`, and `validate` as control).
- `test_v306_no_run_ends_by_the_signal_without_a_result` (a signal
  during the CLI import, and one at `atexit` with the check that both
  signals are ignored after `main`).

Before `dca38f18`, 11 of these failed. Before `f662269e`, the two
`after` cases failed.

`test_an_interrupt_keeps_what_was_verified` counted interrupt checks
(`after=2`). It now raises the signal once the first commit is
sealed, which is the intent it states, because the commit added
checks.

Reproduction (`sigcases.py`; Git wrappers `fetch/bin`, which sleeps
3 s on `status`, and `fetch/bin2`, which signals processkit after a
Git step; SIGINT and SIGTERM alternate):

| Case | Before, 3.13 (10 runs) | After: violations, 3.12 / 3.13 / 3.14 (30 runs each) |
|---|---|---|
| signal as `git ls-tree` ends, no lock | 10 of 10 `succeeded`, exit 0, 5 cache files after the signal | 0 / 0 / 0: `cancelled`, 130/143, no cache file |
| same, with lock | 10 of 10 as above | 0 / 0 / 0 |
| signal while `status` (last call) ends, 0.3 s | 10 of 10 `succeeded` | 0 / 0 / 0 (cache written before the signal) |
| `fetch`, signal during the slow `status` | 10 of 10 `succeeded` | 0 / 0 / 0 |
| `fetch` with lock, same | 10 of 10 `succeeded` | 0 / 0 / 0 |
| `format --yes`, nothing to format | 10 of 10 `succeeded` | 0 / 0 / 0 |
| `lock --yes`, lock current | 10 of 10 `succeeded` | 0 / 0 / 0 |
| `validate` (control) | 0 of 10 | 0 / 0 / 0 |

Logs: `$R/sig-before-3.13.log`, `$R/sig-after-3.1*.log`.

Random delays. The verifier's sweep (`sweep:nolock|lock`, 60 runs each
per interpreter at `f662269e`, `$R/sig-sweep-final-*.log`) counts a
run as a violation when the signal was sent while the process was
alive. It cannot tell a signal before the result from one after it.
`sweeptime.py` records in the child (by an import hook, so that the
time before the handlers exist is not lengthened) when the handler
ran, when the result was emitted, and when the signals were ignored.
100 runs per mode and interpreter (`$R/sweeptime-*.log`):

| Interpreter | Runs | `cancelled` | Signal before the result, dropped | Signal after the result (exit 0, `succeeded`) | Before the handlers exist (exit -15, -2, or 1, no output) | Not sent |
|---|---|---|---|---|---|---|
| 3.12.11 | 200 | 132 | **0** | 7 | 22 | 39 |
| 3.13.5 | 200 | 144 | **0** | 13 | 13 | 30 |
| 3.14.10 | 200 | 156 | **0** | 11 | 6 | 27 |

What remains is a signal during the start of the interpreter: the
handlers cannot exist before `processkit.__main__` runs. This is the
documented FU-03/OD-87 window (`docs/reference/exit-codes.md`). In the
uninstrumented sweep these runs had delays of 0 to 27 ms, where the
verifier's had up to 220 ms (the CLI import is now covered). Before
`f662269e` the sweep also had runs that wrote `succeeded` and then
ended by the signal (3.14: exit -15 and -2). After it, none did in
360 runs.

### V3-03: records

`CHANGELOG.md` (Fixed), `release-notes/v1.0.0-beta.1.md` (Security,
the changed outcomes), and `docs/guide/troubleshooting.md` now state
the outcomes observed after these corrections:

- `apply` over an item that links outside;
- `init` over a linked `.gitignore` (refused, no plan, where before
  `create .gitignore`);
- `apply -f` of an input in the repository that links out (exit 1 or
  2);
- the FIFO lock (`storage.special-file`, exit 1; the earlier exit 5
  and exit 3) and the directory lock (exit 3);
- the unreadable target;
- the vanished configuration;
- the signals;
- the duplicate pin.

The lock sentence now gives the code and the exit: a linked lock is
`storage.symlink-escape`, validation, exit 1; an unreadable lock is
`cli.io-error`, environment, exit 3; only the "lock is broken" state
is the same.

Not changed: the matrix rows, `baseline.md`, and
`PK1-P8-beta-conformance.md` (the integration owner's records after a
verification).

### Gates

All at `f662269e` (the code of this section; this commit changes only
records), each interpreter in its own environment:

| Run | Result |
|---|---|
| `pytest -q tests/unit`, CPython 3.12.11 | 1807 passed, 1 skipped, 87 deselected |
| `pytest -q tests/unit`, CPython 3.13.5 | 1808 passed, 87 deselected |
| `pytest -q tests/unit`, CPython 3.14.10 | 1808 passed, 87 deselected |
| `pytest -q tests/acceptance`, CPython 3.12.11 | 1827 passed (30 min, under load) |
| `tools/generate.py --check` | clean |
| `ruff check` and `ruff format --check` (`src tools tests/unit tests/fakes`) | clean |
| `uv lock --check` | clean |

The unit counts are 35 above section 11 (the new tests). The slow
tests (`-m slow`) were not run again.

### Proof that the contract did not move

- `git diff 3ff5ac74..HEAD` is empty for `spec/`, `.standards/`,
  `.devcontainer/`, `tests/acceptance`, `tests/golden`,
  `src/processkit/_data`, `docs/reference`, `pyproject.toml`, and
  `uv.lock`.
- No diagnostic code, category, or exit code was added. Every new
  outcome is a catalog code with its catalog category:
  `storage.symlink-escape`, `storage.special-file`, `cli.io-error`,
  `cli.root-not-found`, `cli.plan-stale`, `cli.interrupted`.
- Result shapes are unchanged. A refused plan omits the optional
  `plan` member, as a result without a plan always did.
