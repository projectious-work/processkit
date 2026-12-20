# PK1-P8 — plan (complete beta conformance, container part)

Cycle: roadmap phase PK1-P8, branch `feat/pk1-p8-beta` at `aea413e8`.
Baseline, owner decisions (OD-01 to OD-61), and ambiguities (A8-01 to
A8-15): [`baseline.md`](baseline.md). Rows and statuses:
[`conformance-matrix.md`](conformance-matrix.md). This plan needs one
plan review (cycle §4) before any work package starts.

Goal: reach "beta candidate ready" (baseline section 3) in this
container. Publishing a beta is host and owner work (section 8).

Bottom line:

1. WP8-00 first: close PK1-P5 (three blocking findings, round 2).
2. Then two implementation agents in three waves: release engineering
   (WP8-01, -02, -03) beside product and documentation (WP8-05, -06,
   -07); the acceptance track adds WP8-09.
3. Then WP8-04 (release notes), the verification of PK1-P8, and WP8-08
   (evidence, handover) by the integration owner.

## 1. Roles

| Role | Who |
|---|---|
| Integration owner | the primary session; merges, runs the acceptance suite, classifies failures, owns WP8-00 and WP8-08, and is the only one who talks to the owner |
| Implementation agent A | release engineering: WP8-01, WP8-02, WP8-03 |
| Implementation agent B | product and documentation: WP8-05, WP8-06, WP8-07, WP8-04 |
| Acceptance track | a fresh session that sees only the specifications, the interim readings, and `tests/acceptance`: WP8-09 |
| Plan reviewer, verifier | separate agents without the author's reasoning; one plan review round, at most two verification rounds |

At most two implementation agents run at once. With the acceptance
track or a reviewer that is three sub-agents, the cap of the execution
budget standard. Agents A and B never read or run `tests/acceptance`.

Model class: deeper reasoning for WP8-00 (security findings), WP8-01
(build integrity), WP8-05 (write pipeline, signals), and both review
gates; a cost-efficient model is enough for WP8-03 runs, WP8-04, and
the mechanical parts of WP8-07 and WP8-08.

## 2. Work packages

Each requirement and each file has one owning package. "Rows" are rows
of the conformance matrix that the package closes or moves.

### WP8-00 — Close PK1-P5 (entry gate)

Owner: integration owner, with the PK1-P5 implementation track.
Blocks: every package that changes product code (WP8-05, -06) and
every final run on it. WP8-01 may start before it ends.

| Step | Content |
|---|---|
| 1 | Inspect `62276557` before merging. Its file list includes `tests/acceptance/conftest.py` and old test directories (`tests/index`, `tests/migration`, `tests/scenarios`, `tests/schema_generation`), which the implementation track must not change. If these are formatter side effects, drop them from the merge |
| 2 | Merge `8f797c29` (verification round 1) and the accepted part of `62276557` (V-01, V-06 to V-09) through `feat/pk1-p5-access` into `feat/pk1-p8-beta` |
| 3 | Return V-02, V-03 (blocking), V-04, V-05 to the implementation track in contract terms, as the report states them; or obtain the owner's acceptance of V-02 to V-04 as residuals (OD-55). Each correction gets a permanent negative test (PK-SEC-012) |
| 4 | V-10: the `Verification` column of the PK1-P5 traceability matrix names files that exist |
| 5 | Verification round 2 of PK1-P5 (`dev-notes/cycles/PK1-P5/verification-2.md`); add the section "Readings and decisions added during integration and verification" to its plan amendments (OD-54 to OD-56) |
| 6 | Unit and acceptance suites green on the merged branch |

Rows: PK-ACC-014, -038, -023, -026, -053, -039, PK-PROD-011, PK-OUT-008,
PK-SEC-022, PK-TEST-006. Validation:

```sh
git merge-base --is-ancestor 8f797c29 HEAD && echo merged
uv run pytest -q
uv run pytest tests/acceptance -q
```

Exit: no blocking or major finding open in PK1-P5; each of the ten
rows is satisfied, a recorded inconsistency, or an accepted residual.

### WP8-01 — Release build of the v1 Python package

Owner: agent A. No product behaviour changes except the stamped
`sourceCommit`.

Rows: PK-OUT-005, PK-SEC-011, PK-SEC-031, PK-SEC-012 (gate half),
PK-CLI-047 (artifact half), PK-REL-001 (clean tree, checksums, bill of
materials), PK-STORE-030, the release-file half of PK-MODEL-001 and
PK-MODEL-005 (`ontology-registry.json` is in the wheel).

Files (all new except the two marked):

- `tools/release/__init__.py`, `tools/release/build.py` (driver),
  `tools/release/gates.py` (the checks), `tools/release/requirements.txt`
  (pinned, hashed tools: `cyclonedx-bom`, `pip-audit`, a secret
  scanner);
- `hatch_build.py` (build hook that writes the stamp);
- `pyproject.toml` (changed: hook registration, source-distribution
  include list, pinned build requirement);
- the release-data loader under `src/processkit/adapters/` (changed:
  reads the stamp when the artifact carries one);
