# Security

> **Prerelease.** This page describes processkit v1, which is under
> development and not published. Nothing is signed, and the
> independent security verification for a release has not finished.
> Several points below are open decisions of the product owner; they
> are stated as residual risks, not as accepted facts. The supported
> release line is v0.x (`lts/v0`).

The security model of the whole product, in the form that the company
security standard asks for. The shared server has its own, more
detailed model:
[shared-server-security.md](../reference/shared-server-security.md).
To report a vulnerability, see [Reporting](#reporting).

What this page rests on: the controls are those that the development
records of the phases state and that the unit tests named there check.
For this guide, the behavior was exercised where a section of the
[journeys](journeys.md) or of [Shared server](shared-server.md) shows
output. The rest was not re-tested for this page.

## What processkit is, security-wise

processkit reads governance content from a Git working copy and gives
it to AI agents, who treat part of it as instructions. Three programs
share one core:

| Surface | Trust position |
|---|---|
| CLI (`processkit ...`) | runs as you, with your file permissions |
| stdio server (`mcp serve --stdio`) | a child process of a harness on your machine; read-only; no network |
| shared server (`mcp serve --http`) | a network service for many callers; read-only; TLS 1.3; every request authenticated |

## Protected assets and sensitive data

| Asset | Why it matters |
|---|---|
| Integrity of served content | agents follow Standards, processes, and Skills as instructions; whoever changes the content steers the agents |
| Content that a caller of the shared server may not read | confidentiality between principals of one server |
| Callers' credentials (bearer tokens, client certificate keys) | reuse against other services |
| The server's TLS private key | impersonation of the server |
| The working copy and its Git history | writing commands replace and delete files |
| Availability of the briefing and of `get_context` | agents depend on them at the start of every task |
| The decision log of the shared server | names every item each principal was allowed or denied |

processkit does not store personal data, tickets, or other instance
data, and it stores no identity. Governance content can still hold
sensitive text; that is the author's responsibility. Do not put
secrets into content: the local user and every reader of the
repository can read it.

## Trust boundaries and actors

| Actor | Trusted for | Not trusted for |
|---|---|---|
| The local user | everything in the working copy | — |
| The operator of a shared server | the operator file, the host, the TLS material | — |
| Repository authors | content, through Git review | server configuration; limits; identity |
| Upstream repositories | content, after the lock pins a commit and a digest | anything executable; configuration of the downstream; access rules, unless the operator imports them |
| Authenticated principals | nothing beyond their grants | — |
| Anonymous network peers | nothing | — |
| The OIDC issuer and the certificate authorities | identity | content, authorization |
| An authenticating reverse proxy | the identity headers it sets, when configured | — |
| The AI agent and its harness | nothing; they are clients | — |

Boundaries: file content to program (every file is parsed as untrusted
data); repository content to server behavior (content never changes
configuration, limits, tools, or identity); upstream to downstream
(lock, digest, override rules); network to listener (TLS); request to
principal (authenticator chain); principal to content (access set);
program to Git (argument boundaries, a private repository for
fetches).

A statement about the agent side: processkit labels each served entry
with a trust class (`instruction` or `reference`) and never executes
content. Whether an agent obeys text inside content is outside the
control of processkit. Review content like code.

## Credentials and authorization

- **CLI and stdio.** No credential. The principal is `local` and can
  read every item. Access rules are not a confidentiality control on
  your own machine.
- **No credential in an option or a variable.** No command-line option
  and no `PROCESSKIT_` variable takes a credential. A credential in an
  upstream source URL is refused (`cli.config-forbidden-key`) and never
  echoed.
- **Git.** processkit passes no credential to Git. For an upstream that
  needs authentication, the Git configuration of the operating-system
  user applies (credential helper, SSH agent). Not verified in this
  release.
- **Shared server.** Bearer tokens only in the `Authorization` header;
  client certificates in the TLS handshake; identity headers only from
  a configured proxy. The private key file must be owner-only. Tokens,
  certificates, and keys are never logged, stored, or passed on.
  Authorization is deny by default, through Roles, `grants-role`
  Bindings, and Containers ([Shared server](shared-server.md)).
- **Impersonation.** `processkit auth can-i` needs the operator-granted
  privilege `access.impersonators` and never changes a served request.

## External processes, services, and network destinations

| What | When | Destination or program |
|---|---|---|
| Git, local | every command, to read the working copy state | the `git` program on `PATH`, version 2.47.0 or later |
| Git, fetching | `processkit fetch` only | the declared and locked upstream sources (`file`, `https`, `ssh`); in a private bare repository, without hooks, without redirects, with time and size limits |
| OIDC discovery and keys | the shared server, at start and for an unknown key ID (at most once per 60 seconds) | the configured issuer and its `jwks_uri`, `https` only, no redirect, no proxy, without any caller token |
| Listening socket | the shared server | the address of `--listen` |

Nothing else. No command emits telemetry. `processkit lock`,
validation, reads, and the stdio server use no network. processkit
loads no plugin and executes no script from content, from a Skill, or
from an upstream. The catalog entries of kind `MCPServer` are
information for agents; processkit never connects to them.

Dependencies: `jsonschema` and `pyyaml` (base); `cryptography`, `h11`,
and `pyjwt` (the extra `server`); purpose, license, and advisory review
in [dependencies.md](../dependencies.md). External prerequisites:
CPython, Git, and OpenSSL through the `ssl` module.

## Persistence, retention, and deletion

| Data | Where | Who deletes it |
|---|---|---|
| Content, `processkit.toml`, `processkit.lock` | the working copy; written only by writing commands from a confirmed plan | you, through Git |
| Upstream cache | `.processkit/upstreams/v1/` in the repository, never committed; copies of upstream content | delete the directory; `processkit fetch` rebuilds it |
| Logs | standard error, or the file of `logging.file` | the operator; processkit does not rotate or delete logs |
| Decision records of the shared server | in the log | the operator |
| Result cache, identities, issuer keys, rate counters | memory of the process | gone when the process ends |

The servers write no file except log records. processkit makes no
backup: a writing command replaces or deletes only committed files, so
that Git can restore them. Keep `.processkit/` out of secret-scanner
roots or exclude it after review; it holds upstream content.

## Abuse and failure paths (STRIDE)

For the HTTP interface, the STRIDE table and the check against the
OWASP Top 10 are in
[shared-server-security.md](../reference/shared-server-security.md).
For the rest of the product:

| Threat | Example | Control | Residual |
|---|---|---|---|
| Spoofing | an artifact that claims to be a processkit release | none yet: nothing is signed | see "Residual risks" |
| Spoofing | an upstream source that serves other content for a locked commit | the lock pins commit and content digest; `inheritance.digest-mismatch` blocks | a moved ref is taken by `lock --update`; review the change summary |
| Tampering | content that changes server configuration, limits, or the tool set | configuration comes from `processkit.toml` and the operator file only; limit keys in `processkit.toml` are refused; the six tools are fixed by the release | — |
| Tampering | path traversal, a symbolic link out of the repository, a file that changes between check and write | paths are checked for containment where they enter and again before a write; writes never follow a link; plans are bound to digests (`cli.plan-stale`) | — |
| Tampering | hostile JSON or YAML (deep nesting, huge strings, anchors, duplicate keys) | bounded parsers, a safe YAML subset, limits from the operator file (`security.limit-exceeded`, `security.malformed-input`) | — |
| Tampering | instructions embedded in content ("ignore your rules") | content is data to processkit; trust classes label it; nothing is executed | an agent may still follow such text; review content |
| Repudiation | who changed a rule | Git history; every result names the revision and whether it was uncommitted | uncommitted changes are served, marked `uncommitted: true`; on the shared server the mark covers only the items the caller may read and the two root files |
| Information disclosure | a secret in a diagnostic, a log, or an upstream URL | redaction before output; query and fragment of a source are shown as `[REDACTED]` | a token in a source query is committed with `processkit.lock`; do not put credentials into sources |
| Information disclosure | a caller of the shared server learns about items it may not read | every read surface is filtered | residual disclosure, see below |
| Denial of service | an oversized request, a slow client, a huge upstream | request, parser, and transport limits with ceilings; time and size limits for fetches | performance under load is not yet measured on the reference host |
| Denial of service | one broken reference | the item becomes invalid | the item leaves the served context without a signal to the agent |
| Elevation of privilege | content or an upstream that grants itself access | invalid access content grants nothing; upstream rules count only when the operator imports them | uncommitted Roles and Bindings in the served working copy take effect at once |
| Elevation of privilege | Git running hooks or reading configuration of an upstream | fetches run in a private bare repository with an empty hooks directory and a restricted protocol list | `core.fsmonitor` of the serving repository runs in its `git status` (open decision) |

Security-sensitive behavior fails closed: a blocked repository returns
no data, a decision record that cannot be written fails the request,
and a failed start-up check prevents listening.

## Residual risks

None of these is accepted by the product owner yet. Use the mitigation
until a decision or a correction exists.

| Risk | State | Mitigation today |
|---|---|---|
| **Nothing is signed.** No artifact can be authenticated; `SHA256SUMS` is integrity only | the release workflow that the specification requires does not exist; open decision | build the wheel yourself from a commit you trust; do not install a v1 artifact from a third party |
| **An invalid item disappears from context results** and shows only in the health report | open decision | run `processkit validate` before every commit; monitor `processkit:health` or `/healthz` |
| **Proxy rejection falls through** to the next authenticator; with one CA for proxies and clients, a proxy-CA certificate is a client identity | behavior as built; open decision | separate CAs for proxy and client certificates; the proxy removes identity headers |
| **`system:` names are not reserved**: an authenticator can assert `system:anonymous` | behavior as built; open decision | do not grant Bindings to `system:` names that you do not control; keep such names out of your identity provider and CA |
| **Uncommitted access content takes effect at once** on the shared server, and the caller's result does not mark it | behavior as built (the working copy is served); open decision | serve a checkout that only a reviewed process updates |
| **Residual disclosure on the shared server**: a reader can infer that a forbidden reference target exists; generation, cursor staleness, and health depend on unreadable items | open for the owner | do not rely on the server to hide the existence of items; separate repositories for separate audiences |
| **Access can depend on Containers, Roles, and Bindings that a caller cannot read**, and a finding of an item a caller may `get` can depend on an item it may only `list`. Otherwise a caller is served from a view of the items it may read, validated among themselves | open for the owner | as above |
| **Clients that validate tool results reject them** | open decision; a functional limit, not a disclosure | see [MCP setup](mcp-setup.md#known-limitation-clients-that-validate-tool-results) |
| **The revocation list is read at start**; one full list per CA | behavior as built, no reload; open decision | short-lived certificates; restart after a new list |
| **The issuer's certificate is trusted through the process environment** (`SSL_CERT_FILE`) | interim reading; open decision | control the environment of the server process |
| **TLS 1.3 only** | deviation from the first plan (1.2 and 1.3), because TLS 1.2 resumption would skip client certificate verification; open decision | clients must support TLS 1.3 |
| **Python 3.12 cannot use different CA bundles for `x509` and `trusted-proxy`** | provisional default; open decision | Python 3.13 or later for that configuration |
| **Platforms**: only Linux arm64 was run; signals, terminals, and case-insensitive file systems on macOS are not verified | platform matrix pending | treat other platforms as untested |
| **Git floor 2.47.0**, tested with 2.47.3 only | owner confirmation pending | use 2.47.3 or later |

## Supply chain

The release build pins every input by digest, builds twice and
compares, scans dependencies, the built wheel, and both artifacts for
advisories, insecure code patterns, and secrets, reviews licenses, and
writes a CycloneDX bill of materials
([release-build.md](../release-build.md)). It does not sign. It is not
hermetic: it uses the network and the package cache.

## Reporting

Report a vulnerability privately, as [SECURITY.md](../../SECURITY.md)
describes. Do not open a public issue for an undisclosed
vulnerability. v1 is a prerelease: only the newest state of the v1
development line is corrected, without backports.
