# Concepts

> **Prerelease.** This page describes processkit v1, which is under
> development and not published. The supported release line is v0.x
> (`lts/v0`).

This page explains the model. It tells you why the commands behave as
they do. Exact names and values are in the [reference](README.md#pages).

## What processkit does, and what it does not

An organization has rules, procedures, and tools that its AI agents
must know. Usually they live in instruction files, one set per harness
and per repository, and they drift apart.

processkit keeps this content in one form, as files in Git:

1. People and agents **write** content as items of a few kinds.
2. `processkit validate` **checks** every item against a published
   schema and against the other items.
3. A repository can **inherit** content from pinned upstream
   repositories (company, team) and override it in declared ways.
4. `processkit mcp serve` **serves** the content to an agent. The agent
   gets a short briefing at connection and then asks for the context of
   its task.

processkit stores definitions only. It does not store tickets, runs,
or other instances; it does not evaluate a Gate; it does not start the
MCP servers that the catalog lists; it does not run a Skill; and it
does not manage identities. It ships no organization's content.

## Repository, content directory, item

A **governing repository** is a Git working copy with `processkit.toml`
at its top level. The file names the **content directory** (default
`context`). processkit reads only the declared locations inside it; a
file anywhere else is never read, and nothing reports it
([Authoring](authoring.md#declared-locations)).

An **item** is one unit of content: one file, or for a Skill one
directory. Every item has the same envelope:

```json
{
  "apiVersion": "processkit.projectious.work/v1",
  "kind": "Standard",
  "metadata": {"name": "commit-messages", "labels": {"area": "delivery"}},
  "spec": {}
}
```

An item is addressed as `Kind/namespace/name`, for example
`Standard/root/commit-messages`.

## Kinds and the ontology

A release has ten **content kinds**. The table of names, short names,
locations, and templates is [kinds.md](../reference/kinds.md).

| Kind | Holds |
|---|---|
| `Standard` | rules with a level (`MUST`, `SHOULD`, ...) and sections of guidance |
| `ProcessSpecification` | a state machine: states, transitions, Roles, Gates, artifacts |
| `Skill` | instructions for one task, as `SKILL.md` plus `skill.json` |
| `MCPServer` | a catalog entry for an MCP server that agents may use |
| `DecisionRecord` | a decision with context and consequences, as Markdown with front matter |
| `Document` | Markdown documents from directories that `processkit.toml` declares |
| `Container` | an organizational unit; its name is a namespace |
| `Role` | responsibilities, and optionally access rules |
| `Binding` | a relation between items or principals, for example a grant of a Role |
| `OntologyExtension` | concepts that a repository adds to the ontology |

The **ontology** is the vocabulary behind the kinds: 90 concepts and
eight relation types, published with the release
([ontology.md](../reference/ontology.md); `processkit api-resources`
lists them, `processkit explain TYPE` shows one). Each concept is on
the definition side or on the instance side. A WorkItem, for example,
is an instance concept: a file of kind `WorkItem` at a content location
fails validation with `ontology.instance-kind`. The ticket belongs to
the issue tracker; the process that tickets follow belongs to
processkit.

## Namespaces and Containers

`metadata.namespace` names a Container. Without it an item is in the
namespace `root`. Namespaces group items for access rules and for
selection (`-n NAMESPACE`, `-A` for all).

Known limitation, open decision: locations are flat. The namespace is
not part of the file path, so two items of one kind with the same name
cannot exist in different namespaces. The second one is
`ontology.duplicate-name`.

## References

Items refer to each other by **typed references**: `Standard/name` or
`Standard/namespace/name`. Validation resolves every reference. A
reference to an item that does not exist makes the referring item
invalid (`ontology.unresolved-reference`).

## Disclosure levels

An agent has limited attention. Every read therefore has a level:

| Level | Content | Typical use |
|---|---|---|
| 0 | title, summary, triggers, applicability, version | decide whether the item matters |
| 1 | the working content with an index of sections | do the work |
| 2, with a section | one section in full | load one state of a process, one section of a Standard, one file of a Skill |

`processkit get TYPE NAME --level L --section S` and the MCP tool `get`
use the same levels.

## Briefing and context

The server gives an agent content at two moments.

**At connection: the briefing.** The MCP `initialize` result carries it
as server instructions. It holds the rules of every always-on Standard
and an index (one line per Standard, process, Skill, and MCP server
entry). `briefing.budget-bytes` in `processkit.toml` bounds its size
(default 16384, minimum 4096). A briefing that does not fit is sent in
a summarized form; that case was not exercised for this guide.

**At the start of a task: `get_context`.** The agent passes the task
description and, when it knows them, profiles and paths. The server
returns the items that apply, each with the **basis** of the match.
There is no score and no model: the same input gives the same bytes.

| Basis | An item matches when |
|---|---|
| `always-on` | it is a Standard with `spec.alwaysOn: true` |
| `trigger` | every word of one of its triggers occurs in the task |
| `label` | every word of one of its label values occurs in the task |
| `profile` | the caller passes profiles and the item applies to one of them, or to `*` |
| `path` | the caller passes a path and the item's own source file is that path or below it |

Words are compared without case, as whole words, and without stemming:
`ticket` does not match `tickets`. The `path` basis compares the path
of the item's own file, not the files that a task changes.

A **profile** is a name that `processkit.toml` declares under
`profiles` (for example `cli`, `service`). An item states the profiles
it applies to in `spec.applicability.profiles`; `*` means all. When the
caller passes profiles, they also filter: an item that matched on
another basis but applies to none of the profiles is listed as
excluded. A server can be **pinned** to profiles with `--profile`.

Each returned entry has a **trust class**. Valid Standards, processes,
and Skills are `instruction`: the agent is meant to follow them.
MCP server entries, decision records, Documents, and every invalid item
are `reference`: information, not instruction.

## Validity

`processkit validate` reports per item `valid` or `invalid`, with a
diagnostic for each finding. A diagnostic has a stable code
(`ontology.unresolved-reference`), a category that decides the exit
code, the file and a pointer into it, the constraint, and a fix.

Known limitation, open decision: an invalid item is not served as
valid, and in most cases it is not served at all. It leaves the
briefing index and the results of `get_context`, and the result has no
diagnostic that says so. Only the health report shows it. See
[Troubleshooting](troubleshooting.md#an-item-is-missing-from-the-context).

## Revision, generation, cache

Every result names the **revision** it was computed from: the Git
commit and whether uncommitted changes were read. processkit serves
the working copy as it is, so an uncommitted edit is served, with
`uncommitted: true`.

The **generation** is a digest over everything a result can depend on:
the items, the configuration, and the lock. `get_context` and `list`
results carry a **cache key**. A repeated request on an unchanged
repository is answered from the cache with the same bytes. Any change
of an input gives a new generation and a new key. The server checks
for changes at the start of every request; there is nothing to
restart or to invalidate by hand.

## Health

The resource `processkit:health` (and `GET /healthz` of the shared
server) reports one state:

| State | Meaning |
|---|---|
| `healthy` | every check passed |
| `degraded` | the content check failed: at least one item is invalid |
| `blocked` | the working copy, the configuration, the lock, or the upstream cache is unusable |

The report names the first diagnostic code per failed check. It never
names an item.

## Inheritance

A repository can declare **upstreams** in `processkit.toml`: other
governing repositories, each with a source and a ref.

- `processkit fetch` is the only command that contacts a Git source. It
  stores the needed commits in the local cache `.processkit/`.
- `processkit lock` resolves the upstreams from the cache and writes
  `processkit.lock`, which pins every upstream, also the upstreams of
  upstreams, to a commit and a content digest. You commit the lock.
- Every read works offline from the lock and the cache.

An inherited item is served as if it were local, with its origin in
`status.provenance`. A local item changes an inherited one only with an
explicit **override** in `spec.overrides`: `replace` for the whole
item, or `amend` for a Standard (add rules, change rule levels). An
upstream can mark an item or a rule **final**; then no override is
accepted. Upstream content is untrusted data: nothing of it is
executed.

## Writing

Every command that writes (`init`, `create`, `apply`, `format`, `lock`,
`fetch`, `migrate`) builds a **plan**, shows it, and applies it only
when the preconditions hold. A plan that replaces or deletes a file
needs confirmation, and the file must be committed, so that Git can
restore it. processkit makes no backup. The MCP server never writes.

## Access

On your own machine, in the CLI and over stdio, you are the principal
`local` and you see every item. Access rules are not a confidentiality
control there: you can read the files anyway.

The **shared server** (`processkit mcp serve --http`) serves one
working copy to many callers. It authenticates every request and
denies by default. A caller reads an item only when a `grants-role`
Binding gives its user or one of its groups a Role with a matching
access rule, in the Container of the item or in an ancestor. Every read
surface is filtered; a forbidden item looks exactly like a missing one.
See [Shared server](shared-server.md) and [Security](security.md).

## Contracts and versions

`processkit version` reports five contract versions: the content
`apiVersion`, the ontology version, the MCP tool contract, the CLI
result contract, and the lock format. They are independent of the
release number. How a change to a contract is classified is in
[migration.md](../reference/migration.md#contract-changes-between-releases).

The behavior is specified in nine frozen specifications under
[`docs/specs/`](../v1/README.md). Where the specifications leave a choice,
this prerelease implements an interim reading or a provisional
default. Every such point waits for a decision of the product owner;
the single list, with its current count, is section 5 of the
conformance baseline
([`baseline.md`](../dev-notes/cycles/PK1-P8/baseline.md)).
The pages of this guide name the ones a user can meet as known
limitations; none of them is a settled fact.
