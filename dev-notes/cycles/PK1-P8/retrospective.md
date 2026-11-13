# PK1-P8 — retrospective over PK1-P1 to PK1-P8 (cycle §11)

Written on 2026-11-12 by the integration owner's session, after PK1-P8
verification round 1 and before round 2. Source: the cycle records
under `dev-notes/cycles/` and the dev notes. A helper agent collected
the numbers from the records; a sample was checked against the files.
Where a record does not state a fact, this file says "not recorded".
Nothing here is a decision; section 7 holds proposals for the owner.

Bottom line: the independent reviews and verifications found every
blocking and major defect below while the test suites were green. The
largest costs were late defects in PK1-P5, a rule on review rounds
that left corrections unverified, and two process errors of the
integration owner.

## 1. Planned and actual decomposition

| Cycle | Planned | Actual |
|---|---|---|
| PK1-P1 and PK1-P2 (joint) | 18 work packages, waves 0 to 6, one implementing agent with at most 3 parallel sub-agents | As planned through wave 6; then integration loop 1, two verification rounds, and a closure in which the integration owner re-checked the two major findings of round 2 himself |
| PK1-P3 | 13 work packages, waves 0 to 5 | Agent cap amended to three across both tracks; one item added after loop 1 (shutdown of the stdio server); one finding handed to PK1-P4 |
| PK1-P4 | 15 work packages, waves 0 to 6 | Finding R-01 corrected after both verification rounds were used |
| PK1-P5 | 14 work packages, waves 0 to 4 | Blocked on owner decisions, continued on provisional defaults; a delta plan review added; both verification rounds failed; a redesign (the principal view) after round 1 and a further design change after round 2 |
| PK1-P6 | no plan, no cycle directory | Proof delivered; dogfooding not done, waits for the owner |
| PK1-P7 | 10 work packages, waves 0 to 4 | Started from the PK1-P4 code, in parallel with PK1-P5; a separate agent re-derived the golden corpora |
| PK1-P8 | 10 work packages (WP8-00 to WP8-09), 6 waves, two implementation agents and the acceptance track | WP8-00 replaced by entry gate E0; WP8-09 not run; WP8-08 not done at verification round 1; no integration-loop record; round 1 ended "beta candidate ready: no" |

## 2. What reviews and verifications caught that tests did not

Every plan review ended "approve with amendments" in one round.

| Cycle | Plan review: blocking, major, minor |
|---|---|
| PK1-P1 and PK1-P2 | 2, 7, 11 |
| PK1-P3 | 1, 8, 8 |
| PK1-P4 | 1, 9, 9 |
| PK1-P5 | 1, 11, 16; delta review 0, 1, 10 |
| PK1-P7 | 3, 7, 6 (from the headings; no total recorded) |
| PK1-P8 | 1, 12, 9 |

Blocking and major findings of the verification rounds, with the
suite counts that the report records for the same commit:

| Cycle, round | Verdict | Blocking and major findings | Suites at that commit |
|---|---|---|---|
| P2, round 1 | not accepted | F-01 (blocking): writes and reads follow directory links outside the root. F-02: the committed-target check fails open. F-03: JSON values crash or corrupt. F-04: terminal control sequences pass through | 355 unit and 979 acceptance passed |
| P2, round 2 | not accepted yet | R-01: a link created while the prompt waits is written through. R-02: names that are not UTF-8 crash every command | 368 unit and 979 acceptance passed |
| P3, round 1 | not accepted | V-01: a float budget is accepted and ignored. V-02: the `lock` health check passes without running. V-03: validating clients reject every result (specification inconsistency) | 527 unit, 979 and 214 acceptance passed |
| P3, round 2 | accepted, conditional on owner records | none | — |
| P4, round 1 | not accepted | F-01: `fetch` misses a transitive digest mismatch. F-02: undeclared nested lock entries are served. F-03: a damaged cached commit is reported as fetched | 710 unit, 1351 acceptance; "a green suite does not close them" |
| P4, round 2 | conditionally accepted | none; R-01 corrected afterwards | — |
| P5, round 1 | not passed | V-01, V-02, V-03, all blocking: a revoked intermediate CA is accepted; a readable extension reveals an unreadable one; a Container cycle reveals an unreadable parent | 1050 unit and 240 access acceptance passed |
| P5, round 2 | not passed | W-01 (blocking): an unreadable extension hides a readable item. W-02: memory grows without bound beyond 16 access sets | 1081 unit passed |
| P7, round 1 | not complete | F-01: large integers are changed in annotations. F-02: the plan binds re-read digests, not the converted bytes | 968 unit and 236 migration acceptance passed |
| P7, round 2 | conforms | none | — |
| P8, round 1 | beta candidate ready: no | V1-B1 (blocking): the matrix describes another branch. V1-01: `fetch` writes through a swapped ancestor. V1-03: the guide counts anonymous access as an authenticator. V1-04: the release notes misstate the performance record. V1-05: dev note, roadmap links, feature freeze missing | 1694 unit passed |