- `tests/unit/release/test_gates.py`, `test_stamp.py`,
  `test_artifact_content.py`.

Design constraints (the implementer chooses the mechanism within them):

1. The stamp is the full commit ID of `HEAD` of a clean tree. It lives
   in a file that only a built artifact contains, not in a file that
   `tools/generate.py --check` or `_data/MANIFEST.json` covers.
2. The source distribution carries the stamp, and a wheel built from it
   reports the same value. `uv build` builds the wheel from the source
   distribution, where Git is absent.
3. A source tree and an editable install stay unstamped (forty zeros
   and the note in the text output), as today.
4. The driver refuses a dirty tree, a tree without Git, and an
   unstamped artifact.
5. Two builds of one commit stay byte-identical (measured today; set
   `SOURCE_DATE_EPOCH` from the commit time).

Gates of `tools/release/build.py`; each fails closed and is recorded
with its real outcome in `build-record.json`:

| Gate | Check | Requirement |
|---|---|---|
| G1 | clean worktree; `HEAD`, tree ID, and `git describe` recorded (the exact annotated tag is PK1-P9) | PK-REL-001 |
| G2 | `uv lock --check` | PK-SEC-031 |
| G3 | no mutable input: every locked package comes from the index with hashes; no Git, URL, or path source; the build requirement is pinned with hashes. Today `[build-system] requires = ["hatchling"]` is unpinned, so this gate fails until it is fixed | PK-SEC-011 |
| G4 | every direct runtime dependency, base and extra, has a row in `docs/dependencies.md` with purpose, license, and review date; the license equals the installed metadata | PK-SEC-011, -031 |
| G5 | `tools/generate.py --check` | PK-ARCH-013 |
| G6 | `SECURITY.md` names the private reporting channel; for every advisory in `release/advisories.json` (empty today) a test names its identifier | PK-SEC-012 |
| G7 | build twice, compare digests | verification standard |
| G8 | artifact set is exactly one `py3-none-any` wheel and one source distribution; the wheel holds only `processkit/` and its metadata; the source distribution holds only the reviewed include list (no `archive/`, `docs-site/`, `installer/`, `scripts/`, `.claude/`, `dev-notes/`) and stays below a size bound | PK-CLI-047, A8-13 |
| G9 | `SHA256SUMS` over wheel, source distribution, and bill of materials; CycloneDX 1.6 JSON from a clean environment with the wheel and the extra | PK-REL-001 |
| G10 | advisory scan of the exported runtime requirements; raw output kept; a fix-available finding fails, a no-fix finding warns, a scanner failure is its own outcome | security standard |
| G11 | secret scan of both artifacts with the pinned scanner; if no scanner can be pinned, the gate is recorded "not run" and goes to the host handover | security standard |
| G12 | `build-record.json`: version, `sourceCommit`, tree ID, tool versions, artifact digests, gate outcomes, and the contract versions that the built `processkit version -o json` reports | verification standard |

Output: `dist/release-evidence/<version>/<commit>/` (`dist/` is
ignored by Git). Nothing is signed.

Tests: one unit test per gate with a temporary repository, each with
the failing case (dirty tree, moving reference in the lock, missing
dependency row, stale lock, advisory without a test, forbidden path in
the source distribution, platform-tagged wheel, stamp that differs from
`HEAD`).

```sh
uv run pytest -q tests/unit/release
uv run python -m tools.release.build --check-only
uv run python -m tools.release.build --out dist/release-evidence
uv run python tools/generate.py --check
```

### WP8-02 — Artifact-based verification and the Python matrix

Owner: agent A, after WP8-01. Rows: PK-CLI-018, PK-CLI-045, PK-CLI-016
(arm64 Linux part of each), the artifact half of PK-CLI-017,
PK-REL-002 (mechanism), PK-TEST-008.

Files: `tools/release/verify.py`, `tests/unit/release/test_verify.py`.
The verifier is plain Python plus `uv`, without a shell or GNU tools,
because the host runs the same program on macOS and x86_64 Linux
(section 8).

For each of CPython 3.12, 3.13, and a final 3.14 (A8-04):

1. Check the artifacts against `SHA256SUMS`.
2. Install the wheel with `[server]` into a clean environment.
3. Build a runner environment from the exported development
   requirements, without `processkit`.
4. Run `tests/acceptance` with `PROCESSKIT_TEST_CMD` set to the
   installed program.
5. Run the unit suite from the source tree on that interpreter.
6. Run a first-use sequence outside the source tree with a minimal
   `PATH` (Git and the environment only) and a read-only home
   directory: `version`, `init`, `create`, `validate`, and one stdio
   session.
7. Build a wheel from the source distribution and compare its digest
   with the wheel.

`matrix-record.json` holds, per combination: operating system and
version, architecture, Python version, OpenSSL version of `ssl`, Git
version, filesystem and its case sensitivity, test counts, every skip
with its reason, reruns, and duration. The one unit test that needs
Python 3.13 is an explained skip on 3.12.

