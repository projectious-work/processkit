# PK1-P8 — complete beta conformance (development note)

Roadmap item: PK1-P8, "Complete beta conformance". Branch:
`feat/pk1-p8-beta`, local and unpushed. Intended reader: the product
owner, the verifier of round 2, and the operator of the host phase.
Cycle records: `dev-notes/cycles/PK1-P8/` (baseline, plan, plan review,
plan amendments, implementation log, performance, artifact
verification, host handover, conformance matrix, verification round 1,
retrospective).

## Status: not done

**PK1-P8 is not done, and "beta candidate ready" is not reached.** The
independent verification round 1 (`verification-1.md`, at `c147aa87`)
ended "Beta candidate ready: no". The roadmap status stays `planned`;
this note changes no status.

Since that round the records were corrected, and the implementation
track corrected the findings V1-01 and V1-06 to V1-09; its branch is
merged (`0c77171a`; `implementation-log.md` section 9). The candidate
runs at `d25f0450` then found that the correction of V1-06 did not
hold on CPython 3.13 and 3.14; that was corrected and merged as well
(`ad763eb9`; section 10 of the log). **No verifier has seen any of
these corrections.** What still stands between this
branch and "beta candidate ready":

1. Verification round 2 of PK1-P8: the corrections of V1-01 and V1-06
   to V1-09, the corrected records, and the acceptance of the matrix.
2. The owner's answer on PK1-P5 (OD-76), and the other four
   publication gates for anything beyond a candidate.
3. The six partially satisfied rows, which need the host (the
   platform matrix), the owner, or the artifact run on the candidate
   (PK-CLI-017, PK-REL-002).
4. The declaration of the feature freeze (A8-08).
5. The owner's answer on reads that open a checked path by path
   (OD-99), a design decision with security weight.
6. The open items of the implementation track below, first the
   intermittent failures of two server test files (OD-97) and the
   unhandled vanishing `processkit.toml` (OD-100).

The definition is `baseline.md` section 3. State of its nine
conditions, which verification round 2 has not yet seen:

| # | Condition | State | Why |
|---|---|---|---|
| 1 | Every row has one status and evidence; no row partially satisfied or silently open | not held | The matrix is regenerated for `ad763eb9` with 496 rows; 6 rows are partially satisfied, each names who closes it. Five rows (PK-STORE-013, PK-CLI-027, PK-SEC-004, PK-SEC-011, PK-ARCH-013) are "corrected, closure not independently verified" until verification round 2 |
| 2 | PK1-P1 to PK1-P7 verified, no blocking or major finding open | not held | PK1-P5 is corrected, not independently re-verified (OD-76). The major finding V1-01 in the PK1-P2 and PK1-P4 write path is corrected and merged, not verified; a window remains on platforms without descriptor paths (OD-96), and reads open a checked path by path (OD-99) |
| 3 | Suites pass from source and from the wheel, CPython 3.12 to 3.14, Linux arm64 | see "Validation" | The product code changed with the corrections for V1-01 and V1-06 to V1-09; the runs are repeated on the candidate commit and recorded in `artifact-verification.md` |
| 4 | Release build from a clean tree, fails closed | held at `d25f0450`, not verified | The minor findings V1-08 and V1-09 are corrected (gates `spec-freeze` with the freeze tags, `locked-digests`), not verified. The build now needs index access and the freeze tags (OD-98) |
| 5 | PK-PERF-001 to -003 measured by the method on the development host | held | `performance.md` |
| 6 | Documentation and notes describe observed behaviour | corrected, not verified | V1-03, V1-04, V1-10, V1-11, V1-12 are corrected on this branch, `MAINTENANCE.md`, `CONTRIBUTING.md`, and `docs/release-build.md` among them; open: the migration guide (table below) |
| 7 | Verification accepts the matrix; dev note and roadmap links exist | not held | The matrix is not accepted. This note and the two `devNote` links exist now |
| 8 | Feature freeze declared | not held | Proposed below; declaring it is the owner's decision |
| 9 | Host handover names every check the container could not run | held, with a recorded gap | The security-boundary exception is stated and waits for the owner |

