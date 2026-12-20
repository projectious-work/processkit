# PK1-P7 — independent implementation verification, round 2

Gate: sections 8 and 9 of `.standards/spec-driven-development-cycle.md`
(repeat of the affected conformance checks after correction). Verifier:
Claude Opus 5.5 (`claude-opus-5-5`, Anthropic), the same separate agent
as round 1; it wrote neither the implementation nor the tests. Date:
2026-11-12. Branch `feat/pk1-p7-migration` at `f62ecb5e` (corrections
`c25727a4`). The worktree is unchanged except for this file.

Baseline as in `verification-1.md`, plus the integration owner's
decisions given for this round: F-01 (a number that the RFC 8785
annotation form cannot hold unchanged is not preservable; the item is
blocked with `migration.field-not-preservable`; the PK-MIG-016
inconsistency is recorded for `v0-migration@v2`), F-03 (all manual
actions of one item in one dry run declined; the reference page names
the required supplement members instead), and F-06 (an unmerged index
entry is reported as `storage.target-not-committed`).

## Verdict

**Conforms; the phase may proceed to completion.** No blocking or major
finding remains. F-01 and F-02 are closed, as are F-04, F-05 and F-07.
F-03 and F-06 are closed except for small residuals. One
specification inconsistency remains (PK-MIG-016), with an owned
closure in `v0-migration@v2`. Three minor findings remain as
follow-up candidates (R-01 to R-03). F-08 (roadmap evidence) is left
to the integration owner, as instructed.

Data safety: across every repeated and every new probe, no run lost
content that Git cannot restore. No run wrote outside the repository.
`.git` stayed byte-identical through a successful apply. Every dry-run
mode and every refusal left the tree byte-identical. After each
interrupted or failed run, `git checkout -- . && git clean -fd`
restored the pre-run tree.

## Counts

| Classification | Rows |
|---|---|
| satisfied | 32 |
| partially satisfied | 0 |
| not satisfied | 0 |
| not applicable | 2 |
| unverifiable | 0 |
| specification inconsistency | 1 |
| **Total** | 35 |

Re-classified rows: PK-MIG-005 (partially satisfied → satisfied),
PK-MIG-013 (partially satisfied → satisfied), PK-MIG-016
(specification inconsistency, unchanged, closure now owned). Not
applicable: PK-COMPAT-002 and PK-COMPAT-005, deferred to PK1-P8.

## Requirements not "satisfied"

| ID | Classification | Evidence | Required closure |
|---|---|---|---|
| PK-MIG-016 | specification inconsistency | `preservation.value` prescribes RFC 8785 text. RFC 8785 cannot represent every number unchanged (integers beyond 2^53 that are not exact doubles; decimals with more digits than a double keeps), yet `preservation.check` requires the value preserved. The implementation now blocks such a field with `migration.field-not-preservable` (interim reading of the integration owner; the owner has not decided, OD-47). That conforms to PK-MIG-005, but this reason is not among the `not_preservable` reasons of the frozen text | controlled specification change in `v0-migration@v2`, recorded by the integration owner (`implementation-log.md`, verification round 1): add the reason to `preservation.not_preservable`, or prescribe a string form |
| PK-COMPAT-002 | not applicable | deferred to PK1-P8 (`traceability.md`) | PK1-P8 |
| PK-COMPAT-005 | not applicable | deferred to PK1-P8 (`traceability.md`) | PK1-P8 |

## Gates re-run

- `uv run pytest -q tests/unit`: 996 passed.
- `uv run pytest tests/acceptance/migration -q`: 236 passed. I did
  not run the rest of the acceptance suite.
- `uv run python tools/generate.py --check`: clean.
- `sha256sum -c` of the spec freeze: passes.
- `sha256sum -c GOLDEN.sha256`: passes; no golden file has changed
  since round 1.
- A real CLI run of each of the six corpora reproduced its `expected/`
  tree and `expected-diagnostics.json` exactly, with HEAD and index
  unchanged.
- Retired v0.28.4 install (6 564 tracked files): 3 s; the same
  manual-action profile as in round 1. No real value was blocked as
  not preservable.

## Round-1 findings re-checked

### F-01 — closed

Reproduction of round 1 (`12345678901234567890`, `9007199254740993`)
and 24 variants, each committed in a v0.28 repository and run with
`--yes`:

- **Blocked** with `migration.field-not-preservable`, pointer of the
  field, exit 1, nothing written:
  - ±9007199254740993 and 12345678901234567890;
  - `0xFFFFFFFFFFFFFFFFF` and a 22-digit octal;
  - `0.12345678901234567891`, `1.00000000000000001`, and
    `123456789012345678901234567890.5`;
  - the same numbers nested inside lists and maps.
