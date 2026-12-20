# PK1-P3 — integration loop 1

Phase branch `feat/pk1-p3-mcp` (implementation and acceptance tests
merged). Run: `uv run pytest tests/acceptance/mcp -q --tb=short`, 215
tests, 206 passed, 9 failed. The whole acceptance suite: 1185 of 1194
pass. Every failure was reproduced by hand against the CLI and the stdio
server in temporary Git repositories. No failure is an infrastructure
failure; the 9 failures are deterministic.

Contract used: the frozen specifications under `spec/`, the interim
readings of `dev-notes/cycles/PK1-P3/plan-amendments.md` (E-01, E-02,
E-04/F-01, N-01, F-06, F-09/N-27, and F-01 to F-17 of `plan-review.md`
"accepted with the amendment stated there") and of
`dev-notes/cycles/PK1-P2/plan-amendments.md`. Hierarchy: schemas, then
numbered requirements, then journeys and interface prose.

Counts: implementation defect 3 findings (4 tests); test defect 3
findings (3 tests); contract defect 2 findings (2 tests); infrastructure
failure 0.

## 1. Classification

| Finding | Tests | Classification | Spec references | Rationale |
|---|---|---|---|---|
| IL3-01 | `mcp/test_mcp_cli_equivalence.py::test_ontology_tool_returns_the_registry` | test defect | ontology@v1 J1 step 2, PK-MODEL-005, PK-MODEL-057, `interfaces.yaml` `inventory` and `ontology_command`; cli@v1 PK-CLI-049, `type_names.concept_names`, `mcp_mapping`; content-kinds@v1 `kinds[Standard].ontology`; PK1-P2 IL1-02 | The test calls `ontology(concept="Standard")` and requires an entry named `Standard` that is a member of the registry. The registry holds exactly the 90 inventory concepts; `Standard` is a content kind ("composition over Policy"), not a concept. `explain std` returns the entry of the concept the kind declares, `Policy`; its MCP equivalent is `ontology` with the resolved concept name. Same cause as PK1-P2 IL1-02. |
| IL3-02 | `mcp/test_mcp_cli_equivalence.py::test_unknown_concept_fails_in_cli_and_mcp`; `mcp/test_mcp_disclosure.py::test_get_missing_item_and_unknown_section` | implementation defect | `schemas/tool-inputs.schema.json` (`ontology.concept` and `get.section` `minLength` 1); `interfaces.yaml` `errors.owned` (`invalid-argument`), `tool_results.argument_errors`; interim reading E-01 (length failures are `invalid-argument`; one argument check for CLI and MCP); PK-MCP-085 | An empty `concept` and an empty `section` fail the input schema by length. E-01 keeps a more specific code only for the enumerated cases (name and namespace of `get`/`explain`, unknown kind, cursor, profile) and, by F-15, for an unknown section and an unknown concept; a length failure stays `invalid-argument`. Observed: the operation's code (`ontology.unknown-concept`, `content-kinds.unknown-section`). The implementation log records this as its own open reading D-04; the owner's reading E-01 governs. |
| IL3-03 | `mcp/test_mcp_context.py::test_invalid_get_context_arguments[12]` | test defect | interim reading E-01 ("bad profile is `unknown-profile`"; baseline E-01: "a `profiles` entry that fails its pattern is `unknown-profile`"); PK-MCP-075 | The case `{"profiles": ["Service"]}` expects `invalid-argument`. The interim reading gives `mcp-context-serving.unknown-profile` for a `profiles` entry that fails the pattern. The parametrized body also asserts `evidence.argument`; `unknown-profile` carries `evidence.profile` (`errors.owned`). |
| IL3-04 | `mcp/test_mcp_disclosure.py::test_list_argument_errors` | contract defect | `schemas/tool-inputs.schema.json` (`list.namespace` pattern); `interfaces.yaml` `errors.owned`; PK-MCP-085, PK-CLI-001; cli@v1 `scope_options` (`-n`); interim reading E-01 row against `plan-review.md` F-15 | The two accepted readings disagree for `list` with a `namespace` that fails the pattern. The E-01 row says "everything else is `invalid-argument`" (the test). F-15, accepted with its amendment, says the case is "equal to the P2 behaviour of `get TYPE -n BAD`", which is a successful empty list (the implementation). cli@v1 states no check of the `-n` value. Best-supported reading: F-15, the specific accepted decision for exactly this argument, over the summary row; under it the test changes. See section 4. |
| IL3-05 | `mcp/test_mcp_limits.py::test_project_configuration_cannot_set_a_request_limit` | test defect | interim reading N-01 (PK1-P3 `plan-amendments.md`), PK1-P2 `plan-amendments.md` F-06/N-21; security@v1 PK-SEC-019, `limit_configuration.project_key_result`; cli@v1 `errors` (`cli.config-forbidden-key`) | The test expects `cli.config-unknown-key` for `mcp.max-request-bytes` in `processkit.toml`, from mcp-context-serving@v1 J11 step 3. The interim reading N-01 decides `cli.config-forbidden-key` (the numbered requirement outranks the journey and the `limits` prose). Both assertions of the code (`config view` and `mcp serve --stdio`) are affected. |
| IL3-06 | `mcp/test_mcp_pagination.py::test_resources_list_pages_like_list` | contract defect | PK-MCP-067, PK-MCP-088, PK-MCP-062; `interfaces.yaml` `resources[0].list` ("pages as list (default page size, cursor rules)"), `resources[1]` (`processkit:health`); baseline N-12 | The contract does not say whether `processkit:health` appears in `resources/list`, nor whether it counts against the page. The test requires a first page of exactly 50 entries. The implementation follows the plan default N-12 (health is the first entry of the first page and does not count), which was not part of the contract given to the acceptance track; the page has 51 entries. Best-supported reading: the stated page size bounds the entries of one page, so a page never holds more than the default page size; under it the implementation changes. See section 4. |
| IL3-07 | `mcp/test_mcp_security.py::test_symlink_in_a_skill_does_not_expose_outside_content` | implementation defect | security@v1 J2 step 1 and its expected result, PK-SEC-001; repository-storage@v1 PK-STORE-013; content-kinds@v1 PK-CONT-015, `sections.Skill`; PK-MCP-058, PK-MCP-085 | J2 step 1 requires "an error or a missing-item result" for `get` of the section that is an escaping symbolic link. Observed: a tool result with `isError` false and no diagnostic, carrying the invalid-item form at level 2. The outside content is not disclosed (that part holds). PK-CONT-015 requires a failure when the item has no section with the requested key; PK-STORE-013 requires the escaping path to be rejected. |
| IL3-08 | `mcp/test_mcp_validate.py::test_instance_concepts_are_not_content` | implementation defect | ontology@v1 J2 steps 1 and 2, PK-MODEL-003, PK-MODEL-061, `interfaces.yaml` `errors` ("instance-concept kind", `ontology.instance-kind`); cli@v1 `mcp_mapping` (`validate TYPE -f -, else the draft's kind field` = `validate.kind`); PK-MCP-085, PK-MCP-059 | `validate(kind="WorkItem", content=...)` must fail with `ontology.instance-kind` (J2 step 2, "CLI and MCP report the same code"). Observed: `content-kinds.unknown-kind`, also for the CLI with the TYPE operand, while the CLI without TYPE reports `ontology.instance-kind` for the same draft. E-01 ("unknown kind is `content-kinds.unknown-kind`") does not apply: WorkItem is a registry concept of the instance side, for which the owning specification lists its own code. |

