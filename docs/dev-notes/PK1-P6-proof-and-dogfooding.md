# PK1-P6 — Prove process definition and dogfood the framework (development note)

Status: the **proof** part is delivered on `feat/pk1-p6-proof`. The
**dogfooding** part is **not done**: neither this repository nor the
standards repository was converted. Both conversions wait for the
owner's decision (see "Dogfooding: not done"). No product code under
`src/processkit` changed. The roadmap status follows the product
owner's decision on the dogfooding part (OD-58, A8-11 of the PK1-P8
baseline) and his approval of the merge (A8-12).

## 2026-11-12 State of the phase

### Scope

| Part of PK1-P6 | Status |
|---|---|
| Define a ticket-handling process from a natural-language description with the ontology | delivered: `examples/ticket-handling/` |
| Validate it and serve it (release journeys 3, 5, 7) | delivered: `tests/unit/examples/test_ticket_handling.py` |
| Govern processkit itself with processkit | not done, pending owner decision |
| Govern the projectious.work standards repository with processkit | not done, pending owner decision |

Release journeys 2, 4, and 6 are not part of this proof. Journey 2
(create from templates) is covered by the PK1-P2 tests; the example was
authored by hand from the schemas.

### What exists

- `examples/ticket-handling/`: a governing repository as plain files.
  One ProcessSpecification (7 states, 8 transitions, 4 Gates, 3
  artifacts), 4 Roles, 3 Standards (one always on), 1 Skill with an
  extra file, 1 DecisionRecord, 1 MCPServer entry, `processkit.toml`
  with two profiles. No Container and no Binding: the contract needs
  neither here.
- `examples/ticket-handling/README.md`: the description as the team
  states it, the mapping of each sentence to a concept and a field, and
  the commands with observed output.
- `tests/unit/examples/test_ticket_handling.py`: 12 tests. The CLI runs
  in process; the MCP server runs as the real stdio process.
- A short section in `README.md` that links the example.

### Check it

```sh
uv run pytest -q tests/unit/examples      # 12 passed
uv run pytest -q                          # 739 passed (727 before)
uv run python tools/generate.py --check   # exit 0
uv run ruff check src tools tests/unit tests/fakes
uv run ruff format --check src tools tests/unit tests/fakes
```

All five ran clean on 2026-11-12. By hand, follow "Try it" in
`examples/ticket-handling/README.md`.

### What the proof showed

| Journey | Shown by | Result |
|---|---|---|
| 3: describe, define with the ontology, validate, serve per state | `test_process_is_expressed_with_the_ontology`, `test_journey_3_*` | `validate` exits 0 with no diagnostic for 11 items; level 0 has five `spec` members; level 1 has states as `{id, title, terminal}` and Gates as `{id, title}`; level 2 with a state id returns that state, its outgoing transitions, and the full Gate, and the text of no other state |
| 5: stdio, no instruction or skill files | `test_journey_5_stdio_briefing_and_get_context` | the briefing carries the five always-on rules and the index; `get_context` for "triage a new ticket" returns the ground rules, the triage Standard, the process, the Skill, and the tracker entry, each with its basis; "update the release notes" returns the always-on Standard only; the repository is unchanged after the session |
| 7: cache hit, invalidation | `test_journey_7_cache_hit_and_invalidation` | the repeated call returns the same bytes and logs `cache-hit` with the same key; an edited and committed rule gives a new generation, a new key, and the new text |
| Negative proofs | `test_broken_*`, `test_instance_*` | `content-kinds.process-unknown-state` (PK-PROC-007), `content-kinds.process-unknown-artifact` (PK-PROC-012), `ontology.unresolved-reference` (PK-MODEL-023), `ontology.instance-kind` (PK-MODEL-003); no list, get, context, briefing, resource, or prompt shows the stored ticket |

The first draft of the example validated without a diagnostic, but only
because the schemas were read first. The published template and
`processkit create` alone would not have been enough (F-04, F-05).

