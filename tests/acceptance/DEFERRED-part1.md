# Deferred requirements and journeys — acceptance track, part 1

Scope of part 1: `ontology@v1`, `repository-storage@v1`, and the part of
`security@v1` that the CLI shows without a server, upstreams, or release
artifacts. Cycle: roadmap phases PK1-P1 and PK1-P2 (commands `init`,
`create`, `apply`, `validate`, `format`, `get TYPE [NAME]`, `describe`,
`api-resources`, `explain`, `config view`, `version`).

Every requirement and journey of the three specifications that the tests
under `tests/acceptance/{ontology,repository_storage,security}/` do not
verify, or verify only in part, has a row here. Reasons:

- **Px** — owned by a later roadmap phase (P3 `get context` and MCP, P4
  upstreams, lock, fetch, overrides, and provenance across repositories,
  P5 authenticators, access decisions, `auth`, and the shared server, P7
  `migrate`).
- **component** — not black-box observable; verify by unit or component
  test, or by inspection.
- **release** — a property of the source repository, the release build,
  or the release artifacts.
- **harness** — black-box observable, but needs a capability the shared
  harness lacks.
- **platform** — platform-specific.
- **contract defect, pending ontology@v2 / cli@v2** — the step
  contradicts an interim reading of the integration owner (N-03: declared
  locations are flat, and the same kind and name in any namespace is
  `ontology.duplicate-name`; E-01: no Container template), which counts
  as the contract until a new specification version is released.

## Requirements not tested

| ID | Reason | Note |
|---|---|---|
| PK-MODEL-004 | component | Drift between registry, schemas, and documentation is a build-time regeneration check (ontology journeys, "Verified by component tests only"). |
| PK-MODEL-016 | component | Absent, null, empty, and default distinctions are per-schema properties checked by schema fixtures. |
| PK-MODEL-022 | P4 | References to inherited items resolve through the lock and carry `origin`. |
| PK-MODEL-030 | component | Recommendation; schema review against Dublin Core Terms and W3C PROV. |
| PK-MODEL-031 | component | Optional; no projection ships in v1. |
| PK-MODEL-042 | component | Review criterion for registry change proposals. |
| PK-MODEL-043 | component | Repository-level check of processkit's own repositories. |
| PK-MODEL-050 | P5 | Visibility only through labels and access control needs Roles and principals (journey J7). |
| PK-MODEL-051 | component | Generator failure conditions need malformed ontology sources. |
| PK-MODEL-052 | component | T-concept fragment coverage is a generator check. |
| PK-MODEL-053 | component | Discriminator fixtures run in the schema test suite. |
| PK-MODEL-058 | component | Generator failure codes need malformed ontology sources. |
| PK-MODEL-059 | component | Discriminator coverage is checked on the release fixtures. Only `parent` of every D entry is tested (J1). |
| PK-MODEL-060 | component | Negative discriminator fixtures run in the schema test suite. One case (Container with discriminator `Risk`) is tested through J4 step 11. |
| PK-MODEL-066 | P4 | Known Containers from locked upstreams (J4 step 12). |
| PK-MODEL-074 | P4 | A local extension declaring an inherited namespace (J8 step 7). |
| PK-STORE-059 | component | No non-atomic fallback needs fault injection through the filesystem port. |
| PK-SEC-005 | harness | No network access and no telemetry needs observed or blocked outbound connections (J4, J8). Network for `fetch` and the shared server is P4 and P5. |
| PK-SEC-010 | release | Signed releases and verified installation (J8). |
| PK-SEC-011 | release | Committed lockfiles and immutable dependency inputs. |
| PK-SEC-012 | release | Regression test per security defect; coordinated disclosure. |
| PK-SEC-013 | P5 | Origin validation of the shared server (J6). |
| PK-SEC-014 | P5 | Request isolation of the shared server (J6). |
| PK-SEC-016 | P5 | Owner-only credential files; the v1 credential file is the TLS key of the shared server (J7). |
| PK-SEC-018 | P4 | `lock` makes no network access (J8). |
| PK-SEC-023 | P5 | `transport.allowed-origins` and HTTP 403 (J6). |
| PK-SEC-024 | P5 | Stateless Streamable HTTP, `Mcp-Session-Id`, methods (J6). |
| PK-SEC-025 | P5 | Transport limits of the shared server (J9). |
| PK-SEC-026 | P5 | Rejection bodies, log records, and response headers (J6, J9). |
| PK-SEC-027 | P5 | Bearer credential only in the `Authorization` header (J6). |
| PK-SEC-028 | P4 | No credentials for upstream Git sources; upstream URL with user information (J5 steps 4 and 6). |
| PK-SEC-029 | P5 | Credential file permission check (J7). |
| PK-SEC-030 | release | Sigstore bundles and the documented installation (J8). |
| PK-SEC-031 | release | `uv.lock` and `docs/dependencies.md` in the release build. |

## Requirements tested in part

