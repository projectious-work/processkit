# PK1-P4 — implementation verification, round 2

Gate §8 of `.standards/spec-driven-development-cycle.md`, final round.
Verifier: the same independent agent as round 1 (Claude Opus 5.5), which
wrote neither the code nor the tests. Phase branch
`feat/pk1-p4-inheritance` at `4cc20acd` (corrections `f16fe67d` and
`7c542d20`). Date: 2026-11-12.

## Verdict

**Conditionally accepted.** All three major findings of round 1 (F-01
to F-03) and the minor findings F-04 to F-06 are closed; none of the
variants tried to break the fixes succeeded. No blocking or major
finding remains. Two minor findings remain (section 4): R-01 leaves one
row partially satisfied and needs a correction or an owner-authorized
deferral (cycle standard §9); R-02 (the roadmap `devNote` link) is the
integration owner's closure item.

## 1. Basis and method

Contract as in round 1 (`verification-1.md` section 1), plus the
integration owner's interim readings for this round, taken as given
(none is a decision of the product owner):
(a) "store versus follow": `fetch` stores every commit the serving lock
names, each verified against the serving lock's digest; a source that
appears only in an upstream's own lock without a declaration on its path
is never contacted; no undeclared entry is resolved, copied into the
serving lock, or served; (b) O-2: query and fragment of a source are
shown as `[REDACTED]` everywhere except `processkit.lock`; (c) O-3: an
item-scoped `inheritance.upstream-invalid` follows the IL4-06 rule;
(d) O-6: URL components starting with `-` are rejected.

Evidence produced by this verifier:

- `uv run pytest -q`: 723 passed. `tools/generate.py --check`: exit 0.
  `uv run pytest tests/acceptance/inheritance -q`: 158 passed. The
  whole acceptance suite was not rerun (1351 passed at round 1; the
  track reports 1351 passing after the corrections).
- The round-1 reproductions of F-01 to F-06, rerun unchanged.
- New variants for F-02 (10 scenarios) with the recording `git`
  wrapper on `PATH`, for F-03 (18 kinds of cache damage), for F-04 and
  O-6 (10 sources), for O-2 (a reachable `file://` source whose path
  contains `?t=<token>`), and for O-3.
- Regression probes of round 1, rerun on the corrected code: 23 hostile
  sources and 20 hostile refs; serving `.git`, upstream `.git`, `HOME`,
  and working tree byte-identical after reads, `fetch`, `lock`, and
  every dry-run mode; hostile serving, user, and upstream Git
  configuration; offline reads with every source removed (the wrapper
  records only `rev-parse` and `status` for `validate`, `get`,
  `describe`, `get context`, `lock`, `lock --update`, and a stdio
  session); provenance of 63 objects valid against the schema and equal
  in CLI and MCP; the PK-TEST-003 matrix; lock bytes identical in a
  fresh clone with other mtimes and after swapping `[[upstream]]`
  tables; six concurrent fetches; process-group kill on interrupt; the
  PK1-P3 health hand-off (check `lock` failed for unparsable, empty,
  schema-invalid, unsupported-version, outdated, and absent locks). No
  regression found.

## 2. Counts

82 rows of `traceability.md`.

| Classification | `inheritance@v1` | Handed over | Total |
|---|---|---|---|
| satisfied | 44 | 34 | 78 |
| partially satisfied | 1 | 0 | 1 |
| not satisfied | 0 | 0 | 0 |
| not applicable (deferred to PK1-P5) | 3 | 0 | 3 |
| unverifiable | 0 | 0 | 0 |
| specification inconsistency | 0 | 0 | 0 |

Re-classification of the 10 rows that were partially satisfied in
round 1:

| ID | Round 1 | Round 2 | Evidence |
|---|---|---|---|
| PK-INH-004 | partially | satisfied | F-01 reproduction: `fetch` exits 3 with `inheritance.digest-mismatch` for the direct and for the transitive entry, cache present or deleted; `expected` is the serving lock's digest |
| PK-INH-037 | partially | satisfied | same; the mismatching commit is reported `failed` and not kept; restoring the lock and fetching again serves |
| PK-INH-036 | partially | satisfied | F-03 variants: every damaged blob or manifest is replaced by the next `fetch` and reads serve again |
| PK-INH-039 | partially | satisfied | a commit is reported `fetched`/`present` only when reads can use it; otherwise `failed` with a diagnostic |
| PK-INH-041 | partially | partially | F-02 closed for upstream locks; R-01 for inconsistent nested entries of the serving lock |
| PK-INH-046 | partially | satisfied | no undeclared entry at any depth is served (section 3) |
| PK-INH-033 | partially | satisfied | `HTTPS://`, `Https://`, `HTTP://` with user information are `cli.config-forbidden-key`; never echoed |
| PK-SEC-028 | partially | satisfied | same |
| PK-CLI-005 | partially | satisfied | after F-01 and F-03, "Run processkit fetch." either restores reads or `fetch` reports the reason |
| PK-CLI-052 | partially | satisfied | `fetch --dry-run[=client|server]` leaves no `.processkit/` when absent and an existing cache byte-identical |