## Scope

In scope: one conformance matrix over all rows; the owned follow-ups;
hardening inside the frozen contract; a release build of the v1 Python
package; artifact-based verification; the performance measurement;
documentation from observed behaviour; draft release notes; the owner
decisions as one list; a host handover. Not in scope: features,
release candidates, signing, tags, publication, the merge to `main`
(`baseline.md` section 2).

## What was delivered

| Deliverable | Where | State |
|---|---|---|
| Integrated branch | `feat/pk1-p8-beta`: the phase branches of PK1-P1 to PK1-P7 and the PK1-P8 tracks, merged without squashing; more than 180 commits ahead of `main` (`ee2efce4`) | PK1-P5 entered through entry gate E0 with both verification reports |
| Release build (WP8-01) | `tools/release/`, `docs/release-build.md` | 23 gates since the correction of V1-09 (22 before); clean tree; stamped `sourceCommit`; wheel and source distribution with allow-listed content; `SHA256SUMS`; CycloneDX bill of materials; advisory, static-analysis, secret, and license gates; two byte-identical builds; nothing signed |
| Artifact verification (WP8-02) | `cycles/PK1-P8/artifact-verification.md` | At `d25f0450`, Linux arm64: the acceptance suite against the installed wheel with the extra `server` on CPython 3.12.11, 3.13.5, and 3.14.10, 1827 passed each; the base install on 3.12.11, 1587 passed; no failure, no skip. One unit test fails from source on 3.13 and 3.14 ("Validation") |
| Performance record (WP8-03) | `cycles/PK1-P8/performance.md`, `tools/perf/` | By the method of the specification on the development host: the stdio objectives met; the cached objective of the shared server not met under the literal closed loop (p95 469 ms with 50 principals), met under a request-rate reading; causes classified |
| Hardening and follow-ups (WP8-05, WP8-06) | `cycles/PK1-P8/implementation-log.md` | FU-01, FU-04, FU-10, FU-13, real-signal tests, schema fixtures, H-04 (local principal), H-05, H-08 done; contract unchanged |
| Beta documentation (WP8-07) | `docs/guide/` (eleven pages), `docs/reference/` (generated), `README.md`, `SECURITY.md`, `MAINTENANCE.md`, `CONTRIBUTING.md` | Written from observed behaviour; corrected after verification round 1 |
| Release-notes draft (WP8-04) | `release-notes/v1.0.0-beta.1.md`, `CHANGELOG.md` `Unreleased` | Draft; the release commit finalizes both |
| Conformance matrix | `cycles/PK1-P8/conformance-matrix.md` with its generator in `matrix-generator/` | 496 rows; not accepted |
| Owner-decision list | `cycles/PK1-P8/baseline.md` section 5 | 100 rows and ten ambiguities; none decided |
| Host handover | `cycles/PK1-P8/host-handover.md` | Fit for a host dry run on `d25f0450` only; not a publication handover |

Matrix counts for `ad763eb9`: 419 satisfied, 41 satisfied under an
interim reading, 9 corrected without an independent verification of
the correction (4 of PK1-P5; 5 after PK1-P8 verification round 1), 6
partially satisfied, 9 blocked by an owner decision, 3 deferred to the
host or PK1-P10, 7 specification inconsistencies, 2 not applicable.
The statuses are the verifier's statements about `c147aa87`, except
the five rows whose code changed after them. 94 rows are delivered by
PK1-P5 and carry the qualifier "closure not independently verified
(OD-76)".

## Decisions and deviations

Decisions here are choices of the integration owner inside his remit.
None is a decision of the product owner.

1. **Entry gate E0 replaced WP8-00** (plan amendment F1). The plan
   let PK1-P8 close PK1-P5. The plan review found that this took over
   another phase and implemented owner decisions. PK1-P5 closed in its
   own cycle; PK1-P8 merged its branch tip and owns no PK1-P5 row.
