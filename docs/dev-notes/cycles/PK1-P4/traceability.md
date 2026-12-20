# PK1-P4 — traceability matrix

Cycle: roadmap phase PK1-P4 (inherit content across governing
repositories). Baseline and ambiguities: [`baseline.md`](baseline.md).
Work packages (WP4-01 to WP4-15) and waves: [`plan.md`](plan.md).

## Counts

| Source | Rows | In scope | In scope (part) | Deferred | Not applicable |
|---|---|---|---|---|---|
| `inheritance@v1` | 48 | 43 | 2 | 3 | 0 |
| handed over from PK1-P2 and PK1-P3 | 34 | 29 | 5 | 0 | 0 |
| **Total** | **82** | **72** | **7** | **3** | **0** |

79 of 82 rows are in scope, 7 of them in part. Deferred by
phase: PK1-P5 3. Remainders of the rows in part: PK1-P5 5
(PK-INH-059, PK-INH-061, PK-SEC-001, PK-SEC-005, PK-SEC-015), PK1-P7 2
(PK-CLI-004, PK-CLI-052).

## How the IDs were extracted

- Source: `spec/inheritance/v1/requirements.md` at commit `ee2efce4`
  (frozen, `FREEZE.sha256` verified on 2026-11-11 at `ec7fb6eb`). A
  requirement is a list item that starts with `- **PK-<AREA>-<NNN>:**`.
  HTML comments (basis markers) were removed first. This gives 48 IDs:
  2 `PK-PROD` and 46 `PK-INH`. IDs that the file only mentions (for
  example `PK-CLI-044`, `PK-STORE-049`) are not rows of that table.
- Handed-over IDs, 34 rows, in three groups:
  - 11 named by the cycle brief and by the hand-off tables of
    `../PK1-P2/plan-amendments.md` and `../PK1-P3/baseline.md`:
    PK-MODEL-022, PK-MODEL-066, PK-MODEL-074, PK-STD-006, PK-STD-007,
    PK-CONT-023, PK-CLI-005, PK-CLI-044, PK-SEC-018, PK-SEC-028,
    PK-SEC-005.
  - 19 rows of the PK1-P2 and PK1-P3 matrices whose classification
    leaves a remainder to PK1-P4 (selected by the text "P4" in the
    classification column, plus PK-MCP-092 by PK1-P3 amendment F-02).
  - 4 added by this baseline, because their PK1-P4 half is named
    only in a verification note or in `security@v1` `input_limits`:
    PK-SEC-001, PK-SEC-002, PK-SEC-003, PK-SEC-021.
  Their text is read from the owning `requirements.md`.
- Check (script assertion, run when this file was generated): every ID
  extracted from `inheritance@v1` has exactly one row; no row has an ID
  that was not extracted; every handed-over ID exists in its owning
  `requirements.md`; no ID occurs twice in this file; 48 + 34 = 82.
- The gist is the first sentence of the requirement, cut at about 110
  characters; the requirement text in the specification is authoritative.
- Journeys come from the `Covers:` lines of each `journeys.md`, written
  `<slug>/J<n>` (`inh` is `inheritance`, `mcp` is
  `mcp-context-serving`). "Component test only" repeats the section
  "Verified by component tests only" of `inheritance@v1` `journeys.md`.

## Reading the columns

- **Classification:** "in scope" means this cycle delivers the whole
  requirement, or the whole remainder of a handed-over row. "In scope
  (part)" names what this cycle delivers and which phase adds the rest.
  "Deferred to PK1-Px" carries rationale and authority.
- **Work package:** the one owning work package. Another work package
  may contribute; the verification column then names it.
- **Verification:** acceptance journeys belong to the acceptance track
  and are black-box. Of the journeys named here, these steps wait for
  PK1-P5: inh/J8 steps 1 to 4 (shared server), security/J5 steps 2 and
  3, mcp/J10 step 2. The path after "unit/component" is where the
  implementation track writes the test first.

## `inheritance@v1`