- **Annotated unchanged:**
  - ±9007199254740992 and `100000000000000000000`;
  - `0.1`, `0.30000000000000004`, `1.0000000000000002`;
  - `1.5e300` (as `1.5e+300`), `1E+2` (as `100`), `1e-7`, `.5`,
    `+1.25`, `-0` and `-0.0` (as `0`);
  - quoted numeric strings, kept as strings.
- **Over-blocked:** 2^60 (`1152921504606846976`), which is an exact
  double. The integration owner chose over-blocking as an interim
  reading; the owner has not decided (OD-47).
- **Reader scan:** the new scan of the front matter uses PyYAML's
  scanner. I compared it with the YAML subset on 31 constructs and
  found no front matter that the subset accepts and the scanner
  rejects. Such front matter would turn detection off silently.
  Hostile inputs still run in about 5 s with the same diagnostics as
  in round 1.

### F-02 — closed

I used the in-process wrapper of round 1 and extended it. The
analysis's bytes and the plan's bound digests now agree.

Changes tried:
- changed files: a decision record, a skill asset, and a skill's
  `SKILL.md`;
- each changed with and without a commit;
- each at four points: after the read, after planning, after the
  first write, and after all writes.

Result:
- Before any write, the run refuses with `cli.plan-stale` (committed
  change) or `storage.target-not-committed` (uncommitted change),
  exit 4, nothing written.
- After writes have started, it stops before the affected delete with
  `cli.plan-stale`.
- In all 24 cases the source stays present with its newest content.

A real concurrent writer appended to a skill asset and committed in a
loop during 12 applies. Every run was refused before its first write,
and the source was never deleted.

### F-03 — closed except R-01

- The reference page now has a section "What a supplement must
  supply", with members and an example per kind, and a section "What
  cannot be preserved".
- It states that one dry run reports the field errors of an item
  before the rules that need a well-formed item. That matches what I
  observe.
- The process-definition example of the page, put into the
  `v0.8-flat` corpus, converts without a manual action.
- The decision not to report every manual action of one item in a
  single dry run is sound. PK-MIG-018 ties the check to what
  `processkit validate` reports, and reading N-01 skips items that
  already have a manual action.
- Residual: R-01.

### F-04 — closed

With a real pty, SIGINT or SIGTERM was sent right after the prompt
(0 ms, 1 ms, 50 ms; 20 runs each) and while the plan was still being
printed (15 runs each). That is 150 runs in all.

Every run ended with exit 130 or 143 and nothing was written. No run
hung.

### F-05 — closed

I tried 13 kinds of obstruction, each with `--dry-run=client`,
`--dry-run=server`, and `--yes`:
- an untracked file, a symbolic link (outside, inside, dangling), or a
  FIFO in place of a target's parent directory;
- a tracked file as a parent;
- a nested repository, or a `.git` file, at a parent or at the target
  skill directory;
- a file in place of a skill's subdirectory;
- a dangling link or a FIFO at the target path;
- `context/skills` replaced by a file.

Each case was a manual action (`migration.target-conflict`, or
`migration.unreadable-source` for a removed source directory) in
every mode, with exit 1 and a byte-identical tree. Nothing appeared
outside the repository.

### F-06 — closed, interim reading, residual R-02

- The unmerged index entry is reported as
  `storage.target-not-committed` naming the conflicted file. This
  follows the interim reading of the integration owner (OD-05; the
  owner has not decided), and nothing is written.
- A provenance marker that is a link is `storage.symlink-escape`; a
  FIFO or a directory is `storage.special-file`.
- Messages no longer end with "..".

### F-07 — closed

`core/migration/mapping.py` now has no limit constant. The limits are
read from the packaged `resource-metadata` schema, and the generator
compares them with the frozen text (`--check` is clean). The boundary
behaviour is unchanged (4 096, 317 and 64 pass; one more blocks).

## Data-safety probes repeated

- An uncommitted change of a skill asset is refused (exit 4), with the
  tree byte-identical.
- With no `--yes`, and in every dry-run mode, the tree, including
  `.git`, stays byte-identical.
- After a successful apply:
  - `.git` is byte-identical;
  - `git status` equals `changes` (12 of 12);
  - checkout plus clean restores the input tree.
- I re-ran seven interrupted or failed applies:
  - a late edit;
  - SIGINT after the first write;
  - SIGTERM after all writes;
  - SIGINT after the first delete;
  - a failing write;
  - a failing delete;
  - a staged change between the writes and the deletes.

  Each reported exactly its changed files, and checkout plus clean
  restored the input tree.
