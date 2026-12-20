<div align="center">

<img src="docs-site/static/logo/processkit-light.svg" alt="processkit" width="96" height="96">

# processkit

**Governance content for AI agents: written as files in Git, validated, and served over MCP.**

[![v0.x: supported](https://img.shields.io/badge/v0.x-supported-1d3352)](MAINTENANCE.md)
[![v1: prerelease, not published](https://img.shields.io/badge/v1-prerelease%2C%20not%20published-E05232)](docs/guide/README.md)
[![License: MIT](https://img.shields.io/badge/license-MIT-1d3352)](LICENSE)
[![Docs](https://img.shields.io/badge/docs-projectious--work.github.io-1d3352)](https://projectious-work.github.io/processkit/)

</div>

---

> [!IMPORTANT]
> **Status and support**
>
> - **v0.x is the supported, stable release line.** It lives on the
>   branch [`lts/v0`](https://github.com/projectious-work/processkit/tree/lts/v0)
>   and is documented at
>   <https://projectious-work.github.io/processkit/>. Use v0.x for real
>   work.
> - **v1 is a prerelease under development** on the `1.0.0-beta.1`
>   line. **Nothing of v1 is published**: no package, no release
>   artifact, no signature. It is a new product with new contracts, not
>   an update of v0.
> - This README describes v1 as it is built on this branch, so that
>   people can try it and review it. Every v1 section is prerelease
>   documentation. It does not replace the v0 documentation.
> - v1 was run on Linux arm64 only. macOS and Linux on x86_64 are not
>   verified; Windows is not supported.
>
> Details: [MAINTENANCE.md](MAINTENANCE.md), [SECURITY.md](SECURITY.md).

---

## What it is

An organization has rules, procedures, and tools that its AI agents
must know. Today they live in instruction files, one set per harness
and per repository, and they drift apart. Nobody can say which rule an
agent actually received, or why.

processkit v1 is a provider-neutral context framework for the people
who own that content: platform and engineering leads, and the agents
that work for them. You write standards, skills, process
specifications, MCP server entries, and decision records as files in a
Git repository. processkit validates them against a published ontology
and schemas, composes them across company, team, and project
repositories, and serves the part that applies to a task to any agent
over the Model Context Protocol (MCP).

processkit ships the ontology, the schemas, the templates, validation,
composition, and serving. It ships no organization's content. It does
not run models, does not store tickets or other instances, does not
execute skills, and does not manage identities.

## What it looks like

```text
$ processkit validate
valid Standard/root/commit-messages
outcome: valid

$ processkit get context --task "write a commit message"
NAME             NAMESPACE  KIND      TRUST        BASIS
commit-messages  root       Standard  instruction  trigger commit, trigger commit message
```

*Observed output of the v1 prerelease, from the
[quick start](docs/guide/quick-start.md). It shows the two halves of
the product: content is checked before it is used, and an agent gets
the rules that apply to its task together with the reason for each
match. The MCP tool `get_context` returns the same result.*

## Why

- **One source for every harness.** Content is served over MCP; the
  harness needs no instruction file and no skill file for it.
- **Checked before use.** Every item is validated against a schema and
  against the items it refers to, with a stable diagnostic code, the
  file, and a fix.
- **Deterministic, explainable context.** Matching uses declared
  triggers, profiles, labels, and paths. There is no score and no
  model; equal input gives equal bytes.
- **Small by default.** A short briefing at connection, then levels of
  detail on request, down to one state of a process.
- **Inheritance with provenance.** A project inherits from pinned
  governing repositories and overrides in declared ways; every served
  item says where it comes from.
- **Read-only serving.** The servers never write. Changes go through
  Git review.

## Install

**v0.x (supported):** follow the
[v0 documentation](https://projectious-work.github.io/processkit/) and
the README on [`lts/v0`](https://github.com/projectious-work/processkit/tree/lts/v0).

**v1 (prerelease):** no artifact is published, so you build the wheel
from a clone. You need CPython 3.12 to 3.14, Git 2.47.0 or later, and
`uv`.

```sh
git clone https://github.com/projectious-work/processkit.git
cd processkit
git switch <the v1 branch you want to try>
uv run python -m tools.release.build     # prints the evidence directory
uv tool install "processkit @ /abs/path/to/processkit-1.0.0b1.dev0-py3-none-any.whl"
processkit version
```

```text
release: 1.0.0-beta.1.dev.0
sourceCommit: 7c54ca3440dd191467f3d51d4777ec61b9611b92
...
```

`sourceCommit` is the commit the wheel was built from. Nothing is
signed yet: `SHA256SUMS` in the evidence directory proves integrity,
not authenticity. Full steps, the extra for the shared server, and the
signature check that will apply to signed releases:
[docs/guide/install.md](docs/guide/install.md).

## Quick start (v1 prerelease)

```sh
mkdir demo && cd demo
git init -b main
processkit init --governing --yes
processkit create standard commit-messages
processkit validate
processkit get standards
```

```text
valid Standard/root/commit-messages
outcome: valid
NAME             NAMESPACE  KIND      VALID  TITLE
commit-messages  root       Standard  valid  Example standard
```

The Standard holds placeholder text. Replace it, commit, and serve the
repository to a harness with `processkit mcp serve --stdio`. The
[quick start](docs/guide/quick-start.md) does this step by step in
about ten minutes.

## Workflows (v1 prerelease)

| Goal | Commands | Guide |
|---|---|---|
| Write and check content | `processkit create TYPE NAME`, `processkit validate`, `processkit validate -f - < draft.json` | [Authoring](docs/guide/authoring.md) |
| See what an agent would get | `processkit get context --task "..."`, `processkit describe TYPE NAME` | [Concepts](docs/guide/concepts.md) |
| Connect a harness | `processkit mcp serve --stdio` | [MCP setup](docs/guide/mcp-setup.md) |
| Inherit from governing repositories | `processkit fetch`, `processkit lock` | [Journey 4](docs/guide/journeys.md#4-inherit-from-two-governing-levels) |
| Serve many callers with access control | `processkit mcp serve --http --listen ADDRESS --config FILE` | [Shared server](docs/guide/shared-server.md) |
| Convert v0 content | `processkit migrate --from v0 --dry-run` | [Migration](docs/guide/migration.md) |

A complete governing repository, written from a natural-language
description of a ticket process:
[`examples/ticket-handling/`](examples/ticket-handling/README.md).

## Compatibility and limitations (v1 prerelease)

| Topic | State |
|---|---|
| Platforms | Linux arm64 was run. Linux on x86_64 and macOS (x86_64, arm64): not verified in this release. Windows: no artifact, no test, no support |
| Python | CPython 3.12 to 3.14 (the guide was run on 3.12 and 3.13) |
| Git | 2.47.0 or later; tested with 2.47.3 |
| MCP | protocol versions `2025-06-18` and `2025-11-25`; stdio, and stateless Streamable HTTP on the shared server |
| Shared server | needs the optional extra `processkit[server]`; TLS 1.3 only; with different CA bundles for `x509` and `trusted-proxy` it needs Python 3.13 or later |
| Release integrity | nothing is signed; no artifact is published |

Known limitations a user meets first. Several are open decisions of the
product owner; none is a settled fact.

- **Clients that validate tool results reject them.** The published
  output schema refers to other schemas by URL. The `mcp` Python SDK
  client fails every tool call for this reason
  ([details](docs/guide/mcp-setup.md#known-limitation-clients-that-validate-tool-results)).
- **An invalid item disappears from the served context** without a
  message to the agent; only the health report shows it. Run
  `processkit validate` before every commit.
- **Triggers match as word sets.** A trigger in sentence form validates
  and never matches
  ([details](docs/guide/authoring.md#triggers-are-word-sets)).
- **Roles, Containers, and Bindings have no template**; write them by
  hand.
- **Migration from v0 is all or nothing, and every v0 item needs a
  supplement.** On one real v0 installation, 149 of 149 items were
  blocked before supplements were written
  ([numbers](docs/guide/migration.md#the-burdens-with-measured-numbers)).
- **Shared server:** a proxy rejection falls through to the next
  authenticator, and `system:` names are not reserved. Use separate
  CAs for proxy and client certificates, and grant nothing to
  `system:` names that you do not control
  ([details](docs/guide/shared-server.md#known-limitations-and-open-decisions)).

The full list with mitigations: [Security](docs/guide/security.md#residual-risks)
and [Troubleshooting](docs/guide/troubleshooting.md).

## Version lines

| Line | Status | Branch | Where to read |
|---|---|---|---|
| v0.x | **Supported and default.** Receives maintenance releases, compatibility fixes, and security fixes | `lts/v0` | <https://projectious-work.github.io/processkit/> |
| v1 (`1.0.0-beta.1` development) | Prerelease under development. Nothing is published. New contracts; breaking against v0 and against the alpha line | `main` (feature branches until merged) | [docs/guide/](docs/guide/README.md) |
| v1 alpha (`v1.0.0-alpha.1` to `alpha.5`) | Ended. It was another product (installer, gateway, entity tools). Nothing of it carries over, and no migration from it exists | — | [CHANGELOG.md](CHANGELOG.md) |

The `/v1.x/` section of the documentation site describes the ended
alpha line, not this prerelease. The only migration into v1 is
`processkit migrate --from v0`.

## How it fits

```text
governing repositories (Git)            your machine or a server
  company  ─┐                              ┌──────────────────────┐
  team     ─┼─ fetch + lock ──▶ project ──▶│ processkit           │──▶ CLI
  project  ─┘   (pinned, digests)          │ validate · compose   │──▶ MCP over stdio  ──▶ one harness
                                            │ serve (read-only)    │──▶ MCP over HTTPS  ──▶ many callers
                                            └──────────────────────┘
```

The harness, the model provider, the issue tracker, and the identity
provider stay what they are. processkit is the layer that holds the
rules and hands them out. [aibox](https://github.com/projectious-work/aibox)
integrates the v0 line; it is not needed for v1.

## Documentation map

| You want to | Go to |
|---|---|
| Use the supported release | [v0 documentation](https://projectious-work.github.io/processkit/) |
| Get started with v1 | [Install](docs/guide/install.md), [Quick start](docs/guide/quick-start.md) |
| Understand v1 | [Concepts](docs/guide/concepts.md) |
| Do a task | [Journeys](docs/guide/journeys.md), [Authoring](docs/guide/authoring.md), [MCP setup](docs/guide/mcp-setup.md), [Shared server](docs/guide/shared-server.md) |
| Look something up | [Commands](docs/reference/cli.md), [Diagnostics](docs/reference/diagnostics.md), [Exit codes](docs/reference/exit-codes.md), [Configuration](docs/reference/configuration.md), [all reference pages](docs/guide/README.md#pages) |
| Fix a problem | [Troubleshooting](docs/guide/troubleshooting.md) |
| Migrate from v0 | [Migration guide](docs/guide/migration.md), [field mapping](docs/reference/migration.md) |
| See what is planned | [roadmap.yaml](roadmap.yaml) |
| See what changed | [CHANGELOG.md](CHANGELOG.md), [release notes](release-notes/) |
| Read the contract | [docs/v1/](docs/v1/README.md) and the nine specifications under [`docs/specs/`](docs/specs/) |

## Development

v1 is developed with `uv`. From a clone:

```sh
uv sync
uv run pytest -q                              # unit tests
uv run python tools/generate.py --check       # generated data and reference pages
uv run ruff check src tools tests/unit tests/fakes
uv run ruff format --check src tools tests/unit tests/fakes
uv run python -m tools.release.build --check-only
```

All checks run locally; this repository has no hosted CI. Branching is
GitHub Flow with Conventional Commits. Start with
[CONTRIBUTING.md](CONTRIBUTING.md); agents start with
[AGENTS.md](AGENTS.md). The release build is described in
[docs/release-build.md](docs/release-build.md).

## Support and security

- Questions and bugs: [SUPPORT.md](SUPPORT.md) and
  [GitHub Issues](https://github.com/projectious-work/processkit/issues).
  For v1, state the `release` and the `sourceCommit` of
  `processkit version`.
- Vulnerabilities: report privately as [SECURITY.md](SECURITY.md)
  describes. Do not open a public issue.
- Supported lines and the maintenance policy:
  [MAINTENANCE.md](MAINTENANCE.md).
- Community: [Code of Conduct](CODE_OF_CONDUCT.md).

## License and credits

[MIT](LICENSE). Unless a file states otherwise, the project maintainers
intend the MIT License in this repository to apply retroactively to all
historical commits, tags, and release artifacts for this repository.
Third-party runtime dependencies and their licenses:
[docs/dependencies.md](docs/dependencies.md).

Changes are recorded in the [changelog](CHANGELOG.md). Brand and design
system © [projectious.work](https://github.com/projectious-work/brand);
the processkit mark is derived from that system.
