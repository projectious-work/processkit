# Worked example: ticket handling

A complete governing repository that defines how a team handles tickets.
It was written from the natural-language description below, with the
processkit ontology, and it is validated and served by processkit.

processkit stores the **definition** of the process. It never stores a
ticket, a state of a ticket, a gate outcome, or a waiver. Tickets live in
the issue tracker that the definition names.

The test `tests/unit/examples/test_ticket_handling.py` copies this
directory into a temporary Git repository and proves everything this page
shows.

## The description (the input)

This is what the team said. Nothing else was given.

> 1. We handle bugs and requests as tickets. The tickets live in our
>    issue tracker, not in a repository.
> 2. Anyone can report a ticket. A new ticket waits for triage.
> 3. A triager looks at every new ticket within one working day. The
>    triager reproduces the problem, sets a severity and a priority,
>    writes a short triage note, and assigns the ticket. A duplicate or a
>    ticket that nobody can act on is rejected, with the reason.
> 4. The assignee does the work and opens a pull request. Before the
>    review starts, the pull request names the ticket and the tests pass.
> 5. A reviewer who did not write the change reviews it. The reviewer
>    approves it or sends it back. In an emergency, a triager can waive
>    the review.
> 6. An approved ticket is resolved. The reporter checks the result and
>    confirms, and then the ticket is closed. If the problem is not
>    fixed, the reporter reopens the ticket. If the reporter does not
>    answer for ten working days, a triager closes it.
> 7. A closed ticket stays closed. If the problem comes back, we open a
>    new ticket and link the old one. We decided this because reopened
>    tickets mixed two pieces of work in one history.
> 8. Three things hold in every task: tickets stay in the tracker, nobody
>    moves a ticket through a step that is not theirs, and no passwords,
>    tokens, or customer data go into a ticket.

## From sentences to ontology concepts

| Sentence | Ontology concept | Where it is |
|---|---|---|
| 1 "tickets" | WorkItem (instance side: vocabulary only) | `spec.workItemType: "ticket"` of the process |
| 1 "live in our issue tracker" | Service | `MCPServer/issue-tracker`; `spec.instanceSystem` of the process |
| 2–7, the order of the work | ProcessSpecification with a StateMachine | `context/processes/ticket-handling.json` |
| 2 "a new ticket waits" | State (initial) | `stateMachine.initial: "new"` |
| 3 "a triager", 4 "the assignee", 5 "a reviewer", 2/6 "the reporter" | Role | `context/ontology/roles/*.json`; `transitions[].roles` |
| 3 "looks at ... reproduces ... sets ... assigns" | State with intent and inputs | state `new`: `intent`, `inputs`, `guidance` |
| 3 "within one working day", "severity and priority" | Policy (rules) | `Standard/ticket-triage`, rules `TRI-001` to `TRI-006` |
| 3 the procedure of triage | Skill | `Skill/triage-ticket` (`skill.json`, `SKILL.md`) |
| 3 "writes a short triage note" | Artifact | state `new`: artifact `triage-note`, `produced` |
| 3 "assigns the ticket" | Transition with a Gate | `new` → `triaged`, gate `triage-complete` (`check`) |
| 3 "is rejected, with the reason" | Transition to a terminal State | `new` → `rejected`; rule `TRI-005` |
| 4 "does the work and opens a pull request" | State, Artifact | state `in-progress`: artifact `pull-request` |
| 4 "names the ticket and the tests pass" | Gate with evidence; Policy | `in-progress` → `in-review`, gate `change-ready`; `Standard/definition-of-done` |
| 5 "approves it" | Gate of kind `approval` | `in-review` → `resolved`, gate `review-approved` |
| 5 "or sends it back" | Transition | `in-review` → `in-progress` |
| 5 "a triager can waive the review" | Gate waiver authority | `review-approved`: `waiver.authority: ["Role/triager"]` |
| 6 "the reporter ... confirms" | Gate of kind `approval` | `resolved` → `closed`, gate `reporter-confirmation` |
| 6 "the reporter reopens the ticket" | Transition | `resolved` → `in-progress` |
| 6 "a triager closes it" after ten days | Gate waiver authority | `reporter-confirmation`: `waiver`; `guidance` of `resolved` |
| 7 "a closed ticket stays closed" | State (terminal); Policy | `closed`: `terminal: true`; rule `TKT-004` |
| 7 "we decided this because ..." | DecisionRecord | `DecisionRecord/closed-tickets-stay-closed`; `spec.decisions` |
| 8 "hold in every task" | Policy, always on | `Standard/ticket-ground-rules`, `alwaysOn: true` |