2. **Withdrawn instruction on V-08 and V-09.** The integration owner
   had told the PK1-P5 implementation track to implement V-08 (proxy
   fall-through) and V-09 (unreserved `system:` names) as "restrictive
   interim readings", although the verifier had marked both "for the
   owner". Both changes contradicted numbered requirements
   (PK-ACC-012, -035, -037, -039). The instruction was wrong and was
   withdrawn; the contract behaviour was restored (`36b73c8b`); both
   stay open as OD-55.
3. **The rule recorded after it** (`plan-amendments.md`, "What the
   integration owner may and may not decide"): the integration owner
   chooses between readings where the frozen contract is silent or
   contradicts itself, by the contract hierarchy, and records the
   choice for the owner. He does not change behaviour that a numbered
   requirement states, does not accept residual security risk on the
   owner's behalf, and does not sign, tag, publish, or merge to `main`.
4. **Status values.** The matrix uses "blocked by an owner decision"
   (plan amendment F5) and "corrected, closure not independently
   verified". Neither is a deferral, and neither reads as accepted.
5. **Statuses come from verification records only.** The first matrix
   presented rows as satisfied before an independent verification and
   was never regenerated (finding V1-B1). The regenerated matrix takes
   every status from a verifier's statement.
6. **Development version.** The package stays `1.0.0b1.dev0`; the
   release commit sets the final version (A8-07).

Deviations from the plan, all open in the table at the end:

- WP8-09 (acceptance tests for the release rows) did not run; no
  commit of this phase changed `tests/acceptance`.
- From WP8-02: `tools/release/verify.py`, `matrix-record.json`,
  `tools/release/notes_check.py`, and the first-use run with a
  read-only home directory do not exist.
- From WP8-08: `release-deferrals/v1.0.0-beta.1.md` was not written;
  the evidence task FU-14 has no record; no `integration-loop-<n>.md`
  exists for this phase.
- From plan-review finding 7: the producer-side conformance cases of
  the host standard were not run, and no host gate program exists.
- FU-02, FU-11, the `fsck` code, and H-03 were not changed, because
  each is an observable change that the contract does not cover; they
  are owner decisions (OD-60, OD-87, OD-85, OD-86).

## Validation

Independent verification round 1 at `c147aa87` (`verification-1.md`)
re-ran or re-read the following; the numbers are the verifier's.

| Check | Command or source | Result |
|---|---|---|
| Unit suite | `uv run pytest -q` | 1694 passed, 1 skipped (needs Python 3.13), 10 deselected |
| Slow release tests | the tests marked `slow` | 10 passed |
| Release build | `uv run python -m tools.release.build` | 22 gates passed in 20 s; a second clone built byte-identical artifacts |
| Acceptance against the wheel of `c147aa87` | `tests/acceptance/security`, `tests/acceptance/repository_storage` with `PROCESSKIT_TEST_CMD`, CPython 3.13, from a runner without `processkit` | 248 passed |
| Artifact runs at `5763ed60` (replaced since) | the record as it was at `c147aa87`; logs re-read | 3 × 1827 and 1587 passed, 0 failed, 0 skipped |
| Mandatory re-verification targets | reproductions of P2 R-01 to R-04, P4 R-01, P7 R-02 | closed, except `fetch` (V1-01) |

Run for the records corrections on this branch, from the source tree:

| Check | Command | Result |
|---|---|---|
| Generated pages | `uv run python tools/generate.py --check` | exit 0 |
| Documentation, generator, and release tests | `uv run pytest -q tests/unit/docs tests/unit/generator tests/unit/release` | 299 passed, 14 deselected |
| Matrix | `python3 dev-notes/cycles/PK1-P8/matrix-generator/p8-conformance-matrix-generator.py`, then an independent script over the written file | 496 rows, 496 unique; all 474 specification IDs and all 22 `docs/v1` IDs present; no unknown ID |
| Roadmap and specifications | `uv run scripts/validate-v1-spec.py` | valid, 474 normative requirements |
| Standards | `python3 .standards/standards.py check` | `company standards v2.2.0: ok` |
| Guide statements | each corrected statement run with `uv run python -m processkit` in temporary Git repositories | observations are in the pages |

Run on the candidate `d25f0450` (tree `1c0c3f9a`), which holds the
corrections for V1-01 and V1-06 to V1-09 and the corrected records;
by the integration owner's session, not by a verifier
(`cycles/PK1-P8/artifact-verification.md`):

| Check | Command or source | Result |
|---|---|---|
| Release build | `uv run python -m tools.release.build` | 23 gates passed, among them `locked-digests` (459 locked files, 635 requirement digests) and `spec-freeze` (9 versions against their tags); two byte-identical builds; nothing signed |
| Acceptance against the installed wheel, extra `server` | section 2 of the record; CPython 3.12.11, 3.13.5, 3.14.10, one after another | 1827 passed on each; 0 failed, 0 skipped, no rerun |
| Acceptance against the base install | the suite without `tests/acceptance/access`, CPython 3.12.11 | 1587 passed; `mcp serve --http` reports `cli.server-extra-missing`, exit 3 |
| First use with a read-only home directory | `version`, `init`, `create`, `validate`, one stdio session; base install, CPython 3.12.11 | all exit 0; the home directory stayed empty |
| Unit suite from source, CPython 3.13.5 | `uv run --python 3.13 pytest -q` | 1735 passed, **1 failed**, 60 deselected |
| Unit suite from source, CPython 3.14.10 | the same with 3.14 | 1735 passed, **1 failed**, 60 deselected |
| Slow unit tests, CPython 3.12.11 | `uv run pytest -q -m slow tests/unit` | 60 passed |

**The one failure** is the same on 3.13 and 3.14: the test
`test_v106_real_path_survives_a_component_that_changes` of
`tests/unit/adapters/test_adapters.py`, a test of the correction of
V1-06. `os.path.realpath` does not raise
on CPython 3.13 and 3.14 where it raises on 3.12, so
`LocalFileSystem.real_path` returns the unresolved path instead of
`/`. Classified as product, not corrected, consequence not assessed
(section 3 of the record). It is evidence against the closure of
V1-06 on two of the three supported Python versions and goes to
verification round 2 and the implementation track.

Known gaps of the validation: nothing ran on x86_64 Linux or macOS;
nothing ran on the reference host; no harness session and no real
identity provider; no verifier has seen the corrections of this
branch or of the implementation track; the performance measurement
was not repeated after the corrections; the unit suite on CPython
3.12 was not rerun in this session (1735 passed and 1 skipped are the
numbers of the merged tip); the machine was suspended during the base
acceptance run, which still passed.

## Consequences

- **Security.** The shared server is the least proven part: corrected,
  not independently re-verified. Nothing is signed, so no artifact can
  be authenticated. V1-01 (a local writer who races `fetch` could make
  it create directories outside the repository) is corrected on Linux
  and not verified; on platforms without descriptor paths an escape is
  detected afterwards, not prevented (OD-96). Reads are weaker than
  writes: a reader checks a path and then opens it by path, so a local
  writer who wins a race can make processkit read and serve a file
  outside the repository (OD-99, open, nothing accepted).
  The host steps run candidate-controlled code; that exception waits
  for the owner.
- **Compatibility.** v1 breaks every interface of v0.x and of the v1
  alpha line. The five contracts are new at version 1. No frozen
  specification, code, category, exit code, or result shape changed in
  this phase; one interim code was removed (`cli.command-unavailable`).
- **Migration.** `processkit migrate --from v0` is the only migration.
  No statement for the step from the alpha line is decided (OD-69).
- **Operation.** v0.x on `lts/v0` stays the supported default. The
  shared server uses one CPU and answers about 125 calls per second on
  the development host; the default request limits refuse a client
  that never pauses.

## Feature freeze: proposed, not declared

The integration owner **proposes** the feature freeze at the final
candidate commit, that is, the commit that verification round 2
accepts. **Declaring it is the owner's decision** (A8-08); nothing in
this note or on this branch declares it. Proposed definition
(plan-review finding 16): any new command, option, diagnostic code,
schema member, default, or template is a feature; message and fix
texts and corrections that restore conformance are not. Proposed
effect: from the owner's approval of the merge to `main`, `feat/` work
for v1.0 needs an owner decision, and a decision that changes
behaviour creates a `@v2` specification version and a new beta number.

## Documentation and examples changed

`docs/guide/` (new), `docs/reference/` (generated pages, among them
`cli.md`), `docs/release-build.md`, `docs/dependencies.md`,
`README.md`, `SECURITY.md`, `MAINTENANCE.md`, `CONTRIBUTING.md`,
`docs/v1/README.md`, `release-notes/v1.0.0-beta.1.md`, `CHANGELOG.md`.
No example changed; `examples/ticket-handling/` is the PK1-P6 result.
`roadmap.yaml` gained the `devNote` lines of PK1-P6 and PK1-P8 only.

## Open after PK1-P8

Every open item with an owner and a place. "Place" is where the work
or the decision is recorded or will land. The project has no issue for
these items yet; opening issues is part of the owner's merge approval.

### Implementation track

| Item | What is open | Place |
|---|---|---|
| V1-01, V1-06 to V1-09 | Corrected and merged (`0c77171a`); not verified | `implementation-log.md` section 9; verification round 2 |
| `real_path` on CPython 3.13 and 3.14 | Corrected and merged (`9f0160fd`, `ad763eb9`): the path is walked by the adapter itself, identical on the three versions. Before it, on 3.13 and 3.14 the item loader could read through a link that could not be resolved at that instant (a racing writer was needed). Not verified | `implementation-log.md` section 10; verification round 2 |
| A vanishing `processkit.toml` during root selection (OD-100) | `core/repository/root.py` reads an ancestor's file after an existence test without handling an error; would be `cli.internal-error`. Seen in the code, not reproduced | `src/processkit/core/repository/root.py`; before the release candidate |
| Intermittent test failures (OD-97) | `tests/unit/server/test_serve_process.py` and `test_serve_modes.py` fail in some full runs under machine load and pass alone; cause not looked for | `tests/unit/server/`; before the release candidate |
| `fetch` interrupted while Git lists references (OD-95) | Ends `failed`, exit 3, instead of `cancelled`, 130 or 143 (PK-CLI-029); a correction changes an exit code | `src/processkit/core/operations/fetch.py`; after the owner's answer to OD-95 |
| FU-07 | No real-process test for the warning `inheritance.import-unknown-upstream` at shared-server start (PK-INH-059) | `tests/unit/server/`; before the final candidate |
| H-04 for remote principals | The allowed values of a schema violation are shown to the local principal only; the shared server needs the differential non-disclosure oracle first | `src/processkit/core/operations/common.py`, `tests/unit/server/`; after the owner's answer to OD-76, because it changes what a remote caller sees |
| PK1-P5 evidence item 1 | TLS renegotiation is not executable; certificate expiry on a kept-alive connection is tested with a settable clock only (PK1-P5 plan review F-02) | `tests/unit/server/test_tls.py`; scope of a third verification round (OD-76) |
| PK1-P5 evidence item 2 | A CA bundle with a private-key block is accepted at start (hygiene) | `docs/guide/security.md` states it, or the start refuses it; scope of a third verification round (OD-76) |
| 52 low static-analysis findings | Counted, not triaged one by one (B101 36, B105 7, B110 4, B404 2, B603 3) | `tools/release/static-analysis-review.json`; triage before the final candidate; confirmation by the owner or a security reviewer (OD-82) |

### Integration owner

| Item | What is open | Place |
|---|---|---|
| Verification round 2 | Verifies the corrections of this branch and of the implementation track (V1-01, V1-06 to V1-09); classifies PK-CLI-029 (OD-95); accepts the matrix or not | `cycles/PK1-P8/verification-2.md` |
| Final candidate | The release build and the artifact runs are repeated on the candidate commit ("Validation"). The performance measurement was not repeated after the corrections. If verification round 2 asks for a change, all of them are repeated on the accepted commit | `artifact-verification.md`, `performance.md`, `host-handover.md` |
| PK-CLI-017 | First-use run with a read-only home directory | the artifact run on the final candidate |
| PK1-P7 R-03 (FU-11) | A `SKILL.md` changed after the last write of a `migrate` run is not refused; no user page states it | `docs/guide/migration.md`, "Known limitations"; the behaviour itself is the owner's (OD-87, OD-11) |
| WP8-09 | Acceptance tests for the release rows (PK-OUT-005, PK-CLI-017, PK-CLI-046, PK-COMPAT-004) were not written | acceptance track, `tests/acceptance/`; before PK1-P9 |
| Plan items not built | `tools/release/verify.py`, `matrix-record.json`, `tools/release/notes_check.py`, `release-deferrals/v1.0.0-beta.1.md`, FU-14 (the two MCP revisions compared) | PK1-P9 plan, or dropped with a recorded reason |

### Host

| Item | What is open | Place |
|---|---|---|
| Platform matrix | x86_64 Linux, macOS x86_64 and arm64, CPython 3.12 to 3.14 (PK-CLI-016, -018, -045) | `host-handover.md` section 3; WP8-10; after OD-75 |
| Platform cases | Case-insensitive filesystem, signals, terminal, file locking and replacement (PK-CLI-019, -020); no host test exists | `host-handover.md` section 3, step 9 |
| Host gate program | No program implements the lifecycle, bootstrap, and conformance cases of the host standard for the v1 package; the handover is a list of commands | `host-handover.md` section 7; to build in PK1-P9, outside the candidate; the owner records the exception for a dry run before it |
| Further evidence | `fetch` over `ssh` and from a real remote; Git versions other than 2.47.3 (OD-35) | `host-handover.md` section 3, step 10 |
| The window of the `fetch` scratch directory on macOS (OD-96) | Without descriptor paths an escape is detected afterwards, not prevented; not tested on macOS | `host-handover.md` section 3; `docs/reference/inheritance.md`, "Private directory" |
| Inputs of the release build (OD-98) | The build environment needs index access and the freeze tags | `docs/release-build.md`; `host-handover.md` |
| Documentation site | `docs-site/` describes the alpha product | A8-14 |

### Owner

| Item | What is open | Place |
|---|---|---|
| The five publication gates | A third verification round of PK1-P5 (OD-76); signing (A8-02); the output schema for validating MCP clients (OD-19); publishing with a partial platform matrix (OD-75, A8-06); the load model (OD-71, A8-03) | `baseline.md` section 5, "Decide first" |
| V-08, V-09 | Proxy fall-through and unreserved `system:` names: documented residuals with operator mitigations, or `access-control@v2` | OD-55 |
| Rows blocked by a decision | PK-PROD-013 (OD-58), PK-CLI-012 (OD-60), PK-COMPAT-002 (OD-69) | `baseline.md` section 5, "Decide next" |
| Reads that open a checked path by path (OD-99) | A local writer who swaps a checked path for a link between check and open makes processkit read through it; writes are not affected. Descriptor-based reads in the file-system port are proposed as hardening before the release candidate, or a written acceptance of the window | `baseline.md` section 5; `implementation-log.md` section 10 |
| The other decisions | 100 rows and ten ambiguities in all | `baseline.md` sections 5 and 6 |
| Security-boundary exception | The host steps run candidate-controlled code | `host-handover.md` section 7, first row |
| Feature freeze | Declare it, with its definition | this note; A8-08 |
| Merge, statuses, release | Acceptance of the matrix, the squash merge to `main`, the roadmap statuses in a separate `chore/` pull request, `release/v1.0.0-beta.1`, tag, signatures, publication | A8-12; `host-handover.md` section 5 |