- A link to outside in place of `context/processes` is a manual action
  now. Nothing is written outside.

## Remaining findings (minor, follow-up candidates)

### R-01 (minor) — the burden list still lacks three cases

Owner: integration owner (documentation).

Real v0 content shows three more causes of manual actions. I found
them with `migrate --from v0 --dry-run=server -o json` on a copy of
`archive/processkit-install-20261101/context` with a `processkit.toml`
(`[content] directory = "context"`):

| Case | Real install | Diagnostic |
|---|---|---|
| decision record whose `spec.title` exceeds the v1 title length | 3 | `converted-item-invalid`, `/spec/title`, `schema-violation` |
| skill whose `metadata.processkit.version` is not `X.Y.Z` | 4 | `/spec/version` |
| `metadata.id` whose derived name is longer than 80 characters | 1 | `/metadata/name`, `content-kinds.invalid-name` |

What the documents say:
- The dev note's list ("Known migration burdens") names none of the
  three.
- The reference page covers the version case only. It does not say
  that an over-long title needs `title` (and `summary`) in the
  supplement, or that an over-long derived name needs `name`.

Expected: the dev note captures the burdens for the owner (cycle
section 10), and the user documentation describes observed behaviour.

### R-02 (minor) — an unmerged index is an error even in a client dry run

Owner: implementation track (`migrate`), for a later cycle.

Reproduction: create a merge conflict in a v0 log file, then run
`migrate --from v0 --dry-run`.

Observed: `storage.target-not-committed` at severity `error`, outcome
`refused`, exit 4.

Also, the conflicted file is a history file, not a plan target, and
the message calls it "the target". A tracked `.processkit-provenance.toml`
replaced by a directory is reported as "not a regular file or
directory".

Expected: `cli@v1` PK-CLI-036 and `apply_precondition.dry_run` report
committed-target diagnostics at severity `warning` with
`--dry-run=client`. The interim reading on the code stands (OD-05);
only the severity in a client dry run and the wording differ. Nothing is
written in any case.

### R-03 (minor) — a flat SKILL.md changed after the writes

Owner: implementation track; it may also be accepted as is.

Reproduction (in-process): in `v0.8-flat`, the `SKILL.md` of a flat
skill is at its own target path, so it is neither written nor
deleted. Change and commit it after the last write of the run.

Observed: outcome `succeeded`. `skill.json` was derived from the older
`SKILL.md`, while the newer `SKILL.md` stays in place.

Nothing is lost: the newer bytes stay on disk and in Git. A bound
input is only compared before the first write (`cli@v1` PK-CLI-035),
and this file has no change of its own to re-check it.

## Return to implementation track

Stated in contract terms only. None of these items blocks the phase.

1. Cycle section 10, documentation: the dev note's list of migration
   burdens and the reference page's list of required supplement
   members shall also name:
   - a decision-record title longer than the v1 title allows (state
     `title`, and `summary` where needed, in the supplement);
   - a derived v1 name that is invalid or longer than 80 characters
     (state `name`);
   - a skill version that is not `X.Y.Z` (state `version`).

   The dev note shall name this last case too; the reference page
   already does.
2. `cli@v1` PK-CLI-036 with `--dry-run=client`: a file that Git
   reports as unmerged shall be reported at severity `warning`, and
   the dry run shall still print the analysis. Its message shall not
   call a history file a plan target.
3. Optional: an input bound by the plan whose bytes change after the
   first write, and that the run neither writes nor deletes, may be
   reported in the result, so that a converted item derived from
   older bytes is not reported as plain success.

## Correction note (PK1-P8)

Added on 2026-11-12 under PK1-P8 plan review finding 6 (row 7 of "Owner
decisions missing from the list"). The row of PK-MIG-016, the number
probes, finding F-06, and finding R-02 called a choice of the
integration owner an "owner decision". The product owner has not decided
OD-47 (numbers that RFC 8785 cannot hold) or OD-05 (the code for an
unmerged index entry). Until the owner answers, each is an interim
reading of the integration owner. Only the wording was corrected;
nothing else in this record was changed.

Second note, added on 2026-11-12 under finding V1-11 of the PK1-P8
verification round 1. The header of this report says "the integration
owner's decisions given for this round" (F-01, F-06, and the others
named there). They are interim readings of the integration owner,
recorded for the product owner (OD-05, OD-11, OD-47); none is a
decision of the product owner. The verifier's text is unchanged.
