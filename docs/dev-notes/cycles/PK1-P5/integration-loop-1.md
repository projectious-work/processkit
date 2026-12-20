# PK1-P5 — integration loop 1

Phase branch `feat/pk1-p5-access` (implementation and acceptance tests
merged). Run: `uv run pytest tests/acceptance/access -q --tb=short`,
240 tests, 234 passed, 6 failed. The 6 failures were rerun outside the
full run (their three files alone; the context test also singly) and
failed again in the same assertion with the same values; none depends on
timing or load. No failure is an infrastructure failure. The responses
behind each failure were captured from the shared server (principal A of
the common fixture over OIDC, principal B and an unbound principal over
x509) and compared with the contract.

Contract used: the frozen specifications under `spec/` (mainly
`spec/access-control/v1`, with `spec/mcp-context-serving/v1` and the
transport and server parts of `spec/security/v1`), the interim readings
of `dev-notes/cycles/PK1-P5/plan-amendments.md` (F-02 to F-28 with N-31
to N-37, E-01, E-02, E-03, the provisional defaults), `plan-review.md`,
`baseline.md` section 5 (N-01 onward), `implementation-log.md` (D5-01 to
D5-09), and the plan amendments of PK1-P2, PK1-P3, and PK1-P4.
Hierarchy: schemas and fixtures, then numbered requirements, then
journeys and interface prose.

Counts by failing test: implementation defect 0; test defect 6; contract
defect 0; infrastructure failure 0. Counts by finding: test defect 2
(IL5-01 with 5 tests, IL5-02 with 1 test).

Check for hidden second causes: with only the disputed expectation
neutralised in a probe outside the worktree (the `processkit:health`
entry removed from the compared `resources/list` result; the bare name
`fin-std` removed from the forbidden strings), all 6 tests pass. No
other assertion of these tests fails.

## 1. Classification

| Finding | Tests | Classification | Spec references | Rationale |
|---|---|---|---|---|
| IL5-01 | `access/test_acc_nondisclosure.py::test_forbidden_resource_read_equals_a_missing_resource[aa-secret-engineering]`, `[eng-secret-engineering]`, `[fin-std-finance]`; `access/test_acc_verbs.py::test_list_operations_need_the_list_verb`; `access/test_acc_x509.py::test_authenticated_principal_without_binding_reads_nothing` | test defect | Interim reading IL3-06 (`dev-notes/cycles/PK1-P3/plan-amendments.md`); mcp-context-serving@v1 PK-MCP-088, PK-MCP-067, `interfaces.yaml` `resources`; access-control@v1 `interfaces.yaml` `authorization.operation_declarations` (`resources/read of processkit:health`, verb none), PK-ACC-020, PK-ACC-023, PK-ACC-033, PK-ACC-045 | Each test compares the whole `resources/list` result with the item resources only (or with an empty list). Interim reading IL3-06 decides that `processkit:health` is listed and counted. The health resource needs no verb, carries no item content, and is readable by any authenticated principal, so its entry is no access grant and discloses no item. Observed: the entry `processkit:health` first, then exactly the item resources the principal may list. The item part of every result equals the expectation. |
| IL5-02 | `access/test_acc_nondisclosure.py::test_context_ranking_is_unaffected_by_forbidden_items` | test defect | access-control@v1 PK-ACC-024; journey J1 (expected results of A) and the common fixture ("`eng-std` references `fin-std`"); `interfaces.yaml` `filtering.surfaces` (references, get_context); `dev-notes/cycles/PK1-P5/baseline.md` N-17; `plan-review.md` F-04 | The test requires the string `fin-std` to be absent from the whole `get_context` result of principal A at level 1. The common fixture makes `eng-std`, which A may get, carry the reference `Standard/finance/fin-std` in its own `spec.references`. PK-ACC-024 withholds the target's title, labels, and content, not the reference text; N-17 states that the reference text is content of an item the caller may read. Observed: `items` holds `eng-std` only, `excluded.items` is empty, no diagnostics; `fin-std` occurs once, in `eng-std`'s `spec.references[0].ref`; no title, summary, rule text, or label of `fin-std`, `eng-secret`, or `aa-secret` occurs. The level 0 result passes. |

## 2. Return to implementation track

No implementation defect in this loop. Nothing is returned.

## 3. Return to acceptance-test track

### IL5-01 — `processkit:health` is an entry of `resources/list`

Test IDs:

- `access/test_acc_nondisclosure.py::test_forbidden_resource_read_equals_a_missing_resource`
  (all three parameter sets), the final assertion on the listed URIs;
- `access/test_acc_verbs.py::test_list_operations_need_the_list_verb`,
  the assertion on the listed URIs;
- `access/test_acc_x509.py::test_authenticated_principal_without_binding_reads_nothing`,
  the assertion that `resources/list` is empty.