```sh
uv run python -m tools.release.verify \
  --artifacts dist/release-evidence/<version>/<commit> \
  --python 3.12 --python 3.13 --python 3.14
```

Measured today (baseline 4.1): installation and `version` pass on all
three interpreters, and the whole acceptance suite passes against the
installed wheel on CPython 3.12 (1827 passed in 18 minutes). Three
interpreters therefore need about one hour for step 4 alone.

### WP8-03 — Performance measurement

Owner: agent A, after WP8-02, on an otherwise idle container (no test
suite at the same time). Rows: PK-PERF-001, -002, -003; the tool and
the development-host record of PK-PERF-004; the PK1-P4 evidence gap "no
measurement with upstreams".

Files: `tools/perf/corpus.py` (the corpus split over the repository and
two locked, fetched upstreams, built with `processkit fetch` and
`lock` from local sources), `tools/perf/mcp_smoke.py` and
`tools/perf/server_smoke.py` (parameters of `performance.method`; an
option that names the program under test, so that the installed wheel
is measured), `tests/unit/perf/test_corpus.py`.

Method, as `mcp-context-serving@v1` `performance.method` states it:
500 items (200 Standards, 100 Skills, 100 ProcessSpecifications, 50
MCPServer entries, 25 DecisionRecords, 25 Documents); start-up as the
median of 10 runs after one discarded run; cached as p95 of 200
identical calls after one warm-up; uncached as p95 of 200 calls with
distinct tasks; 50 principals on loopback for 60 s, alternating; the
record names host, operating system, Python, filesystem, seed, corpus
digest, sample counts, p50, p95, and maximum.

```sh
uv run python tools/perf/corpus.py --seed 1 --upstreams 2 --check
uv run python tools/perf/mcp_smoke.py --upstreams 2 --samples 200 \
  --runs 10 --cmd <environment>/bin/processkit
uv run python tools/perf/server_smoke.py --principals 50 --seconds 60 \
  --cmd <environment>/bin/processkit
```

The objectives are "should". A missed objective is reported in the
record, the dev note, and the known issues of the release notes; it is
not tuned away in this phase (OD-56 names the known cost). Also
recorded once: run time and envelope size of `migrate --from v0
--dry-run=server` on the retired install (FU-15).

### WP8-04 — Release notes, changelog, compatibility statement

Owner: agent B, after WP8-02, WP8-03, WP8-06, and WP8-07. Rows:
PK-CLI-046, PK-COMPAT-002, PK-COMPAT-004 (release-notes half),
PK-COMPAT-005, the statement halves of PK-CLI-016 and PK-CLI-047.

Files: `release-notes/v1.0.0-beta.1.md` (draft, A8-07),
`release-notes/README.md` (the convention no longer names
`scripts/maintain.sh`), `CHANGELOG.md` (one `Unreleased` section for
the beta in *Keep a Changelog* form; the second `[Unreleased]` heading
and the alpha history are marked as the earlier product line),
`tools/release/notes_check.py`, `tests/unit/release/test_notes.py`.

Content of the notes, in the order of the documentation standard:
title and summary; prerelease status, test audience, and support
limits; highlights; added; changed; **Breaking changes** (the five
contracts and their versions; nothing of the alpha line carries over;
`processkit migrate --from v0` with its burdens; rollback through Git;
A8-09); security; known issues (OD-19 for validating MCP clients, the
interim readings a user can observe, F-01 and F-02 of the proof, the
Python 3.12 restriction of OD-39, missed performance objectives);
install and version check; artifacts and verification (checksums are
integrity only; no signatures yet, A8-02); **Tested platforms**.

`Tested platforms` lists every tested combination of operating system
and version, architecture, and Python version, and nothing else. After
the container part it has three rows (Debian 13, aarch64, 3.12, 3.13,
3.14). The host adds its rows from its own `matrix-record.json`. The
notes state that Windows is not a release target.

`notes_check.py` fails when a required section is missing or when the
rows of `Tested platforms` differ from the union of the matrix records.

```sh
uv run python -m tools.release.notes_check \
  release-notes/v1.0.0-beta.1.md \
  --matrix dist/release-evidence/<version>/<commit>/matrix-record.json
uv run pytest -q tests/unit/release/test_notes.py
```

### WP8-05 — Owned follow-ups in product code

Owner: agent B, after WP8-00. Each item is a fix with a regression
test; none adds a feature. The complete follow-up list with sources is
section 4; this package owns the items marked WP8-05 there.

