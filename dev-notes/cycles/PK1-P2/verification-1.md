# PK1-P1/P2 — implementation verification 1

Cycle standard §8. Independent verifier: Claude Opus 5.5
(`claude-opus-5-5`), without the author's reasoning; neither the code nor
the tests were written by the verifier. Branch `feat/pk1-p2-cli` at
`5f6f883b`. Nothing was fixed or committed.

Baseline: the frozen `ontology@v1`, `repository-storage@v1`,
`content-kinds@v1`, `cli@v1`, the CLI-applicable parts of `security@v1`,
`docs/v1/architecture.md` (PK-ARCH-*), `docs/v1/verification-and-release.md`
(PK-TEST-*), roadmap PK1-P1 and PK1-P2, and the interim readings E-01,
E-02, N-03 and accepted findings of `plan-amendments.md`.

## Verdict

**Not accepted — return to the implementation track.** One blocking and
three major findings. The writing commands follow symbolic links in
directories and write outside the repository, including into `.git/`
(F-01). The committed-target check fails open when Git cannot report
status (F-02). Some syntactically valid JSON values crash or corrupt
(F-03). Text output passes terminal control sequences from content
through (F-04). Everything else that was checked conforms. This includes
the registry, the envelopes, the selector grammar, exit codes, limits,
redaction, the dry-run modes, confirmation, and the architecture rules.

## What was run

| Check | Result |
|---|---|
| `uv run pytest -q` | 355 passed |
| `uv run pytest tests/acceptance -q` (once) | 979 passed, 0 skipped, 338 s |
| `uv run python tools/generate.py --check` | exit 0, no drift |
| `uv run ruff check src tools` | clean |
| Packaged schemas against `spec/*/v1/schemas` (by `$id`, parsed JSON) | all 48 identical |
| Packaged templates against `spec/content-kinds/v1/examples/*template*` | all 6 byte-identical |
| `api-resources -o json` against `ontology@v1` `inventory` | 90 concepts; class, side, and parent of every concept equal; 8 relation types |
| Every envelope produced in the probes against `result-envelope.schema.json`, `revision.schema.json`, `file-change.schema.json`, and the `data` schema of `version`, `config view`, `get`, `describe`, `api-resources` | all valid |
| `-o yaml` parsed against `-o json` for 11 commands | equal |
| Log records of a file sink against `log-record.schema.json` | valid |
| Diagnostic catalog against the `errors` tables of the five specifications | every in-scope code present with its category; later-phase codes absent by design |
| Architecture: imports of `src/processkit/core` | only `json`, `re`, `hashlib`, `unicodedata`, `tomllib`, `yaml`, `jsonschema`, `referencing`, `datetime` (parsing only), `urllib.parse`; no I/O, process, clock, or adapter import; `subprocess` only in `adapters/git_cli.py` |
| Hand probes in temporary Git repositories with `uv run python -m processkit` | about 250 invocations; findings below |

## Counts

Rows of `traceability.md` in scope for this cycle (whole or part): 238.

| Classification | Requirements |
|---|---|
| satisfied | 215 |
| partially satisfied | 21 |
| not satisfied | 0 |
| not applicable | 0 |
| unverifiable | 0 |
| specification inconsistency | 2 |
| **Total** | **238** |

The 28 deferred and 2 not-applicable rows were not classified. Their
rationale in `traceability.md` and the hand-off in `plan-amendments.md`
were checked and stand.

Evidence basis for the 215 satisfied rows: each one has at least one
acceptance test or unit test that names it, and the acceptance suite
passes. The exceptions are PK-CLI-041, PK-MODEL-030, PK-MODEL-050,
PK-MODEL-051, PK-MODEL-052, PK-MODEL-058, PK-MODEL-066, and PK-STD-004.
They were verified by inspection or by an unmarked unit test, listed
under "Component-only requirements". For the security-critical,
write-discipline, determinism, envelope, selector, exit-code, and
registry rows, the verifier also ran its own CLI probes, listed in "What
was run" and in the findings.

## Requirements not satisfied

