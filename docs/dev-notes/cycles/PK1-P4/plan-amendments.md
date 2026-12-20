# PK1-P4 — plan amendments after review (plan revision 2)

Integration owner: the primary session. Designated plan reviewer: Claude
Opus 5.5 (`claude-opus-5-5`, Anthropic), a separate agent without the
author's reasoning. Review: `plan-review.md`, verdict "approve with
amendments", 1 round.

This file amends `plan.md`, `baseline.md`, and `traceability.md`; where
it disagrees with them, this file governs. Every finding F-01 to F-19 of
`plan-review.md` is accepted with the amendment stated there, including
the new items N-33 (sources read from lock files are classified and never
echoed), N-34 (cache metadata fits the parser limits), and N-35 (an
outdated lock resolves the direct entries of the lock in use).

## Interim readings pending owner decision

| Item | Interim reading | Proposed specification change |
|---|---|---|
| E-01 | PK-INH-057 governs: an item may be in `added` and in `newlyConflicting`. | `inheritance@v2`: correct journey 5 step 3. |
| E-02 | PK-STORE-056 holds: fixtures commit the lock before a later `lock` run that changes it. | `inheritance@v2`: correct the preconditions of journeys 3, 4, and 11 and `cli` journey 4. |
| E-03 | Candidates are compared in the providing upstream's own frame, before re-framing (F-09); the merged item reports the first declared upstream in code-point order, or the winner. | `inheritance@v2`: state the comparison. |

## Deferral hand-off

PK-INH-030, -031, -060 and the P5 halves of PK-INH-059, -061,
PK-SEC-001, -005, -015 go to PK1-P5; the P7 halves of PK-CLI-004 and -052
go to PK1-P7. The roadmap lists `inheritance@v1` only for PK1-P4, so the
owner confirms this hand-off.

## Readings and decisions added during integration and verification

Verification ran its two rounds (`verification-1.md`,
`verification-2.md`; verifier: Claude Opus 5.5, `claude-opus-5-5`,
Anthropic). Round 2: conditionally accepted, 78 of 82 rows satisfied, 3
deferred to PK1-P5, 1 partially satisfied (PK-INH-041, minor finding
R-01, returned to the implementation track as owned follow-up). No
blocking or major finding remains.

| Item | Interim reading or state | Proposed specification change |
|---|---|---|
| IL4-06, O-3 | An item-scoped finding (`inheritance.winner-missing`, an `inheritance.upstream-invalid` that names an item) is an error in `validate` and for the item it concerns, a warning on multi-item results, and never a failure of a single-item read of another, resolved item. | `inheritance@v2`: `reported_by` for these codes. |
| Store versus follow (F-02) | `fetch` stores every commit the serving lock names, verified against the serving lock's digest. A source that appears only in an upstream's own lock without a declaration on its path is never contacted; no undeclared entry is resolved, copied into the serving lock, or served; such an upstream is `inheritance.upstream-lock-invalid`. | `inheritance@v2`: state both rules. |
| O-2 | The URL query and fragment of a source are shown as `[REDACTED]` everywhere except in `processkit.lock`, which keeps the source as declared (`lock.schema.json`). A token in a query is therefore committed with the lock. | `inheritance@v2`: forbid a query in sources, or store a redacted form. |
| N-09 after a mismatch | After a `fetch` that reported a digest mismatch, `lock` exits 0 with an empty plan, because the mismatching commit was not kept. | `inheritance@v2`: clarify. |
| D-06 | A stale override upstream: PK-INH-053 (still applies) governs over the literal PK-INH-048. | `inheritance@v2`: align. |
| D-09 | `lock` without declarations creates `{"upstreams": []}`. | `inheritance@v2`: state it. |
| O-1 | The serving repository's own `core.fsmonitor` runs through the working-copy `git status` of every command (PK1-P2 code, not the fetch adapter). | Owner decides whether to disable it for processkit's Git calls. |
| O-4 | Health is `blocked` while tools keep serving under an outdated lock. | `mcp-context-serving@v2`: align health with PK-INH-045. |
| O-5, O-7 | Invalid upstream `processkit.toml` values are ignored downstream; `fetch --dry-run=server` does not list the commits a real run would fetch. | `inheritance@v2`. |
| Git floor | Git 2.47.0, tested with 2.47.3 only. | Owner confirms the floor. |

Open evidence gaps, owned by PK1-P8: sources over `https` and `ssh` and
an authenticated source were not exercised; no measurement with
upstreams (PK-PERF-002).

## Closure of the round-2 follow-up (2026-11-12)

Finding R-01 (PK-INH-041) and observation O-9 were corrected by the
implementation track (`942e3d11`): a serving lock whose nested entries
differ from the upstream's own valid lock is `inheritance.lock-outdated`
at every depth, only entries both locks name alike are resolved, and
plain `processkit lock` rebuilds the transitive entries from the
upstream's own lock. Suites after the correction: 727 unit tests and
1351 acceptance tests pass, without skips. The review gate had used its
two rounds; the unit tests of the correction use real Git repositories
for the three variants of the verifier's reproduction.

Changed again by this correction, for the owner: with a transitive
digest tampered in the serving lock and the commit refused by `fetch`,
plain `lock` now fails with `cli.upstream-not-fetched` and leaves the
lock unchanged (round 2 had judged "exit 0 with an empty plan" as
conforming to N-09). Both readings keep the lock unchanged; an
`inheritance@v2` clarification is proposed.