| Item | Change in contract terms | Requirements | Files | Tests |
|---|---|---|---|---|
| FU-01 | Between the last containment check and a write, no ancestor directory of the destination can be replaced by a link: the write walks every path component by descriptor | PK-STORE-013, PK-STORE-055, PK-CLI-013 | `src/processkit/adapters/` (file-system writes), `src/processkit/core/writes/` | `tests/unit/writes/`, `tests/unit/paths/` |
| FU-03 | A termination signal that arrives while the server is starting gives exit code 130 or 143 and no traceback | `cli@v1` exit codes | `src/processkit/__main__.py`, `src/processkit/cli/` (start-up) | `tests/unit/mcp/` (real process, signal 0 to 500 ms after start) |
| FU-04 | Evidence: `fetch` from an `https` source, with a local TLS Git server as a test fixture. If the fixed Git environment of `fetch` cannot trust a test certificate authority, the item moves to the host handover with `ssh` and the authenticated source | PK-INH-033, PK-INH-034, PK-SEC-028 | `tests/fakes/` (server fixture) | `tests/unit/inheritance/` |
| FU-07 | Evidence: the warning `inheritance.import-unknown-upstream` at the start of the real shared-server process | PK-INH-059 | — | `tests/unit/server/` |
| FU-10 | In a client dry run of `migrate`, a file that Git reports as unmerged is a warning and the analysis is still printed; the message does not call a history file a plan target; a provenance marker replaced by a directory is named as such | PK-CLI-036, PK-MIG-004 | `src/processkit/core/operations/` (migrate), `src/processkit/core/writes/` | `tests/unit/operations/`, `tests/unit/writes/` |
| FU-02 | Only if the owner decides OD-60 for a correction. Otherwise PK-CLI-012 is re-classified as a specification inconsistency with the proposed `cli@v2` change | PK-CLI-012 | `src/processkit/core/writes/` (plan) | `tests/unit/writes/` |

FU-01 and FU-10 both touch `core/writes/`; one agent does them in this
order. Validation:

```sh
uv run pytest -q tests/unit/writes tests/unit/paths tests/unit/mcp \
  tests/unit/operations tests/unit/server tests/unit/inheritance
uv run pytest -q
uv run ruff check src tools tests/unit tests/fakes
```

### WP8-06 — Hardening from the proof inside the contract; stub removal

Owner: agent B, after WP8-05. This package is the single owner of
`ontology/source/diagnostics.json` and `ontology/source/release.json`
in this phase. It changes message and fix texts only: no code, no
category, no exit code, no schema, no template, no command, no option
(A8-10). Section 5 classifies every finding of the proof.

| Item | Change | Files | Tests |
|---|---|---|---|
| H-03 (F-03) | `ontology.invalid-reference` for a well-formed reference whose kind the field does not allow: the message says that the kind is not allowed in this field and the fix names the allowed kinds | `ontology/source/diagnostics.json`, `src/processkit/core/validation/` | `tests/unit/validation/` |
| H-04 (F-04, message half) | `schema-violation`: the reason names the allowed values of `enum` and `const`, the missing members of `required`, and the members that exclude each other for `not` and `oneOf`; bounded in length; it never echoes the offending value (PK-SEC-022) | `src/processkit/core/validation/` | `tests/unit/validation/` |
| H-05 (F-05, text half) | The fix of `content-kinds.no-template` names the location of the kind and its required members | `ontology/source/diagnostics.json`, `src/processkit/core/operations/` (create) | `tests/unit/operations/` |
| H-08 (F-08) | The fix of `content-kinds.unknown-kind` mentions `-f` when the operand has a path separator or a content file suffix | `ontology/source/diagnostics.json`, `src/processkit/cli/` | `tests/unit/cli/` |
| H-S | Remove the dead later-phase mechanism: `core/operations/unavailable.py`, the `later_phase` member of the command table and its branch in `cli/main.py`, `laterPhaseCommands` (now `{}`) in the release data, and the interim code `cli.command-unavailable` | those files, `ontology/source/release.json`, `ontology/source/diagnostics.json`, the unit test that pins the stub list | `tests/unit/cli/`, `tests/unit/conformance/` |

Generated files change with the sources and are regenerated, never
edited: `src/processkit/_data/*`, `docs/reference/diagnostics.md`.

H-S is contract-neutral under three checks, which the package records:
no frozen schema or `interfaces.yaml` names `cli.command-unavailable` or
`laterPhaseCommands` (PK1-P2 baseline N-12 calls them interim); no
command reports the code any more (the stub list is empty since
PK1-P7); the integration owner searches `tests/acceptance` for the code
before the merge, because agent B may not.

```sh
grep -rn "command-unavailable\|laterPhaseCommands" spec/ ; test $? -eq 1
uv run python tools/generate.py && uv run python tools/generate.py --check
uv run pytest -q
```

### WP8-07 — Documentation for the beta

Owner: agent B in wave 3; agent A may take part 07b after WP8-03 (the
two parts share no file). Every command and every output in these
pages is produced with the installed wheel of WP8-01, not from memory
and not from the specification. A page says "not verified in this
release" where that is the case.

Part 07a, user documentation under `docs/guide/` (new):