| ID | Classification | Evidence | Required closure |
|---|---|---|---|
| PK-STORE-013 | partially satisfied | File links in locations are rejected (`storage.symlink-escape`), FIFOs (`storage.special-file`), traversal in names (`storage.path-traversal`), case collisions. A link on a *directory* of the write or read path is followed: F-01. | implementation correction + tests |
| PK-STORE-055 | partially satisfied | Lexical normalization and containment hold for names and `-f`. Containment is not checked after resolving directory links: F-01. | implementation correction + tests |
| PK-STORE-042 | partially satisfied | Every literal rejection works. A content directory that is a link into `.git/` is accepted and written into: F-01. `.GIT` is accepted, which is `.git` on case-insensitive macOS targets: F-09. | implementation correction + tests |
| PK-STORE-001 | partially satisfied | A content directory linked outside the working copy is read and written: F-01. `create` writes into a nested repository below a declared location: F-06. | implementation correction + tests |
| PK-SEC-001 | partially satisfied | Repository content (a committed link) decides where processkit writes: F-01. Content injects terminal control sequences into output: F-04. | implementation correction + tests |
| PK-STORE-056 | partially satisfied | Correct when `git status` succeeds. Fail-open when it fails: F-02. | implementation correction + tests |
| PK-CLI-036 | partially satisfied | As PK-STORE-056: F-02. | implementation correction + tests |
| PK-STORE-041 | partially satisfied | With an unreadable index, results are attributed as committed: F-02. | implementation correction |
| PK-STORE-062 | partially satisfied | F-02. Also `revision.uncommitted` is true for `get` of an unchanged item when any other item changed: F-08. | implementation correction, or specification clarification for F-08 |
| PK-SEC-004 | partially satisfied | Size, depth, collection, and string limits and malformed syntax give bounded diagnostics. A JSON integer of more than 4300 digits gives `cli.internal-error` for every command that loads the item set: F-03. | implementation correction + tests |
| PK-SEC-021 | partially satisfied | As PK-SEC-004: F-03. | implementation correction + tests |
| PK-SEC-022 | partially satisfied | For `NaN`/`Infinity`/out-of-range literals, the message reads "not syntactically valid ?." and has no line and column, although both are known: F-05. | implementation correction |
| PK-STORE-049 | partially satisfied | Serialization equals the `json.dumps` reference for every written file. `format` writes `Infinity` for `1e999` and crashes on a `\ud800` escape: F-03. | implementation correction + tests |
| PK-STORE-050 | partially satisfied | CRLF, YAML front matter, body, trailing LF, and idempotence verified. It rewrites a parsable file into one it rejects: F-03. | implementation correction + tests |
| PK-OUT-001 | partially satisfied | A valid item with a lone-surrogate escape makes `get` exit with a Python traceback and no envelope: F-03. The internal-error envelope reports `root` and `revision` null after a root was selected: F-03. | implementation correction + tests |
| PK-CLI-027 | partially satisfied | The uncaught exception of F-03 exits 1 (validation) instead of 5 (internal). | implementation correction + tests |
| PK-CLI-026 | partially satisfied | Escape sequences from content and arguments reach standard output and standard error with `--no-color`, `NO_COLOR`, and a non-terminal stdout: F-04. | implementation correction + tests |
| PK-CLI-012 | partially satisfied | The plan binds root, operation, release, and target digests. It does not bind the `apply -f` documents or `processkit.toml`, which the target paths and validation were computed from: F-07. | implementation correction + tests |
| PK-CLI-013 | partially satisfied | Follows from PK-CLI-012: a change of `processkit.toml` between plan and write is not detected: F-07. | implementation correction + tests |
| PK-CLI-033 | partially satisfied | `y`/`yes` in any case, other answers, and Ctrl-D were verified. A terminal hang-up while waiting gives `cli.internal-error` (exit 5) instead of a refusal: F-10. | implementation correction |
| PK-OUT-005 | partially satisfied | `sourceCommit` is forty zeros in an unstamped tree. This is the recorded interim F-18 value: F-11. | authorized deferral to PK1-P8 (record in roadmap or cycle record), or implementation correction |
| PK-PROC-012 | specification inconsistency | IL1-04: the implementation follows the numbered requirement, "any state of the process". `interfaces.yaml` `gates[].evidence[]`, `errors` `process-unknown-artifact`, and the schema description say "the transition's from state". The owner decision is still open. | specification change (`content-kinds@v2`) and owner confirmation |
| PK-CONT-021 | specification inconsistency | D-06: an amending Standard (PK-STD-006) may contain only `overrides`, so it cannot declare the applicability that PK-CONT-021 requires. The implementation skips the rule. | specification change and owner confirmation |

## Findings