Totals: 6 blocking and 18 major findings in eleven rounds, all found
with green suites. Two kinds dominate: races and hostile input in the
write path (P2 F-01, R-01, R-02; P8 V1-01), and disclosure through
cross-item rules on the shared server (P5 V-02, V-03, W-01). The
acceptance tests of the cycle covered none of them; the verifier found
each with a reproduction of its own.

## 3. Integration friction

- **Parallel PK1-P5 and PK1-P7.** PK1-P7 started from the PK1-P4 code
  while PK1-P5 ran. No direct merge between the two is recorded;
  PK1-P8 merged both. The roadmap dependency (PK1-P7 after PK1-P6) was
  not followed and is an open owner item (OD-52).
- **Merges between tracks.** PK1-P3 took PK1-P2 and PK1-P5 took PK1-P4
  with one conflict each, both in `common.py`; PK1-P4 had
  conflicts in `docs/dependencies.md` and a manifest. PK1-P7 took
  PK1-P4 twice without conflict.
- **Out-of-scope reformatting, twice.** PK1-P2: `ruff format` ran on
  `tests/` and reformatted the acceptance `conftest.py` and five other
  files; reverted before a commit. PK1-P5: commit `62276557`
  reformatted the same class of files; `57846f37` restored them. The
  lint scope of the gate was never fixed in one place (FU-18).
- **A stale commit.** The PK1-P8 plan (WP8-00, step 1) inspected
  `62276557` although `57846f37` already followed it (plan-review
  finding 1). A test run on a stale merge is not recorded as such in
  any cycle file; the related recorded facts are that the first PK1-P8
  matrix was never regenerated after its first commit (V1-B1) and that
  the artifact runs describe `5763ed60`, not the final candidate.
- **Integration loops.** Failures by class (implementation, test,
  contract), as findings/tests: P2 6/14, 4/6, 1/3 of 979 tests; P3
  3/4, 3/3, 2/2 of 215; P4 3/2, 2/2, 1/1 of 158; P5 test defects only,
  2/6 of 240; P7 test defects only, 3/125 of 236. No infrastructure
  failure in any loop. The PK1-P7 record says that one sentence in the
  specification would have prevented 123 of its failures.

## 4. Specification gaps, by count

Ambiguities per cycle baseline (E: essential, N: non-essential), with
the items added during the cycle: P2 E 2, N 21; P3 E 3, N 27; P4 E 3,
N 35; P5 E 3, N 38; P7 E 6, N 26 or more; P8 A8-01 to A8-15. Contract
defects in the implementation logs: P2 8, P3 7, P4 11, P5 9.

Open owner decisions per specification (`baseline.md` section 5; a row
that names several specifications counts under each):

| Specification | Rows |
|---|---|
| `inheritance@v1` | 20 |
| `access-control@v1` | 17 |
| `mcp-context-serving@v1` | 16 |
| `cli@v1` | 14 |
| `v0-migration@v1` | 11 |
| `security@v1` | 10 |
| `ontology@v1` | 6 |
| `repository-storage@v1` | 7 |
| `content-kinds@v1` | 5 |
| `docs/v1` | 6 |
| none (roadmap, process, policy) | 8 |

100 rows in all (94 when this retrospective was written; OD-95 to OD-100
were added after the corrections for verification round 1, and the table
above was brought to that state). The matrix has 7 specification
inconsistencies and 41 rows that are satisfied only under an interim
reading.

## 5. Late defect detection: PK1-P5

1. The delta plan review found that a revocation-list file could add
   trust anchors (DR-01, major).
2. Integration found that a correction had made `/healthz` stale.
3. Verification round 1 found three blocking defects; the correction
   was a redesign: a remote principal is served from a view of the
   items it may read.
4. Verification round 2 found a blocking and a major defect in that
   redesign, and a revocation bypass through delta lists.
