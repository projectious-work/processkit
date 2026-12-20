# PK1-P3 — traceability matrix

Cycle: roadmap phase PK1-P3 (serve personalized context over MCP), stdio
transport. Baseline and ambiguities (E-01 to E-03, N-01 to N-26):
[`baseline.md`](baseline.md). Work packages (WP3-01 to WP3-13) and waves:
[`plan.md`](plan.md).

## Counts

| Source | Requirements | In scope | In scope (part) | Deferred | Not applicable |
|---|---|---|---|---|---|
| `mcp-context-serving@v1` | 81 | 59 | 20 | 2 | 0 |
| `security@v1` | 27 | 0 | 14 | 13 | 0 |
| handed over from PK1-P2 | 15 | 12 | 3 | 0 | 0 |
| **Total** | 123 | 71 | 37 | 15 | 0 |

108 of 123 rows are in scope, 37 of them in part. Deferred by phase: PK1-P4 2,
PK1-P5 11, PK1-P8 2. No row is "not applicable": every requirement of the two
versions is owned by this phase or by a named later phase.

In-scope rows per work package: WP3-01 4, WP3-02 3, WP3-03 9, WP3-04 19,
WP3-05 8, WP3-06 5, WP3-07 9, WP3-08 4, WP3-09 6, WP3-10 13, WP3-11 6, WP3-12
9, WP3-13 13.

## How the IDs were extracted

- Source: `spec/mcp-context-serving/v1/requirements.md` and
  `spec/security/v1/requirements.md` at commit `ec7fb6eb` (both frozen;
  `sha256sum -c FREEZE.sha256` passes; tags `spec/mcp-context-serving/v1`
  and `spec/security/v1`).
- A requirement is a list item that starts with
  `- **PK-<AREA>-<NNN>:**`. HTML comments (basis markers) were removed
  first. IDs that a file only mentions are not rows.
- Handed-over rows: the two rows of
  `dev-notes/cycles/PK1-P2/traceability.md` that are "deferred to PK1-P3"
  (PK-STD-005, PK-CLI-007), the rows named in the task (PK-CLI-001,
  PK-CLI-040, PK-CLI-041), and every row classified "in scope (part)"
  whose classification names P3. The `security@v1` rows among them are
  not repeated; they are in the security table. Their gist comes from the
  owning `requirements.md`.
- Check (script assertion, run when this file was generated): 81 + 27 +
  15 = 123 IDs; every extracted ID has exactly one row; no row has an ID
  that was not extracted; the 15 handed-over IDs equal the set selected
  from the PK1-P2 matrix.
- The gist is the first sentence of the requirement, cut at about 110
  characters; the requirement text in the specification is authoritative.
- Journeys come from the `Covers:` lines of each `journeys.md`, written
  `<slug>/J<n>` (`mcp` is `mcp-context-serving`). "Component test only"
  repeats the section "Verified by component tests only".

## Reading the columns

- **Classification:** "in scope" means this cycle delivers the whole
  requirement, or the whole remainder of a handed-over row. "In scope
  (part)" names what this cycle delivers and which phase adds the rest.
  "Deferred to PK1-Px" carries rationale and authority. For `security@v1`
  the classification also names the phase that owns the requirement.
- **Work package:** the one owning work package. Another work package
  may contribute; the verification column then names it.
- **Verification:** acceptance journeys belong to the acceptance track
  and are black-box. A journey marked (P5) or (P8) runs whole in that
  phase. Of the other journeys, these steps wait for a later phase:
  mcp/J2 step 2b and mcp/J9 lock and fetch steps (P4); mcp/J8 steps 4 to
  6, mcp/J10 step 2 and variant b, security/J5 steps 2 and 3 (P5);
  security/J2 upstream half, security/J5 step 4, security/J8 steps 6 and
  7 (P4); security/J8 steps 1 to 4 (P8). The path after "unit/component"
  is where the implementation track writes the test first. After
  implementation the column names the test files that exist: the planned
  `tests/component` and `tests/conformance` directories are folded into
  `tests/unit` (implementation log, wave 0). Findings returned later are
  covered by `tests/unit/mcp/test_integration_loop_1.py`,
  `tests/unit/mcp/test_shutdown.py`, and
  `tests/unit/serving/test_verification_round_1.py`.

## `mcp-context-serving@v1`

