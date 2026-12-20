# Troubleshooting

> **Prerelease.** This page describes processkit v1, which is under
> development and not published. The supported release line is v0.x
> (`lts/v0`); for v0 problems see [SUPPORT.md](../../SUPPORT.md).

Go from a symptom to a cause and a fix. Every message below was
observed with the prerelease. Message texts can change; search by the
code.

## Read a diagnostic first

```text
error: storage.target-not-committed: The target context/standards/a-rule.json has uncommitted changes or is not tracked by Git.
  at: context/standards/a-rule.json
  fix: Commit or stash the change, then run the command again.
```

| Part | Meaning |
|---|---|
| `error`, `warning`, `info` | severity; only errors change the exit code |
| `storage.target-not-committed` | the stable code; all codes are in [diagnostics.md](../reference/diagnostics.md) |
| `at:` | file, and a JSON pointer into it when there is one |
| `constraint:` | the requirement or the schema location that was violated |
| `fix:` | what to do |

Exit codes ([exit-codes.md](../reference/exit-codes.md)): 0 success,
1 validation, 2 usage, 3 environment, 4 refused (nothing was written),
5 internal defect, 130 and 143 interrupted. With `-o json`, the same
facts are in `diagnostics[]`, with `category` and `nextAction`.

A warning is printed twice on standard error: once as text, once as a
JSON log record. Raise the threshold with `--log-level error` to see
the text only.

## Start and setup

