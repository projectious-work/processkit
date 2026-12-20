PAIRS = [
("""pagination, runtime bounds, the health and diagnostics contract, and the
performance objectives for serving. Authentication, access rules, and the
shared server's TLS and listen configuration are specified in
`access-control@v1`; the content kinds and their disclosure levels in
`content-kinds@v1`; command syntax and result envelopes in `cli@v1`.""",
"""pagination, runtime bounds, the health and diagnostics contract, the
self-contained tool schemas that validating clients accept, the selection
of what a repository consumes (profiles, languages, and exclusions), and
the performance objectives for serving. Authentication, access rules, and
the shared server's TLS and listen configuration are specified in
`access-control@v1`; the content kinds and their disclosure levels in
`content-kinds@v1`; command syntax and result envelopes in `cli@v2`;
generated repository files in `repository-generation@v1`; inheritance,
provenance, and item classification in `inheritance@v2`."""),
("""The MCP server replaces the governance part of harness instruction files and
skill directories. The harness remains responsible for its system prompt,
memory, conversation history, and code-base context.""",
"""Committed repository files that `repository-generation@v1` writes are the
default route for governance content; the MCP server is the additional
route, which serves the same selected content on demand and also serves
repositories and callers that have no generated files. The harness remains
responsible for its system prompt, memory, conversation history, and
code-base context."""),
("""- **PK-PROD-023:** processkit shall not generate harness-specific outputs such
  as instruction files, skill directories, plugin marketplaces, or vendor
  rule formats as a product requirement.
""", ""),
("""- **PK-MCP-058:** The MCP server shall return the result of every tool call
  as `structuredContent` that validates against
  `schemas/tool-result.schema.json`, and as one text content item that
  holds the same JSON document. The MCP server shall serialize the document
  with RFC 8785 (JSON Canonicalization Scheme). The MCP server shall set
  `isError` to true if and only if a diagnostic has severity `error`.
  <!-- agent proposal: OPEN-mcp-context-serving-01 -->""",
"""- **PK-MCP-058:** The MCP server shall return the result of every tool call
  as `structuredContent` that validates against the output schema of that
  tool, `schemas/output-<tool>.schema.json`, and as one text content item
  that holds the same JSON document. The MCP server shall serialize the
  document with RFC 8785 (JSON Canonicalization Scheme). The MCP server
  shall set `isError` to true if and only if a diagnostic has severity
  `error`.
  <!-- agent proposal: OPEN-mcp-context-serving-01; changed in v2: OD-19
       (one self-contained output schema per tool) -->"""),
("""  the schema that `interfaces.yaml` lists for the tool under `tools`. The
  processkit CLI command that maps to the tool (cli@v1 `mcp_mapping`) shall
  carry the same `data` and the same diagnostics.
  <!-- agent proposal: OPEN-mcp-context-serving-01 -->""",
"""  the schema that `interfaces.yaml` lists for the tool under `tools`. The
  processkit CLI command that maps to the tool (cli@v2 `mcp_mapping`) shall
  carry the same `data` and the same diagnostics.
  <!-- agent proposal: OPEN-mcp-context-serving-01; changed in v2:
       citation of cli@v2 -->"""),
("""- **PK-MCP-065:** The `explain` result shall carry the item at level 0 with
  its full `status` and an `applicability` member with the item's declared
  profiles, labels, triggers, always-on flag, and whether the item is
  within the pinned profile set.
  <!-- agent proposal: OPEN-mcp-context-serving-01 -->""",
"""- **PK-MCP-065:** The `explain` result shall carry the item at level 0 with
  its full `status` and an `applicability` member with the item's declared
  profiles, labels, triggers, always-on flag, whether the item is within
  the pinned profile set, whether the item is within the selection
  (`withinSelection`), and the `reason` of the applied exclusion that
  names the item (`exclusionReason`, null when none does), as
  `interfaces.yaml` (`selection.explain`) states.
  <!-- agent proposal: OPEN-mcp-context-serving-01; changed in v2: #220
       part 2 (selection) -->"""),
("""  value of `mcpToolContractVersion` in `processkit version -o json`
  (cli@v1).
  <!-- agent proposal: OPEN-mcp-context-serving-01; changed by owner
       decision: 2026-11-11 (#212), CLI style B -->""",
"""  value of `mcpToolContractVersion` in `processkit version -o json`
  (cli@v2).
  <!-- agent proposal: OPEN-mcp-context-serving-01; changed by owner
       decision: 2026-11-11 (#212), CLI style B; changed in v2: citation of
       cli@v2, contract version mcp.processkit.projectious.work/v2 in
       interfaces.yaml -->"""),
("""  default and ceiling, under the rules of security@v1 PK-SEC-019 and
  PK-SEC-020. On the shared server, the MCP server shall check these limits
  after authentication and after the limits of access-control@v1.
  <!-- agent proposal: OPEN-mcp-context-serving-05 -->""",
"""  default and ceiling, under the rules of security@v2 PK-SEC-019 and
  PK-SEC-020. On the shared server, the MCP server shall check these limits
  after authentication and after the limits of access-control@v1.
  <!-- agent proposal: OPEN-mcp-context-serving-05; changed in v2:
       citation of security@v2 -->"""),
("""- **PK-MCP-085:** Every diagnostic of the MCP server shall have the shape of
  cli@v1 `schemas/diagnostic.schema.json`. The MCP server shall use the
  codes of `interfaces.yaml` (`errors`) and the codes of the specifications
  that own the operation, and shall report the same codes as the processkit
  CLI for the same input (cli@v1 PK-CLI-001).
  <!-- agent proposal: OPEN-mcp-context-serving-07 -->""",
"""- **PK-MCP-085:** Every diagnostic of the MCP server shall have the shape of
  cli@v2 `schemas/diagnostic.schema.json`. The MCP server shall use the
  codes of `interfaces.yaml` (`errors`) and the codes of the specifications
  that own the operation, and shall report the same codes as the processkit
  CLI for the same input (cli@v2 PK-CLI-001).
  <!-- agent proposal: OPEN-mcp-context-serving-07; changed in v2:
       citations of cli@v2 -->"""),
("""  shall not grant any authority over tools, configuration, or access
  (security@v1 PK-SEC-001).
  <!-- agent proposal: gap row 5, accepted by owner 2026-11-11 (#212) -->""",
"""  shall not grant any authority over tools, configuration, or access
  (security@v2 PK-SEC-001).
  <!-- agent proposal: gap row 5, accepted by owner 2026-11-11 (#212);
       changed in v2: citation of security@v2 -->"""),
("""- **PK-PERF-003:** The shared server should sustain 50 concurrent principals
  on one host with these latencies.""",
"""- **PK-PERF-003:** The shared server should answer `get_context` within the
  latencies of PK-PERF-002 on one host while 50 principals each send one
  `get_context` request per second on an open-loop schedule, where a late
  response does not delay the principal's next request.
  <!-- changed in v2: OD-71 (request-rate load model; reference host
       unchanged) -->"""),
]
