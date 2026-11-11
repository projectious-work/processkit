# PK1-P4 — integration loop 1

Phase branch `feat/pk1-p4-inheritance` (implementation and acceptance
tests merged). Run:
`uv run pytest tests/acceptance/inheritance -q --tb=short`, 158 tests,
153 passed, 5 failed. The whole acceptance suite: 1346 of 1351 pass.
Every failure was reproduced by hand against the CLI (and, where an MCP
equivalent matters, the stdio server) in temporary Git repositories with
local-path upstreams. No failure is an infrastructure failure; the 5
failures are deterministic.

Contract used: the frozen specifications under `spec/` (mainly
`spec/inheritance/v1`), the interim readings of
`dev-notes/cycles/PK1-P4/plan-amendments.md` (E-01, E-02, E-03, F-01 to
F-19 of `plan-review.md` including N-33 to N-35, F-07, F-08, F-12), and
the plan amendments of PK1-P2 and PK1-P3. `baseline.md` section 5 (N-01
to N-32) and `implementation-log.md` (D-01 to D-11) were read as known
readings of the implementation track. Hierarchy: schemas, then numbered
requirements, then journeys and interface prose.

Counts by failing test: implementation defect 2; test defect 2; contract
defect 1; infrastructure failure 0. Counts by finding: implementation
defect 3 (IL4-01, IL4-02, IL4-05); test defect 2 (IL4-03, IL4-04);
contract defect 1 (IL4-06). IL4-05 is a second, independent cause found
in the scenario of the test of IL4-04: that test is classified as a test
defect (IL4-04 decides its first failing assertion), and it would still
fail on IL4-05 after the test is corrected.

## 1. Classification

