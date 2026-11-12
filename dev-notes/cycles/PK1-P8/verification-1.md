# PK1-P8 — independent implementation verification, round 1

Gate: §8 and §9 of `.standards/spec-driven-development-cycle.md`.
Verifier: Claude Opus 5.5 (`claude-opus-5-5`, Anthropic), not an author
of the code, the tests, or the records of this cycle. Branch
`feat/pk1-p8-beta` at `c147aa87`, worktree clean. Date: 2026-11-12.
Host: the development container (Linux aarch64, Debian 13, Git 2.47.3,
CPython 3.12.11 and 3.13.5). Governing records: `baseline.md` (section
3, definition of "beta candidate ready"), `plan.md` as amended by
`plan-amendments.md`, and its finding F3.

Two helper agents ran under this verification: one ran the quick start
and journeys 1, 2, 3, 4, 5, 7 from the installed wheel and checked the
guide pages; one sampled the owner-decision list. Their claims that are
used below were re-checked by the verifier where marked "re-checked";
two of their claims were wrong and are not used (section 6).

Scripts and logs (session storage, not in the repository) are under
`/tmp/claude-1000/-workspace/14787579-6889-4ce9-b1f4-35e1fe11af39/scratchpad/ver/`,
written `$V` below: `repro/` (reproductions), `attack.sh` (gate
attacks), `race-*.log`, `unit.log`, `slow.log`, `build1.log`. The
helper transcripts are under `.../scratchpad/docsver/` and
`.../scratchpad/odver/`.

## Verdict

**Beta candidate ready: no.**

Conditions 3, 4, 5, and 9 of `baseline.md` section 3 hold. Conditions
1, 2, 7, and 8 do not hold, and condition 6 holds only in part:

1. The conformance matrix was never regenerated after its first commit
   (`d47f89ed`). It still describes the branch before E0, the PK1-P5
   corrections, the hardening, the release build, the artifact runs,
   and the measurement. Plan-review F2 (three PK-PROD rows) and F3 (the
   qualifier "closure not independently verified") were not applied.
   136 rows need a correction (section "Matrix corrections"). The
   matrix cannot be accepted in this state (blocking, V1-B1).
2. PK1-P5 is "corrected, not independently re-verified". That is the
   owner's matter (a third round, OD-76) and is stated correctly in the
   release notes, the changelog, the guide, and the host handover; the
   matrix and the baseline still describe an older, different state.
3. The ancestor-directory race (FU-01) is closed for every write of the
   write pipeline and for the blob and manifest writes of the upstream
   cache, but not for the private Git directory of `fetch`, which is
   created and written by path. A link swapped in for `.processkit` or
   `.processkit/upstreams` while `fetch` runs makes processkit and Git
   create a bare repository, hook and work directories, and output
   files outside the repository (major, V1-01).
4. The mandatory re-verification targets of F3 are otherwise closed:
   PK1-P2 round-2 items R-01, R-02, R-03 (`format` half), R-04, and Git
   status failing closed; PK1-P4 R-01; PK1-P7 R-02 as changed in P8.
5. The release build is sound and fails closed on every input the work
   order names except two that a maintainer would have to commit
   deliberately (a frozen file edited together with its `FREEZE.sha256`;
   a false digest in `uv.lock`); both are minor.
6. The documentation journeys run as written; one statement of the
   shared-server guide is false (anonymous access as an authenticator,
   major V1-03), the release notes misstate the performance record
   (major V1-04), and there are minor errors.
7. The PK1-P8 dev note, the roadmap evidence links of PK1-P6 and PK1-P8,
   and the feature-freeze declaration do not exist (V1-05).

Nothing in this report reviews the security design of PK1-P5; the
PK1-P5 rows are classified by its records only.

## Conditions of "beta candidate ready" (`baseline.md` section 3)

| # | Condition | State | Evidence |
|---|---|---|---|
| 1 | Every row has one status and an evidence pointer; no row partially satisfied or silently open | **not held** | V1-B1; matrix still 493 rows, 10 "partially satisfied", 12 "deferred to P8 work package", none of the F3 qualifiers |
| 2 | PK1-P1 to PK1-P7 verified; no blocking or major finding open; every report on the branch | **not held** | PK1-P5 corrected, not independently re-verified (OD-76); V1-01 is a new major finding in the PK1-P2/PK1-P4 write path. Reports of all phases are on the branch |
| 3 | Unit and acceptance suites pass without unexplained skips, from source and from the installed wheel, CPython 3.12 to 3.14, Linux arm64 | held | `artifact-verification.md` (logs in `scratchpad/p8av`, JUnit counts re-read); `src/` unchanged since the tested `5763ed60`; re-run here: unit 1694 passed, 1 skipped (needs 3.13), 10 slow release tests passed; 248 acceptance tests (`security`, `repository_storage`) against the wheel of `c147aa87` on 3.13 from a runner that cannot import `processkit` |
| 4 | Release build from a clean tree, fails closed, stamp, artifacts with reviewed content, checksums, SBOM, unsigned | held | Section 3; minor V1-08, V1-09 |
| 5 | PK-PERF-001 to -003 measured by the method on the development host and recorded | held | `performance.md`; arithmetic re-computed from the raw files |
| 6 | README, documentation, changelog, release notes describe observed behaviour; notes with tested platforms, breaking changes, known limitations | **in part** | V1-03, V1-04, V1-10, V1-11, V1-12 |
| 7 | Independent verification accepts the matrix; dev note and roadmap evidence links exist | **not held** | this report does not accept the matrix (V1-B1); no `dev-notes/PK1-P8-*.md`; `roadmap.yaml` PK1-P6 and PK1-P8 have no `devNote` (V1-05) |
| 8 | Feature freeze declared | **not held** | no declaration in any record; `CONTRIBUTING.md:16` says "feature freeze preparation" |
| 9 | Host handover names every check the container could not run | held | `host-handover.md`; minor V1-13 |