5. The corrections of round 2 changed the design again (bounded view
   cache, refusal of delta lists). The two rounds were used, so the
   integration owner re-ran the verifier's scripts only.

Closure state, as recorded: "corrected, not independently
re-verified". Each round found a blocking defect in the result of the
correction before it. Nothing in the records supports the assumption
that the third state is free of one.

## 6. Process errors of the integration owner

1. **The instruction on V-08 and V-09.** The integration owner told
   the PK1-P5 implementation track to implement two findings that the
   verifier had marked "for the owner" as restrictive interim
   readings. Both contradicted numbered requirements. The plan review
   of PK1-P8 found it; the instruction was withdrawn and the contract
   behaviour restored. The owner list had described the result as
   "hardened", which was also wrong.
2. **Statuses presented before independent verification.** The first
   PK1-P8 matrix defaulted every row without an override to
   "satisfied", presented closures that only the integration owner or
   the implementer had checked as satisfied, and was not regenerated
   after the branch changed. The plan review asked for the qualifier
   "closure not independently verified"; it was accepted and not
   applied. Verification round 1 found both (V1-B1).
3. **"Owner decision" for choices of the integration owner.** Records
   of PK1-P4, PK1-P5, and PK1-P7 called interim readings "owner
   decisions" or "accepted". They were reworded or received correction
   notes in PK1-P8.
4. **Records not kept current.** The release notes, the baseline, the
   owner list ("61"), and the handover described earlier states at the
   time of verification (V1-04, V1-12, V1-13).

## 7. Proposals for the owner

Proposals only. None is applied to `.standards/` or to `AGENTS.md`.

For the company standards:

1. **Cycle standard §8 and §9, review rounds.** A correction of a
   blocking or major finding is verified by the verifier before the
   phase closes, also when the round budget is used. The state
   "corrected, not independently re-verified" is named in the standard
   as a state that blocks completion, and for a security-critical
   phase the budget is "until a round finds no blocking finding", or
   an explicit owner acceptance.
2. **Cycle standard §8, statuses.** A conformance matrix takes every
   status from a verifier's statement. A generator never defaults a
   row to "satisfied"; a row without a positive statement is
   "unverified". The matrix states the commit it describes and is
   regenerated at the verified commit.
3. **Cycle standard §7, authority.** The rule of the PK1-P8 plan
   amendments becomes part of the standard: the integration owner
   chooses between readings where the contract is silent or
   contradicts itself; he does not change behaviour that a numbered
   requirement states and does not accept residual risk. Records use
   "interim reading" and "provisional default", never "owner decision"
   or "accepted", until the owner has answered.
4. **Cycle standard §8, adversarial verification.** For write paths
   and for access filtering, the verification brief requires
   reproductions of races, hostile input, and differential disclosure,
   because journey-based acceptance tests do not reach them. The
   reproductions become tests of the repository.
5. **Cycle standard §0, owner decisions.** One owner-decision list per
   product from the first cycle, with stable numbers, instead of a
   list assembled in the last phase; a phase does not start on
   provisional defaults for essential ambiguities without a recorded
   owner answer or an explicit owner waiver.
6. **Roadmap standard.** A phase that splits into a container part and
   a host part, or a proof part and a part that waits for the owner
   (PK1-P6, PK1-P8), is two roadmap items.
7. **Host standard.** State how a platform matrix, whose purpose is to
   run the candidate's tests on the host, relates to the rule that
   candidate-controlled data must not select commands.

For this repository's `AGENTS.md`:

1. Name the lint and format scope once (`src tools tests/unit
   tests/fakes`) and forbid formatting commands on `tests/acceptance`
   and on files outside a track's ownership.
2. Before a test run that serves as evidence, record `git rev-parse
   HEAD` and the tree state in the same log; a result without its
   commit is not evidence.
3. A record that states a count or a state of the branch (the matrix,
   the release notes, the owner list) is regenerated or re-read in the
   same commit that changes the state; counts in user pages point to
   the list instead of repeating the number.
4. Implementation tracks do not implement findings that a verifier
   marks "for the owner", whoever instructs them.
5. A cycle with a shared server or a write path plans its verification
   with at least one adversarial reproduction per finding class of
   section 2.

Model and agent accounting, for §11: every reviewer and verifier was
Claude Opus 5.5 in a separate session; at most three agents ran at
once; helper agents of the PK1-P8 verification made two wrong claims
that the verifier caught by re-checking. Cost per phase is not
recorded in any cycle file; recording it is a further proposal.