| ID | Gist | Component | Classification | Work package | Verification |
|---|---|---|---|---|---|
| PK-PROD-004 | processkit shall use MCP as the agent interface | mcp adapter, conformance | in scope (part): every agent capability over stdio MCP, no harness files; the shared-server transport is P5 | WP3-13 | journey mcp/J1; unit/component: tests/unit/conformance/test_mcp_conformance.py |
| PK-PROD-014 | processkit shall be able to carry, in the level-0 briefing, the always-on rules a project would otherwise … | core.serving (briefing, catalog) | in scope | WP3-07 | journey mcp/J1, mcp/J3; unit/component: tests/unit/serving/test_briefing.py |
| PK-PROD-023 | processkit shall not generate harness-specific outputs such as instruction files, skill directories, plugin … | conformance (absence check) | in scope | WP3-13 | journey mcp/J1; unit/component: tests/unit/conformance/test_mcp_conformance.py |
| PK-PROD-025 | processkit shall not proxy, aggregate, or invoke other MCP servers | conformance (absence and no-network check) | in scope | WP3-13 | journey mcp/J4; unit/component: tests/unit/conformance/test_mcp_conformance.py |
| PK-PROD-022 | processkit shall not write repository content over MCP in v1 | conformance (read-only check) | in scope | WP3-13 | journey mcp/J4; unit/component: tests/unit/conformance/test_mcp_conformance.py |
| PK-MCP-001 | When started with `processkit mcp serve --stdio`, the MCP server shall serve exactly one repository working copy | mcp.serve (composition root) | in scope | WP3-12 | journey mcp/J1; unit/component: tests/unit/mcp/test_stdio_process.py, tests/unit/mcp/test_shutdown.py |
| PK-MCP-002 | The shared server, specified in `access-control@v1`, shall be the only network transport of the MCP server | mcp.serve | in scope (part): the stdio server opens no listener and no outbound connection; the shared server as the only network transport is P5 (access-control@v1) | WP3-12 | journey mcp/J1; unit/component: tests/unit/mcp/test_stdio_process.py, tests/unit/mcp/test_shutdown.py |
| PK-MCP-003 | The MCP server shall be read-only | mcp.handlers, mcp.manifest | in scope | WP3-10 | journey mcp/J4; unit/component: tests/unit/mcp/test_endpoint.py |
| PK-PROD-008 | The MCP server shall provide a bounded level-0 briefing at connection time and shall let the agent request … | core.serving (briefing) | in scope | WP3-07 | journey mcp/J1, mcp/J3; unit/component: tests/unit/serving/test_briefing.py |
| PK-MCP-010 | The briefing shall contain, in this order: the rules of always-on standards; a level-0 index of the … | core.serving (briefing) | in scope | WP3-07 | journey mcp/J1, mcp/J5; unit/component: tests/unit/serving/test_briefing.py |
| PK-MCP-011 | The briefing shall stay within a configured size budget | core.serving (briefing) | in scope | WP3-07 | journey mcp/J5; unit/component: tests/unit/serving/test_briefing.py |
| PK-MCP-012 | The MCP server shall produce a byte-identical briefing across connections for one principal and one resolved … | core.serving (briefing) | in scope | WP3-07 | journey mcp/J5; unit/component: tests/unit/serving/test_briefing.py |
| PK-MCP-020 | When `get_context` is called, the MCP server shall return the items that apply to the given arguments, ranked … | core.serving (matching, assembly) | in scope | WP3-04 | journey mcp/J1; unit/component: tests/unit/serving/test_matching.py |
| PK-MCP-021 | The MCP server shall serve every kind through `list` and `get` with the same selector grammar and disclosure … | mcp.handlers over core.operations | in scope | WP3-10 | journey mcp/J3; unit/component: tests/unit/mcp/test_endpoint.py |
| PK-MCP-022 | When `validate` is called, the MCP server shall validate the draft content passed as an argument and shall … | mcp.handlers over core.operations (validate) | in scope | WP3-10 | journey mcp/J4; unit/component: tests/unit/mcp/test_endpoint.py |
| PK-MCP-023 | The MCP server shall make every item available as an MCP resource at `processkit://<namespace>/<kind>/<name>` | core.serving (catalog) | in scope | WP3-05 | journey mcp/J3; unit/component: tests/unit/serving/test_listing_pin.py |
| PK-MCP-024 | The tool names, descriptions, and schemas of the MCP server shall be fixed by the release | generator, mcp.manifest | in scope | WP3-01 | journey mcp/J4; unit/component: tests/unit/kernel/test_jcs_numbers.py, tests/unit/generator/test_mcp_tools.py, tests/unit/test_architecture.py |
| PK-MCP-044 | When `get_context` or `list` leaves out an item because of its profiles or its applicability, the MCP server … | core.serving (assembly, listing) | in scope | WP3-04 | journey mcp/J1, mcp/J6 (P5); unit/component: tests/unit/serving/test_matching.py; list half in WP3-05 |
| PK-MCP-045 | The MCP server shall report excluded items only when the caller may read them | core.serving (assembly, listing) | in scope (part): rule implemented against the access set and tested with a restricting fake; journey 6 with real principals is P5 | WP3-04 | journey mcp/J6 (P5); unit/component: tests/unit/serving/test_matching.py |
| PK-MCP-043 | processkit shall provide the MCP server as a foreground server process together with the health contract of … | mcp.serve | in scope | WP3-12 | journey mcp/J10; unit/component: tests/unit/mcp/test_stdio_process.py, tests/unit/mcp/test_shutdown.py |
| PK-MCP-046 | The MCP server shall report its health as exactly one of the states `healthy`, `degraded`, and `blocked` | core.serving (health) | in scope | WP3-08 | journey mcp/J10; unit/component: tests/unit/serving/test_listing_pin.py (health) |
| PK-MCP-047 | If a health check is unavailable or cannot run, then the MCP server shall not count that check as a success | core.serving (health) | in scope | WP3-08 | journey mcp/J10; unit/component: tests/unit/serving/test_listing_pin.py (health) |
| PK-MCP-048 | The MCP server shall give every diagnostic a stable code, a severity, a scope, evidence, and a next action | core.kernel (diagnostic catalog) | in scope | WP3-01 | journey mcp/J10; unit/component: tests/unit/kernel/test_jcs_numbers.py, tests/unit/generator/test_mcp_tools.py, tests/unit/test_architecture.py; baseline N-03 |
| PK-MCP-049 | The MCP server shall bound every `list` result by a documented result limit | core.serving (listing) | in scope | WP3-05 | journey mcp/J7; unit/component: tests/unit/serving/test_listing_pin.py; list limit delivered in P2 as consumed contract; P3 owns it |
| PK-MCP-050 | While the served generation is unchanged, the MCP server shall order `list` results and produce cursors … | core.serving (listing) | in scope | WP3-05 | journey mcp/J7; unit/component: tests/unit/serving/test_listing_pin.py; cursor delivered in P2 as consumed contract; P3 owns it |
| PK-PROD-006 | processkit shall assemble context per request from the repository revision, the resolved inheritance lock, … | core.serving (assembly) | in scope (part): revision, access set, and arguments; the resolved lock as input arrives through the Upstreams port in P4 | WP3-04 | journey mcp/J2; unit/component: tests/unit/serving/test_matching.py |
| PK-PROD-007 | processkit shall assemble context deterministically: equal inputs shall produce byte-identical output, … | core.serving (assembly, cache) | in scope | WP3-04 | journey mcp/J2; unit/component: tests/unit/serving/test_matching.py |
| PK-MCP-030 | The MCP server shall use as assembly inputs the working-copy revision, the lock, the caller's access set, and … | core.serving (assembly) | in scope (part): the lock input is null until P4 | WP3-04 | journey mcp/J2; unit/component: tests/unit/serving/test_matching.py |
| PK-MCP-031 | When given equal inputs, the MCP server shall produce byte-identical results | core.serving (assembly) | in scope | WP3-04 | journey mcp/J2; unit/component: tests/unit/serving/test_matching.py |
| PK-MCP-032 | The MCP server shall cache assembled results under a key derived from content digests, the lock digest, the … | core.serving (cache) | in scope (part): invalidation on revision, access set, and arguments; on a lock change with P4 (journey 2 step 2b) | WP3-06 | journey mcp/J2; unit/component: tests/unit/serving/test_session.py |
| PK-MCP-033 | The MCP server shall report the cache key and the revision in every assembled result, so callers and tests … | core.serving (assembly, cache) | in scope | WP3-06 | journey mcp/J1, mcp/J2; unit/component: tests/unit/serving/test_session.py |
| PK-MCP-034 | In v1, the MCP server shall limit argument matching to declared triggers, profiles, labels, and paths | core.serving (matching) | in scope | WP3-04 | component test only; unit/component: tests/unit/serving/test_matching.py |
| PK-MCP-051 | Where `processkit mcp serve` is started with one or more `--profile <name>` options, the MCP server shall pin … | mcp.serve, adapters.pin_static | in scope (part): `--profile` on `--stdio`; `--http` is P5 | WP3-12 | journey mcp/J8; unit/component: tests/unit/mcp/test_stdio_process.py, tests/unit/mcp/test_shutdown.py |
| PK-MCP-052 | While profiles are pinned, the MCP server shall include in `get_context` and `list` results only items within … | core.serving (profiles, assembly, listing, briefing) | in scope | WP3-04 | journey mcp/J1, mcp/J8; unit/component: tests/unit/serving/test_matching.py; listing in WP3-05, briefing in WP3-07 |
| PK-MCP-053 | While profiles are pinned, when a caller passes a `profiles` argument, the MCP server shall narrow the result … | core.serving (profiles) | in scope | WP3-03 | journey mcp/J8; unit/component: tests/unit/serving/test_arguments.py, tests/unit/serving/test_profiles.py |
| PK-MCP-054 | The MCP server shall apply pinned profiles after access rules | core.serving (assembly) | in scope (part): order access, pin, caller profiles, tested with a restricting fake; journey 8 step 4 is P5 | WP3-04 | journey mcp/J8; unit/component: tests/unit/serving/test_matching.py |
| PK-MCP-055 | While profiles are pinned, the briefing shall name the pinned profiles and the resolved revision | core.serving (briefing) | in scope | WP3-07 | journey mcp/J8; unit/component: tests/unit/serving/test_briefing.py |
| PK-MCP-056 | The MCP server shall treat the pinned profile set as part of the normalized arguments, so that it enters … | core.serving (arguments) | in scope | WP3-03 | journey mcp/J8; unit/component: tests/unit/serving/test_arguments.py, tests/unit/serving/test_profiles.py |
| PK-MCP-057 | Where the shared server's operator configuration binds a group to default pinned profiles, the shared server … | shared server | deferred to PK1-P5: group default pins exist only on the shared server; authority: cycle scope, hand-off table of baseline.md; the `PinPolicy` port is delivered now | — | journey mcp/J8; in the receiving phase |
| PK-MCP-040 | The MCP server shall enforce size, concurrency, and time limits on requests, and shall bound the size of … | mcp.scheduler, mcp.framing | in scope | WP3-11 | journey mcp/J11 (P5); unit/component: tests/unit/mcp/test_scheduler.py; size check in WP3-09 |
| PK-MCP-041 | The MCP server shall not share request context between concurrent requests and shall not leak data or … | mcp.scheduler, core.serving (session) | in scope (part): no shared request state between concurrent stdio requests; isolation between callers (journey 11) is P5 | WP3-11 | journey mcp/J6 (P5), mcp/J11 (P5); unit/component: tests/unit/mcp/test_scheduler.py |
| PK-MCP-042 | When the working copy, the lock, or the local cache changes, the MCP server shall detect the change and serve … | core.serving (snapshot) | in scope (part): working-copy changes; lock and upstream-copy changes arrive with P4 (journey 9 lock and fetch steps) | WP3-02 | journey mcp/J2, mcp/J7, mcp/J9; unit/component: tests/unit/serving/test_snapshot.py |
| PK-MCP-058 | The MCP server shall return the result of every tool call as `structuredContent` that validates against … | mcp.results | in scope | WP3-09 | journey mcp/J1; unit/component: tests/unit/mcp/test_protocol_layer.py |
| PK-MCP-059 | The `data` member of a tool result shall validate against the schema that `interfaces.yaml` lists for the … | mcp.results, core.operations | in scope | WP3-10 | journey mcp/J1; unit/component: tests/unit/mcp/test_endpoint.py |
| PK-MCP-060 | Every entry of a `get_context` or `list` result shall carry the item's identity, its trust class … | core.serving (assembly) | in scope | WP3-04 | journey mcp/J1; unit/component: tests/unit/serving/test_matching.py |
| PK-MCP-061 | The `level` argument of `get_context` shall accept 0 and 1 and shall default to 0 | core.serving (arguments) | in scope | WP3-03 | journey mcp/J3; unit/component: tests/unit/serving/test_arguments.py, tests/unit/serving/test_profiles.py; `get` half delivered in P2 as consumed contract; P3 owns it |
| PK-MCP-062 | The documented default `limit` of `list` shall be 50, or the operator maximum `mcp.list-max-items` when that … | core.serving (listing) | in scope | WP3-05 | journey mcp/J7; unit/component: tests/unit/serving/test_listing_pin.py |
| PK-MCP-063 | The MCP server shall make a `list` cursor an opaque string that depends only on the generation, the … | core.serving (listing, catalog) | in scope | WP3-05 | journey mcp/J7; unit/component: tests/unit/serving/test_listing_pin.py; baseline E-01 |
| PK-MCP-064 | The `content` argument of `validate` shall be a string that holds the complete draft text in the draft form … | mcp.handlers over core.operations (validate) | in scope | WP3-10 | journey mcp/J4; unit/component: tests/unit/mcp/test_endpoint.py |
| PK-MCP-065 | The `explain` result shall carry the item at level 0 with its full `status` and an `applicability` member … | core.operations (describe) | in scope | WP3-05 | journey mcp/J3; unit/component: tests/unit/serving/test_listing_pin.py; `withinPin` added to the P2 operation |
| PK-MCP-066 | The MCP server shall support the MCP protocol versions, the tool annotations, and the tool contract version … | mcp.protocol, mcp.manifest | in scope | WP3-09 | journey mcp/J4; unit/component: tests/unit/mcp/test_protocol_layer.py |
| PK-MCP-067 | When a resource `processkit://<namespace>/<kind>/<name>` is read, the MCP server shall return one JSON text … | core.serving (catalog) | in scope | WP3-05 | journey mcp/J3; unit/component: tests/unit/serving/test_listing_pin.py; MCP methods in WP3-10 |
| PK-MCP-068 | Where the MCP server offers prompts, it shall name the prompt of a Skill or ProcessSpecification by the … | core.serving (catalog) | in scope | WP3-05 | journey mcp/J3; unit/component: tests/unit/serving/test_listing_pin.py; MCP methods in WP3-10 |
| PK-MCP-082 | When `get_context` is called, the MCP server shall select each readable item of the requested kinds that has … | core.serving (matching) | in scope | WP3-04 | journey mcp/J1, mcp/J3; unit/component: tests/unit/serving/test_matching.py |
| PK-MCP-083 | The MCP server shall order `get_context` entries by tier of their most shared basis (`always-on`, then … | core.serving (matching) | in scope | WP3-04 | journey mcp/J1; unit/component: tests/unit/serving/test_matching.py |
| PK-MCP-084 | The MCP server shall report every match basis of an entry, each with its type and the declared value that … | core.serving (matching) | in scope | WP3-04 | journey mcp/J1; unit/component: tests/unit/serving/test_matching.py |
| PK-MCP-078 | Before assembly, the MCP server shall normalize the arguments by the rules in `interfaces.yaml` … | core.serving (arguments) | in scope | WP3-03 | journey mcp/J2; unit/component: tests/unit/serving/test_arguments.py, tests/unit/serving/test_profiles.py |
| PK-MCP-079 | The MCP server shall form the cache key as `sha256:` followed by 64 lowercase hexadecimal digits of the … | core.serving (cache key) | in scope | WP3-06 | component test only; unit/component: tests/unit/serving/test_session.py |
| PK-MCP-080 | The MCP server shall take the caller's access set, and the access-set digest of the cache key, from … | core.serving (session) | in scope (part): one access set per request, digest in the key, no time input; the request-time clock reading is P5 | WP3-06 | journey mcp/J2; unit/component: tests/unit/serving/test_session.py |
| PK-MCP-086 | When the MCP server answers a `get_context` or `list` call from its cache, it shall write an operational log … | core.serving (cache) | in scope | WP3-06 | journey mcp/J2; unit/component: tests/unit/serving/test_session.py |
| PK-MCP-090 | processkit shall read the profiles a repository declares from the top-level key `profiles` of … | core.serving (profiles) | in scope (part): profiles of the serving repository; profiles of locked upstreams P4 | WP3-03 | journey mcp/J8; unit/component: tests/unit/serving/test_arguments.py, tests/unit/serving/test_profiles.py |
| PK-MCP-074 | An item shall be within a profile set if it declares no `spec.applicability`, if its … | core.serving (profiles) | in scope | WP3-03 | journey mcp/J8; unit/component: tests/unit/serving/test_arguments.py, tests/unit/serving/test_profiles.py |
| PK-MCP-075 | If `processkit mcp serve` is started with a `--profile` that is not a known profile, then processkit shall … | core.serving (profiles), mcp.serve | in scope | WP3-03 | journey mcp/J8; unit/component: tests/unit/serving/test_arguments.py, tests/unit/serving/test_profiles.py; start refusal in WP3-12 |
| PK-MCP-076 | While profiles are pinned, the profile filter of `get_context` shall be the intersection of the `profiles` … | core.serving (profiles) | in scope | WP3-03 | journey mcp/J8; unit/component: tests/unit/serving/test_arguments.py, tests/unit/serving/test_profiles.py |
| PK-MCP-077 | The shared server shall read group default pinned profiles from the operator key `mcp.group-profiles` | mcp.serve | in scope (part): the stdio server does not apply `mcp.group-profiles`; every other clause is P5 | WP3-12 | journey mcp/J8; unit/component: tests/unit/mcp/test_stdio_process.py, tests/unit/mcp/test_shutdown.py |
| PK-MCP-072 | While profiles are pinned, every `get_context` and `list` result shall carry `excluded.pinned` with the count … | core.serving (assembly, listing) | in scope | WP3-04 | journey mcp/J8; unit/component: tests/unit/serving/test_matching.py; list half in WP3-05 |
| PK-MCP-073 | The MCP server shall report an item that the profile filter of `get_context` leaves out with the reason … | core.serving (assembly, listing) | in scope | WP3-04 | journey mcp/J8; unit/component: tests/unit/serving/test_matching.py; list paging in WP3-05; baseline N-04 |
| PK-MCP-091 | In PK-MCP-045 and PK-MCP-072, the MCP server shall treat an item as readable if the caller holds the verb … | core.serving (assembly) | in scope | WP3-04 | journey mcp/J6 (P5); unit/component: tests/unit/serving/test_matching.py |
| PK-MCP-069 | processkit shall read the briefing budget from the key `briefing.budget-bytes` of `processkit.toml`, in UTF-8 … | core.serving (briefing), core.config | in scope | WP3-07 | journey mcp/J5; unit/component: tests/unit/serving/test_briefing.py |
| PK-MCP-070 | The MCP server shall build the briefing in the text form of `interfaces.yaml` (`briefing.format`) | core.serving (briefing) | in scope | WP3-07 | journey mcp/J1, mcp/J5; unit/component: tests/unit/serving/test_briefing.py |
| PK-MCP-071 | The MCP server shall read the request limits only from the operator keys listed in `interfaces.yaml` … | mcp.scheduler, core.config | in scope (part): limits read from operator keys only; the order after authentication on the shared server is P5 | WP3-11 | journey mcp/J11 (P5); unit/component: tests/unit/mcp/test_scheduler.py |
| PK-MCP-081 | If a request exceeds a request limit, then the MCP server shall answer with a JSON-RPC error response that … | mcp.results (rpc error), mcp.scheduler | in scope (part): JSON-RPC error, one diagnostic, 8192 bytes, keeps serving; HTTP status and `Retry-After` are P5 | WP3-09 | journey mcp/J11 (P5); unit/component: tests/unit/mcp/test_protocol_layer.py; limit triggers in WP3-11 |
| PK-MCP-085 | Every diagnostic of the MCP server shall have the shape of cli@v1 `schemas/diagnostic.schema.json` | mcp.results, core.kernel | in scope | WP3-10 | journey mcp/J10; unit/component: tests/unit/mcp/test_endpoint.py |
| PK-MCP-088 | The MCP server shall expose its health report as the MCP resource `processkit:health`, which validates … | core.serving (health), mcp.handlers | in scope (part): resource `processkit:health` over stdio; `GET /healthz` is P5 | WP3-08 | journey mcp/J10; unit/component: tests/unit/serving/test_listing_pin.py (health) |
| PK-MCP-089 | The MCP server shall run the health checks listed in `interfaces.yaml` (`health.checks`) when health is read | core.serving (health) | in scope (part): five checks; `lock` and `upstreams-fetched` are evaluated through the Upstreams port, real evaluation P4 | WP3-08 | journey mcp/J10; unit/component: tests/unit/serving/test_listing_pin.py (health) |
| PK-MCP-092 | The MCP server shall check the working copy, the lock, and the local cache for changes at the start of each … | core.serving (snapshot) | in scope | WP3-02 | journey mcp/J9; unit/component: tests/unit/serving/test_snapshot.py |
| PK-MCP-087 | The MCP server shall give every `get_context` and `list` entry a trust class: `instruction` for a valid … | core.serving (assembly) | in scope | WP3-04 | journey mcp/J1; unit/component: tests/unit/serving/test_matching.py; trust class per entry delivered in P2; P3 owns it |
| PK-PERF-001 | The MCP server should take under two seconds from stdio startup to a served briefing for a repository with … | performance smoke | in scope (part): design target and a smoke measurement on the development host; the release measurement is P8 | WP3-13 | journey mcp/J12 (P8); unit/component: tests/unit/conformance/test_mcp_conformance.py; tools/perf/mcp_smoke.py; not a gate |
| PK-PERF-002 | For that repository, the MCP server should answer a cached `get_context` within 50 ms and an uncached one … | performance smoke | in scope (part): design target and a smoke measurement on the development host; the release measurement is P8 | WP3-13 | journey mcp/J12 (P8); unit/component: tests/unit/conformance/test_mcp_conformance.py; tools/perf/mcp_smoke.py; not a gate |
| PK-PERF-003 | The shared server should sustain 50 concurrent principals on one host with these latencies | shared server | deferred to PK1-P5: concurrency of principals on the shared server; authority: cycle scope, hand-off table of baseline.md | — | journey mcp/J12 (P8); in the receiving phase |
| PK-PERF-004 | The release process shall measure PK-PERF-001 to PK-PERF-003 by the method in `interfaces.yaml` … | release process | in scope (part): seeded corpus generator and measurement script; measurement on the reference host and release evidence are P8 | WP3-13 | journey mcp/J12 (P8); unit/component: tests/unit/conformance/test_mcp_conformance.py; tools/perf/ |

## `security@v1`

| ID | Gist | Component | Classification | Work package | Verification |
|---|---|---|---|---|---|
| PK-SEC-001 | processkit shall treat content from the repository and its upstreams as untrusted data | conformance | in scope (part): owner P2 (CLI); P3 adds the MCP steps: tool definitions, briefing, and resources are unchanged by content; access rules of other repositories P5 | WP3-13 | journey security/J1, security/J2, security/J4; unit/component: tests/unit/conformance/test_mcp_conformance.py |
| PK-SEC-002 | processkit shall label served content with its kind and provenance so an agent can distinguish an … | mcp.results, core.serving | in scope (part): owner P2 (served items); P3 adds the MCP surfaces `get_context`, `list`, `get`, `explain`, resources, briefing index (baseline N-06) | WP3-10 | journey security/J4; unit/component: tests/unit/mcp/test_endpoint.py |
| PK-SEC-003 | processkit shall not execute content, run scripts from skills, evaluate templates with code, or follow URLs … | conformance | in scope (part): owner P2; P3 re-verifies over MCP (skill script returned as labelled content, no execution, no URL followed) | WP3-13 | journey security/J4; unit/component: tests/unit/conformance/test_mcp_conformance.py |
| PK-SEC-004 | processkit shall apply size limits to its inputs | mcp.framing, mcp.jsonrpc | in scope (part): owner P2 (parser limits); P3 adds the MCP request size limit, malformed JSON-RPC, and drafts of the `validate` tool | WP3-09 | journey security/J3; unit/component: tests/unit/mcp/test_protocol_layer.py |
| PK-SEC-017 | processkit shall let request and parser limits be configured only through operator configuration and the … | mcp.serve, core.config | in scope (part): owner P2 (configuration); P3 consumes the request limits from operator configuration only; `mcp serve` has no limit option; transport limits P5 | WP3-11 | journey security/J3; unit/component: tests/unit/mcp/test_scheduler.py |
| PK-SEC-019 | processkit shall read request and parser limits only from operator configuration in v1 | core.config | in scope (part): owner P2 (N-21 reading); P3 consumes the four `mcp.*` limits; `transport.*` P5 | WP3-11 | journey security/J3; unit/component: tests/unit/mcp/test_scheduler.py; baseline N-01 |
| PK-SEC-020 | Each limit key of `interfaces.yaml` (`limits`) shall have the default and the release-defined ceiling listed … | core.config, mcp.scheduler | in scope (part): range check delivered whole in P2 (F-05); P3 enforces the effective `mcp.*` values and never disables a limit; `transport.*` P5 | WP3-11 | journey security/J3, security/J9; unit/component: tests/unit/mcp/test_scheduler.py |
| PK-SEC-021 | When processkit reads a repository file, a file of the local cache, draft content, or a configuration file, … | mcp.framing, core.operations (validate) | in scope (part): owner P2; P3 checks the request size before parsing and passes drafts of the `validate` tool to the same bounded reader | WP3-09 | journey security/J3; unit/component: tests/unit/mcp/test_protocol_layer.py |
| PK-SEC-022 | For each input that fails a limit or a syntax check, processkit shall report exactly one diagnostic and shall … | mcp.results | in scope (part): owner P2; P3: one diagnostic per rejected MCP request, no request content in errors or logs | WP3-09 | journey security/J3; unit/component: tests/unit/mcp/test_protocol_layer.py |
| PK-SEC-005 | processkit shall not access the network or emit telemetry in default operation | conformance (no-network test) | in scope (part): owner P2; P3 proves `mcp serve --stdio` and `get context` make no connection; `fetch` P4, shared server P5 | WP3-13 | journey security/J4, security/J8; unit/component: tests/unit/conformance/test_mcp_conformance.py |
| PK-SEC-018 | When `processkit lock` runs, processkit shall not access the network | core.operations (lock) | deferred to PK1-P4: `lock` is inheritance@v1; authority: hand-off table of PK1-P2 plan-amendments.md | — | journey security/J8; in the receiving phase |
| PK-SEC-010 | processkit releases shall be signed | release | deferred to PK1-P8: release build and signing; authority: roadmap PK1-P8, PK1-P2 traceability | — | journey security/J8; in the receiving phase |
| PK-SEC-011 | The processkit source repository shall commit its dependency lockfiles | repository | in scope (part): standing obligation: `uv.lock` committed and current, no new runtime dependency (plan section 4); the build gate is P8 | WP3-01 | component test only; unit/component: tests/unit/kernel/test_jcs_numbers.py, tests/unit/generator/test_mcp_tools.py, tests/unit/test_architecture.py; `uv lock --check` |
| PK-SEC-012 | Every security defect shall receive a permanent negative regression test and shall follow coordinated disclosure | repository | in scope (part): standing obligation: a security defect found in this cycle gets a permanent negative test; the gate is P8 | WP3-13 | component test only; unit/component: tests/unit/conformance/test_mcp_conformance.py |
| PK-SEC-030 | Every release artifact shall have a Sigstore bundle, published next to it, that is signed by the release … | release | deferred to PK1-P8: release build and signing; authority: roadmap PK1-P8, PK1-P2 traceability | — | journey security/J8; in the receiving phase |
| PK-SEC-031 | The processkit source repository shall commit `uv.lock` and shall keep the dependency record in … | repository | in scope (part): standing obligation: `docs/dependencies.md` stays equal to `[project].dependencies`; the build gate is P8 | WP3-01 | component test only; unit/component: tests/unit/kernel/test_jcs_numbers.py, tests/unit/generator/test_mcp_tools.py, tests/unit/test_architecture.py; `uv lock --check` |
| PK-SEC-013 | The shared server shall enforce the Origin validation that the MCP specification requires for the HTTP … | shared server | deferred to PK1-P5: applies only to the shared server (`mcp serve --http`); authority: roadmap PK1-P5 lists `security@v1`; `interfaces.yaml` `shared_server_http.transports` (stdio: hardening not applicable) | — | journey security/J6; in the receiving phase |
| PK-SEC-014 | The shared server shall enforce the request-isolation controls that the MCP specification requires for the … | shared server | deferred to PK1-P5: applies only to the shared server (`mcp serve --http`); authority: roadmap PK1-P5 lists `security@v1`; `interfaces.yaml` `shared_server_http.transports` (stdio: hardening not applicable) | — | journey security/J6; in the receiving phase |
| PK-SEC-023 | The shared server shall accept an HTTP request without an `Origin` header, and a request whose `Origin` value … | shared server | deferred to PK1-P5: applies only to the shared server (`mcp serve --http`); authority: roadmap PK1-P5 lists `security@v1`; `interfaces.yaml` `shared_server_http.transports` (stdio: hardening not applicable) | — | journey security/J6; in the receiving phase |
| PK-SEC-024 | The shared server shall use the stateless form of the MCP Streamable HTTP transport | shared server | deferred to PK1-P5: applies only to the shared server (`mcp serve --http`); authority: roadmap PK1-P5 lists `security@v1`; `interfaces.yaml` `shared_server_http.transports` (stdio: hardening not applicable) | — | journey security/J6; in the receiving phase |
| PK-SEC-025 | The shared server shall enforce the transport limits `transport.max-header-bytes`, … | shared server | deferred to PK1-P5: applies only to the shared server (`mcp serve --http`); authority: roadmap PK1-P5 lists `security@v1`; `interfaces.yaml` `shared_server_http.transports` (stdio: hardening not applicable) | — | journey security/J9; in the receiving phase |
| PK-SEC-026 | Every HTTP response that rejects a request by PK-SEC-023, PK-SEC-024, PK-SEC-025, or PK-SEC-027 shall have … | shared server | deferred to PK1-P5: applies only to the shared server (`mcp serve --http`); authority: roadmap PK1-P5 lists `security@v1`; `interfaces.yaml` `shared_server_http.transports` (stdio: hardening not applicable) | — | journey security/J6, security/J9; in the receiving phase |
| PK-SEC-015 | processkit shall not accept a credential value as a command-line argument, shall not place a credential value … | mcp.protocol, mcp.manifest | in scope (part): owner P2 (CLI arguments); P3 adds the discovery responses of the stdio server; `fetch` P4, shared server P5 | WP3-13 | journey security/J5; unit/component: tests/unit/conformance/test_mcp_conformance.py |
| PK-SEC-016 | Where the platform supports owner-only file permissions, processkit shall require owner-only permissions on … | shared server | deferred to PK1-P5: applies only to the shared server (`mcp serve --http`); authority: roadmap PK1-P5 lists `security@v1`; `interfaces.yaml` `shared_server_http.transports` (stdio: hardening not applicable) | — | journey security/J7; in the receiving phase |
| PK-SEC-027 | The shared server shall accept a bearer credential only in the `Authorization` request header | shared server | deferred to PK1-P5: applies only to the shared server (`mcp serve --http`); authority: roadmap PK1-P5 lists `security@v1`; `interfaces.yaml` `shared_server_http.transports` (stdio: hardening not applicable) | — | journey security/J6; in the receiving phase |
| PK-SEC-028 | processkit shall not read, store, or pass credentials for upstream Git sources | core.config, adapters.git | deferred to PK1-P4: the P2 half (source URL with user information) is delivered; Git credentials during `fetch` are P4; authority: PK1-P2 traceability | — | journey security/J5; in the receiving phase |
| PK-SEC-029 | The credential files of PK-SEC-016 shall be the files that operator configuration names for secret material: … | shared server | deferred to PK1-P5: applies only to the shared server (`mcp serve --http`); authority: roadmap PK1-P5 lists `security@v1`; `interfaces.yaml` `shared_server_http.transports` (stdio: hardening not applicable) | — | journey security/J7; in the receiving phase |

## Handed over from PK1-P2

| ID | Gist | Component | Classification | Work package | Verification |
|---|---|---|---|---|---|
| PK-STD-005 | A Standard may be marked always-on | core.serving (briefing) | in scope: handed over (deferred to PK1-P3 in PK1-P2) | WP3-07 | journey content-kinds/J6; unit/component: tests/unit/serving/test_briefing.py |
| PK-CLI-001 | Every command available in both the processkit CLI and the MCP server shall call the same application … | conformance (equivalence suite) | in scope: P3 remainder, equality of CLI and MCP results and diagnostics for every mapped command | WP3-13 | journey cli/J2, cli/J5; unit/component: tests/unit/conformance/test_mcp_conformance.py; baseline E-01 |
| PK-CLI-007 | When `processkit get context` is run, the processkit CLI shall return exactly what the MCP server would … | core.operations (get_context), cli | in scope: handed over (deferred to PK1-P3 in PK1-P2) | WP3-12 | journey cli/J5; unit/component: tests/unit/mcp/test_stdio_process.py, tests/unit/mcp/test_shutdown.py |
| PK-CLI-040 | When a command has an MCP equivalent, the processkit CLI shall map its operands and options to the tool … | cli.requests | in scope: P3 remainder, mapping of `get context` options and the comparison with MCP | WP3-12 | journey cli/J2, cli/J5, cli/J12, cli/J13; unit/component: tests/unit/mcp/test_stdio_process.py, tests/unit/mcp/test_shutdown.py |
| PK-CLI-041 | The processkit CLI shall act as the `local` principal of `access-control@v1` (the operating-system user that … | cli, adapters.access_local | in scope: P3 remainder, `get context` as the local principal | WP3-12 | journey cli/J5; unit/component: tests/unit/mcp/test_stdio_process.py, tests/unit/mcp/test_shutdown.py |
| PK-MODEL-045 | The processkit CLI and the MCP server shall parse selectors with one grammar | core.ontology.selectors | in scope: P3 remainder, the MCP `list` tool parses selectors through the same operation | WP3-10 | journey ontology/J5; unit/component: tests/unit/mcp/test_endpoint.py |
| PK-MODEL-057 | When a user runs `processkit api-resources`, the processkit CLI shall return the registry document with the … | core.operations (ontology) | in scope (part): P3 remainder, the MCP `ontology` tool; inherited extensions P4 | WP3-10 | journey ontology/J1, ontology/J8; unit/component: tests/unit/mcp/test_endpoint.py |
| PK-MODEL-061 | If validation finds a condition listed in `interfaces.yaml` `errors`, then processkit shall report a … | mcp.results | in scope: P3 remainder, MCP reports the same codes | WP3-10 | journey ontology/J2, ontology/J3; unit/component: tests/unit/mcp/test_endpoint.py |
| PK-MODEL-062 | processkit shall report `status` as an object that validates against `schemas/status.schema.json` | mcp.results, core.serving | in scope: P3 remainder, `status` in MCP tool results and in `get context` | WP3-10 | journey ontology/J3; unit/component: tests/unit/mcp/test_endpoint.py |
| PK-STORE-003 | processkit shall hold only caches and fetched upstream copies in `.processkit/` | core.serving (snapshot, cache) | in scope (part): P3 keeps its caches in memory and writes nothing under `.processkit/`; a deleted `.processkit/` loses nothing; rebuild of upstream copies P4 | WP3-02 | journey repository-storage/J3; unit/component: tests/unit/serving/test_snapshot.py |
| PK-CONT-004 | processkit shall require an item's applicability to be declared by project-defined profiles such as `cli`, … | core.serving (matching) | in scope: P3 remainder, matching by profile, label, and path | WP3-04 | journey content-kinds/J6; unit/component: tests/unit/serving/test_matching.py |
| PK-CONT-012 | processkit shall validate draft content passed as input, without writing files, through both the processkit … | mcp.handlers over core.operations (validate) | in scope: P3 remainder, the MCP `validate` tool | WP3-10 | journey content-kinds/J2; unit/component: tests/unit/mcp/test_endpoint.py |
| PK-CONT-019 | processkit shall accept as the TYPE operand of the CLI the `kind` value of a content kind, its plural, or its … | core.serving (arguments) | in scope: P3 remainder, the case-sensitive MCP `kind` argument | WP3-03 | journey content-kinds/J1; unit/component: tests/unit/serving/test_arguments.py, tests/unit/serving/test_profiles.py |
| PK-CONT-022 | When processkit validates draft content passed as input, processkit shall validate the draft as one item of … | mcp.handlers over core.operations (validate) | in scope: P3 remainder, the MCP `validate` tool | WP3-10 | journey content-kinds/J2; unit/component: tests/unit/mcp/test_endpoint.py |
| PK-PROD-005 | The processkit CLI shall cover initialization, validation, inspection, composition, and serving for humans … | cli, mcp.serve | in scope (part): P3 remainder, composition (`get context`) and stdio serving; the shared server P5 | WP3-12 | journey cli/J1, cli/J2, cli/J5; unit/component: tests/unit/mcp/test_stdio_process.py, tests/unit/mcp/test_shutdown.py |
