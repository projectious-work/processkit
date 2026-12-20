# PK1-P1 and PK1-P2 — plan review (gate §4)

Independent plan review under `.standards/spec-driven-development-cycle.md`
§4. Reviewed drafts: `baseline.md`, `traceability.md`, `plan.md` in this
directory (untracked working copy on `feat/pk1-p2-cli`, base `4518f2c6`).
Baseline reviewed: `ontology@v1`, `repository-storage@v1`,
`content-kinds@v1`, `cli@v1`, and the CLI-applicable parts of `security@v1`
(requirements, interfaces, journeys, schemas, examples), the consumed
schemas of `mcp-context-serving@v1`, `inheritance@v1`, and
`access-control@v1` where the drafts rely on them, `docs/v1/architecture.md`,
`docs/v1/verification-and-release.md`, `docs/adr/`, `roadmap.yaml`
PK1-P1 to PK1-P8, and the cycle, layout, and execution-budget standards.

Reviewer: Claude Opus 5.5 (`claude-opus-5-5`), Anthropic, running as a
sub-agent of the integration owner. The reviewer did not author the drafts
and received none of the author's reasoning. Information barrier kept: of
`tests/acceptance/` only `conftest.py` was read. To be recorded in the cycle
record as the designated plan reviewer (finding F-17).

## 1. Verdict

**Approve with amendments.** The plan is thorough, MECE at requirement
level, and well aligned with the PK-ARCH rules. It cannot be baselined
(§5) until the two blocking findings are closed: the essential ambiguities
must be decided by the owner (the standard makes them a stop condition, and
`cli@v1` is not test-ready while E-02 is open), and the integration-loop
roles must be brought in line with §6. The major findings are targeted
amendments to the three drafts; none requires re-planning.

| Severity | Count |
|---|---|
| blocking | 2 |
| major | 7 |
| minor | 11 |

## 2. Scripted checks

Extraction rule: a requirement is a list item starting with
`- **PK-<AREA>-<NNN>:**` in the five `requirements.md` files (frozen;
`sha256sum -c FREEZE.sha256` passes for all five; `status = "frozen"`).

| Check | Result |
|---|---|
| IDs per file (ontology, storage, content-kinds, cli, security) | 57, 38, 71, 75, 27 = 268 |
| IDs unique across the five files | yes |
| Rows in `traceability.md` | 268, each ID exactly once, no extra ID |
| Draft counts per table (in scope / part / deferred / n.a.) | 202 / 36 / 28 / 2, matches the rows |
| Deferred by phase (P3 / P4 / P5 / P8) | 2 / 5 / 9 / 12, matches the rows |
| Requirement IDs listed in the WP "Requirements" lines of `plan.md` | 238 in-scope IDs, each in exactly one WP, and that WP equals the row's owner; only extra ID is PK-ARCH-013 (WP-03) |
| In-scope rows without a WP in `plan.md` | none |

## 3. Findings

### Blocking

**F-01 (blocking) — Essential ambiguities are open; the plan lets work and
acceptance proceed around them.**
Spec: cycle standard §0 ("Essential ambiguity is a stop condition"), §5,
§6 step 3 ("until every acceptance test passes without skips"); layout
standard, test-ready definition; `cli@v1` journeys 2 and 13;
`content-kinds@v1` PK-CONT-020.
`baseline.md` §6 makes the start of waves 0 to 3 "the integration owner's
call" before E-01 and E-02 are decided, and §7 item 3 accepts acceptance
skips that name "the open ambiguity". Under the standard neither is
allowed: an essential ambiguity stops approval, and an open contract defect
is classified and routed through §7, not skipped. `cli@v1` is not
test-ready while E-02 is open (an acceptance author must invent a result
field for `validate` to assert cli/J2 steps 2 and 8). N-03 is also
essential (F-03).
Amendment: (a) list E-01, E-02, and N-03 as owner decisions required
before §5 approval; (b) record for each the decision route: E-01 by a
corrected `cli` journey 13 (the smallest change; see section 5) or a
Container template in the next `ontology` version; E-02 by the next `cli`
version (a new result field is a public-interface change, so it is not a
small change); N-03 by an owner decision recorded against
`repository-storage@v1` and `ontology@v1` J3; (c) remove "or the open
ambiguity" from `baseline.md` §7 item 3; a skip may name only a later
phase that owns the step; (d) classify the affected rows as "blocked by an
unresolved decision" until decided (section 4).

