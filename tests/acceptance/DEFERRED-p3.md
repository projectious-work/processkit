# Deferred acceptance coverage — PK1-P3 (MCP context serving)

Scope of this track: the stdio MCP server
(`processkit mcp serve --stdio [--profile NAME]...`) of
`docs/specs/mcp-context-serving/v1`, the stdio-observable part of
`docs/specs/security/v1`, and the requirements the previous phase handed over
because they need MCP (`content-kinds@v1` PK-STD-005 and the MCP halves of
journeys 2 to 8 and 10; `cli@v1` PK-CLI-001, PK-CLI-007, PK-CLI-040,
PK-CLI-041 and journey 5; the MCP steps of the `ontology@v1` and
`repository-storage@v1` journeys). Tests are in `tests/acceptance/mcp/`.

Every requirement and journey step of `mcp-context-serving@v1`, and every
handed-over ID, that these tests do not verify or verify only in part has
a row here. Every other requirement of `mcp-context-serving@v1` is named
by at least one `@pytest.mark.req` marker.

Reasons: **Px** = owned by a later roadmap phase (P4 upstreams, lock,
fetch, overrides; P5 shared server, TLS, authenticators, access rules
beyond the `local` principal; P7 `migrate`; P8 release evidence);
**component** = not black-box observable, verify by unit or component
test; **harness** = observable, but needs a capability the black-box
harness lacks; **ambiguous** = the contract does not fix the observable
(see the final report of this cycle).

## Requirements not tested

| ID | Reason | Note |
|---|---|---|
| PK-MCP-045 | P5 | Excluded items the caller may not read need a second principal with narrower access; the `local` principal reads everything. |
| PK-MCP-054 | P5 | Pinning after access rules needs an item hidden by access rules. |
| PK-MCP-057 | P5 | Group default pinned profiles exist only on the shared server. |
| PK-MCP-091 | P5 | "Readable" by declared verb needs access rules. |
| PK-PERF-001 | P8 | Performance evidence on the reference host (journey 12). |
| PK-PERF-002 | P8 | Performance evidence on the reference host (journey 12). |
| PK-PERF-003 | P5, P8 | Shared server under 50 concurrent principals. |
| PK-PERF-004 | P8 | Release evidence record. |

## Requirements tested in part

| ID | Not tested | Reason |
|---|---|---|
| PK-MCP-002 | the shared server as the only network transport | P5; tested: the stdio server holds no socket (Linux `/proc`) |
| PK-MCP-012, PK-MCP-055 | "one principal": a second principal | P5 |
| PK-MCP-030, PK-MCP-032, PK-PROD-006, PK-PROD-007 | the lock and the access set as assembly and cache-key inputs | P4, P5; tested: revision, working-copy content, configuration, arguments, pinned set |
| PK-MCP-034 | proof that no lexical or semantic signal ranks | component (spec: component test only); tested: every reported basis is a declared one, substrings do not match |
| PK-MCP-040 | concurrency limit, request timeout (`mcp-context-serving.concurrency-limit`, `.request-timeout`) | harness: needs the test hook that slows assembly (journey 11); tested: request size, bounded error payloads, configuration ranges |
| PK-MCP-041 | isolation between callers | P5; tested: pipelined requests of one caller get their own results and diagnostics |
| PK-MCP-042, PK-MCP-092 | lock and upstream-cache changes; a change racing an in-flight request | P4; component (race); tested: commits, uncommitted edits, configuration, cache removal between requests |
| PK-MCP-043 | "exits with its parent" when the parent dies without closing the pipe | harness; tested: exits at end of input, no listener |
| PK-MCP-044, PK-MCP-072, PK-MCP-073 | counts that leave out unreadable items | P5 |
| PK-MCP-047, PK-MCP-089 | checks `lock` and `upstreams-fetched` failing | P4 |
| PK-MCP-051, PK-MCP-075, PK-MCP-076 | `--profile` on `mcp serve --http` | P5 |
| PK-MCP-063 | cursor of another access set | P5 |
| PK-MCP-067 | "readable items" filtered by access | P5 |
| PK-MCP-068, PK-MCP-023 | prompt names of namespaced items | tested only when the server offers prompts (recommended behavior); the test skips otherwise |
| PK-MCP-071 | order of limit checks on the shared server | P5 |
| PK-MCP-077 | group profiles, union over groups, `--profile` replacing them | P5; tested: the stdio server ignores `mcp.group-profiles` |
| PK-MCP-079 | the exact cache-key preimage | component (spec: component test only); needs the access-set digest of access-control@v1; tested: form, equality, change |
| PK-MCP-080 | access set from access-control@v1; one set per request | P5; tested: request time is not an input |
| PK-MCP-081 | error payloads for concurrency limit and timeout | harness (see PK-MCP-040) |
| PK-MCP-088 | `GET /healthz` reports the same state | P5 |
| PK-MCP-090 | profiles of locked upstreams are known | P4 |
| PK-PROD-023, PK-PROD-004 | "no harness-specific output by any command" beyond the files of the repository and the home directory | component/inspection |
| PK-PROD-025, PK-SEC-003, PK-SEC-005 | no outbound connection to hosts other than the observed local listener (`attacker.example`) | harness: outbound connections are not observed |
| PK-CLI-041 | principal `local` as an identity (`auth whoami`) | P5; tested: `get context` equals the stdio server of the same user |
| PK-SEC-001 | access rules of other repositories; upstream content | P4, P5 |
| PK-SEC-002 | provenance of upstream items | P4 |
| PK-SEC-015 | credentials in discovery responses of the shared server | P5; tested: a catalog secret never appears in stdio discovery responses or results |
| PK-STORE-003 | rebuild of fetched upstream copies | P4 |