| Page | Content |
|---|---|
| `install.md` | prerequisites (CPython 3.12 to 3.14, Git 2.47), `uv tool install` of the wheel, the extra `server`, `processkit version`, integrity check with `SHA256SUMS`; the Sigstore verification steps of PK-SEC-030 are written and marked as not yet applicable (A8-02) |
| `quick-start.md` | from an empty Git repository to a validated Standard served over stdio |
| `journeys.md` | the seven release journeys as tasks, with observed output; journeys 4 and 6 from the fixtures of the unit tests; journey 6 on Linux arm64 only |
| `authoring.md` | kinds, declared locations (F-07), Roles, Containers, and Bindings by hand (F-05), triggers as word sets and why a sentence never matches (F-02), where the schemas and templates are in the installed package (F-04), `validate -f` (F-08), how an invalid item shows up and where it does not (F-01, health resource) |
| `mcp-setup.md` | stdio registration per harness (Claude Code, Codex, a generic client); the known limitation for clients that validate tool results (OD-19); each harness marked verified or not verified |
| `shared-server.md` | operation: the extra, TLS, the four authenticators, the operator file, health, logs, limits, the Python 3.12 restriction (OD-39), that uncommitted Roles and Bindings take effect at once (FU-16) |
| `migration.md` | the guide to `migrate --from v0`: dry runs, supplements, the burdens with the measured numbers, all or nothing, rollback through Git |
| `security.md` | the security model of the whole product in the form of the security standard (assets, trust boundaries, actors, credentials, external processes and destinations, persistence, STRIDE, reporting), with the residual risks and a link to `docs/reference/shared-server-security.md` |

Generated reference: `tools/gen/cli.py` renders `docs/reference/cli.md`
from the command table (PK-ARCH-013); `tools/gen/migration.py` adds the
two supplement cases of FU-12 to `docs/reference/migration.md`.

Part 07b, repository surfaces (changed):

| File | Change |
|---|---|
| `README.md` | rewritten for the v1 beta in the order of the README standard: status and support note, what it is, install with a version check, quick start, workflows, compatibility and limitations, version lines (`lts/v0` for v0; the alpha line ended), documentation map, development, support and security |
| `SECURITY.md` | supported versions for the beta line; the private reporting channel (gate G6) |
| `MAINTENANCE.md`, `CONTRIBUTING.md` | version lines, Python versions, targets, the v1 development and release workflow (`tools/generate.py`, `tools/release/`); the alpha release procedure is removed or marked as historical |
| `docs/v1/README.md`, `docs/harness-claude-code.md`, `AGENTS.md` (the part outside the generated block) | stale statements corrected |
| `docs-site/` | not changed (A8-14); the handover names the decision |

Tests: `tests/unit/docs/test_guides.py` runs the commands of the quick
start and of journeys 1, 2, 3, 5, and 7 in process and checks that the
quoted codes and key lines occur; a link test resolves every relative
link of `README.md`, `docs/guide/`, and `docs/reference/`.

```sh
uv run pytest -q tests/unit/docs
uv run python tools/generate.py --check
```

### WP8-08 — Evidence, dev note, roadmap links, handover

Owner: integration owner. Last package.

| Output | Content |
|---|---|
| `dev-notes/PK1-P8-beta-conformance.md` | scope, what was closed, decisions and deviations, validation with numbers, known gaps, the feature-freeze declaration with its commit |
| `roadmap.yaml` | `devNote` links for PK1-P5, PK1-P6, PK1-P8; no status change (separate `chore/` pull request after the merge, A8-12) |
| `dev-notes/cycles/PK1-P8/` | `plan-review.md`, `plan-amendments.md`, `implementation-log.md`, `integration-loop-<n>.md`, `verification-<n>.md`; the conformance matrix regenerated and its generator committed beside it |
| Earlier records | OD-54 to OD-56 into the PK1-P5 plan amendments; OD-60 into the PK1-P2 plan amendments; the stale headers of the PK1-P4 and PK1-P5 dev notes (FU-19) |
| `release-deferrals/v1.0.0-beta.1.md` | every row that stays deferred, with finding, rationale, owner, and target (section 8) |
| `dev-notes/cycles/PK1-P8/host-handover.md` | the checks of section 8 for the host, the artifact digests, and the command of WP8-02 |
| Evidence tasks | FU-06 (Git versions in the matrix record), FU-08 (OpenSSL 3.5 through CPython 3.13), FU-14 (the two MCP revisions compared method by method against `docs/reference/mcp-server.md`), FU-18 (the lint scope of the gate is `src tools tests/unit tests/fakes`) |

```sh
python3 .standards/standards.py check
uv run scripts/validate-v1-spec.py
uv run pytest -q && uv run pytest tests/acceptance -q
uv run ruff check src tools tests/unit tests/fakes
uv run ruff format --check src tools tests/unit tests/fakes
```

### WP8-09 — Acceptance tests for the release rows

Owner: acceptance track, in a fresh session, from the specifications
and interim readings only. It adds black-box tests for rows that
`tests/acceptance/DEFERRED-*.md` mark "P8" and that an installed
artifact can show: the stamped `sourceCommit` of `version -o json`
(PK-OUT-005; the expected commit comes from the build record), the
artifact half of PK-CLI-017, and the sections of the release notes
(PK-CLI-046, PK-COMPAT-004). These tests run only against an artifact
and live in their own directory, so that the source-tree run keeps
zero skips. The track also checks A8-15 and updates the DEFERRED files.
Rows that need signatures (security journey 8 steps 1 to 4) and the
reference host (journey 12) stay deferred.

