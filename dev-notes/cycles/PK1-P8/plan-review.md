# PK1-P8 — plan review (gate §4)

Gate: §4 of `.standards/spec-driven-development-cycle.md`, one round.
Reviewer: Claude Opus 5.5 (`claude-opus-5-5`, Anthropic), a separate
agent that did not write the plan and received none of the author's
reasoning. Branch `feat/pk1-p8-beta` at `d47f89ed` (worktree under the
session scratch directory). Date: 2026-11-12.

Reviewed: `baseline.md`, `conformance-matrix.md` with its generator,
and `plan.md` of this directory, against `roadmap.yaml` (PK1-P8 to
PK1-P10), `docs/v1/*`, the nine frozen specifications, the standards
named in the brief, the cycle records of PK1-P2 to PK1-P7, the PK1-P5
verification report at `8f797c29` (read with `git show`, not on this
branch), the fix commit `62276557`, and the PK1-P6 note.

Information barrier: no test source under `tests/acceptance` was read;
only `conftest.py` and the `DEFERRED-*.md` files. No product code was
written. One `uv build` ran into the scratch directory to inspect the
artifacts; `git status` was clean afterwards and the build was deleted.

## Verdict

**Approve with amendments.** One blocking, twelve major, and nine minor
findings. The blocking finding must be amended before WP8-00 starts;
each major finding before the work package it names starts. The
overall shape (container part versus host and owner part, two
implementation agents, fail-closed release gates, no signing, tagging,
publishing, or merging in the container) is sound.

Test-readiness (§4): all nine specification versions are frozen and
test-ready. `sha256sum -c FREEZE.sha256` passes in each `spec/<slug>/v1`,
the nine `spec/<slug>/v1` tags exist, and
`python3 .standards/standards.py check-specs` reports ok.

## Check 1 — the matrix rows, by an independent script

- A separate script with a looser pattern (any list item that starts
  with an optionally bold `PK-<AREA>-<NNN>`, HTML comments removed)
  finds 474 normative IDs, all unique, with the per-specification
  counts of the baseline (57, 38, 71, 75, 81, 48, 45, 27, 32). The IDs
  inside HTML comments are retired governance-draft IDs; none is
  normative.
- The matrix has 493 rows, no duplicate, and no specification ID is
  missing.
- `docs/v1` contains 22 bold IDs, not 19: `product-definition.md`
  defines PK-PROD-002, PK-PROD-013, and PK-PROD-024 with MUST wording.
  The matrix and the baseline omit them (finding 2).
- Sample: every row of the "not satisfied" tables of P2 verification-2,
  P3 verification-2, P4 verification-2, P7 verification-2, and P5
  verification-1 (64 rows, 46 distinct), plus five seeded-random rows
  of each of the twelve source groups (60 rows), compared with the
  report, the closure, the traceability classification, and the
  `DEFERRED-*.md` files. Statuses that repeat a verifier statement
  agree. The wrong, optimistic, or unsupported rows are listed in
  section "Matrix rows to correct". They come in four groups:
  closures that no verifier checked, rows the plan or the deferral
  files treat as open but the matrix calls satisfied, deferrals
  without authority, and rows that the plan's own work would change.

## Findings

### 1 — blocking — WP8-00 implements owner decisions, takes over PK1-P5

