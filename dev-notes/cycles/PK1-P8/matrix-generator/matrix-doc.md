What each matrix needs before it passes:

- **contract:** PK-STORE-013 (V2-01) and PK-CLI-029 (V2-02) were
  corrected after the last verification round and need the owner's
  acceptance or a later verification; the owner decides OD-99 (the
  remaining window of rooted reads), OD-19
  (output schema, release journey 5, PK-PROD-004), OD-60 (PK-CLI-012),
  OD-69 (PK-COMPAT-002), and OD-58 (PK-PROD-013), and answers the 22
  interim readings and the 6 specification inconsistencies.
- **ontology:** nothing open in the container; OD-01, OD-02, and OD-86
  wait for the owner.
- **security:** PK-SEC-010 and -030 need the signing decision (A8-02);
  three interim readings (PK-SEC-019, -021, -025); the PK1-P5 rows
  need OD-76. Verification round 2 found PK-SEC-004 and PK-SEC-011
  satisfied; the minor V2-03 of PK-SEC-011 was corrected after it and
  is not verified.
- **access-control:** the owner's answer on PK1-P5 (OD-76: a third
  verification round, or written acceptance) for all 46 rows, four of
  which have no other status; OD-55 (V-08, V-09, PK-ACC-039); six
  interim readings.
- **inheritance:** ten interim readings wait for the owner (among them
  OD-89, the R-01 reading). `ssh` sources and a real remote are host
  evidence. The findings V1-01 and V1-07 concern `fetch`; their row is
  PK-STORE-013 in the contract matrix, verified on Linux in round 2.
  `fetch` interrupted while Git lists references (V2-02, OD-95) is
  corrected and not verified.
- **platform:** x86_64 Linux and macOS on the host (WP8-10, after
  OD-75); the reference host and the load model (A8-03, OD-71); the
  tag and the signatures (A8-02); the release candidates (PK1-P9).

### Documentation matrix

Surfaces that the documentation standard and cycle §10 require for a
release, with their state on this branch after the corrections for
the verification findings V1-03, V1-04, V1-05, and V1-10 to V1-13.
"Current" means: describes the v1 implementation of this branch as
observed. Sources of the state: PK1-P8 verification round 1, section
"Documentation" (the guide's quick start and journeys 1, 2, 3, 4, 5,
and 7 ran from the installed wheel), and the corrections named in the
row. The corrections are not yet verified; that is verification round
2.

| Surface | State | Open, and who closes it |
|---|---|---|
| `README.md` (status, install, quick start, compatibility) | current: v0.x is the supported default, the v1 sections are labelled prerelease | — |
| Installation and verification guide, `docs/guide/install.md` | current for an unsigned build from a clone; no verified installation, because nothing is signed | owner: A8-02 |
| Quick start, `docs/guide/quick-start.md` | current; the Git identity prerequisite was added (V1-10) | — |
| The seven release journeys, `docs/guide/journeys.md` | current as documentation, corrected for V1-10 (journey 3, journey 4 setup, prerequisites); one run of an unsigned wheel on Linux arm64; a live harness session and a real identity provider were not run | PK1-P9: the journeys from candidate artifacts on every target |
| CLI reference, `docs/reference/cli.md` and the generated pages | current (generated; `tools/generate.py --check` passes) | — |
| MCP server and tools reference | current (generated) | — |
| MCP setup per harness, `docs/guide/mcp-setup.md` | current; harnesses were registered, no session ran | host or PK1-P9 |
| Inheritance reference, `docs/reference/inheritance.md` | current, regenerated with the correction of V1-01 and V1-07 (section "Private directory"; the remaining window on platforms without descriptor paths is stated); not verified | integration owner: verification round 2; host: the window on macOS (OD-96) |
| Shared-server operation, `docs/guide/shared-server.md`, `docs/reference/shared-server.md` | current, corrected for V1-03 (anonymous access is no authenticator) and V1-04 (performance) | — |
| Security and threat model, `docs/guide/security.md`, `docs/reference/shared-server-security.md` | current, corrected for V1-11: every residual is worded as open | owner: the residuals (OD-40, OD-55, OD-78, OD-81, OD-90) |
| Migration guide, `docs/guide/migration.md`, `docs/reference/migration.md` | partial: no page states that a `SKILL.md` changed after the last write of a run is not refused (FU-11, OD-87) | integration owner, before the final candidate |
| Troubleshooting, authoring, concepts (`docs/guide/`) | current, corrected for V1-10 | — |
| `CHANGELOG.md` | draft entry `Unreleased` for the beta; the alpha history below it keeps a second `[Unreleased]` heading | release commit (A8-07) |
| Release notes `release-notes/v1.0.0-beta.1.md` | draft, corrected for V1-04 and V1-12 | release commit (A8-07) |
| `SECURITY.md` (supported versions, reporting) | current for the prerelease | — |
| `MAINTENANCE.md`, `CONTRIBUTING.md` | current, corrected for V1-10: `MAINTENANCE.md` refers to the list of open decisions without a count; `CONTRIBUTING.md` says that the feature freeze is proposed and not declared | owner: the feature freeze (A8-08) |
| Release build description, `docs/release-build.md` | current: the gates `locked-digests` and `spec-freeze` (freeze tags) are described | — |
| `docs/dependencies.md` | current; checked by the release gate `dependency-record` | — |
| `docs/v1/README.md` | current | — |
| Documentation site `docs-site/` | not current: describes the alpha product | owner: A8-14; host |
| Roadmap evidence links | present for PK1-P0 to PK1-P8 with the dev note of PK1-P8; no status was changed | owner: statuses after the merge (A8-12) |
| Dev note of PK1-P8 | present: `dev-notes/PK1-P8-beta-conformance.md` | — |

Counts: 22 surfaces; current 18, draft 2, partial 1, not current 1.
