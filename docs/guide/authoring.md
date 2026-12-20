# Authoring content

> **Prerelease.** This page describes processkit v1, which is under
> development and not published. The supported release line is v0.x
> (`lts/v0`).

How to write items that validate, are served, and match the tasks you
mean. For the model see [Concepts](concepts.md); a complete repository
to copy from is
[`examples/ticket-handling/`](../../examples/ticket-handling/README.md).

## Declared locations

processkit reads an item only at the location of its kind, below the
content directory (default `context`):

| Kind | Type names | Location | Format | Template |
|---|---|---|---|---|
| `Standard` | `standard`, `standards`, `std` | `standards/<name>.json` | JSON | yes |
| `ProcessSpecification` | `processspecification`, `processspecifications`, `proc` | `processes/<name>.json` | JSON | yes |
| `Skill` | `skill`, `skills`, `sk` | `skills/<name>/skill.json` and `SKILL.md` | JSON and Markdown | yes |
| `MCPServer` | `mcpserver`, `mcpservers`, `mcp` | `mcp-servers/<name>.json` | JSON | yes |
| `DecisionRecord` | `decisionrecord`, `decisionrecords`, `dr` | `decisions/<name>.md` | Markdown with front matter | yes |
| `Document` | `document`, `documents`, `doc` | the directories of `[[document-sources]]` in `processkit.toml` | Markdown | no |
| `Container` | `container`, `containers`, `ctr` | `ontology/containers/<name>.json` | JSON | no |
| `Role` | `role`, `roles`, `rl` | `ontology/roles/<name>.json` | JSON | no |
| `Binding` | `binding`, `bindings`, `bd` | `ontology/bindings/<name>.json` | JSON | no |
| `OntologyExtension` | `ontologyextension`, `ontologyextensions`, `ext` | `ontology/extensions/<name>.json` | JSON | no |

The generated table is [kinds.md](../reference/kinds.md). Three rules
follow from it:

- The file name stem equals `metadata.name`. Otherwise validation
  reports `storage.location-mismatch`.
- A name is lower case with hyphens (`^[a-z][a-z0-9]*(?:-[a-z0-9]+)*$`),
  at most 80 characters.
- The namespace is not part of the path. One kind cannot hold two items
  with the same name, also not in different namespaces
  (`ontology.duplicate-name`). This is an interim reading; the decision
  is open.

### A file outside the declared locations is silent

Known limitation. processkit does not scan directories it does not
know. A file at `context/workitems/tkt-1.json` is never read:

```sh
processkit validate
```

```text
...
outcome: valid
```

Nothing warns you that the file is ignored. Name the file to find out:

```sh
processkit validate -f context/workitems/tkt-1.json
```

```text
error: storage.undeclared-path: The path context/workitems/tkt-1.json is outside every declared content location.
  at: context/workitems/tkt-1.json
  fix: Name a file or directory inside a declared location.
outcome: invalid
```

The exit code is 2. If an item you wrote does not appear in
`processkit get TYPE`, check its directory first.

## Create from a template

```sh
processkit create standard git-branching
processkit create skill triage-ticket
processkit create mcpserver issue-tracker
processkit create proc release
processkit create dr use-squash-merge
```

Each command writes a valid item with placeholder text at the location
of the kind. `--dry-run` shows the path and writes nothing. `-n
NAMESPACE` sets the namespace; its Container must exist, otherwise the
run ends with `ontology.unknown-namespace`.

