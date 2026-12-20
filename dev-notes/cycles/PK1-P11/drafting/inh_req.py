PAIRS = [
("""one effective set of items with explicit overrides, final items and rules,
declared winners between upstreams, and provenance on every served item,
reviewing upstream changes, and the rule that upstream access rules grant
nothing downstream unless imported. It does not define the item envelope and
reference resolution (`ontology@v1`), the fields of each content kind
(`content-kinds@v1`), file locations and the local cache
(`repository-storage@v1`), command syntax, exit codes, and result envelopes
(`cli@v1`), context assembly and caching (`mcp-context-serving@v1`), or
authenticators, Roles, and Bindings (`access-control@v1`).""",
"""one effective set of items with explicit overrides, final items and rules,
declared winners between upstreams, and provenance on every served item,
reviewing upstream changes, the rule that upstream access rules grant
nothing downstream unless imported, the tracking policy of each upstream,
and the classification of every item as `public` or `internal`. It does not
define the item envelope and reference resolution (`ontology@v1`), the
fields of each content kind (`content-kinds@v1`), file locations and the
local cache (`repository-storage@v2`), command syntax, exit codes, and
result envelopes (`cli@v2`), context assembly, caching, and the selection
of what a repository consumes (`mcp-context-serving@v2`), authenticators,
Roles, and Bindings (`access-control@v1`), generated repository files
(`repository-generation@v1`), or how `processkit deliver` applies the
tracking policy and the classification (`pull-request-delivery@v1`)."""),
("""  stored in the local cache, and shall write `processkit.lock`. processkit
  shall serve inherited content only from locked commits.
  <!-- changed by owner decision: #213 finding 3 (2026-11-08) — lock reads
       only the local cache; see cli@v1 PK-CLI-044 -->""",
"""  stored in the local cache, and shall write `processkit.lock`. When
  `processkit deliver` computes the lock of a target repository
  (`pull-request-delivery@v1`), processkit shall resolve it by the same
  rules (PK-INH-035 to PK-INH-038 and PK-INH-040 to PK-INH-043) from the
  upstream data that `processkit deliver` has read for that target.
  processkit shall serve inherited content only from locked commits.
  <!-- changed by owner decision: #213 finding 3 (2026-11-08) — lock reads
       only the local cache; see cli@v1 PK-CLI-044 -->
  <!-- changed in v2: owner 2026-11-14 #220 (deliver computes target
       locks) -->"""),
("""- **PK-INH-003:** processkit shall fetch upstream content only through the
  explicit command `processkit fetch`. Serving and validation shall not
  access the network.""",
"""- **PK-INH-003:** processkit shall read upstream content from an upstream
  source only in the explicit command `processkit fetch` and, for the
  target repositories of a delivery only, in the explicit command
  `processkit deliver` (`pull-request-delivery@v1`). Serving, validation,
  and `processkit lock` shall not access the network.
  <!-- changed in v2: owner 2026-11-14 #220 (deliver reads upstreams) -->"""),
("""- **PK-INH-034:** processkit shall not read, store, log, or pass a
  credential value for an upstream source. Where a source requires
  authentication, `processkit fetch` shall rely only on the Git credential
  mechanisms configured for the operating-system user who runs it, such as
  a Git credential helper or an SSH agent. A source that needs no
  authentication shall work without any credential configuration.
  <!-- agent proposal: OPEN-inheritance-13 -->""",
"""- **PK-INH-034:** When `processkit fetch` reads an upstream source,
  processkit shall not read, store, log, or pass a credential value for
  that source. Where a source requires authentication, `processkit fetch`
  shall rely only on the Git credential mechanisms configured for the
  operating-system user who runs it, such as a Git credential helper or an
  SSH agent. A source that needs no authentication shall work without any
  credential configuration. When `processkit deliver` reads an upstream
  for a target repository, processkit shall authenticate only with the
  credentials that `pull-request-delivery@v1` defines, shall not use the
  Git credential mechanisms of the operating-system user, and shall not
  log a credential value.
  <!-- agent proposal: OPEN-inheritance-13 -->
  <!-- changed in v2: owner 2026-11-14 #220 (scope: fetch; deliver uses
       the credentials of pull-request-delivery@v1) -->"""),
("""  shape of `schemas/lock.schema.json`, with the serialization of
  `repository-storage@v1` PK-STORE-049. The lock shall have one entry for""",
"""  shape of `schemas/lock.schema.json`, with the serialization of
  `repository-storage@v2` PK-STORE-049. The lock shall have one entry for"""),
("""  <!-- agent proposal: OPEN-inheritance-01 -->
- **PK-INH-041:**""",
"""  <!-- agent proposal: OPEN-inheritance-01; changed in v2: citation of
       repository-storage@v2 -->
- **PK-INH-041:**"""),
("""- **PK-INH-044:** `processkit lock` shall write the lock only through the
  plan and confirmation rules of `cli@v1` (PK-CLI-004, PK-CLI-014) and the
  write precondition of `repository-storage@v1` (PK-STORE-056).
  processkit shall not ask for any additional confirmation. If the lock
  would not change, then the plan shall be empty and processkit shall not
  write the file.
  <!-- agent proposal: OPEN-inheritance-05 -->""",
"""- **PK-INH-044:** `processkit lock` shall write the lock only through the
  plan and confirmation rules of `cli@v2` (PK-CLI-004, PK-CLI-014) and the
  write precondition of `repository-storage@v2` (PK-STORE-056).
  processkit shall not ask for any additional confirmation. If the lock
  would not change, then the plan shall be empty and processkit shall not
  write the file.
  <!-- agent proposal: OPEN-inheritance-05; changed in v2: citations of
       cli@v2 and repository-storage@v2 -->"""),
("""  (`errors`), in the diagnostic shape of `cli@v1`.
  <!-- agent proposal: OPEN-inheritance-07 -->""",
"""  (`errors`), in the diagnostic shape of `cli@v2`.
  <!-- agent proposal: OPEN-inheritance-07; changed in v2: citation of
       cli@v2 -->"""),
("""  override applied on the way in the order applied, and `restricted` with
  `restrictedBy`.
  A location shall name""",
"""  override applied on the way in the order applied, `restricted` with
  `restrictedBy`, and `visibility`, the item's effective visibility
  (PK-INH-065).
  A location shall name"""),
("""  the `provenance.origin` of the reference target.
  <!-- agent proposal: OPEN-inheritance-06 -->""",
"""  the `provenance.origin` of the reference target.
  <!-- agent proposal: OPEN-inheritance-06; changed in v2: owner
       2026-11-14 #220 (member visibility) -->"""),
]