## 3. Requirements that are not "satisfied"

| ID | Classification | Evidence | Required closure |
|---|---|---|---|
| PK-INH-041 | partially satisfied | a serving lock whose nested entry contradicts the declared upstream's own lock is reported with the code and fix for an invalid upstream lock, and plain `lock` keeps the entry (R-01) | R-01, or owner-authorized deferral |
| PK-INH-030 | not applicable | deferred to PK1-P5 | PK1-P5 |
| PK-INH-031 | not applicable | deferred to PK1-P5; P4 part verified | PK1-P5 |
| PK-INH-060 | not applicable | deferred to PK1-P5 | PK1-P5 |

### F-02 variants (recording `git` wrapper; "contacted" means an
`ls-remote` or `fetch` argument vector names the source)

| Scenario | `fetch` / `lock` | Served | Undeclared source contacted |
|---|---|---|---|
| upstream lock adds `company/extra` (round-1 case) | `inheritance.upstream-lock-invalid` (outdated), lock not written | no | no |
| depth 2: upstream lock adds `company2/base/extra` | same | no | no |
| depth 2: intermediate lock itself tainted, copied consistently above | same | no | no |
| diamond: one tainted and one clean upstream | same | no | no |
| upstream declares `company`, its lock names `company` with another source | same | no | no |
| upstream lock names `company` with another ref | same | no | no |
| upstream lock adds an entry with another name | same | no | no |
| serving lock adds `platform/extra` | fetch 0; `lock-outdated` | no | yes (named by the serving lock, decision a) |
| serving lock adds `platform/company/extra` | fetch 0; see R-01 | no | yes (decision a) |
| serving lock's `platform/company` swapped to another source | fetch 0; `lock-outdated` | no | yes (decision a) |
| serving lock adds an undeclared direct entry | fetch 0; `lock-outdated` | yes, by PK-INH-045 ("serve from the lock as it is", reading N-35); plain `lock` removes it | yes (decision a) |

The last row serves an undeclared entry of the serving lock. PK-INH-045
requires this for direct entries; decision (a) is read as concerning
entries reached through an upstream. Recorded for the owner, no
finding.

### F-03 variants

Blob truncated, modified, emptied, deleted, unreadable, a link to an
outside file, a dangling link; the blobs root deleted; a manifest
garbled, truncated, deleted; `refs.json` garbled: `fetch` repairs and
reads serve (exit 0), the outside file is unchanged. A blob or manifest
replaced by a directory, a blob directory, `sources/`, or `tmp/`
replaced by a link, and `tmp` as a file: `fetch` exits 3 with
`inheritance.upstream-unreachable` (reason `cache-directory`) and
reports the commit `failed`; nothing is written through a link. The
fix text of that diagnostic ("Check the source and the network") does
not point at the cache; noted as O-9.

## 4. Findings

### R-01 (minor) — inconsistent nested entries of the serving lock