The templates and the schemas are files in the installed package, in
`processkit/_data/templates/` and `processkit/_data/schemas/`
([Install](install.md#where-the-release-data-is)). Known limitation: no
command prints a schema or a template. `processkit explain TYPE` prints
the concept with the URL of its schema, not the schema.

## Roles, Containers, and Bindings by hand

Known limitation, open decision: these kinds have no template.

```sh
processkit create role triager
```

```text
error: content-kinds.no-template: The kind Role has no published template.
  fix: Write the file by hand at the kind's location.
```

The exit code is 2. Almost every process needs Roles, so here are the
minimal files. A Role, `context/ontology/roles/reviewer.json`:

```json
{
  "apiVersion": "processkit.projectious.work/v1",
  "kind": "Role",
  "metadata": {
    "name": "reviewer"
  },
  "spec": {
    "responsibilities": [
      "Reviews a change that another person wrote."
    ]
  }
}
```

```sh
processkit validate role reviewer
```

```text
valid Role/root/reviewer
outcome: valid
```

In a listing, the `TITLE` column of a Role is always empty:

```sh
processkit get roles
```

```text
NAME      NAMESPACE  KIND  VALID  TITLE
reviewer  root       Role  valid
```

The Role schema has no `title` member; a Role with `spec.title` is
invalid (`ontology.unknown-field`). Whether Roles get a title is an
open decision.

A Role is a set of responsibilities, not a person and not a model. To
let the shared server grant read access through it, add access rules
(kinds and verbs; there is no wildcard and no deny rule):

```json
"access": [
  {
    "kinds": ["Standard"],
    "verbs": ["get", "list"]
  }
]
```

A rule can be narrowed with `names` (a list of item names) or with
`selector` (a label selector such as `sensitivity notin
(confidential)`).

A Container, `context/ontology/containers/engineering.json`. `title`,
`owner`, and `lifecycle` (`proposed`, `active`, `retired`) are
required; `parent` (`"Container/company"`) is optional:

```json
{
  "apiVersion": "processkit.projectious.work/v1",
  "kind": "Container",
  "metadata": {
    "name": "engineering"
  },
  "spec": {
    "lifecycle": "active",
    "owner": "Engineering leads",
    "title": "Engineering"
  }
}
```

An item joins the Container with `"namespace": "engineering"` in its
`metadata`.

A Binding that grants a Role, at
`context/ontology/bindings/engineering-reads-standards.json`. The
subject is a user or a group as the authenticator of the shared
server asserts it; the scope is a Container:

```json
{
  "apiVersion": "processkit.projectious.work/v1",
  "kind": "Binding",
  "metadata": {
    "name": "engineering-reads-standards"
  },
  "spec": {
    "relation": "grants-role",
    "scope": "Container/engineering",
    "subject": {
      "name": "engineering@example.com",
      "principal": "Group"
    },
    "target": "Role/standards-reader"
  }
}
```

`"validity": {"from": "...", "until": "..."}` (RFC 3339 times with an
offset) limits a grant in time. Do not bind a subject whose name starts
with `system:` unless you control who can assert that name; see
[Shared server](shared-server.md#reserved-names).

These three files were validated and served in
[journey 6](journeys.md#6-run-the-shared-server-for-two-principals).

## Triggers are word sets

A trigger matches a task when **every word of the trigger occurs in
the task description**. Words are compared without case and as whole
words. There is no stemming, no synonym, and no model.

So a trigger in sentence form validates and practically never matches.
With the triggers `"Working on a ticket from the issue tracker"` and
`"Triaging or closing a ticket"` on a process:

```sh
processkit validate
processkit get context --task "triage a new ticket" --kind ProcessSpecification
processkit get context --task "close the ticket" --kind ProcessSpecification
```

```text
outcome: valid
NAME  NAMESPACE  KIND  TRUST  BASIS
NAME  NAMESPACE  KIND  TRUST  BASIS
```

Only a task that contains all eight words of the first trigger matches:

```sh
processkit get context --task "I am working on a ticket from the issue tracker" --kind ProcessSpecification
```

```text
NAME             NAMESPACE  KIND                  TRUST        BASIS
ticket-handling  root       ProcessSpecification  instruction  trigger Working on a ticket from the issue tracker
```

Known limitation, open decision: nothing warns about such a trigger.
The published templates carry a sentence as placeholder ("Replace with
a situation in which an agent must apply this standard"), and the
worked example of the specification
([process-example.md](../reference/process-example.md)) uses sentences
too. Do not copy that form.

Write triggers like this:

- Use the two or three words that a task description will contain:
  `"ticket"`, `"triage ticket"`, `"close ticket"`.
- Give singular and plural as separate triggers: `"ticket"`,
  `"tickets"`. `ticket` does not match `tickets`.
- Leave out articles, prepositions, and verb forms that may vary
  ("triaging", "closing").
- Test every trigger with `processkit get context --task "..."` and a
  few task descriptions as a person would write them.

A label value matches in the same way (basis `label`), so a label such
as `process: ticket-handling` matches a task with the words "ticket"
and "handling".

## Applicability

- `spec.applicability.profiles` is required on the kinds that are
  matched. `["*"]` means every profile. A named profile must be
  declared in `processkit.toml` (`profiles = ["engineering",
  "support"]`); otherwise validation reports
  `content-kinds.undeclared-profile`.
- `spec.alwaysOn: true` on a Standard puts its rules into the briefing
  of every session. Keep the always-on set small: the briefing has a
  byte budget.
- When a caller passes a profile, every item with the profile `*`
  matches on the basis `profile`, whatever the task says.

`processkit describe TYPE NAME` shows the applicability of one item:
profiles, labels, triggers, and whether it is always on.

## Validate

```sh
processkit validate                        # everything
processkit validate standard git-branching # one item
processkit validate -f drafts/rule.json    # a file, also outside the locations
processkit validate -f - < draft.json      # a draft from standard input
```

Validation of a draft writes nothing. A draft with a wrong rule level:

```text
error: content-kinds.schema-violation: The value violates the schema: keyword enum.
  at: - /spec/rules/0/level
  constraint: https://schemas.projectious.work/processkit/v1/standard.schema.json#/$defs/level/enum
  fix: Correct the value so that it matches the published schema.
"kind": "Standard"
"outcome": "invalid"
```

The exit code is 1. Known limitation: the message does not list the
allowed values. The `constraint` is a URL of the published schema. The
part after `/processkit/v1/` is the path of the file below
`processkit/_data/schemas/` in the installed package, and the fragment
is a JSON pointer into it; here the file `standard.schema.json`, member
`$defs.level.enum`. Treat the URL as an identifier, not as an address
to fetch.

Known limitation: an operand of `validate` is a type, not a path.

```sh
processkit validate context/standards/ticket-triage.json
```

```text
error: content-kinds.unknown-kind: No kind is named context.
  fix: Run processkit api-resources to list the kinds.
```

Use `-f` for a path.

### What an invalid item does

`processkit validate` lists every item as `valid` or `invalid` and
exits with 1 when one is invalid. `processkit get TYPE` shows the
column `VALID`; `processkit get TYPE NAME` shows the diagnostics of the
item under `status.validation`.

Known limitation, open decision: the serving side does not tell an
agent. With one Role file deleted, three references of the example
process do not resolve, and the process is invalid. A new session then
has no line for the process in the briefing index, and `get_context`
for "triage a new ticket" returns four entries instead of five, with an
empty `diagnostics` list and `isError` false. The process appears as an
invalid entry of trust class `reference` only when the task contains
the words of its label value. The only general signal is the health
report:

```json
{
  "checks": [
    {"effect": "blocked", "id": "working-copy", "outcome": "passed"},
    {"effect": "blocked", "id": "project-configuration", "outcome": "passed"},
    {"effect": "blocked", "id": "lock", "outcome": "passed"},
    {"effect": "blocked", "id": "upstreams-fetched", "outcome": "passed"},
    {"code": "ontology.unresolved-reference", "effect": "degraded", "id": "content", "outcome": "failed"}
  ],
  "state": "degraded"
}
```

So: run `processkit validate` before every commit, and treat a
non-zero exit code as a failed build. One broken reference removes a
whole item from what agents see.

## Mistakes that validation catches

Observed with the example process:

| Draft | Diagnostic |
|---|---|
| a list of Roles in `spec.roles` | `ontology.unknown-field`; Roles are items of their own |
| `"triager"` where a reference is needed | `ontology.invalid-reference`; write `"Role/triager"` |
| a reference to an item that does not exist | `ontology.unresolved-reference`, once per use |
| a transition to a state that is not declared | `content-kinds.process-unknown-state` |
| a profile that `processkit.toml` does not declare | `content-kinds.undeclared-profile` |
| an item of an instance concept, for example `WorkItem` | `ontology.instance-kind` |

Known limitation, open decision: `ontology.invalid-reference` is also
reported for a well-formed reference whose kind the field does not
allow, for example `"Role/triager"` in the `references` of a state
(which accepts Standard, Skill, and MCPServer). The message then names
the wrong cause; the `constraint` points at the pattern that lists the
allowed kinds.

## Change existing items

`processkit apply -f FILE|DIR|-` writes item documents to their
locations. `processkit format` rewrites items in the deterministic
serialization (sorted keys, two-space indent). Both follow the plan
rules:

```sh
processkit apply -f drafts/a-rule.json
```

```text
Plan for apply in ~/demo:
  replace context/standards/a-rule.json
error: cli.confirmation-required: The plan needs confirmation and the run is not interactive.
  fix: Review the plan and run the command again with --yes.
```

A plan that replaces a file needs `--yes` (or the answer `y` in a
terminal), and the file must be committed:

```text
error: storage.target-not-committed: The target context/standards/a-rule.json has uncommitted changes or is not tracked by Git.
  at: context/standards/a-rule.json
  fix: Commit or stash the change, then run the command again.
```

Both runs end with exit code 4 and write nothing. You can also edit the
files directly; processkit reads the working copy as it is.

## Inherited content

To change an inherited item, write a local item of the same kind and
name with `spec.overrides`
([journey 4](journeys.md#4-inherit-from-two-governing-levels)):
`"effect": "replace"` with a complete item, or `"effect": "amend"` for
a Standard with `addRules`, `ruleLevels`, or both. `upstream` names the
upstream that your repository declares, and `version` the version of
the item you override. An override of an item or rule that the
upstream marks `final` is rejected.
