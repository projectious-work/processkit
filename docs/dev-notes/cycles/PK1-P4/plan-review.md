# PK1-P4 — plan review

Gate §4 of the spec-driven development cycle
(`.standards/spec-driven-development-cycle.md`). Reviewer: Claude Opus 5.5
(`claude-opus-5-5`, Anthropic), an independent agent that did not write
the plan and did not receive the author's reasoning. Round 1 of at most 2.

Reviewed drafts: `baseline.md`, `traceability.md`, `plan.md` in this
directory (untracked, on top of `ec7fb6eb`). Baseline read:
`spec/inheritance/v1` (requirements, interfaces, journeys, all five
schemas, `SPEC.toml`), the upstream-related parts of `spec/security/v1`
(requirements, `content_handling`, `input_limits`, `network`,
`credentials`, journeys 2, 5, 8), the consumed parts of `cli@v1`
(PK-CLI-004, -005, -012 to -014, -042 to -044, -052, journeys 1, 4),
`repository-storage@v1` (PK-STORE-041, -056, -062, `revision`, journeys
3, 9, 12), `mcp-context-serving@v1` (`health`, `generations`,
`cache_key`, `tool_results`, journeys 2, 8, 9, 10), `ontology@v1`
`status.schema.json`, `content-kinds@v1` PK-CONT-018 and journey list,
`../PK1-P2/` and `../PK1-P3/` `traceability.md`, `plan-amendments.md`,
`baseline.md` (hand-off and N-10), `docs/v1/architecture.md`,
`docs/v1/verification-and-release.md`,
`docs/adr/0002-lock-resolves-from-fetched-data.md`,
`.standards/security-and-software-supply-chain.md`. Of
`tests/acceptance/` only `conftest.py` was read.

Freeze check re-run on 2026-11-11: no drift for the eight frozen
versions.

## Verdict

**Approve with amendments.**

The plan is strong: the exported-tree cache (section 2.1) is the right
call for containment and offline reads, the network boundary is held by
construction (only `operations/fetch.py` receives an `UpstreamFetcher`),
the resolver and override engine are pure and testable, and every
in-scope row has exactly one owner. The baseline's ambiguity list is
unusually thorough.

One blocking finding must be amended before §5: sources read from lock
files (the serving lock and every upstream lock) are untrusted input that
reaches Git argument vectors, `fetch` data, and the written lock without
the source checks that apply to declarations (F-01). Nine major findings
need amendments: Git discovery from a working directory inside the
serving repository (F-02), the Git version floor (F-03), cache metadata
against the parser limits (F-04), the outdated-lock resolution set
(F-05), health `blocked` versus serving (F-06), CLI/MCP equivalence of
`validate` (F-07), one diagnostic per failing input (F-08), the interim
reading of E-03 (F-09), and frozen-interface sequencing and file
ownership (F-10). Approval under §5 also needs the owner's decisions on
E-01 to E-03 (or acceptance of the interim readings as the contract) and
on the hand-off table of `baseline.md` section 2.

## 1. Requirement inventory check (by script)

Extraction: list items `- **PK-<AREA>-<NNN>:**` of
`spec/inheritance/v1/requirements.md` after removing HTML comments.
Handed-over set: every row of `../PK1-P2/traceability.md` and
`../PK1-P3/traceability.md` whose classification column names P4 or
PK1-P4, plus amendments.

| Check | Result |
|---|---|
| `inheritance@v1` IDs | 48 (2 PK-PROD, 46 PK-INH), unique, each exactly once in `traceability.md` |
| rows in `traceability.md` | 82; no ID twice; no unknown ID; every handed-over ID exists in its owning `requirements.md` |
| handed over, selected from P2/P3 classifications | 29; all 29 present |
| handed over, other sources | 5: PK-MCP-092 (P3 amendment F-02, confirmed), PK-SEC-001, -002, -003, -021 (added by this baseline; justified) |
| classification counts | 72 in scope, 7 in scope (part), 3 deferred (P5), 0 not applicable; equal to the drafts |
| plan ↔ matrix ownership | the requirement lists of WP4-01 to WP4-15 name exactly the 79 in-scope rows, each with the owner the matrix gives; WP4-14 owns none (contributes only) |
| P2 F-04 hand-off table | PK-MODEL-022, -074, PK-STD-007, PK-CLI-044, PK-SEC-018: all present |
| P3 hand-off table (P4 rows) | PK-MCP-030, -032, -042, -089, -090, PK-PROD-006, PK-STORE-003, PK-MODEL-057: all present |