Specification reference: interim reading IL3-06 in
`dev-notes/cycles/PK1-P3/plan-amendments.md` ("A `resources/list` page
holds at most the page size; `processkit:health` is listed and
counted"); mcp-context-serving@v1 PK-MCP-088 and `interfaces.yaml`
`resources` (the resource `processkit:health` exists on both
transports); access-control@v1 `interfaces.yaml`
`authorization.operation_declarations`: `resources/read of
processkit:health` has verb none, "carries no item content", and "any
authenticated principal may read it"; `resources/list` requires the
verb `list` for the items it lists (PK-ACC-045, PK-ACC-023).

Rationale: the tests assert that the complete `resources/list` result
of an authenticated principal consists of item resources only, or is
empty for a principal without a Binding. Under IL3-06 the health
resource is an entry of that list for every caller that may read it,
and access-control@v1 lets every authenticated principal read it.
Deny by default (PK-ACC-020) and filtering (PK-ACC-023) apply to items;
the health entry is not an item and names none (PK-ACC-033,
PK-MCP-089). The contract does not state the position of the entry in
the list, so a test may not rely on it.

What the contract supports, and what the corrected tests may assert:

- the entries of `resources/list` whose URI has the form
  `processkit://<namespace>/<kind>/<name>` are exactly the items the
  principal may list, in the order kind, namespace, name; for a
  principal without a Binding there is none;
- every other entry has the URI `processkit:health`, and there is at
  most one such entry;
- no entry names or describes an item the principal may not list.

The strictness on items stays as it is: an item resource that the
principal may not list must still fail the test.

### IL5-02 — the reference text of a readable item is not a leak

Test ID:
`access/test_acc_nondisclosure.py::test_context_ranking_is_unaffected_by_forbidden_items`,
the assertion that none of the identifying strings of the forbidden
items occurs in the raw `get_context` result (it fails in the level 1
round on the string `fin-std`).

Specification reference: access-control@v1 PK-ACC-024 ("shall return
the reference as unresolved, without the target's title, labels, or
content"); journey J1, expected results of A ("`eng-std`'s reference to
`fin-std` is unresolved without `fin-std`'s title, labels, or
content"); the common fixture of `journeys.md` ("`eng-std` references
`fin-std`"); `interfaces.yaml` `filtering.surfaces`, surface
`references`; `dev-notes/cycles/PK1-P5/baseline.md` N-17 ("The
reference text is content of an item the caller may read"), accepted
as a recorded residual limit in `plan-amendments.md`.

Rationale: in the common fixture the Standard `eng-std`, which
principal A may get, has the reference `Standard/finance/fin-std` in
its own specification. A `get_context` result at level 1 carries the
specification of each selected item, so the result for A necessarily
contains that reference text. The contract requires the reference to
be returned, as unresolved, and withholds three things of the target:
title, labels, and content. The target's name inside the reference
text of a readable item is not among them, and N-17 says so
explicitly. The arrangement (the common fixture, level 1, and "the
name `fin-std` occurs nowhere") therefore cannot be satisfied under
the contract. The test of journey J1 for `get` and `explain` already
excludes the bare name `fin-std` from the forbidden strings for the
same reason; this test must do the same wherever the result carries
`eng-std` at level 1 or above.

What the contract supports, and what the corrected test may assert:

- `items` holds `eng-std` only, `excluded.items` is empty, and there
  are no diagnostics (unchanged);
- the title, summary, rule text, and labels of `fin-std`, and every
  identifying string of `eng-secret` and `aa-secret` including their
  names, are absent from the result (unchanged);
- the name `fin-std` occurs only inside the reference text of
  `eng-std` (`Standard/finance/fin-std`), and nowhere else in the
  result: not as an item, not in `excluded`, not in a diagnostic, not
  in a URI. The test may assert this instead of dropping the name
  check.

The level 0 round is unaffected and keeps its full check.

## 4. Contract defects for the integration owner

None in this loop.

Two points for the owner's attention; neither changes a classification:

- IL5-01 rests on interim reading IL3-06, and IL5-02 on N-17. Both are
  interim readings that still wait for the owner's confirmation
  (`PK1-P3/plan-amendments.md`; `PK1-P5/plan-amendments.md`, blocked
  decision 5 and the provisional default "Residual disclosure"). If
  the owner decides the more restrictive alternative for either one
  (`processkit:health` not listed; the reference to a forbidden target
  removed or masked in the referring item), the classification of that
  finding turns into an implementation defect and the tests stay as
  they are. For N-17 that alternative needs a specification change,
  because PK-ACC-024 says the reference is returned.
- Proposed specification changes, as already recorded:
  `mcp-context-serving@v2` states whether and where `processkit:health`
  is listed; `access-control@v2` states which members of a reference to
  a forbidden target are served (PK-ACC-024, N-17).

## 5. Notes

- Determinism: all 6 failures are content comparisons; each failed in
  the full run and again when rerun outside it, with identical values.
- Nothing was changed in the worktree except this file. Nothing was
  committed.
