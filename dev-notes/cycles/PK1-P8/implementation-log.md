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