### Findings

None of these was fixed; the product code is unchanged. "Reading" means
an interim reading that an earlier cycle recorded.

#### Product behavior to decide (ranked)

| Id | Finding | Reproduction in contract terms | Note |
|---|---|---|---|
| F-01 | An invalid item vanishes from the session without a signal | Delete `context/ontology/roles/reviewer.json` and commit. `validate` reports `ontology.unresolved-reference` three times. A new stdio session: the briefing index has no line for the process and no word about an invalid item; `get_context(task="triage a new ticket")` returns four entries without the process, `diagnostics` `[]`, `isError` false. Only `processkit:health` says `degraded`. The process appears as an invalid entry only when the task contains the words of its label value ("ticket handling") | PK-CONT-011 and PK-CONT-018 ask for the invalid item "in results that would have included it". Readings N-09 and N-24 of PK1-P3 drop the spec-derived bases. For an agent this is the worst case: one broken reference removes the whole process, and the agent works without it |
| F-02 | Triggers in sentence form validate and never match | Set `spec.triggers` of the process to the triggers of the frozen worked example (`"Working on a ticket from the issue tracker"`, `"Triaging or closing a ticket"`). `validate` is clean. `get context --task "triage a new ticket" --kind ProcessSpecification` and `--task "close the ticket"` return no entry. Only a task that contains all eight words matches | The rule is `matching.bases.trigger` of `mcp-context-serving@v1` (every word of the trigger occurs in the task). The templates say "Replace with a situation in which an agent must apply this standard" and the frozen example uses sentences, so an agent that drafts from natural language writes triggers that are dead. There is no stemming: `ticket` does not match "tickets", so the example declares both. No warning exists |
| F-03 | `ontology.invalid-reference` names the wrong cause | Add `"Role/triager"` to `states[0].references`. Message: "The reference is not of the form `<Kind>/<name>` or `<Kind>/<namespace>/<name>`", fix: "Use a typed reference, not a file path or link." The reference has that form; the kind is not allowed in this field (Standard, Skill, MCPServer only) | The `constraint` member points at the pattern, so the fact is reachable, but the message misleads |
| F-04 | A schema violation does not say what is allowed, and nothing prints a schema | Set an input `class` to `"ticket"`: "The value violates the schema: keyword enum." Give an input both `ref` and `artifact`: "keyword not." `constraint` is a URL under `schemas.projectious.work`. `processkit explain Gate` prints that URL only; `create --dry-run` prints the target path only | An agent without network access must find the schema files inside the installed package. The allowed values in the message, or a command that prints a schema or a template, would close this |
| F-05 | No template for Role, Container, Binding | `processkit create role triager` fails with `content-kinds.no-template`; fix: "Write the file by hand at the kind's location." The location and the required members (`spec.responsibilities`) are not named | Reading E-01 of PK1-P2. Every process needs Roles, so every author meets this in the first minutes |
| F-06 | Every level carries the references of the whole item | `get proc ticket-handling --section in-review -o json`: `data` is 6330 bytes, of which `status.references` (36 entries of all states) is 3741. At level 0 it is 3741 of 4732 bytes | PK-PROC-005 wants an agent in one state to load "only what that state requires". `get_context` entries do not carry `status.references`, so the cost is in `get` and `describe` |
| F-07 | A file outside the declared locations is silent | Commit `context/workitems/tkt-1.json` of kind `WorkItem`. `validate` exits 0 with no diagnostic; `validate -f context/workitems/tkt-1.json` fails with `storage.undeclared-path` | This follows PK-STORE-002 (no scanning of undeclared paths) and nothing is served. An agent that stores a ticket in the wrong directory still gets no feedback. A warning for unknown directories below the content directory would need a contract change |
| F-08 | `validate PATH` is read as a kind | `processkit validate context/workitems/tkt-1.json`: `content-kinds.unknown-kind: No kind is named context.` The fix text does not mention `-f` | Small |

