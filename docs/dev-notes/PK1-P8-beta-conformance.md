# PK1-P8 — complete beta conformance (development note)

Roadmap item: PK1-P8, "Complete beta conformance". Branch:
`feat/pk1-p8-beta`, local and unpushed. Intended reader: the product
owner and the operator of the host phase. Cycle records:
`dev-notes/cycles/PK1-P8/` (baseline, plan, plan review, plan
amendments, implementation log, performance, artifact verification,
host handover, conformance matrix, verification rounds 1 to 3,
retrospective) and `dev-notes/cycles/PK1-P5/verification-3.md`.

## 2026-11-15 State of the phase

### Status: not done; the beta is held for #220

**PK1-P8 is not done, and "beta candidate ready" is not reached.** The
roadmap status stays `planned`; this note changes no status.

**The beta is held by the owner's decision of 2026-11-14**
(`cycles/PK1-P8/baseline.md` section 5, table "Decisions of the product
owner", row "#220 sequencing"): no beta before standards delivery by pull
request (#220) is specified and implemented, as new, self-sufficient
specification versions. The work is proposed as the roadmap items
PK1-P11 to PK1-P15 (`cycles/PK1-P11/spec-architecture.md` section 6;
not yet in `roadmap.yaml`). By the owner's answer to Q5
(`cycles/PK1-P11/owner-decisions.md`) the beta also waits for real
deliveries into the pilot repositories: PK1-P9 depends on PK1-P15.

**Verification round 3**, authorized by the owner on 2026-11-14 (OD-76),
ran at `0aa6f25c` in two parts:

- PK1-P5 ([`cycles/PK1-P5/verification-3.md`](cycles/PK1-P5/verification-3.md)):
  passed with minor findings. W-01 (blocking), W-02 (major), and W-03
  of round 2 are closed by reproduction; four minor findings X-01 to
  X-04.
- PK1-P8 ([`cycles/PK1-P8/verification-3.md`](cycles/PK1-P8/verification-3.md)):
  the corrections after round 2 hold; V2-01, V2-03, OD-100, and the
  records of V2-04 are closed, V2-02 for the listing of references. No
  blocking or major finding; seven minor findings V3-01 to V3-07.

The implementation track corrected all eleven findings after the round
(X-01 to X-04, merged with `a89f03f7`; V3-01 to V3-07, merged with
`c85ae610`; `implementation-log.md` sections 12 and 13). **These
corrections are not independently verified, and no further
verification round is authorized**; PK1-P9 verifies the release
candidates again.

**Owner decisions of 2026-11-14 and 2026-11-15** answered all six
publication gates: OD-76 (third round, run), A8-02 (signing as
`security@v1` requires, in PK1-P10), OD-19 (`mcp-context-serving@v2`),
OD-75 with A8-06 (a beta with a stated partial platform matrix), OD-71
with A8-03 (request-rate load model; the reference host in PK1-P9),
and OD-99 (the remaining window of repository reads accepted). The
feature freeze is declared (A8-08). OD-101 and OD-102 are accepted as
beta behaviour. 99 of 112 owner items stay open (`baseline.md`
section 5).

What remains for PK1-P8 itself:

- **Integration owner:** the final candidate after `c85ae610` (the
  release build and the artifact runs from the wheel again, and the
  performance measurement, none repeated after the corrections of
  round 3); `CONTRIBUTING.md` still calls the feature freeze proposed;
  the plan items not built ("Open after PK1-P8").
- **Owner:** the open decisions that block rows (OD-40, OD-78, OD-90
  for PK-PROD-011 and PK-ACC-023; OD-55; OD-58; OD-60; OD-69; OD-93),
  the interim readings, the security-boundary exception of the host
  steps, the acceptance of the matrix, and the merge to `main`.
- **Host:** the platform matrix on x86_64 Linux and macOS (WP8-10), or
  the recorded exception that OD-75 allows; the macOS window of the
  `fetch` scratch directory (OD-96).
- **Not verified:** the corrections after round 3 (X-01 to X-04, V3-01
  to V3-07).

The definition is `baseline.md` section 3. State of its nine
conditions after verification round 3, its corrections, and the
owner's decisions:

| # | Condition | State | Open |
|---|---|---|---|
| 1 | Every row has one status and evidence; none partially satisfied or silently open | **not held** | Seven rows are partially satisfied: PK-CLI-016, -017, -018, -045 and PK-REL-002 (host, WP8-10, PK1-P9; OD-75 allows a recorded exception), PK-PERF-003 (`mcp-context-serving@v2` with the request-rate model, OD-71, then the reference host), PK-REL-001 (tag and signatures, PK1-P10). Six rows are corrected after round 3 and not verified (PK-STORE-013, PK-CLI-029, PK-ACC-014, -036, -038, PK-TEST-006). Every row has one status, evidence, and a named closer |
| 2 | PK1-P1 to PK1-P7 verified; no blocking or major finding open | **held**, with unverified minor corrections | Round 3 closed W-01 to W-03 of PK1-P5 and V2-01 (major) of PK1-P8; it found no blocking or major finding. Its eleven minor findings are corrected and not independently verified. The remaining read window is accepted (OD-99); macOS is the host's (OD-96) |
| 3 | Suites pass from source and from the wheel, CPython 3.12 to 3.14, Linux arm64 | held for `75e761a1`; not repeated from the wheel for `c85ae610` | Round 3 ran the unit suites on three interpreters and the acceptance suite on 3.12 from source at `0aa6f25c`. After the corrections the implementation track ran them from source (section 13: 1807/1808 unit tests per interpreter, 1827 acceptance tests on 3.12), not from the wheel. The final candidate repeats the artifact runs |
| 4 | Release build from a clean tree, fails closed | held for `75e761a1` | V2-03 closed in round 3; V3-07 (a duplicated pin) corrected (`b8df433c`), not verified, and the build was not run again after it; the residuals of OD-98 are recorded |
| 5 | PK-PERF-001 to -003 measured by the method on the development host | held | Not repeated after the corrections. OD-71 decided the request-rate model, under which the development host met the objectives; PK-PERF-003 stays open until `mcp-context-serving@v2` is implemented and measured |
| 6 | Documentation and notes describe observed behaviour | held, with one stale statement | V3-03 (changed outcomes, the lock sentence) corrected in `CHANGELOG.md`, the release notes, and the troubleshooting page, not verified. The release notes now state the accepted OD-99 window and the OD-101 and OD-102 behaviours and that the beta waits for #220. `CONTRIBUTING.md` still calls the feature freeze proposed |
| 7 | Verification accepts the matrix; dev note and roadmap links exist | held as round 3 states it, with six rows changed since | Round 3 gave the row classifications to apply (PK1-P5 "Counts"; PK1-P8 "Matrix rows whose status should change"); they are applied. Six rows changed after the round ("corrected, closure not independently verified"). The dev note and both `devNote` links exist |
| 8 | Feature freeze declared | **held** | Declared by the owner on 2026-11-14 (A8-08). It admits #220 and OD-19 and holds against anything else; every contract change is a new, self-sufficient specification version |
| 9 | Host handover names every check the container could not run | held | `host-handover.md` is fit for a host dry run on `75e761a1` only; the security-boundary exception (section 7) waits for the owner |

### Scope

In scope: one conformance matrix over all rows; the owned follow-ups;
hardening inside the frozen contract; a release build of the v1 Python
package; artifact-based verification; the performance measurement;
documentation from observed behaviour; draft release notes; the owner
decisions as one list; a host handover. Not in scope: features,
release candidates, signing, tags, publication, the merge to `main`
(`baseline.md` section 2).

### What was delivered

| Deliverable | Where | State |
|---|---|---|
| Integrated branch | `feat/pk1-p8-beta`: the phase branches of PK1-P1 to PK1-P7 and the PK1-P8 tracks, merged without squashing; more than 180 commits ahead of `main` (`ee2efce4`) | PK1-P5 entered through entry gate E0 with both verification reports |
| Release build (WP8-01) | `tools/release/`, `docs/release-build.md` | 23 gates since the correction of V1-09 (22 before); clean tree; stamped `sourceCommit`; wheel and source distribution with allow-listed content; `SHA256SUMS`; CycloneDX bill of materials; advisory, static-analysis, secret, and license gates; two byte-identical builds; nothing signed |
| Artifact verification (WP8-02) | `cycles/PK1-P8/artifact-verification.md` | At `75e761a1`, Linux arm64: the acceptance suite against the installed wheel with the extra `server` on CPython 3.12.11, 3.13.5, and 3.14.10, 1827 passed each; the base install on 3.12.11, 1587 passed; the unit suite from source passed on all three versions; no failure |
| Performance record (WP8-03) | `cycles/PK1-P8/performance.md`, `tools/perf/` | By the method of the specification on the development host: the stdio objectives met; the cached objective of the shared server not met under the literal closed loop (p95 469 ms with 50 principals), met under a request-rate reading; causes classified |
| Hardening and follow-ups (WP8-05, WP8-06) | `cycles/PK1-P8/implementation-log.md` | FU-01, FU-04, FU-10, FU-13, real-signal tests, schema fixtures, H-04 (local principal), H-05, H-08 done; contract unchanged |
| Beta documentation (WP8-07) | `docs/guide/` (eleven pages), `docs/reference/` (generated), `README.md`, `SECURITY.md`, `MAINTENANCE.md`, `CONTRIBUTING.md` | Written from observed behaviour; corrected after verification round 1 |
| Release-notes draft (WP8-04) | `release-notes/v1.0.0-beta.1.md`, `CHANGELOG.md` `Unreleased` | Draft; the release commit finalizes both |
| Conformance matrix | `cycles/PK1-P8/conformance-matrix.md` with its generator in `matrix-generator/` (`--check` compares) | 496 rows; the row corrections of round 2 and the row classifications of round 3 applied; six rows corrected since, not verified |
| Owner-decision list | `cycles/PK1-P8/baseline.md` section 5 | 102 rows and ten ambiguities; 13 decided on 2026-11-14 and 2026-11-15, 99 open |
| Host handover | `cycles/PK1-P8/host-handover.md` | Fit for a host dry run on `75e761a1` only; not a publication handover |

Matrix counts for `c85ae610`: 421 satisfied, 40 satisfied under an
interim reading, 6 corrected after round 3 without an independent
verification of the correction (PK-ACC-014, -036, -038, PK-TEST-006;
PK-STORE-013, PK-CLI-029), 7 partially satisfied, 6 blocked by an
owner decision, 7 deferred to the host, PK1-P9, or PK1-P10, 7
specification inconsistencies, 2 not applicable. The statuses are the
verifiers' statements (round 3 for the rows it names), except the six
rows whose code changed after round 3; rows that an owner decision
resolves cite it. The 94 rows delivered by PK1-P5 no longer carry the
qualifier "closure not independently verified (OD-76)". Before round 3
(`9b453f70`): 422, 41, 6, 6, 9, 3, 7, 2.

### Decisions and deviations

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
- From WP8-02: `tools/release/verify.py`, `matrix-record.json`, and
  `tools/release/notes_check.py` do not exist. The first-use run with
  a read-only home directory was done by hand (`artifact-
  verification.md` section 2), not by a tool.
- From WP8-08: `release-deferrals/v1.0.0-beta.1.md` was not written;
  the evidence task FU-14 has no record; no `integration-loop-<n>.md`
  exists for this phase.
- From plan-review finding 7: the producer-side conformance cases of
  the host standard were not run, and no host gate program exists.
- FU-02, FU-11, the `fsck` code, and H-03 were not changed, because
  each is an observable change that the contract does not cover; they
  are owner decisions (OD-60, OD-87, OD-85, OD-86).

### Validation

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

Run on the candidate `75e761a1` (tree `14704f23`), which holds the
corrections after verification round 2 (`9b453f70`) and the corrected
records; by the integration owner's session, not by a verifier
(`cycles/PK1-P8/artifact-verification.md`). Round 2 re-read the
earlier runs at `ef6b43a4` and ran its own spot checks there.

| Check | Command or source | Result |
|---|---|---|
| Release build | `uv run python -m tools.release.build` | 23 gates passed, among them `locked-digests` (459 locked files, 635 requirement digests, each against its pinned version) and `spec-freeze` (9 versions against their tags); two byte-identical builds; nothing signed |
| Acceptance against the installed wheel, extra `server` | section 2 of the record; CPython 3.12.11, 3.13.5, 3.14.10, one after another | 1827 passed on each; 0 failed, 0 skipped, no rerun |
| Acceptance against the base install | the suite without `tests/acceptance/access`, CPython 3.12.11 | 1587 passed; `mcp serve --http` reports `cli.server-extra-missing`, exit 3, on all three versions |
| First use with a read-only home directory | `version`, `init`, `create`, `validate`, one stdio session | all exit 0 and the home directory stayed empty on CPython 3.12.11, 3.13.5, and 3.14.10 |
| Unit suite from source, CPython 3.12.11 | `uv run --python 3.12 pytest -q` | 1772 passed, 1 skipped (needs 3.13), 87 deselected |
| Unit suite from source, CPython 3.13.5 | the same with 3.13 | 1773 passed, 87 deselected |
| Unit suite from source, CPython 3.14.10 | the same with 3.14 | 1773 passed, 87 deselected |
| Slow unit tests, CPython 3.12.11 | `uv run --python 3.12 pytest -q -m slow tests/unit` | 87 passed |

No failure, and no run was paused by the host: for each run the
wall-clock span equals the duration `pytest` measured.

Verification round 3 at `0aa6f25c` (the code of `9b453f70`, the same
product code as `75e761a1`), the numbers of the verifiers:

| Check | Source | Result |
|---|---|---|
| PK1-P5 part | `cycles/PK1-P5/verification-3.md` | `tests/acceptance/access` and `tests/unit`: 2012 passed, 1 skipped, 87 deselected; about 120 probe server starts; W-01 to W-03 closed |
| PK1-P8 part | `cycles/PK1-P8/verification-3.md` | unit suites 1772 passed and 1 skipped (3.12.11), 1773 passed (3.13.5, 3.14.10); acceptance 1827 passed (3.12.11); 99,564 swept and 7,200 racing CLI runs, 12,900 MCP stdio calls, 3,000 OD-100 runs, no leak and no exit 5 |

After the corrections of round 3, by the implementation track at
`f662269e` (`implementation-log.md` section 13; section 12 for the
PK1-P5 part), from the source tree: 1807 unit tests passed and 1
skipped on CPython 3.12.11, 1808 passed on 3.13.5 and on 3.14.10, 1827
acceptance tests passed on 3.12.11; `tools/generate.py --check`,
`ruff`, and `uv lock --check` clean.

Known gaps of the validation: nothing ran on x86_64 Linux or macOS;
nothing ran on the reference host; no harness session and no real
identity provider; the corrections after verification round 3 (X-01
to X-04, V3-01 to V3-07) are not independently verified, and the runs
after them are no verification of them; neither the release build nor
the artifact runs from the wheel nor the performance measurement were
repeated after those corrections.

### Consequences

- **Security.** The shared server passed its third independent
  verification round with minor findings only; their corrections
  (X-01 to X-03) are not verified. Nothing is signed yet, so no
  artifact can be authenticated; signing is PK1-P10 work (A8-02).
  V1-01 (a local writer who races `fetch` could make it create
  directories outside the repository) is verified closed on Linux in
  round 2; on platforms without descriptor paths an escape is detected
  afterwards, not prevented (OD-96). Reads of repository files walk
  from the root by descriptor as writes do (V2-01, closed in round 3);
  the checks before a read and the serving stamps still go by path,
  which can change metadata or a diagnostic, not content. The owner
  accepted that window for the beta (OD-99). The host steps run
  candidate-controlled code; that exception waits for the owner.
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

### Feature freeze: declared by the owner

The integration owner proposed the feature freeze; **the owner declared
it on 2026-11-14** (A8-08; `cycles/PK1-P8/baseline.md` section 5).
Definition as proposed (plan-review finding 16): any new command,
option, diagnostic code, schema member, default, or template is a
feature; message and fix texts and corrections that restore
conformance are not. Effect as decided: a decision that changes
behaviour from now on needs a new specification version; the freeze
admits #220 (standards delivery) and OD-19 and holds against anything
else; every contract change is a new, self-sufficient version
(`v<N+1>` as a full copy, or a new slug at `v1`), never an amendment.
`CONTRIBUTING.md` still says that the freeze is proposed and not
declared; correcting it is open for the integration owner.

### Documentation and examples changed

`docs/guide/` (new), `docs/reference/` (generated pages, among them
`cli.md`), `docs/release-build.md`, `docs/dependencies.md`,
`README.md`, `SECURITY.md`, `MAINTENANCE.md`, `CONTRIBUTING.md`,
`docs/v1/README.md`, `release-notes/v1.0.0-beta.1.md`, `CHANGELOG.md`.
No example changed; `examples/ticket-handling/` is the PK1-P6 result.
`roadmap.yaml` gained the `devNote` lines of PK1-P6 and PK1-P8 only.

### Open after PK1-P8

Every open item with an owner and a place. "Place" is where the work
or the decision is recorded or will land. The project has no issue for
these items yet; opening issues is part of the owner's merge approval.

#### Implementation track

| Item | What is open | Place |
|---|---|---|
| X-01 to X-04, V3-01 to V3-07 | Corrected and merged (`a89f03f7`, `c85ae610`); not independently verified, and no further verification round is authorized | `implementation-log.md` sections 12 and 13; PK1-P9 verifies the release candidates again |
| Intermittent test failures (OD-97) | `tests/unit/server/test_serve_process.py` and `test_serve_modes.py` fail in some full runs under machine load and pass alone; cause not looked for | `tests/unit/server/`; before the release candidate |
| FU-07 | No real-process test for the warning `inheritance.import-unknown-upstream` at shared-server start (PK-INH-059) | `tests/unit/server/`; before the final candidate |
| H-04 for remote principals | The allowed values of a schema violation are shown to the local principal only; the shared server needs the differential non-disclosure oracle first | `src/processkit/core/operations/common.py`, `tests/unit/server/`; a change of what a remote caller sees is a feature under the freeze (A8-08) and needs an owner decision |
| PK1-P5 evidence item 1 | TLS renegotiation is not executable; certificate expiry on a kept-alive connection is tested with a settable clock only (PK1-P5 plan review F-02) | `tests/unit/server/test_tls.py`; round 3 does not report on it |
| PK1-P5 evidence item 2 | A CA bundle with a private-key block is accepted at start (hygiene) | `docs/guide/security.md` states it, or the start refuses it; round 3 does not report on it |
| 52 low static-analysis findings | Counted, not triaged one by one (B101 36, B105 7, B110 4, B404 2, B603 3) | `tools/release/static-analysis-review.json`; triage before the final candidate; confirmation by the owner or a security reviewer (OD-82) |

#### Integration owner

| Item | What is open | Place |
|---|---|---|
| Final candidate | The release build and the artifact runs ran on `75e761a1`, before the corrections of round 3; they are repeated on the final candidate after `c85ae610`. The performance measurement was not repeated after the corrections. Any later change to product code needs them again, and the release commit needs them once more | `artifact-verification.md`, `performance.md`, `host-handover.md` |
| `CONTRIBUTING.md` | Still says that the feature freeze is proposed and not declared | `CONTRIBUTING.md`; the owner declared it on 2026-11-14 (A8-08) |
| PK1-P7 R-03 (FU-11) | A `SKILL.md` changed after the last write of a `migrate` run is not refused; no user page states it | `docs/guide/migration.md`, "Known limitations"; the behaviour itself is the owner's (OD-87, OD-11) |
| WP8-09 | Acceptance tests for the release rows (PK-OUT-005, PK-CLI-017, PK-CLI-046, PK-COMPAT-004) were not written | acceptance track, `tests/acceptance/`; before PK1-P9 |
| Plan items not built | `tools/release/verify.py`, `matrix-record.json`, `tools/release/notes_check.py`, `release-deferrals/v1.0.0-beta.1.md`, FU-14 (the two MCP revisions compared) | PK1-P9 plan, or dropped with a recorded reason |

#### Host

| Item | What is open | Place |
|---|---|---|
| Platform matrix | x86_64 Linux, macOS x86_64 and arm64, CPython 3.12 to 3.14 (PK-CLI-016, -018, -045); OD-75 allows the beta with Linux arm64 and a recorded exception | `host-handover.md` section 3; WP8-10 |
| Platform cases | Case-insensitive filesystem, signals, terminal, file locking and replacement (PK-CLI-019, -020); no host test exists | `host-handover.md` section 3, step 9 |
| Host gate program | No program implements the lifecycle, bootstrap, and conformance cases of the host standard for the v1 package; the handover is a list of commands | `host-handover.md` section 7; to build in PK1-P9, outside the candidate; the owner records the exception for a dry run before it |
| Further evidence | `fetch` over `ssh` and from a real remote; Git versions other than 2.47.3 (OD-35) | `host-handover.md` section 3, step 10 |
| The window of the `fetch` scratch directory on macOS (OD-96) | Without descriptor paths an escape is detected afterwards, not prevented; not tested on macOS | `host-handover.md` section 3; `docs/reference/inheritance.md`, "Private directory" |
| Inputs of the release build (OD-98) | The build environment needs index access and the freeze tags | `docs/release-build.md`; `host-handover.md` |
| Documentation site | `docs-site/` describes the alpha product | A8-14 |

#### Owner

| Item | What is open | Place |
|---|---|---|
| Decided on 2026-11-14 and 2026-11-15 | OD-76 (third round, run), A8-02, OD-19, OD-75 with A8-06, OD-71 with A8-03, OD-99, A8-08, OD-95 and OD-100 (verified in round 3), OD-101, OD-102; the beta held for #220 | `baseline.md` section 5, table "Decisions of the product owner" |
| Standards delivery (#220) | Specify and implement it as new specification versions before any beta; proposed roadmap items PK1-P11 to PK1-P15; the trigger model (Q4) is open | `cycles/PK1-P11/spec-architecture.md`, `cycles/PK1-P11/owner-decisions.md` |
| V-08, V-09 | Proxy fall-through and unreserved `system:` names: documented residuals with operator mitigations, or `access-control@v2` | OD-55 |
| Rows blocked by a decision | PK-PROD-011 and PK-ACC-023 (OD-40, OD-78, OD-90), PK-PROD-013 (OD-58), PK-CLI-012 (OD-60), PK-COMPAT-002 (OD-69), PK-PERF-002 (OD-93) | `baseline.md` section 5, "Decide next" |
| The other decisions | 99 of 112 items open (93 rows, six ambiguities) | `baseline.md` sections 5 and 6 |
| Security-boundary exception | The host steps run candidate-controlled code | `host-handover.md` section 7, first row |
| Merge, statuses, release | Acceptance of the matrix, the squash merge to `main`, the roadmap statuses in a separate `chore/` pull request, `release/v1.0.0-beta.1`, tag, signatures, publication | A8-12; `host-handover.md` section 5 |