## 2. Return to implementation track

Each item states expected against observed behaviour in contract terms.
"MCP" means a `tools/call` over `processkit mcp serve --stdio`.

### IL3-02 — an empty `concept` or `section` is an invalid argument

Contract: `schemas/tool-inputs.schema.json` gives `ontology.concept`
`minLength` 1 and `get.section` `minLength` 1. `interfaces.yaml`
`errors.owned`: `mcp-context-serving.invalid-argument` applies when an
"argument fails the tool input schema", with evidence `{argument}`.
Interim reading E-01 (`plan-amendments.md`, baseline section 5): one
argument check in the core for CLI and MCP; a more specific code replaces
`invalid-argument` only for a `name` or `namespace` of `get` and
`explain` (`item-not-found`), an unknown `kind`, a malformed `cursor`, a
`profiles` entry, and (F-15) an unknown section and an unknown concept;
"every other schema failure (unknown argument, wrong type, length, item
count, `level`, `limit`) is `invalid-argument` with `evidence.argument`".
An empty string is a length failure, not an unknown section or concept.
This decides the open reading D-04 of the implementation log for these
two arguments.

Inputs and expected results:

1. MCP `ontology` with arguments `{"concept": ""}`.
   Expected: a tool result with `isError` true, `data` null, and one
   diagnostic `mcp-context-serving.invalid-argument` (severity `error`,
   category `usage`, scope `invocation`, `nextAction` `fix-invocation`,
   `evidence.argument` `"concept"`).
   Observed: `ontology.unknown-concept`.
