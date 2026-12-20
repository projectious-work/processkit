PAIRS = [
("""access, so one shared server can serve many readers safely (C7, C8).
""",
"""access, so one shared server can serve many readers safely (C7, C8).

Version 2 carries three owner decisions. On 2026-11-14 the owner made
committed, generated repository files the default route for standards and
skills (#220); MCP stays as the additional route and must serve exactly
the content a repository selected, so pull and push cannot disagree.
OD-19 requires tool schemas that clients which validate results offline,
such as the `mcp` Python SDK, accept. OD-71 states the concurrency
objective as a request rate.
"""),
("""MCP is processkit's agent interface. A harness connects to the processkit
MCP server and obtains the organization's governance context from it,
instead of from copied instruction and skill files: a bounded level-0
briefing at connection time, then items loaded on demand one level at a time
through six fixed, read-only tools.""",
"""MCP is processkit's agent interface. A harness connects to the processkit
MCP server and obtains the organization's governance context from it: a
bounded level-0 briefing at connection time, then items loaded on demand
one level at a time through six fixed, read-only tools. Since version 2 the
default route for a repository's own harness is the generated files of
`repository-generation@v1`; MCP is the additional route, for on-demand
loading, for callers of a shared server, and for repositories without
generated files."""),
("""- command syntax, `processkit get context` equivalence with
  `get_context`, `-o json` envelopes, and exit codes — `cli@v1`;""",
"""- command syntax, `processkit get context` equivalence with
  `get_context`, `-o json` envelopes, and exit codes — `cli@v2`;
- generated instruction-file blocks and skills, which use the consumption
  set of this specification — `repository-generation@v1`;"""),
("""- the lock, upstream fetch, overrides, and provenance — `inheritance@v1`;
- threat model, input size limits, configuration layering, and log
  redaction — `security@v1`;
- repository layout, the local cache directory, and the revision object —
  `repository-storage@v1`;""",
"""- the lock, upstream fetch, overrides, provenance, and item
  classification (`status.provenance.visibility`) — `inheritance@v2`;
- threat model, input size limits, configuration layering, and log
  redaction — `security@v2`;
- repository layout, the local cache directory, and the revision object —
  `repository-storage@v2`;"""),
("""- **C4** MCP is the agent interface: the briefing replaces always-on
  instructions; skills and standards load on demand; no harness outputs.""",
"""- **C4** MCP is the agent interface: the briefing carries always-on
  instructions; skills and standards load on demand. Since owner decision
  2026-11-14 (#220), generated harness files are the default route and MCP
  the additional one; PK-PROD-023 is retired."""),
("""- **C10** Python, one application core: MCP is a thin adapter, equivalent to
  the CLI.
""",
"""- **C10** Python, one application core: MCP is a thin adapter, equivalent to
  the CLI.
- **OD-19** (2026-11-14) Every tool gets self-contained input and output
  schemas; validating clients must accept every result.
- **OD-71** (2026-11-14) The concurrency objective is a request rate: one
  request per second for each of 50 principals, open loop; the reference
  host is unchanged.
- **Owner 2026-11-14, #220** Selection per repository (profiles,
  languages, exclusions with a reason) feeds MCP and generation alike. The
  design is `dev-notes/cycles/PK1-P11/spec-architecture.md` (sections 2.5,
  3.3; defaults D-09, D-10, D-11, D-24, D-25).

## Design notes for version 2

- **Self-contained schemas.** The v1 output schema referred to other
  published schemas by absolute URL. A client that does not fetch them,
  such as the `mcp` Python SDK 2.3.0, rejected every result. Version 2
  publishes one input and one output schema per tool, each with every
  definition embedded and every `$ref` a same-document pointer. The data
  schemas embed the provenance of `inheritance@v2` and the diagnostic
  shape of `cli@v2`. The generic `tool-result` and `tool-inputs` schemas
  of v1 are replaced by the per-tool files, so one shape has one
  definition per tool.
- **Selection is a consumption filter.** It pins the stdio server and the
  CLI to the selected profiles and removes excluded items from what this
  repository consumes, through the same rules as pinning. It is not a
  confidentiality control: `get` still serves an excluded item, the
  shared server ignores the selection, and what the repository provides
  downstream is unchanged. A final item (or one with a final rule) cannot
  be excluded, because that would undo finality by omission.
- **Exclusions are reported, not hidden.** Like pinned profiles,
  exclusions are counted with a stable digest and listed on request, so
  an agent can see that something was left out on purpose.
- **Languages are profiles.** `languages` is a second list of profile
  names, kept apart only for readability; it depends on no content of
  the standards repository.
- **Not carried.** #219 delta 1 (smaller briefing budget) is not carried:
  the default stays 16384. The other points of `performance.method` named
  in OD-94 stay as in v1.
"""),
]