The matrix is complete for the IDs it chose. Gaps in the chosen set and
in journey coverage are in sections 2 and 3.

## 2. Classification

I agree with the drafts' classification of every row except the points
below.

| Row | Drafts | Reviewer | Reason |
|---|---|---|---|
| PK-INH-020, PK-INH-057 | in scope | blocked by an unresolved decision (E-01) until C0 | the value of `data.added` in journey 5 step 3 depends on the decision |
| PK-INH-047 | in scope | blocked by an unresolved decision (E-03) until C0 | candidate equality and the reported entry name are not settled |
| PK-INH-030, -031, -060; P5 halves of PK-INH-059, -061, PK-SEC-001, -005, -015 | deferred to PK1-P5 / in scope (part) | blocked by an unresolved decision (owner hand-off) until confirmed; then deferred with explicit authority | the drafts say so in prose; the classification column should say it, as P2 F-04 required |
| PK-SEC-021 | in scope | covered only after F-04 | the cache's own metadata files are "files of the local cache" |
| PK-INH-033, -034, PK-SEC-015, -028 | in scope | covered only after F-01 | sources from locks bypass the checks |
| PK-INH-045, PK-CLI-005 | in scope | covered only after F-05 | N-01 and the resolver disagree on the outdated state |

Rows the matrix should add (finding F-15): PK-SEC-022 (one diagnostic per
failing input; P4 half: the lock, upstream files, cache files) and
PK-SEC-017/-019 (P4 half: an upstream's `processkit.toml` cannot raise or
set a limit). PK-SEC-021 was added for the same reason, so consistency
requires them. No row is "requires a specification change" for this
cycle; the spec defects found are recorded as interim readings with
`inheritance@v2` proposals.

## 3. Journey and schema coverage

Schemas: `inheritance-config` (WP4-02), `lock` (WP4-03), `fetch-result`
(WP4-10), `lock-result` (WP4-13), `provenance` (WP4-08): each has an
owner and a validating test.

Journeys: every step of inh/J1 to J7, J9 to J12 and the stated steps of
J8 have a work package; cli/J4, security/J2 (upstream half), J5 steps 4
and 6, J8 steps 6 and 7, mcp/J2 step 2b, J9, J10 variant b, ontology
J4 step 12, J6 step 1, J8 steps 6 and 7, content-kinds/J11 and
repository-storage/J3 are covered. Missing from the journey table (all
need `lock` to exist, and `lock` was a stub in P2):

- repository-storage/J12 step 5 (`lock --yes` over an uncommitted lock,
  `storage.target-not-committed`);
- repository-storage/J9 step 1 and content-kinds/J5 step 6 (`lock` among
  "every writing command", no upstream declared; outcome depends on
  F-12).

## 4. Findings

### F-01 (blocking) — Sources read from lock files are not validated

Spec: PK-INH-034, PK-INH-036, PK-INH-041, `security@v1` PK-SEC-001,
-015, -028; `schemas/lock.schema.json` `entry.source` (only
`minLength: 1`); security standard, "validate untrusted input where it
enters and again before use in a process operation".

Every transitive entry's `source` comes from an upstream's
`processkit.lock`, which is upstream content. `fetch` passes it to `git
ls-remote`/`git fetch` (PK-INH-036), `lock` copies it verbatim into the
serving repository's lock (PK-INH-041), and `fetch` echoes it in
`data.commits[].source`. The plan checks source forms, option safety, and
credentials only in the configuration loader (N-03, N-04, section 4.4
"rejected in configuration"). An upstream lock with
`https://user:token@host/x.git` would make processkit pass a credential
to Git and print and commit it (violates PK-INH-034, PK-SEC-028); a
source `ssh://-oProxyCommand=…`, `ext::…`, `http://…`, a relative path,
or one with a newline is stopped only by Git's own defenses. The same
holds for a hand-edited serving lock. No test in WP4-06, -10, -13, -15
covers a malicious upstream lock.