Three points needed a decision that the description did not make:

- **Where the work of a state belongs.** The `intent` and `inputs` of a
  state describe the work done *while a ticket is in that state*. Triage
  is therefore the work of state `new`, and its result is the transition
  to `triaged` or `rejected`.
- **Gate outcomes and waivers are not fields.** A Gate declares its kind,
  validator, authority, evidence, and who may waive it. The outcomes
  (`passed`, `failed`, `waived`) and a waiver (authority, reason, scope,
  expiry or review condition) are recorded on the ticket in the tracker.
  The `guidance` of the states says so; processkit records neither.
- **"Reopen" and a terminal state exclude each other.** A terminal state
  has no outgoing transition, so reopening is a transition from
  `resolved`, and sentence 7 became a rule and a DecisionRecord.

## The files

```text
processkit.toml                                 profiles: engineering, support
context/
  processes/ticket-handling.json                ProcessSpecification
  standards/ticket-ground-rules.json            Standard, always on
  standards/ticket-triage.json                  Standard, profile support
  standards/definition-of-done.json             Standard, profile engineering
  skills/triage-ticket/skill.json               Skill
  skills/triage-ticket/SKILL.md                 its instructions (level 1)
  skills/triage-ticket/references/triage-note.md  an extra file (level 2)
  decisions/closed-tickets-stay-closed.md       DecisionRecord
  mcp-servers/issue-tracker.json                MCPServer catalog entry
  ontology/roles/{reporter,triager,assignee,reviewer}.json   Roles
```

The process has seven states and eight transitions:

```text
new --Accept [triage-complete]--> triaged --Start work--> in-progress
new --Reject--> rejected (terminal)
in-progress --Request review [change-ready]--> in-review
in-review --Request changes--> in-progress
in-review --Approve [review-approved, waivable]--> resolved
resolved --Confirm and close [reporter-confirmation, waivable]--> closed
resolved --Reopen--> in-progress
closed (terminal)
```

The repository needs no Container and no Binding: every item belongs to
the root Container, and nothing here restricts who may read an item. The
tracker URL `https://tracker.example.invalid/` is synthetic. No file
contains a credential.

Triggers are short on purpose. A trigger matches a task when every word
of the trigger occurs in the task, so `triage ticket` matches "triage a
new ticket" and a full sentence as trigger would match almost nothing.

## Try it

processkit needs the top level of a Git working copy, and it serves
committed content. Copy the example into a new repository first:

```sh
cp -R examples/ticket-handling /tmp/ticket-handling
cd /tmp/ticket-handling
git init -q -b main && git add -A && git commit -q -m "ticket handling"
```

From a source checkout, run `processkit` as
`uv run --project /path/to/processkit processkit`. The output below was
observed with release `1.0.0-beta.1.dev.0`. Commit ids and digests differ
in your copy.

### Validate

```sh
processkit validate
```

```text
valid Standard/root/definition-of-done
valid Standard/root/ticket-ground-rules
valid Standard/root/ticket-triage
valid ProcessSpecification/root/ticket-handling
valid Skill/root/triage-ticket
valid MCPServer/root/issue-tracker
valid DecisionRecord/root/closed-tickets-stay-closed
valid Role/root/assignee
valid Role/root/reporter
valid Role/root/reviewer
valid Role/root/triager
outcome: valid
```

The exit code is 0 and standard error is empty. A mistake is reported
with its code, file, pointer, and constraint. For a transition to a state
that does not exist:

```text
error: content-kinds.process-unknown-state: The state accepted is not declared.
  at: context/processes/ticket-handling.json /spec/stateMachine/transitions/0/to
  constraint: PK-PROC-007
  fix: Name a declared state id.
```

A ticket stored as content is rejected:

