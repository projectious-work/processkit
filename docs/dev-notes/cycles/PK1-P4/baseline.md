# PK1-P4 — baseline

Step 0 of the spec-driven development cycle
(`.standards/spec-driven-development-cycle.md`). Companion files:
[`traceability.md`](traceability.md) (requirement inventory) and
[`plan.md`](plan.md) (implementation plan). Status: draft for the plan
review of §4. Nothing here changes a specification.

The code of PK1-P1 to PK1-P3 is not in the repository yet. This baseline
plans against the architecture of
[`../PK1-P2/plan.md`](../PK1-P2/plan.md) and
[`../PK1-P3/plan.md`](../PK1-P3/plan.md), each as amended by its
`plan-amendments.md` ("P2 plan", "P3 plan" below). The assumptions to
re-check when that code lands are in `plan.md` section 3.

## 1. Frozen specification versions

Frozen in #212 (commit `ee2efce4`, `status = "frozen"`, `FREEZE.sha256`,
tag `spec/inheritance/v1`).

| Version | Role in this cycle |
|---|---|
| `inheritance@v1` | contract; `SPEC.toml` names roadmap item PK1-P4 |
| `security@v1` | contract for the upstream parts: untrusted upstream content, limits on cached files, network only in `fetch`, no credentials for Git sources |
| `cli@v1`, `repository-storage@v1`, `ontology@v1`, `content-kinds@v1`, `mcp-context-serving@v1` | consumed contracts and handed-over remainders (section 3) |

Freeze check, run before wave 0 and at every integration checkpoint:

```sh
for s in inheritance security cli repository-storage ontology \
    content-kinds mcp-context-serving access-control; do
  (cd spec/$s/v1 && sha256sum -c FREEZE.sha256 --quiet) || echo "DRIFT $s"
done
```

Result on 2026-11-11 at `ec7fb6eb`: no drift in any of the eight.

## 2. Scope

In scope:

- upstream declarations in `processkit.toml` (`[[upstream]]`,
  `[[winner]]`, `[downstream]`);
- `processkit fetch`: the only command that reaches a Git source; it
  writes only the local cache under `.processkit/`;
- `processkit lock [--update] [UPSTREAM...]`: resolves only from fetched
  data and writes `processkit.lock` through the write pipeline;
- the lock format, its validation, and its states (absent, valid,
  outdated, invalid);
- offline reads from committed files, the lock, and the local cache;
- resolution over several levels (company, team, project): effective
  item sets, overrides (`replace`, `amend`), final items and rules,
  conflicts, winners between upstreams, stale overrides, digest
  mismatch;
- provenance on every served item in CLI and MCP results, including the
  restricted mark;
- the health checks `lock` and `upstreams-fetched`, and the lock and the
  upstream copies as inputs of generations and of the result cache.

Out of scope, owned by later phases:

| Later phase | Owns | This cycle leaves |
|---|---|---|
| PK1-P5 `access-control@v1` | shared server, authenticators, Role and Binding evaluation, import of upstream access rules, filtering of restricted items | every item carries `provenance.restricted`, `restrictedBy`, and the lock entry name of the repository that declares it; the check of `inheritance.import-access-rules` names against the lock |
| PK1-P7 `v0-migration@v1` | `migrate` | unchanged stub |
| PK1-P8 | release evidence, performance on the reference host, platform matrix | corpus generator with two locked upstreams; Git as a recorded external prerequisite |

Requirement counts: 82 rows (48 of `inheritance@v1`, 34 handed over);
72 in scope, 7 in scope in part, 3 deferred (PK1-P5), none not
applicable. Rows: `traceability.md`.

### Deferral hand-off

`roadmap.yaml` lists only `inheritance@v1` for PK1-P4. Two groups of
rows therefore need the owner's explicit confirmation, as finding F-04
of the PK1-P2 plan review required for the same situation.

