# Security Policy

## Supported versions

| Line | Status | Security fixes |
|------|--------|----------------|
| `v0.x` (branch `lts/v0`) | Released, supported, default | Yes, on the current minor line |
| v1 (`1.0.0-beta.1` development) | Prerelease under development; nothing is published | Corrections land on the newest state of the development line only; no backports, no advisories for unpublished code |
| v1 alpha (`v1.0.0-alpha.1` to `alpha.5`) | Ended | No |

v0.x stays the supported line until v1.0.0 is released. processkit is
pre-1.0 on the v0 line: breaking changes land in minor releases and are
called out in [`CHANGELOG.md`](CHANGELOG.md). Pin an exact version and
read the release notes before upgrading.

No v1 artifact is published or signed. Do not install a v1 artifact
that you did not build yourself from a commit you trust.

## Reporting a vulnerability

For anything that could affect someone who has installed processkit,
please report privately. **Do not open a public issue for an
undisclosed vulnerability.**

**Use GitHub's private reporting:**
[Report a vulnerability](https://github.com/projectious-work/processkit/security/advisories/new)

Or email **info@projectious.work**.

Please include:

- What the weakness is and where: file, command, tool name, or server
  path.
- How it could be exploited, concretely, with the smallest input that
  shows it.
- The version line and the exact version. For v0: the release tag. For
  v1: the `release` and the `sourceCommit` that `processkit version`
  prints.
- The operating system, the Python version, and, if relevant, the
  harness or the MCP client.
- Whether you are willing to be credited.

Do not send real credentials, tokens, private keys, or personal data.
Replace them with placeholders; use synthetic content to reproduce. If
a secret was exposed while you found the problem, say so without
quoting it, and rotate it.

For everything else (a hardening idea, a suspicious pattern you are not
sure about, a documentation gap that could mislead someone) a public
issue is fine and usually more useful, because the reasoning gets
shared.

## What to expect

This is a small project, so response times are best-effort rather than
contractual. You can expect an acknowledgement within a week. If a
report is valid, the fix and the disclosure timeline are agreed with
you before anything is published (coordinated disclosure). Published
vulnerable tags are never moved; corrected versions are released
normally. Every security defect gets a permanent regression test.

## Affected surfaces

### v0.x

processkit v0 is a content and runtime layer that agents read and
write through MCP tools. It ships schemas, skills, package tiers, and
MCP servers.

- **The v0 MCP servers run with whatever privileges your agent harness
  gives them.** They read and write files under `context/` in the
  project that installed them. They do not sandbox themselves.
- processkit v0 does not call model-provider APIs, does not store
  credentials, and does not open network listeners unless you
  explicitly start the gateway in HTTP mode, in which case it binds
  where you tell it to. Binding it to a non-loopback address exposes
  every processkit tool to anything that can reach that port; **the v0
  HTTP gateway has no authentication layer.**

### v1 (prerelease)

processkit v1 reads governance content from a Git working copy and
serves it read-only. Its security model, with trust boundaries,
credentials, network destinations, and residual risks, is in
[docs/guide/security.md](docs/guide/security.md); the model of the
shared server is in
[docs/reference/shared-server-security.md](docs/reference/shared-server-security.md).

In scope for reports on the v1 line:

- the command-line program: path handling, writes outside the planned
  files, parsing of untrusted content, secrets in output or logs;
- inheritance: handling of upstream repositories, the lock, the cache,
  and the use of Git;
- the MCP server over stdio: anything that makes it write, reach the
  network, or execute content;
- the shared server (`processkit mcp serve --http`): authentication,
  authorization, disclosure between principals, transport handling;
- the migration command: loss or corruption of content;
- the release build tooling under `tools/release`.

Known and documented, so not new findings (reports with a new impact
are still welcome): the open points listed under "Residual risks" in
[docs/guide/security.md](docs/guide/security.md#residual-risks), among
them that nothing is signed, that a proxy rejection falls through to
the next authenticator, and that `system:` principal names are not
reserved.

### v1 alpha (ended)

The alpha line shipped a standalone installer that writes into a
target repository. It is not maintained. Its threat model stays
published for reference at
<https://projectious-work.github.io/processkit/v1.x/docs/installer/threat-model/>.

## Out of scope

- Findings that require an already-compromised host or harness.
- v0: the absence of authentication on the HTTP gateway. That is
  documented behaviour: bind it to loopback, or put your own
  authentication in front.
- v1: that the local user can read every item through the CLI and the
  stdio server. Access rules apply to callers of the shared server
  only.
- That an AI agent follows text inside governance content. processkit
  labels content and executes none of it; review content like code.
- Vulnerabilities in agent harnesses, model providers, identity
  providers, Git, or aibox. Report those to their maintainers.
