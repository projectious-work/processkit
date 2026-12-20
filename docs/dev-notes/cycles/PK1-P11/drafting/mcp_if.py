TOOLS = ["get_context", "list", "get", "explain", "validate", "ontology"]
sch = "\n".join(
    f"  - path: schemas/input-{t}.schema.json\n    describes: inputSchema of {t} (self-contained)\n    requirements: [PK-MCP-024, PK-MCP-066, PK-MCP-093]\n"
    f"  - path: schemas/output-{t}.schema.json\n    describes: outputSchema of {t}; the tool result with the data of {t}\n      (self-contained)\n    requirements: [PK-MCP-058, PK-MCP-093, PK-MCP-094]"
    for t in TOOLS)
PAIRS = [
("""slug: mcp-context-serving
version: 1
""", """slug: mcp-context-serving
version: 2
"""),
("""# Envelope of the CLI, diagnostic shape, exit categories, configuration
# layering, and log records are those of cli@v1. The six-tool set is fixed.

schemas:
  # Every schema below is basis agent-proposal.
  - path: schemas/tool-result.schema.json
    describes: structuredContent of every tool result
    requirements: [PK-MCP-058]
  - path: schemas/tool-inputs.schema.json
    describes: published inputSchema of each tool ($defs per tool)
    requirements: [PK-MCP-024, PK-MCP-066]
  - path: schemas/context-result.schema.json
    describes: data of get_context; $defs entry, basis, excluded, ref
    requirements: [PK-MCP-020, PK-MCP-033, PK-MCP-059, PK-MCP-060,
                   PK-MCP-072, PK-MCP-084]
  - path: schemas/list-result.schema.json
    describes: data of list
    requirements: [PK-MCP-049, PK-MCP-050, PK-MCP-059, PK-MCP-060]
  - path: schemas/explain-result.schema.json
    describes: data of explain
    requirements: [PK-MCP-065]""",
"""# Version 2 carries owner decisions OD-19 (self-contained tool schemas)
# and OD-71 (request-rate load model) and issue #220 part 2 (selection),
# as designed in dev-notes/cycles/PK1-P11/spec-architecture.md; those
# entries are marked `basis: owner decision`. Envelope of the CLI,
# diagnostic shape, exit categories, configuration layering, and log
# records are those of cli@v2. The six-tool set is fixed.

schemas:
  # Every schema below is basis agent-proposal; the per-tool input and
  # output schemas are basis owner decision OD-19. Every changed or new
  # schema of this version is self-contained (only same-document $ref).
""" + sch + """
  - path: schemas/context-result.schema.json
    describes: data of get_context; $defs entry, basis, excluded, ref
    requirements: [PK-MCP-020, PK-MCP-033, PK-MCP-059, PK-MCP-060,
                   PK-MCP-072, PK-MCP-084, PK-MCP-098]
  - path: schemas/list-result.schema.json
    describes: data of list
    requirements: [PK-MCP-049, PK-MCP-050, PK-MCP-059, PK-MCP-060,
                   PK-MCP-098]
  - path: schemas/explain-result.schema.json
    describes: data of explain
    requirements: [PK-MCP-065]"""),
("""  - path: schemas/project-config.schema.json
    describes: processkit.toml key profiles and table [briefing]
    requirements: [PK-MCP-069, PK-MCP-090]""",
"""  - path: schemas/project-config.schema.json
    describes: processkit.toml key profiles and tables [briefing] and
      [selection]
    requirements: [PK-MCP-069, PK-MCP-090, PK-MCP-095]"""),
("""        unknown_name: refuses to start; mcp-context-serving.unknown-profile
          (usage, exit 2)
        requirements: [PK-MCP-051, PK-MCP-075]
    observable: >-
      one MCP session over standard input/output; opens no network listener;
      result revisions all name the one served working copy
    requirements: [PK-MCP-001, PK-MCP-002, PK-MCP-043, PK-MCP-051]""",
"""        unknown_name: refuses to start; mcp-context-serving.unknown-profile
          (usage, exit 2)
        outside_selection: a known name outside a non-empty selected
          profile set P refuses to start;
          mcp-context-serving.profile-outside-selection (usage, exit 2);
          checked after unknown_name
        without_option: pins P when P is not empty (selection.pin)
        requirements: [PK-MCP-051, PK-MCP-075, PK-MCP-097]
    selection: applied (selection.applied_by)
    selection_unknown_profile: refuses to start;
      mcp-context-serving.selection-unknown-profile (validation, exit 1)
    observable: >-
      one MCP session over standard input/output; opens no network listener;
      result revisions all name the one served working copy
    requirements: [PK-MCP-001, PK-MCP-002, PK-MCP-043, PK-MCP-051,
                   PK-MCP-095, PK-MCP-096, PK-MCP-097]"""),
("""    observable: the only network transport of the MCP server
    requirements: [PK-MCP-002, PK-MCP-043, PK-MCP-051, PK-MCP-057]""",
"""    selection: not applied (PK-MCP-100); --profile is not checked against
      it
    observable: the only network transport of the MCP server
    requirements: [PK-MCP-002, PK-MCP-043, PK-MCP-051, PK-MCP-057,
                   PK-MCP-100]"""),
("""  tool_contract_version: mcp.processkit.projectious.work/v1""",
"""  tool_contract_version: mcp.processkit.projectious.work/v2"""),
("""  output_schema: every tool declares schemas/tool-result.schema.json as
    outputSchema
  basis: agent-proposal
  requirements: [PK-MCP-024, PK-MCP-058, PK-MCP-066]""",
"""  tool_schemas:
    input: inputSchema of tool T is the JSON content of
      schemas/input-T.schema.json, byte-for-byte equal after parsing
    output: outputSchema of tool T is the JSON content of
      schemas/output-T.schema.json, equal after parsing
    root: every input and output schema has type object at its root
    self_contained: every $ref is a JSON pointer into the same document
      (starts with "#/" or is "#"); no $dynamicRef; no reference to another
      document; $id values are identifiers only and are never fetched
    dialect: JSON Schema draft 2020-12 ($schema
      https://json-schema.org/draft/2020-12/schema)
    data: output-T constrains data to the data schema of T (tools[].data)
      or null, and diagnostics to the diagnostic shape of cli@v2
  validating_clients:
    # Each must accept every result of every tool (PK-MCP-094).
    - client: the mcp Python SDK, version 2.3.0, ClientSession.call_tool
        after list_tools, without network access
    - client: python-jsonschema Draft202012Validator with an empty
        referencing.Registry, applied to structuredContent of every result,
        including isError results
  basis: agent-proposal; owner decision OD-19 (tool_schemas,
    validating_clients)
  requirements: [PK-MCP-024, PK-MCP-058, PK-MCP-066, PK-MCP-093,
                 PK-MCP-094]"""),
("""    rules: rules of every always-on Standard (spec.alwaysOn true) the
      principal may get, within the pinned set; a rule with""",
"""    rules: rules of every always-on Standard (spec.alwaysOn true) the
      principal may get, within the pinned set and, where the selection
      applies, within the consumption set (PK-MCP-096); a rule with"""),
("""    index: items of kinds Standard, ProcessSpecification, Skill, MCPServer
      the principal may list, within the pinned set, ordered by kind (in
      that order), namespace, name""",
"""    index: items of kinds Standard, ProcessSpecification, Skill, MCPServer
      the principal may list, within the pinned set and, where the
      selection applies, within the consumption set, ordered by kind (in
      that order), namespace, name"""),
("""      Pinned profiles: <p1>, <p2>        <- line only while pinned; sorted""",
"""      Pinned profiles: <p1>, <p2>        <- line only while pinned (also
                                            by the selection); sorted"""),
("""  requirements: [PK-PROD-008, PK-PROD-014, PK-MCP-010, PK-MCP-011,
    PK-MCP-012, PK-MCP-052, PK-MCP-055, PK-MCP-069, PK-MCP-070]""",
"""  requirements: [PK-PROD-008, PK-PROD-014, PK-MCP-010, PK-MCP-011,
    PK-MCP-012, PK-MCP-052, PK-MCP-055, PK-MCP-069, PK-MCP-070,
    PK-MCP-096, PK-MCP-097]"""),
("""    input: schemas/tool-inputs.schema.json#/$defs/get_context""",
"""    input: schemas/input-get_context.schema.json
    output: schemas/output-get_context.schema.json"""),
("""      - {name: excluded, required: false, type: boolean, default: false,
         effect: list pin-excluded items}""",
"""      - {name: excluded, required: false, type: boolean, default: false,
         effect: list pin-excluded and selection-excluded items}"""),
("""      PK-MCP-061, PK-MCP-072, PK-MCP-082, PK-PROD-006, PK-PROD-007]""",
"""      PK-MCP-061, PK-MCP-072, PK-MCP-082, PK-MCP-096, PK-MCP-098,
      PK-PROD-006, PK-PROD-007]"""),
("""    input: schemas/tool-inputs.schema.json#/$defs/list""",
"""    input: schemas/input-list.schema.json
    output: schemas/output-list.schema.json"""),
("""      PK-MCP-050, PK-MCP-052, PK-MCP-062, PK-MCP-063, PK-MCP-073]""",
"""      PK-MCP-050, PK-MCP-052, PK-MCP-062, PK-MCP-063, PK-MCP-073,
      PK-MCP-096, PK-MCP-098]"""),
("""    input: schemas/tool-inputs.schema.json#/$defs/get
""",
"""    input: schemas/input-get.schema.json
    output: schemas/output-get.schema.json
"""),
("""    data: the served item at the level (content-kinds@v1 levels, members
      `disclosure.*`) with full `status` (ontology@v1 status.schema.json)""",
"""    data: the served item at the level (content-kinds@v1 levels, members
      `disclosure.*`) with full `status` (ontology@v1 status.schema.json,
      status.provenance per inheritance@v2); output-get.schema.json
      constrains status fully and the other item members to kind and
      metadata
    selection: an item outside the consumption set is still served"""),
("""    input: schemas/tool-inputs.schema.json#/$defs/explain""",
"""    input: schemas/input-explain.schema.json
    output: schemas/output-explain.schema.json"""),
("""    data: schemas/explain-result.schema.json (provenance and overrides in
      item.status.provenance, inheritance@v1)""",
"""    data: schemas/explain-result.schema.json (provenance, overrides, and
      visibility in item.status.provenance, inheritance@v2;
      applicability.withinSelection and applicability.exclusionReason per
      selection.explain)"""),
("""    requirements: [PK-PROD-004, PK-MCP-065]""",
"""    requirements: [PK-PROD-004, PK-MCP-065, PK-MCP-096]"""),
("""    input: schemas/tool-inputs.schema.json#/$defs/validate""",
"""    input: schemas/input-validate.schema.json
    output: schemas/output-validate.schema.json"""),
("""    size: drafts over security@v1 limits.file-bytes fail with""",
"""    size: drafts over security@v2 limits.file-bytes fail with"""),
("""    input: schemas/tool-inputs.schema.json#/$defs/ontology
    arguments:
      - {name: concept, required: false}
    data: same data as processkit api-resources / explain TYPE (ontology@v1
      PK-MODEL-057)""",
"""    input: schemas/input-ontology.schema.json
    output: schemas/output-ontology.schema.json
    arguments:
      - {name: concept, required: false}
    data: same data as processkit api-resources / explain TYPE (ontology@v1
      PK-MODEL-057); output-ontology.schema.json embeds ontology@v1
      ontology-registry.schema.json (the registry document without concept,
      its $defs/concept entry with concept)"""),
("""tool_results:
  structured: schemas/tool-result.schema.json
  text: one text content item holding the same document (RFC 8785)""",
"""tool_results:
  structured: schemas/output-<tool>.schema.json of the called tool
  members:
    apiVersion: mcp.processkit.projectious.work/v2
    tool: the called tool's name
    revision: repository-storage@v2 revision object, or null only when the
      working copy cannot be read
    generation: sha256:<64 hex> (generations.identifier), or null only when
      the working copy cannot be read
    data: the tool's data (tools[].data), or null when the call failed
    diagnostics: array of diagnostics in the shape of cli@v2
      schemas/diagnostic.schema.json
  closed: no other member
  text: one text content item holding the same document (RFC 8785)"""),
("""  cli_equivalence: CLI envelope data = tool data; CLI diagnostics = tool
    diagnostics (cli@v1 PK-CLI-001, PK-CLI-040)
  basis: agent-proposal
  requirements: [PK-MCP-058, PK-MCP-059, PK-MCP-085]""",
"""  cli_equivalence: CLI envelope data = tool data; CLI diagnostics = tool
    diagnostics (cli@v2 PK-CLI-001, PK-CLI-040)
  basis: agent-proposal; owner decision OD-19 (per-tool output schemas)
  requirements: [PK-MCP-058, PK-MCP-059, PK-MCP-085, PK-MCP-093]"""),
("""      (validation.outcome, digest, source, provenance, uncommitted);
      provenance per inheritance@v1 schemas/provenance.schema.json""",
"""      (validation.outcome, digest, source, provenance, uncommitted);
      provenance per inheritance@v2 schemas/provenance.schema.json
      (including visibility)"""),
("""  grants: nothing (security@v1 PK-SEC-001)""",
"""  grants: nothing (security@v2 PK-SEC-001)"""),
("""    list: resources/list lists items the caller may list, within the pinned
      set, ordered by kind (content-kinds@v1 kind_tokens), namespace, name;
      pages as list (default page size, cursor rules)""",
"""    list: resources/list lists items the caller may list, within the pinned
      set and, where the selection applies, within the consumption set,
      ordered by kind (content-kinds@v1 kind_tokens), namespace, name;
      pages as list (default page size, cursor rules)
    read_outside_selection: served like get"""),
("""    list: items the caller may list, within the pinned set
    basis: agent-proposal""",
"""    list: items the caller may list, within the pinned set and, where the
      selection applies, within the consumption set
    basis: agent-proposal"""),
("""  excluded_pinned: items the same call on an unpinned server would return
    that are outside the pinned set (reason pinned-profile; count always,
    list only with excluded true)""",
"""  excluded_pinned: items the same call on an unpinned server would return
    that are outside the pinned set and that no applied exclusion names
    (reason pinned-profile; count always, list only with excluded true)
  excluded_selection: see selection.reporting; reason selection takes
    precedence over pinned-profile and profile"""),
("""  requirements: [PK-MCP-020, PK-MCP-031, PK-MCP-034, PK-MCP-074,
                 PK-MCP-076, PK-MCP-082, PK-MCP-083, PK-MCP-084]""",
"""  requirements: [PK-MCP-020, PK-MCP-031, PK-MCP-034, PK-MCP-073,
                 PK-MCP-074, PK-MCP-076, PK-MCP-082, PK-MCP-083,
                 PK-MCP-084, PK-MCP-098]"""),
("""  sources:
    - --profile NAME (repeatable), for every principal of the instance""",
"""  sources:
    - --profile NAME (repeatable), for every principal of the instance
    - stdio and the CLI without --profile, the selected profile set P when
      it is not empty (selection.pin)"""),
("""  requirements: [PK-MCP-051, PK-MCP-052, PK-MCP-053, PK-MCP-054, PK-MCP-057,
                 PK-MCP-072, PK-MCP-074, PK-MCP-076, PK-MCP-077]""",
"""  requirements: [PK-MCP-051, PK-MCP-052, PK-MCP-053, PK-MCP-054, PK-MCP-057,
                 PK-MCP-072, PK-MCP-074, PK-MCP-076, PK-MCP-077,
                 PK-MCP-097]"""),
("""  pinned_profiles: added as member pinnedProfiles, sorted; [] when none""",
"""  pinned_profiles: added as member pinnedProfiles, sorted; [] when none;
    the pin from the selection counts like a --profile pin
  selection_exclusions: not a member; they enter the cache key through the
    generation (configDigest covers processkit.toml)"""),
("""  preimage: 'RFC 8785 serialization of {"apiVersion":
    "mcp.processkit.projectious.work/v1", "release": <processkit release>,""",
"""  preimage: 'RFC 8785 serialization of {"apiVersion":
    "mcp.processkit.projectious.work/v2", "release": <processkit release>,"""),
("""  cache_state_reporting: operational log record (cli@v1 log-record), level""",
"""  cache_state_reporting: operational log record (cli@v2 log-record), level"""),
("""  excluded_true: pin-excluded entries are paged with the items in one order
    and count against limit; they appear in excluded.items of their page""",
"""  excluded_true: pin-excluded and selection-excluded entries are paged
    with the items in one order and count against limit; they appear in
    excluded.items of their page"""),
("""  - layer: project configuration (processkit.toml)
    keys: [profiles, briefing.budget-bytes]
    schema: schemas/project-config.schema.json
    basis: agent-proposal
    requirements: [PK-MCP-069, PK-MCP-090]""",
"""  - layer: project configuration (processkit.toml)
    keys: [profiles, briefing.budget-bytes, selection.profiles,
           selection.languages, "selection.exclude[].item",
           "selection.exclude[].reason"]
    schema: schemas/project-config.schema.json
    basis: agent-proposal; owner decision 2026-11-14 (#220) (selection)
    requirements: [PK-MCP-069, PK-MCP-090, PK-MCP-095]"""),
("""  # Operator configuration only (security@v1 PK-SEC-019, PK-SEC-020): no""",
"""  # Operator configuration only (security@v2 PK-SEC-019, PK-SEC-020): no"""),
("""  # cli.config-invalid-value and are never clamped. Disjoint from
  # security@v1 limits.* and transport.* and access-control@v1 limits.*.""",
"""  # cli.config-invalid-value and are never clamped. Disjoint from
  # security@v2 limits.* and transport.* and access-control@v1 limits.*."""),
("""  order_on_shared_server: after security@v1 checks, authentication, and""",
"""  order_on_shared_server: after security@v2 checks, authentication, and"""),
("""      security@v1 check order (transport limits, Origin, credential in URL,""",
"""      security@v2 check order (transport limits, Origin, credential in URL,"""),
("""    - {id: project-configuration, effect: blocked, passes_when:
         processkit.toml is valid}
    - {id: lock, effect: blocked, passes_when: processkit.lock is valid
         and not outdated (inheritance@v1)}""",
"""    - {id: project-configuration, effect: blocked, passes_when:
         "processkit.toml is valid and, on stdio, the selection's profiles
         are known (else code
         mcp-context-serving.selection-unknown-profile)"}
    - {id: lock, effect: blocked, passes_when: processkit.lock is valid
         and not outdated (inheritance@v2)}"""),
("""diagnostics:
  schema: cli@v1 schemas/diagnostic.schema.json
  fields: [code, severity, category, scope, message, evidence, nextAction]
  severities: [error, warning, info]
  bounded: one diagnostic at most 4096 bytes (security@v1)""",
"""diagnostics:
  schema: cli@v2 schemas/diagnostic.schema.json (embedded in every
    output-<tool>.schema.json as $defs/diagnostic)
  fields: [code, severity, category, scope, message, evidence, nextAction]
  severities: [error, warning, info]
  bounded: one diagnostic at most 4096 bytes (security@v2)"""),
("""    - {code: mcp-context-serving.unknown-tool, category: usage,
       scope: invocation, rpc_code: -32602, http_status: 200}""",
"""    - {code: mcp-context-serving.unknown-tool, category: usage,
       scope: invocation, rpc_code: -32602, http_status: 200}
    - {code: mcp-context-serving.selection-unknown-profile,
       category: validation, scope: configuration,
       next_action: fix-configuration, evidence: "{profile, key: profiles |
       languages}", when: "a selection profile name is not a known
       profile, wherever the selection applies (PK-MCP-095)",
       exit_code_of_serve: 1}
    - {code: mcp-context-serving.exclusion-final, category: validation,
       severity: "error in validate; warning wherever else the selection
       applies", scope: configuration, next_action: fix-configuration,
       evidence: "{item}", when: "an exclusion names an item that is final
       or has a final rule; the exclusion is not applied (PK-MCP-099)"}
    - {code: mcp-context-serving.exclusion-unknown-item, severity: warning,
       category: validation, scope: configuration, evidence: "{item}",
       when: "an exclusion names no item of the effective item set
       (PK-MCP-099)"}
    - {code: mcp-context-serving.profile-outside-selection, category: usage,
       scope: invocation, next_action: fix-invocation,
       evidence: "{profile}", exit_code_of_serve: 2, when: "mcp serve
       --stdio --profile names a profile outside a non-empty selected
       profile set (PK-MCP-097)"}"""),
("""    - {code: cli.config-invalid-value, when: an operator mcp.* value out of
       range or naming an unknown profile; briefing.budget-bytes out of
       range}""",
"""    - {code: cli.config-invalid-value, when: "an operator mcp.* value out
       of range or naming an unknown profile; briefing.budget-bytes out of
       range; a [selection] value that violates
       schemas/project-config.schema.json; two exclusions naming one
       item"}"""),
("""  requirements: [PK-MCP-048, PK-MCP-075, PK-MCP-076, PK-MCP-081,
                 PK-MCP-085]

generations:""",
"""  requirements: [PK-MCP-048, PK-MCP-075, PK-MCP-076, PK-MCP-081,
                 PK-MCP-085, PK-MCP-095, PK-MCP-097, PK-MCP-099]

generations:"""),
("""  - statement: no harness-specific output files
    check: no instruction file, skill directory, plugin, or vendor rule file
      is created by any command or tool
    requirements: [PK-PROD-023, PK-PROD-004]""",
"""  - statement: serving writes no harness-specific output files (generation
      is repository-generation@v1, an explicit command)
    check: no instruction file, skill directory, plugin, or vendor rule file
      is created by any tool, by mcp serve, or by a read command
    requirements: [PK-MCP-003, PK-PROD-004]
  - statement: the selection never changes what the repository provides
      downstream
    check: a downstream repository that inherits the selecting repository
      receives every item the selection excludes
    requirements: [PK-MCP-101]"""),
("""    concurrency: 50 principals on loopback, each calling get_context in a
      loop for 60 s, alternating cached and uncached; p95 per class
    evidence: host, operating system, Python, filesystem, seed, corpus
      digest, sample counts, p50, p95, and maximum""",
"""    concurrency:
      # Request-rate load model (owner decision OD-71).
      principals: 50, each with its own access set, on loopback to the
        shared server
      schedule: open loop; principal i (0..49) sends its k-th request
        (k = 0..59) at t0 + i/50 s + k s, whether or not earlier responses
        have arrived; aggregate rate 50 requests per second for 60 s
      calls: get_context; even k repeats the principal's fixed arguments
        (cached class, after one warm-up call per principal before t0); odd
        k uses a task value not used before (uncached class)
      latency: from the scheduled send time to the complete response, so
        a late send counts against the request (no coordinated omission)
      misses: a rejected, failed, or unanswered request counts as a
        latency above every target
      result: p95 per class against the PK-PERF-002 targets
    evidence: host, operating system, Python, filesystem, seed, corpus
      digest, sample counts, p50, p95, and maximum; for concurrency also
      the achieved send rate, the number of sends later than 10 ms after
      their scheduled time, and the number of misses"""),
("""    - {metric: concurrent principals on one shared-server host at these
         latencies, target: 50, strength: should,
       requirements: [PK-PERF-003]}
  basis: agent-proposal""",
"""    - {metric: "principals, each sending one get_context request per
         second (open loop), served on one shared-server host at the
         PK-PERF-002 latencies", target: 50, strength: should,
       requirements: [PK-PERF-003]}
  basis: agent-proposal; owner decision OD-71 (method.concurrency,
    PK-PERF-003)"""),
]
