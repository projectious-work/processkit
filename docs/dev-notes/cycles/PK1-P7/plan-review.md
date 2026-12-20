# PK1-P7 — plan review (gate §4)

Reviewer: independent plan reviewer (Claude agent, model Opus 5.5,
provider Anthropic). The reviewer did not write the plan and did not get
the author's reasoning. Nothing under `tests/acceptance` was read except
`tests/acceptance/conftest.py`. No product code and no existing file was
changed.

Reviewed: `baseline.md`, `traceability.md`, `plan.md` in this directory,
against `spec/v0-migration/v1` (requirements, interfaces, journeys,
schemas, overview), the `migrate` parts of `spec/cli/v1` and
`spec/repository-storage/v1`, `content-kinds@v1` schemas of the three
target kinds, `ontology@v1` annotation limits, `security@v1` limits, the
v0 formats (`src/context/schemas/decisionrecord.yaml`, `artifact.yaml`,
`src/context/skills/FORMAT.md`, tags `v0.8.0`, `v0.24.0`, `v0.28.8`), the
retired v0.28.4 install in `archive/processkit-install-20261101/`,
`docs/v1/architecture.md`, `docs/v1/verification-and-release.md`,
`roadmap.yaml` PK1-P7, and the P1 to P4 code on
`feat/pk1-p4-inheritance-impl` (read-only).

## Verdict

