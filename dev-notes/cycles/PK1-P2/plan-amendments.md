# PK1-P1/P2 — plan amendments after review (plan revision 2)

Integration owner: the primary session (not an implementing agent).
Designated plan reviewer: Claude Opus 5.5 (`claude-opus-5-5`, Anthropic),
a separate agent without the author's reasoning. Review:
`plan-review.md`, verdict "approve with amendments", 1 round.

This file amends `plan.md`, `baseline.md`, and `traceability.md`. Where it
disagrees with them, this file governs.

## Accepted findings

| Finding | Amendment |
|---|---|
| F-02 | The primary session is integration owner. The implementation track never reads or runs `tests/acceptance`; `testpaths` is `tests/unit` only. The integration owner runs the acceptance suite from wave 4 on and returns failures in contract terms. |
| F-03 | N-03 interim reading: locations are flat (`kind_locations`, PK-STORE-045, PK-STORE-002). The same kind and name in any namespace is `ontology.duplicate-name`. `create` and `apply` fail rather than replace an item of another namespace. |
| F-05 | PK-SEC-020 is in scope whole: WP-08 range-checks every limit key and fails with `cli.config-invalid-value`; it never clamps. |
| F-06 | New item N-21: a limit key (`limits.*`, `transport.*`, the four `mcp.*` limits) in `processkit.toml` is `cli.config-forbidden-key` (PK-SEC-019, cli errors table). `mcp.group-profiles` stays `cli.config-unknown-key`. |
| F-07 | N-10: an envelope is written for a usage error whenever `-o json` or `-o yaml` was parsed and the command maps to a `command` enum value. Nothing is written to standard output only for an unknown command, `mcp serve`, or an invalid `-o` value. |
| F-08 | The kind table (names, plurals, short names, locations, template slot) lives in `core/ontology/kinds.py`, owned by WP-06, before WP-09. `kinds` registers its rules with `validation`; the architecture test enforces the import direction. |
| F-09 | E-02 narrows to `validate`. Writing commands (`init`, `create`, `apply`, `format`) return `data: null`; `plan`, `changes`, and `-o name` carry their results. |
| F-10 to F-20 | Applied as written in `plan-review.md` (classification fixes: PK-SEC-011, -031, -012 and PK-CLI-045 in scope in part; PK-MODEL-016 owned by WP-06; discriminator fixtures ship in the release data; a runtime no-network test; a dry-run matrix per writing command). |

## Interim readings pending owner decision

These are contract defects (cycle standard §7). Implementation proceeds on
the reading the contract hierarchy supports best (schemas, then numbered
requirements, then journeys); the owner decides the specification change.

| Item | Interim reading | Proposed specification change |
|---|---|---|
| E-01 | `create container NAME` fails with `content-kinds.no-template` (PK-CONT-020). | `cli@v2`: journey 13 arranges the Container with a file write. |
| E-02 | `validate` data is `{"outcome": "valid"\|"invalid", "items": [{"ref", "status"}]}` with `ref` as `context-result` `$defs/ref` and `status` as `status.schema` `$defs/listStatus`, ordered by kind, namespace, name; files that yield no item appear only in diagnostics; `validate -f -` keeps `validate-result.schema.json`. | `cli@v2`: add the schema. |
| N-03 | Flat locations, see F-03. | `ontology@v2`: correct journey 3 steps 2 (second half) and 3. |

## Deferral hand-off (F-04)

Seven requirements are deferred to a phase whose roadmap entry does not
list the owning specification. They are carried here so the receiving
cycle traces them; the owner confirms or extends the roadmap `specs`.

| Requirement | Receiving phase |
|---|---|
| PK-STD-005, PK-CLI-007 | PK1-P3 |
| PK-MODEL-022, PK-MODEL-074, PK-STD-007, PK-CLI-044, PK-SEC-018 | PK1-P4 |

The later-phase halves of the 36 partly in-scope rows of
`traceability.md` are handed off the same way, by the phase each row
names.

## Readings added during integration and verification

Recorded for the owner with the items above (verification round 2,
R-04 and R-05).

| Item | Interim reading | Proposed specification change |
|---|---|---|
| IL1-04 (PK-PROC-012) | Gate evidence may name an artifact that any state of the process declares; the numbered requirement governs over the "from state" wording of `interfaces.yaml` and the schema description. | `content-kinds@v2`: align `interfaces.yaml` and the schema description. |
| D-06 (PK-CONT-021, PK-STD-006) | An amending Standard need not declare applicability. | `content-kinds@v2`: state the exception. |
| PK-STORE-062 | `revision.uncommitted` covers the whole item set, because one revision object feeds the generation identifier of `mcp-context-serving@v1`; per-item truth is `status.uncommitted`. | `repository-storage@v2`: align `revision.schema.json` ("served item"). |
| Nested repository target | A write target inside a nested repository is refused with `storage.undeclared-path`. | `repository-storage@v2`: name the code and category. |
| PK-OUT-005 `sourceCommit` | An unstamped source tree reports forty zeros; the release build stamps the commit. Proposed deferral to PK1-P8. | none; owner authorizes the deferral. |
| Hostile values | Numbers outside the representable range, `NaN`, `Infinity`, and unpaired surrogates are `security.malformed-input`. | `security@v2`: list them. |