2. MCP `get` with arguments `{"kind": "Standard", "name": <an existing
   Standard>, "section": ""}`.
   Expected: a tool result with `isError` true, `data` null, and one
   diagnostic `mcp-context-serving.invalid-argument` with
   `evidence.argument` `"section"`.
   Observed: `content-kinds.unknown-section`.
3. PK-MCP-085 and PK-CLI-001: the CLI reports the same code for the same
   input. `processkit explain "" -o json` and
   `processkit get standard <name> --section "" -o json` currently report
   `ontology.unknown-concept` and `content-kinds.unknown-section`;
   expected is the code of items 1 and 2 on both interfaces.

Unchanged and correct: a well-formed `concept` that names no concept is
`ontology.unknown-concept`; a well-formed `section` key the item does not
have is `content-kinds.unknown-section`; a `concept` of another JSON type
and an unknown argument are `invalid-argument`.

### IL3-07 — `get` of a skill section that is an escaping symbolic link

Contract: security@v1 journey 2 step 1 ("Over MCP, `get` the skill at
level 2 for `notes.md`") with the expected result "Step 1 does not return
the content of `outside.txt`; it returns an error or a missing-item
result". repository-storage@v1 PK-STORE-013: a path that "escapes
through a symlink" shall be rejected. content-kinds@v1 PK-CONT-015: "If
the item has no section with that key, then processkit shall fail with
`content-kinds.unknown-section` and shall return no section";
`sections.Skill`: the key is the path of an additional file relative to
the skill directory. PK-MCP-058: `isError` is true if and only if a
diagnostic of the result has severity `error`.

Input: a governed repository with a valid Skill `triage-ticket`
(`context/skills/triage-ticket/`); add to the skill directory a symbolic
link `notes.md` whose target is a file outside the repository; commit.
Call MCP `get` with `{"kind": "Skill", "name": "triage-ticket",
"section": "notes.md"}`.

Expected: a tool result with `isError` true and at least one diagnostic
of severity `error` in the result's `diagnostics`: an error for the
section request (PK-CONT-015 gives `content-kinds.unknown-section`) or
the missing-item result `mcp-context-serving.item-not-found`. No section
and no content of the link target is returned.

Observed: a tool result with `isError` false and `diagnostics` empty.
`data` is the item's invalid form (`kind`, `metadata`, `disclosure`
`{"level": 2}`, `status` with `validation.outcome` `invalid` and
`storage.symlink-escape` inside `status.validation.diagnostics`). The
same result is returned for any `section` value of that skill, including
a key that names no file. `processkit get skill triage-ticket --section
notes.md -o json` exits 0 with the same data; under PK-MCP-085 the CLI
shall report the same diagnostics as the tool (exit category of the
code).

