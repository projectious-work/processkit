# Journeys

> **Prerelease.** This page describes processkit v1, which is under
> development and not published. The supported release line is v0.x
> (`lts/v0`).

The release has seven acceptance journeys
([verification-and-release.md](../v1/verification-and-release.md)).
This page gives each one as a task you can repeat, with the output of
the run for this guide. Environment and conventions:
[How this guide was verified](README.md#how-this-guide-was-verified).

Prerequisites: the `processkit` command, Git, and a Git identity
(`git config user.name` and `user.email`). Without an identity every
`git commit` step below fails with "Author identity unknown" (exit
code 128); the `processkit` commands do not need it. Journey 3 also
needs a clone of the processkit repository, because the example it
copies is not part of the installed package.

A release candidate must pass these journeys from its exact, signed
artifacts on every supported platform. That has not happened: this
page records one run of an unsigned wheel on Linux arm64. It is
documentation, not release evidence.

| Journey | Result of the run for this guide |
|---|---|
| [1. Install and initialize](#1-install-a-release-and-initialize-a-governing-repository) | ran; the release was checked for integrity only, because nothing is signed |
| [2. Create from templates](#2-create-a-standard-a-skill-and-an-mcp-server-entry) | ran |
| [3. Define a process](#3-define-a-ticket-handling-process-and-serve-it-per-state) | ran with the stored result of the agent's work; a live agent session was not run |
| [4. Inherit from two levels](#4-inherit-from-two-governing-levels) | ran with local Git sources; `https` and `ssh` sources not verified in this release |
| [5. Connect a harness over stdio](#5-connect-a-harness-over-stdio) | ran with a raw MCP client; harness sessions not verified in this release |
| [6. Shared server with two principals](#6-run-the-shared-server-for-two-principals) | ran with local certificates and a local test issuer; a real identity provider not verified in this release |
| [7. Cache hit and invalidation](#7-repeat-a-request-and-change-one-input) | ran |

## 1. Install a release and initialize a governing repository

Build, check, and install the wheel as [Install](install.md) describes.
The integrity check and the version check of the run:

```sh
sha256sum -c SHA256SUMS
processkit version
```

```text
processkit-1.0.0b1.dev0-py3-none-any.whl: OK
...
release: 1.0.0-beta.1.dev.0
sourceCommit: 7c54ca3440dd191467f3d51d4777ec61b9611b92
```

Not verified in this release: the signature of the artifact. Nothing
is signed yet, so the release is not a verified release in the sense of
the journey.

Initialize an empty repository:

```sh
mkdir governing && cd governing
git init -b main
processkit init --governing --yes
```

```text
Plan for init in ~/governing:
  create .gitignore
  create processkit.toml
create .gitignore
create processkit.toml
```

The result is `processkit.toml`, an empty directory `context/`, and a
managed block in `.gitignore`:

```text
# BEGIN processkit (managed block; do not edit)
/.processkit/
# END processkit
```

An empty repository is valid:

```sh
processkit validate
```

```text
outcome: valid
```

Observed: `processkit init --governing` and `processkit init --project`
write the same two files. A second `init` in the same directory ends
with `cli.already-initialized` and exit code 4.

## 2. Create a Standard, a Skill, and an MCP server entry

In the repository of journey 1:

```sh
processkit create standard git-branching
processkit create skill triage-ticket
processkit create mcpserver issue-tracker
```

```text
Plan for create in ~/governing:
  create context/standards/git-branching.json
create context/standards/git-branching.json
Plan for create in ~/governing:
  create context/skills/triage-ticket/SKILL.md
  create context/skills/triage-ticket/skill.json
create context/skills/triage-ticket/SKILL.md
create context/skills/triage-ticket/skill.json
Plan for create in ~/governing:
  create context/mcp-servers/issue-tracker.json
create context/mcp-servers/issue-tracker.json
```

A plan that only creates files needs no confirmation. The templates
are valid as they are:

```sh
processkit validate
```

```text
valid Standard/root/git-branching
valid Skill/root/triage-ticket
valid MCPServer/root/issue-tracker
outcome: valid
```

The exit code is 0. The templates hold placeholder text ("Replace with
..."). Replace it before you rely on the items; in particular, the
placeholder trigger is a sentence and never matches a task
([Authoring](authoring.md#triggers-are-word-sets)).

Templates exist for Standard, ProcessSpecification, Skill, MCPServer,
and DecisionRecord. For the other kinds, `create` ends with
`content-kinds.no-template` (exit code 2); write those files by hand
([Authoring](authoring.md#roles-containers-and-bindings-by-hand)).

## 3. Define a ticket-handling process and serve it per state

The journey: a team describes its ticket handling in natural language,
an agent writes a ProcessSpecification with the ontology, processkit
validates it and serves it state by state.

The result of the agent's part is stored in the repository as the
worked example [`examples/ticket-handling/`](../../examples/ticket-handling/README.md).
Its README has the description as the team states it and maps every
sentence to a concept and a field. A live agent session that drafts the
process was not run for this guide (not verified in this release); the
steps below replay the stored result.

Copy the example into a repository of its own. The example is a
directory of the processkit source repository and is not installed
with the wheel, so run the first command at the top level of a clone.
It cannot be validated in place, because its directory is not the top
level of a Git working copy (`storage.not-a-working-copy`).

```sh
# at the top level of a clone of the processkit repository
cp -r examples/ticket-handling ~/ticket-handling
cd ~/ticket-handling
git init -b main && git add -A && git commit -m "ticket-handling example"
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

Validation is what makes an agent's draft safe to use. A transition to
a state that does not exist is reported with the file, the pointer,
and the requirement:

```text
error: content-kinds.process-unknown-state: The state accepted is not declared.
  at: context/processes/ticket-handling.json /spec/stateMachine/transitions/0/to
  constraint: PK-PROC-007
  fix: Name a declared state id.
```

The exit code is then 1. A ticket stored as content, that is, a file
of the instance kind `WorkItem` in a content directory, is rejected
with `ontology.instance-kind`: processkit stores the process, never a
ticket. A kind that the ontology does not have, such as `Ticket`, is
reported differently: as a draft (`processkit validate -f -`) it is
`content-kinds.unknown-kind`, and as a file in the directory of
another kind it is `storage.location-mismatch`.

Serve the process per state. Level 0 is the summary, level 1 the
outline, level 2 with `--section` one state in full:

```sh
processkit get processspecifications
processkit get proc ticket-handling --level 0
processkit get proc ticket-handling
processkit get proc ticket-handling --section new
```

```text
NAME             NAMESPACE  KIND                  VALID  TITLE
ticket-handling  root       ProcessSpecification  valid  Ticket handling
```

The start of the output for the state `new` (level 2):

```text
"disclosure":
  "level": 2
  "section":
    "artifacts":
      - "description": "A comment on the ticket with the reproduction result, the severity, the priority, and the reasons."
        "direction": "produced"
        "name": "triage-note"
        "title": "Triage note"
    "description": "The reporter created the ticket. Nobody has assessed it yet."
    ...
    "id": "new"
    ...
    "intent": "Assess the ticket: reproduce it, classify it, set severity and priority, and assign it or reject it."
    "references":
      - "Standard/ticket-triage"
      - "Skill/triage-ticket"
      - "MCPServer/issue-tracker"
    "title": "New"
    "transitions":
      - "from": "new"
        "gates":
          - "authority":
              - "Role/triager"
            "blocking": true
            ...
            "id": "triage-complete"
```

The section holds that state, the transitions that leave it, and their
Gates in full, and the text of no other state. An agent in one state
loads what that state needs.

Known limitation: at every level, `get` and `describe` also return
`status.references` for the whole item (36 entries here), which is more
than half of the bytes at level 0.

## 4. Inherit from two governing levels

A project inherits from a team repository, which inherits from a
company repository. All three were local Git repositories here. Not
verified in this release: sources over `https` and `ssh`, and a source
that needs authentication.

The company repository has one Standard, `api-design` 1.0.0, with the
rules `API-001` (MUST) and `API-002` (SHOULD):

```sh
mkdir -p /srv/git/company && cd /srv/git/company
git init -b main
processkit init --governing --yes
mkdir -p context/standards
```

Write `context/standards/api-design.json`:

```json
{
  "apiVersion": "processkit.projectious.work/v1",
  "kind": "Standard",
  "metadata": {
    "name": "api-design"
  },
  "spec": {
    "applicability": {
      "profiles": ["*"]
    },
    "owner": "Platform team",
    "references": [],
    "rules": [
      {"id": "API-001", "level": "MUST", "section": "details", "text": "Version every public API."},
      {"id": "API-002", "level": "SHOULD", "section": "details", "text": "Document every endpoint with an example."}
    ],
    "sections": [
      {"body": "Use a version segment in the path of every public API.", "id": "details", "title": "Details"}
    ],
    "status": "active",
    "summary": "How public APIs are designed.",
    "supersedes": [],
    "title": "API design",
    "triggers": ["api design"],
    "version": "1.0.0"
  }
}
```

```sh
processkit validate
git add -A && git commit -m "Company standards"
```

```text
valid Standard/root/api-design
outcome: valid
```

The team repository adds the Standard `code-review` from the template:

```sh
mkdir -p /srv/git/team && cd /srv/git/team
git init -b main
processkit init --governing --yes
processkit create standard code-review --yes
```

In `context/standards/code-review.json`, set `spec.title` to
`Code review`. Then declare the company as the upstream by appending
the `[[upstream]]` table to `processkit.toml`, so that the file reads:

```toml
schema-version = 1

[content]
directory = "context"

[[upstream]]
name = "company"
source = "/srv/git/company"
ref = "main"
```

Commit both changes. Until the lock exists, validation fails with
exit code 1:

```sh
git add -A && git commit -m "Team standard, company upstream"
processkit validate
```

```text
error: inheritance.lock-outdated: processkit.lock does not match the declared upstreams.
  at: processkit.lock
  fix: Run processkit fetch, then processkit lock.
valid Standard/root/code-review
outcome: invalid
```

Fetch, then lock, in the team repository:

```sh
processkit fetch
processkit lock
git add processkit.lock && git commit -m "Lock the company upstream"
```

```text
fetch: listing refs of /srv/git/company
fetch: reading /srv/git/company
resolved company main c330817037a61c19e928dc8bc85bd70735d8fcdc
fetched c330817037a61c19e928dc8bc85bd70735d8fcdc /srv/git/company (for company)
added Standard/api-design
Plan for lock in /srv/git/team:
  create processkit.lock
create processkit.lock
```

The project repository declares only the team:

```sh
mkdir -p /srv/git/project && cd /srv/git/project
git init -b main
processkit init --project --yes
```

Add to its `processkit.toml`:

```toml
[[upstream]]
name = "team"
source = "/srv/git/team"
ref = "main"
```

```sh
git add -A && git commit -m "Declare the team upstream"
processkit fetch
processkit lock
git add processkit.lock && git commit -m "Lock the upstreams"
```

```text
fetch: listing refs of /srv/git/team
fetch: reading /srv/git/team
fetch: reading /srv/git/company
resolved team main 91b7be88f9fa7595052a4698e8482597b2b4f7e6
fetched c330817037a61c19e928dc8bc85bd70735d8fcdc /srv/git/company (for team/company)
fetched 91b7be88f9fa7595052a4698e8482597b2b4f7e6 /srv/git/team (for team)
added Standard/api-design
added Standard/code-review
Plan for lock in /srv/git/project:
  create processkit.lock
create processkit.lock
```

`fetch` followed the team's lock to the company. The lock has one
entry per level; the company is `team/company`:

```json
{
  "apiVersion": "lock.processkit.projectious.work/v1",
  "kind": "Lock",
  "upstreams": [
    {
      "commit": "91b7be88f9fa7595052a4698e8482597b2b4f7e6",
      "digest": "sha256:21553183eae3af5a3d82c2ce05cb1548379d1044e0209df0568fb7e6af9cc016",
      "name": "team",
      "ref": "main",
      "source": "/srv/git/team"
    },
    {
      "commit": "c330817037a61c19e928dc8bc85bd70735d8fcdc",
      "digest": "sha256:17702b577a3c8f1b9963d4df82728b8588b63f98d26629901acf0188770fa801",
      "name": "team/company",
      "ref": "main",
      "source": "/srv/git/company"
    }
  ]
}
```

The project has no content of its own yet, and both Standards are
served. The column `ORIGIN` of `-o wide` names the level (other columns
cut here):

```sh
processkit validate
processkit get standards -o wide
```

```text
valid Standard/root/api-design
valid Standard/root/code-review
outcome: valid
NAME         NAMESPACE  KIND      VALID  TITLE        ...  ORIGIN
api-design   root       Standard  valid  API design   ...  team/company
code-review  root       Standard  valid  Code review  ...  team
```

Override one rule. The project needs `API-002` as a MUST. It adds
`context/standards/api-design.json` with an amending override and
nothing else:

```json
{
  "apiVersion": "processkit.projectious.work/v1",
  "kind": "Standard",
  "metadata": {
    "name": "api-design"
  },
  "spec": {
    "overrides": {
      "effect": "amend",
      "name": "api-design",
      "reason": "This project publishes a public API; examples are mandatory.",
      "ruleLevels": [
        {
          "level": "MUST",
          "rule": "API-002"
        }
      ],
      "upstream": "team",
      "version": "1.0.0"
    }
  }
}
```

`upstream` is the upstream that this repository declares (`team`), not
the level that wrote the item. With `"team/company"` the run for this
guide got:

```text
error: inheritance.override-target-not-found: The upstream team/company does not provide the item api-design.
  at: context/standards/api-design.json /spec/overrides/upstream
  fix: Name the declared upstream that provides the item.
```

With `"team"`:

```sh
processkit validate
git add -A && git commit -m "Raise API-002 to MUST"
processkit describe standard api-design -o yaml
```

```text
valid Standard/root/api-design
valid Standard/root/code-review
outcome: valid
```

`describe` explains the provenance of the result: where the item comes
from, and which override changed it, declared where and why.

```text
      "provenance":
        "origin":
          "commit": "c330817037a61c19e928dc8bc85bd70735d8fcdc"
          "path": "context/standards/api-design.json"
          "source": "/srv/git/company"
          "upstream": "team/company"
        "overrides":
          - "declaredAt":
              "commit": "056d202571e08d08587378aefa5bfd034374b800"
              "path": "context/standards/api-design.json"
              "source": null
              "upstream": null
            "effect": "amend"
            "name": "api-design"
            "reason": "This project publishes a public API; examples are mandatory."
            "stale": false
            "upstream": "team"
            "version": "1.0.0"
        "restricted": false
```

The served Standard has both rules as MUST
(`processkit get standard api-design -o json`, member
`data.spec.rules`):

```json
[
  {"id": "API-001", "level": "MUST", "section": "details", "text": "Version every public API."},
  {"id": "API-002", "level": "MUST", "section": "details", "text": "Document every endpoint with an example."}
]
```

To review upstream changes later, run `processkit fetch`, then
`processkit lock --update --dry-run`. It prints the change summary and
writes nothing. For this run the company published `api-design` 1.1.0
(the member `spec.version` of its `api-design.json` changed from
`1.0.0` to `1.1.0`, nothing else), and the team updated its lock:

```sh
cd /srv/git/company
# edit context/standards/api-design.json: "version": "1.1.0"
processkit validate
git add -A && git commit -m "api-design 1.1.0"

cd /srv/git/team
processkit fetch
processkit lock --update --yes
git add processkit.lock && git commit -m "Update the company lock"

cd /srv/git/project
processkit fetch
processkit lock --update --dry-run
```

The last command printed, in the project:

```text
changed Standard/api-design
Plan for lock in /srv/git/project:
  replace processkit.lock
```

`processkit lock --update --yes` then writes the lock. The override of
the project still names version 1.0.0, so validation asks for a
review, with exit code 1:

```text
error: inheritance.override-stale: The override names version 1.0.0, but the upstream item has version 1.1.0.
  at: context/standards/api-design.json /spec/overrides/version
  fix: Review the upstream change and update spec.overrides.version.
```

## 5. Connect a harness over stdio

The repository of journey 3 has no `AGENTS.md`, no `CLAUDE.md`, no
skill directory of a harness, and no `.mcp.json`. Everything the agent
learns comes from the server.

How to register the server in a harness: [MCP setup](mcp-setup.md).
Not verified in this release: a session of a harness that calls the
tools. The run for this guide used a raw client that writes JSON-RPC
lines to `processkit mcp serve --stdio`, as in the
[quick start](quick-start.md#5-serve-it-over-stdio).

The briefing, from the `initialize` result (2130 bytes; index lines cut
here):

```text
# processkit briefing

Revision: 37d0ee5e8ffe614e9e19454b57ad3c0ca79a22eb

## Always-on rules

### Ticket ground rules (Standard/root/ticket-ground-rules 1.0.0)
- TKT-001 MUST: Keep every ticket, its state, and its history in the issue tracker. Never store a ticket, a gate outcome, or a waiver in this repository.
- TKT-002 MUST: Move a ticket only through a transition that the ticket-handling process declares, and only when you hold a Role of that transition.
- TKT-003 MUST NOT: Write passwords, access tokens, or personal data of customers into a ticket.
- TKT-004 MUST NOT: Reopen a closed ticket. Open a new ticket and link the closed one.
- TKT-005 SHOULD: Name the ticket in every pull request that belongs to it.

## Index

- Standard/root/definition-of-done: Definition of done for tickets - ...
- Standard/root/ticket-ground-rules: Ticket ground rules - ...
- Standard/root/ticket-triage: Ticket triage - ...
- ProcessSpecification/root/ticket-handling: Ticket handling - ...
- Skill/root/triage-ticket: Triage a ticket - ...
- MCPServer/root/issue-tracker: Issue tracker - ...

## Start of a task

Call get_context at the start of every task, with the task
description and, when known, profiles and paths. Use get to load more
detail one level at a time.
```

`get_context` with `{"task": "triage a new ticket"}` returned the
applicable rules, the process, the Skill, and the tracker entry, each
with its basis. The same result from the CLI:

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

The tool `get` with `{"kind": "ProcessSpecification", "name":
"ticket-handling", "level": 2, "section": "new"}` returned the state
`new` with its two transitions (to `triaged` and to `rejected`). The
repository was unchanged after the session (`git status` empty).

Known limitation, open decision: the `mcp` Python SDK client could
initialize and list the six tools, and then rejected every tool result.
See [MCP setup](mcp-setup.md#known-limitation-clients-that-validate-tool-results).
For such a client this journey does not pass.

## 6. Run the shared server for two principals

Two principals with different Bindings receive different context from
one server: `alice` authenticates with an OpenID Connect token and is
in the group `engineering@example.com`; `bob` authenticates with a
client certificate and is in the group `support`.

What was real in this run: the installed program with the extra
`server` on CPython 3.13.5, certificates made with OpenSSL 3.5.7, `curl`
as the client. What was a stand-in: the identity provider. The tokens
came from the test issuer of the unit-test fixtures
(`tests/fakes/identity.py`), started as a local HTTPS process. A real
identity provider is not verified in this release. The run was on
Linux arm64 only.

The complete procedure, with the certificate commands and the operator
file, is in [Shared server](shared-server.md). The observed results:

The repository has two Containers, one Role, two Bindings, and one
always-on Standard per Container:

```text
valid Standard/engineering/code-review
valid Standard/support/ticket-triage
valid Container/root/engineering
valid Container/root/support
valid Role/root/standards-reader
valid Binding/root/engineering-reads-standards
valid Binding/root/support-reads-standards
outcome: valid
```

The server starts and is healthy:

```sh
curl -sS --cacert pki/server-ca.pem https://127.0.0.1:8443/healthz
```

```text
{"state":"healthy"}
```

A request without a credential, and one with an expired token:

```text
{"jsonrpc":"2.0","id":null,"error":{"code":-32600,"message":"The request is not authenticated.","data":{"code":"access.unauthenticated"}}}
```

Both have HTTP status 401. The tool `list` for the kind `Standard`, and
`get_context` for the task "review a change":

| Principal | `list` | `get_context` |
|---|---|---|
| `alice` (token) | `engineering/code-review` | `engineering/code-review` |
| `bob` (client certificate) | `support/ticket-triage` | `support/ticket-triage` |

The briefing differs in the same way. For `alice`:

```text
## Always-on rules

### Code review (Standard/engineering/code-review 1.0.0)
- CO-001 MUST: A second person reviews every change.

## Index

- Standard/engineering/code-review: Code review - Code review rules.
```

For `bob`:

```text
## Always-on rules

### Ticket triage (Standard/support/ticket-triage 1.0.0)
- TI-001 MUST: Answer every new ticket within one working day.

## Index

- Standard/support/ticket-triage: Ticket triage - Ticket triage rules.
```

A forbidden item looks like a missing one. `bob` asks for the Standard
of the engineering Container, then for a name that does not exist. Both
answers have `isError` true and the same diagnostic, apart from the
name:

```text
mcp-context-serving.item-not-found: No item Standard/engineering/code-review is available.
mcp-context-serving.item-not-found: No item Standard/engineering/no-such-item is available.
```

The server logs every decision. Two records of one `list` call of
`alice` (times and correlation IDs cut):

```text
{"component": "access", "event": "access.decision", "fields": {"binding": "Binding/engineering-reads-standards", "kind": "Standard", "name": "code-review", "namespace": "engineering", "outcome": "allow", "principal": {"authenticator": "oidc", "groups": ["engineering@example.com"], "user": "alice"}, "verb": "list"}, "level": "info", "message": "access allow", "operation": "list"}
{"component": "access", "event": "access.decision", "fields": {"binding": null, "kind": "Standard", "name": "ticket-triage", "namespace": "support", "outcome": "deny", "principal": {"authenticator": "oidc", "groups": ["engineering@example.com"], "user": "alice"}, "verb": "list"}, "level": "info", "message": "access deny", "operation": "list"}
```

SIGTERM ended the server with exit code 0.

## 7. Repeat a request and change one input

In the repository of the [quick start](quick-start.md), one stdio
session sends the same `get_context` call twice (level 1), then the
rule `CM-001` is edited and committed, then the call is sent a third
time. The server runs with `--log-level info`.

Observed per call (digests cut to twelve characters):

| Call | Revision | Generation | Cache key | Text of `CM-001` |
|---|---|---|---|---|
| 1 | `e1693161efa4` | `sha256:bd6cb68327e4` | `sha256:14b4a2bc01f4` | Write every commit message as a Conventional Commit. |
| 2 | `e1693161efa4` | `sha256:bd6cb68327e4` | `sha256:14b4a2bc01f4` | the same |
| 3 | `f7d2c41c9f35` | `sha256:8030b1fd6497` | `sha256:fab5ca3aa406` | Write every commit message as a Conventional Commit in the imperative mood. |

The responses 1 and 2 were byte-identical apart from the JSON-RPC `id`
(3703 bytes each). The server log on standard error (times and
correlation IDs cut):

```text
{"component": "mcp", "event": "mcp-context-serving.cache-miss", "fields": {"cacheKey": "sha256:14b4a2bc01f4...", "tool": "get_context"}, "level": "info", "message": "get_context answered by assembly", "operation": "get_context"}
{"component": "mcp", "event": "mcp-context-serving.cache-hit", "fields": {"cacheKey": "sha256:14b4a2bc01f4...", "tool": "get_context"}, "level": "info", "message": "get_context answered from the cache", "operation": "get_context"}
{"component": "mcp", "event": "mcp-context-serving.cache-miss", "fields": {"cacheKey": "sha256:fab5ca3aa406...", "tool": "get_context"}, "level": "info", "message": "get_context answered by assembly", "operation": "get_context"}
```

To see it yourself without writing a client, send the same request
twice in one session:

```sh
REQUEST='{"jsonrpc":"2.0","id":%d,"method":"tools/call","params":{"name":"get_context","arguments":{"task":"write a commit message"}}}\n'
{
  printf '%s\n' '{"jsonrpc":"2.0","id":0,"method":"initialize","params":{"protocolVersion":"2025-11-25","capabilities":{},"clientInfo":{"name":"demo","version":"0"}}}'
  printf "$REQUEST" 1
  printf "$REQUEST" 2
} | processkit mcp serve --stdio --log-level info > /dev/null
```

Standard error then shows one `cache-miss` and one `cache-hit` with
the same `cacheKey`. The CLI shows the key as well
(`processkit get context --task "write a commit message" -o json`,
member `data.cacheKey`); edit and commit the rule, and the key changes.
The cache lives in the memory of one server process. A new process
starts with an empty cache and computes the same key.