**F-02 (blocking) — Integration-loop roles break
the §6 information barrier.**
Spec: cycle standard §6 (the primary session is the integration owner and
does not implement; the implementation track "does not see the acceptance
tests, test plan, or test identifiers while the barrier lasts"; failures
are classified by the integration owner).
`plan.md` §10 makes the implementing agent the integration owner, and §7
checkpoint C6 has it run `uv run pytest tests/acceptance -q` and explain
every skip. Running the suite exposes test names and `req` identifiers to
the implementation track; the WP-01 change of `pyproject.toml` `testpaths`
(which already contains `tests/acceptance`) makes the default gate collect
the acceptance tests too once they are merged.
Amendment: (a) name the primary session as integration owner; the
implementing agent is the implementation-track owner only; (b) drop
`tests/acceptance` from the implementation gate and from `testpaths` used
by the implementation track (keep the gate paths explicit, as in the
"gate" block); (c) move the acceptance run and the failure classification
of C6 to the integration owner, who returns implementation defects "as
expected versus observed behavior in contract terms"; (d) state that the
integration owner runs the loop on the phase branch after each wave from
wave 4 on, not only at C6, so interface drift is found early (§6 item 5).

### Major

**F-03 (major) — N-03 is essential, and its default is not the reading
best supported by the contract hierarchy.**
Spec: `repository-storage@v1` PK-STORE-002, PK-STORE-045 with
`interfaces.yaml` `kind_locations` (`standards/<name>.json`,
`processes/<name>.json`, `mcp-servers/<name>.json`, `decisions/<name>.md`,
`skills/<name>/`) and `location_rules.name_matches_file.consequence`
("within one repository, a name is unique per kind across namespaces");
`ontology@v1` PK-MODEL-010, journey J3 steps 2 and 3.
PK-STORE-045 makes `kind_locations` normative, and its path templates have
no subdirectory; PK-STORE-002 forbids discovering content in undeclared
paths. The flat layout is what produces the stated consequence. Ontology
J3 step 2 (same name in another Container is valid) and step 3 (move the
file to "another path within the declared standards location") cannot pass
under the flat layout, so the acceptance contract cannot be settled without
a decision: by the standard's definition this is essential. PK-MODEL-010
("unique per kind within its namespace") does not require two same-named
items in different namespaces to be storable, so it does not contradict
the flat layout; PK-STORE-044 ("inside a declared location") is satisfied
by `skills/<name>/` and does not imply recursion either. The recursive
default also creates a data-loss path: N-03 lets `create` or `apply` plan
a `replace` of another namespace's item at `<location>/<name>.<ext>`.
Amendment: reclassify N-03 as essential (F-01). Interim reading until the
owner decides: flat per-kind locations as `kind_locations` states; a
second item with the same kind and name in any namespace is reported (the
`consequence` text; use `ontology.duplicate-name`); `create` and `apply`
never plan a `replace` of an item whose namespace differs from the
requested one but fail instead; ontology J3 steps 2 (second half) and 3 are
recorded as contract defects pending the decision.

**F-04 (major) — Seven deferrals lack explicit authority, and their target
phases would not trace them.**
Spec: cycle standard §4 ("deferred with explicit authority"), §9
("authorized roadmap deferral"); `roadmap.yaml` PK1-P3 (`specs:
mcp-context-serving@v1, security@v1`), PK1-P4 (`specs: inheritance@v1`).
Rows PK-MODEL-022, PK-MODEL-074 (`ontology@v1` → P4), PK-STD-005
(`content-kinds@v1` → P3), PK-STD-007 (`content-kinds@v1` → P4),
PK-CLI-007 (`cli@v1` → P3), PK-CLI-044 (`cli@v1` → P4), and PK-SEC-018
(`security@v1` → P4) are deferred to phases whose roadmap entries do not
list the owning specification. A P3 or P4 cycle that baselines only its
listed specs will not carry these rows, and the same holds for the
later-phase halves of the 36 "in scope (part)" rows. The P5 and P8
deferrals are covered (both list `security@v1`; P8 lists `cli@v1`).
Amendment: add a "Deferred and partial rows" hand-off table to
`baseline.md` (row, remainder, receiving phase), and record the owner's
explicit approval of it in the cycle record; either add the owning specs
to the `specs:` of PK1-P3 and PK1-P4 through a `chore/` roadmap change or
record each deferral in `release-deferrals/` (or the development note)
with the receiving phase, so the receiving cycle must trace it.