## Matrix corrections

The matrix of `conformance-matrix.md` at `c147aa87`. My script
(`$V/ids.py`): 474 normative IDs in the nine `requirements.md` files
(HTML comments removed, all unique); `docs/v1` adds 22 IDs that no
specification defines: PK-ARCH-001, -002, -010 to -015, PK-TEST-001 to
-008, PK-REL-001 to -003, **and PK-PROD-002, -013, -024**. The matrix
has 493 rows, all unique, none unknown. The three PK-PROD rows that
plan-review F2 asked for are missing; the matrix should have 496 rows.
No row carries the F3 qualifier. The file has one commit (`d47f89ed`);
section 1 still says the PK1-P5 report is not on the branch, and the
section 3 documentation table lists surfaces as "missing" that exist.

Status values below use the vocabulary of the matrix plus the value
"blocked by an owner decision" that `plan-amendments.md` F5 introduced.
"P8 v1" is this report.

### Rows whose status changes (38)

| ID | Matrix now | Correct status | Evidence found |
|---|---|---|---|
| PK-PROD-002 | missing | satisfied | wheel holds `processkit/` only (ontology, schemas, templates, validation, serving); no governance content; gate `artifact-content`; P8 v1 section 3 |
| PK-PROD-013 | missing | blocked by an owner decision: OD-58 | dogfooding not done (P6 dev note) |
| PK-PROD-024 | missing | satisfied | inspection: dependencies `jsonschema`, `pyyaml` (+ `cryptography`, `h11`, `pyjwt`); no model runtime, no agent loop; P8 v1 |
| PK-CLI-012 | partially satisfied | blocked by an owner decision: OD-60 (second half of P2 R-03; FU-02 not contract-neutral) | P8 implementation log section 3 |
| PK-STORE-013 | satisfied | partially satisfied | FU-01 closed for the write pipeline and the cache blobs; open for the private Git directory of `fetch` (V1-01) |
| PK-CLI-016 | deferred to P9, P10, or host | partially satisfied: Linux arm64 done; x86_64 Linux and macOS: host (WP8-10) | `artifact-verification.md` section 2 |
| PK-CLI-018 | deferred to P9, P10, or host | partially satisfied: as PK-CLI-016 | same |
| PK-CLI-045 | deferred to P9, P10, or host | partially satisfied: CPython 3.12, 3.13, 3.14 on Linux arm64; other targets host | same |
| PK-CLI-017 | satisfied | partially satisfied: artifact half shown on Linux arm64 with `PATH` of `git` and `openssl` and an empty home; read-only home and other targets open | `artifact-verification.md` section 6; `DEFERRED-part2.md` |
| PK-CLI-046 | deferred to P8 work package: WP8-04 | satisfied (draft notes; the release commit finalizes) | `release-notes/v1.0.0-beta.1.md` "Tested platforms" equals `artifact-verification.md` |
| PK-CLI-047 | deferred to P8 work package: WP8-01, WP8-04 | satisfied | one pure wheel, no Windows artifact; notes state it |
| PK-OUT-005 | deferred to P8 work package: WP8-01 | satisfied | `version -o json` of the installed wheel reports `sourceCommit` `c147aa87…`; build record binds commit and tree; OD-70 stays open for provenance after the squash |
| PK-OUT-008 | partially satisfied | satisfied | P5 verification-2 (V-06 fixed) |
| PK-PERF-001 | deferred to P8 work package: WP8-03 | blocked by an owner decision: A8-03 (reference host); development host: met | `performance.md` section 1 |
| PK-PERF-002 | deferred to P8 work package: WP8-03 | blocked by an owner decision: A8-03; development host: met in the steady state | same; two-second change window (section 5.7 there) |
| PK-PERF-003 | deferred to P8 work package: WP8-03 | blocked by owner decisions A8-03 and OD-71; development host: cached objective not met under the literal closed loop (p95 469 ms) | same; raw `http-literal-up2.json` |
| PK-PERF-004 | deferred to P9, P10, or host | blocked by an owner decision: A8-03 | `performance.md` |
| PK-PROD-011 | partially satisfied (V-02 to V-04) | corrected (W-01), closure not independently verified (OD-76) | P5 verification-2; P5 plan amendments "Closure state" |
| PK-ACC-023 | partially satisfied (V-02 to V-04) | corrected (W-01), closure not independently verified (OD-76) | same |
| PK-ACC-014 | partially satisfied (V-01) | satisfied | P5 verification-2 |
| PK-ACC-038 | partially satisfied (V-01) | corrected (W-03), closure not independently verified (OD-76) | P5 verification-2; closure state |
| PK-ACC-026 | partially satisfied (V-05) | satisfied under an interim reading: N-38 | P5 verification-2; P5 PA "Open for the owner" |
| PK-ACC-053 | partially satisfied (V-05) | satisfied under an interim reading: N-38 | same |
| PK-SEC-022 | partially satisfied (V-06) | satisfied | P5 verification-2 |
| PK-SEC-010 | deferred to P9, P10, or host | blocked by an owner decision: A8-02 | build record `signatures.present: false` |
| PK-SEC-030 | deferred to P9, P10, or host | blocked by an owner decision: A8-02 | same |
| PK-SEC-011 | deferred to P8 work package: WP8-01 | satisfied (minor V1-09: digests are checked for presence, not truth) | gates `lock-check`, `immutable-inputs`, `dependency-record`, `license-review`; P8 v1 section 3 |
| PK-SEC-012 | deferred to P8 work package: WP8-01 | satisfied | gate `security-policy`; `SECURITY.md` |
| PK-SEC-031 | deferred to P8 work package: WP8-01 | satisfied | gate `lock-check` fails on a changed specifier (P8 v1 section 3) |
| PK-SEC-025 | satisfied | satisfied under an interim reading: D5-05 (OD-54) | plan review "Matrix rows to correct" |
| PK-COMPAT-002 | deferred to P8 work package: WP8-04 | blocked by an owner decision: OD-69 (A8-09) | notes "Relative to the v1 alpha line" |
| PK-COMPAT-004 | deferred to P8 work package: WP8-04 | satisfied (draft notes) | notes "Breaking changes", "Relative to v0.x" |
| PK-COMPAT-005 | deferred to P8 work package: WP8-04 | satisfied (draft notes) | notes classify every change as breaking |
| PK-TEST-006 | partially satisfied | corrected, closure not independently verified (OD-76) | P5 verification-2; closure state |
| PK-REL-001 | deferred to P9, P10, or host | partially satisfied: clean-tree build, checksums, SBOM shown; tag and signatures blocked (A8-02) | P8 v1 section 3 |
| PK-REL-002 | deferred to P9, P10, or host | partially satisfied: mechanism shown on Linux arm64 for a development candidate; candidates are PK1-P9 | `artifact-verification.md`; P8 v1 section 4 |
| PK-MODEL-001 | satisfied | satisfied (release-file half now shown) | `processkit/_data/ontology-registry.json` in the wheel; `artifact-content` |
| PK-MODEL-005 | satisfied | satisfied (release-file half now shown) | same |