Reproductions use a fresh temporary directory `$T` and the alias
`pk='uv run --project /workspace python -m processkit'`. Every repository
is set up as:

```sh
mkdir -p "$T/r" && cd "$T/r" && git init -q && git commit -q --allow-empty -m a
pk init --yes && git add -A && git commit -qm init
```

### F-01 (blocking) — writes and reads follow directory links out of the root

Contract: `repository-storage@v1` PK-STORE-013 and PK-STORE-055 require
rejecting a path that "escapes through a symlink". In `interfaces.yaml`,
`paths.rejected` names "a symbolic link whose target resolves outside the
root" and "a plan target that is a symbolic link (processkit never writes
through a link)". `paths.roots` makes the content directory the root of
item paths. PK-STORE-042 rejects a content directory that "resolves into
`.git/`". PK-STORE-001 requires one working copy. `security@v1` PK-SEC-001
treats content as untrusted.

Reproduction 1 (location directory is a committed link):

```sh
mkdir "$T/outside"; ln -s "$T/outside" context/processes
git add -A && git commit -qm link
pk create proc pwn --yes -o json      # exit 0, outcome succeeded
ls "$T/outside"                        # pwn.json
```

Reproduction 2 (content directory is a link into `.git`):

```sh
rmdir context; printf 'schema-version = 1\n\n[content]\ndirectory = "ctx"\n' \
  > processkit.toml; ln -s .git ctx; git add -A; git commit -qm b
pk create standard inside-git --yes    # exit 0
ls .git/standards                      # inside-git.json
```

Reproduction 3 (content directory is a link outside the repository):
`rmdir context; ln -s "$T/out3" context`, commit. Then `pk create
standard x --yes` and `pk create skill y --yes` write into `$T/out3`.
`pk get standards` and `pk validate` serve and validate the outside
items as valid, with no diagnostic.

Observed: exit 0, files created outside the repository root, and in
reproduction 2 inside the Git directory. A link on a Skill directory
(`context/skills/<name>` to an outside directory) is also used as the
write target of `create skill <name>`. On read, a linked location or
Skill directory is silently skipped, without the `storage.symlink-escape`
that `paths.rejected` requires.

Expected: `storage.symlink-escape` for every plan target whose resolved
parent directory leaves the content directory (or the repository root
for root-level files), and nothing written. `storage.invalid-content-directory`
when the content directory resolves into `.git/`, `.processkit/`, or
outside the working copy. A linked directory in a declared location is
reported, not entered.