| Rows | Direction | Why confirmation is needed |
|---|---|---|
| PK-MODEL-022, -041, -057, -066, -074; PK-STORE-003, -041, -062; PK-CONT-003, -021, -023; PK-STD-006, -007; PK-CLI-004, -005, -042, -043, -044, -052; PK-SEC-001, -002, -003, -005, -015, -018, -021, -028; PK-PROD-006; PK-MCP-030, -032, -042, -089, -090, -092 | received by PK1-P4 | their specifications are not in the PK1-P4 `specs` list; the hand-off tables of `../PK1-P2/plan-amendments.md` and `../PK1-P3/baseline.md` name PK1-P4 |
| PK-INH-030, -031, -060 (whole); PK-INH-059, -061 (shared-server half) | handed to PK1-P5 | PK1-P5 lists `access-control@v1` and `security@v1`, not `inheritance@v1` |
| PK-SEC-001, -005, -015 (shared-server half) | handed to PK1-P5 | PK1-P5 lists `security@v1`; authority exists |
| PK-CLI-004, -052 (`migrate` half) | handed to PK1-P7 | carried from PK1-P2 |

## 3. Applicable files

`spec/inheritance/v1/`: `requirements.md` (normative), `interfaces.yaml`
(normative where a requirement cites it: `content_digest`, `errors`,
`prov_mapping`; otherwise the interface catalog), `journeys.md` (12
journeys and "Verified by component tests only"), `schemas/`
(`inheritance-config`, `lock`, `fetch-result`, `lock-result`,
`provenance`), `overview.md` (explanatory; reviewed for contradiction
only). There is no `examples/` directory.

`spec/security/v1/`: `requirements.md` (PK-SEC-001, -002, -003, -005,
-015, -018, -021, -028), `interfaces.yaml` (`content_handling`,
`input_limits`, `limits`, `network`, `credentials.upstream_git`,
`credentials.command_arguments`), `journeys.md`.

| Journey | Runs in this cycle |
|---|---|
| inh/J1 (release journey 4), J2, J3, J4, J5, J6, J7, J9, J10, J11, J12 | whole |
| inh/J8 | steps 5, 6, 7; steps 1 to 4 need the shared server (PK1-P5) |
| cli/J4 | whole |
| security/J2 | the upstream half |
| security/J5 | steps 4 and 6 |
| security/J8 | steps 6 and 7 |
| ontology/J4 step 12, J6 step 1, J8 steps 6 and 7 | the inherited steps |
| content-kinds/J11 | whole |
| repository-storage/J3 | whole |
| mcp/J2 step 2b, J9 lock and fetch steps, J10 variant b | the lock and upstream steps |

### Consumed contracts of other frozen versions

| Consumed | From | Needed for |
|---|---|---|
| result envelope, diagnostic shape, exit categories, plan, `--dry-run` modes, `--yes`, confirmation, `commands[lock]`, `commands[fetch]`, `writing_commands.order_of_steps`, `offline_reads`, `cli.upstream-not-fetched`, `cli.config-invalid-value`, `cli.config-forbidden-key`, `cli.unexpected-argument` | `cli@v1` | `lock`, `fetch`, read failures |
| PK-STORE-049 (serialization), PK-STORE-056 (committed target), PK-STORE-013 (containment), `.processkit/` rules, `revision` rules (`upstream_items: false`) | `repository-storage@v1` | lock file, cache, containment of upstream copies, `status.uncommitted` |
| `schemas/status.schema.json` (`provenance`, `references[].origin`), `references.resolution`, `containers`, `extensions` (`ontology.extension-namespace-taken`) | `ontology@v1` | provenance placement, inherited references, Containers, extensions |
| `standard.schema.json` (`spec.final`, `spec.rules[].final`, `spec.overrides`), `fields`, `content-kinds.override-unknown-rule`, `.override-duplicate-rule`, PK-CONT-021 | `content-kinds@v1` | override shapes and effects, known profiles |
| `generations`, `cache_key`, `health.checks`, `profiles.known`, `matching.bases.path`, `performance.method` | `mcp-context-serving@v1` | lock and cache as generation inputs, health, known profiles |
| `access_set.local_principal`, PK-ACC-001, PK-ACC-046 | `access-control@v1` | restricted items for the local principal |