```text
error: ontology.instance-kind: The kind WorkItem is an instance concept, which processkit does not store.
  at: context/processes/tkt-1.json /kind
  constraint: PK-MODEL-003
  fix: Keep instances in the system that owns them; store definitions only.
```

### Inspect

List, then read one item level by level:

```sh
processkit get processspecifications
processkit get proc ticket-handling --level 0      # summary
processkit get proc ticket-handling                # level 1: the outline
processkit get proc ticket-handling --section in-review   # level 2: one state
processkit describe proc ticket-handling
```

```text
NAME             NAMESPACE  KIND                  VALID  TITLE
ticket-handling  root       ProcessSpecification  valid  Ticket handling
```

Level 0 has the title, summary, triggers, applicability, and version.
Level 1 adds the outline: every state as id, title, and `terminal`, and
every transition with its Roles and the id and title of its Gates.
Excerpt of level 1:

```text
"disclosure":
  "index":
    - "id": "new"
      "title": "New"
    - "id": "triaged"
      "title": "Triaged"
...
      - "from": "in-review"
        "gates":
          - "id": "review-approved"
            "title": "Review approved"
        "roles":
          - "Role/reviewer"
        "title": "Approve"
        "to": "resolved"
```

Level 2 with `--section in-review` returns that one state in full, with
the transitions that leave it and their complete Gates:

```text
"disclosure":
  "level": 2
  "section":
    "artifacts":
      - "direction": "required"
        "name": "pull-request"
        "title": "Pull request"
      - "description": "The approval or the change request of the reviewer on the pull request."
        "direction": "produced"
        "name": "review-record"
        "title": "Review record"
    "description": "A reviewer examines the pull request."
    "guidance": "The reviewer is never the author of the change. Record the outcome of the gate `review-approved` on the ticket as `passed`, `failed`, or `waived`. A waiver states who granted it, the reason, its scope, and when it is reviewed."
    "id": "in-review"
    "inputs":
      - "artifact": "pull-request"
        "class": "working"
        "description": "The pull request under review."
      - "class": "instruction"
        "description": "The criteria of the review."
        "ref": "Standard/definition-of-done"
    "intent": "Review the pull request against the definition of done, then approve it or request changes."
    "references":
      - "Standard/definition-of-done"
    "title": "In review"
    "transitions":
      - "from": "in-review"
        "roles":
          - "Role/reviewer"
        "title": "Request changes"
        "to": "in-progress"
      - "from": "in-review"
        "gates":
          - "authority":
              - "Role/reviewer"
            "blocking": true
            "description": "A second person approved the change."
            "evidence":
              - "artifact": "review-record"
                "description": "Link to the approval on the pull request."
            "id": "review-approved"
            "kind": "approval"
            "title": "Review approved"
            "validator":
              "description": "A reviewer who did not write the change approved the pull request (DOD-003)."
              "standard": "Standard/definition-of-done"
            "waiver":
              "authority":
                - "Role/triager"
        "roles":
          - "Role/reviewer"
        "title": "Approve"
        "to": "resolved"
```

The other kinds work the same way:

```sh
processkit get standard ticket-triage --section priority-matrix
processkit get skill triage-ticket                 # SKILL.md is the body
processkit get skill triage-ticket --section references/triage-note.md
processkit get decisionrecord closed-tickets-stay-closed --section notes
processkit get roles
```

`describe` shows why an item applies. Excerpt:

```text
"applicability":
  "alwaysOn": false
  "labels":
    "process": "ticket-handling"
  "profiles":
    - "*"
  "triggers":
    - "ticket"
    - "tickets"
    - "ticket handling"
    - "triage ticket"
    - "resolve ticket"
    - "review ticket"
    - "close ticket"
  "withinPin": null
```

### Assemble the context of a task

```sh
processkit get context --task "triage a new ticket"
```

```text
NAME                 NAMESPACE  KIND                  TRUST        BASIS
ticket-ground-rules  root       Standard              instruction  always-on, trigger ticket
ticket-triage        root       Standard              instruction  trigger triage ticket
ticket-handling      root       ProcessSpecification  instruction  trigger ticket, trigger triage ticket
triage-ticket        root       Skill                 instruction  trigger triage ticket
issue-tracker        root       MCPServer             reference    trigger ticket
```

An unrelated task gets the always-on rules and nothing else:

