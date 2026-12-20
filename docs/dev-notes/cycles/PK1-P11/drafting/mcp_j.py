PAIRS = [
("""All items are in the root Container, committed, locked, and fetched, with a
working-copy revision R1.""",
"""All items are in the root Container, committed, locked, and fetched, with a
working-copy revision R1. The governed project has no `[selection]` table
unless a journey adds one."""),
("""- The result validates against `schemas/tool-result.schema.json`, its
  `data` against `schemas/context-result.schema.json`, and `isError` is""",
"""- The result validates against `schemas/output-get_context.schema.json`,
  its `data` against `schemas/context-result.schema.json`, and `isError` is"""),
("""Covers: PK-PROD-004, PK-PROD-008, PK-PROD-014, PK-PROD-023, PK-MCP-001,""",
"""Covers: PK-PROD-004, PK-PROD-008, PK-PROD-014, PK-MCP-001,"""),
("""  with `applicability.profiles` `["service"]` and `withinPin` null.""",
"""  with `applicability.profiles` `["service"]`, `withinPin` null,
  `withinSelection` true, and `exclusionReason` null; its
  `item.status.provenance.visibility` is `internal` (the governed project
  has no `[downstream]` table)."""),
("""- `tools/list` returns exactly `get_context`, `list`, `get`, `explain`,
  `validate`, `ontology` with the published names, descriptions, input
  schemas (`schemas/tool-inputs.schema.json`), output schema, and the
  annotations of `protocol.tool_annotations`; the `write_file` item adds
  or changes nothing.""",
"""- `tools/list` returns exactly `get_context`, `list`, `get`, `explain`,
  `validate`, `ontology` with the published names, descriptions, the
  input schema of each tool equal to its `schemas/input-<tool>.schema.json`
  and the output schema equal to its `schemas/output-<tool>.schema.json`,
  and the annotations of `protocol.tool_annotations`; the `write_file`
  item adds or changes nothing."""),
("""Covers: PK-MCP-003, PK-MCP-022, PK-MCP-024, PK-MCP-064, PK-MCP-066,
PK-PROD-022, PK-PROD-025.""",
"""Covers: PK-MCP-003, PK-MCP-022, PK-MCP-024, PK-MCP-064, PK-MCP-066,
PK-MCP-093, PK-PROD-022, PK-PROD-025."""),
("""3. Run the shared server with 50 concurrent principals issuing
   `get_context`.

Expected results (recommended objectives; a miss is reported, not a
failure of correctness):

- Startup under 2 s; cached within 50 ms; uncached within 500 ms; the same
  latencies hold with 50 concurrent principals.
- The release evidence records every item of `performance.method.evidence`.""",
"""3. Run the shared server and drive it with the open-loop schedule of
   `performance.method.concurrency`: 50 principals, each sending one
   `get_context` request per second for 60 s, alternating the cached and
   the uncached class.

Expected results (recommended objectives; a miss is reported, not a
failure of correctness):

- Startup under 2 s; cached within 50 ms; uncached within 500 ms; under
  the request rate of step 3 the p95 of each class, measured from the
  scheduled send time, meets the same targets.
- The release evidence records every item of `performance.method.evidence`,
  including the achieved send rate, the late sends, and the misses."""),
("""## Verified by component tests only
""",
"""## 13. Validating client accepts every result (release journey 5)

Preconditions: the governed project with one invalid Standard added; the
stdio server; the `mcp` Python SDK at version 2.3.0 installed in an
environment without network access; a second client that validates every
`structuredContent` with python-jsonschema `Draft202012Validator` and an
empty `referencing.Registry` (`protocol.validating_clients`).

Steps:

1. Connect with the SDK client (`ClientSession`), call `list_tools`, and
   inspect every `inputSchema` and `outputSchema`.
2. With the SDK client, call each of the six tools once successfully
   (`get_context(task="ticket")`, `list(kind="Standard")`,
   `get(kind="Standard", name="release-rules")`,
   `explain(kind="Standard", name="release-rules")`,
   `validate(kind="Standard", content=<valid draft>)`, `ontology()`), and
   `ontology(concept="Standard")`.
3. With the SDK client, call each tool so that it fails:
   `get_context(level=3)`, `list(kind="Standard", limit=0)`,
   `get(kind="Standard", name="missing")`,
   `explain(kind="Standard", name="missing")`,
   `validate(kind="Standard", content=<invalid draft>)`,
   `ontology(concept="Nothing")`.
4. Repeat steps 2 and 3 with the second client.

Expected results:

- Every `inputSchema` and `outputSchema` has `type` `object` at its root
  and is self-contained: every `$ref` starts with `#`, and there is no
  `$dynamicRef`. Each equals the content of its file in `schemas/`.
- No call in steps 2 and 3 raises an error in the SDK client; the SDK
  returns `structuredContent` for each successful call.
- In step 3 every result has `isError` true and `data` null and its
  diagnostic codes are `mcp-context-serving.invalid-argument` (twice),
  `mcp-context-serving.item-not-found` (twice), the validation codes of
  the draft (with `data.outcome` `invalid`, so `data` is not null for
  `validate`), and `ontology.unknown-concept`.
- The second client accepts every result of steps 2 and 3, including the
  `isError` results, and no client made a network request.
- Every result's `apiVersion` is `mcp.processkit.projectious.work/v2`.

Covers: PK-MCP-058, PK-MCP-093, PK-MCP-094, PK-MCP-066, PK-PROD-004.

## 14. Selection pins the stdio server and the CLI

Preconditions: the governed project with `profiles = ["service",
"documentation", "operations"]` and a Standard `on-call` with
applicability `["operations"]` and trigger `ticket`, and the table:

```toml
[selection]
profiles = ["service"]
languages = ["operations"]
```

For step 5, a shared server (`access-control@v1`) serving the same
repository, principal A may read everything.

Steps:

1. Run `processkit mcp serve --stdio` without `--profile`; connect twice
   and record the briefing.
2. Call `get_context(task="ticket")` and
   `get_context(task="ticket", excluded=true)`, and run
   `processkit get context --task ticket -o json` and
   `processkit get context --task ticket --excluded -o json`.
3. Call `list(kind="Standard")` and run `processkit get Standard -o json`.
4. Call `get(kind="Standard", name="doc-style")` and
   `explain(kind="Standard", name="doc-style")`.
5. As A on the shared server without `--profile`, call
   `get_context(task="ticket")` and connect for the briefing.
6. Set `languages = ["cobol"]` and run `processkit validate -o json`,
   `processkit mcp serve --stdio`, and `processkit get context -o json`.

Expected results:

- 1: both briefings are byte-identical, carry the line `Pinned profiles:
  operations, service`, and index `always-on`, `on-call`, `release-rules`,
  `ticket-handling`, `triage-ticket`, and `issue-tracker`, not
  `doc-style`.
- 2: each MCP result equals the CLI result's `data` and diagnostics.
  `on-call` is an entry with a `profile` basis `operations`; `doc-style`
  is never an entry; `excluded.pinned` has `count` 1 and a `reference`
  equal to the sha256 of `["operations","service"]` in RFC 8785; there is
  no `excluded.selection` (no exclusion is declared). With `excluded`
  true, `doc-style` is in `excluded.items` with reason `pinned-profile`.
- 3: `doc-style` is not listed; the CLI and MCP results are equal.
- 4: `get` returns `doc-style`; `explain` reports `withinPin` false,
  `withinSelection` false, and `exclusionReason` null.
- 5: the shared server applies no selection: there is no `Pinned
  profiles:` line, `doc-style` appears in the index and, with reason
  `profile`, nowhere (it has a `trigger` basis `ticket` and no filter
  applies, so it is an entry), and the result has no `excluded.pinned`.
- 6: `validate` fails (exit code 1) with
  `mcp-context-serving.selection-unknown-profile`, evidence
  `{profile: "cobol", key: "languages"}`; `mcp serve --stdio` refuses to
  start with the same code (exit code 1); `get context` fails with it.

Covers: PK-MCP-095, PK-MCP-096, PK-MCP-097, PK-MCP-100, PK-MCP-052,
PK-MCP-055, PK-MCP-065, PK-MCP-072, PK-CLI-007 (cli@v2).

## 15. Exclusions with a reason

Preconditions: the governed project; `triage-ticket` has `spec.final`
true; a governing repository `downstream-check` that declares the governed
project as its only upstream (fetched and locked after each step that
commits the project).

Steps:

1. Add to the project:

   ```toml
   [[selection.exclude]]
   item = "Standard/release-rules"
   reason = "This project ships no releases."
   ```

   Commit, start `processkit mcp serve --stdio`, read the briefing, call
   `get_context(task="release checklist ticket", profiles=["service"])`,
   the same with `excluded=true`, `list(kind="Standard")`,
   `list(kind="Standard", excluded=true, limit=2)`, and
   `explain(kind="Standard", name="release-rules")`.
2. Run `processkit validate -o json` in the project.
3. In `downstream-check`, run `processkit fetch`,
   `processkit lock --update`, and `processkit get Standard -o json`.
4. Add an exclusion of `Skill/triage-ticket` (final) and one of
   `Standard/missing`. Run `processkit validate -o json`, then call
   `get_context(task="ticket triage")` over stdio.
5. Add a second exclusion of `Standard/release-rules`; run
   `processkit validate -o json`.

Expected results:

- 1: the briefing index does not list `release-rules`. Without
  `excluded`, the results carry `excluded.selection` with `count` 1 (for
  `get_context` and for `list`) and `digest` equal to `sha256:` and the
  hex SHA-256 of `["Standard/release-rules"]` in RFC 8785, and
  `release-rules` appears in no entry and in no `excluded.items`. With
  `excluded=true`, `release-rules` is in `excluded.items` with reason
  `selection` (not `profile`), and in `list` it counts against `limit=2`.
  `explain` reports `withinSelection` false and `exclusionReason` `This
  project ships no releases.`. No result has `excluded.pinned`.
- 2: validation succeeds; `release-rules` is validated like every item.
- 3: `downstream-check` lists `release-rules`: the selection does not
  change what the project provides downstream.
- 4: validation fails (exit code 1) with
  `mcp-context-serving.exclusion-final` for `Skill/triage-ticket` and
  reports `mcp-context-serving.exclusion-unknown-item` as a warning for
  `Standard/missing`. Over stdio, `triage-ticket` is still an entry
  (the exclusion is not applied), the result carries both codes as
  warnings with `isError` false, and `excluded.selection.digest` covers
  `["Standard/missing","Standard/release-rules"]`.
- 5: validation fails with `cli.config-invalid-value`.

Covers: PK-MCP-095, PK-MCP-096, PK-MCP-098, PK-MCP-099, PK-MCP-101,
PK-MCP-065, PK-MCP-073.

## 16. `--profile` within and outside the selection

Preconditions: the governed project with `[selection] profiles =
["service"]`.

Steps:

1. Run `processkit mcp serve --stdio --profile documentation`.
2. Run `processkit mcp serve --stdio --profile marketing`.
3. Run `processkit mcp serve --stdio --profile service`, read the
   briefing, and call `get_context(task="ticket")`.
4. While the server of step 3 runs, change the selection to
   `profiles = ["documentation"]` and call `get_context(task="ticket")`.
5. Remove `[selection]`, run `processkit mcp serve --stdio --profile
   documentation`, and call `get_context(task="ticket")`.

Expected results:

- 1: the process exits with code 2 and
  `mcp-context-serving.profile-outside-selection`, evidence
  `{profile: "documentation"}`.
- 2: exit code 2 with `mcp-context-serving.unknown-profile` (checked
  first).
- 3: the server starts; the briefing line is `Pinned profiles: service`.
- 4: the call fails with `mcp-context-serving.profile-outside-selection`
  and `isError` true.
- 5: the server starts and pins `documentation` as in v1 behaviour.

Covers: PK-MCP-097, PK-MCP-075, PK-MCP-051.

## Verified by component tests only
"""),
("""- **PK-MCP-079:** journeys observe the cache key's form, equality, and
  change; recomputing the exact preimage needs the generation's file
  digests, which an assembly test computes directly.""",
"""- **PK-MCP-079:** journeys observe the cache key's form, equality, and
  change; recomputing the exact preimage needs the generation's file
  digests, which an assembly test computes directly.
- **PK-MCP-093 (equivalence):** that each `output-<tool>.schema.json`
  accepts exactly the documents described by `tool_results` and the
  tool's data schema is checked by a schema test over a corpus of valid
  and invalid documents for every tool; journeys 4 and 13 observe the
  published schemas and their use."""),
]