Why blocking: a repository author can make any reviewer's `processkit
create`/`apply`/`format` write files outside the repository, including
into `.git/` (hooks directory), without any warning. The write pipeline
checks `lstat` of the final path component only. The loader does not
resolve the content directory or location directories.

### F-02 (major) — committed-target check fails open when `git status` fails

Contract: PK-STORE-056 ("No option shall bypass this check"),
PK-CLI-036, PK-STORE-041, PK-STORE-062.

Reproduction:

```sh
pk create std ok --yes && git add -A && git commit -qm s
sed -i 's/"Example standard"/"MY UNCOMMITTED WORK"/' context/standards/ok.json
pk format --dry-run=server   # exit 4, storage.target-not-committed (ok)
echo garbage > .git/index    # git status exits 128; rev-parse works
pk create std ok --yes -o json        # exit 0, outcome succeeded
grep -c 'MY UNCOMMITTED' context/standards/ok.json   # 0: work lost
```

Observed: when `git status` fails (corrupt index, the adapter's 60-second
timeout on a large tree, or any other non-zero exit), the Git adapter
returns an empty status. Every target then counts as committed, the
uncommitted file is replaced, and `revision.uncommitted` is false.

Expected: an unknown Git state is not "clean". The command fails as an
environment failure, or reports `storage.target-not-committed`, writes no
file, and never reports `uncommitted: false` for an unknown state.

### F-03 (major) — JSON values without a round trip crash or corrupt

Contract: `security@v1` PK-SEC-004 and PK-SEC-021 (bounded diagnostic for
malformed input). `cli@v1` PK-OUT-001 (exactly one envelope) and PK-CLI-027
(5 for an internal error). `repository-storage@v1` PK-STORE-049
(`serialization_written_by_processkit`: numbers are "the shortest decimal
form that reads back as the same IEEE 754 double"; non-ASCII as UTF-8)
and PK-STORE-050.

Reproductions, each a committed JSON item in `context/standards/`:

1. A member `"x": 1` followed by 5000 zeros (any item, any kind; YAML
   front matter too). `pk get standards` and `pk validate` exit 5 with
   `cli.internal-error (ValueError)`. Every command that loads the item
   set fails. One committed file disables the CLI for the repository.
2. A valid Standard whose `spec.title` is `"a\ud800b"` (a JSON escape,
   accepted as valid). `pk get standards`, `pk get standards -o json`,
   and `pk get standard sur -o yaml` end with a Python traceback
   (`UnicodeEncodeError`) on standard error, exit code 1, and nothing on
   standard output. `pk format --yes -o json` gives `cli.internal-error`.
   Its envelope has `root` and `revision` null although a root was
   selected (the schema allows null only "when the command selected no
   repository root").
3. A Standard with `"x": 1e999` in `spec` (syntactically valid JSON).
   `pk format --yes` exits 0 and writes `"x": Infinity`. The next
   `pk validate` reports `security.malformed-input` for that file, so
   `format` turned a parsable file into one processkit rejects.

Expected: each case gives one bounded validation diagnostic on that file
(for example `security.malformed-input` or `security.limit-exceeded`).
Other items stay served. No command ends without an envelope, and
`format` never writes a value that does not read back.

### F-04 (major) — terminal control sequences pass through to output

Contract: `cli@v1` PK-CLI-026: plain output "without color or other
terminal control sequences" when stdout is not a terminal, `NO_COLOR` is
set, or `--no-color` is given. `security@v1` PK-SEC-001.

Reproduction: a valid Standard whose `spec.title` is
`"Evil \u001b[2J\u001b]0;pwn\u0007 title"`. Run
`pk get standards --no-color | od -c`. The output contains
`033 [ 2 J 033 ] 0 ; p w n \a`. `pk create standard "$(printf
'a\033[31mRED')" --dry-run 2>&1 | od -c` shows the raw escape in the
`content-kinds.invalid-name` diagnostic on standard error.

Expected: text output and text diagnostics neutralize C0/C1 control
characters (other than LF, and TAB where the layout allows it) from
content, names, and arguments, at least in the three plain-output
conditions. JSON and YAML output keep escaping as they do now.

### F-05 (minor) — malformed-input message without format, line, column

`{"a":NaN}` or `{"a":Infinity}` in an item file gives
`security.malformed-input` with the message "The input is not
syntactically valid ?." and evidence `{"format": "json"}` only. The
`format` placeholder is not filled, and line and column are missing
although they are known (PK-SEC-022: "name ... the line and column where
known"). Expected: "valid JSON" with line and column, as for other syntax
errors.

### F-06 (minor) — `create` writes into a nested repository

With `context/skills/nested/.git` present (a nested repository inside a
declared location), `pk create skill nested --yes` writes `skill.json`
and `SKILL.md` there and exits 0. Afterwards `pk get skills` does not
list it, because PK-STORE-044 stops reads below nested repositories.
PK-STORE-001 says nested repositories are independent roots and "shall
not absorb them". Expected: the plan rejects targets inside a nested
repository or submodule, with a diagnostic.

### F-07 (minor) — plans do not bind every input

`pk apply -f D --dry-run -o json` lists only the target path in
`plan.inputs`. `pk create std q --dry-run -o json` does the same.
Neither binds `processkit.toml`, from which the content directory and so
the target path were computed. `apply` also does not bind the `-f`
document or the repository items it was validated against. PK-CLI-012
requires the digest of "every input the plan was computed from".
PK-CLI-013 requires a refusal when any bound input changed. Expected:
`processkit.toml`, every `-f` source document, and every item read for
validation are bound, and the staleness check covers them.

### F-08 (minor) — `revision.uncommitted` covers the whole item set

Change `context/standards/a.json` (uncommitted), leave `b.json`
committed, and run `pk get std b -o json`. The result shows
`revision.uncommitted: true`, while `data.status.uncommitted` of `b` is
false. `revision.schema.json` defines the flag as "true when any *served*
item is uncommitted". `get TYPE NAME` serves one item. Either restrict
the flag to the served items, or have the owner clarify that the
generation-wide value is meant (it also feeds the generation identifier
used in P3).

### F-09 (minor) — `.GIT` accepted as content directory

`directory = ".GIT"` is accepted. On the case-insensitive filesystems of
the macOS release targets it is `.git` (PK-STORE-042, and PK-STORE-055
compares paths after case folding). Expected: compare the
`.git`/`.processkit` check after NFC and case folding.

### F-10 (minor) — hang-up at the confirmation prompt is an internal error

Run `pk format` on a pty whose plan needs confirmation, then close the
pty master while the prompt waits. The result is `cli.internal-error
(OSError)`, exit 5. PK-CLI-033: "Any other answer, or end of input, shall
refuse the plan with `cli.confirmation-declined`". Ctrl-D is handled
correctly. Expected: a read error on standard input at the prompt refuses
the plan (exit 4).

### F-11 (minor) — placeholder source commit

`pk version -o json` in this Git working tree reports `sourceCommit`
`0000000000000000000000000000000000000000` (PK-OUT-005). This is the
interim value F-18, recorded in the PK1-P2 dev note "to remove before
PK1-P8". It needs an authorized deferral entry or a stamped value.

### F-12 (minor) — documentation and evidence gaps

1. `roadmap.yaml` PK1-P1 and PK1-P2 have no `devNote` evidence link
   (PK1-P0 has one). This is cycle standard §10, "roadmap evidence links
   are updated".
2. `dev-notes/PK1-P2-cli-authoring-and-validation.md` names the branch
   `feat/pk1-p2-cli-impl`. It says the work is "awaiting the integration
   owner's acceptance run", which is out of date after integration loop
   1.
3. `README.md` still says at the top that the v1 specification "is
   proposed for review" and "describes planned behavior". The specs are
   frozen, and the section "v1 command-line interface (pre-release)"
   describes implemented behaviour. Every example in that section was
   run and behaves as documented.
4. No unit test covers a content directory inside a nested repository
   (PK-STORE-044, first clause). The implementation log says so. The
   verifier's probe shows the behaviour is correct (exit 2,
   `storage.invalid-content-directory`).