Specification: PK-INH-041 (transitive entries are taken from the
declared upstream's lock at its locked commit; `inheritance.upstream-
lock-invalid` concerns an upstream's own lock), PK-INH-045 (fix
`run processkit fetch, then processkit lock`), PK-INH-054 (each
condition with the code `interfaces.yaml` lists).

Reproduction:

1. `company` (no upstreams) with one Standard, tag `v1`; `platform`
   declares `company` at `v1`, fetched, locked, committed; `extra` is
   another repository with one Standard.
2. A project declares `platform`; `fetch`, `lock --yes`, commit.
3. Add to the project's `processkit.lock` the entry
   `platform/company/extra` (source, commit, and true digest of
   `extra`); commit; `processkit fetch`.
4. `processkit validate -o json`; `processkit get Standard -A -o json`;
   `processkit lock --yes -o json`.

Observed: `validate` reports `inheritance.upstream-lock-invalid` for
`platform` (reason `outdated`, fix "In that upstream, run processkit
fetch and processkit lock, and commit the lock.") and
`inheritance.lock-outdated`; `get` exits 1 and serves only `platform`'s
own items (the `company` Standard is withheld). `platform`'s lock is
valid; the inconsistency is in the serving lock. With the extra entry at
depth 1 (`platform/extra`) the same state gives only
`inheritance.lock-outdated` and the `company` Standard is served. In
both cases, and when `platform/company` is swapped to another source,
plain `processkit lock` exits 0 with an empty plan and keeps the entry,
although the fix of `inheritance.lock-outdated` names `processkit lock`;
only `lock --update` removes it.

Expected: a serving lock whose entries below a declared upstream differ
from that upstream's own lock at its locked commit is reported as
`inheritance.lock-outdated` of the serving lock at any depth, not as an
invalid upstream lock; reads behave as at depth 1. Running the reported
fix (`fetch`, then `lock`) yields a lock whose transitive entries are
those of the upstream's lock (PK-INH-041), or the fix names `lock
--update`.

Severity: minor. It needs a hand-edited or badly merged serving lock;
nothing undeclared is served.

### R-02 (minor, integration owner) — roadmap evidence link

Round-1 F-07, second half. `roadmap.yaml` still has no `devNote` for
PK1-P4 (PK1-P1 to PK1-P3 have one). The development note is updated to
the integrated state and lists the owner items. Closure belongs to the
integration owner (cycle standard §10).

## 5. Reported behaviour changes

1. `cli.upstream-not-fetched` only for entries the resolution asked
   for (N-01 narrowed). With the commit of `platform` removed from the
   cache, reads report one `cli.upstream-not-fetched` for `platform` and
   none for `platform/company`, and serve nothing inherited. PK-CLI-005
   requires the failure "if a read command needs an upstream that has
   not been fetched"; an entry below a missing one is not needed until
   its parent is available, and the reported fix restores both.
   **Conforms.**
2. `lock` exits 0 with an empty plan after a `fetch` that reported a
   digest mismatch. The mismatching commit is not kept (PK-INH-037), so
   the kept entry is not compared (reading N-09; IL4-01 limited N-09 to
   an absent cache, which is this state). `validate` and reads report
   `cli.upstream-not-fetched`, and `fetch` repeats the mismatch with
   `expected` and `actual`, so the user is not left without the reason.
   **Conforms to the accepted readings.** Recommended to the owner as an
   `inheritance@v2` clarification: whether `lock` should report a
   recorded mismatch of a kept entry whose commit is absent.

## 6. Owner items and decisions

- O-1, O-4, O-5, O-7 are recorded as owner items in the implementation
  log (section "Verification round 1") and in the development note
  ("What remains"). Unchanged behaviour confirmed for O-1
  (`core.fsmonitor` of the serving repository runs through the
  working-copy status) and O-4 (health `blocked` under an outdated
  lock).
- O-2 implemented as decided: with a reachable source whose URL path
  carries `?t=<token>`, no output of `fetch`, `lock`, `get`,
  `describe`, `validate`, `config view` (JSON and text) or of the MCP
  tools `list` and `explain` contains the token;
  `status.provenance.origin.source` ends in `?[REDACTED]`;
  `processkit.lock` keeps the source as declared.
- O-3 implemented as decided: an upstream error about one item fails
  `validate`, is absent from `describe` of another item (exit 0), is a
  warning on `get TYPE -A`, and an error next to `item-not-found` for
  the item itself.
- O-6 implemented: a port, user, host, or first path segment starting
  with `-`, and a non-numeric port, are `cli.config-invalid-value`.
- Decisions (a) to (d) are recorded in the implementation log; they are
  not yet in `plan-amendments.md`. Recording them there, with O-1, O-4,
  O-5, O-7 and the clarification of section 5 item 2, is the owner's.
- New observation O-9: the fix text of `inheritance.upstream-unreachable`
  with reason `cache-directory` names the source and the network, not
  the cache directory.

## 7. Design risks for PK1-P5

Unchanged from round 1 section 8, except that F-02 no longer lets an
upstream introduce undeclared repositories. Remaining: identity of
imports and `restrictedBy` by lock entry name across diamonds; upstream
Roles and Bindings in the effective set; item names in diagnostics and
summaries; the access set in the cache key and health; and, new, that an
undeclared direct entry of a serving lock is served under
`inheritance.lock-outdated` (PK-INH-045), so a shared server must not
import access rules for entries that are not declared.

## 8. Return to implementation track

Phrased against the contract only.

1. R-01 — When the entries of the serving `processkit.lock` below a
   declared upstream differ from that upstream's own lock at its locked
   commit, at any depth, processkit shall report
   `inheritance.lock-outdated` for the serving lock (an error in
   `validate`, a warning elsewhere), shall not report
   `inheritance.upstream-lock-invalid` for an upstream whose own lock is
   valid, and shall serve as it does when the difference is one level
   deep. The fix that `inheritance.lock-outdated` names shall produce a
   lock whose transitive entries are those of the declared upstreams'
   own locks (PK-INH-041): either plain `processkit lock` replaces the
   inconsistent transitive entries, or the fix names `processkit lock
   --update`. Alternatively the owner defers this with authority.
2. R-02 — integration owner: add the PK1-P4 `devNote` link in the
   roadmap.

Repeat after correction: the reproduction of R-01 at depths 1 and 2 and
with a swapped source.

## Correction note (PK1-P8)

Added on 2026-11-12 under PK1-P8 plan review finding 6 (rows 3 and 9 of
"Owner decisions missing from the list"). Section 1 called the readings
(a) to (d) "the integration owner's decisions". The product owner has
not decided them (OD-61). Until the owner answers, each is an interim
reading of the integration owner. Only the wording was corrected;
nothing else in this record was changed.

Second note, added on 2026-11-12 under finding V1-11 of the PK1-P8
verification round 1. Further phrases of this report read as settled
and are not: "Conforms to the accepted readings" (item on the lock
after a digest mismatch), the heading "Owner items and decisions",
"O-2 implemented as decided", "O-3 implemented as decided", and
"Decisions (a) to (d)". Each names an interim reading of the
integration owner. The product owner has decided none of them; they
are the open rows OD-28 (O-3), OD-30 (O-2), OD-31, OD-61, and OD-63 of
`dev-notes/cycles/PK1-P8/baseline.md`, section 5. The verifier's text
is unchanged.
