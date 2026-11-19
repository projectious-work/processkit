PAIRS = [
("""happen only by explicit command and are reviewed as ordinary file changes
(PK-PROD-026, C8; owner decision #213 finding 3: fetch, then lock).
""",
"""happen only by explicit command and are reviewed as ordinary file changes
(PK-PROD-026, C8; owner decision #213 finding 3: fetch, then lock).

Version 2 carries the owner decision of 2026-11-14 on issue #220:
standards reach repositories by reviewed pull requests by default, with
MCP as an additional route. Inheritance stays the accumulator and is
otherwise unchanged. It gains what delivery needs from it: a tracking
policy per upstream (`track`), so a repository says which releases it
accepts; a classification of every item as `public` or `internal`, so
internal content never reaches a public repository; the effective
visibility in provenance; and the admission of `processkit deliver` as
the second command that reads upstreams, for its target repositories
only, with its own credentials.
"""),
("""- the item envelope, typed references (including resolving references to
  inherited items through the lock, PK-MODEL-022), and upstream ontology
  extensions — `ontology@v1`;
- the fields and schemas of each kind, including the Standard schema that
  defines `final` and `overrides` — `content-kinds@v1`;
- the location of `processkit.lock`, the `.processkit/` cache, atomic writes,
  and the Git read boundary — `repository-storage@v1`;
- command syntax, `-o json` envelopes, `--dry-run`, exit codes, and the
  offline-read rule for an unfetched upstream — `cli@v1`;
- assembly inputs (the lock is one), caching by lock digest, and generation
  switching when the lock or cache changes — `mcp-context-serving@v1`;
- authenticators, Roles, Bindings, and the shared server —
  `access-control@v1`;
- threat model, untrusted upstream content, configuration layering —
  `security@v1`;""",
"""- the item envelope, typed references (including resolving references to
  inherited items through the lock, PK-MODEL-022), and upstream ontology
  extensions — `ontology@v1`;
- the fields and schemas of each kind, including the Standard schema that
  defines `final` and `overrides` — `content-kinds@v1`;
- the location of `processkit.lock`, the `.processkit/` cache, atomic writes,
  and the Git read boundary — `repository-storage@v2`;
- command syntax, `-o json` envelopes, `--dry-run`, exit codes, and the
  offline-read rule for an unfetched upstream — `cli@v2`;
- assembly inputs (the lock is one), caching by lock digest, generation
  switching when the lock or cache changes, and the selection of what a
  repository consumes (profiles, languages, exclusions) —
  `mcp-context-serving@v2`;
- generated instruction-file blocks and skills, and the use of the
  classification by `allow-internal` — `repository-generation@v1`;
- how `processkit deliver` finds targets, applies `track`, reads upstreams
  through the forge port with its tokens, and guards confidentiality —
  `pull-request-delivery@v1`;
- authenticators, Roles, Bindings, and the shared server —
  `access-control@v1`;
- threat model, untrusted upstream content, configuration layering —
  `security@v2`;"""),
("""- **C8** Two serving modes, read-only: serving never fetches or updates the
  lock; lock changes are reviewed file changes.
""",
"""- **C8** Two serving modes, read-only: serving never fetches or updates the
  lock; lock changes are reviewed file changes.
- **Owner 2026-11-14, #220** Pull-request delivery is the default route;
  inheritance stays the accumulator; every item is classified; a
  violation of confidentiality fails closed. The design is
  `dev-notes/cycles/PK1-P11/spec-architecture.md` (sections 2.2, 3.4,
  4.3; defaults D-12 and D-14).

## Design notes for version 2

- **Tracking policy.** `track` is a key of the downstream repository,
  because the downstream decides what it accepts. The default `minor` for
  a release-tag `ref` and `pin` otherwise keeps every v1 configuration
  valid. Only `processkit deliver` reads it; `fetch` and `lock` ignore it,
  so the lock format is unchanged.
- **Classification is configuration, not an item field.** The providing
  repository classifies its local items in `[downstream]`, next to
  `restricted`. The default `internal` fails closed: a repository that
  says nothing, including every v1 repository, publishes nothing as
  public. Downstream repositories can only tighten (`internal`), never
  widen; an override cannot widen what it overrides. A restricted item is
  always internal, because restriction is stronger than confidentiality.
- **Effective visibility in provenance.** `status.provenance.visibility`
  lets `describe`, MCP, generation, and delivery read one computed value.
  `ontology@v1` `status.schema.json` refers to the provenance schema of
  `inheritance@v1`; results of this version carry `status.provenance` in
  the shape of this version's schema (`interfaces.yaml`,
  `results.provenance.status_schema`).
- **Upstream diagnostics.** A widening entry in an upstream has no effect,
  so it does not make the upstream invalid downstream (PK-INH-066 against
  PK-INH-048).

## Open owner points

Two points are open with the owner and recorded in `interfaces.yaml`
(`open`); this version stays a draft until they are answered:

- OPEN-inheritance-v2-01: the classification may get more than two
  classes. The rules are written over an ordered set of classes, so more
  classes change the value list, the keys, and the schemas, not the
  structure.
- OPEN-inheritance-v2-02: delivery may be triggered from a target registry
  or by a central runner that discovers targets from their
  `processkit.toml`. `track` stays in either model.
"""),
]