**Approve with amendments.** The plan's structure, module boundaries,
write-before-delete design, and test strategy are sound. It is not
approvable under §5 until (a) the blocking findings 1 to 3 are amended
and (b) the owner has decided the essential ambiguities E-01 to E-04 and
the new E-05 and E-06 (finding 1, finding 5). Without those decisions
`v0-migration@v1` is not test-ready for this cycle (section "Test
readiness").

## Counts

Traceability check by script (IDs extracted from
`spec/v0-migration/v1/requirements.md` with HTML comments removed, rows
from the first column of `traceability.md`):

| Source | Expected | Rows found | Exactly once | Missing | Extra |
|---|---|---|---|---|---|
| `v0-migration@v1` PK-MIG | 27 | 27 | yes | 0 | 0 |
| `v0-migration@v1` PK-COMPAT | 5 | 5 | yes | 0 | 0 |
| handed over (`cli@v1` PK-CLI-004, -034, -052) | 3 | 3 | yes | 0 | 0 |
| **Total** | 35 | 35 | yes | 0 | 0 |

The row order equals the file order plus the three handed-over IDs. Each
handed-over ID exists in `spec/cli/v1/requirements.md`, and the PK1-P2 and
PK1-P4 matrices leave exactly these `migrate` halves to PK1-P7. Rows per
work package (WP7-01 2, -02 2, -03 1, -04 5, -05 3, -06 3, -07 4, -08 8,
-09 4, -10 1; 33 rows, 2 deferred) match the matrix's own statement.

Reviewer classification (section "Classification" below): covered 24,
covered in part with the rest deferred 1, blocked by an unresolved
decision 8, deferred with explicit authority 2, requires a specification
change 0 (for this cycle), not applicable 0.

## Findings

Severity: **blocking** stops approval; **major** must be amended before
the affected work package starts; **minor** is amended in the plan or
recorded in the implementation log.

### 1. Missed E-05: v0 YAML anchors block real repositories — blocking

Reference: PK-MIG-011, `interfaces.yaml` `v0_sources.read_rules.yaml`
(the YAML subset of `repository-storage@v1`, which forbids anchors and
aliases), `v0_sources.converted` (process-definition Artifacts in
`context/artifacts/`).

Measured on the retired v0.28.4 install with the P2 parser
`parse_yaml` and default limits: of 103 tracked front-matter files in
`context/artifacts/`, 64 fail with `storage.unsafe-yaml` (construct
`anchor`; for example
`ART-20260503_1424-ModelSpec-alibaba-qwen2-5-72b.md`, line 28,
`source_urls: &id001`). The v0 writer (PyYAML) emits anchors for shared
objects, so this is systematic for every repository that used the
model-recommender skill. `context/artifacts/` is the v0 directory of a
converted type (v0.25.0 to v0.28.8 process definitions), so the literal
PK-MIG-011 makes each of these files `migration.unreadable-source`, a
blocking manual action, although none of them is a process definition.
The author can only resolve it by editing v0 history files that the
conversion otherwise leaves untouched. Baseline E-02 lists only the
`binding.yaml` and `context/schemas/` cases.

Best-supported interim reading (schemas, then requirements): literal.
PK-MIG-011 and `read_rules.yaml` are unambiguous; the anchored files are
`migration.unreadable-source`, exit code 1. This meets the baseline's own
test for "essential" (it changes the exit code on real v0 repositories).

Amendment: add E-05 to `baseline.md` section 5 with the measurement,
the literal interim reading, and two alternatives for the owner: keep
(authors must expand aliases by hand), or `v0-migration@v2` (read v0
front matter with aliases expanded under a bounded expansion limit, or
make an unreadable file in `context/artifacts/` a warning unless its
raw text names `process-definition`). Add the case to the
`manual-actions` corpus (or to `v0.28-v2` if the owner chooses v2), a
WP7-04 test, and the reach (WP7-03, WP7-04, journeys 1, 3, 6, 8).

### 2. Golden-corpus control (E-03) is not sufficient — blocking

Reference: PK-MIG-007, PK-MIG-025, `verification.golden_corpora`,
journeys 1 to 6, 8 to 10; cycle standard (independent acceptance track);
memory rule "verify subagent outputs before merging".

The proposed control (hand-derived `expected/` before the converter,
integration-owner review at C1, hand-over to the acceptance track) has
three gaps:

- Common-mode error. The same track reads `field_mapping` for the
  corpora and for the converter. The planned second derivation covers
  one decision record, one skill, and one process definition per corpus,
  not `expected-diagnostics.json`, not the untouched files, not the
  annotation values.
- Nothing stops later edits. "No regeneration tool exists" does not
  prevent hand edits of `tests/golden/**` during waves 2 to 4, when the
  pressure to make the converter pass is highest. Commit order shows
  only that a first version existed before the converter.
- The integration owner's C1 review has no checklist.

Amendment:

- `expected/` and `expected-diagnostics.json` of every corpus are
  re-derived in full, by an agent outside the implementation track (the
  acceptance track or a separately designated agent) that sees only the
  specification and `input/`. Diff zero is a C1 exit condition; every
  difference is decided against `field_mapping` and recorded.
- At C1 the integration owner commits a digest manifest
  `tests/golden/v0-migration/GOLDEN.sha256`; a gate test fails when a
  golden file differs from it. After C1 a golden file changes only by an
  integration-owner commit that cites the `field_mapping` row or
  requirement and is recorded in `implementation-log.md`.
- Commit order evidence: the corpus commit precedes the first commit
  that adds a file under `core/migration/` other than `model.py`.
- C1 checklist for the integration owner, recorded in the log:
  1. every corpus of `verification.golden_corpora.corpora` exists with
     its content class and `every_corpus_contains`;
  2. every journey precondition is present and found by front matter:
     journey 1 marker `v0.28.8` and untouched kinds exactly `LogEntry`,
     `Note`, `WorkItem`; journey 3 an ignored note below
     `context/notes/private/` (force-added) and an unreadable log;
     journey 4 a nested skill with a second tracked file; journey 5
     `spec.related` and one value over 4096 characters; journey 6 the
     five cases, with the supplement's unknown member at the top level
     of the supplement (finding 13); journey 10 `_lib/` and `INDEX.md`;
  3. in every `expected/` tree, each file that is not a target is
     byte-identical to `input/` (checked by script), and no source of a
     converted item remains;
  4. every annotation key and RFC 8785 value is recomputed independently;
     JSON bytes equal the reference equivalence of
     `repository-storage@v1`;
  5. `processkit validate` (existing P2 code) reports no error on each
     `expected/` tree;
  6. `expected-diagnostics.json` contains warnings as well as errors,
     with the tie order of finding 12, and each entry follows from a
     requirement or a recorded interim reading;
  7. every output that depends on an interim reading (E-01 to E-06,
     N-01 to N-27) is listed in a corpus README with the reading's ID,
     so a later owner decision shows which golden files change.

### 3. Owner decisions precede approval and test-readiness — blocking

Reference: cycle standard §0 ("essential ambiguity is a stop
condition"), §4 (test-ready), layout standard (test-ready means no
invented default or result field).

E-01 (second run), E-02 (which files are examined), E-04 (`fields`
entries), and the new E-05 and E-06 each change journey outcomes. The
plan correctly makes C0 the decision point, but wave 1 includes WP7-03
(corpora) and WP7-04 (recognition), which encode those readings.

Amendment: state in `plan.md` section 8 that C0 cannot pass and no
wave-1 package starts until the owner has, for each of E-01 to E-06,
either accepted the interim reading as the binding contract for this
cycle (recorded with the decision reference in `baseline.md`) or ordered
`v0-migration@v2`. Also record the owner's acceptance of the deferred
rows (PK-COMPAT-002, -005, release half of -004) and of user-facing
alternative A.

### 4. Deletes: check-to-unlink window can lose edits — major

Reference: PK-MIG-004, PK-MIG-013, `repository-storage@v1` PK-STORE-056,
`cli@v1` PK-CLI-013, PK-CLI-035; plan 4.11, I-61, I-63.

In the existing pipeline the staleness and committed-target checks run
once, before the first write. Deletes run after every create and
replace (for a large v0 repository, hundreds of files). A source edited
in that window is unlinked with its uncommitted edit; Git cannot restore
that edit. The pipeline also has no guard of its own on what it deletes;
it relies on the planner.

Amendment to 4.11 and WP7-02:

- Immediately before each unlink, `lstat` the path (regular file, not a
  link), compare its current digest with `digest_before`, and run the
  committed-target check for that path. On a difference stop with
  `cli.plan-stale` (or `storage.target-not-committed`) for that path,
  delete nothing more, and report the changes made so far.
- `build_plan` accepts deletes only for paths that exist as regular
  files, lie below the given cleanup prefix, are not below
  `context/templates/`, and binds each delete's digest as an input. The
  pipeline refuses a delete outside the prefix (defense in depth,
  independent of the planner).
- Tests: a source to be deleted is modified after confirmation (stale,
  nothing deleted); a source is modified after the first create (that
  delete is refused, earlier changes reported); a delete fails with
  `EACCES` (stop, `storage.write-failed`, earlier changes reported,
  directory cleanup skipped); an untracked file inside a source skill
  directory stays and its directory is not removed; `remove_dir` on a
  directory that gained a file is skipped silently (not an error).
- N-17: a directory that is not empty is left alone, not reported as
  `storage.write-failed`; only an unexpected error on an empty
  directory is reported.

### 5. Missed E-06: target collides with a deleted source — major

Reference: PK-MIG-013, PK-MIG-019, `repository-storage@v1` PK-STORE-013,
PK-STORE-055 (collision after NFC and case folding), I-66
(determinism).

A source `context/decisions/DEC-foo.md` and its target
`context/decisions/dec-foo.md` are different paths on Linux but the same
file on the default macOS and Windows file systems. The pipeline writes
the target (replacing the source's directory entry) and then deletes the
source path, which removes the converted file. The run reports success;
Git restores the v0 source, not the converted item. The plan compares
only target with target by the collision key; 4.11 "a path that is both
written and deleted is written only" compares exact paths.

Interim reading best supported by the numbered requirements:
PK-STORE-013 rejects a path that "collides with another path after case
normalization", so a target that collides with any other plan path or
existing path (including a source to be deleted) is
`migration.target-conflict`, on every platform (determinism); the fix is
a supplement `name`. Amendment: add as E-06 (essential: it decides
exit codes and data safety), implement in WP7-07, test with
`DEC-foo` and with an NFC/NFD pair, and propose the owner either accepts
the interim or orders a v2 rule.

### 6. v0 reader decodes before it decides candidacy — major

Reference: `v0_sources.read_rules.front_matter` ("a file is a candidate
when its first line is exactly `---`"), PK-MIG-011, plan 4.3.

Plan 4.3 step 1 makes any file over `limits.file-bytes`, with invalid
UTF-8, or with a byte order mark "unreadable" before it checks the first
line. A binary or large file without front matter is not a candidate
and has no front matter to fail. On the retired install this yields 12
spurious `migration.unreadable-file` warnings
(`context/archives/**/*.tar.gz`); a binary or large file in
`context/decisions/`, `context/processes/`, or `context/artifacts/`
would become a blocking `migration.unreadable-source`.

Amendment: decide candidacy on the first bytes (`---\n` or `---\r\n`)
read under the limit; apply the size, UTF-8, and BOM rules only to
candidates. A file starting with a BOM followed by `---` needs a stated
reading (recommend: candidate and unreadable, since `read_rules.text`
forbids the BOM, rather than silently untouched); record as N-27. Tests:
binary file, 2 MiB file without front matter, BOM plus `---`, in a
converted directory and elsewhere.

### 7. v0 reader can read through a link on disk — major

Reference: `repository-storage@v1` PK-STORE-013, `security@v1`
PK-SEC-001, PK-TEST-007 (symlink escape), plan 4.5 step 1, N-20.

Recognition drops links by the index mode. A tracked regular file can be
a link in the working tree (uncommitted type change), and `context/` or
a directory below it can be a link. `LocalFileSystem.read_bytes` opens
with `O_RDONLY` and follows links. Content from outside the repository
would then appear in `data`, in annotations of the plan, and in
diagnostics, during analysis and dry runs, before the committed-target
check could refuse.

Amendment to 4.3, 4.5, I-69, and WP7-04: every v0 read checks that no
path component is a link and the file is regular (`lstat`, then open
with `O_NOFOLLOW` relative to a checked directory descriptor, or the
existing containment helper); a mismatch with the index mode makes the
file unreadable (`migration.unreadable-source` in a converted
directory, `migration.unsupported-source` inside a skill directory,
`migration.unreadable-file` elsewhere). Tests: link in place of a
tracked decision record, `context/skills` as a link, a FIFO.

### 8. Missed: PK-MIG-010 needs `metadata.id`, `SKILL.md` has none — major

Reference: PK-MIG-010 ("only if its front matter has a string
`metadata.id`"), `v0_sources.converted` skill match
(`metadata.processkit` with a string `id`), `src/context/skills/FORMAT.md`
and tag `v0.8.0` (`SKILL.md` has `metadata.processkit.id`, no
`metadata.id`), `schemas/migrate-result.schema.json` `sourceId`
("`metadata.processkit.id` for a skill").

Read literally, the numbered requirement excludes every skill. The
schema, which ranks first, supports the reading that a skill's string
`metadata.processkit.id` plays the role of `metadata.id`. Amendment: add
as a non-essential item (N-28) with that interim reading and the schema
as its basis; WP7-04 test asserts it. The same rule decides
`untouched` counting ("files with a string `metadata.id`").

### 9. E-04 reading is incomplete — major

Reference: `field_mapping` (header and rows), schema `field` definition,
journey 8 step 2, plan 4.8, I-65, N-08.

The interim reading leaves four cases open that the acceptance track
needs:

- `ProcessSpecification_from_Artifact` `/spec/kind`: treatment `mapped`,
  target none. Recommend: one entry with `target` `null`.
- Rows with an explicit `annotated` treatment whose source also feeds a
  mapping: Process `body` (mapped to `/spec/title` and annotated whole)
  and `/metadata/id` (annotated, name derived). Each gets both entries.
  This contradicts I-65's "three-way partition" and N-08's "annotated
  only when no row carried its value"; amend both to "explicit
  `annotated` rows always annotate; N-08 applies only to rows without an
  explicit treatment for that source".
- Skill front-matter members that are mapped (`/name`, `/description`,
  `/metadata/processkit/version`, `/metadata/processkit/uses`): state
  whether each also has a `kept` entry with target the `SKILL.md` path.
  Recommend: no; the file-level `kept` entry for `SKILL.md` covers them,
  and "any other member" rows give `kept` entries per member.
- The supplement member's entry: `treatment` `supplement`, `target`
  `null` (schema) — state it, and state that members inside the
  supplement have no entries.

### 10. Planned tests miss several negative cases — major

Reference: PK-TEST-007, cycle standard §2 (adequate tests), plan WP7-02,
WP7-04, WP7-07, WP7-08.

Add, besides the tests of findings 4 to 8:

- WP7-04: an unreadable `SKILL.md` still claims its directory (no
  cascade of unreadable or source diagnostics from its files); a nested
  `SKILL.md` (N-24); a non-processkit Agent Skill (no
  `metadata.processkit`) below `context/skills/`; the marker untracked,
  ignored, and tracked (finding 14); tracked list with a path containing
  a newline (the `-z` parse).
- WP7-06: integers beyond 2^53 and floats in annotation values (RFC 8785
  number rules); the key-length check counted on the escaped pointer.
- WP7-07: a converted skill whose `name` equals a v0 category directory
  (target directory contains source directories that are deleted
  later); a target whose parent is an existing file.
- WP7-08: the text-mode EARS of baseline section 4 (one line per source,
  untouched counts, plan lines before any prompt; manual actions with
  file and fix on standard error, no prompt); `-o json` with the review
  lines not on standard output; interrupt between creates and deletes
  reports exactly the created files and exit code of `cli@v1`.
- WP7-10: idempotence also after `git add -A && git commit` of the first
  run (journey 2 runs step 6 without a commit; both states must report
  `migration.nothing-to-migrate`), and on a flat `v0.8` corpus.

### 11. Traceability does not show which rows wait for a decision — minor

Reference: cycle standard §4 classification; `traceability.md`.

All 27 PK-MIG rows read "in scope". Eight depend on an open decision
(section "Classification"). Amendment: mark them "in scope; blocked by
E-xx until C0" so the matrix and baseline section 6 agree.

### 12. `expected-diagnostics.json` order has no tie-break — minor

Reference: `verification.golden_corpora.layout`
("sorted by file, then code").

The `manual-actions` corpus has four `migration.converted-item-invalid`
for one file. Order between them is unspecified. Amendment: add N-26:
tie-break by `pointer` (absent first), then severity; the corpus test
and the acceptance hand-over state that comparison is by this order.

### 13. Corpus details — minor

Reference: journey 6, `schemas/v0-supplement.schema.json`, N-01.

- The supplement's unknown member must be at the top level of `spec.v1`
  (schema `additionalProperties: false`); an unknown member inside
  `spec.v1.spec` passes the supplement schema and yields
  `migration.converted-item-invalid` instead. State it in section 7.
- `v0.28-v2` content must not contain anchored artifacts if the owner
  keeps E-05 literal (it would block the corpus whose journey 1 expects
  every item `convertible`).
- State that `expected/` is absent for `unknown-fields` because the whole
  run stops, although journey 5 step 2 converts a reduced copy (the
  acceptance track derives that output from `field_mapping`, not from
  the corpus).

### 14. Provenance marker read untracked — minor

Reference: PK-MIG-008 (no untracked or ignored file read as v0
content), PK-MIG-009 ("if the file exists"), N-05.

N-05 reads the marker "tracked or not". Both are numbered requirements;
the marker is under `context/`. The retired install tracks it. Amendment:
state the reading with its basis (recommend: read only when tracked, as
PK-MIG-008 is the more specific rule for content below `context/`; an
untracked marker counts as absent) and test both.

### 15. Ownership and invariant wording — minor

Reference: plan 4.1, 4.6, 4.14, I-67, D-02, sections 6 and 11.

- `docs/reference/migration.md` is generated (WP7-01) but also receives
  hand prose (classification rules in WP7-09, R-04, R-06). Name one
  owner and say whether the prose lives in the generator template.
- The recording file system used by WP7-08 and WP7-10 belongs in
  `tests/fakes/` (WP7-01); list it there.
- I-67 says the adapter validates no v1 rule except name syntax, but the
  `labels` transform decides v1 label validity (required by
  `field_mapping`) and N-14 synthesizes a `content-kinds.invalid-name`
  diagnostic without the engine. Amend I-67 to allow decisions that
  `field_mapping` requires, made with the shared schema or kernel
  function, never with a rule written in the adapter.
- `release.json` is changed by WP7-08 and its "one entry per kind"
  release table is touched by 4.14 (WP7-09); state which package owns
  the edit.

### 16. Baseline facts — minor

- The worktree head is `c2e342bf`, three commits after the cited
  `88a69fca`. The files of section 4.1 are unchanged between them
  (checked: `core/writes`, `core/ports.py`, `operations/planned.py`,
  `core/validation`, adapters except `access_local.py`). Update the
  reference.
- E-01: "a v0.8 flat skill has the same path before and after, so the
  defect is not limited to second runs" — on the first run no
  `skill.json` exists; the defect appears on every later run. Correct the
  sentence.
- R-04: recovery after an interruption needs removal of the created,
  untracked files; advise removing exactly the paths in `changes`, not
  `git clean`, which also deletes unrelated untracked files.
- `git ls-files` output is read without a bound; state the bound (for
  example `limits.collection-items` entries) or record why none is
  needed.

## Classification

| ID | Reviewer classification | Note |
|---|---|---|
| PK-MIG-001 | covered | WP7-08 |
| PK-MIG-002 | covered | WP7-04; history proof WP7-10 |
| PK-MIG-003 | covered | read-only FS through step 7; Git calls do not write |
| PK-MIG-004 | covered, amend (finding 4) | per-delete re-check |
| PK-MIG-005 | covered | WP7-06 |
| PK-MIG-006 | covered | WP7-05 |
| PK-MIG-007 | covered, amend (finding 2) | corpus control |
| PK-MIG-008 | covered, amend (finding 7) | |
| PK-MIG-009 | covered, amend (finding 14) | |
| PK-MIG-010 | blocked by decision (E-01, E-02, N-28) | finding 8 |
| PK-MIG-011 | blocked by decision (E-02, E-05) | findings 1, 6 |
| PK-MIG-012 | covered | |
| PK-MIG-013 | covered, amend (findings 4, 5) | |
| PK-MIG-014 | covered | |
| PK-MIG-015 | covered | |
| PK-MIG-016 | covered | |
| PK-MIG-017 | covered | |
| PK-MIG-018 | covered | N-01 supported by journey 6 |
| PK-MIG-019 | blocked by decision (E-01, E-06) | |
| PK-MIG-020 | covered | |
| PK-MIG-021 | covered | N-07 follows `migrate_steps` |
| PK-MIG-022 | blocked by decision (E-04) | finding 9 |
| PK-MIG-023 | blocked by decision (E-01) | |
| PK-MIG-024 | covered | |
| PK-MIG-025 | blocked by decision (E-03) | finding 2 |
| PK-MIG-026 | blocked by decision (E-04) | |
| PK-MIG-027 | blocked by decision (E-01 via N-02) | |
| PK-COMPAT-001 | covered | P2 implements; tests only |
| PK-COMPAT-002 | deferred with authority (PK1-P8) | authority: cycle scope "release evidence (P8)", `roadmap.yaml` PK1-P8 lists the slug, `journeys.md` "release gate"; owner acceptance to be recorded |
| PK-COMPAT-003 | covered | engine seam, synthetic version |
| PK-COMPAT-004 | covered in part; release-notes half deferred (PK1-P8) | as PK-COMPAT-002 |
| PK-COMPAT-005 | deferred with authority (PK1-P8) | as PK-COMPAT-002 |
| PK-CLI-004 | covered (`migrate` half) | |
| PK-CLI-034 | covered (`migrate` clause) | |
| PK-CLI-052 | covered (`migrate` modes) | |

Disagreements with `traceability.md`: the eight "blocked by decision"
rows (finding 11). No requirement needs a specification change for this
cycle if the owner accepts the interim readings; E-01, E-02, E-03, E-05,
E-06, and N-28 are candidates for `v0-migration@v2`.

## Journeys and schemas

Every journey step and both schemas have an owning work package:
journey 1 WP7-08; journey 2 WP7-07, WP7-08, WP7-02; journey 3 WP7-04;
journey 4 WP7-02, WP7-08; journey 5 WP7-06; journey 6 WP7-05, WP7-07,
WP7-08; journey 7 WP7-09 (P2 code); journey 8 WP7-03, WP7-10; journey 9
WP7-04, WP7-08, WP7-09; journey 10 WP7-07. `migrate-result.schema.json`
WP7-08 (`report.py`); `v0-supplement.schema.json` WP7-05. The component
items of "Verified by component tests only" are each owned (PK-MIG-013
write order WP7-02; PK-COMPAT-003 WP7-09; PK-MIG-007 review WP7-10).

Sequencing is consistent: W0 then W1 (file-disjoint) then W2 then W3
then W4; no package needs a later one. MECE holds except finding 15.

## Safety of the design

- Analysis and planning never write: holds (read-only file system
  through step 7, `--no-optional-locks`, `ls-files` and `status` only),
  once finding 7 stops reads through links.
- Deletes: contained by the existing per-path containment check, the
  committed-target check (deletes are non-create targets), and staleness
  binding. Gaps: the check-to-unlink window (finding 4) and case or
  normalization collisions (finding 5). With both amended, every deleted
  file is committed and unchanged at unlink time, so Git can restore it;
  removal of directories uses `rmdir` on empty directories only.
- Moves: copies of skill files lose the executable bit (N-11, by
  `repository-storage@v1`); Git shows and restores the mode. Untracked
  files in a source skill directory stay in place.
- Interruption: the pipeline checks the interrupt before every write and
  delete and reports changes made; correct once finding 10 tests the
  write-to-delete boundary.
- Bounded v0 parsing: the YAML subset and the four limits apply; amend
  the decode order (finding 6). Diagnostics must not quote content
  (PK-SEC-022); exactly one diagnostic per unreadable input.

## Ambiguities

| Item | Real | Essential | Interim reading best supported | Reviewer note |
|---|---|---|---|---|
| E-01 | yes | yes | plan's reading (PK-MIG-023 and journey 2 over the literal match; PK-STORE-054) | also covers the uncommitted state because existence of `skill.json` is read on disk |
| E-02 | yes | yes | (a) and (c) as planned; (b) deviates from the literal PK-MIG-011 for files inside a skill directory but follows `skill_directory` and `targets` (kept files) | owner must accept (b) explicitly; misses E-05 |
| E-03 | yes | yes | location and layout as planned; control insufficient | finding 2 |
| E-04 | yes | yes | plan's reading, completed by finding 9 | |
| E-05 (new) | yes | yes | literal: `migration.unreadable-source` | finding 1 |
| E-06 (new) | yes | yes | `migration.target-conflict` on every platform (PK-STORE-013, -055) | finding 5 |
| N-01 to N-25 | yes | no | as stated | N-08 amended by finding 9; N-05 by finding 14; N-17 by finding 4 |
| N-26 (new) | yes | no | tie-break by pointer | finding 12 |
| N-27 (new) | yes | no | BOM plus `---` is a candidate and unreadable | finding 6 |
| N-28 (new) | yes | no | skill `metadata.processkit.id` stands for `metadata.id` | finding 8 |

Required v1 fields without a v0 source. The contract makes every real
v0 governance item a manual action until its author adds a supplement:
DecisionRecord requires `spec.triggers` (`minItems` 1, "supplement
only"), Skill requires `spec.triggers` and `spec.sideEffects`
("supplement only"), ProcessSpecification requires `status`, `owner`,
`workItemType`, `stateMachine` ("supplement only"). On the retired
install, 56 of 91 decision records also lack `deciders` (required,
`minItems` 1) and 2 lack `decided_at` (so `spec.date` is unset).
This is what the contract says, not an ambiguity: PK-MIG-014 forbids
invented values, PK-MIG-018 turns each validation error into a manual
action, PK-MIG-021 blocks the whole run, `supplement.purpose` and
`manual_actions.resolution` name the supplement as the remedy, and
journey 6 step 4 exercises it. Consequences the owner should confirm:
migration is all-or-nothing and needs a hand-written supplement in every
item (about 150 on the retired install) before the first file is
written; the "v0.x format" corpora are convertible only because their
inputs carry supplements no real v0 file has. Plan R-05 records it.

## Test readiness

`v0-migration@v1` is frozen, `open: []`, and its schemas, codes, and
journeys are complete. It is not test-ready as frozen for journeys 2
(step 6), 8 (step 2), and every journey on a real-shaped corpus, because
an acceptance author must otherwise invent the readings E-01, E-02,
E-04, E-05, E-06 and the golden data of E-03. It becomes test-ready for
this cycle when the owner records the interim readings as binding
(finding 3) and the corpora pass the C1 control of finding 2.

## Decisions only the product owner can make

1. Accept or replace the interim readings E-01 to E-04 and E-05, E-06
   (or order `v0-migration@v2`).
2. Who authors or re-derives the golden `expected/` trees and
   diagnostics, and the golden-file freeze at C1 (finding 2).
3. Whether all-or-nothing migration with a supplement in every real item
   is acceptable for v1 (R-05), and whether the lost executable bit
   (N-11) is acceptable.
4. Acceptance of the deferrals to PK1-P8 (PK-COMPAT-002, -005, release
   half of -004).
5. The starting branch: `roadmap.yaml` lists PK1-P6 as the dependency;
   the plan needs only the PK1-P4 code.
6. Approval of user-facing alternative A (baseline section 4).
