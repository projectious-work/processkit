# processkit v1 guide

> **Prerelease.** This guide describes processkit v1 on the
> `1.0.0-beta.1` development line. Nothing of v1 is published, signed,
> or supported. The supported release line is v0.x on the branch
> `lts/v0`; see the [repository README](../../README.md).

processkit v1 is a provider-neutral context framework. An organization
writes its governance content (standards, skills, process
specifications, MCP server entries, decision records) as files in Git
repositories. processkit validates the content, composes it across
inheritance levels, and serves the part that applies to a task to AI
agents over the Model Context Protocol (MCP).

## Pages

| Kind | Page | Use it to |
|---|---|---|
| Tutorial | [Install](install.md) | build and install the prerelease and check its version |
| Tutorial | [Quick start](quick-start.md) | go from an empty Git repository to a validated Standard served over stdio |
| Explanation | [Concepts](concepts.md) | learn the model: items, kinds, levels, applicability, inheritance, access |
| How-to | [Journeys](journeys.md) | run the seven release journeys as tasks, with observed output |
| How-to | [Authoring](authoring.md) | write and validate content, by template and by hand |
| How-to | [MCP setup](mcp-setup.md) | register the stdio server in a harness |
| How-to | [Shared server](shared-server.md) | run one server for many callers with TLS and access control |
| How-to | [Migration from v0](migration.md) | convert v0 content with `processkit migrate --from v0` |
| Explanation | [Security](security.md) | read the security model and the residual risks |
| How-to | [Troubleshooting](troubleshooting.md) | go from a symptom or a diagnostic code to a fix |

Reference pages are generated from the release data and checked for
drift (`uv run python tools/generate.py --check`). They are normative
for names and values; this guide explains and shows.

| Reference | Content |
|---|---|
| [Commands](../reference/cli.md) | every command, operand, and option |
| [Exit codes](../reference/exit-codes.md) | exit code per diagnostic category |
| [Diagnostics](../reference/diagnostics.md) | every diagnostic code |
| [Configuration](../reference/configuration.md) | every key of `processkit.toml` and of the operator file |
| [Kinds](../reference/kinds.md) | type names, locations, templates |
| [Ontology](../reference/ontology.md) | the 90 concepts and the relation types |
| [MCP server](../reference/mcp-server.md), [MCP tools](../reference/mcp-tools.md) | protocol behavior and the six tools |
| [Inheritance](../reference/inheritance.md) | lock, cache, digests, Git use |
| [Shared server](../reference/shared-server.md), [its security model](../reference/shared-server-security.md) | operator keys, paths, rejections, threat model |
| [Migration](../reference/migration.md) | the v0 field mapping |
| [Process example](../reference/process-example.md) | the worked ProcessSpecification of the specification |

A complete governing repository to read and copy:
[`examples/ticket-handling/`](../../examples/ticket-handling/README.md).

## For AI agents and tools

This guide and the generated reference are the canonical Markdown
product documentation of the v1 prerelease. They are plain Markdown
without front matter and can be read from a clone.

Known gaps against the company standard for AI-agent accessibility,
stated here because the standard asks for it:

- There is no `/llms.txt` for v1. The standard places it at the root
  of the published documentation site. That site describes the v0 line
  and the ended alpha line; v1 is not released, and the standard
  forbids AI-facing material that presents unreleased features as
  available. Adding v1 to the site is an open owner decision.
- There is no read-only MCP resource server for the product
  documentation. (`processkit mcp serve` serves the governance content
  of a repository, not this documentation.)

## How this guide was verified

The commands and outputs of this guide were run for this guide,
except where a page says otherwise: a part marked "not verified in
this release", "not provoked for this guide", or "from the reference"
was not exercised, and the list below names those parts. The setup
commands of journey 4, the rows on `access.no-authenticator`,
`cli.option-not-applicable`, and `git-version`, and the Role listing
in the authoring page were run later, from the source tree of the
candidate branch (`uv run python -m processkit`), not from the wheel.
The program was the wheel `processkit-1.0.0b1.dev0-py3-none-any.whl`,
built by the [release build](../release-build.md) from commit
`7c54ca34` and installed with `uv tool install`. Each journey ran in a
new temporary Git repository.

| Item | Value |
|---|---|
| Platform | Linux arm64 (aarch64), Debian 13, in a development container |
| CPython | 3.12.11 (base install), 3.13.5 and 3.12.11 (with the extra `server`) |
| Git | 2.47.3 |
| uv | 0.7.22 |
| OpenSSL (certificates of journey 6) | 3.5.7 |

In the output, the path of the scratch directory is shortened (for
example to `~/demo` or `/srv/git`), and long lines are cut where the
page says so. Commit IDs, digests, and times are the ones of the run;
yours differ. Message texts can change between prereleases; the
diagnostic codes are the contract.

Not verified in this release, and marked so on the pages:

- macOS, and Linux on x86_64;
- CPython 3.14 for this guide (the release build installs the wheel on
  3.14; the journeys were not repeated there);
- upstream sources over `https` and `ssh`, and an authenticated source;
- a real OpenID Connect identity provider (journey 6 used a local test
  issuer from the unit-test fixtures);
- a session of an AI harness that calls the tools (Claude Code and
  Codex were only registered; see [MCP setup](mcp-setup.md));
- signature verification: nothing is signed yet.

The tests in `tests/unit/docs/` run the commands of the quick start and
of journeys 1, 2, 3, 5, and 7 from the source tree and check the quoted
codes and key lines. That is source-tree evidence; it does not replace
a run from the release artifacts.