## 4. Governing decisions and standards

- Product decisions `docs/v1/decisions.md`: C5 (deterministic,
  cacheable assembly; the lock is an input), C6 (locked upstream
  repositories, overrides, final items, provenance, explicit fetch), C7
  (upstream access rules grant nothing unless imported), C8 (serving
  never fetches and never updates the lock), C10 (one application core).
- ADR `docs/adr/0002-lock-resolves-from-fetched-data.md`: fetch, then
  lock; one command owns network access. ADR 0001 (CLI style B):
  `lock --update [UPSTREAM...]`, `describe`.
- Architecture `docs/v1/architecture.md`: PK-ARCH-010 (thin adapters),
  PK-ARCH-011 (filesystem, Git, network through ports; the component
  list names "upstream cache" as a port and "Git fetch" as a local
  adapter), PK-ARCH-012, PK-ARCH-013 (catalogs generated, drift check),
  PK-ARCH-014 (caches under `.processkit/` are disposable; no database),
  PK-ARCH-002 (nothing copied from v0).
- Verification `docs/v1/verification-and-release.md`: PK-TEST-003
  (resolution tests cover multi-level inheritance, overrides, final
  items, conflicting upstreams, stale overrides, digest mismatch),
  PK-TEST-004 (invalidation on every input change: now also the lock
  and the upstream copies), PK-TEST-005 (CLI and MCP equivalence, now
  with inherited items), PK-TEST-007 (traversal, symlink escape,
  oversized and malformed input, now inside upstream copies),
  PK-TEST-008 (synthetic data, temporary repositories, no ambient
  credentials). Release journey 4.
- Company standards v2.2.0, binding. Security and software supply
  chain: validate untrusted input where it enters and again before a
  filesystem or process use; external tools are invoked with preserved
  argument boundaries and no shell, with controlled working directory,
  forwarded environment, standard input, timeouts, cancellation, and
  captured output; supported versions of an external tool are tested;
  external runtime prerequisites are inventoried; redaction happens
  before logging; security fixes get permanent negative tests. Also:
  spec-driven development cycle; software architecture and code design
  (hexagonal boundary, pure core, defensive checks in adapters);
  application output, logging, and evidence; compatibility and machine
  interfaces (the lock is a versioned machine interface); software
  verification and release engineering; agent-native product
  interfaces (PW-AGENT-010, -033, -043); agent execution budget.
- Cycle rules carried from PK1-P2 and PK1-P3: the primary session is
  integration owner; the implementation track never reads, lists, or
  runs `tests/acceptance`; `testpaths` is `tests/unit`; at most three
  agents at once across both tracks.
- User-facing behavior: the commands, the result data, and the text
  lines of the change summary (`commands[lock --update].text_lines`)
  are fixed by the frozen versions. This cycle introduces no new mental
  model, so no alternatives are drawn. Other text output is a
  projection and not a contract (`cli@v1` PK-CLI-050).

## 5. Ambiguities and contradictions

Reading rule: schemas, then numbered requirements, then journeys and
interface prose. "Essential" means the two tracks cannot settle the
contract without a decision, because a test written from one text fails
an implementation written from the other. Every item states the interim
reading the plan uses. References without a version are to
`inheritance@v1`.

### Essential

**E-01 — Whether an added item that conflicts is also listed as
added.** PK-INH-057 and `interfaces.yaml`
`results.lock_change_summary.added`: an item is added "when only the
new lock provides it", decided over the inherited items "before local
items apply"; newly conflicting is a separate test. Journey 5 step 3
expects `data.added` to be exactly `["Standard/observability"]` and
`data.newlyConflicting` to be `["Standard/secrets"]`, although the new
lock also provides `Standard/secrets` and the current lock does not.
`schemas/lock-result.schema.json` does not make the four lists
disjoint. `commands[lock --update].text_lines` ("one line per item")
can be read either way.
Interim reading (numbered requirement first): `Standard/secrets` is in
`added` and in `newlyConflicting`; the lists are not disjoint; the text
form prints one line per list entry. Proposed change: `inheritance@v2`
corrects the expected value of journey 5 step 3, or states that the
lists are disjoint and which one wins. Reach: `data` of `lock`
(WP4-13) and the acceptance test of journey 5.

