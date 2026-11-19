PAIRS = [
("""slug: inheritance
version: 1
""", """slug: inheritance
version: 2
"""),
("""# former open items (see overview.md, "Resolved open items"). Contracts of
# other specifications are referenced, not restated: the result envelope,
# diagnostic shape, exit codes, plans, and confirmation (cli@v1); JSON
# serialization (PK-STORE-049), the write precondition (PK-STORE-056), and
# the local cache (repository-storage@v1); item status (ontology@v1).""",
"""# former open items (see overview.md, "Resolved open items"). Entries
# marked `basis: owner decision 2026-11-14 #220` carry issue #220 as
# designed in dev-notes/cycles/PK1-P11/spec-architecture.md. Contracts of
# other specifications are referenced, not restated: the result envelope,
# diagnostic shape, exit codes, plans, and confirmation (cli@v2); JSON
# serialization (PK-STORE-049), the write precondition (PK-STORE-056), and
# the local cache (repository-storage@v2); item status (ontology@v1, with
# status.provenance in the shape of this version's
# schemas/provenance.schema.json); how deliver applies tracking and
# classification (pull-request-delivery@v1)."""),
("""  layer: project configuration (cli@v1)""", """  layer: project configuration (cli@v2)"""),
("""  invalid_value: cli.config-invalid-value (category validation; cli@v1)""",
 """  invalid_value: cli.config-invalid-value (category validation; cli@v2)"""),
("""        meaning: Git ref to resolve
        examples: [v3.2.0, main, refs/heads/release, a full commit ID]
    example: |
      [[upstream]]
      name = "company"
      source = "https://git.example.com/company/standards.git"
      ref = "v3.2.0"

      [[upstream]]
      name = "platform"
      source = "https://git.example.com/platform/standards.git"
      ref = "main"
    basis: agent-proposal (name pattern, uniqueness, source forms)
    requirements: [PK-INH-001, PK-INH-032, PK-INH-033, PK-PROD-009]""",
"""        meaning: Git ref to resolve
        examples: [v3.2.0, main, refs/heads/release, a full commit ID]
      - name: track
        required: false
        type: string
        values: [major, minor, patch, pin]
        default: minor when ref is a release tag (tracking.release_tag),
          else pin
        meaning: which releases of the upstream processkit deliver may
          offer this repository (tracking.admits)
        invalid: inheritance.track-ref-invalid when given, not pin, and ref
          is not a release tag
        requirements: [PK-INH-063]
    example: |
      [[upstream]]
      name = "company"
      source = "https://git.example.com/company/standards.git"
      ref = "v3.2.0"
      track = "minor"

      [[upstream]]
      name = "platform"
      source = "https://git.example.com/platform/standards.git"
      ref = "main"
    basis: agent-proposal (name pattern, uniqueness, source forms); owner
      decision 2026-11-14 #220 (track)
    requirements: [PK-INH-001, PK-INH-032, PK-INH-033, PK-INH-063,
                   PK-PROD-009]"""),
("""  downstream_table:
    toml: "[downstream]"
    keys:
      - name: restricted
        type: list of typed names
        default: []
        meaning: local items of this repository that every downstream
          repository serves only under PK-INH-031
        unknown_item: inheritance.restricted-unknown-item (warning)
    example: |
      [downstream]
      restricted = ["Standard/incident-runbook"]
    basis: agent-proposal
    requirements: [PK-INH-031, PK-INH-061]""",
"""  downstream_table:
    toml: "[downstream]"
    keys:
      - name: visibility
        type: string
        values: [public, internal]
        default: internal
        meaning: classification of every local item that no list below
          classifies otherwise (classification.local)
        requirements: [PK-INH-064]
      - name: public
        type: list of typed names
        default: []
        meaning: local items classified public while visibility is
          internal; no effect while visibility is public
        widening: inheritance.visibility-widened (validation) when it names
          an inherited item without a local override, a local override of
          an internal item, or a restricted item; that entry has no effect
        unknown_item: inheritance.visibility-unknown-item (warning)
        requirements: [PK-INH-064, PK-INH-066]
      - name: internal
        type: list of typed names
        default: []
        meaning: items classified internal; may name local and inherited
          items (tightening only)
        unknown_item: inheritance.visibility-unknown-item (warning)
        requirements: [PK-INH-064, PK-INH-065, PK-INH-066]
      - name: restricted
        type: list of typed names
        default: []
        meaning: local items of this repository that every downstream
          repository serves only under PK-INH-031; always internal
        unknown_item: inheritance.restricted-unknown-item (warning)
        requirements: [PK-INH-031, PK-INH-061, PK-INH-064]
    typed_name: "<kind>/<name> (root Container) or <kind>/<namespace>/<name>"
    example: |
      [downstream]
      visibility = "public"
      internal = ["Standard/incident-runbook-draft"]
      restricted = ["Standard/incident-runbook"]
    basis: agent-proposal (restricted); owner decision 2026-11-14 #220
      (visibility, public, internal)
    requirements: [PK-INH-031, PK-INH-061, PK-INH-064, PK-INH-065,
                   PK-INH-066]"""),
("""  layer: operator configuration (outside the repository; cli@v1
      PK-CONFIG-004)""", """  layer: operator configuration (outside the repository; cli@v2
      PK-CONFIG-004)"""),
("""    in_project_configuration: not accepted (unknown key, cli@v1
      PK-CONFIG-001)""", """    in_project_configuration: not accepted (unknown key, cli@v2
      PK-CONFIG-001)"""),
("""    location: repository root (repository-storage@v1)
    committed: true
    schema: schemas/lock.schema.json
    format: JSON with the serialization of repository-storage@v1
      PK-STORE-049 (sorted keys, two-space indent, one LF at the end)""",
"""    location: repository root (repository-storage@v2)
    committed: true
    schema: schemas/lock.schema.json (unchanged from inheritance@v1)
    format: JSON with the serialization of repository-storage@v2
      PK-STORE-049 (sorted keys, two-space indent, one LF at the end)"""),
("""    format_version_report: processkit version -o json reports the
      apiVersion value as lockFormatVersion (cli@v1 PK-OUT-010)""",
"""    format_version_report: processkit version -o json reports the
      apiVersion value as lockFormatVersion (cli@v2 PK-OUT-010); the lock
      format is unchanged in this version"""),
("""    written_by: [processkit lock, processkit lock --update]
    write_rules: plan and confirmation of cli@v1 (PK-CLI-004, PK-CLI-014);
      precondition repository-storage@v1 PK-STORE-056; an unchanged lock is
      not written (empty plan)
    never_written_by: [serving (stdio or shared server), validate, fetch,
      every read command]""",
"""    written_by: [processkit lock, processkit lock --update]
    write_rules: plan and confirmation of cli@v2 (PK-CLI-004, PK-CLI-014);
      precondition repository-storage@v2 PK-STORE-056; an unchanged lock is
      not written (empty plan)
    never_written_by: [serving (stdio or shared server), validate, fetch,
      deliver (in the selected root), every read command]
    target_locks: processkit deliver computes a target repository's lock by
      the same rules from the upstream data it read for that target and
      proposes it in a pull request (pull-request-delivery@v1); it never
      writes the selected root's processkit.lock"""),
("""      of the latest fetch, and the digest computed for each stored commit
      (repository-storage@v1; internal layout not a contract)""",
"""      of the latest fetch, and the digest computed for each stored commit
      (repository-storage@v2; internal layout not a contract)"""),
("""  when: only during processkit fetch, at the source
  basis: agent-proposal
  requirements: [PK-INH-035, PK-INH-036]""",
"""  when: during processkit fetch, at the source; and during processkit
    deliver, for a target's upstreams, through the forge port
    (pull-request-delivery@v1)
  basis: agent-proposal
  requirements: [PK-INH-002, PK-INH-035, PK-INH-036]"""),
("""  independent_of: Git object format (SHA-1 or SHA-256), file modification
    times, the local cache layout
  verified: when fetch stores a commit for which a lock names a digest
    (mismatch - inheritance.digest-mismatch, commit not kept); a cached
    commit is used only for a lock entry whose digest equals the digest
    computed when it was stored""",
"""  independent_of: Git object format (SHA-1 or SHA-256), file modification
    times, the local cache layout, and whether the tree was read with Git
    (fetch) or through the forge port (deliver)
  verified: when fetch stores a commit for which a lock names a digest
    (mismatch - inheritance.digest-mismatch, commit not kept); a cached
    commit is used only for a lock entry whose digest equals the digest
    computed when it was stored; deliver verifies every commit it reads for
    a target against the digest that a lock names for it, by the same rule"""),
("""  # Syntax, global options, -o, --dry-run, --yes, exit codes, plans,
  # and confirmation are those of cli@v1 (style B, owner decision""",
"""  # Syntax, global options, -o, --dry-run, --yes, exit codes, plans,
  # and confirmation are those of cli@v2 (style B, owner decision"""),
("""    network: yes; with the shared server the only network use
      (security@v1 PK-SEC-005)""",
"""    network: yes; with the shared server and processkit deliver the only
      network use (security@v2 PK-SEC-005)"""),
("""    writes: local cache only; plan.changes is empty (cli@v1)""",
"""    writes: local cache only; plan.changes is empty (cli@v2)"""),
("""    credentials: none read, stored, logged, or passed by processkit; Git
      credential mechanisms of the operating-system user (credential
      helper, SSH agent) apply where a source needs authentication
    basis: owner decision (#213 finding 3) for the effect; agent-proposal
      for data, failure handling, and credentials""",
"""    credentials: none read, stored, logged, or passed by processkit; Git
      credential mechanisms of the operating-system user (credential
      helper, SSH agent) apply where a source needs authentication
    track: ignored (PK-INH-063)
    basis: owner decision (#213 finding 3) for the effect; agent-proposal
      for data, failure handling, and credentials"""),
("""    network: none; resolves only from the local cache (cli@v1 PK-CLI-044)""",
"""    network: none; resolves only from the local cache (cli@v2 PK-CLI-044)"""),
("""    missing_fetched_data: cli.upstream-not-fetched (environment; cli@v1
      PK-CLI-044); the lock is not written""",
"""    missing_fetched_data: cli.upstream-not-fetched (environment; cli@v2
      PK-CLI-044); the lock is not written"""),
("""    confirmation: cli@v1 PK-CLI-014 (when processkit.lock exists and
      changes); no additional confirmation
    precondition: repository-storage@v1 PK-STORE-056 for processkit.lock
    git_side_effects: none""",
"""    confirmation: cli@v2 PK-CLI-014 (when processkit.lock exists and
      changes); no additional confirmation
    precondition: repository-storage@v2 PK-STORE-056 for processkit.lock
    git_side_effects: none
    track: ignored (PK-INH-063)"""),
("""    upstream_without_update: usage error, cli.unexpected-argument (cli@v1)""",
"""    upstream_without_update: usage error, cli.unexpected-argument (cli@v2)"""),
("""    check: with --dry-run (client or server, cli@v1) the four lists are""",
"""    check: with --dry-run (client or server, cli@v2) the four lists are"""),
("""      - upstream resolution error -> inheritance.upstream-invalid
    requirements: [PK-INH-003, PK-INH-011, PK-INH-012, PK-INH-013,
                   PK-INH-014, PK-INH-016, PK-INH-045, PK-INH-048,
                   PK-INH-049, PK-INH-050, PK-INH-051, PK-INH-052,
                   PK-INH-053]""",
"""      - upstream resolution error -> inheritance.upstream-invalid
      - track given, not pin, ref not a release tag ->
        inheritance.track-ref-invalid
      - "[downstream] public widens an item ->
        inheritance.visibility-widened"
      - "[downstream] public or internal names no item ->
        inheritance.visibility-unknown-item (warning)"
    selection: validation checks every item of the effective item set,
      whatever the selection of mcp-context-serving@v2 excludes
    requirements: [PK-INH-003, PK-INH-011, PK-INH-012, PK-INH-013,
                   PK-INH-014, PK-INH-016, PK-INH-045, PK-INH-048,
                   PK-INH-049, PK-INH-050, PK-INH-051, PK-INH-052,
                   PK-INH-053, PK-INH-063, PK-INH-066]"""),
("""    reports: [provenance, overrides, applicability basis, validation status]
    provenance_and_overrides: status.provenance
      (schemas/provenance.schema.json)
    applicability_basis: mcp-context-serving@v1""",
"""    reports: [provenance, overrides, visibility, applicability basis,
      validation status]
    provenance_and_overrides: status.provenance
      (schemas/provenance.schema.json)
    visibility: status.provenance.visibility (classification.effective)
    applicability_basis: mcp-context-serving@v2"""),
("""      upstream, name, version, reason, effect, and stale flag
    requirements: [PK-INH-015, PK-INH-055, PK-PROD-009]""",
"""      upstream, name, version, reason, effect, and stale flag, and
      status.provenance.visibility is public or internal
    requirements: [PK-INH-015, PK-INH-055, PK-INH-065, PK-PROD-009]"""),
("""  network_for_upstreams: none
  source_of_inherited_content: locked commits in the local cache only
  lock_updates: never""",
"""  network_for_upstreams: none
  source_of_inherited_content: locked commits in the local cache only
  lock_updates: never
  classification: affects no access decision and no served member other
    than status.provenance.visibility (PK-INH-065)"""),
("""  requirements: [PK-INH-002, PK-INH-003, PK-INH-021]

fields:""",
"""  requirements: [PK-INH-002, PK-INH-003, PK-INH-021, PK-INH-065]

delivery_reads:
  # How processkit deliver reads upstreams for a target repository. The
  # forge port, tokens, read rule, and per-target behaviour are owned by
  # pull-request-delivery@v1; the rules below are this specification's.
  commands: [processkit deliver]
  scope: the upstreams of each target repository; never the local cache or
    a file of the selected root
  resolution: ref_resolution, content_digest, and the lock rules of
    PK-INH-040 to PK-INH-043, applied to the target's processkit.toml and
    processkit.lock as fetch, then lock --update <upstream>, would apply
    them in a clean working copy of the target
  credentials: only those of pull-request-delivery@v1; no Git credential
    mechanism of the operating-system user; never logged
  basis: owner decision 2026-11-14 #220
  requirements: [PK-INH-002, PK-INH-003, PK-INH-034]

tracking:
  key: "[[upstream]] track"
  release_tag: "^v(0|[1-9][0-9]*)\\\\.(0|[1-9][0-9]*)\\\\.(0|[1-9][0-9]*)$"
  release_tag_notes: the ref value as written in processkit.toml; a value
    with a prerelease or build suffix, or a full reference name such as
    refs/tags/v1.2.3, is not a release tag
  default: minor when ref is a release tag, else pin
  precedence: "for release tags L = vA.B.C and R = vX.Y.Z, compare (A, B, C)
    with (X, Y, Z) as integer tuples; there is no special rule for major
    version 0"
  admits:
    # R is admitted for an upstream whose ref is the release tag L.
    # Whether R is newer than L is decided by pull-request-delivery@v1.
    major: every release tag R
    minor: R with X = A
    patch: R with X = A and Y = B
    pin: no release tag
  ref_not_release_tag: only pin is valid; the absent default is pin
  invalid: inheritance.track-ref-invalid (error in processkit validate;
    warning in every other command that reads the selected root's
    declaration)
  ignored_by: [processkit fetch, processkit lock, serving, item validation]
  applied_by: processkit deliver (pull-request-delivery@v1)
  check: "track = \\"minor\\" with ref = \\"main\\" fails validate; an absent
    track with ref = \\"main\\" is valid and means pin; an absent track with
    ref = \\"v2.4.0\\" means minor"
  basis: owner decision 2026-11-14 #220
  requirements: [PK-INH-063]

classification:
  values: [public, internal]
  order: internal is more restrictive than public
  local:
    # Classification of a local item of repository R (PK-INH-064), read
    # from R's processkit.toml at the commit whose items are resolved.
    - "internal when [downstream] restricted or [downstream] internal
      names it"
    - "else public when [downstream] visibility is \\"public\\" or
      [downstream] public names it"
    - else internal (the default visibility is internal)
  effective:
    # Effective visibility in repository R (PK-INH-065).
    local_item: its classification
    inherited_item: the providing upstream's effective visibility at its
      locked commit; internal when R's [downstream] internal names it
    local_override: the more restrictive of the overridden item's effective
      visibility and the overriding item's classification
    identical_candidates: the most restrictive of the candidates
    winner: that of the winning candidate
    restricted: provenance.restricted true implies internal
    tightening_only: no repository can make an item public that an
      upstream classifies internal
  reported_as: status.provenance.visibility (schemas/provenance.schema.json)
  not_an_item_field: true
  no_access_effect: access decisions, the effective item set, and serving
    are unchanged by the classification
  used_by: [repository-generation@v1 (allow-internal),
    pull-request-delivery@v1 (confidentiality guard)]
  diagnostics:
    widened: inheritance.visibility-widened (validation; the entry has no
      effect)
    unknown: inheritance.visibility-unknown-item (warning)
    in_upstreams: neither code makes an upstream invalid (PK-INH-048 does
      not apply)
  check: describe in a project inheriting from company (visibility public,
    one item internal) through platform (visibility internal, internal
    naming one company item) reports public only for company items that
    neither marks internal and that platform does not override
  basis: owner decision 2026-11-14 #220
  requirements: [PK-INH-055, PK-INH-064, PK-INH-065, PK-INH-066]

fields:"""),
("""      restrictedBy: lock entry name of the marking repository (present only
        when restricted is true)""",
"""      restrictedBy: lock entry name of the marking repository (present only
        when restricted is true)
      visibility: "public or internal: the effective visibility
        (classification.effective); internal whenever restricted is true\""""),
("""    list_and_context_results: carried as mcp-context-serving@v1 defines,
      with the same object
    basis: agent-proposal
    requirements: [PK-INH-011, PK-INH-015, PK-INH-055, PK-PROD-009]""",
"""    list_and_context_results: carried as mcp-context-serving@v2 defines,
      with the same object
    status_schema: ontology@v1 schemas/status.schema.json with
      status.provenance and status.references[].origin in the shapes of
      this version's schemas/provenance.schema.json
    basis: agent-proposal; owner decision 2026-11-14 #220 (visibility)
    requirements: [PK-INH-011, PK-INH-015, PK-INH-055, PK-INH-065,
                   PK-PROD-009]"""),
("""      (repository-storage@v1 PK-STORE-062) differ""",
"""      (repository-storage@v2 PK-STORE-062) differ"""),
("""      (access-control@v1 PK-ACC-001); provenance.restricted is true
  basis: agent-proposal""",
"""      (access-control@v1 PK-ACC-001); provenance.restricted is true
    visibility: always internal (PK-INH-065)
  basis: agent-proposal"""),
("""  # Diagnostic codes owned by inheritance@v1, in the diagnostic shape of
  # cli@v1 (schemas/diagnostic.schema.json). Exit codes follow from the
  # category (cli@v1 PK-CLI-027, PK-CLI-028).""",
"""  # Diagnostic codes owned by inheritance@v2, in the diagnostic shape of
  # cli@v2 (schemas/diagnostic.schema.json). Exit codes follow from the
  # category (cli@v2 PK-CLI-027, PK-CLI-028)."""),
("""    - {code: inheritance.restricted-unknown-item, severity: warning,
       scope: configuration, requirements: [PK-INH-061]}
  used_from_other_specifications:
    - {code: cli.upstream-not-fetched, owner: cli@v1 PK-CLI-005 and
       PK-CLI-044, category: environment, reported_by: [lock, read
       commands]}
    - {code: cli.config-invalid-value, owner: cli@v1, category: validation,
       for: "an [[upstream]], [[winner]], or [downstream] value that
       violates schemas/inheritance-config.schema.json, including duplicate
       upstream names"}
    - {code: cli.config-forbidden-key, owner: cli@v1, category: validation,
       for: a credential in an upstream source (PK-INH-033)}
    - {code: storage.target-not-committed, owner: repository-storage@v1
       PK-STORE-056, category: refused, for: a changed processkit.lock
       that is not committed}""",
"""    - {code: inheritance.restricted-unknown-item, severity: warning,
       scope: configuration, requirements: [PK-INH-061]}
    - {code: inheritance.track-ref-invalid, category: validation,
       severity: "error in validate; warning elsewhere",
       scope: configuration, next_action: fix-configuration,
       evidence: "{upstream, track, ref}", reported_by: [validate, every
       command that reads the selected root's [[upstream]] tables],
       requirements: [PK-INH-063]}
    - {code: inheritance.visibility-widened, category: validation,
       scope: configuration, next_action: fix-configuration,
       evidence: "{item, reason: inherited | internal-upstream |
       restricted}", reported_by: [validate], requirements: [PK-INH-066]}
    - {code: inheritance.visibility-unknown-item, severity: warning,
       scope: configuration, evidence: "{item, list: public | internal}",
       reported_by: [validate], requirements: [PK-INH-066]}
  used_from_other_specifications:
    - {code: cli.upstream-not-fetched, owner: cli@v2 PK-CLI-005 and
       PK-CLI-044, category: environment, reported_by: [lock, read
       commands]}
    - {code: cli.config-invalid-value, owner: cli@v2, category: validation,
       for: "an [[upstream]], [[winner]], or [downstream] value that
       violates schemas/inheritance-config.schema.json, including duplicate
       upstream names and a track value outside the four values"}
    - {code: cli.config-forbidden-key, owner: cli@v2, category: validation,
       for: a credential in an upstream source (PK-INH-033)}
    - {code: storage.target-not-committed, owner: repository-storage@v2
       PK-STORE-056, category: refused, for: a changed processkit.lock
       that is not committed}"""),
("""  requirements: [PK-INH-004, PK-INH-011, PK-INH-013, PK-INH-014,
                 PK-INH-016, PK-INH-054]

git_boundary:
  never: [commit, branch, pull request, push, implicit fetch]
  explicit_fetch_only: processkit fetch
  network: only processkit fetch reaches an upstream source; lock reads the
    local cache only (owner decision #213 finding 3; security@v1 PK-SEC-005)
  check: refs, HEAD, index, and remotes of the repository are unchanged
    after lock, fetch, validate, describe, and serving; no network access
    occurs except during fetch
  requirements: [PK-PROD-026, PK-INH-003, PK-INH-021, PK-INH-036]""",
"""  requirements: [PK-INH-004, PK-INH-011, PK-INH-013, PK-INH-014,
                 PK-INH-016, PK-INH-054, PK-INH-063, PK-INH-066]

git_boundary:
  scope: the working copy of the selected root
  never: [commit, branch, pull request, push, implicit fetch]
  explicit_fetch_only: processkit fetch
  remote_writes: branches, commits, and pull requests in target
    repositories only by the explicit command processkit deliver, through
    the forge port (pull-request-delivery@v1); never in the selected root
  network: only processkit fetch and, for its targets, processkit deliver
    reach an upstream source; lock reads the local cache only (owner
    decision #213 finding 3; security@v2 PK-SEC-005)
  check: refs, HEAD, index, and remotes of the repository are unchanged
    after lock, fetch, validate, describe, and serving; no network access
    occurs except during fetch and deliver
  basis: owner decision #213 finding 3; owner decision 2026-11-14 #220
    (deliver)
  requirements: [PK-PROD-026, PK-INH-003, PK-INH-021, PK-INH-036]"""),
]