PK-MODEL-001 and -005 keep their status, but the plan review had asked
for "deferred to WP8-01"; the matrix must state the release-file
evidence either way.

### Rows whose status stays and whose evidence is stale or missing (23)

| ID | Correct status | Evidence to add |
|---|---|---|
| PK-CLI-013 | satisfied | P2 R-03 `format` half re-verified in P8 v1 (`cli.plan-stale` on `processkit.toml`); was "partially satisfied until verified" in the plan review |
| PK-SEC-004, PK-CLI-027, PK-OUT-001, PK-CLI-055 | satisfied (closure verified in P8 v1) | P2 R-02 re-verified; for PK-CLI-027 see minor V1-06 (internal error under a racing swap) |
| PK-STORE-001 | satisfied under an interim reading: OD-04 | P2 R-04 re-verified: `storage.undeclared-path`, category `usage`, exit 2 |
| PK-INH-041 | satisfied under an interim reading: the R-01 reading of the P4 implementation log (add it to the owner list, V1-12) | P4 R-01 re-verified in P8 v1 |
| PK-CLI-036 | satisfied under an interim reading: OD-05 | FU-10 re-verified in P8 v1 |
| PK-CLI-029 | satisfied | real-signal tests `tests/unit/cli/test_real_signals.py` (`52cbcb87`) |
| PK-TEST-001 | satisfied | fixtures for every published schema (`f6d534d5`, `tests/unit/generator/test_schema_fixtures.py`, passes); the plan review had asked for "partially satisfied" before this evidence |
| PK-TEST-002, PK-TEST-008 | satisfied (classified in P8 v1) | ontology generator and registry tests in `tests/unit/ontology`; temporary repositories and `clean_env` in both suites |
| PK-ARCH-001, -014, -015 | satisfied (classified in P8 v1) | `requires-python >=3.12`, only Python in the package; cache under `.processkit/` rebuilt by `fetch`; journeys run in a clean environment without any other product |
| PK-ARCH-002 | satisfied, weak evidence | no file of `src/processkit` is byte-identical to a Python file under `archive/`; nothing stronger was checked |
| PK-STORE-030 | satisfied | remove it from WP8-01 (plan review) |
| PK-ACC-012, -035, -037 | satisfied | contract behaviour restored (`36b73c8b`), P5 verification-2 |
| PK-ACC-039 | specification inconsistency: V-08 (OD-55) | P5 verification-2 instead of round 1 |
| PK-CLI-019, PK-CLI-020 | deferred to host (WP8-10) | rationale: macOS, case-insensitive filesystem; the matrix says "P9, P10, or host" |

### PK1-P5 evidence pointers (75 further rows)

Every row that cites "P5 verification-1 (round 1, at `8f797c29`)" must
cite `dev-notes/cycles/PK1-P5/verification-2.md` and the closure state
of `dev-notes/cycles/PK1-P5/plan-amendments.md`. Rows that PK1-P5
delivers (all `PK-ACC-*` rows, and the `PK-SEC-*`, `PK-MCP-*`,
`PK-INH-*`, and `PK-ARCH-*` rows below where P5 is a deliverer) must
carry the qualifier "PK1-P5 closure not independently verified
(OD-76)", so that no PK1-P5 row reads as accepted:

PK-ACC-001, -010, -011, -013, -015, -016, -017, -018, -020, -021, -022,
-024, -025, -027, -030, -031, -032, -033, -034, -036, -040, -041, -042,
-043, -044, -045, -046, -047, -048, -049, -050, -051, -052, -054, -055;
PK-ARCH-010, -011; PK-INH-030, -031, -059, -060, -061; PK-MCP-002,
-040, -041, -044, -045, -051, -054, -057, -071, -077, -080, -081, -088,
-091; PK-MODEL-050; PK-OUT-003; PK-PROD-004, -005; PK-SEC-001, -005,
-013, -014, -015, -016, -017, -019, -020, -021, -023, -024, -026, -027,
-029.

