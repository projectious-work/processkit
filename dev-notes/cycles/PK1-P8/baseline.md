# PK1-P8 — baseline (complete beta conformance)

Cycle: roadmap phase PK1-P8, branch `feat/pk1-p8-beta` at `aea413e8`
(2026-11-12). Author: the plan author of this cycle; no product code
was written and nothing was re-verified. Sources: the cycle records of
PK1-P2 to PK1-P7, the nine frozen specifications, `docs/v1`, the company
standards in `.standards/`, and measurements in this development
container (section 4). Companion files:
[`conformance-matrix.md`](conformance-matrix.md), [`plan.md`](plan.md).

This record was written at `aea413e8`, before any PK1-P8 work. It was
refreshed on 2026-11-12 after verification round 1
(`verification-1.md`, findings V1-12 and V1-13): statements about the
state of the branch give the state now and, where it matters, the
state at the baseline. Sections 4.1 and 4.3 are measurements of the
baseline day and are left as they were.

Bottom line: "beta candidate ready" (section 3) is not reached.
Verification round 1 says so, and these things stand between this
branch and a beta candidate:

1. PK1-P5 is corrected, not independently re-verified. Both
   verification reports of PK1-P5 and every correction are on this
   branch since the entry gate E0 (`8f797c29`, `62276557`, `36b73c8b`,
   `e1129628`, `627c444f`, `7437460f` are ancestors). Each of the two
   rounds found a blocking defect; all findings were corrected; the
   corrections of round 2 were not verified again. A third round needs
   the owner's authorization (OD-76). At the baseline the state was:
   round 1 only, the report and one fix on other branches.
2. Findings of PK1-P8 verification round 1. With the implementation
   track, on its own branch: V1-01 (major, `fetch` writes through a
   swapped ancestor directory) and V1-06 to V1-09 (minor). Corrected on
   this branch and waiting for verification round 2: the conformance
   matrix (V1-B1), the guide and the release notes (V1-03, V1-04,
   V1-10, V1-11), the owner list and the records (V1-12, V1-13), and
   the dev note with the roadmap links (V1-05).
3. 100 owner decisions are pending (section 5), and ten ambiguities of
   section 6 are the owner's as well. Five of them gate any
   publication: a third verification round of PK1-P5 (OD-76), signing
   (A8-02), the output schema that validating MCP clients reject
   (OD-19, release journey 5), publishing with a partial platform
   matrix (OD-75, A8-06), and the load model of the performance
   objective (OD-71). At the baseline the list had 61 rows.
4. Host and owner work that the container cannot do (section 4.2).

Done in the container since the baseline: the release build, the
artifact runs on Linux arm64 for CPython 3.12 to 3.14, the performance
measurement, the hardening and follow-ups, the user documentation, the
draft release notes, and the host handover. The artifact runs must be
repeated on the final candidate (`artifact-verification.md`).

Measured for the owner (`performance.md`; the smoke run of section 4.1
is superseded): by the method of the specification, on the development
host and not on the reference host, the shared server answers 50
principals in a closed loop without think time with a cached p95 of
469 ms; the objective of PK-PERF-003 is 50 ms. With one call per
principal per second the cached p95 is 24 ms. The cause is one
interpreter on one CPU with about 8 ms per request, of which the
decision records are the largest part (OD-56, OD-71).

## 1. Frozen specification versions