## 3. Order, waves, and checkpoints

```text
plan review -> WP8-00 -> WP8-05 -> WP8-06 -> WP8-07 -> WP8-04 --+
                                                                |
WP8-01 -> WP8-02 -> WP8-03 -> (07b) ----------------------------+
              \                                                 |
               +-> WP8-09 (acceptance track)                    v
                                              verification -> WP8-08
```

| Wave | Agent A | Agent B | Others | Checkpoint |
|---|---|---|---|---|
| 0 | — | — | plan review; integration owner starts WP8-00 | C0: plan amended; owner has the list of baseline section 5 |
| 1 | WP8-01 | WP8-05 (after WP8-00) | — | C1: build gates green and red as designed; PK1-P5 round 2 accepted |
| 2 | WP8-02 | WP8-06 | WP8-09 | C2: acceptance suite from source and from the wheel on three interpreters; integration loop for WP8-05 and WP8-06 |
| 3 | WP8-03, then 07b | WP8-07 (07a) | — | C3: measurement recorded on an idle container; documentation tests green |
| 4 | — | WP8-04 | — | C4: notes check green against the matrix record |
| 5 | — | — | verification of PK1-P8 (at most two rounds); WP8-08 | C5: matrix regenerated, no row partially satisfied; feature freeze declared |

Sequential by necessity: WP8-01 before WP8-02 before WP8-03 (each uses
the artifact of the one before); WP8-05 before WP8-06 (both change the
core; one agent, one mental model); WP8-06 before WP8-07 (the pages
quote the final diagnostics); WP8-04 after the measurements and the
documentation. WP8-01 may start before WP8-00 ends, because it changes
no file of the shared server. The final build of WP8-01 and the runs of
WP8-02 and WP8-03 are repeated once on the commit that WP8-08 freezes;
results of an earlier commit are not release evidence.

File ownership is exclusive: `tools/release/`, `hatch_build.py`,
`pyproject.toml`, `tools/perf/` belong to agent A; `src/processkit/`
(except the release-data loader of WP8-01), `ontology/source/`,
`docs/`, `tools/gen/`, the root Markdown files, and `release-notes/`
belong to agent B; `tests/acceptance/` belongs to the acceptance track;
`dev-notes/` and `roadmap.yaml` belong to the integration owner.
Frozen during the phase: everything under `spec/`, the packaged
schemas and templates, the command table apart from H-S, and the
harness variable `PROCESSKIT_TEST_CMD`.

Rollback: every package is its own set of commits on a track branch
(`feat/pk1-p8-beta-impl`, `feat/pk1-p8-beta-tests`), merged by the
integration owner without squashing; a package that fails its
checkpoint is reverted as a whole. The release build writes only below
`dist/`.

## 4. Owned follow-ups assigned to PK1-P8 (complete list)

Collected from every verification report, closure, plan amendment, dev
note, and implementation log of PK1-P2 to PK1-P7. The third column
says whether the record itself names PK1-P8; "no" marks a follow-up
that had no owning phase until now and that this plan takes over.