#### What an agent gets wrong when it drafts from natural language

These are correct rejections; the list says where the description and
the contract pull apart.

1. Gate outcomes as fields. "passed, failed, waived" and the parts of a
   waiver are vocabulary of PK-PROC-010, not members. `outcomes` on a
   Gate or `reason` in `waiver` is `ontology.unknown-field`. The
   example states them in `guidance`.
2. "A closed ticket can be reopened." A terminal state has no outgoing
   transition (`content-kinds.process-terminal-transition`). The
   example reopens from `resolved` and records the reason as a
   DecisionRecord.
3. A list of Roles in `spec`. Roles are items; `spec.roles` is
   `ontology.unknown-field`. A Role used in a transition and not stored
   is `ontology.unresolved-reference`, once per use.
4. Bare names where a typed reference is required (`"reviewer"` in
   `roles`): `ontology.invalid-reference`.
5. A state without a way in: `content-kinds.process-unreachable-state`.
   A clear diagnostic.
6. A profile that `processkit.toml` does not declare:
   `content-kinds.undeclared-profile`, with a fix that names the key.
7. Where the work of a state belongs. Nothing in the contract says
   whether `intent` describes the work in the state or the work that
   leads to it. The example chose "in the state" and says so.
8. Gate evidence that names an artifact of a later state is accepted
   (reading IL1-04 of PK1-P2): `triage-complete` may cite
   `pull-request` without a diagnostic.

#### Smaller observations

- With a profile filter, every item with profile `*` matches on basis
  `profile`, whatever the task says. `get context --task "update the
  release notes" --profile support` returns the process and the Skill.
  This is the contract (`matching.bases.profile`). The proof that an
  unrelated task does not return the Skill holds without a profile.
- The `path` basis compares the item's own source path, not the files a
  task touches. A rule such as "when you change `roadmap.yaml`" cannot
  be matched by path (it matters for the conversion below).
- `get roles` shows an empty TITLE column; a Role has no title.
- The briefing index lists Standards, processes, Skills, and MCP
  servers. Roles and DecisionRecords are reachable by `list` and `get`
  only. This is the contract.
- An MCP tool result carries the data twice (`content` text and
  `structuredContent`): 14331 bytes on the wire for 6330 bytes of data.
- The example cannot be validated in place: its directory is not the
  top level of a Git working copy (`storage.not-a-working-copy`). The
  test and the README copy it first.

### Dogfooding: not done

The conversion of this repository and of the standards repository needs
the owner's go-ahead. Nothing in `AGENTS.md`, `CLAUDE.md`, `.claude/`,
`.agents/`, `.codex/`, or `.standards/` was touched, and there is no
`.mcp.json`.

Open questions for the owner, before any conversion:

1. This repository runs in harness-only mode since 2026-11-01 and has no
   processkit installation. Dogfooding means running an unreleased
   build (`1.0.0-beta.1.dev.0`) from the source tree as the governance
   server of its own development.
2. F-01 and F-02 decide whether an agent can rely on the server alone.
   With F-01 open, one broken reference removes rules without a signal.
3. The standards repository is the upstream of the company block. Its
   conversion comes first, or the block stays (see "What cannot move").
4. A client that validates tool results offline against the published
   `outputSchema` rejects them (known limitation in `README.md`).

#### What a conversion of this repository would involve

Content directory `context/` (the retired tree is in `archive/`; the
root has no `context/` today), plus `processkit.toml` with profiles such
as `cli`, `library`, and `documentation`.

