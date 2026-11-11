# PK1-P3 — implementation log

Kept by the implementation track. One section per wave; per work
package: requirements addressed, files, tests, deviations, risks,
proposed specification changes. The acceptance suite is never read or
run here; all tests of this track live under `tests/unit/` (the task
brief narrows the plan's `tests/component` and `tests/conformance`
directories to `tests/unit/`, as in PK1-P2).

## Wave 0 — landing check and shared contracts (WP3-01)

### Landing check (plan section 3)

| # | Result against the P2 code |
|---|---|
| A-01 | holds: `OperationResult` has `data`, `diagnostics`, `revision`, `generation`; requests are frozen dataclasses with `None` for absent |
| A-02 | holds in part: `listing.cache_key`, the cursor codec, and omission of absent arguments exist; there was no separate argument digest (the cursor binds the arguments itself) |
| A-03 | differs: the P2 port was `readable(verb, kind, namespace, name)`. Changed to `access_set(principal, items) -> AccessSet` (`may`, `digest`). The digest covers valid items only; `may` of the local principal is true for every item, so invalid items stay listed (N-21: the P2 behavior) |
| A-04 | holds: `revision.generation(revision, configDigest, lockDigest, items)`; the lock digest was already the SHA-256 of `processkit.lock` when present (F-02). Files that yield no item are not in the generation (N-16) |
| A-05 | differs: `open_snapshot(ctx)` loads and validates in one call, but `Item` and `Snapshot` are mutable. They are treated as immutable after the load; draft validation re-reads through a memoizing filesystem instead of touching them |
| A-06 | differs: only four `mcp-context-serving.*` codes existed. Added `unknown-profile`, `profiles-outside-pin`, `request-too-large`, `concurrency-limit`, `request-timeout`, `unknown-tool`. There is no registry of log events; the three event names are constants of the serving code |
| A-07 | holds: `profiles`, `briefing.budget-bytes` (range-checked, read from `ProjectConfig.values`), the four `mcp.*` limits (range-checked), `mcp.group-profiles`; N-21 as amended |
| A-08 | holds: the parser accepts both grammars; `mcp serve -o` is `cli.option-not-applicable`; nothing on standard output |
| A-09 | differs: `Context` was one mutable object per invocation. Added `Context.for_request()` (own diagnostics, interrupt, correlation identifier) and `Context.log()` |
| A-10 | holds: floats were rejected; the writer now has the RFC 8785 number form (N-20) |
| A-11 | holds: `describe` returned `withinPin` null; `list` returned `excluded` `{"items": []}` |
| A-12 | `status.source.path` of a Skill is `<location>/<name>/skill.json`; a path naming the skill directory matches by prefix |
| A-13 | `list` attaches no item diagnostics; `get_context` follows (N-24, F-17): an invalid item is an entry with `status.validation.outcome` `invalid`, trust `reference`, and no diagnostics |
| A-14 | deny list per package plus a layer order; `threading` was not imported anywhere. Rule of F-03 added |
| A-15 | holds: `release.json` has `mcpProtocolVersions` and `mcpToolContractVersion` |
| A-16 | the text renderer falls back to YAML of `data`; `get context` gets its own projection |
| A-17 | root selection reports `cli.root-not-found` and `storage.not-a-working-copy` |
| A-18 | no owner decision since the P2 amendments is recorded in the repository; the interim readings stand |

### Work

- Requirements: PK-MCP-024, PK-MCP-048, PK-SEC-011, PK-SEC-031;
  PK-ARCH-010, -013; PW-AGENT-011, -022, -023, -024.
- Files: `core/ports.py` (`Principal`, `AccessSet`, `AccessPolicy`,
  `PinPolicy`, `WorkingCopyProbe`, `Stamp`, `Timer`, `CheckOutcome`,
  `Upstreams.health`), `core/kernel/jcs.py`, `core/operations/context.py`,
  `core/operations/common.py`, `core/operations/list_items.py`,
  `core/serving/listing.py`, `adapters/access_local.py`,
  `adapters/clock_system.py`, `adapters/upstreams_none.py`,
  `ontology/source/mcp-tools.json`, `ontology/source/diagnostics.json`,
  `tools/gen/mcp_tools.py`, `tools/generate.py`, `_data/mcp-tools.json`,
  `_data/diagnostics.json`, `docs/reference/mcp-tools.md`,
  `docs/reference/mcp-server.md`, `pyproject.toml` (dev group: `mcp`),
  `uv.lock`, `tests/fakes/` (access, pins, probe, timer, the governed
  project), tests in `tests/unit/test_architecture.py`,
  `tests/unit/kernel/test_jcs_numbers.py`,
  `tests/unit/generator/test_mcp_tools.py`.
- Deviations:
  1. The probe port is `stamp(path)` and `repository(root)`, each
     returning `Stamp(state, racy)`, instead of one `token(root, paths)`.
     The snapshot manager stamps every path before it reads it, so a
     change during a load is seen; `racy` carries the two-second rule of
     N-17 without a clock in the core.
  2. Every catalog code now has a `nextAction` (F-04); 21 codes of
     PK1-P2 lacked one. Values chosen here are agent proposals.
  3. Integers beyond 2^53 are written as the IEEE double RFC 8785
     prescribes (`2^53 + 1` gives `9007199254740992`).
  4. The architecture rule "no module reachable from `processkit.mcp`
     imports `core/writes`" is enforced for direct imports only: the P2
     module `operations/common.py` imports the result types of the write
     pipeline. The runtime guard is the read-only filesystem of I-19.
  5. P2 test `test_jcs_vectors` asserted that a float is rejected; it
     now asserts an unsupported type.
- E-03 measurement (F-05), `mcp` SDK 2.3.0 client-side validation
  (`ClientSession.validate_tool_result`: `jsonschema` with an empty
  `referencing.Registry`) against the generated manifest: every sample
  `structuredContent` fails with `Unresolvable:
  https://schemas.projectious.work/processkit/v1/revision.schema.json`
  (and `.../cli/diagnostic.schema.json`). The SDK client therefore
  rejects every tool result of a server that publishes the frozen
  `outputSchema`. The schema is published unchanged (amendment F-05);
  the golden transcripts are the protocol gate; SDK-client tests call
  the tools through the request API that does not validate output.
  Proposed change: `mcp-context-serving@v2` publishes a bundled output
  schema.
- N-02: the six tool descriptions in `ontology/source/mcp-tools.json`
  are agent proposals awaiting owner sign-off.

Tests after wave 0: `uv run pytest -q` 380 passed; `ruff format --check`
and `ruff check` clean on `src`, `tools`, `tests/unit`, `tests/fakes`;
`tools/generate.py --check` clean; `uv lock --check` clean.
