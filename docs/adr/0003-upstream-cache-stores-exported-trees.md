# 3. The upstream cache stores exported trees

Date: 2026-11-11

## Status

Proposed (PK1-P4 plan section 2.1). Awaits the owner's decision.

## Context

`processkit fetch` must keep every locked upstream commit in the local
cache under `.processkit/`, so that reads work offline
(`inheritance@v1` PK-INH-003, `cli@v1` PK-CLI-005). Upstream content is
untrusted (`security@v1` PK-SEC-001, PK-SEC-003). The content digest
must not depend on the Git object format (PK-INH-038).

## Decision

`fetch` copies each needed commit out of Git once: a manifest (path,
type, SHA-256, size per tree entry) and files named by their SHA-256.
Reads never start Git for upstream content. The private bare Git
repository of a fetch run is temporary and is removed after the run.

Layout, internal and not a contract:

```text
.processkit/upstreams/v1/
  blobs/<2 hex>/<62 hex>
  sources/<sha256 of the source string>/
    refs.json
    commits/<commit>.jsonl
  tmp/<random>/
```

A manifest is JSON Lines: one header line, then one line per entry, so
every parsed unit stays inside the parser limits (plan review F-04).

## Alternatives

- A bare Git repository per source in the cache: incremental transfer,
  but every read needs a Git process, and a repository with
  configuration and a hooks directory stays on disk.
- A checked-out working tree per commit: upstream paths, links, and
  `.git` files become filesystem paths; case-insensitive filesystems
  collide.

## Consequences

- No upstream path, link target, or file name is ever a filesystem
  path; a symbolic link is data.
- A commit is visible only after its digest is verified: the manifest
  is written last.
- No incremental transfer, and whole trees are copied although only
  governance files are read. Bounds: 200 000 entries and 2 GiB per
  commit; blobs above 16 MiB are hashed but not stored.
- Deleting `.processkit/` loses nothing; `fetch` rebuilds it.
- A layout change uses a new directory (`v2`) and ignores `v1`.
