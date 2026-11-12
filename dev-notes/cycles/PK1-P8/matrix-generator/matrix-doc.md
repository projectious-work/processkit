What each matrix needs before it passes:

- **contract:** OD-19 (tool output schema) decided; PK-CLI-012 closed
  (FU-02); PK-OUT-008 closed with the PK1-P5 fix (WP8-00);
  `sourceCommit` stamped (WP8-01); the three PK-COMPAT rows closed by
  the release notes (WP8-04).
- **ontology:** nothing open in the container; OD-01 and OD-02 wait for
  the owner.
- **security:** PK-SEC-022 with the PK1-P5 fix (WP8-00); the build
  gates of WP8-01; PK-SEC-010 and -030 need A8-02 and the host.
- **access-control:** the three blocking findings of PK1-P5
  verification round 1 and its round 2 (WP8-00, OD-55).
- **inheritance:** nothing open in the container except evidence
  (FU-04, FU-06); eleven readings wait for the owner.
- **platform:** WP8-01 to WP8-04 in the container; x86_64 Linux and
  macOS on the host; the reference host (A8-03).

### Documentation matrix

Surfaces that the documentation standard and cycle §10 require for a
release, with their state at this commit. "Current" means: describes
the v1 implementation of this branch.

| Surface | State | Work |
|---|---|---|
| `README.md` (status, install, quick start, compatibility) | not current: describes the v0 line and `v1.0.0-alpha.5`; v1 sections are appended as "pre-release" | WP8-07 |
| Installation and verification guide | missing for the v1 package (`uv tool install`, version check); verified installation needs signed artifacts | WP8-07; signing part after A8-02 |
| Quick start to a first result | missing as a page; the README sections show commands | WP8-07 |
| The seven release journeys as user guides | missing; `docs/reference/process-example.md` and `examples/ticket-handling/` cover journeys 3, 5, 7 | WP8-07 |
| CLI reference | partial: `docs/reference/exit-codes.md`, `diagnostics.md`, `configuration.md`, `kinds.md`, `ontology.md` are generated; no command reference page | WP8-07 |
| MCP server and tools reference | current: `docs/reference/mcp-server.md`, `mcp-tools.md` (generated) | check only |
| MCP setup per harness | missing; `docs/harness-claude-code.md` points to the alpha site | WP8-07 |
| Inheritance reference | current: `docs/reference/inheritance.md` | check only |
| Shared-server operation | current: `docs/reference/shared-server.md`; operator notes of PK1-P5 verification open | WP8-07 |
| Security and threat model | partial: `docs/reference/shared-server-security.md` (shared server only); no page for the whole product (`security@v1` threat model) | WP8-07 |
| Migration guide with its burdens | partial: `docs/reference/migration.md`; two supplement cases missing (FU-12); no guide that states the burdens to a user | WP8-07 |
| `CHANGELOG.md` | partial: `Unreleased` has the v1 entries of PK1-P1 to PK1-P7; a second `[Unreleased]` heading and the alpha history follow | WP8-04 |
| Release notes `release-notes/v1.0.0-beta.1.md` | missing | WP8-04 |
| `SECURITY.md` (supported versions, reporting) | not current for the beta | WP8-07 |
| `MAINTENANCE.md`, `CONTRIBUTING.md` (release process, Python version, targets) | not current: alpha line | WP8-07 |
| `docs/dependencies.md` | current | WP8-01 checks it |
| `docs/v1/README.md` | not current: says the specifications are drafts | WP8-07 |
| Documentation site `docs-site/` | not current: alpha product; build not measured | A8-14, host |
| Roadmap evidence links | partial: PK1-P5 and PK1-P6 have no `devNote` | WP8-08 |
| Dev note of PK1-P8 | missing | WP8-08 |

Counts: 20 surfaces; current 4, partial 5, not current 5, missing 6.