5. The inspections of PK-MODEL-050 (no setting or field hides items) and
   PK-MODEL-030 (Dublin Core and PROV names) are not recorded under
   `tests/` as `traceability.md` says. The verifier's inspection found no
   hiding setting or field.

### Observations (no finding)

- `init` on a `.gitignore` without a final LF adds one LF before the
  block. The bytes outside the block are preserved apart from the
  terminating LF of the last line. This is unavoidable when the block is
  appended (PK-CLI-015, PK-CLI-037).
- Text diagnostics are followed by a JSON log record of the same warning
  on standard error. This is allowed (PK-OUT-003), but noisy.
- `storage.case-collision` for a plan target is reported only for the
  target, not for the colliding repository file (`paths.rejected`
  `reported_for: every colliding path`).
- The Git adapter passes the caller's `GIT_DIR`/`GIT_WORK_TREE` through
  to Git. When processkit runs inside a Git hook, it may read another
  repository's state.

## Component-only requirements (DEFERRED lists)

Every "component" row of `tests/acceptance/DEFERRED-part1.md` and
`DEFERRED-part2.md` has a unit test or can be checked by inspection:

| Requirement | Evidence |
|---|---|
| PK-MODEL-004 | `tests/unit/generator/test_generate.py`; `tools/generate.py --check` clean |
| PK-MODEL-016 | `tests/unit/conformance/` schema fixtures (absent, null, empty, default) |
| PK-MODEL-030, PK-MODEL-031, PK-MODEL-042 | inspection; rationale stands (see F-12.5 for the record) |
| PK-MODEL-043 | unit conformance test: no OntologyExtension in the tree |
| PK-MODEL-051, -052, -058 | `tests/unit/ontology/test_ontology_generator.py` (unknown class, duplicate, missing parent, cycle, unconsumed foundational, inventory incomplete, sorted failures); no `req` marker |
| PK-MODEL-053, -059, -060 | same file: fixtures, coverage, negative fixtures |
| PK-MODEL-020 | `tests/unit/validation/` relation rules |
| PK-STORE-013, -055 (NUL, special files) | `tests/unit/paths/`; NUL also by inspection of `core/paths.py` |
| PK-STORE-020, -058, -059 | `tests/unit/adapters/`, `tests/unit/writes/`; `fs_local.write_atomic` inspected: exclusive create, fsync, mode kept, temp removed in `finally`, no fallback |
| PK-STORE-057 | unit test; verifier probe: read-only directory gives `storage.write-failed`, outcome `partial`, exit 3, `changes` lists the file already written |
| PK-CLI-009, -039 | `tests/unit/repository/`; `core/repository/root.py` compares device IDs |
| PK-CLI-013, -029 | `tests/unit/writes/` by injection; pipeline polls the interrupt before each write |
| PK-CLI-025 | `tests/unit/cli/` registry check |
| PK-CLI-028 | `tests/unit/kernel/` full order |
| PK-CLI-049 (extension kinds) | `tests/unit/cli/`, `tests/unit/validation/` |
| PK-STD-004 | kind table maps Standard to Policy; `tests/unit/cli/test_main.py` (`explain std` gives Policy); verifier probe agrees |
| PK-DEC-003 | `tests/unit/kinds/test_kind_rules.py::test_decision_records` |
| PK-PROC-004, PK-PROD-021, PK-PROC-010, PK-SKILL-003, PK-SKILL-016 | unit conformance tests (no instance file, only `git` started); inspection: no command or option starts or records an instance |

