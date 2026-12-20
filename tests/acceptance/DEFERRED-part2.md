# Deferred acceptance coverage — part 2 (content-kinds@v1, cli@v1)

Requirements, journeys, and journey steps of `docs/specs/content-kinds/v1` and
`docs/specs/cli/v1` that the PK1-P1/P2 acceptance tests in
`tests/acceptance/cli/` and `tests/acceptance/content_kinds/` do not
verify, or verify only in part. Every other requirement and journey of the
two specifications is named by at least one `@pytest.mark.req` marker.

Reasons: **Px** = owned by a later roadmap phase; **unit** = not black-box
observable, verify by unit or component test or by inspection; **platform**
= platform- or release-specific evidence; **ambiguous** = the contract does
not fix the observable (see the final report of this cycle).

## Not tested

| ID | Reason |
|---|---|
| PK-CLI-001 | P3: CLI/MCP equivalence needs the MCP server |
| PK-CLI-005 | P4: needs a declared, locked, unfetched upstream (`cli.upstream-not-fetched`) |
| PK-CLI-007 | P3: `get context` |
| PK-CLI-016 | P8, platform: release targets and tested matrix |
| PK-CLI-018 | P8, platform: pre-release evidence |
| PK-CLI-019 | P8, platform: case-sensitive and case-insensitive filesystems |
| PK-CLI-020 | P8, platform: black-box tests on non-Linux targets |
| PK-CLI-025 | unit: registry check over every option and `PROCESSKIT_` variable (spec: component test only) |
| PK-CLI-039 | unit: a filesystem boundary needs a mount (spec: component test only) |
| PK-CLI-041 | P3/P5: `local` principal, equality with a stdio MCP server |
| PK-CLI-044 | P4: `lock` |
| PK-CLI-045 | P8, platform: CPython 3.12, 3.13, 3.14 on every target |
| PK-CLI-046 | P8: `Tested platforms` section of the release notes |
| PK-CLI-047 | P8: no Windows artifact |
| PK-STD-004 | unit: structural property of the ontology registry (spec: component test only) |
| PK-STD-006 | P4: overriding an inherited Standard needs a locked, fetched upstream |
| PK-STD-007 | P4: `override-unknown-rule`, `override-duplicate-rule` need the upstream Standard |
| cli/J4 | P4: offline reads, `fetch`, `lock` |
| cli/J5 | P3: `get context` and CLI/MCP equivalence (the CLI-only parts, command names and `--limit`/`--cursor`, are tested) |
| content-kinds/J11 | P4: overriding inherited items (the upstream-independent schema rule "ProcessSpecification override effect must be `replace`" is tested) |

## Tested in part

