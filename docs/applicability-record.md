# Applicability record

The settings file [`standards.toml`](../standards.toml) declares the
profiles, overlays, and languages. This page records what that file cannot
express (`PRF-003`): component boundaries, platforms, and the state of the
rules that the repository does not meet yet. Review it when the product
boundary or distribution model changes.

## Profiles and components

| Component | Profile |
| --- | --- |
| `processkit` CLI (`installer/`) | CLI application |
| MCP servers (`src/context/skills/*/mcp/`), local over stdio | MCP server, CLI stream rules |
| Shared server (v1 roadmap, access-controlled) | MCP server, remote, so also Service or worker |
| Schemas, ontology, templates (`src/context/`, `docs/specs/`) | Schema, protocol, or process package |
| Documentation site (`docs-site/`) | Documentation website, so also the user-interface design standard |
| Shipped skills (`src/context/skills/`) and `AGENTS.md` | AI agent |

## Platforms and distribution

- Release targets: x86_64 and arm64 Linux, x86_64 and arm64 macOS (#165).
  v1 prereleases currently ship the native Linux ARM64 GNU target only.
- Distribution: signed GitHub Release assets, consumed by exact version.
  Documentation is published to `gh-pages` by the local publish script.
- MCP runtime: Python 3.10+ and `uv`, as intentional dependencies.

## Verification and release gates

`scripts/maintain.sh release` runs the candidate gates (`state`, `doctors`,
`audit`, `test`, `docs`, `build`) on `release/vX.Y.Z`, then `publish` and
`verify` on the target line. See `CONTRIBUTING.md`, "Releasing". The host-gated
release overlay applies: signing and native host builds run outside the dev
container.

## Twelve-Factor deviations beyond the company list

The company position table already covers III (CLI config), V (local
release), X (dev containers), and XI (CLI logs). processkit adds:

| Factor | Component | Deviation and rationale |
| --- | --- | --- |
| II Dependencies | Local MCP servers | Each server's PEP 723 header declares version ranges (`mcp[cli]>=1.0,<2.0`), which `uv` resolves on first run when a server is started on its own. The release pins them: `installer/python-runtime.in` is compiled with hashes into the release-owned runtime lock. |

No further deviation is identified for the local stdio servers. The shared
server does not exist yet. Its Twelve-Factor review is due when the
shared-server roadmap phase starts.

## Obligations added by standards v2.2.0

| Obligation | Status |
| --- | --- |
| CLI command style recorded in an ADR (`command-line-interface-design.md`) | Met. Style B (kubectl), ADR `docs/adrs/0001-cli-command-style.md`, accepted 2026-11-11 (#212). |
| AI agent profile: each shipped skill and `AGENTS.md` states job, persona, instructions, tools, model, and evaluation (`agent-building.md`) | Open (#217). Plan: extend the v1 skill metadata in `content-kinds@v1` with persona (by reference to the company default), model class, and evaluation cases. |
| Documentation site follows `user-interface-design.md` | Open (#218). Review `docs-site/` against the standard, then fix each finding or record it as a deviation here. |
| stdio MCP servers log to stderr | Met. The local servers write only protocol messages to stdout. |
| No configuration layer contains a secret | Met for v0. v1 is specified in `cli@v1` and `security@v1`. |

## Rules of standards v3.4.0 not met yet

Review of 2026-12-20 against the migration list of standards v3.0.0 (steps
4 to 10). None of these gaps is an approved exception: each needs either a
fix or an entry in `repository.exceptions` of `standards.toml`, which only
the product owner approves (`PRF-006`).

| Rule | Gap | Fix |
| --- | --- | --- |
| `ANI-054` tool names | `get_context`, `list`, `get`, `explain`, `validate`, and `ontology` have no service prefix and are frozen in `mcp-context-serving@v1` | `mcp-context-serving@v2`, or an exception |
| `ANI-055` parameter descriptions | Most parameters in `_data/mcp-tools.json` have no `description` | `mcp-context-serving@v2` |
| `ANI-065` conformance client | The tests drive the server with a client of their own, not the MCP Inspector or an SDK client | Add the test |
| `ANI-067` golden lists | No committed fixture of the `tools/list`, `resources/list`, and `prompts/list` results | Add the fixtures |
| `ANI-068` agent evaluation | None exists | Add it before the first release |
| `VER-044` fuzz or property tests | No parser of untrusted input has one; the tests use fixed hostile inputs | Add tests per parser |
| `SSC-026` static analysis per pull request | `bandit` runs only in the full release build | Add it to the pull-request checks |
| `ABL-013`, `ABL-014` agent inventory | No inventory file | Add `.agents/inventory.toml` |
| `SPL-005` concept or architecture specification | None exists | Required before the next specification version freezes |

Met since 2026-12-20: `ANI-064` (official MCP SDK). The stdio server and the
MCP layer of the shared server run on `mcp` 2.x, pinned in `uv.lock` and
declared `mcp>=2.3.0,<3`; the supported protocol revisions are documented
and tested (`CONTRIBUTING.md`, "The MCP server and the SDK";
`docs/dependencies.md`; development note `2026-12-20-mcp-official-sdk.md`).

Reviewed and met in the code and its documentation: `SEC-029` (the shared
server sends requests only to the configured issuer and its `jwks_uri`,
without redirects), `SEC-033` (size, rate, and concurrency limits), and
`SEC-034` (fixed algorithms; issuer, audience, expiry, and not-before are
checked). Not applicable: `SEC-030` for HTML, `SEC-031`, and `SEC-032`,
because the server renders no HTML, sets no cookie, and sends no redirect.
This was a reading of code and documentation, not a security test run.

## Deviations from the specification lifecycle

| Rule (`specification-layout-and-lifecycle.md`, `git-branching-and-releases.md`) | Deviation and rationale |
| --- | --- |
| One freeze per slug: branch `spec/<slug>-v<N>`, squash title `docs(spec): freeze <slug>@v<N>` | The nine v1 specifications are frozen together in #212 on branch `spec/206-layout-cut-v1`, squash title `docs(spec): freeze the v1 specifications`, with one freeze commit and one tag `spec/<slug>/v1` per slug on the squash commit. They cite each other's requirements, so no single slug passes validation on `main` alone, and a slug frozen first could cite text that a later review changes. Owner decision 2026-11-11 (#212). One-time; later versions follow the rule. |

## Non-applicable or deferred requirements

- User-interface application profile: does not apply (no GUI).
- Infrastructure or template product profile: does not apply.