## Documentation and evidence

- Exit codes are documented in `docs/reference/exit-codes.md` (generated
  and drift-checked) and linked from the README (PK-CLI-003). The table
  matches PK-CLI-027 and PK-CLI-028.
- `docs/reference/` (configuration keys, diagnostics, kinds, ontology,
  process example) is generated from `ontology/source/` and in sync.
- The README v1 section matches observed behaviour (all 12 example
  commands run). See F-12.3 for the stale banner.
- `CHANGELOG.md` "Unreleased" describes the v1 core and CLI.
- The dev notes and the implementation log record decisions, deviations
  (port signatures, file placement), readings, D-01 to D-08, and
  validation counts. See F-12.1 and F-12.2.

## Risks for later phases (code quality)

1. P3 (MCP adapter). The operations in `core/operations` return
   `data`/`diagnostics`/`revision`/`generation`, which is reusable. But
   the request objects are built in `cli/main.py`, so the `mcp_mapping`
   of `cli@v1` would be implemented twice. Moving request construction
   and argument validation into the core keeps PK-CLI-001 and PK-CLI-040
   equivalence structural. The internal-error path builds an
   `OperationResult` without root, revision, and changes (F-03). A
   long-running server needs that path to be correct. F-08 also affects
   the generation identifier that P3 caches on.
2. P3 and P4 (snapshots). The Git adapter turns every Git failure into
   "no information" (`None` or an empty status). F-02 shows the effect on
   writes. The same pattern would make P3 cache keys and P4 provenance
   silently wrong. The port should distinguish "clean" from "unknown".
3. P4 (Upstreams port). `Upstreams.missing(names)` only reports absence.
   P4 must resolve inherited items, `status.provenance.origin`, and
   inherited Containers and OntologyExtensions (PK-MODEL-066, -074). The
   port and `open_snapshot` need to widen. This is a recorded deviation.
   Plan it as a port change, not an adapter swap.
4. P5 (AccessPolicy port). `readable(verb, kind, namespace, name)` has no
   principal and no item labels. Role rules with label selectors
   (access-control@v1) need the item, or at least its labels. `find_item`
   and listing are the only call sites, which keeps that change small.
   List cursors are unsigned base64 JSON bound to the access digest. That
   is fine locally; a shared server should confirm that a forged position
   cannot leak.
5. Size. `core/validation/engine.py` (822 lines) holds Container,
   relation, extension, envelope, and Document rules. The P4 override and
   inheritance rules will add to it. Split it before P4.
6. One source of truth holds: packaged schemas equal the frozen ones,
   templates are byte-identical, and registry, catalogs, and reference
   pages come from `ontology/source/` and pass the drift check. The core
   has no I/O imports, and the architecture test enforces both the
   layering and the no-network rule (PK-ARCH-010, -011, -013;
   PK-SEC-005).

## Return to implementation track

Contract terms only. Each item is a closure condition for a repeated
verification.