## Journey steps not tested

| Journey step | Reason |
|---|---|
| mcp-context-serving/J1: "made no outbound connection" | harness |
| mcp-context-serving/J2 step 2 (b): update the lock to another upstream pin and fetch | P4 |
| mcp-context-serving/J4: an MCPServer entry with a reachable `http` endpoint | the schema requires `https`; a local TCP listener on the catalogued `https` host and port records connections instead |
| mcp-context-serving/J6 (all) | P5: shared server, principals A and B |
| mcp-context-serving/J8 steps 4, 5, 6 | P5: shared server, groups, principals C, D, E |
| mcp-context-serving/J9: update the lock; rebuild `.processkit/` via `processkit fetch`; a commit racing the loop | P4; component (race). Tested: sequential loop over commits, cache removal |
| mcp-context-serving/J10 variant (b) and step 2 (`GET /healthz`) | P4, P5 |
| mcp-context-serving/J11: slowed request, three concurrent slowed requests, HTTP statuses, interleaved calls of A and B | harness (test hook), P5 |
| mcp-context-serving/J12 (all) | P8 |
| mcp-context-serving/J11 step 3: `[mcp]` `max-request-bytes` in `processkit.toml` fails with `cli.config-unknown-key` | contract defect, pending mcp-context-serving@v2: the test asserts `cli.config-forbidden-key` (security@v1 PK-SEC-019, interim reading N-01) |
| content-kinds/J2 steps 1 and 2 (an agent drafts the process from natural language) | harness: no agent; the worked example is used as the draft |
| content-kinds/J9 over MCP | not handed over; Documents are read over MCP only in security/J4 |
| cli/J13 step 1 (`create container`) | interim reading: Containers are written as files |
| ontology/J1 steps 1 to 3 detail (inventory of 90 concepts by class) | tested through the CLI in the previous phase; here the tool result equals the CLI result |
| ontology/J4 step 12, ontology/J7 | P4, P5 |
| repository-storage/J3 with a locked upstream | P4 |
| repository-storage/J9 step 1: `lock` | P4 |
| security/J2: the upstream symlink | P4 |
| security/J3 step 2: the 100 MiB draft over MCP | larger than `mcp.max-request-bytes`; the request-size rejection is tested instead, and drafts up to 1.9 MiB are tested against `limits.file-bytes` |
| security/J4: "no connection to attacker.example" | harness |