| ID | Not tested | Reason |
|---|---|---|
| PK-PROD-005 | serving; same application core as MCP | P3 |
| PK-CLI-004 | `lock`, `migrate`, `fetch` print a plan and support `--dry-run` | P4, P7 |
| PK-CLI-009 | filesystem boundary; configured lists of roots | unit (spec: component test only) |
| PK-CLI-013 | stale plan in a non-interactive run | unit: race (spec: component test only); the interactive case is tested |
| PK-CLI-014 | `lock`, `migrate`; plans that delete a file | P4, P7 |
| PK-CLI-017 | absence of GNU userland and of Git credentials on a release artifact | P8, platform |
| PK-CLI-027 | exit code 5 (internal error) | unit: a defect cannot be caused from outside |
| PK-CLI-028 | full priority order across all categories | unit (spec: component test only); usage over validation is tested |
| PK-CLI-029 | signal between two file writes; `changes` after a partial write | unit: race (spec: component test only); signal at the confirmation prompt is tested |
| PK-CLI-030 | `-o` on `mcp serve` is `cli.option-not-applicable` | P3 |
| PK-CLI-034 | `migrate` always requires confirmation | P7 |
| PK-CLI-035 | "a plan is not accepted as input" beyond the absence of saved plan files | unit: absence of an input path is not black-box observable |
| PK-CLI-040 | data and diagnostics equal the MCP tool result; `get context` mapping | P3 |
| PK-CLI-049 | plural and short name of extension kinds | unit (spec: component test only); other agent tests ontology extensions |
| PK-CLI-050 | `-o name` for `format` real run in result order across several kinds | covered for dry runs; order beyond "sorted by path" is ambiguous |
| PK-CLI-052 | `--dry-run` on `lock`, `migrate`, `fetch`; `server` mode network checks | P4, P7 |
| PK-CONFIG-002 | listen address in project configuration | ambiguous: no project or operator key for a listen address is defined |
| PK-CONFIG-003, PK-OUT-004 | redaction of an authenticator secret in `config view` | P5: authenticator keys are owned by access-control@v1 |
| PK-OUT-003, PK-OUT-008 | a warning-level record appears and a debug-level record does not (journey 9 step 2) | ambiguous: no log event is contractually guaranteed; record shape and level filtering are tested on whatever is logged |
| PK-OUT-006 | outcome `partial` | unit: needs a write that fails part way |
| PK-OUT-008 | audit records `access.decision`, `access.impersonation` are not filtered | P5 |
| PK-CONT-004 | applicability matching in `get context` | P3 |
| PK-CONT-011, PK-CONT-018 | invalid item in `get context` results | P3 |
| PK-CONT-012, PK-CONT-022 | draft validation through the MCP `validate` tool | P3 |
| PK-CONT-019 | MCP `kind` argument is case-sensitive | P3 |
| PK-CONT-023 | `overrides` with effect `replace` applied to inherited items | P4 |
| PK-STD-005 | always-on rules in the connection briefing | P3; `describe` reporting `alwaysOn` is tested |
| PK-PROC-004, PK-PROD-021, PK-PROC-010 | no MCP tool starts, advances, or records a process, gate outcome, or waiver; inspection of the full command list | P3; unit/inspection. Tested: read and write commands leave no instance file |
| PK-CAT-001 | no catalogued stdio package is started; serving over MCP | not black-box observable for packages; P3 for serving. Tested: no connection to a catalogued URL |
| PK-SKILL-003, PK-SKILL-016 | no model or evaluation run, no process started | unit/inspection; tested: no skill script leaves its marker file |
| PK-DEC-003 | "not rewritten in meaning" | unit/review (spec: component test only) |
| PK-DEC-004 | `lock` and `migrate` create no DecisionRecord | P4, P7 |

## Journey steps not tested

| Journey step | Reason |
|---|---|
| cli/J1 step 1 (verified installation), per-target runs, release notes matrix | P8 |
| cli/J2 step 4 (MCP `validate` equals CLI) | P3 |
| cli/J8 steps 2 and 4: listen address key; authenticator secret | ambiguous; P5 |
| cli/J9 step 2: forcing one warning-level and one debug-level record | ambiguous |
| cli/J10 step 4 (`lock example`) | P4 |
| cli/J10 step 6 (`mcp serve --stdio -o json`) | P3 |
| cli/J13 step 1: `processkit create container team-a --yes` creates the Container; the Container is arranged with a file write, and `create container` is tested to fail with `content-kinds.no-template` (E-01) | contract defect, pending ontology@v2 / cli@v2 |
| cli/J13 step 4: comparison with MCP `list` | P3 |
| content-kinds/J2 steps 1, 2, 8 and the MCP half of step 3 | P3 (the draft is validated through the CLI) |
| content-kinds/J3 steps 1, 2, 3, 5 over MCP | P3 (the same reads are tested through `processkit get`) |
| content-kinds/J4 step 5: `get_context` | P3 |
| content-kinds/J5 step 6: `lock`, `migrate` dry run | P4, P7 |
| content-kinds/J6 steps 2 and 3 (briefing, `get_context`) | P3 |
| content-kinds/J7 step 2: serving over stdio, `get_context` | P3 |
| content-kinds/J8: reads over MCP | P3 (tested through `processkit get`) |
| content-kinds/J10 step 4: inspection of MCP tools | P3 |