1. **Link containment on every path (blocking).** `repository-storage@v1`
   PK-STORE-013, PK-STORE-055, `paths.rejected`, `paths.roots`;
   PK-STORE-042; PK-STORE-001; `security@v1` PK-SEC-001.
   - The resolved path of every plan target (create, replace) and of its
     parent directories must lie inside the content directory (item
     files) or the repository root (`processkit.toml`, `.gitignore`).
     Otherwise the command reports `storage.symlink-escape` and writes no
     file.
   - A content directory that resolves into `.git/`, `.processkit/`, or
     outside the working copy is `storage.invalid-content-directory`.
   - A link to a directory at a declared location, a Skill directory, or
     the content directory is reported with `storage.symlink-escape` and
     is not entered.
   - Observable checks: a committed link `context/processes` to an
     outside directory gives exit 1 or 2 with `storage.symlink-escape`
     for `create proc x --yes`, and nothing is created outside. A content
     directory linked to `.git` writes nothing under `.git/`.
2. **Committed-target check must fail closed (major).** PK-STORE-056,
   PK-CLI-036, PK-STORE-041, PK-STORE-062.
   - When the Git state of a plan target cannot be determined, no file is
     written. The command fails, as an environment failure or with
     `storage.target-not-committed` per target.
   - A result is never marked `uncommitted: false` on an unknown state.
   - Observable check: with an unreadable index and a modified tracked
     target, `create` or `format` with `--yes` exits non-zero and the
     file is unchanged.
3. **Bounded handling of every syntactically valid JSON value (major).**
   PK-SEC-004, PK-SEC-021, PK-SEC-022, PK-STORE-049, PK-STORE-050,
   PK-OUT-001, PK-CLI-027.
   - An integer whose decimal form exceeds the interpreter's conversion
     limit, a string with an unpaired surrogate escape, and a number
     outside the IEEE 754 double range each give exactly one validation
     diagnostic for that file (no content quoted). The other items stay
     served and the command still writes one envelope.
   - `format` never writes a value that it then rejects.
   - `security.malformed-input` names the format, line, and column for
     the non-finite literals `NaN`, `Infinity`, `-Infinity`.
   - An internal error still writes one envelope with exit code 5. That
     envelope keeps the selected `root` and its `revision`, and for
     writing commands the files already changed.
4. **Plain output without control sequences (major).** PK-CLI-026,
   PK-SEC-001. With `--no-color`, `NO_COLOR`, or a non-terminal standard
   output, text output and text diagnostics contain no C0 or C1 control
   character except line feed (and tab where the text layout uses it).
   This holds also when the character comes from content, file names, or
   arguments. JSON and YAML output are unchanged.
5. **Plans bind every input (minor).** PK-CLI-012, PK-CLI-013.
   - The plans of `create` and `apply` bind `processkit.toml`.
   - The plan of `apply` binds each `-f` source document, and the
     repository files read to validate the documents.
   - A change to any of them between planning and the first write gives
     `cli.plan-stale` and writes no file.
6. **No writes into nested repositories (minor).** PK-STORE-001,
   PK-STORE-044. A plan target inside a directory that contains a `.git`
   entry below the content directory is rejected with a diagnostic, and
   nothing is written.
7. **Content directory check after case folding (minor).** PK-STORE-042,
   PK-STORE-055. `.GIT`, `.Processkit`, and similar values are
   `storage.invalid-content-directory`.
8. **Refusal on unreadable confirmation input (minor).** PK-CLI-033. A
   read error or hang-up of standard input at the prompt refuses the plan
   with `cli.confirmation-declined` (exit 4), not `cli.internal-error`.
9. **Revision scope (minor; owner decision).** PK-STORE-062,
   `revision.schema.json`. Either `revision.uncommitted` reflects only
   the items the result serves, plus `processkit.toml` and
   `processkit.lock`, or the owner records that the item-set-wide value
   is the contract.
10. **Evidence and documentation (minor).** Before completion:
    - add the roadmap `devNote` links for PK1-P1 and PK1-P2;
    - correct the PK1-P2 dev note's branch and status;
    - align the README banner with the frozen specifications;
    - add a test for a content directory inside a nested repository;
    - record the PK-MODEL-030 and PK-MODEL-050 inspections;
    - record an authorized deferral for the placeholder `sourceCommit`
      (PK-OUT-005), or stamp the value.
11. **Owner decisions pending (specification inconsistency).** PK-PROC-012
    (IL1-04; gate evidence: any state, not the transition's from state)
    and PK-CONT-021 against PK-STD-006 (D-06). The implementation already
    follows the proposed readings. Closure is a recorded owner decision
    and the specification change for v2. No implementation change is
    needed unless the owner decides otherwise.

Affected acceptance and unit areas must be re-run after correction, then
this verification is repeated (cycle standard §9).