| ID | Source | PK1-P8 named by the record | Follow-up | Severity | Owner in PK1-P8 |
|---|---|---|---|---|---|
| FU-01 | PK1-P2 `verification-closure.md`, "Residual risk" | before PK1-P9 | An ancestor directory above the destination can be replaced by a link between the last check and the write; needs a descriptor walk. Recorded as due before the release candidate | low | WP8-05 |
| FU-02 | PK1-P2 `verification-2.md` R-03, second half | no | `plan.inputs[].path` is absolute for an `apply -f` source outside the repository; no closure was recorded | minor | WP8-05 after OD-60, else re-classification in WP8-08 |
| FU-03 | PK1-P3 `verification-2.md` R2-02; PK1-P3 dev note "follow-up in PK1-P8" | yes | A signal during start-up ends the process by the signal, SIGINT with a traceback | low | WP8-05 |
| FU-04 | PK1-P4 plan amendments, "Open evidence gaps, owned by PK1-P8" | yes | Sources over `https` and `ssh` and an authenticated source were not exercised | evidence | WP8-05 (`https`); host (`ssh`, authenticated) |
| FU-05 | PK1-P4 plan amendments, same paragraph; PK1-P4 dev note | yes | No measurement with upstreams (PK-PERF-002); corpus generator with two locked upstreams | evidence | WP8-03 |
| FU-06 | `docs/dependencies.md` ("the platform matrix of supported versions is PK1-P8"); OD-35 | yes | Git floor 2.47.0 was tested with 2.47.3 only | evidence | WP8-08 records the versions of every matrix run; the host adds its own |
| FU-07 | PK1-P5 implementation log, "Not satisfied or only in part" | no | The warning of PK-INH-059 at shared-server start has no real-process test | low | WP8-05 |
| FU-08 | PK1-P5 implementation log, same list | yes | macOS and OpenSSL 3.5 were not available | evidence | WP8-02 (OpenSSL 3.5.7 is in this container with CPython 3.13); macOS on the host |
| FU-09 | PK1-P5 verification round 1, V-10 | no | The traceability matrix names 27 test files that do not exist | minor | WP8-00 |
| FU-10 | PK1-P7 plan amendments, "Owned follow-up", R-02 | yes | Client dry run: an unmerged history file should be a warning; two messages name the wrong subject | low | WP8-05 |
| FU-11 | PK1-P7 plan amendments, R-03 | yes | A flat skill's `SKILL.md` changed after the last write is not detected; nothing is lost | low | accepted as is (the verifier allows it); stated in `docs/guide/migration.md`, WP8-07 |
| FU-12 | PK1-P7 `verification-2.md` R-01 | no | The reference page lacks two supplement cases (title too long, derived name over 80 characters); the dev note has them | minor | WP8-07 |
| FU-13 | PK1-P2 dev note, "Interim, non-contract values (to remove before PK1-P8)" | yes | `cli.command-unavailable` and the later-phase stub list | low | WP8-06 (H-S) |
| FU-14 | PK1-P3 dev note, "Remaining" | no | The texts of the two supported MCP revisions were not compared method by method | evidence | WP8-08 |
| FU-15 | PK1-P7 dev note, "Open" | no | Run time and envelope size of `migrate` on a large v0 tree were not measured | evidence | WP8-03 |
| FU-16 | PK1-P5 verification round 1, observations | no | The reference should say that uncommitted Roles and Bindings take effect at once, and that every issuing CA needs a revocation list | minor | WP8-07 |
| FU-17 | PK1-P2 `verification-2.md`, observations | — | `git status` output that does not parse | closed in PK1-P2 (implementation log: fails closed); listed for completeness | — |
| FU-18 | PK1-P5 verification round 1, gate commands | no | Repository-wide `ruff check` fails in files outside the v1 package | low | WP8-08 defines the lint scope of the gate |
| FU-19 | cycle §10; PK1-P4 and PK1-P5 dev notes | no | The notes still say they await runs that happened; PK1-P5 and PK1-P6 have no `devNote` link | minor | WP8-08 |
| FU-20 | PK1-P3 dev note, "Remaining" | no | Loading a snapshot is not interruptible by cancellation; `get`, `explain`, `ontology` check only at the start | low | not changed in PK1-P8; listed under known issues (WP8-04) |

## 5. Findings of the PK1-P6 proof: inside the contract or not

| Finding | Inside the contract (PK1-P8) | Needs an owner decision or a specification change (OD-59) |
|---|---|---|
| F-01 invalid item vanishes from the session | Documentation only: `authoring.md` and `mcp-setup.md` say that `processkit:health` and `processkit validate` are where an invalid item shows | Reporting the item in the briefing or in `get_context` changes readings N-09 and N-24 of PK1-P3 and the briefing format: `mcp-context-serving@v2` or a new reading. The proof ranks this first |
| F-02 sentence triggers never match | Documentation only: triggers are word sets; the worked example | A validation warning (new code), new placeholder text in the templates (frozen release data), or stemming (`matching.bases.trigger`): `content-kinds@v2`, `mcp-context-serving@v2` |
| F-03 wrong cause in `ontology.invalid-reference` | H-03: message and fix text | — (a different code would be a contract change) |
| F-04 schema violation does not say what is allowed; nothing prints a schema | H-04: the reason names allowed values; `authoring.md` says where the schemas are | A command or option that prints a schema or a template: `cli@v2`, after the freeze |
| F-05 no template for Role, Container, Binding | H-05: the fix names location and required members; hand-written examples in `authoring.md` | Templates for the three kinds: `content-kinds@v2` (also OD-08) |
| F-06 every level carries the references of the whole item | — | `status.references` per level or per section: `ontology@v2` or `content-kinds@v2` |
| F-07 a file outside the declared locations is silent | Documentation only | A warning for unknown directories below the content directory: `repository-storage@v2` (PK-STORE-002 forbids scanning undeclared paths) |
| F-08 `validate PATH` is read as a kind | H-08: fix text | — |
| Smaller observations (profile basis, path basis, empty TITLE of Roles, briefing index, doubled tool result) | Stated in the guides where a user meets them | Each is the contract; no proposal from this phase |

## 6. Security, compatibility, and migration consequences

- Security: WP8-00 closes authentication and disclosure findings; every
  fix has a negative test. WP8-01 adds supply-chain gates and pins the
  build requirement. WP8-05 FU-01 changes the write path, the most
  sensitive code of the CLI; its tests repeat the link reproductions of
  the PK1-P2 verification. H-04 must not echo input.
- Compatibility: no schema, code, exit code, command, or default
  changes. Message and fix texts change (H-03 to H-08); one interim
  code disappears (H-S); `sourceCommit` of an artifact changes from
  zeros to the commit. All three are listed in the changelog.
- Migration: none for v1 content. The guide states the burdens of
  `migrate --from v0`.
- Recovery: the release build is repeatable and writes only below
  `dist/`; nothing is published.