All nine versions are frozen (#212, tags `spec/<slug>/v1`); each has a
`FREEZE.sha256`. PK1-P8 lists all nine in `roadmap.yaml`.

| Specification | Requirements |
|---|---|
| `ontology@v1` | 57 |
| `repository-storage@v1` | 38 |
| `content-kinds@v1` | 71 |
| `cli@v1` | 75 |
| `mcp-context-serving@v1` | 81 |
| `inheritance@v1` | 48 |
| `access-control@v1` | 45 |
| `security@v1` | 27 |
| `v0-migration@v1` | 32 |
| **Total** | **474** |

The count was extracted by script (a list item that starts with
`- **PK-<AREA>-<NNN>:**`, HTML comments removed first); every ID is
unique across the nine files. `docs/v1` adds 22 non-normative IDs that
this cycle also traces: PK-ARCH-001, -002, -010 to -015 (8), PK-TEST-001
to -008 (8), PK-REL-001 to -003 (3), and PK-PROD-002, -013, -024 (3,
added by plan-review finding 2). The matrix has 496 rows. At the
baseline it had 493; the numbers 493 in sections 2 and 3 below are
read as 496.

## 2. Scope of PK1-P8 against PK1-P9 and PK1-P10

| Phase | Roadmap outcome | In scope | Not in scope |
|---|---|---|---|
| PK1-P8 | Pass the contract, ontology, security, access-control, inheritance, platform, and documentation matrices and enter feature freeze | One accepted conformance matrix over all 493 rows; closing every row deferred to PK1-P8; the owned follow-ups; hardening inside the contract; documentation that describes observed behaviour; a release build for the v1 Python package; release notes for `1.0.0-beta.1`; a host handover for the platform rows | Release candidates, signing, tags, publication, merging to `main` |
| PK1-P9 | Prove every acceptance journey using exact candidate artifacts with no unexplained skips | — | The seven release journeys from candidate artifacts on every target; the measurement on the reference host; `release/v1.0.0-rc.N` |
| PK1-P10 | Publish the accepted stable commit and verify it independently | — | Tag, signatures, publication, post-publication verification, roadmap `released` |

PK1-P8 writes no feature. A behaviour change that an owner decision
asks for is a specification change (`<slug>@v2`) and follows the
small-change path or a full cycle; it is not PK1-P8 work (A8-08).

## 3. Definition of "beta possible"

Derived from `roadmap.yaml` (PK1-P8), the cycle standard §10, the
roadmap standard (`done`), the verification standard (release
preparation, candidate artifacts), the Git standard (prereleases use the
release flow), and `cli@v1` PK-CLI-016, -018, -046.

**Beta candidate ready (what this container can reach).** All of:

1. Every one of the 493 rows has one status and an evidence pointer, and
   no row is "partially satisfied" or silently open: each is satisfied,
   satisfied under a named interim reading that the owner has seen,
   deferred with an owner and a place, a recorded specification
   inconsistency with a proposed change, or not applicable.
2. The phases PK1-P1 to PK1-P7 are verified: no blocking or major
   finding is open, and every verification report is on the branch.
3. Unit and acceptance suites pass without unexplained skips, from the
   source tree and from the installed wheel, on CPython 3.12, 3.13, and
   3.14 on Linux arm64.
4. The release build runs from a clean tree and fails closed:
   `uv lock --check`, the dependency record, the stamped `sourceCommit`,
   wheel and source distribution with reviewed content, `SHA256SUMS`,
   and a software bill of materials, all unsigned.
5. PK-PERF-001 to -003 are measured with the method of
   `performance.method` on the development host and recorded.
6. README, the documentation, `CHANGELOG.md`, and
   `release-notes/v1.0.0-beta.1.md` describe observed behaviour; the
   notes carry `Tested platforms` with only the combinations that were
   run, `Breaking changes`, and the known limitations.
7. An independent verification of PK1-P8 accepts the matrix (cycle §8),
   and the dev note and roadmap evidence links exist.
8. The feature freeze is declared: from that commit on, `feat/` work for
   v1.0 needs an owner decision.
9. A host handover names every check the container could not run.

**Beta publishable (host and owner).** Additionally: the platform matrix
on x86_64 Linux and on x86_64 and arm64 macOS (PK-CLI-016, -018, -019,
-020, -045); the owner's decisions of section 5 or his explicit
acceptance of the interim readings for the beta; the squash merge to
`main`; `release/v1.0.0-beta.1` with its one release commit; the
annotated tag; signatures (PK-SEC-010, -030, after A8-02); publication;
and verification of what was published.

The roadmap item PK1-P8 can become `done` only after the merge to `main`
and after the platform matrix passes, because the item names the
platform matrix. So PK1-P8 has a container part and a host part.

## 4. What this container can prove, and what it cannot

### 4.1 Measured on 2026-11-12

| Capability | Result |
|---|---|
| Platform | Linux aarch64 (OrbStack kernel 7.2.12), Debian 13, glibc 2.41, 8 CPUs, 9 GiB RAM, overlay filesystem (case-sensitive). No x86_64, no macOS |
| Tools present | `uv` 0.7.22, Git 2.47.3, OpenSSL 3.5.7 (system), `sha256sum`, `gh` (not used), `cargo` |
| Tools absent | `ssh`, `sshd`, any web server, `hugo`, `docker`, `podman`, `syft`, `cosign`, `sigstore`, `gpg`, `gitleaks`, `osv-scanner`, `trivy` |
| CPython 3.12 | 3.12.11, managed by `uv`, present; its `ssl` module uses OpenSSL 3.0.16 |
| CPython 3.13 | 3.13.5, system; OpenSSL 3.5.7 |
| CPython 3.14 | `uv` 0.7.22 offers only 3.14.0b4 (a beta interpreter; installed and used below, OpenSSL 3.0.16). `uvx --from uv uv python list 3.14` (uv 0.13.7) offers 3.14.10 for download; not installed in this session (A8-04) |
| Network | Package index and advisory database reachable (`uv`, `uvx`, `pip-audit`) |
| `uv lock --check` | passes (39 packages) |
| `uv build --out-dir <scratch>` | passes in 7 s; wheel `processkit-1.0.0b1.dev0-py3-none-any.whl` (500 638 bytes, 399 entries); source distribution 13 745 865 bytes |
| Reproducible build | two builds of the same tree give byte-identical wheel and source distribution (SHA-256 `2c235e43…` and `2f9ed4ec…`) |
| Source distribution content | 9 257 entries, the whole repository: 6 633 under `archive/`, also `docs-site/`, `installer/`, `scripts/`, `dev-notes/`, `.claude/`. Defect for WP8-01 |
| Wheel metadata | long description is the current `README.md`, which describes the v0 line and `v1.0.0-alpha.5` |
| Install the wheel with `[server]` in a clean environment | passes on 3.12.11, 3.13.5, 3.14.0b4 |
| CLI from the installed wheel, outside the source tree | `processkit version -o json` passes on all three; `release` is `1.0.0-beta.1.dev.0`; `sourceCommit` is forty zeros |
| Runner environment without `processkit` | built from `uv export --no-emit-project --group dev --frozen`; `import processkit` fails there, as intended |
| Acceptance suite against the installed wheel (`PROCESSKIT_TEST_CMD`, 3.12) | 1827 passed, 0 skipped, 0 failed in 17 min 52 s; the runner had no `processkit`, so every test ran the installed program (A8-15) |
| Checksums | `sha256sum` writes and verifies `SHA256SUMS` |
| Bill of materials | no tool installed; `uvx --from cyclonedx-bom cyclonedx-py environment <python>` (8.0.1) writes CycloneDX 1.6 JSON with 13 components for the wheel with `[server]` |
| Advisory check | `uvx pip-audit` 2.10.1 on the exported runtime requirements with the extra: no known vulnerability |
| Performance tools | `tools/perf/mcp_smoke.py`, `server_smoke.py`, `corpus.py` exist; the corpus has no upstreams yet. Smoke runs on the source tree, CPython 3.12.11, no upstreams, not the method of the specification: stdio start-up p50 364 ms (objective under 2 s); cached `get_context` p95 5.8 ms (50 ms); uncached p95 9.3 ms (500 ms). Shared server, 50 principals, 60 requests each: 122 requests per second, no failure, `get_context` p50 392 ms and p95 480 ms, 384 decision records per request. The smoke does not separate cached from uncached calls; a p50 of 392 ms means the cached objective of 50 ms is missed under 50 principals on this host (PK-PERF-003, OD-56) |

Nothing was signed, published, tagged, or sent to release
infrastructure. The worktree stayed unchanged except for this directory
(`git status` checked after each step; builds and environments are
under the session scratch directory).

### 4.2 Who can prove what

| Evidence | Container | Human-controlled host | Owner |
|---|---|---|---|
| Suites from source and from the wheel, Linux arm64, CPython 3.12 to 3.14 | yes | — | — |
| Clean-tree build, stamp, checksums, bill of materials (unsigned), advisory and lock gates | yes | revalidates the handover | — |
| PK-PERF-001 to -003 on the development host | yes | — | — |
| PK-PERF-004 on the reference host (a GitHub-hosted x86_64 runner) | no | no (A8-03) | decides A8-03 |
| x86_64 Linux | no | yes | — |
| macOS x86_64 and arm64, case-insensitive filesystem, signals, terminal (PK-CLI-019, -020) | no | yes | — |
| Upstream sources over `ssh` and an authenticated source | no (`ssh` absent) | yes | — |
| Upstream source over `https` | perhaps, with a test server (WP8-05) | yes | — |
| Documentation site build | not measured (`hugo` absent; the setup script downloads it) | yes | — |
| Signing (Sigstore bundles), PK-SEC-010, -030 | no, and forbidden here | only after A8-02 | decides A8-02 |
| Tag, publication, post-publication verification | no | yes | authorizes |
| Squash merge to `main`, roadmap `done` | no | — | approves |
| Owner decisions of section 5 | no | — | yes |

The host work follows the human-controlled host-phase execution
standard: the container prepares an immutable, version-bound handover
with the built artifacts, checksums, and provenance; the host validates
without credentials and never compiles. processkit has no such handover
tooling for the v1 Python package (section 4.3).

### 4.3 Existing release tooling

All of it belongs to the v0 line or to the abandoned v1 alpha (a Rust
installer, an Ed25519 signed envelope, a tarball of `src/context`). None
of it builds, checks, or verifies the v1 Python package.

| Path | What it is | Usable for v1 |
|---|---|---|
| `scripts/maintain.sh`, `release-local.sh`, `finalize-release-local.sh`, `check-release-version-local.sh` | release driver of the alpha line | no |
| `scripts/build-release-tarball.sh`, `stamp-provenance.sh`, `build-installer-local.sh`, `build-host-artifact.sh`, `zig-cc-local.sh` | tarball of `src/context`, `src/PROVENANCE.toml`, Rust installer | no |
| `scripts/sign-release-local.sh`, `verify-release-local.sh`, `write-release-envelope-local.sh`, `test-release-trust-local.sh`, `processkit-keygen-local.sh`, `release/processkit-v1-signing-public.pem` | Ed25519 envelope signing; contradicts `security@v1` `release_signing` (Sigstore) | no |
| `release/v1-release-facts.json`, `release-notes/v1.0.0-alpha.5.md` | facts and notes of alpha.5 | no; the directory convention `release-notes/vX.Y.Z.md` is kept |
| `release-deferrals/README.md` | convention for tracked deferrals | yes, as a convention |
| `scripts/smoke-test-package.py`, `smoke-test-servers.py`, `validate-release-mcp-preauth.py`, `generate-*` | v0 MCP servers and manifests | no |
| `scripts/generate-v1-docs.py`, `generate-v1-schemas.py` | alpha generators; the name is misleading | no (`tools/generate.py` is the v1 generator) |
| `scripts/validate-v1-spec.py`, `.standards/standards.py check-specs` | specification checks | yes |
| `scripts/*docs*`, `docs-site/` | Hugo site of the alpha line, published under `/v1.x/` | the shell yes; the content no (A8-14) |
| `MAINTENANCE.md`, `CONTRIBUTING.md` "Releasing", `SECURITY.md` "Supported versions", `README.md` | describe v0 and alpha.5 ("Python 3.10+", "Linux ARM64 GNU only", "GitHub Actions are not used") | must be rewritten (WP8-07) |
| `tools/generate.py`, `tools/perf/*` | v1 generator and measurement tools | yes |
| `tests/acceptance/conftest.py` `PROCESSKIT_TEST_CMD` | runs the suite against an installed program | yes |
| `.github/workflows/` | does not exist | — (A8-02) |

## 5. Owner decisions pending across all cycles

### Summary for the owner

102 rows, OD-01 to OD-102, and ten ambiguities of section 6 that the
owner decides (A8-02, -03, -05, -06, -08, -09, -11, -12, -13, -14):
112 items. **The owner decided 13 of them on 2026-11-14 and
2026-11-15** (table below): the rows OD-19, OD-71, OD-75, OD-76, OD-95,
OD-99, OD-100, OD-101, and OD-102, and the ambiguities A8-02, A8-03,
A8-06, and A8-08. OD-95 and OD-100 count as decided because the owner
answered their question (accept the unverified correction, or have a
verification check it): round 3 verified both. **99 items are open**:
93 rows and six ambiguities (A8-05, -09, -11, -12, -13, -14). Every
"state in force" of an open item is behaviour as built, an interim
reading, or a provisional default of the integration owner. Each row
of a decided item is marked "Decided" with its date in its last
column. Independent of all decisions, the beta is held until
standards delivery (#220) is implemented (`../PK1-P11/`).

**Decisions of the product owner, 2026-11-14.** Given in the session
after the candidate `75e761a1`; the owner's words are quoted.

| Item | Owner's words | Decision as recorded |
|---|---|---|
| OD-76 | "run a third verification round" | A third independent verification round of PK1-P5 is authorized. It is PK1-P8 verification round 3 (PK1-P5 part: `../PK1-P5/verification-3.md`; PK1-P8 part: `verification-3.md`) |
| V2-01, V2-02, V2-03, OD-100, V2-04 records | "put them in 3rd verification round" | The corrections made after PK1-P8 verification round 2 are verified in the same round 3, not accepted without verification |
| A8-08 | "Feature freeze (A8-08): ok" | The feature freeze is declared. A decision that changes behaviour from now on needs a `@v2` specification |
| A8-02 | "approved release signing" | Releases are signed as `security@v1` requires (Sigstore keyless, release workflow identity). No exception for an unsigned beta. Signing itself is PK1-P10 work on the host |
| OD-19 | "OD-19: fix it in a v2 spec" | `mcp-context-serving@v2` gives tools a self-contained output schema. Release journey 5 waits for that version to be frozen and implemented |
| OD-75, A8-06 | "OD-75/A8-06: yes as proposed" | A beta is published, as `v1.0.0-beta.1`, with a stated partial platform matrix: Linux arm64 as tested, the missing platforms named as a recorded exception in the release notes and the release record. Signatures are not excepted (A8-02) |
| OD-71, A8-03 | "OD-71: request rate" | The concurrency objective uses a request-rate load model: each of the 50 principals sends one request per second. `mcp-context-serving@v2` states it. The reference host stays the one in `performance.method`; its measurement is PK1-P9 work |
| #220 sequencing, A8-08 | "hold the beta, write all new specs needed, add roadmap items, implement all. Each contract version shall be self sufficient, hence do not do amendments, but write new contract versions." | No beta before #220 (standards delivery by pull request) is implemented. Every contract change is a new, self-sufficient specification version (`v<N+1>` as a full copy, or a new slug at `v1`), never an amendment. The feature freeze of A8-08 admits #220 and OD-19; it holds against anything else. New roadmap items carry the work |
| OD-101, OD-102 | "OD-101 and OD-102: accepted the behaviour changes" (2026-11-15) | The group bound of 1024 with the logged cause `too-many-groups`, and the start-up refusal of a CA bundle without a self-signed certificate, are accepted as the behaviour of the beta |
| OD-99 | "OD-99: ok" | The remaining window of repository reads, as stated in the OD-99 row, is accepted for the beta. The correction itself is still verified in round 3 |

All six items of "Decide first" are answered.
The rows below keep their wording as of `75e761a1`, except that the
row of each decided item starts its last column with "Decided" and the
date; this table governs where they differ.

**Decide first: the publication gates and OD-99.** Without an answer
to each of these six, no beta can be published, whatever else is
decided. OD-99 was added after PK1-P8 verification round 2 (finding
V2-04), because it has security weight. All six were decided on
2026-11-14 (column "Decided").

| # | Item | Question for the owner | What it gates | Decided |
|---|---|---|---|---|
| 1 | OD-76 | **Third independent verification round of PK1-P5 (the shared server).** Authorize it (the execution budget allows two rounds, both are used), or accept in writing the state "corrected, not independently re-verified" for a beta | Condition 2 of section 3; 94 matrix rows carry the qualifier "closure not independently verified"; four rows have no other status | 2026-11-14: third round run; the qualifier is removed from the matrix |
| 2 | A8-02 | **Signing.** Introduce the release workflow identity that `security@v1` requires, change the identity in `security@v2`, or record an exception for an unsigned beta | PK-SEC-010, PK-SEC-030; PK-REL-001 | 2026-11-14: signed as `security@v1` requires, in PK1-P10 |
| 3 | OD-19 | **The output schema that validating MCP clients reject.** Ship with the known break, or `mcp-context-serving@v2` with a self-contained output schema | Release journey 5; PK-PROD-004 | 2026-11-14: `mcp-context-serving@v2` |
| 4 | OD-75, A8-06 | **Publishing with a partial platform matrix.** Whether a beta is published at all, under which number, and whether with Linux arm64 only as a stated exception | PK-CLI-016, -018, -045; the host phase (WP8-10) | 2026-11-14: `v1.0.0-beta.1` with a recorded exception |
| 5 | OD-71 (with A8-03) | **The load model of the concurrency objective**, closed loop or request rate, and the reference host | PK-PERF-001 to PK-PERF-004 | 2026-11-14: request rate; reference host as in `performance.method`, PK1-P9 |
| 6 | OD-99 | **The remaining window of repository reads.** Content reads now walk from the root by descriptor (correction of V2-01, not independently verified). Accept the remaining window in writing, or require more: descriptor-based metadata checks and serving stamps | PK-STORE-013; condition 2 of section 3 | 2026-11-14: window accepted; V2-01 closed in round 3 |

**Decide next: decisions that block a single matrix row.**

| Item | Question | Row |
|---|---|---|
| OD-58 (with OD-68, A8-11) | Dogfooding: go-ahead, or split it out of PK1-P6 | PK-PROD-013 |
| OD-60 | How `apply -f` binds a source outside the repository | PK-CLI-012 |
| OD-69 (A8-09) | Migration statement for the step from the v1 alpha line | PK-COMPAT-002 |
| OD-55 | Proxy fall-through (V-08) and unreserved `system:` names (V-09): ship as documented residuals, or change in `access-control@v2` | PK-ACC-039; the shared-server limitations |
| OD-40, OD-78, OD-90 | Residual disclosure (N-17, N-34), access depending on unreadable items, endpoints judged by the caller's kind table: accept as residuals, or `access-control@v2`. Added after round 3, which classifies the rows blocked by these decisions | PK-PROD-011, PK-ACC-023 |
| OD-93 | The two-second window after a change of the working copy. Added after the decision on A8-03, which leaves this the only open decision of the row | PK-PERF-002 |

**Counts per specification.** A row that names several specifications
counts under each of them (15 rows do), so the column adds up to 122.

| Specification | Rows |
|---|---|
| `ontology@v1` | 6 |
| `repository-storage@v1` | 7 |
| `content-kinds@v1` | 5 |
| `cli@v1` | 14 |
| `mcp-context-serving@v1` | 16 |
| `inheritance@v1` | 20 |
| `access-control@v1` | 19 |
| `security@v1` | 10 |
| `v0-migration@v1` | 11 |
| `docs/v1` (PK-PROD, PK-REL) | 6 |
| No specification: roadmap, process, support policy, security standard | 8 |
| **Rows** | **102** |

The remaining rows ask the owner to accept an interim reading or to
schedule the proposed `@v2` change; they can be answered collectively
or one by one. The subsections below hold every row.

### How to read the list

This is the single list. Each row has the reading that is implemented
now and the change the cycle proposes. "Source" names the
`plan-amendments.md` (PA) of the phase unless stated. Rows OD-54 to
OD-61 were found outside the plan amendments; that is an evidence gap
(section 7) and they are listed so that nothing is decided twice or
lost.

Revision after the plan review (`plan-review.md`, finding 6 and section
"Owner decisions missing from the list"; `plan-amendments.md`,
"Owner-decision list"): the rows OD-54, OD-55, and OD-61 are corrected
in place, and the rows OD-62 to OD-88 are added in two subsections.
Revision after verification round 1 (`verification-1.md`, V1-04 and
V1-12): the rows OD-12, OD-32, OD-54, OD-61, OD-62, OD-71, OD-79, and
OD-87 are corrected in place, and the rows OD-89 to OD-94 are added in
their own subsection. Revision after the corrections for that round
(`implementation-log.md` sections 9 and 10): the rows OD-95 to OD-100
are added in the last subsection. Until 2026-11-14 no row of this
section was decided; the rows decided since are marked in place.
Where an earlier record says "owner decision" for a choice of the
integration owner, read it as an interim reading or a provisional
default until the product owner answers.

### `ontology@v1` (2)

| ID | Source | Subject | Interim reading in force | Proposed change |
|---|---|---|---|---|
| OD-01 | P2 PA, N-03 (F-03) | One file per name, or namespaces as subdirectories | Locations are flat. The same kind and name in any namespace is `ontology.duplicate-name`; `create` and `apply` fail rather than replace an item of another namespace | `ontology@v2`: correct journey 3 steps 2 (second half) and 3 |
| OD-02 | P2 verification closure | Texts no specification writes: 90 concept descriptions, concept schemas, the kind-to-concept mapping | The agent proposals ship as release data | Owner accepts or edits the texts; no specification change |

### `repository-storage@v1` (3)

| ID | Source | Subject | Interim reading in force | Proposed change |
|---|---|---|---|---|
| OD-03 | P2 PA, PK-STORE-062 | Scope of `revision.uncommitted` | Covers the whole item set, because one revision object feeds the generation identifier; per-item truth is `status.uncommitted` | `repository-storage@v2`: align `revision.schema.json` ("served item") |
| OD-04 | P2 PA, R-04 | Write target inside a nested repository | Refused with `storage.undeclared-path` (category `usage`) | `repository-storage@v2`: name the code and category |
| OD-05 | P7 PA | Unmerged index entry | Reported as `storage.target-not-committed`; the catalog has no code for a merge conflict | `repository-storage@v2`: a code |

### `content-kinds@v1` (2)

| ID | Source | Subject | Interim reading in force | Proposed change |
|---|---|---|---|---|
| OD-06 | P2 PA, IL1-04 (PK-PROC-012) | Which artifacts Gate evidence may name | Any artifact that any state of the process declares; the numbered requirement governs over the "from state" wording | `content-kinds@v2`: align `interfaces.yaml` and the schema description |
| OD-07 | P2 PA, D-06 (PK-CONT-021, PK-STD-006) | Applicability of an amending Standard | An amending Standard need not declare applicability | `content-kinds@v2`: state the exception |

### `cli@v1` (6)

| ID | Source | Subject | Interim reading in force | Proposed change |
|---|---|---|---|---|
| OD-08 | P2 PA, E-01 | `create container NAME` | Fails with `content-kinds.no-template` (PK-CONT-020); Containers, Roles, and Bindings are written by hand | `cli@v2`: journey 13 arranges the Container with a file write (or `content-kinds@v2` adds templates, see OD-59) |
| OD-09 | P2 PA, E-02 | `data` of `validate` and of writing commands | `validate`: `{"outcome", "items": [{"ref", "status"}]}` ordered by kind, namespace, name; `validate -f -` keeps `validate-result.schema.json`; writing commands return `data: null` | `cli@v2`: add the schema |
| OD-10 | P3 PA | Instance concept as TYPE | `validate WorkItem -f -` gives `ontology.instance-kind`; concept names match exactly, kinds case-insensitively (PK-CLI-049) | `cli@v2`: state the case rule for concepts |
| OD-11 | P7 PA | Source changed during a `migrate` run | The run stops with `cli.plan-stale` or `storage.target-not-committed`, outcome `refused`, and reports the files already changed | `cli@v2`: `refused` with non-empty `changes` |
| OD-12 | P2 PA, PK-OUT-005; PK1-P8 verification round 1 (release build) | `sourceCommit` | An unstamped source tree reports forty zeros. The release build of PK1-P8 stamps the commit: `version -o json` of the installed wheel reports it (PK-OUT-005 is satisfied in the matrix). The move of the row from PK1-P2 to PK1-P8 was made without an authorization; the owner's authorization of that deferral is still pending | The owner authorizes the deferral after the fact, or records that none is needed now that the row is closed. No specification change. What the stamp means after a squash merge is OD-70 |
| OD-13 | P4 PA, O-1 | `core.fsmonitor` of the serving repository | It runs through the working-copy `git status` of every command | Owner decides whether processkit disables it for its Git calls |

### `security@v1` (2)

| ID | Source | Subject | Interim reading in force | Proposed change |
|---|---|---|---|---|
| OD-14 | P2 PA | Hostile values | Numbers outside the representable range, `NaN`, `Infinity`, and unpaired surrogates are `security.malformed-input` | `security@v2`: list them |
| OD-15 | P3 PA, E-04 (F-01) | Size of a draft over MCP | The JSON-RPC message is bounded by `mcp.max-request-bytes` (-32600 `mcp-context-serving.request-too-large`); the draft then goes to the bounded draft reader. At default limits the 2 MiB and 100 MiB drafts of journey 3 step 2 give `request-too-large` | `security@v2`: journey 3 uses a draft between the two limits |

### `mcp-context-serving@v1` (9)

| ID | Source | Subject | Interim reading in force | Proposed change |
|---|---|---|---|---|
| OD-16 | P3 PA, E-01, IL3-04 | Code per invalid argument | One argument check for CLI and MCP; specific codes win over `invalid-argument` (`item-not-found`, `content-kinds.unknown-kind`, `cursor-invalid`, `unknown-profile`); `list` with a `namespace` that fails the name pattern is a successful empty list | `mcp-context-serving@v2`: state the code per argument |
| OD-17 | P3 PA, E-02 | Failures outside a tool call | rpc-error shape always; -32601 unknown method, -32603 defect outside a tool call; a missing resource or prompt is -32602 `item-not-found` | `mcp-context-serving@v2`: extend the code enum |
| OD-18 | P3 PA, N-01; P5 PA, E-01 | Limit key in `processkit.toml` | `cli.config-forbidden-key` (PK-SEC-019 outranks the `limits` prose and journey 11 step 3) | `mcp-context-serving@v2` and `access-control@v2`: correct journey 11 and `reused_codes` |
| OD-19 | P3 PA, V-03 (PK-PROD-004) | Tool `outputSchema` | The frozen schema is published unchanged. A client that validates results offline (the `mcp` SDK client) rejects every tool result, because the absolute `$ref`s cannot be resolved. Release journey 5 cannot pass with such a client | **Decided 2026-11-14** (table "Decisions of the product owner", section 5): `mcp-context-serving@v2` gives tools a self-contained output schema; release journey 5 waits for that version (roadmap proposal PK1-P13). Before: `mcp-context-serving@v2`: a self-contained output schema; or an authorized deferral that names the release gate. **Blocks release journey 5** |
| OD-20 | P3 PA, V-05 (PK-MCP-011) | Fallback briefing | The mandated fallback form can exceed the budget when the pinned-profiles line is long | `mcp-context-serving@v2`: exempt the fallback form or define how the line is shortened |
| OD-21 | P3 PA, IL3-06 | `processkit:health` in `resources/list` | Listed and counted; a page holds at most the page size. The PK1-P5 acceptance tests were corrected to this reading (IL5-01) | `mcp-context-serving@v2`: state whether and how health is listed |
| OD-22 | P3 PA, PK-MCP-042 | Working copy changes during every load attempt | Blocked result with the interim code `mcp-context-serving.working-copy-changing` (`nextAction` `rerun`) | `mcp-context-serving@v2`: add the code |
| OD-23 | P4 PA, O-4 | Health under an outdated lock | Health is `blocked` while the tools keep serving | `mcp-context-serving@v2`: align health with PK-INH-045 |
| OD-24 | P5 PA, E-02 | How a journey makes a request slow | No test hook in the product; a request is in progress from the end of its head until its response, so a slow body holds a slot and reaches -32001 | `mcp-context-serving@v2` and `access-control@v2`: define it |

### `inheritance@v1` (11)

| ID | Source | Subject | Interim reading in force | Proposed change |
|---|---|---|---|---|
| OD-25 | P4 PA, E-01 | Added item that conflicts | PK-INH-057 governs: an item may be in `added` and in `newlyConflicting` | `inheritance@v2`: correct journey 5 step 3 |
| OD-26 | P4 PA, E-02 | `lock` on an uncommitted lock | PK-STORE-056 holds; fixtures commit the lock before a later `lock` run | `inheritance@v2`: correct the preconditions of journeys 3, 4, 11 and of `cli` journey 4 |
| OD-27 | P4 PA, E-03 | Identical candidates, origin of a merged item | Compared in the providing upstream's own frame, before re-framing; the merged item reports the first declared upstream in code-point order, or the winner | `inheritance@v2`: state the comparison |
| OD-28 | P4 PA, IL4-06, O-3 | Item-scoped upstream findings | An error in `validate` and for the item concerned, a warning on multi-item results, never a failure of a single-item read of another item | `inheritance@v2`: `reported_by` for these codes |
| OD-29 | P4 PA, F-02 | Store versus follow | `fetch` stores every commit the serving lock names. A source that appears only in an upstream's own lock without a declaration on its path is never contacted, resolved, copied, or served; such an upstream is `inheritance.upstream-lock-invalid` | `inheritance@v2`: state both rules |
| OD-30 | P4 PA, O-2 | Query and fragment of a source URL | Shown as `[REDACTED]` everywhere except in `processkit.lock`, which keeps the source as declared. A token in a query is committed with the lock | `inheritance@v2`: forbid a query in sources, or store a redacted form |
| OD-31 | P4 PA, N-09 and the follow-up closure | `lock` after a reported digest mismatch | After a `fetch` that reported a mismatch, `lock` exits 0 with an empty plan. With a transitive digest tampered in the serving lock, plain `lock` fails with `cli.upstream-not-fetched`. Both keep the lock unchanged | `inheritance@v2`: clarify |
| OD-32 | P4 PA, D-06; P4 implementation log, D-06 | Stale override of an upstream | The two records disagree: the plan amendments say PK-INH-053 ("still applies") governs, the implementation log says "literal reading of PK-INH-048". Observed on 2026-11-12 (source tree of this branch, three local repositories): in the repository that holds the stale override, `validate` reports `inheritance.override-stale` and the item is still served with the override applied (PK-INH-053). In a repository below it, the item is not served: `inheritance.upstream-invalid` ("The upstream team is not valid: inheritance.override-stale") and `mcp-context-serving.item-not-found` (the literal PK-INH-048). Both readings are therefore in force, each at one level | `inheritance@v2`: align PK-INH-048 and PK-INH-053 and state what a downstream repository serves. Same subject as D-06 in OD-61 |
| OD-33 | P4 PA, D-09 | `lock` without declarations | Creates `{"upstreams": []}` | `inheritance@v2`: state it |
| OD-34 | P4 PA, O-5, O-7 | Invalid upstream configuration; `fetch --dry-run=server` | Invalid upstream `processkit.toml` values are ignored downstream; the server dry run does not list the commits a real run would fetch | `inheritance@v2` |
| OD-35 | P4 PA | Git floor | Git 2.47.0, tested with 2.47.3 only | Owner confirms the floor; FU-06 adds evidence |

### `access-control@v1` (5)

| ID | Source | Subject | Interim reading in force | Proposed change |
|---|---|---|---|---|
| OD-36 | P3 PA, PK-ACC-046 (N-21) | Access set of the `local` principal | Covers every item, valid or not; the numbered requirement governs over "every valid item" | `access-control@v2`: align the wording |
| OD-37 | P5 PA, E-03 | Trust for the issuer's HTTPS | The platform trust store, honouring `SSL_CERT_FILE` and `SSL_CERT_DIR` | `access-control@v2`: operator key `auth.oidc.ca-bundle` |
| OD-38 | P5 PA, decision 1 | Runtime dependencies `h11`, `pyjwt`, `cryptography` | Provisional default: the optional extra `processkit[server]`; without it `mcp serve --http` fails at start and names the extra | Owner confirms the extra or makes them plain dependencies |
| OD-39 | P5 PA, R-03 | Python 3.12 and client certificates | No private `ssl` call. On 3.12 a configuration that lists `x509` and `trusted-proxy` with different bundles is refused at start; on 3.13 or later it works | Owner confirms, requires 3.13 for that case in the documentation, or chooses the `cryptography` verifier |
| OD-40 | P5 PA, decision 5 (N-17, N-34) | Residual disclosure | The reference text of a readable item names a forbidden target (N-17); the generation, cursor staleness, and health reveal that something changed (N-34). Recorded in the threat model page | Owner accepts the residuals, or `access-control@v2` masks references and changes the generation formula |

### `v0-migration@v1` (10)

| ID | Source | Subject | Interim reading in force | Proposed change |
|---|---|---|---|---|
| OD-41 | P7 PA, E-01 | `SKILL.md` beside a `skill.json` | It is a v1 Skill, not a v0 source | `v0-migration@v2` states it |
| OD-42 | P7 PA, E-02 | Which files are examined | `v0_directory` is part of the match; files inside a skill directory are never parsed; other candidates follow PK-MIG-011 | `v0-migration@v2` |
| OD-43 | P7 PA, E-03 | Who writes the golden corpora | The implementation track wrote them; an agent outside it re-derived every expected tree from the specification and the inputs with zero differences; `GOLDEN.sha256` freezes 131 files | Owner accepts, or names another author |
| OD-44 | P7 PA, E-04 | Entries of `fields` | As completed by plan review finding 9 | `v0-migration@v2` |
| OD-45 | P7 PA, E-05 | Front matter with YAML anchors | Literal PK-MIG-011: `migration.unreadable-source`. On the retired v0.28.4 install 64 of 103 files in `context/artifacts/` block the migration | `v0-migration@v2`: bounded alias expansion, or a warning outside process definitions |
| OD-46 | P7 PA, E-06 | Target that collides with a deleted source by case or normalization | `migration.target-conflict` on every platform | `v0-migration@v2` states it |
| OD-47 | P7 PA, PK-MIG-016 | Numbers that RFC 8785 cannot hold | The item is blocked with `migration.field-not-preservable`; an integer beyond ±2^53 is kept only when its canonical text reads back as the same integer | `v0-migration@v2`: define number preservation (add the reason, or prescribe a string form) |
| OD-48 | P7 PA | One dry run | Lists what validation lists; rules that need a well-formed item appear after the shape errors are fixed (PK-MIG-018) | `v0-migration@v2`: state it, or require all |
| OD-49 | P7 PA | Eleven derivation choices of the corpora | Body layout, annotation of `null` and `[]`, framing, five diagnostic pointers, as in the corpus READMEs; both derivations agreed | `v0-migration@v2`: state them |
| OD-50 | P7 PA | Migration burdens | All or nothing; every real v0 item needs a supplement (about 150 on the retired install); anchors block; moved skill scripts lose the executable bit | Owner decides whether `v0-migration@v2` relaxes any of them |

### Roadmap and process (3)

| ID | Source | Subject | State in force | Proposed change |
|---|---|---|---|---|
| OD-51 | P2 PA (F-04), P3 PA, P4 PA, P5 PA (decision 4) | Rows handed to a phase whose roadmap entry does not list the owning specification (7 requirements and 36 remainders from P2; P3 rows to P4 and P5; `inheritance@v1` rows to P5; `cli@v1` rows to P7) | Implemented as the traceability matrices list them | Owner confirms, or extends the `specs` of PK1-P3 to PK1-P7 in `roadmap.yaml` |
| OD-52 | P7 PA | Deferral of PK-COMPAT-002, -005 and the release-notes half of -004 to PK1-P8; PK1-P7 started from the PK1-P4 code although the roadmap names PK1-P6 | As stated | Owner confirms; WP8-04 closes the three rows |
| OD-53 | P5 PA, P7 PA | Provisional defaults of the integration owner | Work continued on a local, unpushed branch without the owner's answers. "None of this is an owner approval" | Owner approves or changes each default (OD-18, OD-24, OD-37 to OD-50) |

### Recorded outside the plan amendments (8)

| ID | Specification | Source | Subject | State in force | Proposed change |
|---|---|---|---|---|---|
| OD-54 | `access-control@v1`, `security@v1` | P5 dev note "Deviations", implementation log D5-01 to D5-09 (each named here after plan review item 8) | Deviations of the shared server | D5-01: TLS 1.3 only (resumption cannot be switched off for 1.2). D5-02: the timing measurement of `filtering.timing.measurement` raises the limits, because 2100 requests of one principal exceed the default of 600 per minute. D5-03: decision records per N-16, against "one record for the first call" of acc/J16. D5-04: `evidence.mode` of `credential_files.on_refusal` is not observable for `mcp serve` (no `-o json`); the message names the mode. D5-05: idle timeout until the first byte, header timeout from it (PK-SEC-025 is satisfied under this reading). D5-06: only `ontology.relation-endpoint` at the pointer of acc/J7. D5-07: see OD-57. D5-08: the readings E-01 to E-03, N-17, N-34 (OD-18, OD-24, OD-37, OD-40). D5-09: stricter `auth.oidc.audience` check (user information, query, and fragment refused). Also deviation 2 of the dev note: raised lower bounds of two dependencies. Deviation 3 is OD-39. Deviations 4 and 5 of the dev note are not among D5-01 to D5-09; they are the rows OD-91 and OD-92 | Owner accepts each; `access-control@v2` and `security@v2` state the protocol version, the timeouts, the measurement limits, and the observable form of `evidence.mode` |
| OD-55 | `access-control@v1` | P5 verification round 1 (`feat/pk1-p5-access`, `8f797c29`) | V-02, V-03 (blocking), V-04: the validation outcome, the kinds, and `revision.uncommitted` of a readable item depend on unreadable items. V-08: a trusted-proxy rejection falls through to `x509`. V-09: a remote principal can assert `system:anonymous` | Corrected after plan review item 1; the earlier text ("V-08 and V-09 hardened") was a misstatement. V-02 to V-04: corrected on the merged branch (a remote principal is served from a view of the items it may read); the corrections of verification round 2 are not independently verified again (OD-76). V-08 and V-09: **not hardened**. The restrictive changes of `62276557` contradicted PK-ACC-012, -035, -037, -039 and were withdrawn (`36b73c8b`); the contract behaviour ships: a proxy rejection falls through to the next authenticator, and a remote credential may assert `system:anonymous` or `system:unauthenticated` | The owner decides whether the fall-through and the unreserved prefix ship in a beta as documented residuals with operator mitigations (separate CAs; no Bindings to `system:` names), or whether `access-control@v2` changes them first: reject or refuse a shared CA; reserve `system:*` |
| OD-56 | `access-control@v1` | P5 dev note "Open for the owner" | Cost of decision records | One record per item and verb (384 records per request on the corpus) dominates; about 110 requests per second with 50 principals | A reduction needs `access-control@v2` |
| OD-57 | `inheritance@v1` | P5 dev note; implementation log D5-07 | Direct lock entry that the served repository does not declare | Still served under `inheritance.lock-outdated`; never a rule source | `inheritance@v2`: state whether it is served |
| OD-58 | — (roadmap PK1-P6) | P6 dev note "Dogfooding: not done" | Converting this repository and the standards repository | Not done; four open questions (unreleased build as governance server; F-01 and F-02; order of the two conversions; OD-19) | Owner gives the go-ahead, or splits the dogfooding part out of PK1-P6 (A8-11) |
| OD-59 | `mcp-context-serving@v1`, `content-kinds@v1`, `ontology@v1`, `repository-storage@v1` | P6 dev note, findings F-01, F-02, F-04 to F-07 | Product behaviour the proof questions | As implemented (plan section 5 separates what WP8-06 improves inside the contract) | F-01: report an invalid item to a session (readings N-09 and N-24 of P3). F-02: a warning for triggers that cannot match, new template text, or stemming. F-04: a command that prints a schema or template. F-05: templates for Role, Container, Binding. F-06: `status.references` per level. F-07: a warning for files outside declared locations |
| OD-60 | `cli@v1` | P2 verification round 2, R-03 | `plan.inputs[].path` of an `apply -f` source outside the repository | An absolute path, against "Repository-relative path" of the plan schema | Correction (FU-02), or `cli@v2` states how outside sources are bound |
| OD-61 | `inheritance@v1` | P4 dev note "What remains"; P4 implementation log "Contract defects and open readings for the owner" (named here after plan review item 9) | ADR 0003 (the upstream cache stores exported trees) and the contract defects D-01 to D-11 | As implemented. Already rows: D-01 (OD-25), D-02 (OD-26), D-03 (OD-27), D-06 (OD-32, which states the reading observed at each level, because this log and the plan amendments disagree), D-07 (OD-23), D-09 (OD-33). Not yet rows: D-04, `lock.schema.json` does not constrain `entry.source`; the declaration rules apply and a rejected source makes the lock invalid. D-05, under an outdated lock the direct entries of the lock are resolved (see OD-57). D-08, items of entries below a missing entry count as absent (PK-INH-058). D-10, a ref that is no valid reference name is `inheritance.upstream-missing` with category `environment`, although it is a configuration mistake. D-11 is a defect of the PK1-P3 code, not a contract question: `mcp serve --stdio` sometimes ended with SIGABRT at interpreter shutdown under load | Owner accepts the ADR; `inheritance@v2` states D-04, D-05, D-08, and D-10 |

### Missing from the list, found by the plan review (14)

The plan review lists thirteen items. Three correct existing rows
(items 1, 8, 9), one is a rewording of earlier records (item 7), and
the other nine become the fourteen rows OD-62 to OD-75. Every "state in
force" is behaviour as built or a provisional default of the
integration owner.

| Review item | Where it is now |
|---|---|
| 1, V-08 and V-09 misstated | OD-55, corrected in place |
| 2, N-38 (DR-05) | OD-62 |
| 3, P4 decision (d), O-6 | OD-63 |
| 4, N-01 narrowed | OD-64 |
| 5, P2 implementation log D-01 to D-05, D-07, D-08 | OD-65 |
| 6, P3 implementation log D-05 to D-07 | OD-66 |
| 7, PK1-P7 records that claim owner decisions | Records reworded (`90440b34`; implementation log section 6). OD-05, OD-11, and OD-47 stay pending; none was decided by the owner |
| 8, D5-01 to D5-09 unnamed | OD-54, each named in place |
| 9, P4 defects unnamed | OD-61, each named in place |
| 10, F-02 against the frozen worked example | OD-67 |
| 11, PK-PROD-013 | OD-68 |
| 12, PK-COMPAT-002 and the alpha line | OD-69 |
| 13, M-01 to M-06 | OD-70 to OD-75 |

| ID | Specification | Source | Subject | State in force | Proposed change |
|---|---|---|---|---|---|
| OD-62 | `access-control@v1` | P5 implementation log DR-05; P5 baseline N-38; P5 PA "Open for the owner" | An operation declared `verb: none` (`validate`, health) | Its filter writes no decision record. PK-ACC-026 and PK-ACC-053 are satisfied only under this interim reading (N-38) | `access-control@v2`: state it (the P5 log proposes a sentence) |
| OD-63 | `inheritance@v1`, `security@v1` | P4 verification-2 section 1, decision (d); P4 implementation log O-6 | URL components of a source that start with `-`; a port that is no number | Refused with `cli.config-invalid-value`; user, host, port, and the first path segment are checked | Owner confirms; `inheritance@v2` or `security@v2` states it |
| OD-64 | `inheritance@v1` | P4 implementation log, "Readings added" | Reading N-01 narrowed | `cli.upstream-not-fetched` is reported only for entries that the resolution asked for | `inheritance@v2`: state it, or fold it into OD-61 |
| OD-65 | `ontology@v1`, `security@v1`, `cli@v1`, `content-kinds@v1`, `mcp-context-serving@v1` | P2 implementation log, "Contract defects and open readings for the owner", D-01 to D-05, D-07, D-08 | Seven readings that never reached an owner list: two codes on an extra file of a journey step; a Document front-matter key that names an outside path gets no diagnostic; `get WorkItem -A` is `content-kinds.unknown-kind` with exit 2; `schema-version` is omitted from the configuration report; category `validation` for `cli.root-normalized`; the scope of a duplicate gate id is one `from` state; `cursor-stale` when the generation and the access set change together | As implemented and recorded in that log | Each: a statement in the `@v2` of its specification, or an explicit acceptance |
| OD-66 | `mcp-context-serving@v1` | P3 implementation log, same section, D-05 to D-07 | `revision` in a blocked state with a readable working copy; the `nextAction` values of 21 catalog codes, which are agent proposals; the reason `profile` against `pinned-profile` | As implemented | `mcp-context-serving@v2`; the `nextAction` texts with OD-02 (texts that no specification writes) |
| OD-67 | `mcp-context-serving@v1`, `content-kinds@v1` | P6 dev note F-02; plan review finding 20 | Specification inconsistency: the frozen worked example uses triggers in sentence form, which never match under `matching.bases.trigger` | The matching rule is implemented literally; the guide warns (`docs/guide/authoring.md`) | Owner chooses: correct the example, add a warning for triggers that cannot match, or change the matching rule (with OD-59) |
| OD-68 | `docs/v1` PK-PROD-013 | P6 dev note; plan review finding 2, M-07 | processkit's own repositories governed with processkit | Not done. The row is blocked by OD-58 and is not satisfied | Decided together with OD-58 and A8-11 |
| OD-69 | `v0-migration@v1` PK-COMPAT-002 | Baseline A8-09; plan review finding 13 | Migration statement for the step from `v1.0.0-alpha.5` to the beta | No migration from the alpha line exists, and none was built or tested. The draft release notes state what the records support and mark the statement as open. This clone has the tags `v1.0.0-alpha.1` to `alpha.4` only; `CHANGELOG.md` and `release-notes/v1.0.0-alpha.5.md` name alpha.5 | **Before publication** the owner either has the manual path documented (uninstall the alpha, keep the content, `migrate --from v0` where the content is v0, re-author the rest; with rollback), or records that the alpha line is a separate product for PK-COMPAT-002 |
| OD-70 | `docs/v1` PK-REL-001 | Plan review M-01 | `sourceCommit` of an artifact built on a release branch is unreachable after the squash merge; "built from an exact annotated tag" against the Git and host standards | The build records the commit and the tree ID. The artifact reports the commit only | Owner confirms that the publisher verifies "tag tree equals recorded tree", and decides whether the artifact also reports the tree ID |
| OD-71 | `mcp-context-serving@v1` PK-PERF-003 | Plan review M-02; `performance.md` sections 1, 4.2, 5.2, and 6 (C1, C4) | Load model of the concurrency measurement: closed loop without think time, or a request rate | Measured by the method on the development host, not on the reference host (A8-03). Literal reading, 50 principals in a closed loop without think time: cached p95 469 ms against 50 ms, not met; uncached p95 476 ms against 500 ms, met at p95. Request-rate reading, one call per principal per second: cached p95 23.8 ms, uncached 30.2 ms, both met. Cause: one interpreter on one CPU, about 8 ms per request, about 125 calls per second; 500 decision records per `get_context` (OD-56). The default request limits refuse the literal run. Nothing is claimed for the reference host | **Decided 2026-11-14** (table "Decisions of the product owner", section 5): request rate, one request per second for each of the 50 principals, stated by `mcp-context-serving@v2`; the reference host stays the one in `performance.method`, measured in PK1-P9 (A8-03). PK-PERF-003 stays open until `mcp-context-serving@v2` is implemented and measured. Before: Owner chooses the load model; `mcp-context-serving@v2` states it. The server's use of one CPU (C4) belongs to the same answer |
| OD-72 | `security@v1`, `cli@v1` | Plan review M-03 | Which dependency versions the release evidence covers | The locked closure only. `uv tool install` of the wheel resolves the ranges at install time; such versions are untested. The notes say so | Owner accepts, or requires a tested range or pinned dependencies in the wheel |
| OD-73 | `docs/v1` | Plan review M-04 | Bill of materials of a pure wheel with platform-specific dependencies | Generated from the locked closure for every platform, with all locked files of each component. A choice of the integration owner, recorded for the owner | None unless the owner wants one document per target |
| OD-74 | — (support policy) | Plan review M-05, finding 12 | Status of v0.x during the v1 beta | v0.x stays the supported default in `README.md`, `SECURITY.md`, and `MAINTENANCE.md`; v1 pages are labelled prerelease | Owner confirms, or states another policy |
| OD-75 | — (roadmap) | Plan review M-06; A8-06 | Whether a beta is published at all, under which number, and whether with a stated partial platform matrix | PK1-P8 prepares a candidate only. The roadmap has no beta item | **Decided 2026-11-14** (table "Decisions of the product owner", section 5): a beta is published as `v1.0.0-beta.1` with a stated partial platform matrix (Linux arm64 tested, the missing platforms a recorded exception in the release notes and the release record); signatures are not excepted (A8-02). The beta is held until #220 is implemented. Before: Owner; a publication needs a release record |

### Added during PK1-P8, before its verification (13)

Sources: PK1-P5 plan amendments, "Open for the owner" and "Closure
state"; the guide pages written from observed behaviour; the release
build (WP8-01); the implementation log of WP8-05 and WP8-06, "Items not
done"; the artifact runs (`artifact-verification.md`).

| ID | Specification | Source | Subject | State in force | Proposed change |
|---|---|---|---|---|---|
| OD-76 | `access-control@v1`, `security@v1` | P5 PA, "Closure state" | Independent verification of the shared server | Two rounds, each with a blocking finding; every finding corrected; the corrections of round 2 changed the design again and are **not independently verified**. The integration owner re-ran the verifier's reproduction scripts only, and does not accept the residual risk | **Decided 2026-11-14** (table "Decisions of the product owner", section 5): the third round was authorized and run ([`../PK1-P5/verification-3.md`](../PK1-P5/verification-3.md), at `0aa6f25c`): W-01 to W-03 closed, no blocking or major finding, four minor findings X-01 to X-04, corrected after it (implementation log section 12; closure not independently verified, no further round authorized). Before: Owner authorizes a third verification round (the execution budget allows two), recommended before any beta, or accepts the state in writing |
| OD-77 | `access-control@v1` | P5 PA, "Open for the owner" (revocation file); P5 verification round 2 | Revocation lists | One full list per CA. A delta list, or two lists of one issuer, refuse the start (`access.file-unusable`). The list is read at start only | `access-control@v2`: state it; decide whether a reload is wanted |
| OD-78 | `access-control@v1` | P5 PA, "Open for the owner" (residuals) | Residuals beyond N-17 and N-34 (OD-40) | One identity can be defined in several files; "readable" for the principal view means `get` or `list`; access depends on Containers, Roles, and Bindings that the principal cannot read (PK-ACC-021), and a finding of an item a caller may `get` can depend on an item it may only `list` | Owner accepts each as a residual, or `access-control@v2` |
| OD-79 | `access-control@v1` | P5 PA, "Open for the owner" (view cache bounds); `performance.md` sections 5.6 and 6 (cause C5) | Bounds of the principal-view cache | 64 views and 200 000 items, fixed in the code; a provisional default of the integration owner, not in the frozen contract. Beyond the bound a view is rebuilt for every request. Measured on the development host (C5): 122.5 calls per second with 64 access sets, 100.3 with 65, 16.4 with 100 (cached p95 5.2 s); no call failed | Owner accepts the bound, or asks for operator keys in `access-control@v2`, or for another eviction design (contract-neutral) |
| OD-80 | `cli@v1` | P5 PA, "Open for the owner" | `cli.server-extra-missing` | An interim diagnostic code outside the contract, exit 3, reported by `mcp serve --http` of an installation without the extra `server`. Depends on OD-38 | `cli@v2` adds the code, or the extra becomes a plain dependency |
| OD-81 | `access-control@v1`, `repository-storage@v1` | `docs/guide/shared-server.md`, "Changes take effect at once"; `docs/guide/security.md`; P5 verification V-04 | The uncommitted-grant mark | An uncommitted Role or Binding in the served working copy takes effect at once. The caller's result does not mark it: after the V-04 correction `revision.uncommitted` and the briefing mark cover only the items the caller may read and the two root files, and the caller cannot read the Binding. Write access to the served working copy is therefore the right to grant access, without a trace in the results | Owner accepts with the operator mitigation (serve a checkout that only a reviewed process updates), or `access-control@v2`: serve committed access content only, or mark or log an uncommitted grant |
| OD-82 | — (security standard) | `tools/release/static-analysis-review.json`; build record, gate `static-analysis` | Triage of the static analysis | The implementation track reviewed and accepted the 2 medium findings (B108, `adapters/upstream_cache_fs.py`: `tmp` is a directory of the upstream cache, not a shared temporary directory). 52 low findings are counted and not triaged one by one (B101 36, B105 7, B110 4, B404 2, B603 3). No high finding. No human reviewed the triage | Owner or a security reviewer confirms the accepted findings and the rule "low is counted only" |
| OD-83 | `security@v1` PK-SEC-011 | `tools/release/licenses.json`; `docs/dependencies.md` | License allow-list and license review | Allowed: Apache-2.0, BSD-2-Clause, BSD-3-Clause, ISC, MIT, MIT-0, PSF-2.0. The twelve packages of the locked runtime closure were reviewed by an agent on 2026-11-12 from their metadata. "Reviewed license" of PK-SEC-011 is satisfied by that review only | Owner confirms the allow-list and the review, or names the reviewer |
| OD-84 | `docs/v1` PK-REL-002 | `docs/release-build.md`, "Allow-lists"; implementation log, note on `fixtures/generated/` | Tests are not in the source distribution | The source distribution holds what builds the package. The unit tests need `spec/`, `ontology/`, `fixtures/`, `examples/`, and `tools/`; a candidate is tested from its artifacts with the suite of the repository at the same commit. A recipient of the source distribution alone cannot run the tests | Owner accepts, or the source distribution carries the tests and what they need |
| OD-85 | `inheritance@v1` | Implementation log, "Items not done" (`fsck` during `fetch`); plan review finding 18 | A fetched object that fails the consistency check | The contract names no code for it; `errors` gives `fetch` three codes, and `inheritance.digest-mismatch` is for a locked digest only. No change was made | `inheritance@v2`: a code, or another use of an existing one |
| OD-86 | `ontology@v1` | Implementation log, "Items not done" (H-03); plan review finding 11, M-08 | The code for a well-formed typed reference of a kind that the field does not allow | `ontology.invalid-reference`, whose message names the wrong cause (P6 F-03). Not a text change; to be classified by the PK1-P8 verifier first | Verifier, then owner: `ontology@v2` names the code |
| OD-87 | `cli@v1` | Implementation log, "Items not done" (FU-03, FU-11, TITLE column) | Three behaviours that were not changed | FU-03: a signal before the handlers exist ends the process by the signal, without a result (documented in `docs/reference/exit-codes.md`). FU-11: a `SKILL.md` that changes after the last write of a `migrate` run is not refused (with OD-11); no user page states this case. `get roles` has an empty TITLE column, because the frozen Role schema has no `title`; documented in `docs/guide/authoring.md` since the correction of verification finding V1-10 (before it, no page stated it) | Owner accepts each as is, or `cli@v2` and `content-kinds@v2` |
| OD-88 | `docs/v1` PK-REL-002, `cli@v1` PK-CLI-017 | `artifact-verification.md` | What the artifact run needs beside Git | The acceptance suite needs the program `openssl` on `PATH` for its certificate fixtures; the smoke of the installed program (`version`, `init`, `validate`) runs with Git only. The run used a `PATH` with links to `git` and `openssl` only. The candidate has the development version `1.0.0b1.dev0`; the final version is set by the release commit (A8-07), whose artifacts differ and must be tested again | Owner accepts the mechanism evidence for the beta candidate; the host repeats the run on the final artifacts |

Not owner decisions, but open work of the implementation track that
the same log lists: FU-07 (needs `tests/unit/server`) and H-04 for a
remote principal (needs the differential non-disclosure oracle). Both
were planned "after E0" and are not done. Owner and place:
`dev-notes/PK1-P8-beta-conformance.md`, "Open after PK1-P8".

### Added after PK1-P8 verification round 1 (6)

Source: `verification-1.md`, finding V1-12 ("Missing from the list").
The two further items that the finding names are already rows: the
uncommitted-grant mark is OD-81, and the cost of the view-cache bound
(`performance.md`, cause C5) is stated in OD-79.

| ID | Specification | Source | Subject | State in force | Proposed change |
|---|---|---|---|---|---|
| OD-89 | `inheritance@v1` | P4 implementation log, "Reading chosen for R-01" (PK-INH-041, -042, -044, -045, -054); re-verified in PK1-P8 verification round 1 | Nested entries of the serving lock that contradict an upstream's own lock | Plain `lock` always derives the transitive entries from the kept upstream's own lock at its locked commit, so the fix of `inheritance.lock-outdated` works without `--update`. A serving entry that names another source or commit than the upstream's own lock is not resolved; its items are not served until `lock` has run. Limits kept: without the upstream's commit or usable lock in the cache the entries stay; a differing digest is never repaired silently. PK-INH-041 is satisfied only under this interim reading | `inheritance@v2`: state how plain `lock` treats transitive entries, and what is served while a serving entry differs |
| OD-90 | `access-control@v1` | P5 verification round 2, table "Residuals and open decisions" (N-19 consequence) | Relation endpoints judged by the kind table of the caller's view | A readable Binding that is no access Binding can get an endpoint error when the kind of its target comes from an OntologyExtension the caller cannot read. Behaviour as built; a disclosure residual beside OD-40 and OD-78 | Owner accepts the residual, or `access-control@v2` states which kind table judges an endpoint |
| OD-91 | `access-control@v1`, `inheritance@v1` | P5 dev note, "Deviations the owner should know", item 4 | Imported access rules | An access rule that comes from an upstream applies only when the first segment of its lock entry name is an upstream that the served repository declares (after the PK1-P4 merge). Behaviour as built | Owner accepts, or `access-control@v2` states which upstream entries may provide access rules |
| OD-92 | `access-control@v1`, `ontology@v1` | P5 dev note, "Deviations the owner should know", item 5 | Codes for a bad selector and a typed-reference subject | `ontology.invalid-selector` of a Role rule is a validation error of the item. A `grants-role` subject given as a typed reference reports `ontology.relation-endpoint` only. Behaviour as built | Owner accepts, or `access-control@v2` names the codes |
| OD-93 | `mcp-context-serving@v1` | `performance.md` sections 5.7 and 6 (cause C6); P3 baseline, reading N-17 | The two-second window after a change of the working copy | A watched file younger than two seconds counts as possibly changing, and every request loads the repository again until it is older; views are kept per load, not per content digest. The window is a provisional default of PK1-P3, not in the frozen contract. Measured on the development host: a cached stdio call takes about 195 ms for two seconds (objective 50 ms); the shared server at 50 calls per second needs about 13 s to recover, with calls of up to 7.4 s; no stale result and no failed call. PK-PERF-002 and PK-PERF-003 are missed in that time | Owner accepts the window for the beta, or asks for a contract-neutral change (a shorter window, views keyed by content digest), or `mcp-context-serving@v2` states the objective during a change |
| OD-94 | `mcp-context-serving@v1` PK-PERF-001 to -004 | `performance.md` section 3.1 (every row marked "choice") and section 6 (cause C9) | Points on which `performance.method` is silent | Chosen for the measurement of PK1-P8: seed 1; the split of the corpus over the repository and two direct upstreams; nearest-rank percentile; the arguments of the call; 3 s between corpus and measurement; 5 and 3 repetitions; one TLS connection and one OIDC token per principal; one distinct access set per principal; raised request limits; the log sink; 4 load-generator processes. The load model is OD-71 and the host is A8-03 | Owner confirms the choices or states others; `mcp-context-serving@v2` completes the method |

### Added after the corrections for verification round 1 (6)

Source: `implementation-log.md` section 9 ("Observed, not changed",
"V1-01", "V1-08", "V1-09", "Gates"), and the runs of the integration
owner on the merged branch. No verifier has seen these items. OD-97 is
work of the implementation track, not a decision; it is a row so that
it is not lost, and the owner decides only whether it gates a release
candidate.

| ID | Specification | Source | Subject | State in force | Proposed change |
|---|---|---|---|---|---|
| OD-95 | `cli@v1` PK-CLI-029, `inheritance@v1` | Implementation log section 9, "Observed, not changed"; PK1-P8 verification round 2, V2-02; implementation log section 11 | `fetch` interrupted while Git lists references | **Corrected, closure not independently verified** (`bd829a15`, merged with `9b453f70`). Before: in a repository without a lock, SIGINT or SIGTERM during the listing of the references ended the run with `inheritance.upstream-unreachable` (reason `interrupted`), outcome `failed`, exit 3. Round 2 classified this as a nonconformance with PK-CLI-029 for the implementation track (V2-02). Now: `cli.interrupted`, outcome `cancelled`, exit 130 or 143, with the `inheritance.upstream-unreachable` diagnostic kept beside it. No verification round is left in PK1-P8 | **Decided 2026-11-14** (table "Decisions of the product owner", section 5): verified in round 3 ([`verification-3.md`](verification-3.md)): closed for the listing of references. Its residual V3-06 (a signal that no step observed was dropped, and `fetch` wrote its cache after it) was corrected after round 3 (`dca38f18`, `f662269e`; implementation log section 13), closure not independently verified. Before: Nothing to decide on the behaviour (it now follows PK-CLI-029). The owner accepts the unverified correction or has a later verification check it. The row stays so that the history is not lost |
| OD-96 | `repository-storage@v1` PK-STORE-013, `inheritance@v1` | Implementation log section 9, "V1-01", "Remaining window"; `docs/reference/inheritance.md`, "Private directory" | The scratch directory of `fetch` on platforms without descriptor paths (macOS) | On Linux, Git reaches the private directory through descriptor paths. Without them Git turns `.` into an absolute path at its start and writes its lock files by that path; a component that becomes a link while that Git process runs can redirect those writes, if the directories exist behind the link. The check after each Git process then fails the run: the escape is detected afterwards, not prevented. Not tested on macOS; the fallback is tested on Linux by forcing it | To be verified in the host phase on macOS (WP8-10). Then the owner accepts the residual for macOS with the statement in the reference, or requires a prevention (another way to run Git there) before macOS is a tested target |
| OD-97 | — (test quality) | Implementation log section 9, "Gates" (7 failures in `tests/unit/server/test_serve_process.py` in one full run at `b4d61ef4`; the file passed alone and in later runs); the integration owner's runs on the merged branch (`tests/unit/server/test_serve_modes.py` as well) | Intermittent failures of two unit test files under machine load | Both files start real server processes and depend on timing. They fail in some full runs when the machine is loaded and pass alone. The cause was not looked for, so a product defect behind them is not excluded | Owner of the work: the implementation track, before the release candidate (find the cause; make the tests independent of load, or show a product defect). The product owner decides only whether an open flake gates a release candidate |
| OD-98 | `docs/v1` PK-REL-001, `security@v1` PK-SEC-011 | Implementation log section 9, "V1-08", "V1-09", "For the integration owner" item 3; `docs/release-build.md` | New needs of the release build | The full build now needs the package index before it builds anything (gate `locked-digests`: every locked digest is compared with `https://pypi.org/simple`; an index that cannot be read fails the build), and every build mode needs the freeze tags `spec/<slug>/v<N>` in the repository (gate `spec-freeze`; a clone without the tags builds nothing). `--check-only` does not check the locked digests. A tag moved in the local repository is not detected | Owner accepts both needs for the release procedure (the host or the build environment must have index access and the tags), or asks for an offline mode with a recorded digest snapshot. `host-handover.md` names the tags as an input |

Two further rows, from `implementation-log.md` section 10 ("Not
changed, on every interpreter"; "Also seen, not changed"). Section 10
is the correction of the `real_path` failure that the candidate runs
at `d25f0450` found on CPython 3.13 and 3.14. OD-100 is work of the
implementation track, like OD-97.

| ID | Specification | Source | Subject | State in force | Proposed change |
|---|---|---|---|---|---|
| OD-99 | `repository-storage@v1` PK-STORE-013, `security@v1` | Implementation log section 10, "Callers of `real_path`"; PK1-P8 verification round 2, V2-01 (major) and V2-04; implementation log section 11 | Reads of repository files and the window that remains | **Before the correction** (verified in round 2 at `ef6b43a4`): a reader checked a path and then opened it by path. A local writer who swapped in a link between the check and the open made a one-shot CLI command return content from outside the repository: items (an outside file that parses as the expected kind and name) and Documents (any text file the processkit user can read that has a Markdown heading), with exit 0 and no diagnostic. Reproduced with `processkit get`; `validate`, `get context`, `describe`, `format`, `apply`, and `migrate` read through the same loader. **MCP serving was not affected in round 2**: one long-lived `mcp serve --stdio` caught every swap in 12,800 calls (`working-copy-changing` or the real file), because the snapshot manager stamps every file of a load; the shared server uses the same manager and was not run. **Corrected, closure not independently verified** (`8a6ef554`, merged with `9b453f70`): every repository read walks from the root by descriptor with `O_NOFOLLOW`; the verifier's `read_race.py` gives 0 leaks after the change on CPython 3.12, 3.13, and 3.14. **Remaining window**, as the implementation log states it: checks by path (`lstat`, `stat`, `real_path`) and the serving stamps still go by path, so a swap between them gives other metadata (whether an outside target is a directory or a file, its size) or another diagnostic, never content; a link inside its boundary can be redirected by a racing writer to another file inside the same boundary; the root itself is opened by path, as on the write side; Git reads the working tree itself (`status`, `ls-files`) | **Decided 2026-11-14** (table "Decisions of the product owner", section 5): the remaining window is accepted for the beta. The correction was verified in round 3 (V2-01 closed, [`verification-3.md`](verification-3.md)). V3-01 (an `apply -f` input inside the repository read through a link out of it) is outside the window; it was corrected after round 3 (`7e5c0f6a`), closure not independently verified. Before: **Product owner**, in "Decide first": accept the remaining window in writing, or require more (descriptor-based metadata checks and serving stamps) before the release candidate. Either way the correction itself has no independent verification left in PK1-P8. Until the owner answers, nothing is accepted |
| OD-100 | `cli@v1` PK-CLI-027 | Implementation log section 10, "Also seen, not changed"; PK1-P8 verification round 2, observations; implementation log section 11 | A `processkit.toml` of an ancestor that vanishes during root selection | **Corrected, closure not independently verified** (`8a6ef554`, merged with `9b453f70`): a file that cannot be read any more during root selection is treated as absent (`cli.root-not-found`). Before the correction round 2 did not reproduce an internal error (400 runs: `cli.root-normalized`, `cli.root-not-found`, `cli.io-error`) | **Decided 2026-11-14** (table "Decisions of the product owner", section 5): verified in round 3 and closed (no exit 5 in 3,000 racing runs, [`verification-3.md`](verification-3.md)). The related, pre-existing V3-05 (exit 0 when the root's `processkit.toml` vanished after root selection) was corrected after round 3 (`54d13c3d`), closure not independently verified. Before: Nothing to decide on the behaviour. The owner accepts the unverified correction or has a later verification check it |

### Added after PK1-P8 verification round 3 (2)

Source: PK1-P5 verification round 3 (`../PK1-P5/verification-3.md`),
findings X-02 and X-03, and `implementation-log.md` section 12. Both
were interim readings of the integration owner, implemented on branch
`fix/pk1-p8-r3-p5`; no verifier has seen the corrections. The owner
accepted both behaviours on 2026-11-15. The other two
findings of that round (X-01, X-04) are defects and need no decision.

| ID | Specification | Source | Subject | State in force | Proposed change |
|---|---|---|---|---|---|
| OD-101 | `access-control@v1` PK-ACC-036, PK-ACC-037; `security@v1` PK-SEC-004 | PK1-P5 verification round 3, X-02; implementation log section 12 | A bound on the groups of a principal, which the contract does not state (`authenticators.kinds[oidc].groups`, `principal.schema.json` without `maxItems`) | **Corrected, closure not independently verified** (`32eff168`). A credential with more than 1024 distinct groups (token claim, x509 subject O values, proxy group header lines) is rejected: HTTP 401 `access.unauthenticated` as for every reason; the log record has the contract's reason `invalid-token` (the catalog has no closer reason) and the added field `cause: too-many-groups`. Documented in `docs/reference/shared-server.md` and `docs/guide/shared-server.md`. Before: the same rejection without the cause, and no page named the bound | **Decided 2026-11-15** (table "Decisions of the product owner", section 5): the bound of 1024 groups with the logged cause `too-many-groups` is accepted as the behaviour of the beta. Before: Owner accepts the bound and its value, or `access-control@v2` states a bound (and, if wanted, a reason code of its own) |
| OD-102 | `access-control@v1` PK-ACC-038, PK-ACC-050 | PK1-P5 verification round 3, X-03; implementation log section 12 | A CA bundle without a self-signed certificate (for example only the issuing intermediate CA) | **Corrected, closure not independently verified** (`d8bca17c`). Only a self-signed certificate of a bundle anchors a chain; partial-chain verification stays off. A bundle of `auth.x509.ca-bundle` or `auth.trusted-proxy.ca-bundle` with no self-signed certificate refuses the start with `access.file-unusable` (exit 3), naming the key and the path. Documented in the reference and the guide page. Before: the server started without a warning and refused every client of that CA as `untrusted` | **Decided 2026-11-15** (table "Decisions of the product owner", section 5): the start-up refusal of a CA bundle without a self-signed certificate is accepted as the behaviour of the beta. Before: Owner accepts the refusal, or `access-control@v2` allows an intermediate CA as trust anchor (partial-chain verification) and states it |

Totals: 53 decisions from the plan amendments and the P2 closure
(ontology 2, repository-storage 3, content-kinds 2, cli 6, security 2,
mcp-context-serving 9, inheritance 11, access-control 5, v0-migration
10, roadmap and process 3), 8 recorded elsewhere (OD-54 to OD-61), 14
rows for the plan-review items (OD-62 to OD-75), 13 added during
PK1-P8 (OD-76 to OD-88), 6 added after verification round 1 (OD-89
to OD-94), 6 added after the corrections for that round (OD-95 to
OD-100), and 2 added after verification round 3 (OD-101, OD-102):
**102 rows, OD-01 to OD-102; 9 decided (OD-19, OD-71, OD-75, OD-76,
OD-95, OD-99, OD-100, OD-101, OD-102), 93 open.** The numbering is
stable: no row was renumbered or removed, and later rows are appended.

The ambiguities of PK1-P8 itself are in section 6. Ten of them have
the product owner as decider and are owner decisions as well: A8-02,
A8-03, A8-05, A8-06, A8-08, A8-09, A8-11, A8-12, A8-13, and A8-14.
Four of them are decided (A8-02, A8-03, A8-06, A8-08). With the six
that are open the owner has 99 open items of 112.

## 6. Unresolved ambiguities for PK1-P8 itself

"Reading" is the default this plan uses until the owner decides. A8-01,
A8-02, and A8-11 are stop conditions for the parts they name.

| ID | Ambiguity | Reading used by the plan | Who decides |
|---|---|---|---|
| A8-01 | PK1-P5 is not closed. State at the baseline: `feat/pk1-p5-access` had `8f797c29` (verification round 1: three blocking findings V-01 to V-03, eight minor) and `feat/pk1-p5-access-impl` had `62276557` (fix for V-01, V-06 to V-09); neither was an ancestor of `feat/pk1-p8-beta`, round 2 had not run, and the cycle directory of PK1-P5 here had no verification report. **State now:** both branches are merged (entry gate E0, plan amendment F1); `verification-1.md` and `verification-2.md` of PK1-P5 are on this branch; round 2 ended "not passed" with one blocking and one major finding; every finding is corrected; the corrections of round 2 are not independently verified | At the baseline: WP8-00 closes PK1-P5 first. Replaced by plan amendment F1: PK1-P5 closed in its own cycle and PK1-P8 owns no PK1-P5 row. The matrix uses round 2 and the closure state for the PK1-P5 rows and marks each "closure not independently verified (OD-76)" | Owner: a third verification round or written acceptance (OD-76); V-08 and V-09 (OD-55) |
| A8-02 | Signing. `security@v1` `release_signing` requires Sigstore keyless bundles signed by `.github/workflows/release.yml@refs/tags/v<version>`. The repository has no workflow; `MAINTENANCE.md` says GitHub Actions are not used; the existing material is a local Ed25519 key; the host standard puts signing on the human-controlled host | PK1-P8 signs nothing. PK-SEC-010 and -030 stay open until the owner introduces the workflow or changes `security@v2`. No signed beta before that | **Decided 2026-11-14** (table "Decisions of the product owner", section 5): releases are signed as `security@v1` requires; no exception for an unsigned beta; signing is PK1-P10 work on the host. Before: Owner |
| A8-03 | Reference host. `performance.method.host` is a GitHub-hosted runner (ubuntu-24.04, x86_64, 4 vCPU, 16 GiB, CPython 3.12). Same conflict as A8-02; this container is aarch64 with 8 CPUs and 9 GiB | WP8-03 measures here and records the host; PK-PERF-004 stays open for PK1-P9 | **Decided 2026-11-14** (table "Decisions of the product owner", section 5): the reference host stays the one in `performance.method`; its measurement is PK1-P9 work (with OD-71). Before: Owner |
| A8-04 | CPython 3.14. The pinned `uv` 0.7.22 offers only 3.14.0b4 | Evidence for PK-CLI-045 needs a final 3.14.x. WP8-02 obtains it with a newer `uv` used only to install the interpreter, and records both versions; a run on 3.14.0b4 is not evidence | Integration owner |
| A8-05 | PK-CLI-047 and a pure wheel. `py3-none-any` installs on Windows | "No release artifacts for Windows" means no Windows-specific artifact, no Windows test, and no support claim; the notes say so. The build gate checks that only the wheel and the source distribution exist | Owner, if he wants the program to refuse to start on Windows (a behaviour change) |
| A8-06 | Is a beta "a release" for PK-CLI-018 and PK-SEC-030? Both say "every release" | Yes. A published beta needs the full platform matrix and signatures. The container reaches "beta candidate ready" only (section 3) | **Decided 2026-11-14** (table "Decisions of the product owner", section 5): a beta with a stated partial platform matrix is allowed as a recorded exception (with OD-75); signatures are not excepted. Before: Owner may accept a beta with a stated partial matrix; that needs a recorded exception |
| A8-07 | Where the version changes. The package is `1.0.0b1.dev0`; the Git standard puts the version and the final changelog entry into the one commit of `release/v1.0.0-beta.1` | PK1-P8 keeps `1.0.0b1.dev0`, writes `release-notes/v1.0.0-beta.1.md` and the `Unreleased` changelog section as drafts; the release commit finalizes both | Integration owner |
| A8-08 | Feature freeze against 100 open decisions (61 at the baseline), many of which propose `@v2` | The freeze covers features. A decision that changes behaviour after the freeze creates a `@v2` version through the small-change path or a cycle and a new beta number | **Decided 2026-11-14** (table "Decisions of the product owner", section 5): the feature freeze is declared; it admits #220 and OD-19 and holds against anything else. Before: Owner |
| A8-09 | "Previous release" for PK-COMPAT-002, -004, -005. The last published prerelease, `v1.0.0-alpha.5` (per `CHANGELOG.md`; this clone has tags up to alpha.4), is another product (entity API v2, installer, gateway) | The notes declare the five contracts new at version 1, state under `Breaking changes` that nothing of the alpha line carries over, and name `processkit migrate --from v0` as the only migration. Whether alpha installs can be migrated is not specified | Owner |
| A8-10 | Message texts. WP8-06 changes message and fix texts of diagnostics. The specifications fix codes and conditions, not texts (`ontology/source/diagnostics.json` is release data); the acceptance track may still pin a text | Texts are not contract. The integration owner runs the acceptance suite after WP8-06 and classifies failures (cycle §6) | Integration owner |
| A8-11 | PK1-P6 cannot become `done`: its dogfooding half is not done, and PK1-P7 and PK1-P8 depend on it in `roadmap.yaml` | The owner splits the dogfooding into its own roadmap item, or gives the go-ahead (OD-58). PK1-P8 does not convert any repository | Owner |
| A8-12 | Roadmap state. Every item PK1-P1 to PK1-P10 is `planned`; nothing of v1 is merged to `main` (`ee2efce4`, 135 commits behind this branch at the baseline). At the baseline PK1-P5 and PK1-P6 had no `devNote` link; PK1-P5 has one since E0, and PK1-P6 and PK1-P8 get theirs with the dev note of PK1-P8 | WP8-08 adds the links and changes no status. Statuses change in separate `chore/` pull requests after the merge, by the owner's approval | Owner |
| A8-13 | Remnants of v0 and the alpha line in the repository of the v1 package: `src/context/`, `installer/`, most of `scripts/`, the old `tests/` directories, `archive/` | WP8-01 limits the source distribution to what builds and tests the package. Removing the remnants from `main` is a separate `chore/` decision; `lts/v0` keeps the v0 line | Owner |
| A8-14 | `docs-site/` describes the alpha product and is published under `/v1.x/` | WP8-07 writes the v1 user documentation under `docs/` (Markdown, from observed behaviour) and marks the site content as not describing this release; moving the pages into the site and deploying it is host and owner work | Owner |
| A8-15 | Does every acceptance test use the harness command? One file below `tests/acceptance/inheritance/` matches `-m processkit` or an import (not read, information barrier) | Settled by measurement for this commit: the whole suite passed against the installed wheel from a runner environment without `processkit` (section 4.1). WP8-09 keeps the check | Acceptance track |

## 7. Evidence gaps in the cycle records

1. PK1-P5: at the baseline no verification report was on this branch
   (A8-01). Both reports are on it now. The plan amendments of PK1-P5
   gained the sections "Verification, corrections, and closure state"
   and "Open for the owner"; OD-54 (D5-01 to D5-09) and OD-56 are still
   recorded only in the dev note and the implementation log. Open
   gap: the corrections of round 2 have no independent verification
   (OD-76).
2. PK1-P6 has no cycle directory. Its dev note is the only record; the
   phase was a proof without a plan review or an independent
   verification.
3. PK1-P2: the second half of R-03 (OD-60) has no closure entry and
   waits for the owner. At the baseline the two major findings of
   round 2 had been re-checked by the integration owner only. Closed:
   PK1-P8 verification round 1 re-verified R-01, R-02, the `format`
   half of R-03, R-04, and Git status failing closed. New in the same
   write path: finding V1-01 of that round (`fetch`), open with the
   implementation track.
4. PK1-P4: at the baseline R-01 (`942e3d11`) was not re-verified, no
   source over `https`, `ssh`, or with authentication had been
   exercised, and no measurement with upstreams existed. Closed: R-01
   was re-verified in PK1-P8 verification round 1 (its reading is
   OD-89); `https` and an authenticated source are exercised by unit
   tests with a local TLS fixture (FU-04); `performance.md` measures
   with two locked upstreams (FU-05). Open: `ssh` and a real remote
   (host).
5. PK1-P3 and PK1-P5: the traceability matrices name test files that do
   not exist (P3 V-08 was closed; P5 V-10 names 27). The PK1-P8 matrix
   therefore cites only directories that exist.
6. The dev notes of PK1-P4 and PK1-P5 still say that they await runs
   that have happened.
7. The 22 `docs/v1` rows (19 at the baseline) were never rows of a
   traceability matrix. PK1-P8 verification round 1 classified
   PK-ARCH-001, -002, -014, -015, PK-TEST-001, -002, -008, PK-PROD-002,
   -013, -024, and PK-REL-001 and -002; PK-ARCH-002 has weak evidence
   only. The other rows rest on a statement in a cycle record or an
   architecture test.
8. The texts of the two supported MCP revisions were not compared
   method by method (PK1-P3 dev note).

## 8. Governing standards and decisions

- `.standards/spec-driven-development-cycle.md` §0 to §3 and §10.
- `.standards/software-verification-and-release-engineering.md`
  (release identity, gates, candidate artifacts, provenance).
- `.standards/human-controlled-host-phase-execution.md` and
  `host-gated-release-conformance.md` (handover, no signing or
  publication in the container).
- `.standards/product-roadmap-and-development-evidence.md` (`done`,
  dev note, separate status change).
- `.standards/git-branching-and-releases.md` (prereleases:
  `release/v1.0.0-beta.1`, one commit, tag on the squash commit).
- `.standards/security-and-software-supply-chain.md` (dependency
  policy, bill of materials, scanning of built artifacts).
- `.standards/open-source-documentation-strategy.md` (README order,
  release notes sections, minimum release documentation gate).
- `docs/v1/verification-and-release.md` (PK-TEST, the seven journeys,
  PK-REL), `docs/v1/architecture.md` (PK-ARCH).
- Memory of this repository: no new skill; no pull request per
  dispatch; verify subagent output before merging.

## 9. Evidence required for completion of the container part

- `conformance-matrix.md` regenerated at the end with no row
  "partially satisfied" and every deferred row owned.
- `dist/release-evidence/1.0.0-beta.1/<commit>/` (not committed) with
  the build record, `SHA256SUMS`, the bill of materials, the advisory
  result, the matrix record of WP8-02, and the measurement of WP8-03;
  a summary of each in the dev note.
- Unit and acceptance results per Python version, from source and from
  the wheel, with skips named.
- `release-notes/v1.0.0-beta.1.md`, `CHANGELOG.md`, README, and the
  user documentation, each checked against observed output.
- `dev-notes/PK1-P8-beta-conformance.md`, the roadmap `devNote` links,
  and the host handover list.
- Plan review (one round), verification of PK1-P8 (two rounds at most),
  and the owner's acceptance of the matrix.