Total: 136 distinct rows (38 + 23 + 75). In addition the count tables
of sections 2 and 3, the bottom line, section 1 ("the PK1-P5 report is
not on this branch"), and the documentation table of section 3 are
stale and must be regenerated.

## Findings

### V1-B1 — blocking — the conformance matrix describes another branch

Reproduction:
`git log --oneline -- dev-notes/cycles/PK1-P8/conformance-matrix.md`
prints one commit, `d47f89ed`; `python3 $V/ids.py` reports 493 rows and
the three missing PK-PROD IDs; `grep -c "not independently"
conformance-matrix.md` prints 0.

Observed: the matrix still says "fix `62276557` is not merged here"
(an ancestor of `HEAD`), classifies PK-OUT-008, PK-SEC-022, PK-ACC-014
as partially satisfied (satisfied in P5 verification-2), lists rows as
deferred to P8 work packages that are done, and presents 71 PK1-P5
rows as plainly "satisfied" on round-1 evidence.

Expected: `plan-amendments.md` F2, F3, F5 applied; one status per row
from the records at the commit that is verified (`baseline.md` section
3, condition 1; cycle §10 "the conformance matrix is accepted").

### V1-01 — major — `fetch` writes through a swapped ancestor

Contract: `repository-storage@v1` PK-STORE-013 (a path that "escapes
through a symlink" is rejected); FU-01 as recorded in
`implementation-log.md` ("every component below [the root is opened]
relative to the descriptor of its parent, without following a link");
`docs/reference/inheritance.md` "Git" (every command runs in a private
directory under `.processkit/upstreams/v1/tmp/`, "which is removed
afterwards").

Code: `src/processkit/adapters/git_fetch.py` `_open` checks
`os.path.islink` per component and then creates the components with
`os.mkdir` by path; `_Run.__init__` creates `hooks/` and `work/` with
`os.makedirs` by path; `out-*`/`err-*` files are opened by path; Git
gets `--git-dir=<path>`. Only `adapters/upstream_cache_fs.py` (blobs,
manifests, refs) walks by descriptor.

Reproduction (`$V/repro/race.py`, installed wheel, CPython 3.12): a
project with one local upstream, fetched once. Per iteration the blobs
and sources of the cache are removed; a thread swaps the ancestor with a
link to a mirror outside the repository (`HOLD` up to 3 ms, `GAP` up to
30 ms) while `processkit fetch -o json` runs; new files in the mirror
are escapes.

```sh
GAP=0.03 HOLD=0.003 \
SETUP='rm -rf .processkit/upstreams/v1/blobs .processkit/upstreams/v1/sources' \
python3 $V/repro/race.py <project> .processkit 120 -- <wheel>/bin/processkit fetch -o json
```

Observed: ancestor `.processkit`: 10 of 120 runs left files outside the
repository (`upstreams/v1/tmp/git-<hex>/repo.git/HEAD`, `config`,
`objects/`, `refs/`, `hooks/`, `err-2`, `out-3`), one of them in a run
that ended `succeeded`; ancestor `.processkit/upstreams`: 8 of 120. A
faster swap gave 6 of 150. In the repository itself 69 `git-<hex>`
directories of failed runs were left under `.processkit/upstreams/v1/tmp/`
(V1-07). Same scripts against the write pipeline found no escape:
`create` 750 runs, `apply` 250, `format` 200 + 250, `migrate --from v0`
120 + 150 (ancestor `context`).

Expected: every directory and file that `fetch` creates under
`.processkit/` is reached by descriptor from the repository root
without following a link, or the run fails; nothing is created outside
the repository; Git is handed a directory that was opened that way (for
example a descriptor path, or a private directory outside the working
copy that processkit owns).

Severity: major, as P2 R-01 was. It needs a local writer racing the
command, and only creates new directories (no existing file is
replaced), but it contradicts the FU-01 closure and the containment
requirement, and the private repository holds upstream content.

### V1-03 — major — the guide counts `auth.anonymous` as authenticator

`docs/guide/shared-server.md:30`: "At least one authenticator |
`oidc`, `x509`, `trusted-proxy`, or `auth.anonymous = true`".
Reproduction (helper agent, re-checked against code and contract): an
operator file with `[tls]` and `[auth] anonymous = true` and no
`authenticators`; `processkit mcp serve --http --listen ... --config
anon.toml` ends with `access.no-authenticator`, exit 1. The code
(`src/processkit/server/startup.py:124`) follows the contract
(`spec/access-control/v1/interfaces.yaml:719`, "auth.authenticators not
empty"). Expected: the guide states the contract; anonymous access only
applies when every listed authenticator abstains.

### V1-04 — major — the release notes misstate the performance record

`release-notes/v1.0.0-beta.1.md` "Performance": "Not measured on the
reference host, and not by the method of the specification ... A
development-container smoke run showed about 0.4 s median ... The
cause was not confirmed by measurement (OD-56)." `performance.md`
(`c147aa87`, committed after the notes in `c674e4a7`) records a
measurement by the method on the development host, a
missed cached objective under the literal closed loop (p95 469 ms),
objectives met under a request-rate reading, a two-second window after a
working-copy change with about 195 ms cached latency, and the cause
(server throughput of about 125 calls per second; load model OD-71).
`baseline.md` OD-71 still says "Not measured by the method in this
cycle". Expected: the notes and OD-71 state the measured result, both
readings, the change window, and that nothing is claimed for the
reference host.

### V1-05 — major — dev note, roadmap evidence links, feature freeze

`ls dev-notes/ | grep PK1-P8` prints nothing; `roadmap.yaml` PK1-P6
(line 102) and PK1-P8 (line 128) have no `devNote`; no record declares
the feature freeze (`baseline.md` section 3, conditions 7 and 8; cycle
§10). WP8-08 is not done.

### V1-06 — minor — internal error under a racing swap

The same race scripts produced `cli.internal-error`
(`FileNotFoundError`, exit 5): `create` 2 of 750 runs
(`$V/j/internal-race1-139.txt`), `fetch` 21 of 150, 23 of 120, and 29
of 120. Contract: `cli@v1` PK-CLI-027 reserves exit 5 for a defect;
`security@v1` PK-SEC-004 asks for a bounded diagnostic. Expected: a
directory that disappears or changes kind during the walk is
`storage.write-failed` (or the `fetch` reason `cache-directory`), not an
internal error.

### V1-07 — minor — `fetch` leaves private directories behind

After the races, `.processkit/upstreams/v1/tmp/` held 69 `git-<hex>`
directories; `docs/reference/inheritance.md` says the directory "is
removed afterwards". A later `fetch` neither removes nor reports them.

### V1-08 — minor — the `spec-freeze` gate trusts the manifest it checks

`$V/attack.sh` in a clone: append a requirement to
`spec/cli/v1/requirements.md`, write its new digest into
`spec/cli/v1/FREEZE.sha256`, commit; `uv run --frozen python -m
tools.release.build --check-only` passes every gate. A frozen file and
its manifest changed together are not detected; the tags
`spec/<slug>/v1` exist locally and the tree is unchanged against them
today. Expected (verification standard, PK-ARCH-013): compare with the
tagged tree, or bind the manifest digests in the build tooling.

### V1-09 — minor — a false digest in `uv.lock` passes and enters the SBOM

Change one character of the `sha256` of the `pyyaml` source
distribution in `uv.lock`, commit, run the full build: result `passed`;
the false digest appears in `requirements-base.txt`,
`requirements-server.txt`, and `processkit-1.0.0b1.dev0.cdx.json`.
`immutable-inputs` checks that digests exist, not that they are the
index's. Low impact (installers check digests of what they download),
but the bill of materials can carry a digest no file has.

### V1-10 — minor — documentation statements that are false or incomplete

Each re-checked by the verifier unless marked "helper".

| Place | Statement | Observed |
|---|---|---|
| `docs/guide/troubleshooting.md:68` | `content-kinds.schema-violation ... keyword enum`: "the message does not list the set" | since H-04 the CLI message ends `allowed values: "draft", "active", "deprecated", "superseded".` |
| `docs/guide/journeys.md:186` | "A ticket stored as content is rejected with `ontology.instance-kind`" | `kind: Ticket` gives `content-kinds.unknown-kind`; only `WorkItem` gives `ontology.instance-kind` |
| `docs/guide/quick-start.md:9`, `journeys.md` | prerequisites "the `processkit` command and Git" | the `git commit` steps fail without a Git identity (helper) |
| `docs/guide/journeys.md:153` | `cp -r examples/ticket-handling ~/ticket-handling` | assumes a clone; the example is not in the wheel (helper) |
| `docs/guide/journeys.md:251-266, 468-469` | journey 4 | the company and team repositories, and the 1.1.0 change, are described but not given as commands (helper) |
| `docs/guide/troubleshooting.md:89-90` | "On a server pinned with `--profile`, add `--excluded`" | `mcp serve --excluded` is `cli.option-not-applicable`; `--excluded` exists on `get context` and as a tool argument (helper) |
| `docs/guide/troubleshooting.md:129` | causes of `inheritance.upstream-unreachable` | a Git below the floor (reason `git-version`) is not named (helper) |
| `docs/guide/README.md` | "Every command and every output in this guide was run for this guide" | other pages say some parts were not exercised (helper) |
| `MAINTENANCE.md:8`, `docs/guide/concepts.md:249`, `baseline.md:17, 417` | "61" open points | the list has 88 |
| `dev-notes/cycles/PK1-P8/implementation-log.md:107` | TITLE column of `get roles` "stated in the guide (WP8-07)" | no page states it (OD-87 claims "documented") |

### V1-11 — minor — interim choices worded as settled

- `docs/reference/shared-server-security.md:126`, heading "Residual
  risks, accepted or open for the owner": the rows without the "OPEN"
  marker (N-17, N-34, the two-files case, the list-only case) read as
  accepted; OD-40 is open. `docs/guide/shared-server.md:458` links it.
- `dev-notes/cycles/PK1-P5/verification-1.md:139` ("the owner accepted
  only N-17 and N-34") and `verification-2.md:259-260` ("accepted"):
  OD-40 is open.
- Not reworded by the P8 track: `cycles/PK1-P7/verification-2.md:10-11`
  ("the integration owner's decisions given for this round");
  `cycles/PK1-P4/verification-2.md:201, 205, 213, 219, 225`;
  `cycles/PK1-P4/implementation-log.md:431, 453`;
  `cycles/PK1-P5/implementation-log.md:374, 686`;
  `PK1-P1-...md:7-8` and `PK1-P2-...md:7-8` ("the roadmap status
  change, which only the integration owner makes"; A8-12 gives it to
  the owner).
- `docs/guide/security.md:174, 178, 180` and `install.md:18-20,
  171-175`, `troubleshooting.md:44`: OD-81, OD-77, OD-54 (D5-01), OD-38,
  and the interim code OD-80 are stated without an "open decision"
  label; the page header of `security.md:165` mitigates it (helper).

No page calls anything an owner decision that is not one, and no page
presents PK1-P5 as accepted: `shared-server.md:4-5`, `security.md:5`,
the release notes "Security", and `CHANGELOG.md:182` state the closure
correctly.

### V1-12 — minor — owner-decision list and known limitations

Sample of 32 items (helper, OD-01, 02, 04, 05, 06, 08, 11, 12, 14, 15,
19, 22, 31, 35, 38, 45, 47, 52, 54 to 63, 65, 69, 80, 87): 27
accurate, none presented as decided. Corrections:

- OD-87: the TITLE column is not documented (re-checked: no page names
  `get roles`).
- OD-54: omits deviations 4 and 5 of the PK1-P5 dev note (lines
  101-106).
- OD-61 and OD-32 disagree on the D-06 reading in force
  (P4 implementation log:362 against P4 PA:45).
- OD-12: "The owner authorizes the deferral" reads as done; it is
  pending. Since `sourceCommit` is stamped, OD-12 should be re-stated.
- OD-71: "Not measured by the method in this cycle" is stale (V1-04).

Missing from the list: the P4 R-01 reading (plain `lock` re-derives
transitive entries; a mismatched serving entry is not resolved; P4
implementation log 478-500); relation endpoints judged by the view's
kind table (P5 verification-2:264); PK1-P5 dev note deviations 4 and 5
(declared-upstream first segment of imported access rules;
`ontology.invalid-selector` of a Role rule); `performance.md` C6 (the
two-second change window, a provisional default of P3) and C9 (the
method choices of section 3.1); A8-05, A8-08, A8-12 have the owner as
decider but are not named among the owner's A8 items (`baseline.md:400`).

Release notes "Known limitations" omit user-visible open items:
OD-13 (`core.fsmonitor` runs with every `git status`, a security
item), OD-70 (`sourceCommit` unreachable after the squash; verify by
tree), OD-01 (one name across namespaces), OD-54 parts D5-05 and D5-09
(timeouts; stricter audience check), OD-62 (no decision record for
`validate` and health), OD-84 (the source distribution cannot run the
tests), OD-86 (misleading `ontology.invalid-reference` text).

### V1-13 — minor — host handover and artifact record

- `host-handover.md` section 7 has no row for the "Normative security
  boundary" of `.standards/human-controlled-host-phase-execution.md`:
  the host steps run candidate-controlled code (`uv run python -m
  tools.release.artifact_env` from the candidate checkout, and the
  candidate's test suite). For a platform matrix running the
  candidate's tests is the property under test, but the handover must
  say so and keep the tooling that selects commands out of the
  candidate, or record the exception.
- `host-handover.md` section 1 and `artifact-verification.md` section
  1: "The later commits ... change only `release-notes/`,
  `CHANGELOG.md`, and `dev-notes/`". Since `a098a2d0` and `70901cc1`
  they also change `tools/perf/` and `tests/unit/perf/` (not in the
  artifacts; the statement is stale, not the artifacts).
- `baseline.md` bottom line, A8-01, and section 7 item 1 still say
  PK1-P5 is not on the branch.

### Observations (no finding)

- Git status failing closed: unparsable `git status` output is refused
  (`storage.target-not-committed`); a `git` that exits 0 with empty
  output still passes the committed-target check and the uncommitted
  change is overwritten (`$V/gitwrap/git`, `GITMODE=empty`). Real Git
  does not do this; P2 round 2 recorded it as an observation.
- `get std 'a\377b'` gives `cli.unexpected-argument`; the round-2
  report expected the code of the argument's position. Exit 2 and one
  envelope, as required.
- The guide's `storage.undeclared-path` message for a nested repository
  ("outside every declared content location") is the interim reading
  OD-04.
- A build stops after a failed artifact gate, so a planted pattern
  secret is reported by `artifact-content` and `secret-scan` does not
  run; every planted secret still failed the build.

## What was checked and found correct

### Mandatory re-verification targets (F3)

All with the installed wheel of `c147aa87`, real Git repositories in
the scratch directory.

| Target | Reproduction | Result | Class |
|---|---|---|---|
| P2 R-01, link created while the prompt waits | `$V/repro/r01.py`: `apply -f D -o json` on a pseudo-terminal, a replace and a create in a missing `context/processes`; at the prompt `context/processes` becomes a link outside; answer `y` | `storage.symlink-escape` for `context/processes/newp.json`, outcome `failed`, exit 1, top-level `changes` empty, outside directory empty, the replace target unchanged | satisfied |
| P2 R-02, file name not UTF-8 | `$V/repro/r02.sh`: `x\377.json` beside a valid Standard; `validate`, `get standards`, `get std a`, `format --dry-run`, `create --dry-run`, `describe` | one `storage.invalid-encoding` for the file in one envelope; other commands exit 0 and list the valid item; `format` refuses with exit 1; no internal error | satisfied |
| P2 R-02, argument not UTF-8 | same script, seven positions | `cli.unknown-command` (first operand), `cli.unexpected-argument` (operands), `cli.invalid-option-value` (`-f`, `-n`); exit 2; no traceback | satisfied |
| P2 R-03, `format` binds `processkit.toml` | `$V/repro/r03.py`: change `processkit.toml` while the `format` prompt waits | `cli.plan-stale` at `processkit.toml`, exit 4, file unchanged | satisfied |
| P2 R-04, nested repository | `git init` inside `context/processes` and inside `context/standards`; `create` | `storage.undeclared-path`, category `usage`, exit 2, nothing written | satisfied under OD-04 |
| P2, Git status fails closed | `$V/gitwrap/git` returning unparsable output for `status` | refused, `storage.target-not-committed`, target unchanged | satisfied (observation above) |
| FU-01, ancestor race | `$V/repro/race.py` with the ancestor `context` for `create` (750 runs), `apply` (250), `format` (450), `migrate --from v0` (270); `processkit.lock` as a link before `lock` | no file outside the repository; outcomes `storage.symlink-escape`, `storage.invalid-content-directory`, `storage.write-failed`, `cli.plan-stale`, `succeeded`; `lock` with a linked lock file fails `inheritance.lock-invalid`, target untouched | satisfied for the pipeline; `fetch` V1-01; V1-06 |
| P4 R-01, nested lock entries | `$V/repro/p4r01.sh`: `company` tag v1, `platform` locks it, project locks `platform`; add `platform/company/extra` (depth 2), `platform/extra` (depth 1), and swap `platform/company` to `extra` | each case: `validate` fails with `inheritance.lock-outdated` of `processkit.lock` only; `get` serves the `company` Standard at depth 1 and 2 and withholds it for the swapped entry (recorded limit); plain `lock --yes` succeeds and writes a lock byte-identical to the upstream-derived one; afterwards `validate` passes and all three Standards are served | satisfied under the R-01 reading |
| P7 R-02 as changed (FU-10) | v0.24 golden corpus, a real merge conflict on a decision record | `--dry-run` and `--dry-run=client`: exit 0, `succeeded`, `storage.target-not-committed` severity `warning` with the unmerged message, plan reported, nothing written; `--dry-run=server` and `--yes`: exit 4, `refused`, severity `error`; index still `UU` | satisfied (PK-CLI-036; code OD-05) |

### Release build (WP8-01)

- `uv run python -m tools.release.build` on the clean worktree at
  `c147aa87`: 22 gates passed in 20 s; `sha256sum -c SHA256SUMS` OK; a
  second clone built byte-identical wheel and source distribution; a
  second build of the same commit is refused ("evidence is never
  overwritten", exit 1); a stamp file in the tree fails `clean-tree`.
- Source distribution: exactly `src/processkit/**` (395 files), the
  stamp, `pyproject.toml`, `uv.lock`,
  `tools/release/build-constraints.txt`, `LICENSE`, `CHANGELOG.md`,
  `docs/package-readme.md`, `PKG-INFO`, `.gitignore`. Wheel: the 395
  tracked files of `src/processkit`, `_stamp.json`, and five
  `dist-info` files; nothing tracked is missing, nothing untracked
  except the stamp. No `archive/`, `src/context`, `.standards`, harness
  directory, or key.
- Installed outside the tree in clean environments with the hashed
  exports as constraints: base (3.12) and `[server]` (3.13); the module
  resolves into `site-packages`; `version -o json` reports `sourceCommit`
  `c147aa87…`, `release` `1.0.0-beta.1.dev.0`, and the five contract
  versions the notes list; `init`, `create`, `validate`, and the races
  above ran from it; the base install refuses `mcp serve --http` with
  `cli.server-extra-missing`, exit 3.
- Build closure: `[build-system] requires = ["hatchling==1.33.0"]`,
  `build-constraints.txt` with digests; SBOM CycloneDX 1.6 with 12
  locked packages plus CPython, OpenSSL, Git; build record with
  `signatures.present: false` and the reason.
- Gates made to fail (`$V/attack.sh` in a clone): modified tracked
  file, untracked file, staged file, stamp in the tree → `clean-tree`;
  changed specifier in `uv.lock` → `lock-check`; version in
  `pyproject.toml` only → `lock-check`, `generator-drift`,
  `version-consistency`; edited generated data → `generator-drift`;
  frozen file edited alone → `spec-freeze` (and `generator-drift`);
  AWS, GitHub, Slack tokens, an RSA and an OpenSSH private key →
  `artifact-content`; a password assignment → `secret-scan`; a link and
  a hidden file in the package → `artifact-content`. Passed when it
  should not: V1-08, V1-09. A `tests/` directory inside the package
  passes, as the allow-list of the whole package intends.

### Artifact verification (PK-REL-002, WP8-02)

- The scratch records of the run exist (`scratchpad/p8av`): `all.log`
  exit 0 for the four acceptance and two unit runs, JUnit counts
  1827 × 3 and 1587, 0 failed, 0 skipped; six environments on 3.12.11,
  3.13.5, 3.14.10, each resolving into its `site-packages`, stamped
  `5763ed60`; `run.sh` uses `env -i`, a `PATH` of two links, and the
  runner's `pytest` by absolute path.
- Re-created here: a runner (3.13) from the locked dev constraints
  with `pytest`, `jsonschema`, `pyyaml` only; `import processkit`
  fails; a plugin loaded into the acceptance session confirmed at
  session end that `processkit` was neither importable nor imported and
  that `sys.path` holds no `src` directory. With
  `PROCESSKIT_TEST_CMD` naming the installed wheel of `c147aa87`,
  `tests/acceptance/security` and `tests/acceptance/repository_storage`
  ran: 248 passed in 135 s.
- `src/` is unchanged between `5763ed60` and `c147aa87`; the tested
  candidate's evidence applies to the product code at `HEAD`.

### Hardening and follow-ups (WP8-05, WP8-06)

- Catalog against `58ae4886` (start of the track): one code removed
  (`cli.command-unavailable`), none added, no member of any code
  changed; four codes gained `variants` that hold only `message` or
  `fix`. `spec/`, `tests/golden`, `tests/acceptance` untouched by the
  track.
- The stub mechanism is gone: no reference to `command-unavailable`,
  `laterPhaseCommands`, `later_phase`, or `unavailable.py` in `src/`,
  `tests/`, `tools/`, `docs/`; only `CHANGELOG.md` and historic cycle
  records name it.
- The two deliberate behaviour changes are the requirements'
  behaviour: PK-CLI-036 / PK-CLI-031 (client dry run warns, server dry
  run and real run refuse; verified above), PK-STORE-013 (a swapped
  ancestor is not followed by the pipeline; verified above).
- Unit suite at `c147aa87`: 1694 passed, 1 skipped, 10 deselected;
  slow release tests: 10 passed. This includes the generated schema
  fixtures test and the real-signal tests.
- H-04, H-05, H-08 texts appear as described (the H-04 hint was seen in
  a real `validate`).

### Documentation (helper, spot re-checked)

The guide's quick start, README quick start, and journeys 1, 2, 3, 4,
5, 7 ran from the installed wheel with outputs that match the pages
except for identifiers and the items of V1-10. README, `SECURITY.md`,
and `MAINTENANCE.md` keep v0.x as the supported default and label v1 a
prerelease that is not published. Every diagnostic code that the
guide pages name is in the catalog. The shared-server walk-through with
`x509` (helper) matched: TLS 1.2 refused, 401 without credential,
forbidden and missing give the same answer, start-up codes and exit
codes as listed.

### Release notes (WP8-04)

- "Tested platforms" lists exactly the four runs of
  `artifact-verification.md`, says Linux arm64 only, and names what was
  not run; Windows is stated as no target.
- The contract table equals `processkit version -o json` of the wheel.
- PK1-P5 is described as corrected and not independently verified.
- Gaps: V1-04, V1-12.

### Performance (WP8-03)

The method of `performance.method` is followed (corpus, split, start-up
median of 10 after 1 discarded, p95 of 200, 50 principals for 60 s
alternating); choices are named. Re-computed from the raw files: stdio
start median 304.74 (302.35–312.81), cached p95 5.88 (5.77–6.39),
uncached p95 9.26 (8.65–10.48); shared server cached p95 469.08
(466.40–470.70), uncached 475.69 (472.61–480.29), maxima 558.79–830.74.
Every verdict says "on this host"; nothing claims a requirement
satisfied (section "What this does not show").

## Return to implementation track

In contract terms:

1. PK-STORE-013, FU-01 (V1-01): every directory and file that `fetch`
   creates or opens below the repository root, including the private
   Git directory, its `hooks/`, `work/`, and output files, is reached
   by descriptor from the root without following a link, or the run
   fails with `inheritance.upstream-unreachable` (reason
   `cache-directory`); no write lands outside the repository. Add the
   race of `$V/repro/race.py` as a test.
2. PK-CLI-027, PK-SEC-004 (V1-06): a component that disappears or
   becomes a link during the walk gives `storage.write-failed` (writes)
   or the `cache-directory` reason (`fetch`), never
   `cli.internal-error`.
3. `docs/reference/inheritance.md` "Git" (V1-07): a private directory
   is removed after every run, also a failed one, or the leftovers are
   documented and cleaned by the next `fetch`.
4. Release gates (V1-08, V1-09): `spec-freeze` compares the frozen
   files with the tagged tree `spec/<slug>/v<N>`; `immutable-inputs`
   (or a new gate) checks the locked digests of the closure against
   the index, or the SBOM records only digests of downloaded files.

No contract change is asked for; none of the four changes a code,
category, exit code, or result shape.

## For the integration owner

1. Regenerate the matrix from the records at the verified commit with
   the 136 corrections above, the three PK-PROD rows (496 rows), the
   F3 qualifier, the F5 value "blocked by an owner decision", and new
   count and documentation tables (V1-B1).
2. Correct the release notes "Performance" section and OD-71 (V1-04);
   add the omitted known limitations (V1-12).
3. Correct `docs/guide/shared-server.md:30` and the items of V1-10;
   label the open decisions of V1-11; reword the records listed there.
4. Owner list: fix OD-12, OD-54, OD-61/OD-32, OD-71, OD-87; add the
   missing items of V1-12; replace "61" everywhere (V1-10).
5. Refresh `baseline.md` (bottom line, A8-01, section 7),
   `artifact-verification.md` and `host-handover.md` section 1 (V1-13);
   add the security-boundary row to `host-handover.md` section 7.
6. Write `dev-notes/PK1-P8-beta-conformance.md`, add the `devNote`
   links of PK1-P6 and PK1-P8, and record the feature-freeze
   declaration (V1-05).
7. Open items of the track that are recorded "after E0" and not done:
   FU-07, H-04 for a remote principal, and the two PK1-P5 evidence
   items of plan-review finding 18; give each an owner and a place.
8. After the corrections, a candidate built from the new commit needs
   the artifact run again (its digests differ from `5763ed60`).

## For the owner

1. **PK1-P5:** authorize a third independent verification round, or
   accept in writing the state "corrected, not independently
   re-verified" for a beta (OD-76). Until then condition 2 cannot hold.
2. **Owner decisions:** the 88 items of `baseline.md` section 5 (plus
   the missing ones of V1-12), in particular OD-19 (release journey 5),
   OD-55 (V-08, V-09), OD-60 (PK-CLI-012), OD-58 (PK-PROD-013), OD-69
   (PK-COMPAT-002), OD-71 and A8-03 (performance), A8-02 (signing,
   PK-SEC-010, -030), OD-75 and A8-06 (whether a beta is published, and
   with a partial platform matrix).
3. **Host:** the platform matrix on x86_64 Linux and on macOS x86_64
   and arm64 (PK-CLI-016, -018, -019, -020, -045, WP8-10), after a
   handover that states the security-boundary exception (V1-13).
4. **Release:** the squash merge to `main`, `release/v1.0.0-beta.1`
   with the final version, the tag, signatures, publication, and the
   roadmap status are the owner's; none was done or attempted here.