| Finding | Tests | Classification | Spec references | Rationale |
|---|---|---|---|---|
| IL4-01 | `inheritance/test_inh_failures.py::test_cached_commit_is_not_used_for_another_digest` | implementation defect | PK-INH-004 (second sentence), PK-INH-037; `interfaces.yaml` `commands[lock].cached_digest_mismatch`, `errors.owned` (`inheritance.digest-mismatch`, `reported_by: [fetch, lock]`, evidence `{expected, actual}`); cli@v1 PK-CLI-028; baseline N-07, N-09 | The lock entry of a declared upstream names a digest other than the digest of the cached commit. Plain `lock` exits 0 with an empty summary and no diagnostic. PK-INH-004 requires `lock` to fail when "the cached content does not match its locked content digest"; this clause is not conditional on `lock` needing data. N-09 (no cache needed when every entry is kept) covers only the first clause ("lacks data that `lock` needs"); N-07 itself says `lock` compares the recorded digest with the lock entry. |
| IL4-02 | `inheritance/test_inh_failures.py::test_ref_that_yields_no_commit_is_missing[unknown-commit]` | implementation defect | `schemas/fetch-result.schema.json` `refs[].commit` ("Commit the ref resolved to; null when resolution failed"); PK-INH-035 ("If no step yields a commit, then the ref is missing"), PK-INH-036 ("resolve the ref ... at its source"); `interfaces.yaml` `ref_resolution.none_found` | A `ref` of 40 lowercase hex digits that names no commit at the source: `fetch` correctly fails with `inheritance.upstream-missing`, but `data.refs[0].commit` repeats the value instead of `null`. No step yields a commit, so the ref is missing and resolution failed; the schema then requires `null`. A non-null value reports a resolution that did not happen. |
| IL4-03 | `inheritance/test_inh_handover.py::test_mcp_results_equal_the_cli_for_inherited_items` | test defect | cli@v1 PK-CLI-051, `interfaces.yaml` `mcp_mapping` (header comment and entry `get TYPE -n N, else root; omitted with -A` = `list.namespace`), PK-CLI-040; mcp-context-serving@v1 `normalization` (`namespace` unchanged), `cache_key.preimage`, PK-MCP-079 | The test compares `get TYPE` (no `-n`, no `-A`) with `list(kind)` (no `namespace`). By PK-CLI-051 the CLI passes the root namespace, so the equivalent call is `list(kind, namespace="root")`; `list(kind)` equals `get TYPE -A`. The normalized arguments differ, so `data.cacheKey` must differ. Every other member is equal; all other compared pairs of the test are equal. |
| IL4-04 | `inheritance/test_inh_lock_update.py::test_outdated_lock_fails_validate_and_warns_elsewhere[other-source]` | test defect | PK-INH-045, PK-INH-036, PK-INH-037; cli@v1 PK-CLI-005, PK-CLI-028; `schemas/fetch-result.schema.json` `commits` ("each source and commit pair at most once"); `interfaces.yaml` `files[.processkit/]` ("internal layout not a contract"); interim reading N-35 | The fixture rewrites the `source` of the lock entry to a source that was never fetched and requires `validate` to exit 1. Under N-35 the entry is used with its own `source`. The contract does not say that a commit fetched from one source satisfies a lock entry that names another source (PK-INH-037 gives digest equality as a necessary condition only; the fetch result identifies needed commits by source and commit). If it does not, `cli.upstream-not-fetched` (environment) is correct and PK-CLI-028 gives exit 3. The test asserts what the contract leaves open; it tolerates any exit code for `get` in the same state, but not for `validate`. PK-INH-045 can be verified for "other source" without this question. |
| IL4-05 | same test as IL4-04 (second cause; no test fails on it alone) | implementation defect | PK-INH-045; interim reading F-07 (`plan-review.md`: error "in every form of `processkit validate`"); `interfaces.yaml` `errors.owned` (`inheritance.lock-outdated`, "error in validate; warning elsewhere") | When the lock is outdated and a lock entry is also not usable from the cache, `validate` reports `inheritance.lock-outdated` with severity `warning`. PK-INH-045 and F-07 require severity `error` in `validate` without exception. The exit code stays 3 (PK-CLI-028), so only the severity is wrong. |
| IL4-06 | `inheritance/test_inh_winners.py::test_journey_11_transitive_upstreams_and_diamonds` | contract defect | PK-INH-014; journey 11 step 3, journey 4 step 1 ("neither is served silently"); `interfaces.yaml` `errors.owned` (`inheritance.winner-missing` scope `item`, no `reported_by`; `inheritance.conflict` `reported_by: [validate, read commands (item status)]`); cli@v1 PK-CLI-028; mcp-context-serving@v1 PK-MCP-058, `health.checks` (`content`: degraded); baseline N-13; implementation log WP4-11 reading 2 | With a winner declared for one item and none for another, `describe` of the resolved item returns the complete item but exits 1, because `inheritance.winner-missing` of the other item is an error diagnostic of the result. The test requires exit 0. No requirement, schema, or journey says which read results carry `inheritance.winner-missing`, so neither side can be judged. Best-supported reading: section 4. |

## 2. Return to implementation track

Each item states expected against observed behaviour in contract terms.

### IL4-01 — `lock` must fail when the cached commit does not match the locked digest