**F-05 (major) — PK-SEC-020 is fully observable in this cycle, but the
plan checks later-phase limit keys for type only.**
Spec: `security@v1` PK-SEC-020, `interfaces.yaml` `limits` (parser and
`transport.*` keys with default and ceiling; "Values outside 1..ceiling
fail with cli.config-invalid-value ... before the command runs");
`mcp-context-serving@v1` `schemas/operator-config.schema.json` (minimum and
maximum per `mcp.*` key); `access-control@v1` `limits.*`.
PK-SEC-020 applies at configuration load, which `config view` and every
command perform in P2; the range table is fully specified. N-13 ("keys of
later phases are checked for type ... their range ... added by the owning
phase") and the row "in scope (part): ... transport and request limits are
consumed in P3 and P5" would let a P2 build accept
`transport.max-connections = 0`, which the frozen contract forbids.
Amendment: classify PK-SEC-020 as in scope (whole); WP-08 range-checks
every limit key of the key catalog (security `limits`, `mcp.*` from the
consumed operator schema, access-control `limits.*`) with
`cli.config-invalid-value`, never clamped, and reports defaults in
`config view`; WP-08 tests add one out-of-range case per key family; amend
N-13 accordingly ("meaning" may still arrive later, range may not).

**F-06 (major) — Missed contradiction: the code for a limit key in
`processkit.toml`.**
Spec: `security@v1` PK-SEC-019 ("If project configuration contains a limit
key, then processkit shall fail with `cli.config-forbidden-key`") and
`interfaces.yaml` `limits.mcp_request_limits` ("PK-SEC-017 and PK-SEC-019
apply to them"); `cli@v1` `errors.owned` `cli.config-forbidden-key`
("... or limit (security@v1 PK-SEC-019)"); against
`mcp-context-serving@v1` `interfaces.yaml` `limits` and `errors`
("a project key fails with cli.config-unknown-key") and `access-control@v1`
`interfaces.yaml` `limit_rules` (same).
N-13 resolves `mcp.*` to `cli.config-unknown-key` (the consumed prose) but
puts the table `limits` on the forbidden list, so access-control's
`limits.*` become `cli.config-forbidden-key`: the default is internally
inconsistent and, for `mcp.*`, contradicts a numbered requirement of an
in-cycle contract. Best-supported reading: a numbered requirement of the
in-cycle `security@v1`, restated by `cli@v1` `errors`, outranks interface
prose of consumed versions; every limit key (`limits.*`, `transport.*`,
`mcp.max-request-bytes`, `mcp.max-concurrent-requests`,
`mcp.request-timeout-seconds`, `mcp.list-max-items`) in `processkit.toml`
fails with `cli.config-forbidden-key`; `mcp.group-profiles` (not a limit)
is `cli.config-unknown-key`.
Amendment: add this as N-21 with that default, mark it for owner
confirmation and for the next `mcp-context-serving` and `access-control`
versions, and adjust N-13 and the WP-08 tests.

**F-07 (major) — N-10's default goes further than the contract allows.**
Spec: `cli@v1` PK-OUT-001 ("When JSON output is requested, processkit
shall emit exactly one versioned result envelope"), PK-CLI-050,
`schemas/result-envelope.schema.json` (`command` enum), journeys 10 step 6,
12 step 9, 13 step 6.
Every journey case that writes nothing to standard output is consistent
with PK-OUT-001 plus the schema: `mcp serve -o json` has no `command` value
in the enum, `-o name` and plain text do not request JSON, and an unknown
command has no `command` value. N-10 instead suppresses the envelope for
every parse-time `cli.*` usage error, for example
`get standards --no-such-option -o json`, where JSON was requested and the
command is known — that contradicts a numbered requirement to satisfy no
journey.
Amendment: replace the N-10 default: when `-o json` or `-o yaml` was
parsed and the command path maps to a value of the `command` enum, emit
one envelope (`outcome` `failed`, `root` and `revision` null if no root was
selected) for usage errors too; write nothing to standard output only when
the command path is unknown or not in the enum (`mcp serve`), or when the
`-o` value itself is invalid or not `json`/`yaml`. Update I-05 and the
WP-16/WP-17 tests.

**F-08 (major) — The kind table sits in the wrong layer and wave.**
Spec: `plan.md` §2.1 (layer order "kernel → text, paths → ontology →
config → repository → validation, kinds → ..."), §2.2, WP-09, WP-10;
PK-ARCH-010, PK-ARCH-013; `repository-storage@v1` PK-STORE-045, -046.
`core/repository/locations.py` (WP-09, wave 2) maps paths to kinds and
needs the per-kind locations, layouts, and formats, but the kind table
(`core/kinds/table.py`) is owned by WP-10 (wave 3) and lives in a layer
that `repository` may not import. WP-09 would have to re-read `kinds.json`
itself (a second source) or import upward (a cycle the architecture test
rejects). Also undefined: the direction between `validation/engine.py`
(WP-10), which runs "kind rules of WP-11", and `kinds/*.py` (WP-11), which
need schema validation and reference resolution.
Amendment: move the kind table (type names, concept, location, layout,
format, levels, template slots) into an early module, for example
`core/ontology/kinds.py`, owned by WP-06 or a small WP after WP-03 and
before WP-09; state that `validation` calls kind rules only through a
registration interface that `kinds` implements (`kinds` imports
`validation`, never the reverse), and add both rules to the architecture
test.

**F-09 (major) — E-02 is judged too broadly; the proposed shapes invent
more than needed.**
Spec: `cli@v1` `schemas/result-envelope.schema.json` (`data`: "Null when
the command produced no result"), PK-CLI-002, PK-CLI-050, journeys 1, 2,
14; `ontology@v1` `schemas/status.schema.json` `$defs/listStatus`;
`mcp-context-serving@v1` `context-result.schema.json` `$defs/ref`,
PK-MCP-083, `content-kinds@v1` `kind_tokens`.
For `init`, `create`, `apply`, and `format` the journeys assert only
`plan`, `changes`, and `-o name` lines, all of which are specified; names
of written items are available through `-o name` and paths through
`changes`, which satisfies PK-CLI-002. A `data` shape for writing commands
is therefore not essential, and inventing one adds public contract that a
later `cli` version must carry. Only `validate` (repository, TYPE, NAME,
and `-f PATH` forms) needs a shape (cli/J2 steps 2 and 8).
Amendment: narrow E-02 to `validate`; interim `data` for writing commands
`null`. For `validate`, prefer a shape built only from frozen parts:
`{"outcome": "valid"|"invalid", "items": [{"ref": <$defs/ref>, "status":
<$defs/listStatus>}]}`, ordered by kind (in `content-kinds@v1`
`kind_tokens` order, then `type_names` order for the other kinds), then
namespace, then name; a file that yields no item appears only through
diagnostics with its `file` (no `ref: null` entries). Record the shape as
the proposal for the next `cli` version (F-01).

### Minor

**F-10 (minor) — Classification corrections (see section 4).**
PK-SEC-011 and PK-SEC-031 are repository obligations that hold now
(committed `uv.lock`, `docs/dependencies.md` with one row per direct
runtime dependency, documented purpose and reviewed license); only the
release-build failure is P8: "in scope (part)", owner WP-01, evidence
`uv lock --check` in the gate plus a test that every
`[project].dependencies` entry has a row. PK-SEC-012 is a standing
obligation from now: "in scope (part)", gate in P8. PK-CLI-045: the code
must run on CPython 3.12 now (PK-ARCH-001); run the gate on 3.12 in this
cycle, matrix in P8. PK-DEC-003: "in scope" for the mechanical part with
an explicit "not applicable at runtime" rationale for the meaning rule,
not "part". PK-MODEL-016: owner should be WP-06 (it authors the concept
schemas, N-08), with WP-18 contributing fixtures.

**F-11 (minor) — Discriminator fixtures must ship in the release.**
Spec: `ontology@v1` PK-MODEL-053, PK-MODEL-059 ("when the release lacks
... fixture"), `interfaces.yaml` `discriminators.fixtures.location`
("fixtures/discriminators/<name>/ in the release").
`plan.md` keeps `fixtures/` at the repository root, outside
`src/processkit/_data/`, and the generator checks only presence.
Amendment: package `fixtures/discriminators/` (copy into `_data/` or
include it in the wheel and sdist explicitly) and test that a built wheel
contains a positive and a negative fixture for each of the 24
discriminators.

**F-12 (minor) — No runtime network check.**
Spec: `security@v1` PK-SEC-005, `interfaces.yaml` `network.check` ("run
with all outbound connections observed (or blocked), make no connection
attempt"); PK-CAT-001; PK-SEC-003.
The architecture test checks only the package's own imports; dependencies
and indirect calls are not covered.
Amendment: add a component test (WP-18) that runs every P2 command
in-process with `socket.socket.connect`, `socket.create_connection`, and
`socket.getaddrinfo` patched to fail the test, over content with URLs,
a skill script that would create a marker file, and code-like template
syntax.

**F-13 (minor) — Step-level journey scope is incomplete in
`baseline.md` §3.**
`security@v1` journey 4 is traced (PK-SEC-001 to -003) but appears neither
in "this cycle" nor in "later phase"; its step 3 `config view` part and
journey 5 step 5 (documented options) are CLI-applicable now. Mixed
journeys (cli/J2 step 4, cli/J13 step 4, storage/J9 step 1 `lock` and
`mcp serve`, content-kinds/J6 steps 2 and 3, ontology/J4 step 12, cli/J1
step 1) are described only generically.
Amendment: list, per journey, the steps this cycle runs and the phase that
runs the rest; the acceptance-track brief is written from that list.

**F-14 (minor) — Further missed ambiguities (defaults proposed).**
(a) "every item" in `content-kinds@v1` PK-CONT-002, -014, -021 against
Containers, Roles, Bindings, and OntologyExtensions, whose schemas have no
`summary`, `triggers`, or `applicability` (ontology/J4 step 1 adds
Containers without labels and expects success): apply the three rules to
the six content kinds only. (b) `validate -f -` without TYPE and without
`kind`: `validate-result.schema.json` requires `kind`, so `data` is
`null`. (c) PK-OUT-005 `mcpProtocolVersions` in a build without an MCP
server: report the versions of the release contract and note this in the
development note. (d) `create container X -n N` and `-n` on kinds that
must not declare a namespace (PK-MODEL-065, -072): usage error
`cli.option-not-applicable`. (e) N-07's mapping of OntologyExtension to
SchemaSpecification has no basis in any version: mark it agent proposal
for owner confirmation.

**F-15 (minor) — Single-source and file-ownership overlaps.**
Spec: PK-ARCH-013, cycle standard §2 (one owning task per file).
`core/kernel/limits.py` (WP-02) holds defaults and ceilings that
`ontology/source/config-keys.json` (WP-03) also holds; `docs/reference/`
is written by WP-03, WP-06, and "regenerated" in WP-18; PK-CLI-003 is
owned by WP-02 while its documentation is generated by WP-03 and written
in WP-18. Amendment: limits are read from the generated key catalog
only; `docs/reference/` is generator output owned by WP-03 (WP-06 adds one
generator module); assign the exit-code documentation to one WP.

**F-16 (minor) — Dry-run coverage per writing command.**
Spec: `cli@v1` PK-CLI-052, journeys "Verified by component tests only"
("component tests run `client` and `server` against each writing
command").
WP-12 tests the pipeline generically; WP-15 does not list a dry-run
matrix, and I-11 does not say which checks `server` adds ("validation of
the planned content").
Amendment: add to WP-15 a `none`/`client`/`server` case for `init`,
`create`, `apply`, and `format`, and state in I-11 that `server` validates
the planned file contents with the engine of WP-10 before stopping.

**F-17 (minor) — Cycle record and execution budget.**
Spec: cycle standard §4 (designated reviewer recorded before the review),
§2 (owner and reviewer for every task); agent execution budget ("At most
3 sub-agents ... including both tracks").
Amendment: record the plan reviewer identity of the header in the cycle
record; state that the cap of three concurrent sub-agents counts the
acceptance-test track, so wave 1 runs at most two implementation
sub-agents while the acceptance track is active.

**F-18 (minor) — Interim non-contract values.**
N-12 places the interim code in the `cli.` area that `cli@v1` owns, where a
later `cli` version could define the same name differently; N-11 reports a
forty-zero `sourceCommit` that is indistinguishable in shape from a real
commit. Amendment: keep both, but list them in the development note and in
the WP-18 stub test, and let `version` text output mark an unstamped build;
consider an area outside the frozen namespaces for the interim code.

**F-19 (minor) — Test isolation for component tests.**
Spec: PK-TEST-008, PK-CLI-017.
WP-05 and WP-17 use real temporary Git repositories but do not state the
isolated environment that `tests/acceptance/conftest.py` uses (`HOME`,
`GIT_CONFIG_GLOBAL`, `GIT_CONFIG_NOSYSTEM=1`, `GIT_TERMINAL_PROMPT=0`, no
`PROCESSKIT_` variables). Amendment: a shared fixture in `tests/fakes/` or
`tests/component/conftest.py` sets it, and one component test runs a read
and a write command with a read-only `HOME`.

**F-20 (minor) — PK-ARCH-012 has no owner line.**
The plan meets PK-ARCH-012 in substance (schemas packaged, fixtures per
schema), but no WP lists it. Amendment: add it to WP-18 next to
PK-TEST-001.

## 4. Classification (reviewer)

Reviewer classification of all 268 rows: 240 covered (the draft's in-scope
and part rows, minus two blocked, plus four moved from deferred), 2
blocked by an unresolved decision, 24 deferred (17 with explicit roadmap
authority, 7 whose authority must be recorded, F-04), 2 not applicable,
0 requiring a specification change now (E-01, E-02, and N-03 may lead to
one).

Rows where the reviewer disagrees with the draft:

| ID | Draft | Reviewer | Reason |
|---|---|---|---|
| PK-CLI-043 | in scope (part) | blocked by an unresolved decision (E-02) for the result shape; rest covered | `data` of repository `validate` is not specified (F-01, F-09) |
| PK-STORE-045 | in scope | blocked by an unresolved decision (N-03) | flat or nested locations (F-03) |
| PK-SEC-020 | in scope (part) | covered (whole) | range checks are observable at config load in P2 (F-05) |
| PK-SEC-011 | deferred to PK1-P8 | covered in part (repository obligation now; build gate P8) | F-10 |
| PK-SEC-031 | deferred to PK1-P8 | covered in part (as PK-SEC-011) | F-10 |
| PK-SEC-012 | deferred to PK1-P8 | covered in part (standing obligation now; gate P8) | F-10 |
| PK-CLI-045 | deferred to PK1-P8 | covered in part (3.12 now; matrix P8) | F-10 |
| PK-DEC-003 | in scope (part) | covered; meaning rule not applicable at runtime (rationale) | F-10 |
| PK-MODEL-022 | deferred to PK1-P4 | deferred, authority to be recorded | P4 does not list `ontology@v1` (F-04) |
| PK-MODEL-074 | deferred to PK1-P4 | deferred, authority to be recorded | as above |
| PK-STD-005 | deferred to PK1-P3 | deferred, authority to be recorded | P3 does not list `content-kinds@v1` |
| PK-STD-007 | deferred to PK1-P4 | deferred, authority to be recorded | P4 does not list `content-kinds@v1` |
| PK-CLI-007 | deferred to PK1-P3 | deferred, authority to be recorded | P3 does not list `cli@v1` |
| PK-CLI-044 | deferred to PK1-P4 | deferred, authority to be recorded | P4 does not list `cli@v1` |
| PK-SEC-018 | deferred to PK1-P4 | deferred, authority to be recorded | P4 does not list `security@v1` |

Owner disagreement without a classification change: PK-MODEL-016 (WP-06,
F-10). Default disagreement without a classification change: PK-SEC-019
(code for `mcp.*` and access `limits.*` in project configuration, F-06).
The two not-applicable rows are accepted: PK-MODEL-031 is optional ("may")
and no projection ships; PK-MODEL-042 governs changes to the published
ontology, and the N-08 content is not an addition to the inventory. All
other rows, including the 9 P5 and 8 remaining P8 deferrals, are accepted
as drafted.

## 5. Ambiguities (baseline.md §5)

| Item | Real? | Essential judged correctly? | Default best supported? | Note |
|---|---|---|---|---|
| E-01 | yes | yes | yes | PK-CONT-020 and `operations[create].templates` (numbered requirement plus its cited catalog) outrank cli/J13 step 1; `ontology@v1` publishes no template (the `containers.example` is an example, not a template). Prefer correcting cli/J13 (arrange the Container by a file write) over publishing a template, which adds public contract |
| E-02 | yes | only for `validate`; not for writing commands | partly | F-09 |
| N-01 | yes | yes (not essential) | yes | needs the owner's recorded acknowledgement; add `mcp-context-serving@v1` `schemas/operator-config.schema.json` to "Consumed contracts" (it defines the `mcp.*` ranges) |
| N-02 | settled by schema | yes | yes | `list-result` entries require `status` (`listStatus`) beside `item`, and `item` excludes `status`; J3 step 9 refers to the item member |
| N-03 | yes | no: essential | no | F-03 |
| N-04 | yes | yes | yes | `scope_options` lists `create` under `-n`; PK-CLI-051 |
| N-05 | marginal | yes | yes | consistent with PK-CLI-038 and storage/J7 step 4 |
| N-06 | yes | yes | yes | |
| N-07 | partly | yes | yes for Standard, MCPServer, Document (stated by `content-kinds@v1` `kinds[].ontology`); no basis for OntologyExtension | F-14 (e) |
| N-08 | yes | yes | yes | get owner sign-off at checkpoint C1, not only at phase close, since the registry is published contract |
| N-09 | yes | yes | yes | `date` is also required by PK-DEC-005 |
| N-10 | yes | yes | no | F-07 |
| N-11 | yes | yes | acceptable | F-18 |
| N-12 | yes | yes | acceptable | F-18 |
| N-13 | yes | yes | partly | F-05, F-06 |
| N-14 | yes | yes | yes | |
| N-15 | yes | yes | yes | |
| N-16 | yes | yes | yes | |
| N-17 | yes | yes | yes | |
| N-18 | yes | yes | yes | |
| N-19 | yes | yes | yes | |
| N-20 | partly | yes | yes | `cli.conflicting-options` for both options is stated by `cli@v1` `commands[init].conflicting`, not a default |
| missed | — | — | — | F-06 (limit key code), F-14 (a) to (e) |

## 6. Coverage, sequencing, ownership, tests

- Journeys and schemas: every in-scope journey has a work package through
  the rows' verification column, and every in-cycle schema has an owning
  WP (`content-config.schema.json` is implied by WP-08 and should be named
  there). Step-level scope gaps: F-13.
- Sequencing: sound apart from the kind table (F-08) and the late
  acceptance loop (F-02 (d)).
- MECE: requirement ownership is single and consistent with the matrix
  (section 2); file overlaps: F-15.
- Tests: negative and security cases are strong (paths, symlinks, special
  files, case collisions, limits, malformed input, unsafe YAML, redaction,
  credential patterns, Git read-only, staleness, interruption, refusal).
  Gaps: runtime network observation (F-12), dry-run matrix (F-16),
  environment isolation (F-19), packaged fixtures (F-11).

## 7. PK-ARCH conformance

PK-ARCH-001 (Python only), -002 (nothing copied; N-08 explicitly avoids
`src/context/`), -010 (thin CLI over one core; operations return tool data),
-011 (filesystem, Git, clock, identity through ports; no network port
because no network use), -013 (one generator with `--check`), -014 (no
database), and -015 (no aibox dependency) are met by the plan. Gaps: the
kind-table layering (F-08) threatens -010/-013 in practice; the limits
duplication (F-15) threatens -013; -012 has no owner line (F-20).

## 8. Test-readiness of the five versions

| Version | Test-ready? | Reason |
|---|---|---|
| `ontology@v1` | yes, except J3 steps 2 (second half) and 3 | they conflict with `repository-storage@v1` `kind_locations` (F-03); registry descriptions and non-kind schemas (N-08) are not asserted by any journey |
| `repository-storage@v1` | yes, subject to the N-03 decision | the location rules are clear in isolation; the conflict is with ontology/J3 |
| `content-kinds@v1` | yes | PK-CONT-020 is unambiguous; levels of non-content kinds (N-16) are not asserted by a journey of this cycle |
| `cli@v1` | no | `validate` result shape (E-02) must be invented; journey 13 step 1 contradicts `content-kinds@v1` (E-01) |
| `security@v1` (CLI parts) | yes | its own text is consistent; the PK-SEC-019 conflict sits in the consumed versions (F-06) |

`cli@v1` blocks approval until E-01 and E-02 are decided (F-01).