Amendment:

1. One source classifier in `declarations.py` (accepted forms of
   PK-INH-033, option safety of N-04, the credential rule of N-03,
   control characters) is applied to every source from any lock before
   it is stored, copied, printed, or put into an argument vector.
   `adapters/git_fetch.py` re-checks it (defense in depth) and refuses
   anything that is not of that type.
2. Record a new ambiguity N-33 (spec gap: the lock schema does not
   constrain `source`). Interim reading: a source that the declaration
   rules reject makes the serving lock `inheritance.lock-invalid`
   (`evidence.reason` `schema`: "the source exactly as declared" cannot
   be a value a declaration may not hold) and an upstream's lock
   `inheritance.upstream-lock-invalid` (`reason` `schema`) for that
   upstream; no process is started for it and `lock` copies none of its
   entries. The value is never echoed; where a credential pattern
   matches it is shown as `[REDACTED]`.
3. Bound the entries taken from an upstream lock (the 1024-entry and
   16-segment constants of N-22) before any use.
4. Tests first: WP4-10 and WP4-13 with upstream locks naming each bad
   source; WP4-06 asserts the adapter refuses them; WP4-15 adds them to
   the security negatives and proves no argument vector, environment,
   result, lock file, or log line contains the token.

### F-02 (major) — Git discovers the serving repository