| ID | Not tested | Reason |
|---|---|---|
| PK-PROD-003, PK-MODEL-003 | The MCP side (`validate`, `list`) of J2. | P3 |
| PK-MODEL-001, PK-MODEL-005 | The published file `ontology-registry.json` and the release gate; only the `api-resources` data is tested. | release |
| PK-MODEL-010 | "Stable across file moves": with flat locations (N-03) no move within a location keeps the file name stem. Uniqueness "within its namespace": under N-03 the same kind and name in another namespace is a duplicate, and that reading is what is tested. | contract defect, pending ontology@v2 / cli@v2 |
| PK-MODEL-020 | Relation-type declarations beyond J10 (direction, inverse, validity bounds). | component |
| PK-MODEL-021, PK-MODEL-023, PK-MODEL-071 | References to inherited items; the warning severity of an unresolved optional reference (no field with that property is identified by the three specifications). | P4 |
| PK-MODEL-041 | An inheriting repository using an upstream extension (J8 step 6). | P4 |
| PK-MODEL-045, PK-MODEL-057, PK-MODEL-061, PK-MODEL-062 | The MCP side: same grammar, same codes, `ontology` tool, `list` and `get_context` entries. | P3 |
| PK-MODEL-012 | Annotations not influencing access decisions. | P5 |
| PK-MODEL-069 | The diagnostic's `file` and pointer for a selector in a Role rule. | P5 |
| PK-MODEL-070 | `grants-role` Bindings (principal subject, scope). | P5 |
| PK-MODEL-073, PK-MODEL-076 | Collisions with names of inherited extensions. | P4 |
| PK-PROD-001 | Absence of a hosted service and of network use is not observed; only that every command works on a local working copy. | harness |
| PK-PROD-020 | `get context`, MCP requests, and `.processkit/` contents after serving. | P3 |
| PK-STORE-003 | Fetched upstream copies and rebuild from the lock (J3 with a locked upstream and `get context`). Only deletion of `.processkit/` before read commands is tested. | P4, P3 |
| PK-STORE-013, PK-STORE-055 | A NUL byte in a name or path (cannot be passed as a process argument); special files other than a named pipe. | component |
| PK-STORE-020 | Atomic replace under interruption. Only the absence of leftover temporary files is tested. | component |
| PK-STORE-021, PK-STORE-056 | `lock`, `migrate` as writing commands (J12 step 5). | P4, P7 |
| PK-STORE-030 | The vendoring clause has no v1 trigger (owner decision 2026-11-11). | not applicable in v1 |
| PK-STORE-040 | `lock`, `fetch`, `migrate`, and `mcp serve` leaving Git state unchanged (J9 step 1). | P3, P4, P7 |
| PK-STORE-041, PK-STORE-062 | The revision of MCP results and of `get context`; `processkit.lock` changes; upstream items (`uncommitted` false). | P3, P4 |
| PK-STORE-045 | Document locations beyond one source pattern (owned by `content-kinds@v1`); Role location (no Role fixture until P5). | other track, P5 |
| PK-STORE-057 | `storage.write-failed` and the `changes` of a partial failure. | component |
| PK-STORE-058 | Exclusive creation and the flush of the temporary file. Naming is tested only by absence after the command. | component |
| PK-SEC-001 | MCP tool names, descriptions, and schemas; access rules of other repositories; upstream content. | P3, P4, P5 |
| PK-SEC-002 | Labelling in `get context`, MCP resources, and the briefing; provenance of upstream items. | P3, P4 |
| PK-SEC-003 | Following URLs found in content (needs observed connections). | harness |
| PK-SEC-004, PK-SEC-021, PK-SEC-022 | Files of the local cache; the MCP `validate` tool and MCP request size; "no 16-byte sequence in any log" is checked on standard error only. | P4, P3 |
| PK-SEC-015 | Argument vectors of child processes during `fetch` and `mcp serve --http`; MCP discovery responses. | P4, P5, P3 |
| PK-SEC-017, PK-SEC-019, PK-SEC-020 | Request limits (`mcp-context-serving@v1`), per-principal limits, and the `transport.*` keys. Only the four parser limits are tested. | P3, P5 |

## Journeys and journey steps not tested

| Journey | Step | Reason |
|---|---|---|
| ontology/J1 | 4, and the MCP half of 5 | P3 |
| ontology/J2 | 2, and the MCP half of 3 | P3 |
| ontology/J3 | 2, second half (the same name in another Container is valid); the test asserts `ontology.duplicate-name` instead (N-03) | contract defect, pending ontology@v2 / cli@v2 |
| ontology/J3 | 3 (move the file to another path within the declared standards location) | contract defect, pending ontology@v2 / cli@v2 |
| ontology/J4 | the MCP half of 2 and 7 | P3 |
| ontology/J4 | 12 | P4 |
| ontology/J5 | every MCP `list` call | P3 |
| ontology/J6 | the inherited references of 1 (`origin`) | P4 |
| ontology/J7 | all | P5 |
| ontology/J8 | 6, 7 | P4 |
| repository-storage/J3 | all except deleting `.processkit/` before read commands | P4, P3 |
| repository-storage/J9 | `lock` and `mcp serve --stdio` in 1; `get_context` in 2 | P4, P3 |
| repository-storage/J10 | a real Git submodule in 1 (a nested repository with a `.git` directory and one with a `.git` file are tested) | harness |
| repository-storage/J11 | MCP requests in 1 | P3 |
| repository-storage/J12 | 5 | P4 |
| security/J1 | the MCP `get` of 2 (the CLI `get --section` is tested); "tool names unchanged" | P3 |
| security/J1 | "reports a diagnostic" of 3 | ambiguous, see final report |
| security/J2 | the upstream link; MCP `get`; `get context` | P4, P3 |
| security/J3 | the MCP `validate` half of 2; 3 | P3 |
| security/J4 | 1, `get_context` in 2, `get context` in 3, observed connections | P3, harness |
| security/J5 | 2, 3 (shared server, discovery); 4, 6 (upstreams) | P5, P3, P4 |
| security/J6 | all | P5 |
| security/J7 | all | P5 |
| security/J8 | 1 to 4 (release artifacts); 5 (observed connections); 6, 7 | release, harness, P4 |
| security/J9 | all | P5 |