Unchanged and correct: the content of the outside file appears in no
result, resource, briefing, or log; `get` at level 0 and 1, `list`,
`get_context`, and `explain` report the item as invalid; `validate`
reports `storage.symlink-escape`; health is `degraded`.

### IL3-08 — `validate` with an instance-concept kind

Contract: ontology@v1 journey J2 steps 1 and 2 ("Call MCP
`validate(kind="WorkItem", content=...)` with the same draft") with the
expected result "Steps 1 and 2 fail with `ontology.instance-kind` and
write no file; CLI and MCP report the same code". PK-MODEL-003;
PK-MODEL-061 with `interfaces.yaml` `errors` (condition "instance-concept
kind", code `ontology.instance-kind`). cli@v1 `mcp_mapping`: `validate
TYPE -f -, else the draft's kind field` maps to `validate.kind`.
PK-MCP-059 and PK-MCP-085: the mapped CLI command carries the same
`data` and the same diagnostics. The interim reading E-01 ("unknown kind
is `content-kinds.unknown-kind`", PK-CONT-019 "names no kind") covers a
value that is neither a kind nor a concept; WorkItem is a concept of the
instance side of the registry, and the owning specification lists its
code.

Input: a draft `{"apiVersion": "processkit.projectious.work/v1", "kind":
"WorkItem", "metadata": {"name": "ticket-42", "labels": {"area":
"support"}}, "spec": {"title": "A ticket"}}` as canonical JSON text.

1. MCP `validate` with `{"kind": "WorkItem", "content": <the draft>}`.
   Expected: a tool result with `isError` true and a diagnostic
   `ontology.instance-kind` of severity `error`; the result equals what
   `processkit validate -f - -o json` returns today for this draft:
   `data` `{"kind": "WorkItem", "outcome": "invalid"}` and the diagnostic
   with category `validation`, `file` `-`, `pointer` `/kind`. Nothing is
   written.
   Observed: `data` null and `content-kinds.unknown-kind` (category
   `usage`, scope `invocation`).
2. `processkit validate WorkItem -f - -o json` with the draft on standard
   input.
   Expected: the same `data` and diagnostics as item 1 (cli@v1
   `mcp_mapping`, PK-MCP-059).
   Observed: `data` null and `content-kinds.unknown-kind`, exit 2, while
   the same draft without the TYPE operand gives `ontology.instance-kind`.

The same holds for every instance concept of the registry (for example
Event, LogEntry, Outcome, Risk, TeamMember). Unchanged and correct: a
`kind` that is neither a kind nor a concept is
`content-kinds.unknown-kind`; `list(kind="WorkItem")` serves no item.

## 3. Return to acceptance-test track

### IL3-01 — `Standard` is not a concept of the registry

Test:
`mcp/test_mcp_cli_equivalence.py::test_ontology_tool_returns_the_registry`
(the pair `("std", "Standard")` of the loop over concepts).

Spec: ontology@v1 journey J1 step 2 and `interfaces.yaml` `inventory`
(exactly 90 concepts; PK-MODEL-005); PK-MODEL-057 and `ontology_command`
(`explain TYPE`: "for a kind's plural or short name, the entry named by
that kind"; `mcp_equivalent: ontology(concept=TYPE resolved to the
concept name)`); cli@v1 PK-CLI-049, `type_names.concept_names` ("a
kind's plural or short name resolves to the concept the kind declares"),
`mcp_mapping` (`explain TYPE` = `ontology.concept`, "TYPE resolved to
the concept name"); content-kinds@v1 `kinds[Standard].ontology`
("composition over Policy").

Rationale: the test requires `ontology(concept="Standard")` to succeed
with an entry whose `name` is `Standard` and which is a member of the
registry's `concepts`. The same test asserts that the registry has
exactly 90 concepts, which are the inventory names; `Standard` is a
content kind and is not among them, so no conforming registry can hold
that entry. `explain std` resolves to the concept the kind declares,
which is `Policy`; the MCP call equivalent to `explain std` is `ontology`
with the resolved concept name. The assertions `name == "Standard"` and
membership in the registry contradict J1 and `mcp_mapping`. This is the
same cause as PK1-P2 IL1-02. The pairs for Container, WorkItem, and
Policy follow the contract. Whether the tool itself accepts a kind name
or short name as `concept` is not stated by the contract and may not be
asserted.

### IL3-03 — a `profiles` entry that fails the pattern

Test: `mcp/test_mcp_context.py::test_invalid_get_context_arguments[12]`
(the case `{"profiles": ["Service"]}`).

Spec: interim reading E-01 of
`dev-notes/cycles/PK1-P3/plan-amendments.md` ("bad profile is
`unknown-profile`"); PK-MCP-075; `interfaces.yaml`
`profiles.unknown_in_arguments` and `errors.owned`
(`mcp-context-serving.unknown-profile`, evidence `{profile}`).

Rationale: the integration owner's interim reading decides that a
specific code wins over `invalid-argument`, and names the profile case:
a `profiles` entry that does not match the profile name pattern is
`mcp-context-serving.unknown-profile`, as for any name that is not a
known profile. The case therefore does not belong in the list of
`invalid-argument` inputs. The shared assertions of that test on
`evidence` do not fit either: `unknown-profile` carries
`evidence.profile`, not `evidence.argument`. A `profiles` value that is
not an array stays `invalid-argument` (wrong type) and is correctly in
the list.

### IL3-05 — a request limit key in `processkit.toml`

Test:
`mcp/test_mcp_limits.py::test_project_configuration_cannot_set_a_request_limit`

Spec: interim reading N-01 of
`dev-notes/cycles/PK1-P3/plan-amendments.md` ("A limit key in
`processkit.toml` is `cli.config-forbidden-key` (PK-SEC-019 outranks the
MCP `limits` prose and J11 step 3)"); PK1-P2 `plan-amendments.md` F-06;
security@v1 PK-SEC-019 and `limit_configuration.project_key_result`;
cli@v1 `errors` (`cli.config-forbidden-key`).

Rationale: the test takes `cli.config-unknown-key` from
mcp-context-serving@v1 journey 11 step 3 and `errors.reused`. The
numbered requirement PK-SEC-019 ranks above journey and interface prose,
and the interim reading N-01 decides the conflict: `[mcp]`
`max-request-bytes` in `processkit.toml` fails with
`cli.config-forbidden-key`, validation, exit 1. This applies to both
places where the test asserts the code: the `config view` result and the
standard error of `mcp serve --stdio`. The other assertions (exit code
1, nothing on standard output of the refused server) follow the
contract.

## 4. Contract defects for the integration owner (cycle standard §7)

Neither track is asked to change anything for these two findings until
the owner decides. Each item gives the best-supported reading and the
side that changes under it.

### IL3-04 — `list` with a `namespace` that fails the pattern

Test: `mcp/test_mcp_disclosure.py::test_list_argument_errors` (the call
with `namespace="Not_A_Name"`). The other calls of the test pass or are
expected to pass (`ontology.invalid-selector` with offset 5 was checked
by hand).

Conflict: `schemas/tool-inputs.schema.json` gives `list.namespace` the
pattern `^[a-z][a-z0-9]*(?:-[a-z0-9]+)*$`, and `errors.owned` makes a
schema failure `invalid-argument`. PK-MCP-085 and PK-CLI-001 require the
CLI's code for the same input; cli@v1 states no check of the `-n` value,
and `processkit get standards -n Not_A_Name -o json` succeeds with an
empty list (PK1-P2 behaviour, PK1-P2 N-14). The PK1-P3 interim readings
contradict each other: the E-01 row of `plan-amendments.md` ends with
"everything else is `invalid-argument`", and the same file accepts
`plan-review.md` F-15 "with the amendment stated there", which extends
E-01 to "`list.namespace` with an invalid pattern (equal to the P2
behaviour of `get TYPE -n BAD`)". The acceptance track derived the first,
the implementation track the second (implementation log D-04).

Best-supported reading: F-15. It is the specific, accepted decision for
exactly this argument; the E-01 row is a summary that does not name
`list.namespace`. Under it, `list(kind, namespace=<value of another
form>)` succeeds with no items on both interfaces, and the **test**
changes: the assertion of `invalid-argument` for that call is removed
(the result for this input may then not be asserted beyond CLI and MCP
equality).

Alternative for the owner: apply the E-01 row literally. Then the
**implementation** changes on both interfaces (MCP `list` and `get TYPE
-n <bad>` report `mcp-context-serving.invalid-argument` with
`evidence.argument` `namespace`), which also changes PK1-P2 CLI
behaviour. A silently empty result for a malformed namespace is the
weaker interface; this is a reason to prefer the alternative in
`mcp-context-serving@v2`, not a reading of v1.

Proposed specification change: `mcp-context-serving@v2` `errors` states
the code per argument, including `list.namespace`, and the E-01 row of
`plan-amendments.md` carries F-15 explicitly.

### IL3-06 — `processkit:health` in `resources/list`

Test: `mcp/test_mcp_pagination.py::test_resources_list_pages_like_list`
(the assertion that the first page has exactly 50 entries).

Silence: PK-MCP-067 says `resources/list` "shall list the readable items
within the pinned profile set"; `resources[0].list` says "pages as list
(default page size, cursor rules)"; PK-MCP-088 says the health report is
exposed "as the MCP resource `processkit:health`". No text says whether
that resource is listed, where, or whether it counts against the page.
The plan default N-12 (baseline section 5: "the health resource is the
first entry of the first page and does not count against the page size")
is a planning default; it is not in `plan-amendments.md` and was not
part of the contract of the acceptance track. Observed with 253
Standards: the first `resources/list` page has 51 entries,
`processkit:health` first, then 50 items, and a cursor.

Best-supported reading: the only stated rule is the page size ("pages as
list", PK-MCP-062: default 50, or `mcp.list-max-items` when lower), so
one `resources/list` response carries at most that many entries. Two
behaviours satisfy the contract: `processkit:health` is not listed
(PK-MCP-067 lists items only; the resource stays readable by its URI,
PK-MCP-088), or it is listed and counts against the page. Under this
reading the **implementation** changes. In contract terms for the
implementation track, if the owner adopts the reading:

- Input: a repository with more than 50 listable items; `resources/list`
  without `cursor`, default limits.
- Expected: the response has at most 50 entries in `resources` and a
  `nextCursor`; equal calls return equal pages; following the cursors
  returns every item resource exactly once, in the order kind
  (`kind_tokens`), namespace, name; `resources/read` of
  `processkit:health` keeps working whether or not the resource is
  listed.
- Observed: 51 entries on the first page.

Alternative for the owner: confirm N-12 as an interim reading. Then the
**test** changes: it may assert 50 item resources on the first page and
may not assert the total number of entries.

Proposed specification change: `mcp-context-serving@v2` `resources`
states whether `processkit:health` is listed and how it pages.

## 5. Notes

- IL3-02 and IL3-04 both come from the implementation track's reading
  D-04 ("the operation's own code on both interfaces"). They are separate
  findings because different accepted texts decide them: E-01 names
  length failures, F-15 names `list.namespace`.
- After IL3-03 and IL3-05 are corrected, the observed behaviour meets the
  interim readings: `{"profiles": ["Service"]}` gives one
  `unknown-profile` diagnostic with `evidence.profile`; `config view`
  and `mcp serve --stdio` fail with `cli.config-forbidden-key`, exit 1,
  and nothing on standard output.
- Not verified: whether the assertions that follow the first failing
  assertion of each test pass after the fixes; pytest stops at the
  first failure. The later assertions that could be checked by hand are
  named above.