## 7. Risks

| Risk | Effect | Mitigation |
|---|---|---|
| The owner does not decide OD-55 (V-02 to V-04) | WP8-00 cannot close; no accepted matrix | The implementation track prepares the correction; the owner chooses between correction and residual at C0 |
| OD-19 stays open | Release journey 5 fails with a validating client; the beta would ship a known break for the `mcp` SDK | Listed as a known issue; the owner decides before PK1-P9 at the latest |
| A8-02 stays open | No signed artifact; PK-SEC-010 and -030 open; a published beta is not possible under A8-06 | Decision requested at C0; the container work does not depend on it |
| The stamp breaks reproducibility or the drift check | G5 or G7 fails | Design constraints 1 and 5 of WP8-01; tests for both |
| Pinning the build requirement or limiting the source distribution breaks `uv build` | no artifact | G7 and WP8-02 step 7 run in the same package |
| Acceptance tests pin message texts or the removed code | failures after WP8-06 | The integration owner runs the suite at C2 and classifies each failure (test defect, implementation defect, contract defect) |
| The acceptance suite does not fully honour `PROCESSKIT_TEST_CMD` (A8-15) | the artifact run proves less than it claims | WP8-09 checks; the runner environment has no `processkit`, so a bypass fails loudly |
| CPython 3.14 final cannot be obtained with the pinned `uv` | PK-CLI-045 without evidence | A8-04; the tool version is recorded |
| Measurement noise on a shared container | wrong p95 | WP8-03 runs alone; the record names the host; the reference host stays open |
| PK-PERF-003 is missed (smoke of 2026-11-12: `get_context` p50 392 ms, p95 480 ms with 50 principals; 384 decision records per request) | the beta ships with a missed "should" objective | Reported, not tuned in this phase; WP8-03 reports the split by request class. The PK1-P5 dev note attributes the cost to the decision-record granularity of `access-control@v1` (OD-56), which this cycle did not check. The owner decides between a `@v2` change and accepting the number for v1.0 |
| FU-01 changes the write path late | regressions in every writing command | It runs in wave 1, before the hardening and the documentation; the full acceptance suite follows |
| Documentation written from the specification instead of from output | pages describe behaviour that does not exist | Rule of WP8-07 and `tests/unit/docs/` |
| Feature freeze declared while 61 decisions are open | later `@v2` changes reopen frozen behaviour | A8-08: such a change is a new beta number, not a reopening of PK1-P8 |
| The work of PK1-P5 round 2 and PK1-P8 overlap in the core | merge conflicts | WP8-05 starts after WP8-00 |

## 8. What stays open after PK1-P8

For the human-controlled host (handover of WP8-08):

- The matrix of WP8-02 on x86_64 Linux and on x86_64 and arm64 macOS
  for CPython 3.12, 3.13, 3.14 (PK-CLI-016, -018, -045).
- Case-insensitive filesystem, path handling, file replacement,
  signals, and terminal behaviour on macOS by explicit black-box runs
  (PK-CLI-019, -020); OD-46 is observable only there.
- `fetch` over `ssh` and from an authenticated source; other Git
  versions (FU-04, FU-06).
- The documentation site build and its deployment (A8-14).
- A secret scan of the artifacts, if G11 could not run.
- Tag, signatures, publication, post-publication verification.

For PK1-P9:

- The seven release journeys from exact candidate artifacts on every
  target, with no unexplained skip (PK-REL-002).
- PK-PERF-004 on the reference host, in the release evidence (A8-03).
- PK-REL-001 (exact annotated tag, signatures), PK-SEC-010, PK-SEC-030,
  and security journey 8 steps 1 to 4.
- The host gate itself: a version-bound handover that validates
  against the handover schema of the host standard
  (`.standards/schemas/host-gated-release-handover-v1.schema.json`),
  and the conformance cases of the host-gated release standard. PK1-P8
  delivers only the portable verifier and a handover list.
- The release preparation gate of the verification standard on
  `release/v1.0.0-rc.N`.

For PK1-P10: PK-REL-003, publication, independent verification of the
published artifacts, roadmap `released`.

For the owner:

- The 61 decisions of baseline section 5, first OD-55, OD-19, OD-58,
  OD-59 (F-01, F-02), OD-38, OD-39.
- A8-02 (signing identity), A8-03 (reference host), A8-06 (whether a
  beta may be published with a stated partial matrix), A8-11 (PK1-P6),
  A8-13 (v0 and alpha remnants on `main`), A8-14 (documentation site).
- The acceptance of the conformance matrix, the squash merge of
  `feat/pk1-p8-beta` to `main`, the status changes in `roadmap.yaml`,
  and the approval of `release/v1.0.0-beta.1`.
- The specification versions `@v2` that the accepted proposals need;
  each is a `spec/` branch and, if it changes behaviour, a new beta.

Not planned anywhere and named so that it is not assumed: the
conversion of this repository and of the standards repository to
processkit (OD-58), and the removal of v0 and alpha code from `main`
(A8-13).