| Today | Becomes | Remarks |
|---|---|---|
| `AGENTS.md` "Code style and PRs": hard-wrap at 80 columns; Conventional Commits; never `--no-verify`; squash-merge with tests green | Standard `repository-conventions`, `alwaysOn: true`, four rules (for example `REPO-001` to `REPO-004`) | The exemptions (tables, URLs, front matter, code fences) go into a section |
| `AGENTS.md` branching paragraph (GitHub Flow, `lts/v0`, cherry-pick `-x`, `release/vX.Y.Z`) | Standard `branching-local`: an `amend` override of the inherited git-branching Standard that adds the `lts/v0` rules | Needs the standards repository as upstream; until then a complete local Standard |
| `AGENTS.md` "Container": never edit `.devcontainer/Dockerfile`; `apiVersion` locked through v1.x; `_find_lib()` and `os.chdir()` | Standard `dev-container`, not always on, triggers such as `dockerfile`, `devcontainer`, `apiversion`, `smoke test` | A path match on `.devcontainer/` is not possible (see "Smaller observations") |
| `AGENTS.md` "About" and "Setup" | Documents through a `[[document-sources]]` table, or two lines that stay in `AGENTS.md` | Orientation, not rules |
| Rules that are stated only in task briefs today, for example "never edit a frozen `spec/` version" | Rules of `repository-conventions` | Today no file that an agent loads states them |
| `.claude/skills/standard-*` and `.agents/skills/standard-*` (12 generated skills, one per company standard group) | Nothing local. Each is a pointer to a company standard; with the standards repository as `[[upstream]]`, the Standards arrive by `fetch` and `lock` and are found by `get_context` | The "Use when ..." descriptions must become word-set triggers (F-02) |
| A local skill, if one is added later | Skill under `context/skills/<name>/` with `skill.json` | The `SKILL.md` stays as it is (PK-SKILL-015) |
| ADRs in `docs/adr/` (3 files) | DecisionRecords under `context/decisions/`, linked from the Standards by `spec.decisions` | Front matter must carry every field (PK-DEC-005) |
| The development process of a roadmap phase (baseline, plan, review, implement, verify, close) | ProcessSpecification `roadmap-phase`, `workItemType: roadmap-item`, Roles such as `integration-owner`, `implementer`, `plan-reviewer`, `verifier`; Gates for plan review and verification rounds | The instances stay in `roadmap.yaml` and `dev-notes/`; processkit stores none |
| `CLAUDE.md` (pointer to `AGENTS.md`) | Stays as a pointer, or shrinks to one line that names the server | Harnesses load it before any MCP server |
| Instruction and skill files as the delivery path | One `.mcp.json` entry (below) and the equivalent for Codex | The briefing replaces the always-on text; `get_context` replaces skill discovery |

The `.mcp.json` entry that would replace the instruction files:

```json
{
  "mcpServers": {
    "processkit": {
      "command": "uv",
      "args": ["run", "processkit", "mcp", "serve", "--stdio"]
    }
  }
}
```

#### What cannot move, and why

- **The generated company-standards block in `AGENTS.md`** (between
  `BEGIN COMPANY_STANDARDS` and `END COMPANY_STANDARDS`) and the
  vendored `.standards/` tree with the generated `standard-*` skills.
  `standards.py` of the standards repository writes them, and
  `python3 .standards/standards.py check` fails when they are edited or
  removed. They are owned by another repository. They can go only after
  that repository publishes its standards as processkit content and
  stops generating the block; then the two always-on parts
  (communication, execution budget) arrive as inherited always-on
  Standards in the briefing.
- **Harness configuration**: `.claude/settings.json` and
  `.codex/hooks.json` hold hooks that aibox manages. They are
  configuration of the harness, not governance content, and no content
  kind holds them.
- **The bootstrap itself**: a harness must learn about the server from
  a file it reads before it connects. One registration file per harness
  remains.

### Decisions and defaults applied

- Flat locations and file-written Roles (readings N-03 and E-01 of
  `dev-notes/cycles/PK1-P2/plan-amendments.md`).
- Gate evidence names artifacts of the transition's `from` state, so the
  example satisfies both the numbered requirement and the narrower
  wording of `interfaces.yaml` (reading IL1-04).
- The negative test for an invalid process asserts that it is never
  served as valid. It does not assert that the process is absent from
  `get_context` (F-01), so a later correction does not break the proof.