Contract: PK-INH-004: "If the local cache lacks data that `processkit
lock` needs, or the cached content does not match its locked content
digest, then `processkit lock` shall fail and report the exact upstream
and the reason." `interfaces.yaml` `commands[lock]`:
`cached_digest_mismatch: inheritance.digest-mismatch; the lock is not
written`. `errors.owned`: `inheritance.digest-mismatch`, category
`environment`, scope `upstream`, `reported_by: [fetch, lock]`, evidence
`{expected, actual}`. PK-INH-037: a cached commit is used only for a
lock entry whose digest equals the digest computed when the commit was
stored. The second clause of PK-INH-004 does not depend on whether the
run has to resolve anything; the reading N-09 ("needs no cached data")
covers only an absent cache.

Inputs: a project that declares one upstream `platform` (which itself
locks `company`), fetched and locked. In `processkit.lock`, the `digest`
of entry `platform` is replaced by another value that is valid against
`schemas/lock.schema.json`; the lock is committed. The local cache is
unchanged and holds the locked commit with its true digest. The
declaration is unchanged.

Command: `processkit lock --yes -o json`.

Expected: exit code 3; outcome `failed`; one diagnostic
`inheritance.digest-mismatch` with severity `error`, category
`environment`, that names `platform`, with `evidence.expected` equal to
the digest in the lock entry and `evidence.actual` the digest computed
for the cached commit; `processkit.lock` is byte-identical afterwards.

Observed: exit code 0; outcome `succeeded`; no diagnostic; `data` is the
empty summary (`upstreams`, `added`, `changed`, `removed`,
`newlyConflicting` all empty); the plan is empty. The same holds when
the digest of the transitive entry `platform/company` is replaced.
(Read commands in the same state fail with `cli.upstream-not-fetched`,
which is not disputed.)

### IL4-02 — `fetch` must report a null commit for a commit-ID ref that the source does not have

Contract: `schemas/fetch-result.schema.json` `refs[].commit`: "Commit the
ref resolved to; null when resolution failed." PK-INH-035: "a value of
40 or 64 lowercase hexadecimal digits is a commit ID; ... If no step
yields a commit, then the ref is missing." PK-INH-036: `fetch` resolves
the ref of every declared upstream "at its source". `interfaces.yaml`
`ref_resolution.none_found`: "the ref is missing
(`inheritance.upstream-missing` in fetch)".

Inputs: a project that declares one upstream whose `source` is a
reachable local repository and whose `ref` is
`0123456789abcdef0123456789abcdef01234567`, a well-formed commit ID that
names no object in that repository. No lock exists.

Command: `processkit fetch -o json`.

Expected: exit code 3; one error `inheritance.upstream-missing`
(category `environment`) that names the upstream, with the value in
`evidence.ref` or `evidence.commit`; `data.refs` has one entry for the
upstream with `commit` `null`, because no step yielded a commit and the
resolution failed.

Observed: exit code and diagnostic as expected (`evidence.commit` holds
the value); but `data.refs[0].commit` is
`"0123456789abcdef0123456789abcdef01234567"`, and `data.commits` lists
that value with `result` `failed`. For a missing tag, branch, or full
reference name the same member is `null`, as expected. Only the value of
`data.refs[].commit` is in dispute; this finding does not constrain
whether `data.commits` lists the failed commit.

### IL4-05 — `validate` must report an outdated lock as an error also when an upstream is not fetched

Contract: PK-INH-045: when the lock does not match the declarations,
"`processkit validate` shall report `inheritance.lock-outdated` as a
validation failure, and the other commands shall report it as a
warning". Interim reading F-07 (`plan-review.md`, accepted in
`plan-amendments.md`): `inheritance.lock-outdated` is an error in every
form of `processkit validate` and in the MCP `validate` tool.
`interfaces.yaml` `errors.owned`: severity "error in validate; warning
elsewhere". cli@v1 PK-CLI-028: the exit code is derived from the
categories of the error diagnostics; `environment` precedes
`validation`.

Inputs (either gives the observation):

1. A project with one declared upstream, fetched and locked; then the
   `ref` of the lock entry is changed by hand (the lock is outdated) and
   the local cache directory `.processkit/` is deleted.
2. The same project with the cache intact; the `source` of the lock
   entry is changed by hand to a source that was never fetched, so that
   the implementation treats the entry as not fetched.

Command: `processkit validate -o json`.

Expected: `inheritance.lock-outdated` is reported with severity `error`
and category `validation`, next to the `cli.upstream-not-fetched`
error(s). The exit code is 3 by PK-CLI-028 while an environment error is
present.

Observed: exit code 3; `cli.upstream-not-fetched` with severity `error`;
`inheritance.lock-outdated` with severity `warning`. With the cache
intact and only the `ref` changed, `validate` reports
`inheritance.lock-outdated` as an error and exits 1, as required; the
severity is wrong only when a not-fetched error is reported in the same
run. By F-07 the MCP `validate` tool must carry the same severity.

## 3. Return to acceptance-test track

### IL4-03 — `inheritance/test_inh_handover.py::test_mcp_results_equal_the_cli_for_inherited_items`

Spec reference: cli@v1 PK-CLI-051 ("When a resource command is run
without `-n`/`--namespace`, the processkit CLI shall use the namespace
of the root Container ... with `-A` ... shall omit `namespace` from the
MCP call"); cli@v1 `interfaces.yaml` `mcp_mapping` (header: "except
namespace: without -n the CLI passes the root Container's namespace, and
with -A it omits namespace"; entry `get TYPE -n N, else root; omitted
with -A` = `list.namespace`); mcp-context-serving@v1 `normalization`
(`namespace`: unchanged), `cache_key.preimage` (the normalized arguments
are part of the preimage), PK-MCP-079.

Rationale: the test compares `processkit get <kind> -o json` with the
tool call `list(kind=<kind>)`. These are not the same input: the CLI
call maps to `list(kind=<kind>, namespace="root")`, and
`list(kind=<kind>)` without `namespace` maps to `get <kind> -A`. Since
the normalized arguments differ, the contract requires different
`data.cacheKey` values, so `data` cannot be equal. Compare `get <kind>`
with `list(kind, namespace="root")`, or `get <kind> -A` with
`list(kind)`. The accepted PK1-P3 acceptance tests already pair the
calls this way. The other pairs of the test (`get TYPE NAME --level 1`
with `get`, `describe` with `explain`, `get context` with
`get_context`) follow the mapping and need no change.

### IL4-04 — `inheritance/test_inh_lock_update.py::test_outdated_lock_fails_validate_and_warns_elsewhere[other-source]`

Spec reference: PK-INH-045; PK-INH-036 and PK-INH-037; cli@v1
PK-CLI-005 and PK-CLI-028; `schemas/fetch-result.schema.json` `commits`
("each source and commit pair at most once"); `interfaces.yaml`
`files[.processkit/]` ("internal layout not a contract"); interim
reading N-35 of `dev-notes/cycles/PK1-P4/plan-amendments.md` (under an
outdated lock, the direct entries of the lock are resolved, each with
its own `source`, `commit`, and `digest`).

Rationale: the case rewrites the `source` of the lock entry to a source
from which nothing was ever fetched and then requires `processkit
validate` to exit with code 1. That exit code holds only if the lock
entry with the new source counts as fetched. The contract does not say
so: PK-INH-037 names digest equality as a condition for using a cached
commit, not as a sufficient one, and the fetch result identifies needed
commits by source and commit. If the entry counts as not fetched,
PK-CLI-005 requires `cli.upstream-not-fetched` as an environment
failure, and PK-CLI-028 lets `environment` decide the exit code (3)
before `validation`. The test therefore asserts an outcome the contract
leaves open. It already allows any exit code for `get` in this state
(`rc=None`), but not for `validate`. What PK-INH-045 and reading F-07
do fix, and what the case should assert: `validate` reports
`inheritance.lock-outdated` with severity `error`, category
`validation`, scope `file`, and a fix that names `processkit fetch` and
`processkit lock`; other commands report it as a warning; the lock is
not rewritten. Either accept an environment failure next to the
`inheritance.lock-outdated` error for this case (exit code 3 when
`cli.upstream-not-fetched` is reported, else 1), or arrange "other
source" so that the lock entry keeps the fetched source and the
declaration names another source; then exit code 1 is determined by the
contract. The other three cases of the parameter set are unaffected.

## 4. Contract defects for the integration owner

### IL4-06 — Which read results carry `inheritance.winner-missing`

Tests: `inheritance/test_inh_winners.py::
test_journey_11_transitive_upstreams_and_diamonds` (journey 11 step 3).

The gap: PK-INH-014 requires a declared winner; `errors.owned` gives
`inheritance.winner-missing` category `validation` and scope `item`,
without `reported_by`. Journey 4 step 1 says "neither is served
silently"; journey 11 step 3 runs `validate` and `describe Standard
code-review -o json` while `Standard/secure-coding` still has no winner,
and expects "`code-review` validates and `origin.upstream` is
`security/company`; `secure-coding` still fails with
`inheritance.winner-missing`". Nothing states whether a read command
that addresses another, resolved item reports the finding as an error
diagnostic, and with it exit code 1 (PK-CLI-028) and `isError` true
(PK-MCP-058). The acceptance test requires exit code 0 for that
`describe`. The implementation attaches every finding that no item
carries to every result that has a snapshot (implementation log, WP4-11
reading 2; baseline N-13: "the diagnostic is attached to the result"),
so `describe Standard code-review` returns the complete, valid item and
exits 1. Observed reach of that choice: with one unresolved identity,
every read command of the repository exits 1 and every MCP tool result
has `isError` true (`get Role`, `get context`, `get_context`,
`explain` of unrelated items), with `data` otherwise complete.

Best-supported reading: `inheritance.winner-missing` is a finding about
one item identity. A single-item read (`get TYPE NAME`, `describe TYPE
NAME`, MCP `get` and `explain`) of a different item that resolves does
not carry it as an error; the command succeeds. Support:

- scope `item` in `errors.owned`, against scope `file`, `configuration`,
  and `upstream` for the repository-wide codes;
- the sibling item-scoped code `inheritance.conflict` is reported by
  read commands in the item status only (`reported_by: [validate, read
  commands (item status)]`), and the implementation serves other items
  with exit code 0 in that state;
- journey 11 step 3 states a failure only for `secure-coding`; the
  journeys name every expected failure, and none is named for the
  `describe` of `code-review`;
- PK-INH-045 shows the pattern for repository findings: `validate`
  fails, other commands serve;
- mcp-context-serving@v1 `health.checks`: an invalid item of the
  effective set degrades and does not block, which does not fit a state
  where every tool result is an error;
- PK-CLI-028 and PK-MCP-058 would otherwise mark a result as failed
  whose item is reported with `status.validation.outcome` `valid`.

The reading does not settle how list and context results, and a
single-item read of the unresolved identity itself, report the finding
("not served silently"); the acceptance tests leave these open today
and the implementation's behaviour there is not in dispute. The owner
should also record the decision as an `inheritance@v2` proposal
(`reported_by` for `inheritance.winner-missing`).

Side that changes under this reading: the implementation track. The
acceptance test stays as it is.

Contract-terms text for the implementation track:

Contract (interim reading of the integration owner, IL4-06): an
`inheritance.winner-missing` finding concerns the one item identity
named in its evidence. `processkit validate` reports it as an error
(PK-INH-014). A single-item read command (`get TYPE NAME`, `describe
TYPE NAME`, and the MCP tools `get` and `explain`) that addresses
another item, one that resolves, does not report it with severity
`error`; the exit code and `isError` follow PK-CLI-028 and PK-MCP-058
from the remaining diagnostics.

Inputs: the common fixture of the journeys (`company` tagged `v1.0.0`
with Standards `secure-coding` and `code-review`; `platform` declares
`company` at `v1.0.0`, locked and committed); a governing repository
`security` that declares `company`; `company` gets a tag `v1.1.0` in
which `code-review` has version `1.1.0`; `security` is moved to
`v1.1.0`, fetched, locked, and committed. A project declares `platform`
and `security`, is fetched and locked so that `platform/company` is at
the `v1.0.0` commit and `security/company` at the `v1.1.0` commit, and
declares `[[winner]] item = "Standard/code-review"`,
`upstream = "security"`. No winner is declared for
`Standard/secure-coding`.

Commands: `processkit validate -o json`, then
`processkit describe Standard code-review -o json`.

Expected: `validate` exits 1 with `inheritance.winner-missing` for
`Standard/secure-coding` and none for `Standard/code-review`.
`describe` exits 0 with outcome `succeeded`; the described item has
`status.provenance.origin` with `upstream` `security/company`, the
`company` source, the `v1.1.0` commit, and the item's path,
`status.validation.outcome` `valid`, and `spec.version` `1.1.0`; no
diagnostic with severity `error` is reported. The MCP tool `explain`
for the same item returns the same `data` and diagnostics with
`isError` false.

Observed: `validate` as expected. `describe` returns the item exactly
as expected in `data`, but reports `inheritance.winner-missing` for
`Standard/secure-coding` with severity `error`, exits 1, and has outcome
`failed`; `explain` returns `isError` true with the same diagnostic.
