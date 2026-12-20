# Deferred acceptance coverage — PK1-P4 (inheritance)

Scope of this track: `docs/specs/inheritance/v1` (declaring upstreams,
`processkit fetch`, `processkit lock [--update] [UPSTREAM...]`, the lock
file, offline reads, resolution across levels, overrides, final items,
winners, stale overrides, digest mismatch, provenance on every served
item, validation of overrides and the lock), and the requirements earlier
phases handed over because they need upstreams (`ontology@v1` PK-MODEL-022,
PK-MODEL-066, PK-MODEL-074 with journeys J4 step 12, J6 step 1, J8 steps 6
and 7; `content-kinds@v1` PK-STD-006, PK-STD-007, PK-CONT-023 and journey
11; `cli@v1` PK-CLI-005, PK-CLI-044 and journey 4; `security@v1`
PK-SEC-018, PK-SEC-028, PK-SEC-005; `repository-storage@v1` journeys 3 and
12 step 5; the lock and upstream parts of `mcp-context-serving@v1`). Tests
are in `tests/acceptance/inheritance/`; helpers in
`tests/acceptance/helpers_inheritance.py`.

Every requirement and journey step of `inheritance@v1`, and every
handed-over ID, that these tests do not verify or verify only in part has
a row here. Every other requirement of `inheritance@v1` is named by at
least one `@pytest.mark.req` marker.

Reasons: **P5** = owned by roadmap phase PK1-P5 (shared HTTP server,
authenticators, access filtering); **component** = not black-box
observable, or the specification assigns it to component tests;
**harness** = observable, but needs a capability the black-box harness
lacks (observed network connections, an authenticated Git server);
**ambiguous** = the contract does not fix the observable (see the final
report of this cycle).

Upstream sources are temporary local Git repositories (absolute paths and
one `file://` URL). "Network disabled" is arranged by making the source
paths not exist; no test uses the network.

## Requirements not tested

| ID | Reason | Note |
|---|---|---|
| PK-INH-056 | component | Documentation mapping to W3C PROV; no PROV serialization exists in v1 (journeys.md, "Verified by component tests only"). |
| PK-INH-060 | P5 | Imported Roles and Bindings grant access downstream: needs the shared server and principals. |

## Requirements tested in part

| ID | Not tested | Reason |
|---|---|---|
| PK-INH-003, PK-PROD-026, PK-SEC-005, PK-SEC-018, PK-CLI-044 | that no network connection is attempted | harness: connections are not observed; tested: every read command, `validate`, `lock`, and the stdio server succeed while every source path does not exist, and serving never changes the lock, the Git state, or the pin |
| PK-INH-010, PK-TEST-003 | determinism "across many inputs" (property-style resolution tests) | component; tested: the named cases (multi-level, overrides, final items, conflicting upstreams, stale overrides, digest mismatch), table-order independence, two clones of one revision |
| PK-INH-030 | upstream Roles and Bindings grant nothing downstream | P5; tested: project configuration cannot import access rules (`cli.config-unknown-key`) |
| PK-INH-031 | a downstream shared server withholding or serving a restricted item | P5; tested: CLI and stdio serve it with `provenance.restricted` and `restrictedBy` |
| PK-INH-033 | fetching from `https://`, `ssh://`, and SCP-like sources | harness (no network); tested: `validate` accepts the forms without reaching the source; absolute paths and a `file://` URL are fetched |
| PK-INH-034, PK-SEC-028, PK-SEC-015 | a source that needs authentication through a credential helper or an SSH agent | harness: needs an authenticated Git server; tested: no credential value in output, logs, the cache, or the arguments and environment of `git` child processes (PATH wrapper); user information in an `https` source is refused |
| PK-INH-035 | a 64-digit commit ID as `ref` | tested for 40 digits; SHA-256 repositories are locked by branch name only. The other steps are tested black-box although the specification assigns them to component tests |
| PK-INH-037 | "shall not keep that commit in the local cache" | the cache layout is not a contract; tested through its effect (reads and `lock` fail, `commits[].result` is `failed`) |
| PK-INH-038 | independence of file modification times | component; tested: files, executables, symbolic links, non-ASCII paths, and (when `git` supports it) a SHA-256 repository with the same tree |
| PK-INH-048 | "shall not serve the items that the upstream diagnostic concerns" | ambiguous: asserted only that the colliding upstream item is not served from that upstream |
| PK-INH-053 | the applied content of a stale override | ambiguous: asserted in provenance (`stale` true); the served `spec` is checked only when it is served (see final report) |
| PK-INH-054 | every code of `interfaces.yaml` `errors` against the diagnostic registry | component; `inheritance.import-unknown-upstream` is never produced here (P5); every other code is exercised with its category and, where stated, scope and evidence |
| PK-INH-057 | `added` for an item that is both new upstream and newly conflicting (journey 5 step 3) | ambiguous: both readings accepted |
| PK-INH-058 | - | tested black-box (locked commit rewritten away at the source, cache deleted) although the specification assigns it to component tests |
| PK-INH-059 | operator key `inheritance.import-access-rules`; `inheritance.import-unknown-upstream` | P5: reported when the shared server starts (journey 8 step 4) |
| PK-INH-061 | "only the import of the access rules of the repository that marked it shall satisfy PK-INH-031" | P5; tested: the mark, its warning, and `restrictedBy` along a chain |
| PK-MODEL-066 | a Container provided by two upstreams (PK-INH-014 for Containers) | covered for Standards only (journey 4); tested for Containers: known namespaces and parents, conflict of a local Container |
| PK-SEC-001 | an upstream's `processkit.toml` gaining authority over downstream configuration; access rules of other repositories | component, P5; tested: upstream symbolic links expose nothing outside the upstream |
| PK-MCP-042, PK-MCP-092 | a lock or cache change racing an in-flight request | component (race); tested: sequential lock change, cache removal, cache rebuild |
| PK-MCP-047, PK-MCP-088, PK-MCP-089 | `GET /healthz` | P5; tested: checks `lock` and `upstreams-fetched` on the stdio server |
| PK-MCP-030, PK-MCP-032 | the access set as an assembly and cache-key input | P5; tested: the lock |
| PK-STORE-003 | "contains only caches and fetched upstream copies" | component (inspection); tested: nothing under `.processkit/` is tracked, and outputs are byte-identical after deletion and fetch |
| PK-COMPAT-001 | lock format versioning beyond `lockFormatVersion` and the unsupported-`apiVersion` diagnostic | release requirement outside the feature slugs |