References: P5 `verification-1.md` (`8f797c29`), "For the owner (no
implementation action until decided): V-08 ... and V-09"; commit
`62276557` (`server/auth/principal.py` adds `RESERVED_PREFIX =
"system:"` with the comment "interim reading of verification round 1,
V-09"; `server/auth/chain.py` makes a proxy connection exclusive and
removes the anonymous fallback); baseline OD-55 ("V-08 and V-09
hardened by `62276557`"); plan WP8-00 step 2 ("merge ... the accepted
part of `62276557` (V-01, V-06 to V-09)"); cycle §7.

Problem:

- V-08 and V-09 change observable authentication results. A proxy
  connection no longer falls back through the chain. Every
  identifier, including OIDC groups, that starts with `system:` is now
  refused. The frozen text allows both, and the P5 verifier reserved
  both to the owner. Merging them as "hardening" makes the container
  decide an owner question. It also silently turns PK-ACC-012,
  PK-ACC-035, PK-ACC-037, and PK-ACC-039 into deviations.
- WP8-00 makes PK1-P5 closure a PK1-P8 work package. PK1-P5's
  round-1 corrections are still in progress on its own branch, and
  `feat/pk1-p5-access-impl` already has `57846f37` after `62276557`,
  so step 1 inspects a stale commit. Two cycles would own the same
  rows and the same plan-amendments file (also WP8-08).
- The PK1-P5 implementation track and its verifier are not counted in
  the agent cap.

Amendment:

1. Replace WP8-00 with entry gate E0: "PK1-P5 is closed in its own
   cycle record". That means verification round 2 by the PK1-P5
   verifier, `verification-1.md` and `verification-2.md` on
   `feat/pk1-p5-access`, and the P5 plan amendments carrying OD-54 to
   OD-56 and the items of finding 6. Only then does PK1-P8 merge the
   tip of `feat/pk1-p5-access`. PK1-P8 owns no P5 row.
2. Hold the V-08 and V-09 behaviour out of the merge until the owner
   decides. Otherwise record each change as an interim reading with
   its own owner-decision row and a proposed `access-control@v2`
   change, and mark PK-ACC-012, -035, -037, and -039 "satisfied under
   an interim reading".
3. Count the PK1-P5 implementation track and the PK1-P5 verifier
   against the cap of three sub-agents. While they run, at most one
   PK1-P8 implementation agent works.

### 2 — major — three `docs/v1` IDs are not traced

References: `docs/v1/product-definition.md` lines 88, 113, 126;
baseline section 1 ("19 non-normative IDs"); matrix section 1.

The matrix traces the non-normative `docs/v1` IDs, but it misses
PK-PROD-002 (ship no organization's governance content), PK-PROD-013
(processkit's own repositories governed with the published ontology
and schemas), and PK-PROD-024 (no language model, agent loop, or
replacement of other tools).

Amendment:

- Add the three rows; the matrix then has 496 rows. Extend the
  generator to extract every bold `PK-` ID of `docs/v1/*.md`.
- PK-PROD-013 is blocked by OD-58. Nothing of this repository is
  governed by processkit.
- PK-PROD-002 is deferred to WP8-01 gate G8, because the source
  distribution ships `.standards/`, the v0 tree `src/context/`, and
  `archive/` (finding 8).
- PK-PROD-024 is classified by inspection in the PK1-P8 verification.

### 3 — major — "satisfied" rows without independent verification

References: P2 `verification-2.md` (R-01 to R-03 major and minor;
"closing items 1 and 2 needs either a further targeted re-check ... or
the owner's explicit acceptance"); P2 `verification-closure.md` (the
re-check was done by the integration owner); P4
`plan-amendments.md` (R-01 corrected by `942e3d11` after round 2); P2
`implementation-log.md` ("PK-TEST-001: no fixtures for the 66
generated concept schemas ..."); the generator, which defaults every
row without an override to "satisfied".

The matrix defines "satisfied" as the last verifier statement or a
recorded closure. In practice that admits closures that no verifier
checked:

- PK-STORE-013, PK-CLI-013 (the R-03 `format` half has implementer
  evidence only), PK-SEC-004, PK-CLI-027, PK-OUT-001, and PK-CLI-055:
  the last verifier said "partially satisfied".
- PK-INH-041 and the rows of its R-01 reading (PK-INH-042, -044,
  -045, -054): same situation.
- Seven `docs/v1` rows whose evidence says "no verifier row":
  PK-ARCH-001, -002, -014, -015, PK-TEST-001, -002, and -008.
- PK-TEST-001: the P2 implementation log contradicts it, and no
  later record shows the missing fixtures.

Amendment:

1. Add the status qualifier "closure not independently verified" and
   use it for these rows.
2. The brief of the PK1-P8 verification names each of them as a
   mandatory re-verification target, with the original reproductions.
3. Classify PK-TEST-001 as "partially satisfied" until fixture
   coverage per schema is shown.
4. The generator should derive "satisfied" only from a positive
   statement, and report any row that has no such statement.

### 4 — major — matrix rows contradict the plan and the deferral files

References: `tests/acceptance/DEFERRED-part2.md` (PK-CLI-017 "absence
of GNU userland and of Git credentials on a release artifact | P8");
`DEFERRED-part1.md` (PK-MODEL-001, PK-MODEL-005 "published file
`ontology-registry.json` and the release gate | release"); plan WP8-01
and WP8-02 rows; `spec/repository-storage/v1/requirements.md`
PK-STORE-030 (owner note: no v1 trigger).

- PK-CLI-017 is "satisfied", but WP8-02 and WP8-09 both claim its
  artifact half. Status: deferred to P8, one owner (finding 15).
- PK-MODEL-001 and PK-MODEL-005 are "satisfied", but WP8-01 claims
  their release-file half. Status: deferred to P8 (WP8-01).
- PK-STORE-030 is listed under WP8-01, but it is satisfied and its
  vendoring clause has no v1 trigger. Drop it from WP8-01 or state
  what the gate checks.

Amendment: apply the statuses above and give each half exactly one
owning work package.

### 5 — major — deferrals without authority; host rows without an owner

References: traceability of PK1-P2, -P3, -P5 (PK-SEC-010 and -030
"deferred to PK1-P8"; PK-PERF-004 "release evidence are P8"); cycle §4
classification list; `interfaces.yaml` `performance.method.host`;
`spec/cli/v1` PK-CLI-019 and -020.

- PK-SEC-010, PK-SEC-030, and PK-PERF-004 are shown as "deferred to
  P9, P10, or host", but nobody authorized the move out of PK1-P8.
  Under §4 they are "blocked by an unresolved decision" (A8-02,
  A8-03), not "deferred with explicit authority".
- PK-PERF-001 to -003 cannot become satisfied through WP8-03: the
  method fixes the host (a GitHub-hosted x86_64 runner), and this
  container is not that host. The plan must state their status after
  WP8-03: development-host evidence, blocked by A8-03.
- The host parts of PK-CLI-016, -018, -019, -020, and -045 belong to
  PK1-P8 (baseline section 3), but no work package and no owner
  exists for the host run. WP8-08 only writes a list.
- PK-CLI-019 applies to Linux as well. Linux offers case-insensitive
  directories (ext4 and tmpfs `casefold`), so "needs macOS" is not the
  whole rationale.
- The host list of plan section 8 omits "file locking", which
  PK-CLI-020 names.

Amendment:

1. Reclassify PK-SEC-010, -030, and PK-PERF-001 to -004 as blocked by
   A8-02 or A8-03.
2. Add a work package WP8-10, "host phase of PK1-P8". It is run by
   the human operator under the host standard, and the owner
   authorizes it. Its input is the handover of finding 7, and it owns
   the host parts of the platform rows. Linux `casefold` is in its
   scope, unless the container can mount one.
3. Add "file locking" to the PK-CLI-020 host scope.

### 6 — major — the owner-decision list is incomplete or misstated

Details are in section "Owner decisions missing from the list". In
short:

- V-08 and V-09 are misstated as done hardening (finding 1).
- The reading N-38 (DR-05) is missing.
- The integration owner's decision (d) of P4 round 2 (O-6) is missing.
- Readings and contract defects of the P2 and P3 implementation logs
  never reached any owner list.
- The P7 records claim owner decisions that the baseline lists as
  pending.
- OD-54 lumps D5-01 to D5-09 and leaves D5-04 and D5-06 unnamed.

Amendment: add the missing rows. Reconcile the P7 wording (either cite
the owner's decision and close OD-05, OD-11, and OD-47, or correct the
P7 records to "integration owner's provisional default"). Make WP8-08
carry the lifted items into the plan amendments of each cycle.

### 7 — major — handover deferred to PK1-P9; container work left to host

References: `.standards/human-controlled-host-phase-execution.md`
("A project MUST keep deterministic preparation ... and all checks that
can run safely in the restricted environment on that side"; the
producer creates the immutable, version-bound handover; conformance
with `host-gated-release-handover-v1.schema.json`);
`host-gated-release-conformance.md` (dry-run case); plan section 8 ("The
host gate itself ... PK1-P9"; "PK1-P8 delivers only the portable
verifier and a handover list"); baseline 4.2.

Problem: the baseline defines "beta publishable" as host evidence,
signatures, and publication (A8-06: a beta is a release). Yet the
producer side of the handover is planned for PK1-P9. So the host part
of PK1-P8 (finding 5), and any beta, would run without a conforming
handover.

The plan also leaves to the host work that the container can do:

- the documentation site build (`hugo` is downloadable here, the
  network is reachable, and the setup script downloads it);
- the secret scan G11 (a Python scanner can be pinned with hashes
  through `uv`);
- the `https` fetch fixture of FU-04 (`git http-backend` behind a
  local Python TLS listener);
- possibly the Git floor 2.47.0 of FU-06 (build it from the source
  tarball if a compiler is present).

Amendment:

1. WP8-01 or WP8-08 produces a version-bound handover that validates
   against the handover schema. Its candidate identity is the commit
   that WP8-08 freezes, and it binds the artifact digests, toolchain,
   and target claims.
2. The container runs the producer-side cases of the conformance
   document that apply, including `--dry-run` (full validation, no
   mutation).
3. Run the four checks above in the container. Each leaves only a
   recorded reason to cross the boundary.

### 8 — major — gaps in the release build package (WP8-01)

References: PK-REL-001; PK-SEC-011, -012, -031; PK-OUT-005 and
`version.schema.json` ("Full Git commit ID the release was built
from"); `security-and-software-supply-chain.md` "Release supply
chain"; the verification standard, "Release artifacts and provenance";
the Git standard (tag after the squash merge); a measured `uv build` at
`d47f89ed`.

The source distribution was measured. Besides `archive/` (6633
entries) it ships:

- `src/context/` (1039 v0 files) and `src/.processkit/` (39);
- `.standards/` (company governance content, PK-PROD-002);
- `.agents/`, `.codex/hooks.json`, and `.claude/settings.json`;
- `.devcontainer/Dockerfile.local` and
  `docker-compose.override.yml`;
- `.github/`, `fixtures/`, and `examples/`;
- `release/` (the alpha Ed25519 key);
- `processkit-v1.0-rfc-draft.md` and `.gitmodules`.

G8's exclusion list names only six of these. The wheel is clean: only
`processkit/` and its metadata.

Amendment:

1. G8 is an explicit allow-list in `pyproject.toml`
   (`[tool.hatch.build.targets.sdist] only-include`). The list is
   recorded in the plan: `src/processkit`, `tests/unit`, `tests/fakes`,
   `tests/acceptance`, `tests/golden`, `pyproject.toml`, `uv.lock`,
   `README.md`, `LICENSE`, `CHANGELOG.md`, `hatch_build.py`, and the
   stamp file. Add `spec/` and `ontology/` only if a test needs them.
   The gate tests the absence of `src/context`, `.standards`, and every
   dot directory. Cite PK-PROD-002 and PK-ARCH-002.
2. G3 pins the whole build-requirement closure (`hatchling` and its
   dependencies) with hashes through a hashed build-constraints file.
   G12 records the `uv` version and the interpreter as the toolchain.
3. Add a static security analysis gate (for example `ruff` rule set
   `S` or `bandit`, pinned), which the security standard requires.
4. Review the licenses of the whole locked closure, not only the
   direct dependencies.
5. `rpds-py`, `cryptography`, and `cffi` are platform wheels. Generate
   the bill of materials from the locked closure (or one per target),
   name the platform it describes, and list the external runtime
   prerequisites (CPython, OpenSSL through `ssl`, Git 2.47 or later)
   separately.
6. Add a gate that the package version (`1.0.0b1.dev0`) and the
   `release` value of `_data/release.json` (`1.0.0-beta.1.dev.0`)
   denote the same version. Today both are maintained by hand.
7. Add a gate that the wheel's long description is the current
   `README.md`, built after WP8-07.
8. `sourceCommit` and the squash merge: the release build runs on the
   `release/` commit. After the squash merge that commit is not on
   `main`, and the release branch is deleted, so the stamped ID becomes
   unreachable. Record this as a new ambiguity (finding 13 lists it as
   M-01) with a default: stamp the release commit, record its tree ID
   in the build record, and have the publisher verify that the tag
   tree equals it. The owner decides whether the artifact should also
   carry the tree ID.
9. G6 needs `SECURITY.md` from WP8-07 (wave 3). C1 cannot be green
   unless G6 is expected red until wave 3. State that, or move the
   `SECURITY.md` channel to WP8-01.

### 9 — major — the artifact run does not yet fully prove PK-REL-002

References: `tests/acceptance/conftest.py` (`clean_env` passes
`PYTHONPATH` and `VIRTUAL_ENV` through; `PROCESSKIT_TEST_CMD`); plan
WP8-02 steps 2, 4, and 6; PK-CLI-017, -018.

Gaps:

- Step 2 installs the wheel with its version ranges, so the tested
  dependency versions are whatever the index serves that day, not
  `uv.lock`.
- Only the `[server]` installation is tested. A plain installation is
  the default for CLI and stdio users.
- A `PYTHONPATH` or `VIRTUAL_ENV` that points at the source tree would
  reach the program under test.
- "Minimal `PATH` (Git only)" is not minimal on Debian, where `git` is
  in `/usr/bin` next to the GNU tools.
- `tests/unit/docs` runs in process from the source tree, so it is no
  artifact evidence.

Amendment:

1. Install with the hashed export of the lock as constraints
   (`uv export --frozen --no-dev --extra server`), and record every
   installed distribution and version in `matrix-record.json`.
2. Run a second combination without the extra: the acceptance
   subsets of cli, ontology, content kinds, repository storage, and
   mcp stdio, plus the `cli.server-extra-missing` check.
3. The verifier unsets `PYTHONPATH` and `VIRTUAL_ENV`. It asserts from
   the installed environment that `processkit` resolves into its
   `site-packages`, and it records the result.
4. Build the minimal `PATH` from a directory that holds only a link to
   `git`.
5. Label the in-process documentation tests as source-tree evidence.

The PK1-P8 run proves the mechanism only; the matrix already says so.

### 10 — major — the performance method and the 0.4 s result

References: `spec/mcp-context-serving/v1/interfaces.yaml`
`performance.method` ("50 principals ... each calling get_context in a
loop for 60 s, alternating cached and uncached; p95 per class");
PK-PERF-003; baseline 4.1 (60 requests per principal; p50 compared
with the 50 ms objective); P5 verification-1 V-05 (every tool call
writes `access.decision` records for every OntologyExtension through
the kind-table lookup).

Problems:

- The baseline compares a p50 with an objective that the method
  states as p95 per class.
- The smoke did not alternate the classes and ran 60 requests instead
  of 60 seconds.
- The number is consistent with Little's law for a closed loop
  without think time: 50 principals at 122 requests per second gives a
  mean of 50 / 122 = 0.41 s. That is service time multiplied by
  concurrency, not a per-request cost of 0.4 s. A closed loop of 50
  principals at 50 ms needs about 1000 requests per second.
- Whether "sustain 50 concurrent principals at these latencies" means
  that load, or 50 connected principals at a stated request rate, is
  not defined. That is a specification ambiguity for the owner (M-02).
- Part of the 384 records per request may come from the V-05 defect,
  not from the frozen granularity of OD-56. "Not tuned away" must not
  cover a defect.

Amendment: WP8-03 applies the method literally (classes alternate per
principal, 60 s, p95 per class) and adds an investigation that is
recorded but has no gate:

1. single-principal HTTP latency next to stdio;
2. throughput and p95 at 1, 5, 10, 25, and 50 principals;
3. a profile of one request (TLS, authentication, access set,
   assembly, decision-record serialization and sink);
4. the log sink as file versus a drained `stderr` pipe;
5. the decision records per request before and after the V-05 fix.

Classify each cause:

- a defect inside the contract: fix it (WP8-00 or E0 for V-05);
- a cost of the frozen design: a known issue, owner decision OD-56;
- the load model: a new owner decision on `performance.method`.

Measure after E0 and on the idle container (finding 15).

### 11 — major — H-03 is not inside the contract; H-04 needs a check

References: `spec/ontology/v1/interfaces.yaml` errors (condition of
`ontology.invalid-reference`: "reference not in a typed-reference
form"); P6 F-03; plan WP8-06 H-03 and H-04; PK-PROD-011, PK-ACC-023;
P5 V-02.

- H-03: the reference in F-03 has the typed form; its kind is not
  allowed in the field. The frozen condition of
  `ontology.invalid-reference` does not cover that case. Emitting the
  code there is either an implementation defect (another code applies,
  for example `ontology.schema-violation` with the field's pattern as
  `constraint`) or a gap in the frozen catalog. Both change an
  observable code. A new message would hide the question rather than
  answer it.
- H-04: naming the allowed `enum` and `const` values can, on the
  shared server, name kinds or values contributed by an
  OntologyExtension the principal cannot read. That is the V-02 class
  of disclosure.
- H-S, H-05, and H-08 are correctly judged.

Amendment:

1. Take H-03 out of WP8-06. Classify it in the PK1-P8 verification
   (or ask the P2 verifier's question again): implementation defect,
   then a code fix with an owner note; or specification inconsistency,
   then a new owner-decision row.
2. H-04 gets the differential non-disclosure oracle of the PK1-P5
   review (two worlds that differ only in unreadable items, also
   OntologyExtensions) and a length bound. Without that, H-04 stays on
   the CLI and stdio paths only.

H-S is contract-neutral, as the plan states. Two more checks make that
evidence: the generated CLI reference and `processkit --help` output
are byte-identical before and after, and `cli.command-unavailable` is
no catalog code of any frozen `interfaces.yaml`. The second was
checked here: there are no hits in `spec/`.

### 12 — major — documentation against the standard and against v0

References: `open-source-documentation-strategy.md` ("Development
documentation is visibly labeled and MUST NOT replace stable docs
before release"; the minimum release documentation gate; information
architecture items 3 and 6); `README.md` today ("The maintained v0.x
line is the supported/default release"); `origin/lts/v0`; the
`docs-site` `/v1.x/` preview of the alpha product; plan WP8-07 and
A8-14.

Problems:

- The plan rewrites `README.md` "for the v1 beta" on the line that
  will reach `main` while v0.x is the supported stable release. The
  plan does not say what happens to the v0 documentation or to v0
  support.
- The site keeps a `/v1.x/` section that describes another product. A
  published beta would point users at it.
- The plan has no concepts or explanation page and no troubleshooting
  page.
- `install.md` must say that a checksum from the same location is not
  authentication (PK-SEC-010).

Amendment:

1. `README.md`, `SECURITY.md`, and `MAINTENANCE.md` keep v0.x as the
   supported default until v1.0.0 and present 1.0.0-beta.1 as a
   labelled prerelease. Change that only on an owner decision (M-05).
2. The v0 documentation stays untouched. The alpha `/v1.x/` content
   is marked as superseded or replaced by the v1 guide pages as a
   labelled prerelease section. Build the site in the container
   (finding 7); its deployment stays with the owner.
3. Add `docs/guide/concepts.md` and `docs/guide/troubleshooting.md`,
   and link the existing `docs/reference/configuration.md` and
   `exit-codes.md`.
4. State in `install.md` that the checksum is integrity only.

### 13 — major — PK-COMPAT-002 and the alpha line

References: `spec/v0-migration/v1` PK-COMPAT-002 ("prereleases may
break contracts, provided the migration is documented"); baseline A8-09.

The default ("nothing of the alpha line carries over"; "whether alpha
installs can be migrated is not specified") documents no migration
from `v1.0.0-alpha.5`, the previous v1 prerelease.

Amendment: the beta notes either document the manual path from an
alpha.5 installation (uninstall the alpha, keep the content, run
`processkit migrate --from v0` where the content is v0, or re-author)
and its rollback, or the owner records that the alpha line is a
separate product for PK-COMPAT-002. Move A8-09 to the owner list as a
pre-publication decision.

### 14 — minor — the matrix generator is not reproducible

The generator reads `matrix-head.md`, `matrix-mid.md`, and
`matrix-doc.md` from an absolute path in the session scratch directory
under `/tmp`, not from `matrix-generator/`. It also defaults any row
without an override to "satisfied" (finding 3).

Amendment: read the three files relative to the generator, and add a
`--check` mode that WP8-08 runs.

### 15 — minor — ownership overlaps and ordering

- PK-CLI-017, artifact half: WP8-02 step 6 and WP8-09.
- PK-CLI-046 and PK-COMPAT-004: `notes_check.py` of WP8-04 and the
  release-notes tests of WP8-09.
- The P5 plan amendments: WP8-00 step 5 and WP8-08.
- Part 07b is given to agent A, but section 3 makes agent B the owner
  of the root Markdown files.
- WP8-03 needs an idle container, but in wave 3 agent B runs the
  documentation tests.
- WP8-09 needs the format of `build-record.json`, which is not
  frozen.

Amendment: one owner per half-row; give 07b to agent B, or change the
ownership rule; schedule WP8-03 in a slot with no other agent; freeze
the build-record fields at C1.

### 16 — minor — the feature-freeze declaration

The plan declares the freeze at C5 through the integration owner,
while A8-08 names the owner. A freeze recorded on a feature branch
takes effect only with the owner-approved merge, and "feature" is not
defined.

Amendment: WP8-08 proposes the freeze in the dev note with its
definition: any new command, option, diagnostic code, schema member,
default, or template is a feature; message and fix texts and
corrections that restore conformance are not. The freeze takes effect
with the owner's approval of the merge to `main`. A8-08 (a decision
after the freeze creates a `@v2` version and a new beta number) stays.

### 17 — minor — Definition of Done (§10)

- Add E0 (PK1-P5 closed) to the Definition of Done.
- Add to the PK1-P8 verification scope the PK1-P6 deliverables that
  no one verified independently: `examples/ticket-handling/` and
  `tests/unit/examples/`.
- `release-deferrals/v1.0.0-beta.1.md` records proposals until the
  owner authorizes them.
- FU-11 ("accepted as is") and FU-20 ("not changed in PK1-P8") need
  an accepting owner and a target phase or version, as §10 requires
  for follow-up work.

### 18 — minor — follow-ups missing from plan section 4

- P4 implementation log, "Not satisfied or only in part": a failed
  `fsck` during `fetch` is reported as
  `inheritance.upstream-unreachable`, not as a content failure.
- P2 implementation log: PK-CLI-029 interruption is tested by
  injection, not with real signals. This belongs with the PK-CLI-020
  host scope.
- P5 implementation log: review F-02 (renegotiation not executable;
  certificate expiry on a kept-alive connection tested with a settable
  clock only) is an evidence gap.
- P3 implementation log: PK-MCP-040, abandoned work after a timeout
  still counts against the concurrency limit. Fold it into FU-20 and
  the known issues.
- P5 verification-1 observation: a CA bundle with a private-key block
  is accepted at start. Hygiene only; record it in the security page.

Amendment: add them as FU-21 to FU-25, each with an owner.

### 19 — minor — further status qualifiers

- PK-SEC-025 rests on deviation D5-05 (idle timeout until the first
  byte, header timeout from it): use "satisfied under an interim
  reading", OD-54.
- PK-ACC-026 and PK-ACC-053 also rest on N-38.
- PK-OUT-005: the deferral is still unauthorized (P2 verification-2);
  state "pending OD-12" in the row.

### 20 — minor — PK1-P6 F-02 is also a specification inconsistency

The frozen worked example uses sentence triggers that never match
under `matching.bases.trigger` (P6 note F-02). The plan treats F-02 as
documentation only.

Amendment: record the inconsistency between the frozen example and
the matching rule as a specification-inconsistency entry for the
owner, in addition to the documentation.

### 21 — minor — ambiguities A8-xx

Judgement on A8-01 to A8-15:

- All are real.
- The defaults are best supported except:
  - A8-01 (see finding 1);
  - A8-09 (see finding 13);
  - A8-10: texts are not contract, but H-03 is not a text question
    (finding 11);
  - A8-07: add the version-consistency gate of finding 8.
- A8-02: frame the owner decision as two concrete options. Either
  adopt `.github/workflows/release.yml` as `security@v1` requires
  (the container may draft it, never run it), or change the identity
  in `security@v2`.

Missed ambiguities, each with a proposed default:

| ID | Ambiguity | Proposed default | Who decides |
|---|---|---|---|
| M-01 | `sourceCommit` of an artifact built on `release/vX` becomes unreachable after the squash merge; PK-REL-001 "built from ... an exact annotated tag" against the Git and host standards (tag after the merge, tree equality) | Build on the release commit, record its tree ID, the publisher verifies tag tree = recorded tree; PK-REL-001 is read through the standards | Owner |
| M-02 | Load model of PK-PERF-003 and `performance.method.concurrency` (closed loop without think time versus a request rate) | Literal method (closed loop, alternating, 60 s); report throughput and the curve of finding 10 | Owner (`mcp-context-serving@v2`) |
| M-03 | Which dependency versions the release evidence covers: locked versions, or the ranges a user resolves at install time | Test the locked closure; record it; the notes state the tested versions | Owner |
| M-04 | The bill of materials of a pure wheel with platform-specific dependencies | Generated from the locked closure, per target where wheels differ | Integration owner |
| M-05 | Status of v0.x during the v1 beta (supported default, security fixes) | v0.x stays the supported default until v1.0.0 | Owner |
| M-06 | Whether a beta is published at all: the roadmap has release candidates (PK1-P9) and v1.0.0 (PK1-P10), but no beta item | PK1-P8 prepares a beta candidate; publication is an explicit owner decision with a release record | Owner |
| M-07 | PK-PROD-013 against the unfinished dogfooding (OD-58) | Row blocked by OD-58 | Owner |
| M-08 | Which code `ontology.invalid-reference` versus another applies to a typed reference of a kind the field does not allow (H-03) | Classified by the verifier; no text change before | Verifier, then owner |

### 22 — minor — model and agent accounting

At most two implementation agents run at once in the plan. In wave 2,
however, agent A, agent B, and the acceptance track run together, so a
plan reviewer, a verifier, or a PK1-P5 track cannot start then. State
this, and put the PK1-P5 tracks into the wave table (finding 1).

## Matrix rows to correct

| Row | Matrix status today | Correct status |
|---|---|---|
| PK-PROD-002 (missing) | — | deferred to P8 work package: WP8-01 (G8 allow-list) |
| PK-PROD-013 (missing) | — | blocked by an unresolved decision: OD-58 (not satisfied) |
| PK-PROD-024 (missing) | — | to be classified by inspection in the PK1-P8 verification |
| PK-STORE-013 | satisfied | satisfied, closure not independently verified; residual FU-01 (WP8-05) |
| PK-CLI-013 | satisfied | partially satisfied until verified (R-03 `format` half has implementer evidence only) |
| PK-SEC-004 | satisfied | satisfied, closure not independently verified (R-02) |
| PK-CLI-027 | satisfied | satisfied, closure not independently verified (R-02) |
| PK-OUT-001 | satisfied | satisfied, closure not independently verified (R-02) |
| PK-CLI-055 | satisfied | satisfied, closure not independently verified (R-02) |
| PK-INH-041 | satisfied under an interim reading | partially satisfied until verified (P4 R-01 closed after the last round), under the interim reading |
| PK-ARCH-001, -002, -014, -015 | satisfied | not independently verified; classified in the PK1-P8 verification |
| PK-TEST-001 | satisfied | partially satisfied (P2 implementation log: fixtures missing for 66 concept schemas and other specifications' schemas; no later evidence cited) |
| PK-TEST-002, PK-TEST-008 | satisfied | not independently verified; classified in the PK1-P8 verification |
| PK-CLI-017 | satisfied | deferred to P8 work package: WP8-02 (artifact half; `DEFERRED-part2.md`) |
| PK-MODEL-001, PK-MODEL-005 | satisfied | deferred to P8 work package: WP8-01 (release-file half; `DEFERRED-part1.md`) |
| PK-STORE-030 | satisfied (and claimed by WP8-01) | satisfied; remove it from WP8-01 |
| PK-SEC-010, PK-SEC-030 | deferred to P9, P10, or host | blocked by an unresolved decision: A8-02 (no authority for the move out of PK1-P8) |
| PK-PERF-004 | deferred to P9, P10, or host | blocked by an unresolved decision: A8-03 |
| PK-PERF-001, -002, -003 | deferred to P8 work package: WP8-03 | blocked by an unresolved decision: A8-03 (and M-02 for -003); WP8-03 adds development-host evidence only |
| PK-CLI-019 | deferred to P9, P10, or host: "needs macOS" | deferred to WP8-10 (host), rationale: macOS and Linux `casefold` |
| PK-SEC-025 | satisfied | satisfied under an interim reading: D5-05 (OD-54) |
| PK-ACC-026, PK-ACC-053 | partially satisfied | partially satisfied; add reading N-38 (DR-05) |
| PK-ACC-012, -035, -037 | satisfied | unchanged now; "satisfied under an interim reading" if the V-08 and V-09 changes of `62276557` are merged (finding 1) |
| PK-OUT-005 | deferred to P8 work package: WP8-01 | the same, with "deferral authorization pending (OD-12)" |

## Owner decisions missing from the list

| # | Source | Item | Proposed entry |
|---|---|---|---|
| 1 | P5 verification-1 V-08, V-09; `62276557` | Proxy connection exclusive (no fall-through, no anonymous) and refusal of every `system:` identifier, already implemented on the P5 implementation branch | OD-55 is misstated ("hardened"). The owner decides whether either behaviour ships; until then neither is merged (finding 1) |
| 2 | P5 implementation log DR-05; P5 baseline N-38 | An operation declared `verb: none` (`validate`, health) writes no decision record | `access-control@v2`: state it (the log proposes a sentence) |
| 3 | P4 verification-2 section 1, decision (d); P4 implementation log O-6 | URL components that start with `-` and a non-numeric port are `cli.config-invalid-value` | Owner confirms; `inheritance@v2` or `security@v2` states it |
| 4 | P4 implementation log, "Readings added" | N-01 narrowed: `cli.upstream-not-fetched` only for entries the resolution asked for | Fold into OD-61 or a row of its own |
| 5 | P2 implementation log, "Contract defects and open readings for the owner" D-01 to D-05, D-07, D-08 | Two codes on an extra file (journey step); Document front-matter key naming an outside path gets no diagnostic; `get WorkItem -A` is `content-kinds.unknown-kind`, exit 2; `schema-version` omitted from the configuration report; category `validation` for `cli.root-normalized`; duplicate gate id scope per `from` state; `cursor-stale` when the generation and the access set change together | Each to the owner list (`ontology@v2`, `security@v2`, `cli@v2`, `content-kinds@v2`, `mcp-context-serving@v2`) or explicitly accepted |
| 6 | P3 implementation log, same section, D-05 to D-07 | `revision` in a blocked state with a readable working copy; `nextAction` agent proposals for 21 catalog codes; reason `profile` versus `pinned-profile` | Owner list (`mcp-context-serving@v2`); D-06 with OD-02 (texts no specification writes) |
| 7 | P7 verification-2 ("The owner accepted over-blocking"; F-06 "follows the owner decision"); P7 implementation log ("Owner decision on the tension recorded under WP7-02") | The records claim owner decisions for OD-47, OD-05, and OD-11; the plan amendments call them provisional defaults | Reconcile: cite the owner's decision and close the three, or correct the P7 records |
| 8 | P5 implementation log D5-04, D5-06 (and D5-02, D5-03 named only in summary) | `evidence.mode` not observable for `mcp serve`; only `ontology.relation-endpoint` at a pointer in acc/J7; the timing measurement raises the limits; N-16 against acc/J16 | Name each in OD-54 |
| 9 | P4 implementation log D-04, D-05, D-08, D-10 | Lock sources not constrained by the schema; direct entries under an outdated lock; entries below a missing entry count as absent; `inheritance.upstream-missing` as environment for a bad ref | Name each in OD-61 instead of "D-01 to D-11" |
| 10 | P6 note F-02, against the frozen worked example | Frozen sentence triggers never match | Specification-inconsistency row next to OD-59 |
| 11 | `docs/v1` PK-PROD-013; P6 note | processkit's own repositories governed with processkit | Tie it to OD-58: the row stays blocked until the owner decides |
| 12 | PK-COMPAT-002; A8-09 | Migration from `v1.0.0-alpha.5` | Owner decision before publication (finding 13) |
| 13 | M-01 to M-06 above | `sourceCommit` and the squash merge, load model, tested dependency versions, v0 support during the beta, whether a beta is published | Owner list |

## Decisions only the product owner can make before a beta can be published

1. Whether a beta is published at all and under which number (M-06),
   and whether it may go out with a stated partial platform matrix
   (A8-06, a recorded exception).
2. Signing: introduce the release workflow identity of `security@v1`,
   or change `security@v2`, or accept an unsigned beta as a recorded
   exception (A8-02, PK-SEC-010, PK-SEC-030).
3. OD-55 and finding 1: V-02 to V-04 corrected or accepted as
   residuals; V-08 and V-09 behaviour.
4. OD-19: ship with the known break for validating MCP clients, or
   `mcp-context-serving@v2` with a self-contained output schema
   (release journey 5).
5. Acceptance of the interim readings for the beta, collectively or
   one by one (OD-01 to OD-61 and the rows of the section above), and
   acceptance of the conformance matrix.
6. Performance: OD-56 and M-02 (load model). Accept the missed
   objectives for the beta, or change the specification.
7. Dependencies and platforms: OD-38 (extra `server`), OD-39 (Python
   3.12 restriction), OD-35 (Git floor), and M-03 (tested versions).
8. Migration statements: A8-09 and PK-COMPAT-002 (alpha.5), and
   OD-50 (v0 migration burdens).
9. Documentation: v0.x support during the beta (M-05), the
   documentation site (A8-14), and the gh-pages deployment.
10. Deferral authority: PK-OUT-005 (OD-12), the rows handed between
    phases (OD-51, OD-52), PK-SEC-010 and -030 and PK-PERF-001 to -004
    out of PK1-P8 (A8-02, A8-03), and the entries of
    `release-deferrals/v1.0.0-beta.1.md`.
11. PK1-P6 and dogfooding (OD-58, A8-11, PK-PROD-013), and the v0 and
    alpha remnants on `main` (A8-13).
12. The feature freeze, the squash merge of `feat/pk1-p8-beta` to
    `main`, the roadmap status changes, the approval of the release
    branch, the tag, the signatures, the publication, and the host
    phase (WP8-10).