| ID | Gist | Component | Classification | Work package | Verification |
|---|---|---|---|---|---|
| PK-PROD-009 | processkit shall enable a governing or project repository to inherit content from pinned upstream governing … | core.inheritance (resolver) | in scope | WP4-09 | journey inh/J1; unit/component: tests/unit/inheritance/test_resolve.py, tests/unit/inheritance/test_resolution_matrix.py |
| PK-PROD-026 | processkit shall not create commits, branches, pull requests, pushes, or fetches as implicit side effects | conformance (Git boundary, absence check) | in scope | WP4-15 | journey inh/J1, inh/J7; unit/component: tests/conformance/inheritance/ |
| PK-INH-001 | A repository may declare any number of named upstreams in configuration, each with a Git source and a ref | core.inheritance (declarations) | in scope | WP4-02 | journey inh/J1, inh/J12; unit/component: tests/unit/inheritance/test_declarations.py, tests/unit/config/ |
| PK-INH-002 | When `processkit lock` runs, the processkit CLI shall resolve every ref, including the refs of transitive … | core.operations (lock), core.inheritance (service) | in scope | WP4-13 | journey inh/J1, inh/J5, inh/J6, inh/J7; unit/component: tests/unit/operations/test_lock.py, tests/unit/inheritance/test_changes.py; serving only from locked commits: WP4-11 |
| PK-INH-003 | processkit shall fetch upstream content only through the explicit command `processkit fetch` | conformance (no-network proof), architecture guard | in scope | WP4-15 | journey inh/J1, inh/J7; unit/component: tests/conformance/inheritance/; guard rule: WP4-01 |
| PK-INH-004 | If an upstream is missing, unreachable, or does not match its locked content digest, then `processkit fetch` … | core.operations (fetch, lock) | in scope | WP4-10 | journey inh/J6; unit/component: tests/unit/operations/test_fetch.py; lock half: WP4-13 |
| PK-INH-032 | processkit shall read upstream declarations from the `[[upstream]]` tables of `processkit.toml` in the shape of … | core.inheritance (declarations), core.config | in scope | WP4-02 | journey inh/J12; unit/component: tests/unit/inheritance/test_declarations.py, tests/unit/config/ |
| PK-INH-033 | processkit shall accept as `source` only an absolute local path, a `file://` URL, an `https://` URL, an … | core.inheritance (declarations), core.config | in scope | WP4-02 | journey inh/J12; unit/component: tests/unit/inheritance/test_declarations.py, tests/unit/config/ |
| PK-INH-034 | processkit shall not read, store, log, or pass a credential value for an upstream source | adapters.git_fetch | in scope | WP4-06 | journey inh/J12; unit/component: tests/component/git_fetch/ |
| PK-INH-035 | processkit shall resolve a `ref` in this order: a value of 40 or 64 lowercase hexadecimal digits is a commit … | core.inheritance (refs) | in scope | WP4-04 | component test only (also journey inh/J6); unit/component: tests/unit/inheritance/test_digest.py, tests/unit/inheritance/test_refs.py; real Git with a tag and a branch of one name: WP4-06 |
| PK-INH-036 | When `processkit fetch` runs, processkit shall resolve the ref of every declared upstream at its source, shall … | core.operations (fetch) | in scope | WP4-10 | journey inh/J1; unit/component: tests/unit/operations/test_fetch.py |
| PK-INH-037 | When `processkit fetch` stores a commit for which a lock names a content digest, processkit shall compute the … | core.operations (fetch), adapters.upstream_cache | in scope | WP4-10 | journey inh/J6; unit/component: tests/unit/operations/test_fetch.py; recorded-digest rule: WP4-05 |
| PK-INH-038 | processkit shall compute the content digest of a commit as `interfaces.yaml` states (`content_digest`): SHA-256 … | core.inheritance (digest) | in scope | WP4-04 | journey inh/J6; unit/component: tests/unit/inheritance/test_digest.py, tests/unit/inheritance/test_refs.py; independent recomputation from `git ls-tree`: WP4-06 |
| PK-INH-039 | If `processkit fetch` fails for one upstream, then it shall still try every other upstream, shall report one … | core.operations (fetch) | in scope | WP4-10 | journey inh/J1, inh/J6; unit/component: tests/unit/operations/test_fetch.py |
| PK-INH-040 | processkit shall write `processkit.lock` as JSON in the shape of `schemas/lock.schema.json`, with the … | core.inheritance (lockfile) | in scope | WP4-03 | journey inh/J1, inh/J9; unit/component: tests/unit/inheritance/test_lockfile.py |
| PK-INH-041 | processkit shall take the transitive entries of a declared upstream from the `processkit.lock` at that … | core.inheritance (locking) | in scope | WP4-13 | journey inh/J11; unit/component: tests/unit/operations/test_lock.py, tests/unit/inheritance/test_changes.py; fetch reports the same code: WP4-10 |
| PK-INH-042 | When `processkit lock` runs without `--update`, processkit shall keep every entry whose declared upstream still … | core.inheritance (locking) | in scope | WP4-13 | journey inh/J9; unit/component: tests/unit/operations/test_lock.py, tests/unit/inheritance/test_changes.py |
| PK-INH-043 | When `processkit lock --update` runs without UPSTREAM, processkit shall resolve every declared upstream again … | core.inheritance (locking) | in scope | WP4-13 | journey inh/J5; unit/component: tests/unit/operations/test_lock.py, tests/unit/inheritance/test_changes.py |
| PK-INH-044 | `processkit lock` shall write the lock only through the plan and confirmation rules of `cli@v1` (PK-CLI-004, … | core.operations (lock) on core.writes | in scope | WP4-13 | journey inh/J4, inh/J9; unit/component: tests/unit/operations/test_lock.py, tests/unit/inheritance/test_changes.py |
| PK-INH-045 | If `processkit.lock` fails `schemas/lock.schema.json` or has an unsupported `apiVersion`, then processkit shall … | core.inheritance (service) | in scope | WP4-11 | journey inh/J9; unit/component: tests/unit/inheritance/test_service.py, tests/unit/validation/test_inherited.py; lock states: WP4-03 |
| PK-INH-010 | processkit shall resolve the repository and its locked upstreams into one effective set of items, and the … | core.inheritance (resolver) | in scope | WP4-09 | journey inh/J1, inh/J4, inh/J11; unit/component: tests/unit/inheritance/test_resolve.py, tests/unit/inheritance/test_resolution_matrix.py; PK-TEST-003 matrix and order property: WP4-15 |
| PK-INH-011 | processkit shall keep the upstream identity of every inherited item | core.inheritance (resolver) | in scope | WP4-09 | journey inh/J1, inh/J2; unit/component: tests/unit/inheritance/test_resolve.py, tests/unit/inheritance/test_resolution_matrix.py |
| PK-INH-012 | processkit shall require an override to name the overridden upstream item and its version and to state a reason | core.inheritance (overrides) | in scope | WP4-07 | journey inh/J1, inh/J2, inh/J10; unit/component: tests/unit/inheritance/test_overrides.py |
| PK-INH-013 | An upstream may mark an item or a rule `final` | core.inheritance (overrides) | in scope | WP4-07 | journey inh/J3; unit/component: tests/unit/inheritance/test_overrides.py |
| PK-INH-014 | If two upstreams provide the same item, then processkit shall require the repository to declare which upstream … | core.inheritance (resolver) | in scope | WP4-09 | journey inh/J4, inh/J11; unit/component: tests/unit/inheritance/test_resolve.py, tests/unit/inheritance/test_resolution_matrix.py |
| PK-INH-015 | processkit shall attach to every served item its provenance: the originating repository, commit, and path, and … | core.inheritance (provenance) | in scope | WP4-08 | journey inh/J1; unit/component: tests/unit/inheritance/test_provenance.py; CLI and MCP surfaces: WP4-15 |
| PK-INH-016 | If an override no longer matches the upstream version it names, then `processkit validate` shall report the … | core.inheritance (overrides) | in scope | WP4-07 | journey inh/J5; unit/component: tests/unit/inheritance/test_overrides.py |
| PK-INH-046 | processkit shall build the effective item set of a repository from its local items and, for every declared … | core.inheritance (resolver) | in scope | WP4-09 | journey inh/J1, inh/J11; unit/component: tests/unit/inheritance/test_resolve.py, tests/unit/inheritance/test_resolution_matrix.py |
| PK-INH-047 | If two declared upstreams provide an item with the same identity, the same `provenance.origin`, and the same … | core.inheritance (resolver) | in scope | WP4-09 | journey inh/J11; unit/component: tests/unit/inheritance/test_resolve.py, tests/unit/inheritance/test_resolution_matrix.py |
| PK-INH-048 | If resolving an upstream's effective item set yields a diagnostic of severity `error` with an `inheritance.` … | core.inheritance (resolver) | in scope | WP4-09 | journey inh/J11; unit/component: tests/unit/inheritance/test_resolve.py, tests/unit/inheritance/test_resolution_matrix.py |
| PK-INH-049 | A repository shall declare a winner in a `[[winner]]` table of `processkit.toml` with the keys `item` (a typed … | core.inheritance (resolver) | in scope | WP4-09 | journey inh/J4; unit/component: tests/unit/inheritance/test_resolve.py, tests/unit/inheritance/test_resolution_matrix.py |
| PK-INH-050 | processkit shall allow an override and the `final` marks only for kinds whose schema defines `spec.overrides` … | core.inheritance (overrides) | in scope | WP4-07 | journey inh/J1, inh/J2; unit/component: tests/unit/inheritance/test_overrides.py |
| PK-INH-051 | processkit shall apply an override by its `spec.overrides.effect` (`content-kinds@v1` `standard.schema.json`) | core.inheritance (overrides) | in scope | WP4-07 | journey inh/J3, inh/J10; unit/component: tests/unit/inheritance/test_overrides.py |
| PK-INH-052 | A rule of a `replace` override is unchanged when it equals the upstream rule with the same `id` as a JSON … | core.inheritance (overrides) | in scope | WP4-07 | journey inh/J3; unit/component: tests/unit/inheritance/test_overrides.py |
| PK-INH-053 | An override shall be stale when its `spec.overrides.version` differs from the `spec.version` of the item it … | core.inheritance (overrides) | in scope | WP4-07 | journey inh/J5; unit/component: tests/unit/inheritance/test_overrides.py |
| PK-INH-054 | processkit shall report every inheritance condition with the diagnostic code, category, and scope that … | core.kernel (diagnostic catalog) | in scope | WP4-01 | component test only (also journey inh/J2); unit/component: tests/unit/test_architecture.py, tests/unit/generator/, tests/unit/inheritance/test_catalog.py |
| PK-INH-055 | processkit shall report the provenance of an item as `status.provenance` (`ontology@v1` … | core.inheritance (provenance) | in scope | WP4-08 | journey inh/J1, inh/J10; unit/component: tests/unit/inheritance/test_provenance.py |
| PK-INH-056 | Where processkit maps provenance to W3C PROV, it should use the mapping in `interfaces.yaml` (`prov_mapping`). … | documentation | in scope | WP4-15 | component test only; unit/component: tests/conformance/inheritance/; inspection of `docs/reference/inheritance.md`; a conformance test proves no PROV output exists |
| PK-INH-020 | When `processkit lock --update [UPSTREAM...]` runs, the processkit CLI shall show the items added, changed, … | core.inheritance (changes), core.operations (lock) | in scope | WP4-13 | journey inh/J5; unit/component: tests/unit/operations/test_lock.py, tests/unit/inheritance/test_changes.py; text lines: WP4-14 |
| PK-INH-021 | processkit shall treat a lock change as an ordinary file change reviewed through Git, and shall not update the … | conformance (read-only check) | in scope | WP4-15 | journey inh/J1, inh/J5, inh/J7; unit/component: tests/conformance/inheritance/; lock written only by the lock operation: WP4-13 |
| PK-INH-057 | Every run of `processkit lock` shall report a change summary in `data` in the shape of … | core.inheritance (changes) | in scope | WP4-13 | journey inh/J1, inh/J5, inh/J9; unit/component: tests/unit/operations/test_lock.py, tests/unit/inheritance/test_changes.py |
| PK-INH-058 | If a commit of the current lock is not in the local cache, then `processkit lock` shall treat the items of that … | core.inheritance (changes) | in scope | WP4-13 | component test only; unit/component: tests/unit/operations/test_lock.py, tests/unit/inheritance/test_changes.py |
| PK-INH-030 | processkit shall not let access rules, Roles, or Bindings of an upstream grant access in a downstream … | access control (P5) | deferred to PK1-P5: needs the evaluation of Roles and Bindings and the shared server; P4 records the declaring repository of every item so that P5 can leave out upstream Roles and Bindings; authority: roadmap PK1-P5 depends on PK1-P4 and lists `access-control@v1` but not `inheritance@v1`, so the owner must confirm the hand-off (baseline section 2) | — | journey inh/J8; in PK1-P5 |
| PK-INH-031 | An upstream may mark items as restricted | access control (P5) | deferred to PK1-P5: applies only to the shared server; P4 delivers `provenance.restricted` and `restrictedBy` on every item; authority: roadmap PK1-P5 depends on PK1-P4 and lists `access-control@v1` but not `inheritance@v1`, so the owner must confirm the hand-off (baseline section 2) | — | journey inh/J8; in PK1-P5 |
| PK-INH-059 | processkit shall import access rules only through the operator configuration key … | core.inheritance (access import check) | in scope (part): the key stays an operator key (project file: `cli.config-unknown-key`), and the check of the listed names against the lock with the warning `inheritance.import-unknown-upstream`, reported by `validate` and at stdio server start; the import itself and the shared-server start are P5; authority: roadmap PK1-P5 depends on PK1-P4 and lists `access-control@v1` but not `inheritance@v1`, so the owner must confirm the hand-off (baseline section 2) | WP4-11 | journey inh/J8; unit/component: tests/unit/inheritance/test_service.py, tests/unit/validation/test_inherited.py; journey step 5 runs now; steps 2 to 4 in PK1-P5 |
| PK-INH-060 | When the access rules of an upstream are imported, the Roles and Bindings that this upstream declares itself … | access control (P5) | deferred to PK1-P5: grants are evaluated by `access-control@v1`; authority: roadmap PK1-P5 depends on PK1-P4 and lists `access-control@v1` but not `inheritance@v1`, so the owner must confirm the hand-off (baseline section 2) | — | journey inh/J8; in PK1-P5 |
| PK-INH-061 | A repository shall mark its own items as restricted in the list `restricted` of the `[downstream]` table of … | core.inheritance (provenance) | in scope (part): `[downstream] restricted` is read, the mark follows the item through every level, and `inheritance.restricted-unknown-item` is reported; the effect on a shared server is P5 (PK-INH-031) | WP4-08 | journey inh/J8; unit/component: tests/unit/inheritance/test_provenance.py; journey steps 6 and 7 run now |
| PK-INH-062 | While processkit serves over stdio or runs a CLI command, processkit shall serve restricted inherited items to … | core.inheritance (provenance) | in scope | WP4-08 | journey inh/J8; unit/component: tests/unit/inheritance/test_provenance.py; journey step 6 runs now |

## Handed over from PK1-P2 and PK1-P3

| ID | Gist | Component | Classification | Work package | Verification |
|---|---|---|---|---|---|
| PK-MODEL-022 | When a reference targets an inherited item, processkit shall resolve it through the inheritance lock and shall … | core.inheritance (provenance), core.validation (refs) | in scope: handed over (deferred to PK1-P4 in PK1-P2) | WP4-08 | journey ontology/J6; unit/component: tests/unit/inheritance/test_provenance.py |
| PK-MODEL-041 | Extensions shall not redefine published concepts | core.validation (extensions) | in scope: P4 remainder, use of an upstream extension and its namespace owner | WP4-11 | journey ontology/J8; unit/component: tests/unit/inheritance/test_service.py, tests/unit/validation/test_inherited.py |
| PK-MODEL-057 | When a user runs `processkit api-resources`, the processkit CLI shall return the registry document with the … | core.operations (ontology) | in scope: P4 remainder, concepts and relation types of inherited OntologyExtensions | WP4-11 | journey ontology/J8; unit/component: tests/unit/inheritance/test_service.py, tests/unit/validation/test_inherited.py |
| PK-MODEL-066 | The known Containers shall be the root Container and the Containers of the effective item set, which includes … | core.validation (containers) | in scope: P4 remainder, Containers of locked upstreams are known; a local Container named like an inherited one is a conflict | WP4-11 | journey ontology/J4; unit/component: tests/unit/inheritance/test_service.py, tests/unit/validation/test_inherited.py |
| PK-MODEL-074 | If a local OntologyExtension declares a namespace that an inherited OntologyExtension declares, then validation … | core.validation (extensions) | in scope: handed over (deferred to PK1-P4 in PK1-P2) | WP4-11 | journey ontology/J8; unit/component: tests/unit/inheritance/test_service.py, tests/unit/validation/test_inherited.py |
| PK-STORE-003 | processkit shall hold only caches and fetched upstream copies in `.processkit/` | adapters.upstream_cache | in scope: P4 remainder, fetched upstream copies under `.processkit/` and their rebuild by `fetch` | WP4-05 | journey repository-storage/J3; unit/component: tests/component/upstream_cache/, tests/unit/inheritance/test_tree_reader.py |
| PK-STORE-041 | processkit shall attribute every served result to a working-copy revision | core.serving (snapshot) | in scope: P4 remainder, the lock and its upstream items take part in the attributed revision | WP4-12 | journey repository-storage/J9; unit/component: tests/unit/serving/test_snapshot_upstreams.py, test_health_upstreams.py |
| PK-STORE-062 | processkit shall report the working-copy revision as the object in `schemas/revision.schema.json`. processkit … | core.serving (snapshot), core.inheritance (provenance) | in scope: P4 remainder, inherited items are never uncommitted; they are attributed through the lock | WP4-12 | journey repository-storage/J9; unit/component: tests/unit/serving/test_snapshot_upstreams.py, test_health_upstreams.py |
| PK-CONT-003 | processkit shall include in every served result the item's kind, name, version, source repository and path, … | core.inheritance (provenance) | in scope: P4 remainder, source repository of an inherited item (upstream origin) | WP4-08 | journey content-kinds/J3; unit/component: tests/unit/inheritance/test_provenance.py |
| PK-CONT-021 | processkit shall require every item to declare `spec.applicability`, at least one label, or both | core.inheritance (service) | in scope: P4 remainder, profiles of locked upstreams are known to validation | WP4-11 | journey content-kinds/J1, content-kinds/J6; unit/component: tests/unit/inheritance/test_service.py, tests/unit/validation/test_inherited.py |
| PK-STD-006 | A Standard that overrides an inherited Standard shall declare `spec.overrides.effect` as `replace` or `amend` | core.inheritance (overrides) | in scope: P4 remainder, applying `replace` and `amend` | WP4-07 | journey content-kinds/J11; unit/component: tests/unit/inheritance/test_overrides.py |
| PK-STD-007 | If an amending override names in `ruleLevels` a rule that the upstream Standard does not have, then validation … | core.inheritance (overrides) | in scope: handed over (deferred to PK1-P4 in PK1-P2) | WP4-07 | journey content-kinds/J11; unit/component: tests/unit/inheritance/test_overrides.py |
| PK-CONT-023 | A ProcessSpecification, Skill, or MCPServer entry may declare `spec.final` and a `spec.overrides` with effect … | core.inheritance (overrides) | in scope: P4 remainder, `spec.final` and `replace` applied for ProcessSpecification, Skill, MCPServer | WP4-07 | journey content-kinds/J11; unit/component: tests/unit/inheritance/test_overrides.py |
| PK-CLI-004 | When a command writes, the processkit CLI shall print its plan, and every writing command shall support … | core.operations (lock, fetch) | in scope (part): P4 remainder, plan and `--dry-run` of `lock` and `fetch`; `migrate` is P7 | WP4-13 | journey cli/J4; unit/component: tests/unit/operations/test_lock.py, tests/unit/inheritance/test_changes.py; fetch half: WP4-10 |
| PK-CLI-005 | The processkit CLI shall run read commands offline from committed files, the lock, and the local cache | core.inheritance (service) | in scope: P4 remainder, reads use the lock and the local cache; an unfetched upstream is `cli.upstream-not-fetched` | WP4-11 | journey cli/J4; unit/component: tests/unit/inheritance/test_service.py, tests/unit/validation/test_inherited.py |
| PK-CLI-042 | When `processkit validate -f -` reads a draft from standard input, the processkit CLI shall use the kind that … | core.operations (validate) | in scope: P4 remainder, a draft is checked against the inherited items (override rules) | WP4-11 | journey cli/J2; unit/component: tests/unit/inheritance/test_service.py, tests/unit/validation/test_inherited.py |
| PK-CLI-043 | When `processkit validate` is run without TYPE and without `-f`, the processkit CLI shall validate the whole … | core.operations (validate) | in scope: P4 remainder, `validate` checks overrides and the lock | WP4-11 | journey cli/J2; unit/component: tests/unit/inheritance/test_service.py, tests/unit/validation/test_inherited.py |
| PK-CLI-044 | When `processkit lock` runs, the processkit CLI shall resolve upstreams only from data that `processkit fetch` … | core.operations (lock) | in scope: handed over (deferred to PK1-P4 in PK1-P2) | WP4-13 | journey cli/J4; unit/component: tests/unit/operations/test_lock.py, tests/unit/inheritance/test_changes.py |
| PK-CLI-052 | Every writing command shall accept `--dry-run=none/client/server`; `--dry-run` without a value shall mean … | core.operations (fetch, lock) | in scope (part): P4 remainder, the three dry-run modes of `fetch` and `lock`; `migrate` is P7 | WP4-10 | journey cli/J4, cli/J11; unit/component: tests/unit/operations/test_fetch.py; lock half: WP4-13 |
| PK-SEC-001 | processkit shall treat content from the repository and its upstreams as untrusted data | conformance | in scope (part): added by this baseline (security/J2 upstream half, named for P4 in the PK1-P3 matrix); upstream content gains no authority and cannot leave its copy; access rules of other repositories are P5 | WP4-15 | journey security/J2; unit/component: tests/conformance/inheritance/ |
| PK-SEC-002 | processkit shall label served content with its kind and provenance so an agent can distinguish an … | core.inheritance (provenance) | in scope: added by this baseline; upstream origin on every served item of every surface | WP4-08 | journey security/J4; unit/component: tests/unit/inheritance/test_provenance.py; surfaces: WP4-15 |
| PK-SEC-003 | processkit shall not execute content, run scripts from skills, evaluate templates with code, or follow URLs … | adapters.git_fetch | in scope: added by this baseline; no hook, filter, submodule, or script of an upstream runs, no URL in upstream content is followed | WP4-06 | journey security/J4; unit/component: tests/component/git_fetch/; absence check: WP4-15 |
| PK-SEC-005 | processkit shall not access the network or emit telemetry in default operation. processkit shall access the … | conformance (no-network proof) | in scope (part): P4 remainder, `fetch` is the only command that reaches a source and reaches only the declared sources; the shared server is P5 | WP4-15 | journey security/J4, security/J8; unit/component: tests/conformance/inheritance/ |
| PK-SEC-015 | processkit shall not accept a credential value as a command-line argument, shall not place a credential value … | adapters.git_fetch | in scope (part): P4 remainder, argument vectors of every Git child process of `fetch`; the shared server is P5 | WP4-06 | journey security/J5; unit/component: tests/component/git_fetch/ |
| PK-SEC-018 | When `processkit lock` runs, processkit shall not access the network | core.operations (lock) | in scope: handed over (deferred to PK1-P4 in PK1-P2 and PK1-P3) | WP4-13 | journey security/J8; unit/component: tests/unit/operations/test_lock.py, tests/unit/inheritance/test_changes.py; runtime proof: WP4-15 |
| PK-SEC-021 | When processkit reads a repository file, a file of the local cache, draft content, or a configuration file, … | adapters.upstream_cache | in scope: added by this baseline; the size limit before parsing for every file of an upstream copy | WP4-05 | journey security/J3; unit/component: tests/component/upstream_cache/, tests/unit/inheritance/test_tree_reader.py |
| PK-SEC-028 | processkit shall not read, store, or pass credentials for upstream Git sources | adapters.git_fetch | in scope: handed over (deferred to PK1-P4 in PK1-P3); Git credentials during `fetch` | WP4-06 | journey security/J5; unit/component: tests/component/git_fetch/; source check re-verified: WP4-02 |
| PK-PROD-006 | processkit shall assemble context per request from the repository revision, the resolved inheritance lock, the … | core.serving (snapshot) | in scope: P4 remainder, the resolved lock is an assembly input | WP4-12 | journey mcp/J2; unit/component: tests/unit/serving/test_snapshot_upstreams.py, test_health_upstreams.py |
| PK-MCP-030 | The MCP server shall use as assembly inputs the working-copy revision, the lock, the caller's access set, and … | core.serving (snapshot) | in scope: P4 remainder, the resolved lock and the inherited items as assembly inputs | WP4-12 | journey mcp/J2; unit/component: tests/unit/serving/test_snapshot_upstreams.py, test_health_upstreams.py |
| PK-MCP-032 | The MCP server shall cache assembled results under a key derived from content digests, the lock digest, the … | core.serving (cache) | in scope: P4 remainder, invalidation when the lock or an upstream copy changes (journey 2 step 2b) | WP4-12 | journey mcp/J2; unit/component: tests/unit/serving/test_snapshot_upstreams.py, test_health_upstreams.py |
| PK-MCP-042 | When the working copy, the lock, or the local cache changes, the MCP server shall detect the change and serve a … | core.serving (snapshot) | in scope: P4 remainder, changes of the lock and of the local cache give a consistent new generation | WP4-12 | journey mcp/J2, mcp/J7, mcp/J9; unit/component: tests/unit/serving/test_snapshot_upstreams.py, test_health_upstreams.py |
| PK-MCP-089 | The MCP server shall run the health checks listed in `interfaces.yaml` (`health.checks`) when health is read | core.serving (health) | in scope: P4 remainder, real evaluation of the checks `lock` and `upstreams-fetched` | WP4-12 | journey mcp/J10; unit/component: tests/unit/serving/test_snapshot_upstreams.py, test_health_upstreams.py; variant b |
| PK-MCP-090 | processkit shall read the profiles a repository declares from the top-level key `profiles` of `processkit.toml` … | core.serving (profiles) | in scope: P4 remainder, profiles of every locked upstream are known | WP4-12 | journey mcp/J8; unit/component: tests/unit/serving/test_snapshot_upstreams.py, test_health_upstreams.py |
| PK-MCP-092 | The MCP server shall check the working copy, the lock, and the local cache for changes at the start of each … | core.serving (snapshot), adapters.probe | in scope: P4 remainder (PK1-P3 amendment F-02), the local upstream cache is checked at the start of each request | WP4-12 | journey mcp/J9; unit/component: tests/unit/serving/test_snapshot_upstreams.py, test_health_upstreams.py |

## Journey coverage by work package

| Journey | Runs in this cycle | Work packages |
|---|---|---|
| inh/J1 (release journey 4) | whole | WP4-10, -13, -11, -07, -08, -14 |
| inh/J2 | whole | WP4-09, -07 |
| inh/J3 | whole | WP4-07 |
| inh/J4 | whole | WP4-09, -13 |
| inh/J5 | whole (E-01 for step 3) | WP4-13, -07, -14 |
| inh/J6 | whole | WP4-10, -04, -06 |
| inh/J7 | whole | WP4-11, -12, -15 |
| inh/J8 | steps 5, 6, 7 (steps 1 to 4 PK1-P5) | WP4-08, -11 |
| inh/J9 | whole | WP4-03, -11, -13 |
| inh/J10 | whole | WP4-07, -08 |
| inh/J11 | whole (E-02, E-03) | WP4-09, -10, -13 |
| inh/J12 | whole | WP4-02, -06 |
| cli/J4 | whole | WP4-10, -11, -13 |
| security/J2 | upstream half | WP4-05, -15 |
| security/J5 | steps 4 and 6 | WP4-06, -02 |
| security/J8 | steps 6 and 7 | WP4-13, -15 |
| ontology/J4 step 12, J6 step 1, J8 steps 6 and 7 | the inherited steps | WP4-11, -08 |
| content-kinds/J11 | whole | WP4-07 |
| repository-storage/J3 | whole | WP4-05, -12 |
| mcp/J2 step 2b, J9 lock and fetch steps, J10 variant b | the lock and upstream steps | WP4-12 |