Spec: plan I-31 ("No Git process for upstream content has the serving
repository as working directory or repository"); security standard
("control working directories"); PK-INH-021, PK-PROD-026.

Section 4.4 runs every Git child in `.processkit/upstreams/v1/tmp/<r>/`,
which lies inside the serving working copy. `git version` and `git
ls-remote` run without `--git-dir`, so Git's repository discovery walks
up and finds the serving repository's `.git`: `ls-remote` then reads its
`.git/config` (`remote.<name>`, `url.*.insteadOf`, `core.sshCommand`,
`includeIf`). This contradicts I-31 and makes results depend on local
repository configuration.

Amendment: create the private bare repository first and run every
command, including `ls-remote`, with `--git-dir=<tmp>/repo.git`; also
set `GIT_CEILING_DIRECTORIES` to the parent of the temporary directory
and `GIT_DISCOVERY_ACROSS_FILESYSTEM=0`. Add to the command table. Test
in WP4-06: the serving repository's `.git/config` sets `core.sshCommand`
and `url.<x>.insteadOf` to marker values; `fetch` neither runs the
marker nor connects elsewhere.

### F-03 (major) — Git 2.30 floor and untested versions

Spec: security standard ("Supported dependency versions are tested";
"external runtime prerequisites are inventoried"); PK-SEC-003; plan
section 2.2, N-22, section 9 (supported versions tested in P8).

Local path and `file://` sources run `git upload-pack` inside the
upstream directory, which may be an untrusted, unpacked repository. Git
2.30 is long out of maintenance and predates the fixes for untrusted
local repositories released in 2.45.1 (among them lazy fetching from
`upload-pack`, CVE-2024-32004). A floor that is neither maintained nor
tested is not a supported version.

Amendment: set the floor to a Git release that still receives security
fixes at implementation time and contains the 2.45.1 fixes (record the
choice and its reason in `docs/dependencies.md`); set
`GIT_NO_LAZY_FETCH=1` in the fixed environment; WP4-06 runs its
component tests against the floor version and the container's version
(2.47.3 today) where both are available, and the version probe test uses
a stand-in below the floor. The platform matrix stays with P8.

### F-04 (major) — Cache metadata and the parser limits (missed ambiguity)

Spec: `security@v1` PK-SEC-021 ("a file of the local cache … check the
size limit before it parses"), PK-SEC-022, `input_limits.parser`
(`limits.file-bytes` default 1 048 576, ceiling 16 777 216,
`limits.collection-items` default 10 000); plan sections 4.5, I-28, N-22
(200 000 tree entries per commit).

A commit manifest is a JSON file of the local cache with up to 200 000
entries (tens of MiB), above both the default limit and the ceiling of
`limits.file-bytes` and above `limits.collection-items`. Read literally,
PK-SEC-021 makes such a manifest unreadable at default limits, while the
plan reads it with no stated bound. The baseline does not list this.

Amendment: add ambiguity N-34. Interim reading: PK-SEC-021/-022 apply to
every cache file processkit parses. Store manifests so that every parsed
unit stays inside the operator limits (for example JSON Lines, one entry
per line, each line bounded by `limits.string-bytes` and read with a
size check, and an entry count bound before reading), or state that the
manifest is read by a non-JSON bounded reader with release constants of
N-22. Either way, a damaged or oversized manifest makes the commit
"absent" (`cli.upstream-not-fetched`) with one diagnostic, and WP4-05
tests a manifest at and above each bound. Apply the same to `refs.json`
and `source.json`.

### F-05 (major) — Upstreams resolved under an outdated lock (missed)

Spec: PK-INH-045 ("serve inherited items from the lock as it is")
against PK-INH-046 ("for every declared upstream"); baseline N-01 rows 2
and 4; plan section 4.8 step 1.

N-01 serves "inherited items of the lock as it is", also when no upstream
is declared and the lock has entries. The resolver of section 4.8
iterates declared upstreams with their lock entries, so in that state it
serves nothing, and for a declaration whose entry has another `source`
or `ref` it is unclear which is used. Tests written from N-01 fail the
resolver as specified.

Amendment: record the ambiguity (N-35). Best-supported interim reading:
PK-INH-045 is the specific rule for the outdated state, so the resolver
iterates the direct entries of the lock in use (each with its own
`source`, `commit`, `digest`); entry names stand in for upstream names in
winners and in `spec.overrides.upstream`; a declaration without an entry
contributes nothing. With a matching lock this equals PK-INH-046. Change
section 4.8 step 1 and test it in WP4-09 and WP4-11 (journey 9 step 2,
a removed declaration, a re-sourced declaration).

### F-06 (major) — Health `blocked` versus serving after an outdated lock

Spec: `mcp-context-serving@v1` `health.checks` (`lock` passes when "valid
and not outdated", effect `blocked`), PK-MCP-089; PK-INH-045; P3 baseline
N-10 ("a blocked generation gives … tool calls return `data` null");
plan A4-10, N-02, section 4.14.

N-02 is the right reading, but the P3 code it builds on couples the
health state to serving: a blocked generation returns `data` null. With
N-02 an outdated or invalid lock makes health `blocked`, so the P3 rule
would stop serving, contradicting PK-INH-045 and N-01. The plan does not
change that rule and has no test for it.

Amendment: in WP4-12, make "serve or not" a function of the N-01 row
(only `cli.upstream-not-fetched` and the P3 working-copy and
configuration states give `data` null), not of the health state; record
it as a change to P3 N-10 in the development note; add tests: lock
outdated gives health `blocked` with `lock` `failed` and a `get_context`
result with data and the warning; lock invalid gives `blocked` and local
items with `inheritance.lock-invalid`.

### F-07 (major) — N-20 breaks CLI/MCP equivalence of `validate`

Spec: PK-INH-045; `mcp-context-serving@v1` `tool_results.cli_equivalence`
("CLI diagnostics = tool diagnostics") and `is_error`; PK-TEST-005;
baseline N-20.

N-20 makes `inheritance.lock-outdated` an error in `processkit validate
-f -` but a warning in the MCP `validate` tool, whose CLI equivalent is
that form. The equivalence suite would fail, and `isError` would differ.

Amendment: one severity for both. Best-supported reading: error in every
form of `processkit validate` and in the MCP `validate` tool (PK-INH-045
names `validate`; equivalence binds the tool to it). If the owner prefers
a warning for drafts, it must then be a warning in `validate -f` too.
Add the pair to the WP4-15 equivalence suite.

### F-08 (major) — N-32 reports two diagnostics for one unparsable lock

Spec: `security@v1` PK-SEC-022 ("exactly one diagnostic" per input that
fails a limit or a syntax check), PK-SEC-021; PK-INH-045; baseline N-32;
plan section 4.6.

Amendment: a lock (serving or upstream) that is oversized or not valid
JSON gives exactly one diagnostic, `security.limit-exceeded` or
`security.malformed-input`, and the lock state is invalid with the
effects of PK-INH-045 (no inherited item served, `lock` refuses). Only a
parsed lock that fails the schema or `apiVersion` gives
`inheritance.lock-invalid`. Upstream locks: the security code is carried
as `evidence.code` of `inheritance.upstream-lock-invalid`, still one
diagnostic. Change WP4-03 tests accordingly.

### F-09 (major) — E-03: a better-supported interim reading exists

Spec: PK-INH-046 ("an upstream 'provides' every item of its effective
item set", resolved "by the same rules"), PK-INH-047, PK-INH-055,
`interfaces.yaml` `resolution.identical_candidates`, journey 11 steps 1
to 3.

The interim reading invents a location equality that ignores
`upstream`. A reading that needs no invented rule: a candidate is the
item as its declared upstream provides it, that is, with the provenance
of that upstream's own resolution, before re-framing into the serving
repository. There `origin.upstream` is the entry name in the providing
upstream's own lock (`company` for both `platform` and `security` in
journey 11), so `provenance.origin` and `provenance.overrides` compare
whole, exactly as PK-INH-047 says, and the journey and the interfaces
example hold. The two readings differ only when two upstreams give the
same repository different entry names (the plan merges, the text does
not).

Amendment: compare candidates in the providing upstream's frame
(`provenance.same` before `reframe`); keep the rest of the interim
reading (reported candidate: the declared upstream first in code point
order, or the `[[winner]]`; a winner for a merged item is not unused;
an override may name any declared upstream that provides it). The
reported entry name stays unspecified by the text, so E-03 remains
essential. WP4-08 and WP4-09 test the differing-names case.

### F-10 (major) — Frozen interfaces before they exist; two owners of one file

Spec: cycle standard §4 (sequencing, overlapping ownership); plan
sections 4.1, 6, 7, 8; PK-ARCH-013.

- Section 8 freezes "the value types of `provenance.py` and
  `lockfile.py`" after C0, but those files are created in WP4-08
  (wave 2) and WP4-03 (wave 1). WP4-07 (wave 2, "needs 01") returns
  `OverrideRecord`, which WP4-08 defines in parallel.
- `cli/main.py` is a file of WP4-11 (read-only cache wiring) and of
  WP4-14 (`GitFetcher` wiring). `mcp/serve.py` (WP4-11) is missing from
  the file list of section 4.1.
- `docs/reference/inheritance.md` is "generated", but no work package
  owns the generator or its drift check (PK-ARCH-013).

Amendment: move `Location`, `OverrideRecord`, `Provenance`, `LockEntry`,
`Lock`, and the `Resolution` value into WP4-01 (`core/ports.py` or a
`core/inheritance/values.py` owned by WP4-01), or make WP4-07 depend on
WP4-08 and freeze them at C2. Give `cli/main.py` one owner (WP4-14 does
all wiring; WP4-11 provides the factory). Add `mcp/serve.py` to section
4.1. Name the generator (`tools/gen/…`) and its owner (WP4-15 or WP4-01)
and put the page under `generate.py --check`.

### F-11 (minor) — N-31 departs from the numbered requirement

Spec: PK-INH-057 (origin compared by "source or path"; overrides compared
whole); baseline N-31.

PK-INH-057 deliberately narrows the origin comparison and does not
narrow the override comparison. No schema or journey contradicts the
literal reading (journeys 4 and 5 involve no inherited override).
Amendment: compare `provenance.overrides` whole as written; propose the
narrowing for `inheritance@v2`.

### F-12 (minor) — N-09: `lock` with no declaration and no file

Spec: PK-INH-002 ("shall write `processkit.lock`"), PK-INH-044,
`interfaces.yaml` `files[processkit.lock].no_upstreams` ("the lock has
`"upstreams": []`").

Amendment: `lock` with no declaration and no file plans `create` of the
lock with `"upstreams": []` (no confirmation; PK-STORE-056 does not
apply to a new file). Covers repository-storage/J9 step 1 and
content-kinds/J5 step 6 either way.

### F-13 (minor) — N-16 and the generation identifier

Spec: `mcp-context-serving@v1` `generations.identifier` ("the sorted
[path, sha256] pairs of every file of the item"); repository-storage
`revision.per_item.upstream_items`.

N-16 says "the upstream files followed by the files of every applied
override"; the identifier sorts the pairs, and an upstream path and a
local path can be equal. Amendment: sort the pairs as specified and keep
duplicates; test an amend override whose local path equals the upstream
path. Also reconcile WP4-12's test "inherited items are never
`uncommitted`" with N-16 (an amended item is `uncommitted` when the local
overriding file is).

### F-14 (minor) — N-03: remaining credential forms

Spec: PK-INH-033, PK-SEC-028, `credentials.upstream_git`, PK-OUT-004.

Not covered: `http://user:secret@…` (schema-invalid, but PK-SEC-028
names `http` with user information as `cli.config-forbidden-key`),
`file://user:secret@…` (PK-INH-033: a password in the user information),
and an SCP-like value with `:` in the user part (schema-invalid, so
`cli.config-invalid-value`). Amendment: `cli.config-forbidden-key` for
`http`/`https` with any user information and for any URL form with a
password; no diagnostic of any code for a `source` ever echoes the
value; tests in WP4-02 with a marker secret for each form.

### F-15 (minor) — Traceability gaps

Add rows (or record them as consumed with a P4 test): PK-SEC-022 (lock,
upstream and cache files), PK-SEC-017 and PK-SEC-019 (an upstream's
`processkit.toml` with `[limits]` or another operator key changes
nothing; see F-17). Add the journey steps of section 3 to the journey
table.

### F-16 (minor) — Git adapter hardening details

Spec: security standard (process control, bounded resources); N-22,
N-23; section 4.4.

- The fallback fetch of all branches and tags has no byte bound; the
  time limit alone allows many GiB under the working copy. Poll the size
  of the temporary directory against the per-commit bound and kill the
  group when it is exceeded.
- Remove `GIT_DEFAULT_HASH` and always pass `--object-format=sha1` or
  `sha256` explicitly (derived from the listed or given object ID
  length).
- State the clean-up of temporary directories left by a killed run (for
  example, the next `fetch` removes `tmp/*` older than the run).
- A failed `fetch.fsckObjects` check is content, not reachability; map
  it to `inheritance.upstream-missing` or a distinct `evidence.reason`
  instead of `unreachable`.
- Document that `.processkit/` must stay outside secret-scanner roots or
  carry a reviewed exclusion (security standard, caches).

### F-17 (minor) — Upstream configuration: N-17 against I-29

Spec: PK-INH-046, PK-INH-048, PK-SEC-017, PK-SEC-019, `cli@v1`
PK-CONFIG-001.

N-17 makes an unusable upstream `processkit.toml` an
`inheritance.upstream-invalid`; I-29 says operator keys, limits, and
unknown keys in it "change nothing downstream". Amendment: state one
rule: an upstream configuration that cannot be parsed or has an
unsupported `schema-version` gives `inheritance.upstream-invalid` with
the code in `evidence.code` (PK-INH-048 extended, as N-17 says); any
other finding in it (unknown key, forbidden key, limit key) is ignored
downstream and only reported by `validate` in that upstream. Test both
in WP4-09.

### F-18 (minor) — TreeReader and cache details

- Resolve symbolic links in intermediate path components lexically (a
  directory link inside the tree), so that the P2 loader sees the same
  tree over a `TreeReader` as over a working copy; test it in WP4-05.
- `read_bytes` already reads the whole blob up to the limit; verify its
  SHA-256 against the manifest and treat a mismatch as an absent commit.
  This costs nothing and turns local cache damage into
  `cli.upstream-not-fetched` instead of wrong content.

### F-19 (minor) — E-02 list and classification

The list misses journey 11 step 5 (`lock --update platform` after the
lock changed in step 2) and the fixture of `cli@v1` journey 4 step 5 (the
pinned lock must be committed). Since PK-STORE-056 says "No option shall
bypass this check", no implementation choice depends on E-02; it is
"essential" only by the baseline's test-against-test definition. The
owner should be asked to accept the interim reading at C0 so that it does
not hold the approval.

## 5. Ambiguities of `baseline.md` section 5

| Item | Real | Essential right | Interim reading best supported | Note |
|---|---|---|---|---|
| E-01 | yes | yes | yes: PK-INH-057 over journey 5 step 3 | `added` and `newlyConflicting` overlap for `Standard/secrets` |
| E-02 | yes | formally yes; decided by PK-STORE-056 | yes | F-19: add journey 11 step 5, cli/J4 step 5 |
| E-03 | yes | yes (reported entry name) | partly | F-09: compare in the providing upstream's frame |
| N-01 | yes | no | yes, but resolver disagrees | F-05 |
| N-02 | yes | no | yes | F-06: P3 coupling must change |
| N-03 | yes | no | yes | F-14: http, file, SCP forms |
| N-04 | yes | no | yes | also for lock sources (F-01) |
| N-05 | yes | no | yes | |
| N-06, N-07, N-08 | yes | no | yes | |
| N-09 | yes | no | first half yes; second half no | F-12 |
| N-10, N-11, N-12, N-13, N-14, N-15 | yes | no | yes | N-13: the stale override stays `valid`; acceptable since PK-CONT-018 would otherwise undo "still apply" |
| N-16 | yes | no | partly | F-13 |
| N-17 | yes | no | yes | F-17 consistency with I-29 |
| N-18, N-19 | yes | no | yes | N-18 is forced by the `restrictedBy` pattern |
| N-20 | yes | no | no | F-07 |
| N-21, N-22 | yes | no | yes | N-22: Git floor, F-03 |
| N-23 | yes | no | yes | add F-02, F-03, F-16 variables |
| N-24 to N-30 | yes | no | yes | |
| N-31 | yes | no | no | F-11 |
| N-32 | yes | no | no | F-08 |

Missed: N-33 sources in locks (F-01), N-34 cache metadata and limits
(F-04), N-35 resolution set of an outdated lock (F-05).

## 6. Architecture and security assessment

PK-ARCH-010: no new MCP tools; CLI wiring only. PK-ARCH-011: the core
reaches upstream content only through `UpstreamCache` and Git only
through `UpstreamFetcher`; the lock through `FileSystem`. Turning the
`Upstreams` port into a core service (section 2.3) is sound because the
I/O moves to `UpstreamCache`. PK-ARCH-013: see F-10. PK-ARCH-014: the
cache is disposable and versioned by directory. PK-ARCH-002: nothing
copied.

Git fetch design, with F-01 to F-03 and F-16 applied: argument vectors
without a shell and with `--`/`--end-of-options`; a private bare
repository without template; `core.hooksPath` to an empty directory
(also stops `reference-transaction`); `fsckObjects`; no submodules;
redirects off; transports limited to `file:https:ssh`; closed standard
input; `GIT_TERMINAL_PROMPT=0`; time limits and process-group kill;
bounded standard error that never reaches a result; raw blob bytes from
`cat-file --batch` (no filters, no `.gitattributes` effect); no
credential added. This is adequate.

Exported-tree cache, with F-04 and F-18 applied: no upstream path, link,
or name becomes a filesystem path; commits appear atomically (manifest
last); digest verified before promotion; lexical link resolution with a
chain bound; size limits before parsing. This is adequate.

## 7. Tests

The PK-TEST-003 matrix (WP4-09 unit, WP4-15 end to end) covers levels,
`replace` and `amend`, final items and rules, conflicting upstreams
with and without winners, stale overrides, digest mismatch in `fetch`
and `lock`, plus an order-shuffling property test: adequate. PK-TEST-004
and -005 extensions are adequate after F-06 and F-07. PK-TEST-007
negatives must add the malicious upstream lock (F-01), discovery
isolation (F-02), oversized manifest (F-04), directory link (F-18).
PK-TEST-008: component tests use clean environments; keep
`GIT_CONFIG_GLOBAL` in the forwarded set (the acceptance harness relies
on it).

## 8. Test readiness of `inheritance@v1`

Frozen, unchanged since `ee2efce4`; every requirement has an observable
check in a journey, a schema, or the component-only list; every schema
has an owner and a fixture. It is test-ready once the owner decides
E-01 to E-03 (or accepts the interim readings as the contract) and the
interim readings N-33 to N-35 are recorded; journey 5 step 3 and the
fixtures of journeys 3, 4, and 11 then need the noted adjustments. No
specification change is required before implementation; the defects go
to `inheritance@v2` as proposals.