| Symptom | Cause | Fix |
|---|---|---|
| `cli.root-not-found` (exit 3) | no `processkit.toml` in the directory or above it | change into the repository, pass `--root`, or run `processkit init` |
| `storage.not-a-working-copy` (exit 3) | `processkit.toml` is not at the top level of a Git working copy, for example in a subdirectory of another repository | run `git init` there, or move the content to the top level of a repository. The example under `examples/` must be copied out for this reason |
| `cli.already-initialized` (exit 4) | `init` in a directory that has `processkit.toml` | edit `processkit.toml` |
| `sourceCommit` is forty zeros | you run from a source tree, not from a built wheel | expected; see [Install](install.md#run-from-a-source-tree-instead) |
| `cli.server-extra-missing` (exit 3; an interim code outside the contract, open decision) | `mcp serve --http` without the extra | install `processkit[server]` |
| `cli.config-forbidden-key` (exit 1) | a limit or another operator key in `processkit.toml` | move the key to the operator file (`--config`) |
| `cli.config-invalid-value` (exit 1) | a value outside its range, for example `briefing.budget-bytes` below 4096 | see [configuration.md](../reference/configuration.md) |
| `storage.symlink-escape` at `processkit.toml` or `processkit.lock` (exit 1, every command) | the file is a symbolic link to a file outside the repository; processkit does not read it. A link to a file inside the repository is read | replace the link with the file itself, or link to a file inside the repository, and commit |
| `storage.symlink-escape` at `.gitignore` from `init` (exit 1; no plan is shown) | `.gitignore` is a symbolic link to a file outside the repository; `init` neither reads nor writes through it, and writes nothing | replace the link with a regular file, then run `init` again |
| `storage.special-file` at `processkit.lock` (exit 1) | the lock is a FIFO, socket, or device. A lock that is a directory or cannot be read is `cli.io-error` (exit 3) | replace it with the committed `processkit.lock`, or run `processkit lock` |
| `cli.root-not-found` (exit 3) right after a checkout | `processkit.toml` disappeared while the command started, for example during a concurrent checkout | run the command again when the checkout is done |

## Writing commands

| Symptom | Cause | Fix |
|---|---|---|
| `cli.confirmation-required` (exit 4) | the plan replaces or deletes a file (or the command is `init` or `migrate`) and the run is not interactive | review the plan, then add `--yes` |
| `storage.target-not-committed` (exit 4) | a file that the plan replaces or deletes has uncommitted changes or is untracked | commit or stash, then repeat. In a client dry run this is a warning |
| `cli.plan-stale` | a file changed between the plan and the write | repeat the command |
| `storage.symlink-escape` from `apply` or another writing command (exit 1; no plan is shown) | a target of the plan is a symbolic link to a file outside the repository. processkit never writes through a link, and it plans no `create` for a path that exists | replace the link with a regular file and commit |
| `storage.symlink-escape` at an `apply -f` input (exit 1; exit 2 when the file is named on the command line) | an input inside the repository is a symbolic link, or lies below one, that leads outside the repository; it is not read | copy the file into the repository, or pass its outside path to `-f` |
| `content-kinds.no-template` (exit 2) | `create` for Role, Container, Binding, Document, or OntologyExtension | write the file by hand ([Authoring](authoring.md#roles-containers-and-bindings-by-hand)) |
| `ontology.unknown-namespace` (exit 1) | `-n NAME` or `metadata.namespace` names a Container that does not exist | create the Container first |

## Content

| Symptom | Cause | Fix |
|---|---|---|
| `content-kinds.unknown-kind: No kind is named context.` (exit 2) | a path was given where a type is expected, as in `processkit validate context/...` | use `-f PATH` |
| My file is not listed and not validated | it is outside the declared locations; nothing reports that | check the directory against [the locations](authoring.md#declared-locations); `processkit validate -f PATH` gives `storage.undeclared-path` |
| `storage.location-mismatch` | the file name stem differs from `metadata.name`, or the kind does not belong to the directory | make them agree |
| `ontology.duplicate-name` | two items of one kind have the same name, also across namespaces | rename one (known limitation: locations are flat) |
| `ontology.unresolved-reference` | a typed reference names an item that does not exist | create the item or correct the reference; one diagnostic per use |
| `ontology.invalid-reference` | a bare name where `Kind/name` is needed, **or** a reference of a kind that the field does not allow | write a typed reference; check the `constraint` for the allowed kinds |
| `content-kinds.schema-violation ... keyword enum; allowed values: ...` | a value outside the allowed set. On the command line and over stdio the message lists the set, for example `allowed values: "draft", "active", "deprecated", "superseded".` for `spec.status` of a Standard; a caller of the shared server gets the message without the set | use a listed value; the schema that `constraint` names is in `processkit/_data/schemas/` ([Authoring](authoring.md#validate)) |
| `ontology.unknown-field` | a member that the schema does not have | remove or rename it |
| `ontology.instance-kind` | an item of an instance concept such as `WorkItem` | keep instances in the system that owns them |
| `content-kinds.undeclared-profile` | an item names a profile that `processkit.toml` does not declare | add it to `profiles`, or use a declared one |

## An item is missing from the context

Work through these in order.

1. **Is it valid?** `processkit validate`. An invalid item leaves the
   briefing index and the `get_context` result, and the result carries
   no diagnostic about it. This is a known limitation. Health shows
   `degraded` (below).
2. **Is it at a declared location?** `processkit get TYPE` must list
   it.
3. **Do its triggers match?** Every word of one trigger must occur in
   the task. A sentence never matches; `ticket` does not match
   `tickets` ([Authoring](authoring.md#triggers-are-word-sets)).
   `processkit describe TYPE NAME` shows the triggers.
4. **Does a profile exclude it?** With `--profile`, an item that
   matched and applies to another profile is listed under `excluded
   (profile)`. A server pinned with `--profile` leaves the items
   outside the pin out. To list them, the client passes the tool
   argument `excluded` to `get_context` or `list`; on the command line
   it is `processkit get context --excluded`. `mcp serve` itself has
   no such option (`processkit mcp serve --stdio --profile NAME
   --excluded` ends with `cli.option-not-applicable`, exit code 2).
5. **Does the task say what you think?** Compare
   `processkit get context --task "the exact text"` with the result of
   the tool. Both use the same operation.
6. **On the shared server: may the caller read it?**
   `processkit auth can-i get TYPE NAME -n NAMESPACE --as USER
   --as-group GROUP` ([Shared server](shared-server.md#6-explain-a-decision-from-the-command-line)).

An item that appears although the task is unrelated: with a profile
filter, every item of profile `*` matches on the basis `profile`.

## Health is degraded or blocked

Read the resource `processkit:health` over MCP, or `GET /healthz` on
the shared server.

| State | First failed check | Cause | Fix |
|---|---|---|---|
| `degraded` | `content` | at least one item is invalid; the report names the first code, not the item | `processkit validate` lists the items |
| `blocked` | `working-copy` | the root is not a readable Git working copy | repair the repository |
| `blocked` | `project-configuration` | `processkit.toml` is invalid | `processkit config view` or `processkit validate` shows the key |
| `blocked` | `lock` | `processkit.lock` is invalid or does not match the declared upstreams | `processkit fetch`, then `processkit lock`; commit the lock |
| `blocked` | `upstreams-fetched` | a locked commit is not in the local cache | `processkit fetch` |

The health check was observed for `degraded`. The `blocked` rows are
those of the reference; they were not provoked for this guide. Known
limitation, open decision: under an outdated lock, health is `blocked`
while the tools keep serving.

## Inheritance

| Symptom | Cause | Fix |
|---|---|---|
| `inheritance.lock-outdated` (an error in `validate`) | an upstream is declared and the lock is missing or does not match | `processkit fetch`, then `processkit lock` |
| `cli.upstream-not-fetched` | the cache `.processkit/` was deleted, or the clone is new | `processkit fetch`; the cache is never committed |
| `inheritance.override-target-not-found` | `spec.overrides.upstream` names a transitive entry such as `team/company`, or the item does not exist upstream | name the upstream that your `processkit.toml` declares |
| `inheritance.override-stale` | the upstream item has a newer version than the override states | review the upstream change, then update `version` |
| `inheritance.override-final-item`, `-final-rule` | the upstream marked the item or rule `final` | the override is not allowed |
| `inheritance.digest-mismatch` | the cached content of a locked commit has another digest than the lock | `processkit fetch` again; if it stays, the source changed: do not use it before you know why |
| `inheritance.upstream-unreachable` | the Git source cannot be reached, or a time limit passed; or the installed Git is older than 2.47.0 (the message then ends with `(git-version)`, and `-o json` reports `evidence.reason: git-version`) | check the source and your Git credentials; processkit adds no credential. For `git-version`, install Git 2.47.0 or later |

The first four rows and the `git-version` case of the last row (with
a `git` that reports version 2.39.5; exit code 3) were observed for
this guide; the others come from the reference.

## MCP clients

| Symptom | Cause | Fix |
|---|---|---|
| The client reports an invalid or unresolvable schema for every tool call | the client validates results against `outputSchema` offline | known limitation; see [MCP setup](mcp-setup.md#known-limitation-clients-that-validate-tool-results) |
| The server exits at once with `mcp-context-serving.unknown-profile` (exit 2) | `--profile` names a profile that `processkit.toml` does not declare | declare it, or correct the name |
| Nothing on standard output, one diagnostic on standard error | the start was refused | run the registered command by hand and read the diagnostic |
| The harness shows no rules although the repository has some | the server was started in another directory | add `--root PATH` to the arguments |
| Claude Code lists the server as "Pending approval" | a project-scope server from `.mcp.json` is not approved yet | start `claude` in the project and approve it |
| A tool result has `isError` true | the call failed; `structuredContent.diagnostics` says why | for example `mcp-context-serving.item-not-found`: check kind, namespace, and name |

## Shared server

| Symptom | Cause | Fix |
|---|---|---|
| A TLS 1.2 client cannot connect ("alert protocol version") | the server accepts TLS 1.3 only | use a TLS 1.3 client |
| HTTP 401 `access.unauthenticated` | no credential, or one that no authenticator accepts | the server log has the reason (`no-credential`, `expired`, `wrong-audience`, `untrusted-proxy-header`, ...) |
| Authenticated, and every list is empty | no Binding grants the caller a Role in the Container of the items | `processkit auth can-i ...`; check group names exactly, they are case-sensitive |
| `access.impersonation-denied` (exit 3) from `auth can-i` | your user is not in `access.impersonators` | add it to an operator file and pass `--config` |
| `access.file-unusable ... need Python 3.13 or later` (exit 3) | `x509` and `trusted-proxy` with different CA bundles on Python 3.12 | run the server on Python 3.13 or later |
| The start is refused for the revocation-list file | the file holds something other than `X509 CRL` blocks, a delta list, more than one list for one CA, or lacks a list for a CA of the bundles | put only full revocation lists into it, exactly one per CA |
| `security.credential-file-permissions` (exit 3) | the private key file is readable by others | `chmod 600` |
| `access.oidc-unavailable` (exit 3) | the issuer's discovery document or keys cannot be fetched, or its certificate is not trusted | check the issuer URL; for a private CA set `SSL_CERT_FILE` |
| HTTP 429 `access.principal-limit` | one principal over its request limit | raise `limits.principal-requests-per-minute` in the operator file |

The first five rows were observed for this guide; the others come from
the reference.

## Migration

| Symptom | Cause | Fix |
|---|---|---|
| `migration.converted-item-invalid` | a converted item lacks or violates a v1 field | state the value in the v1 supplement of the v0 source, commit, repeat ([Migration](migration.md#3-write-the-supplements)) |
| `migration.unreadable-source` | front matter that cannot be read, most often YAML anchors | write the values out |
| `migration.field-not-preservable` | a value too long or a number that cannot be kept as an annotation | shorten, remove, or quote it |
| `migration.leftover-in-content-location` (warning) | a file that is no v1 item stays at a v1 location | move or delete it after the run |
| The run writes nothing although most items convert | all or nothing: one blocked item blocks the run | resolve every `error` of the dry run |

## Collect evidence for a report

```sh
processkit version -o json
processkit validate -o json > validate.json
processkit config view -o json > config.json
git --version && python3 --version && uname -sm
```

`config view` shows the effective configuration with value sources;
secrets are redacted. Before you share output, check it for content
of your repository that must stay private: diagnostics quote paths
and names, and `validate` output lists every item. Add `--log-level
debug` only when asked; debug logs are redacted but verbose.

Where to send it: [SUPPORT.md](../../SUPPORT.md) for the supported v0
line. For the v1 prerelease, open an issue and state the `release` and
the `sourceCommit`. A suspected vulnerability goes to the private
channel of [SECURITY.md](../../SECURITY.md), never to a public issue.
