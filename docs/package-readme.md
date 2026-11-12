# processkit

processkit is a provider-neutral context framework. An organization
writes its governance content (standards, skills, process
specifications, MCP server entries) as versioned files in Git
repositories; processkit validates that content against a published
ontology and schemas, composes it across inheritance levels, and serves
the applicable context to AI agents over the Model Context Protocol
(MCP).

**Status: prerelease.** This is the v1 beta line (`1.0.0b1`). The
supported line is v0.x; see the project repository for its
documentation and for the support statement.

processkit ships the ontology, schemas, templates, validation,
composition, and serving. It ships no organization's governance
content.

## What the package contains

- The command `processkit`: `init`, `create`, `apply`, `validate`,
  `format`, `get`, `get context`, `describe`, `explain`,
  `api-resources`, `lock`, `fetch`, `auth whoami`, `auth can-i`,
  `migrate`, `mcp serve`, `config view`, and `version`, with
  machine-readable results (`-o json`).
- An MCP server over stdio (`processkit mcp serve --stdio`) and, with
  the optional extra `server`, a shared server over HTTPS with OIDC and
  X.509 client authentication (`processkit mcp serve --http`).
- The release-owned data: ontology registry, JSON Schemas, templates,
  and diagnostics catalog.

## Requirements

- CPython 3.12 or later, on Linux or macOS. No release artifact is
  built or tested for Windows.
- Git 2.47.0 or later on `PATH`.
- OpenSSL through the standard-library `ssl` module (shared server).

## Install

Verify the release artifact before you install it. The release notes
of each version state the verification command and the signing
identity; a checksum from the download location is not authentication.

```sh
uv tool install processkit              # CLI and stdio server
uv tool install 'processkit[server]'    # with the shared server
processkit version -o json
```

`processkit version -o json` reports the release, the Git commit the
artifact was built from (`sourceCommit`), and the contract versions.

## Documentation and source

- Source, documentation, and issues:
  <https://github.com/projectious-work/processkit>
- Security policy and private vulnerability reporting: `SECURITY.md`
  in the source repository.
- License: MIT.