**E-02 — Journeys run `lock` on an existing, uncommitted lock.**
PK-INH-044 and `repository-storage@v1` PK-STORE-056 ("No option shall
bypass this check"): a `lock` run that changes an existing
`processkit.lock` is refused with `storage.target-not-committed` unless
the file is tracked and unchanged. Journey 9 step 5 tests exactly this
refusal. Against this stand: journey 3 preconditions (`payments-api`
"from journey 1 after step 6", where the lock is "an uncommitted file
change", then `lock --update` runs); journey 11 steps 1, 2, and 5
(`lock` creates the file, then `lock --update security` and
`lock --update platform` change it, and the expected validation results
need the changed lock); journey 4 step 5 (`lock --update team-a` after
"fetched and locked", commit not stated). Journey 5 states "with the
lock committed", so the omission elsewhere is not intended.
Interim reading: PK-STORE-056 holds without exception. The acceptance
fixtures commit `processkit.lock` before every later `lock` run that
changes it. Proposed change: `inheritance@v2` adds "commit the lock" to
those steps. Reach: acceptance tests of journeys 3, 4, and 11; no
implementation choice depends on it.

**E-03 — Identical candidates, and the origin of a merged item.**
PK-INH-047 merges two candidates with "the same `provenance.origin`,
and the same `provenance.overrides`". `schemas/provenance.schema.json`
`$defs/location` includes `upstream`, the lock entry name, which
differs for the two paths of a diamond (`platform/company`,
`security/company`). Read literally, no diamond ever merges, which
contradicts journey 11 step 1 ("both `company` entries at one commit;
validation succeeds: identical candidates are one item") and
`interfaces.yaml` `resolution.identical_candidates`. No text says which
entry name the merged item reports in `origin.upstream`, or which
upstream name an override of the merged item may give in
`spec.overrides.upstream` (PK-INH-050).
Interim reading: two locations are the same when `source`, `commit`,
and `path` are equal; two override lists are the same when they have
equal length and each pair has equal `declaredAt` (by that rule),
`upstream`, `name`, `version`, `reason`, `effect`, and `stale`. The
merged item reports the provenance of the candidate from the declared
upstream whose name is first in Unicode code point order. A `[[winner]]`
for a merged item selects the reported candidate and is not unused. An
override may name any declared upstream that provides the merged item.
Proposed change: `inheritance@v2` defines location equality and the
reported entry name. Reach: resolver (WP4-09), `describe` of a diamond
item.

### Not essential (default stated)

**N-01 — What a read command returns in each lock state.** PK-INH-045,
`cli@v1` PK-CLI-005, journeys 1 step 5, 9 steps 2 and 4, `cli@v1`
journey 4 step 1, and the P3 reading N-10 give codes and exit codes but
not `data`. Default:

| State | Diagnostic | Served |
|---|---|---|
| no upstream declared, no lock or a lock with no entry | none | local items |
| no upstream declared, lock with entries | `inheritance.lock-outdated` (warning; error in `validate`) | local and inherited items of the lock as it is |
| upstreams declared, lock absent | `inheritance.lock-outdated` (same severities) | local items |
| lock does not match the declarations | `inheritance.lock-outdated` (same severities) | local and inherited items of the lock as it is |
| lock fails the schema or has another `apiVersion` | `inheritance.lock-invalid` (error, validation) | local items only; override and conflict rules are not evaluated |
| a lock entry's commit is not in the cache, or its recorded digest differs from the entry's digest | one `cli.upstream-not-fetched` (error, environment) per entry | nothing: `data` is null, as for every blocked state of the P3 plan |

Every operation that loads the item set, also `apply` and `format`
through their validation, gets the same diagnostics.

**N-02 — Health with an outdated lock.** `mcp-context-serving@v1`
`health.checks` (`lock` passes when the lock "is valid and not
outdated", effect `blocked`, cited by PK-MCP-089) against PK-INH-045
(other commands report `inheritance.lock-outdated` as a warning and
serve). Default: the check `lock` fails with code
`inheritance.lock-outdated` and the state is `blocked`, while tool calls
keep serving with the warning. `blocked` is a reported state; only the
last row of N-01 stops serving.

**N-03 — Which user information is a credential.** PK-INH-033 ("a
password or token in its user information") against `security@v1`
PK-SEC-028 and `credentials.upstream_git.source_with_userinfo` ("an
`http` or `https` URL with user information"; SCP-like SSH sources are
allowed). Default: an `https://` source with any user information, and
an `ssh://` source whose user information contains `:`, fail with
`cli.config-forbidden-key`; `ssh://user@host/...` and `user@host:path`
are accepted. The value is replaced by `[REDACTED]` in every output.

**N-04 — Sources and refs that Git would read as an option.**
`schemas/inheritance-config.schema.json` accepts
`user@-host:path`, `ssh://-oProxyCommand=x/`, and a `ref` such as
`--upload-pack=x`. The security standard requires validation before a
process use. Default: a source whose user, host, or SCP-like path
starts with `-`, or that contains a control character, a space at
either end, or a NUL, fails with `cli.config-invalid-value`. A `ref`
that is not a commit ID and is not a valid Git reference name
(`git check-ref-format` rules, checked in the core) is treated as
missing (`inheritance.upstream-missing`) without starting a process.
Every Git command also places `--` or `--end-of-options` before these
values.

**N-05 — `fetch --dry-run`.** `cli@v1` PK-CLI-052 (only `server` adds
"the resolution of refs over the network") and journey 4 step 3;
`schemas/fetch-result.schema.json` has no value for "would fetch".
Default: `client` makes no connection; `refs[].commit` is null for
every declared upstream; `commits` lists the needed commits that are
already in the cache, with `result` `present`. `server` resolves refs
at the sources (and fails as a real run when one cannot be reached),
fills `refs[].commit`, lists only `present` commits, and writes
nothing. `plan.changes` is always empty; `fetch` never asks for
confirmation.

**N-06 — "The latest `processkit fetch` stored for that `source` and
`ref`"** (PK-INH-042) when a later fetch fails for that ref. Default:
the cache keeps one resolution per `source` and `ref`; a failed
resolution does not erase it; a resolution is stored only after its
commit is stored and verified.

**N-07 — When a cached commit is verified.** PK-INH-037 ("the digest
computed when the commit was stored"). Default: reads and `lock`
compare the recorded digest with the lock entry and recompute the
digest from the stored manifest, which is cheap; they do not hash the
blobs again. `fetch` hashes every blob of a commit it reports as
`present`; a commit that fails is removed and fetched again.

**N-08 — One commit named with two digests.** PK-INH-037 ("shall not
keep that commit") when the current lock and an upstream's own lock
name different digests for one `source` and `commit`. Default: the
commit is kept when the computed digest equals at least one named
digest; each entry that names another digest gets
`inheritance.digest-mismatch`, and reads treat that entry as not
fetched.

**N-09 — `lock` with nothing to resolve.** PK-INH-004 ("data that
`processkit lock` needs"). Default: when every declaration keeps its
entry and no entry is removed, the run needs no cached data, reports an
empty summary, and exits 0 even without a cache; its plan is empty when
the file already has the canonical bytes. With
no declaration and no lock file, `lock` creates no file; with no
declaration and a lock that has entries, it plans a lock with
`"upstreams": []`.

**N-10 — `lock` when the current lock is invalid.** PK-INH-045 gives the
code, not the behavior of `lock`. Default: `lock` fails with
`inheritance.lock-invalid` and writes nothing; the author repairs or
removes the file.

**N-11 — Reach of `inheritance.upstream-lock-invalid`.** PK-INH-041
applies "if an upstream declares upstreams". Default: the matching rule
of PK-INH-045 is applied to every upstream, so an upstream without
declarations whose lock has entries is `outdated`; an absent lock of an
upstream without declarations is fine. The code stops `lock` from
writing. On reads the upstream's own items are served and its inherited
items are not. A serving lock whose entries below a name differ from
that upstream's own lock is `inheritance.lock-outdated`.

**N-12 — Diagnostics of a `lock` run.** PK-INH-057 puts conflicts into
the summary. Default: `lock` reports only its own conditions
(`cli.upstream-not-fetched`, `inheritance.digest-mismatch`,
`.upstream-lock-invalid`, `.unknown-upstream`, `.lock-invalid`,
`.previous-lock-unavailable`, and the pipeline codes). Item-level
findings of the new resolution appear only in `newlyConflicting`, so a
lock that introduces a conflict is written with exit code 0 (journey 5
steps 4 and 5).

**N-13 — What is served for a conflict or a rejected override.**
PK-INH-011, -050, -052 say validation fails; only PK-INH-053 says the
override "shall still apply". Default: the identity is served as the
local item with `status.validation.outcome` `invalid` (kind, metadata,
status only, `content-kinds@v1` PK-CONT-018); the inherited item of
that identity is not served. A stale override is applied: the item is
served with its full content and `provenance.overrides[].stale` true;
the finding is an error of `validate` and is listed in
`status.validation.diagnostics`, but `validation.outcome` stays
`valid`, because an invalid item is served without content, which
would undo "shall still apply". For `inheritance.winner-missing` no
candidate is served and the diagnostic is attached to the result,
since no item carries it.

**N-14 — Inherited items that are invalid, and what `validate`
covers.** No text says whether `processkit validate` reports findings
inside upstream copies. `health.checks` `content` speaks of "every item
of the effective item set". Default: `validate` without TYPE covers the
effective item set; a finding in an upstream file has `file` relative
to that upstream's root and `evidence.upstream` with the lock entry
name; `data.items` (P2 reading E-02) lists the effective item set.

**N-15 — Which item set resolves a reference of an inherited item.**
`ontology@v1` `references.resolution` ("through the effective item
set") and PK-MODEL-022. Default: `status.references` of every served
item is resolved against the effective item set of the serving
repository; `origin` is present when the target's
`provenance.origin.upstream` is not null. Structural findings of an
inherited item come from validation in its own repository.

**N-16 — `status.source`, `status.digest`, `status.uncommitted` of an
inherited or overridden item.** `ontology@v1` `status.schema.json`
("the source file that holds the item's envelope") and
`repository-storage@v1` `revision.per_item.upstream_items`. Default:
for an inherited item, the path and digest of its file in the upstream
copy and `uncommitted` false. For a `replace` override, the local file
and its Git state. For an `amend` override, the upstream file and
digest, with `uncommitted` true when the local overriding file is
uncommitted. In the generation identifier
(`mcp-context-serving@v1` `generations.identifier`) "every file of the
item" is the upstream files followed by the files of every applied
override.

**N-17 — Reach of `inheritance.upstream-invalid`.** PK-INH-048 names
only `inheritance.` errors. Default: one diagnostic per upstream, code,
and item; `evidence` has `upstream`, `code`, and `item`. A nested
`inheritance.upstream-invalid` propagates as such. An upstream whose
`processkit.toml` cannot be used (missing, malformed, unsupported
`schema-version`) also gives `inheritance.upstream-invalid` with the
configuration code in `evidence.code`, and none of its items is served.

**N-18 — Restricted marks in special cases.**
`schemas/provenance.schema.json` requires `restrictedBy` to be a lock
entry name, and the serving repository has none. Default: an item is
`restricted` false in the repository that marks it; downstream it is
true with `restrictedBy` the entry name of the marking repository. A
`replace` or `amend` override keeps the mark of the overridden item.
When two levels mark one identity, the level nearest to the origin is
reported.

**N-19 — Category, next action, and evidence of the codes.**
`cli@v1` `diagnostic.schema.json` requires `category`; `errors.owned`
gives none for the four warning-only codes, a `next_action` for two
codes only, and PK-MCP-048 with P3 amendment F-04 needs both for every
code. Default: warnings get category `validation`. Next actions:
`run-fetch` for `inheritance.lock-outdated`,
`.previous-lock-unavailable`, and `inheritance.digest-mismatch` in
`lock`; `rerun` for `.upstream-unreachable`; `fix-configuration` for
`.upstream-missing`, `.winner-invalid`, `.winner-unused`,
`.winner-missing`, `.import-unknown-upstream`,
`.restricted-unknown-item`; `fix-invocation` for `.unknown-upstream`;
`fix-content` for every other code. Every diagnostic with scope
`upstream` carries `evidence.upstream` and, where a list of reasons
exists, `evidence.reason`.

**N-20 — `inheritance.lock-outdated` in the forms of `validate`.**
PK-INH-045 says "`processkit validate`". Default: error in every form
of `validate` (repository, TYPE, NAME, `-f`), and in the MCP `validate`
tool a warning, because the tool is a read command of a server.

**N-21 — A draft against inherited items.** `cli@v1` PK-CLI-042 (P4
remainder). Default: a draft takes the place of the local item with its
identity, if any, and the conflict and override rules run against the
inherited items; nothing is written.

**N-22 — Bounds without a configuration key.** The operator key set is
closed and has no key for `fetch`. Default, as release constants listed
in `docs/reference/inheritance.md`: 120 seconds for a reference
listing, 600 seconds for a fetch, Git's low-speed abort at 1000 bytes
per second for 60 seconds, 1 MiB of reference listing, 200 000 tree
entries and 2 GiB per commit, 16 levels of transitive entries, 1024
lock entries. A time-out is `inheritance.upstream-unreachable` with
`evidence.reason` `timeout`; a size bound is `security.limit-exceeded`
with the constant's name in `evidence.limit`. Git older than 2.30 is
`inheritance.upstream-unreachable` with `evidence.reason`
`git-version` for every upstream.

**N-23 — Environment of the Git child processes.** PK-INH-034 and
PK-SEC-028 require the user's own Git credential mechanisms to work;
the security standard requires control of forwarded variables. Helpers
read variables that cannot be listed in advance. Default: the user's
environment is forwarded except a fixed deny list (variables that
redirect Git to another repository or object store, tracing variables,
editor and pager variables, and every `PROCESSKIT_` variable);
processkit sets only the fixed non-credential variables of `plan.md`
section 4.4. The list is reviewed in the conformance review.

**N-24 — Redirects.** `security@v1` journey 8 step 7 ("`fetch`
connects only to the declared upstream's source"). Default: Git runs
with `http.followRedirects=false` and with only the transports `file`,
`https`, and `ssh` allowed. A URL rewrite in the user's own Git
configuration (`url.*.insteadOf`) is the user's choice and stays in
force.

**N-25 — Inputs of the `lock` plan.** `cli@v1` PK-CLI-012 ("the digest
of every input the plan was computed from"). Default: `plan.inputs`
lists `processkit.toml`, `processkit.lock`, and the cache files the new
lock was computed from (commit manifests and the resolution file),
with repository-relative paths under `.processkit/`; the staleness
check covers them.

**N-26 — Known profiles when an upstream is not fetched.**
`mcp-context-serving@v1` PK-MCP-075 and PK-MCP-090. Default: in a
blocked state the known profiles are those of the serving repository;
a pin that names a profile of an unfetched upstream is refused with
`mcp-context-serving.unknown-profile`.

**N-27 — Where `inheritance.import-unknown-upstream` appears before
PK1-P5.** PK-INH-059; journey 8 step 4 covers the shared server.
Default: when operator configuration is loaded, `validate` and the
start of `mcp serve --stdio` report it (diagnostic and log record at
level `warning`); nothing is imported in this cycle.

**N-28 — Tree entries processkit cannot read.** `content_digest` covers
every entry; `security@v1` `limits.file-bytes` has the ceiling
16 777 216. Default: a blob above the ceiling and an entry whose path
is not valid UTF-8 enter the digest but are not stored; reading them
gives `security.limit-exceeded` or a missing file. Submodule entries
are neither hashed nor stored.

**N-29 — Path basis of an overridden item.**
`mcp-context-serving@v1` `matching.bases.path` requires
`status.provenance.origin.upstream` null. Default: as written; an
overridden inherited item never matches by path, although a local file
exists.

**N-30 — Duplicate upstream names.** PK-INH-032 requires
`cli.config-invalid-value`; the JSON schema cannot express uniqueness
by `name`. Default: the check is code in the configuration loader,
with `pointer` at the second table; duplicate `[[winner]]` items are
`inheritance.winner-invalid` (PK-INH-049), not a configuration error.

**N-31 — "Its `provenance.overrides` differ" in the change summary.**
PK-INH-057 compares `provenance.origin` by `source` and `path` only,
but `provenance.overrides` whole, which includes `declaredAt.commit`.
Read literally, every item that an upstream overrides is "changed"
whenever that upstream moves to another commit. Default: overrides are
compared without `declaredAt.commit` and `declaredAt.upstream`, as the
origin is.

**N-32 — A lock that cannot be parsed.** PK-INH-045 (schema failure is
`inheritance.lock-invalid`) and `security@v1` PK-SEC-021 (malformed
JSON is `security.malformed-input`, an oversized file
`security.limit-exceeded`). Default: both are reported, the parser
finding first; the lock state is invalid.

## 6. Blockers

E-01 to E-03 are essential; under the cycle standard they stop plan
approval (§5) until the owner decides or accepts the interim reading as
the contract. Their reach is narrow: E-01 one list of `lock` data, E-02
acceptance fixtures only, E-03 one comparison rule of the resolver.
Waves 0 to 2 do not depend on any of them.

Dependency blockers: the PK1-P2 and PK1-P3 code must be on the phase
branch before wave 0 ends; WP4-01 starts with the landing check of
`plan.md` section 3. The owner must confirm the hand-off table of
section 2.

## 7. Evidence required for completion

1. `traceability.md` complete: every in-scope row has a passing test or
   a recorded inspection; every deferred row and remainder is accepted
   by the owner (section 2).
2. `uv run pytest tests/unit tests/component tests/conformance` green,
   `ruff` clean, `uv run python tools/generate.py --check` green,
   freeze check green, `uv lock --check` green.
3. Acceptance suite, run by the integration owner only, green for the
   journeys of section 3, with every skip naming PK1-P5 or an open
   ambiguity.
4. PK-TEST-003: the resolution matrix of `plan.md` WP4-15 (levels,
   overrides, final items and rules, conflicting upstreams, stale
   overrides, digest mismatch), with a property test over shuffled
   declaration and lock entry order.
5. PK-TEST-004 and -005 extended: a lock change and a rebuilt cache
   each give a new or an equal generation as specified; CLI and MCP
   results with inherited items are equal.
6. Runtime proof of the network boundary: every command except `fetch`
   runs with sockets blocked and with a `git` stand-in that fails on
   any network subcommand; `fetch` starts only the recorded Git
   commands and names only declared and locked sources.
7. Security negatives (PK-TEST-007) inside upstream copies: traversal
   path, symbolic link out of the copy, oversized and malformed file,
   hook and filter configuration in an upstream, submodule entry,
   option-like source and ref, credential in a source; no credential
   in any argument vector, environment addition, diagnostic, or log
   line.
8. Git boundary proof: refs, `HEAD`, index, configuration, and remotes
   of the serving repository are byte-identical after `fetch`, `lock`,
   and every read command.
9. The digest of a locked commit equals an independent computation
   from `git ls-tree -r` and the blob bytes, for a SHA-1 and a SHA-256
   repository.
10. Decisions on E-01 to E-03; defaults applied for N-01 to N-32 and
    the results of the landing check listed in the development note.
11. Independent conformance review (§8), two rounds at most.
12. Development note `dev-notes/PK1-P4-inheritance.md`, `README.md`,
    `docs/reference/inheritance.md` (lock format, cache, bounds, PROV
    mapping of PK-INH-056), `docs/dependencies.md` (Git as external
    prerequisite), `CHANGELOG.md`; `roadmap.yaml` changes only with
    owner approval.
