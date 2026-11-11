# PK1-P1/P2 — implementation verification 2

Cycle standard §8 and §9, repeated verification (last round). Independent
verifier: Claude Opus 5.5 (`claude-opus-5-5`). The verifier wrote neither
the code nor the tests. Branch `feat/pk1-p2-cli` at `d997ff79`, which
merges the corrections of `b3971a78` ("Verification round 1 — closure
items" in `implementation-log.md`). Nothing was fixed or committed.

Baseline and interim readings: as in `verification-1.md`.

## Verdict

**Not accepted yet. No blocking finding remains; two major findings
must be closed.** All four blocking and major findings of round 1 are
closed for the reproductions and for the variants tried below:

- link containment;
- fail-closed Git state;
- hostile JSON, YAML, and TOML values;
- control characters in text output.

Two major defects remain, and both were found while trying to break the
fixes:

- R-01: a link that appears while the confirmation prompt waits is still
  written through.
- R-02: a file name or an argument that is not valid UTF-8 crashes every
  command. One committed file name is enough to disable the CLI for a
  repository.

The rest are minor findings and owner decisions.

## What was run

| Check | Result |
|---|---|
| `uv run pytest -q` | 368 passed |
| `uv run pytest tests/acceptance -q` (once) | 979 passed, 0 skipped, 350 s |
| `uv run python tools/generate.py --check`; `uv run ruff check src tools` | clean |
| Every reproduction of F-01 to F-12 of round 1 | results per finding below |
| Variants: link chains, relative and absolute links, an intermediate directory link in the content-directory value, a content directory linked inside the repository, links inside a Skill, file links inside and outside the content directory, links swapped in at the prompt, nested repositories (directory and gitfile `.git`), mixed-case and Unicode look-alike content directories | see R-01; all others conform |
| Git failing: corrupt index, fake `git` that exits 0 with empty or non-porcelain status output | corrupt index fails closed; the fake cases are an observation |
| Hostile values: JSON (integers over 4000 digits, `±1e999`, `1e-999`, `NaN`, unpaired surrogates in values and keys, `\u0000`, 5000-digit fractions and exponents); YAML (`"\ud800"`, 5000-digit integers, `.inf`, `.nan`, `!!binary`, `1e999`); TOML (5000-deep arrays and inline tables in project and operator files, surrogates, out-of-range integers, `inf`, NUL) | one bounded diagnostic per file, or a schema or unknown-key diagnostic; no crash |
| Control characters (ESC, CSI U+009B, BEL) in titles, summaries, sections, rules, file names, Document file names, and in 24 argument positions (unknown command, `--help` of an unknown command, option names and values, `-o`, `-l`, `-n`, `--cursor`, `--root`, `--config`, `-f`, `--section`, `PROCESSKIT_` names, `--log-level`) across text, `-o wide`, `-o name`, plans, and diagnostics | no raw control character; shown as `\xNN` |
| Non-UTF-8 bytes in arguments and in repository file names | R-02 |
| Regression: envelope, revision, file-change, and data schemas for 12 commands; `-o yaml` equals `-o json`; written JSON equals the `json.dumps` reference; registry 90 concepts; selector rejections and offsets; committed-target refusal; dry-run modes | unchanged and conforming |



## Counts

Rows of `traceability.md` in scope for this cycle: 238.

| Classification | Round 1 | Round 2 |
|---|---|---|
| satisfied | 215 | 227 |
| partially satisfied | 21 | 8 |
| not satisfied | 0 | 0 |
| not applicable | 0 | 0 |
| unverifiable | 0 | 0 |
| specification inconsistency | 2 | 3 |
| **Total** | 238 | 238 |

Re-classification of the 21 rows that were partially satisfied in round
1:

| ID | Round 2 | Basis |
|---|---|---|
| PK-STORE-013 | partially satisfied | Committed links, link chains, Skill-internal links, and file links outside the content directory are rejected on read and write. Containment is not re-checked after confirmation: R-01. |
| PK-STORE-055 | satisfied | Containment is checked after resolving links on every component of every planned target and directory. |
| PK-STORE-042 | satisfied | A content directory that resolves into `.git`, `.processkit`, or outside the working copy is rejected, including through an intermediate link. `.GIT` and `.Processkit` are rejected. |
| PK-STORE-001 | satisfied | Content directory resolved inside one working copy. Targets in a nested repository are refused (directory or gitfile `.git`). |
| PK-SEC-001 | satisfied | Committed content no longer decides write destinations. Control characters from content are neutralized. |
| PK-STORE-056 | satisfied | `GitError` makes every existing target fail. Corrupt-index reproduction: exit 4, file unchanged. |
| PK-CLI-036 | satisfied | As PK-STORE-056. |
| PK-STORE-041 | satisfied | An unknown Git state marks items and revision `uncommitted: true`. |
| PK-STORE-062 | specification inconsistency | The fail-open part is fixed. For F-08 the reading is kept: the result-wide flag covers all servable items, because one revision object is part of the generation identifier of `mcp-context-serving@v1`. `revision.schema.json` says "any served item". Both readings are defensible; the owner decides. |
| PK-SEC-004 | partially satisfied | Hostile values are bounded. A non-UTF-8 file name in a declared location or a Document source gives `cli.internal-error` for every command: R-02. |
| PK-SEC-021 | satisfied | One `security.malformed-input` per file with format, line, and column. |
| PK-SEC-022 | satisfied | Message names the format. Line and column are given for non-finite literals and large numbers, and are absent only for unpaired surrogates (position not known after decoding). |
| PK-STORE-049 | satisfied | `format` reads with the same scanner and never writes a value that does not read back. |
| PK-STORE-050 | satisfied | As PK-STORE-049. |
| PK-OUT-001 | partially satisfied | The internal-error envelope keeps root and revision. An unknown command given as non-UTF-8 bytes ends in a Python traceback with no envelope: R-02. |
| PK-CLI-027 | partially satisfied | Invalid input in arguments or file names gives exit 5 (internal) instead of a usage or validation code, or exit 1 from an uncaught exception: R-02. |
| PK-CLI-026 | satisfied | 24 argument positions, content fields, file names, `-o wide`, `-o name`, plans: no raw control characters. |
| PK-CLI-012 | partially satisfied | `create` and `apply` bind `processkit.toml` and the files read for validation. `format` still does not bind `processkit.toml`. `apply` puts absolute paths of `-f` sources outside the repository into `plan.inputs`, against the plan schema's "Repository-relative path": R-03. |
| PK-CLI-013 | partially satisfied | Stale `processkit.toml` is detected for `create` at the prompt (exit 4, `cli.plan-stale`), but not for `format`. A target's parent directory replaced by a link at the prompt is not detected: R-01, R-03. |
| PK-CLI-033 | satisfied | Pty hang-up at the prompt: exit 4, `cli.confirmation-declined`. |
| PK-OUT-005 | partially satisfied | `sourceCommit` is still the placeholder. The deferral to PK1-P8 is proposed in the dev note but not yet authorized by the owner. |

## Requirements not satisfied

| ID | Classification | Evidence | Required closure |
|---|---|---|---|
| PK-STORE-013 | partially satisfied | R-01: a link created on a target's parent directory while the prompt waits is written through. | implementation correction + tests |
| PK-CLI-013 | partially satisfied | R-01. `format` does not bind `processkit.toml`: R-03. | implementation correction + tests |
| PK-CLI-012 | partially satisfied | R-03: `format` binds no configuration. `apply` binds sources by absolute path outside the repository. | implementation correction, or specification clarification of `plan.inputs[].path` |
| PK-SEC-004 | partially satisfied | R-02: one non-UTF-8 file name disables every command. | implementation correction + tests |
| PK-CLI-027 | partially satisfied | R-02: exit 5 or an uncaught exception for invalid input. | implementation correction + tests |
| PK-OUT-001 | partially satisfied | R-02: traceback with no envelope. | implementation correction + tests |
| PK-CLI-055 | partially satisfied | R-02: an unknown command in non-UTF-8 bytes is not `cli.unknown-command`. | implementation correction + tests |
| PK-OUT-005 | partially satisfied | Placeholder `sourceCommit`. Deferral proposed, not authorized. | authorized deferral to PK1-P8 (owner) |
| PK-PROC-012 | specification inconsistency | IL1-04: implemented as "any state of the process". | owner decision + `content-kinds@v2` |
| PK-CONT-021 | specification inconsistency | D-06: the rule is skipped for amending Standards. | owner decision + specification change |
| PK-STORE-062 | specification inconsistency | Revision scope: item-set-wide (implementation) against "served item" (schema description). | owner decision; record it, and change the specification if needed |

## Findings

Setup as in round 1 (`pk` is `uv run --project /workspace python -m
processkit`; each repository is initialized and committed).

### R-01 (major) — a link created at the prompt is written through

Contract: `repository-storage@v1` PK-STORE-013, `paths.rejected` ("a plan
target that is a symbolic link (processkit never writes through a
link)"). `cli@v1` PK-CLI-013 ("If any bound input or any target path of a
plan changed after the plan was created, then ... refuse") and PK-CLI-035
(the check runs "after confirmation and immediately before the first
write").

Reproduction: a committed Standard `a`. A directory `D` holds two drafts:
`a.json` (Standard `a` with a changed title) and `newp.json` (a
ProcessSpecification `newp`). `context/processes` does not exist.

```sh
pk apply -f D -o json        # on a terminal; the plan replaces a file, so
                              # the command asks "Apply this plan? [y/N]"
# while the prompt waits, from another process:
ln -s "$T/outside" context/processes
# answer: y
```

Observed: exit 0, outcome `succeeded`, `changes` lists
`context/processes/newp.json`, and the file exists in `$T/outside`. The
same happens when an existing tracked location directory is swapped for
a link, for example by checking out another branch in a second terminal.
The containment walk runs only before confirmation. After confirmation,
the input digests are re-read through the link and the new target still
"does not exist". The committed-target check skips `create` targets.

Expected: the containment check of every target and planned directory
runs again after confirmation, together with the staleness check. A
target whose path now passes a link is refused (`storage.symlink-escape`
or `cli.plan-stale`) and nothing is written.

### R-02 (major) — non-UTF-8 file names and arguments crash every command

Contract: `security@v1` PK-SEC-004 ("If ... input is malformed, then
processkit shall fail with a bounded diagnostic"). `cli@v1` PK-CLI-027 (5
only for a processkit defect), PK-OUT-001 (exactly one envelope), and
PK-CLI-055 (`cli.unknown-command` as a usage error).
`repository-storage@v1` `paths.applies_to` covers "every file found in a
declared location".

Reproduction 1 (content):

```sh
pk create std t --yes && git add -A && git commit -qm t
cp context/standards/t.json "context/standards/$(printf 'x\377').json"
pk validate -o json; pk get standards; pk get std t; pk format --dry-run
pk create std n --dry-run; pk describe std t
```

Observed: every command exits 5 with `cli.internal-error
(UnicodeEncodeError)`. A Document source that matches `docs/<\377>.md`
has the same effect on `get documents`. One committed file name disables
the CLI for the repository.

Reproduction 2 (arguments): `pk get std "$(printf 'a\377b')" -o json`
and the same byte string as TYPE, as `create` NAME, as an `explain`
TYPE, as a `-f` path, and as a `-n` value. All exit 5 with
`cli.internal-error`. `pk "$(printf '\377')"` ends with a Python
traceback (`UnicodeEncodeError` in `diagnostics._size`), exit code 1,
and nothing on standard output.

Expected: a file name that is not valid UTF-8 is a per-file validation
diagnostic, and the file is not read. The other items stay served. An
argument that is not valid UTF-8 is a usage error (`cli.unknown-command`
for the first operand, otherwise `cli.invalid-option-value` or the code
of the argument's position), with one envelope and an exit code from
PK-CLI-028.

### R-03 (minor) — plan inputs: `format` and absolute source paths

- `pk format --dry-run -o json` binds only the item files. Its plan is
  computed from the content directory in `processkit.toml`, which is not
  bound. Change `processkit.toml` while the prompt of `format` waits:
  the result is exit 0, and the plan is applied without `cli.plan-stale`
  (PK-CLI-012, PK-CLI-013).
- `pk apply -f "$T/drafts" --dry-run -o json` lists the drafts by
  absolute path in `plan.inputs`. `plan.schema.json` describes
  `inputs[].path` as "Repository-relative path with '/' separators". The
  envelope is structurally valid. Either bind sources outside the
  repository in another member, or have the owner extend the schema
  description.

### R-04 (minor) — code reading for targets in a nested repository

A target inside a nested repository gives `storage.undeclared-path` with
category `validation`. The `repository-storage@v1` errors table fixes
the category of `storage.undeclared-path` as `usage`, and no code exists
for this case. The behaviour (refusal, nothing written) is right. The
code and category override is an implementer reading, not yet recorded
for the owner. Closure: record it as an interim reading with a proposed
specification change (for example a code for nested-repository
targets).

### R-05 (minor) — owner-facing record of open readings is incomplete

`plan-amendments.md` ("Interim readings pending owner decision") lists
only E-01, E-02, and N-03. The specification inconsistencies of this
cycle are recorded elsewhere, with the reading used and a proposed
change:

- PK-PROC-012 (IL1-04), in `integration-loop-1.md` and the
  implementation log;
- PK-CONT-021 (D-06), in the implementation log table;
- the revision scope of PK-STORE-062, in the implementation log;
- the R-04 code choice, in the implementation log;
- the `sourceCommit` deferral, in the PK1-P2 dev note.

None of them is in the owner-facing table or in the dev note section
"Decisions on the essential ambiguities". So the two round-1
inconsistencies are recorded with interim readings, but not where the
owner decides. Closure: add these five items to the interim-readings
table, each with its proposed specification change or deferral, and
obtain the owner's decisions.

### R-06 (minor) — roadmap evidence link

`roadmap.yaml` PK1-P1 and PK1-P2 still have no `devNote`. The
implementation log assigns this to the integration owner. It is a cycle
standard §10 item.

### Closed findings of round 1

| Round 1 | Status | Verified by |
|---|---|---|
| F-01 (blocking) | closed | The three reproductions are refused: `storage.symlink-escape` (exit 1) and `storage.invalid-content-directory` (exit 2). Nothing is written outside or under `.git`. Variants also refused: chains, intermediate link, inside-repository link, Skill subdirectory link, file link outside the content directory. Allowed: a file link inside the content directory, which is read but never written through. Remaining race: R-01. |
| F-02 (major) | closed | Corrupt index: exit 4, `storage.target-not-committed`, file unchanged; `revision.uncommitted` and the item status are true. |
| F-03 (major) | closed | All values listed in "What was run" are bounded. `format` cannot write them. Remaining class: R-02. |
| F-04 (major) | closed | No raw control character in any text path tried. |
| F-05 | closed | "not syntactically valid JSON", with line and column. |
| F-06 | closed | Refused (code reading: R-04). |
| F-07 | partly closed | `create` and `apply`: closed. `format`: R-03. |
| F-08 | open as specification inconsistency | PK-STORE-062 row. |
| F-09 | closed | `.GIT`, `.Processkit`, `.git/`, `ctx/../.git` rejected. |
| F-10 | closed | Hang-up gives exit 4, `cli.confirmation-declined`. |
| F-11 | open | Deferral proposed, not authorized. |
| F-12 | mostly closed | Dev notes, README banner, nested content-directory test, inspections, and requirement markers are done. The roadmap link is open (R-06). |

### Observations (no finding)

- The committed-target check relies on `git status` listing a dirty path.
  A `git` that exits 0 with empty or malformed output (simulated with a
  wrapper) passes the check. Real Git does not do this, and the
  specification's `equivalent_check` has the same dependency. Checking
  that the porcelain output parses would make it robust.
- `format` refuses the whole plan when one target is a file link inside
  the content directory. This is allowed ("never writes through a link")
  but coarse.
- Deep TOML nesting is reported as `security.malformed-input`, not as a
  limit. Configuration files have only the fixed size limit, so this
  conforms.

## Return to implementation track

Contract terms only.

1. **Containment after confirmation (major).** PK-STORE-013,
   `paths.rejected`, PK-CLI-013, PK-CLI-035.
   - Immediately before the first write, after confirmation, repeat the
     check that no component of any target path or planned directory is
     a link or a nested repository.
   - Writes must not follow a link that appeared after planning.
   - Observable check: with a plan that needs confirmation and a
     `create` target in a location directory that does not yet exist,
     create that directory as a link to an outside directory while the
     prompt waits, then confirm. The command refuses and nothing exists
     outside the repository.
2. **Non-UTF-8 names and arguments (major).** PK-SEC-004, PK-CLI-027,
   PK-CLI-028, PK-OUT-001, PK-CLI-055, `paths.applies_to`.
   - A file in a declared location, or matched by a Document source,
     whose name is not valid UTF-8 gets one validation diagnostic and is
     not read. Every other item stays usable, and every command still
     writes one envelope.
   - An argument or option value that is not valid UTF-8 is a usage
     error with one envelope: `cli.unknown-command` as the first
     operand, otherwise the code of its position.
   - No command exits 5 or ends without an envelope because of such
     input.
3. **Plan binding for `format` (minor).** PK-CLI-012, PK-CLI-013.
   - `format` binds `processkit.toml`; a change between plan and write
     is `cli.plan-stale`.
   - `plan.inputs[].path` is repository-relative, or the owner records
     how sources outside the repository are bound.
4. **Owner-facing record (minor).** Add to the interim-readings table,
   each with a proposed specification change or deferral:
   - PK-PROC-012 (IL1-04);
   - PK-CONT-021 (D-06);
   - PK-STORE-062 revision scope;
   - the nested-repository code and category (R-04);
   - the `sourceCommit` deferral.

   Obtain the owner's decisions, add the roadmap `devNote` links for
   PK1-P1 and PK1-P2, and record the authorized deferral of PK-OUT-005
   to PK1-P8.

Affected acceptance and unit areas must be re-run after correction.
Under cycle standard §9 a gap report without closure is not completion.
Because this was the last verification round, closing items 1 and 2
needs either a further targeted re-check of those two items, or the
owner's explicit acceptance of the risk with a recorded follow-up.