```sh
processkit get context --task "update the release notes"
```

```text
NAME                 NAMESPACE  KIND      TRUST        BASIS
ticket-ground-rules  root       Standard  instruction  always-on
```

A profile narrows the result. The triage Standard and the Skill apply to
the profile `support` only:

```sh
processkit get context --task "triage a new ticket" --profile engineering
```

```text
NAME                 NAMESPACE  KIND                  TRUST        BASIS
ticket-ground-rules  root       Standard              instruction  always-on, profile *, trigger ticket
definition-of-done   root       Standard              instruction  profile engineering
ticket-handling      root       ProcessSpecification  instruction  profile *, trigger ticket, trigger triage ticket
issue-tracker        root       MCPServer             reference    trigger ticket
excluded (profile): Standard/root/ticket-triage
excluded (profile): Skill/root/triage-ticket
```

Add `--level 1` for the working content (rules, outline, skill
instructions) and `-o json` for the result envelope.

### Serve it to a harness

```sh
processkit mcp serve --stdio
```

The server speaks MCP over standard input and output, is read-only, and
opens no network connection. The harness needs no instruction file and no
skill file. A harness that reads `.mcp.json` registers the server like
this (an illustration; this file is not part of the example):

```json
{
  "mcpServers": {
    "processkit": {
      "command": "processkit",
      "args": ["mcp", "serve", "--stdio", "--root", "/tmp/ticket-handling"]
    }
  }
}
```

At connection, the server returns this briefing as MCP server
instructions (2130 bytes; lines of the index shortened here):

```text
# processkit briefing

Revision: 4c58aa4b6cfab1932ce53f890abe2a055f5930b9

## Always-on rules

### Ticket ground rules (Standard/root/ticket-ground-rules 1.0.0)
- TKT-001 MUST: Keep every ticket, its state, and its history in the issue tracker. Never store a ticket, a gate outcome, or a waiver in this repository.
- TKT-002 MUST: Move a ticket only through a transition that the ticket-handling process declares, and only when you hold a Role of that transition.
- TKT-003 MUST NOT: Write passwords, access tokens, or personal data of customers into a ticket.
- TKT-004 MUST NOT: Reopen a closed ticket. Open a new ticket and link the closed one.
- TKT-005 SHOULD: Name the ticket in every pull request that belongs to it.

## Index

- Standard/root/definition-of-done: Definition of done for tickets - What must be true ...
- Standard/root/ticket-ground-rules: Ticket ground rules - The rules that hold in every task ...
- Standard/root/ticket-triage: Ticket triage - How a triager assesses a new ticket: ...
- ProcessSpecification/root/ticket-handling: Ticket handling - How a ticket moves from report to closure: ...
- Skill/root/triage-ticket: Triage a ticket - Assess one new ticket: ...
- MCPServer/root/issue-tracker: Issue tracker - The issue tracker that holds every ticket, ...

## Start of a task

Call get_context at the start of every task, with the task
description and, when known, profiles and paths. Use get to load more
detail one level at a time.
```

The agent then calls the tools. `get_context` with
`{"task": "triage a new ticket"}` returns the five entries shown above;
`get` with `{"kind": "ProcessSpecification", "name": "ticket-handling",
"level": 2, "section": "new"}` returns the state `new`.

A repeated request is answered from the cache with the same bytes. A
committed change gives a new generation and a new cache key. With
`--log-level info`, the server log on standard error shows it (fields
shortened):

```text
{"event": "mcp-context-serving.cache-miss", "fields": {"cacheKey": "sha256:49836f14...", "tool": "get_context"}, "message": "get_context answered by assembly", ...}
{"event": "mcp-context-serving.cache-hit", "fields": {"cacheKey": "sha256:49836f14...", "tool": "get_context"}, "message": "get_context answered from the cache", ...}
```

## What processkit does not do here

- It does not create, store, or track a ticket. A file of kind `WorkItem`
  at a content location fails validation with `ontology.instance-kind`;
  a file outside the declared locations is never read.
- It does not evaluate a Gate and does not record an outcome or a waiver.
- It does not connect to `MCPServer/issue-tracker`. The entry is
  information for agents and people.
- It does not run `Skill/triage-ticket`. It returns the instructions.