## Journey steps not tested

| Journey step | Reason |
|---|---|
| inheritance/J1 step 10, inheritance/J7: "network access happened only during `fetch`" | harness; tested through unreachable sources and unchanged Git state |
| inheritance/J3 preconditions: `lock --update` in `payments-api` "after step 6" | the lock is committed first: an uncommitted lock is no write target (PK-STORE-056, journey 9 step 5) |
| inheritance/J5 step 3: `data.added` is exactly `["Standard/observability"]` | ambiguous (PK-INH-057 also makes `Standard/secrets` added); `observability` is required, `secrets` is allowed |
| inheritance/J7 step 3: "push a new commit" | the upstream is a local repository; a commit in place stands for the push |
| inheritance/J8 steps 1 to 4 | P5: shared server, principals `alice`, `bob`, `carol`, operator import |
| inheritance/J12 step 4: argument vectors of "every child process" | harness: only `git` child processes are recorded (PATH wrapper) |
| ontology/J7 (named in the hand-over) | P5: shared server with two principals; it has no upstream step. The upstream step of the ontology journeys is J6 step 1, which is tested |
| mcp-context-serving/J2 step 2 (b): cache-miss and cache-hit log records for the new lock | tested through the cache key, the generation, and the result; the log records are covered in PK1-P3 |
| mcp-context-serving/J8 steps 4 to 6 | P5: shared server, groups, principals C, D, E (no upstream involved) |
| mcp-context-serving/J9: a change racing the request loop | component (race); tested sequentially |
| mcp-context-serving/J10 step 2 (`GET /healthz`) | P5 |
| cli/J4 step 3: "`fetch --dry-run=server` ... resolves refs over the network" | harness; tested with unreachable sources (exit code 3) |
| security/J2 step 3: "a diagnostic for each escaping link" for the upstream link | ambiguous: the contract names no code or scope for a link inside an upstream; tested: no outside content in any output, log, MCP result, or cache file |
| security/J5 step 4: fetch through a recording credential helper against a private upstream | harness: needs an authenticated Git server; tested: argument vectors and environment of `git` during a fetch of a public source |
| security/J8 steps 6 and 7: "makes no network connection", "connects only to the declared upstream's source" | harness; tested: `lock` before fetch fails with `cli.upstream-not-fetched` and writes nothing, `lock` after fetch works with unreachable sources |
