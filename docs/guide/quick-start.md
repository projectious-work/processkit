# Quick start

> **Prerelease.** processkit v1 is under development and not
> published. Install it first: [Install](install.md). The supported
> release line is v0.x (`lts/v0`).

This tutorial goes from an empty Git repository to one validated
Standard that an MCP client receives over standard input and output.
It takes about ten minutes. You need the `processkit` command, Git,
and a Git identity: the `git commit` steps fail with "Author identity
unknown" (exit code 128) until `user.name` and `user.email` are set,
for example with `git config --global user.name "Your Name"` and
`git config --global user.email "you@example.com"`. The `processkit`
commands themselves need no identity.

## 1. Create a governing repository

A governing repository is a Git repository with `processkit.toml` and
a content directory.

```sh
mkdir demo && cd demo
git init -b main
processkit init --governing --dry-run
```

```text
Plan for init in ~/demo:
  create .gitignore
  create processkit.toml
```

A dry run writes nothing. Apply the plan:

```sh
processkit init --governing --yes
```

```text
Plan for init in ~/demo:
  create .gitignore
  create processkit.toml
create .gitignore
create processkit.toml
```

The plan goes to standard error, the result lines to standard output.

`processkit.toml` now holds `schema-version = 1` and the content
directory `context`. `.gitignore` excludes the local cache
`.processkit/`.

## 2. Create a Standard from the template

```sh
processkit create standard commit-messages
```

```text
Plan for create in ~/demo:
  create context/standards/commit-messages.json
create context/standards/commit-messages.json
```

The file is a valid Standard with placeholder text. Replace its content
with a real rule:

```json
{
  "apiVersion": "processkit.projectious.work/v1",
  "kind": "Standard",
  "metadata": {
    "labels": {
      "area": "delivery"
    },
    "name": "commit-messages"
  },
  "spec": {
    "applicability": {
      "profiles": [
        "*"
      ]
    },
    "owner": "Engineering leads",
    "references": [],
    "rules": [
      {
        "id": "CM-001",
        "level": "MUST",
        "rationale": "The changelog is generated from the commit types.",
        "section": "details",
        "text": "Write every commit message as a Conventional Commit."
      }
    ],
    "sections": [
      {
        "body": "Use `feat`, `fix`, `docs`, `chore`, `refactor`, or `test` as the type. Example: `fix(parser): reject an empty selector`.",
        "id": "details",
        "title": "Details"
      }
    ],
    "status": "active",
    "summary": "How to write commit messages in this organization.",
    "supersedes": [],
    "title": "Commit messages",
    "triggers": [
      "commit",
      "commit message"
    ],
    "version": "1.0.0"
  }
}
```

A trigger is a set of words, not a sentence. The Standard applies to a
task when every word of one trigger occurs in the task description.
[Authoring](authoring.md#triggers-are-word-sets) explains why a
sentence never matches.

## 3. Validate and commit

```sh
processkit validate
```

```text
valid Standard/root/commit-messages
outcome: valid
```

The exit code is 0. Commit the content, so that the served revision is
a commit:

```sh
git add -A
git commit -m "Add the commit-messages standard"
processkit get standards
```

```text
NAME             NAMESPACE  KIND      VALID  TITLE
commit-messages  root       Standard  valid  Commit messages
```

## 4. See what an agent would receive

`processkit get context` assembles the context of a task. It returns
exactly the `data` and the diagnostics that the MCP tool `get_context`
returns for the same arguments.

```sh
processkit get context --task "write a commit message"
```

```text
NAME             NAMESPACE  KIND      TRUST        BASIS
commit-messages  root       Standard  instruction  trigger commit, trigger commit message
```

A task without the trigger words gets nothing:

```sh
processkit get context --task "update the roadmap"
```

```text
NAME  NAMESPACE  KIND  TRUST  BASIS
```

The table is the text form. Add `--level 1 -o json` for the rules and
the sections as an agent reads them.

## 5. Serve it over stdio

`processkit mcp serve --stdio` speaks MCP on standard input and output:
one JSON-RPC message per line. It is read-only and opens no network
connection. A harness starts it for you ([MCP setup](mcp-setup.md)).
To see the protocol without a harness, send two requests by hand:

```sh
printf '%s\n' \
  '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25","capabilities":{},"clientInfo":{"name":"demo","version":"0"}}}' \
  '{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"get_context","arguments":{"task":"write a commit message"}}}' \
  | processkit mcp serve --stdio
```

The answer to `initialize` carries the briefing as `instructions`. An
agent sees this text at connection, before it calls a tool:

```text
# processkit briefing

Revision: e1693161efa434cee6e28f50d74c294cc185eb6f

## Always-on rules

(none)

## Index

- Standard/root/commit-messages: Commit messages - How to write commit messages in this organization.

## Start of a task

Call get_context at the start of every task, with the task
description and, when known, profiles and paths. Use get to load more
detail one level at a time.
```

The answer to `tools/call` carries the result twice: as text in
`content` and as an object in `structuredContent`. The object, cut to
its outline:

```json
{
  "apiVersion": "mcp.processkit.projectious.work/v1",
  "tool": "get_context",
  "revision": {
    "commit": "e1693161efa434cee6e28f50d74c294cc185eb6f",
    "uncommitted": false
  },
  "generation": "sha256:bd6cb68327e423984728d0a89a8b48e62887ac20503a0e56517a77d2b5c54c96",
  "data": {
    "cacheKey": "sha256:a0505400d2b14335ff9f43f8d8385194e652c2b764af2b8e42951d91f5e42bc5",
    "level": 0,
    "profileFilter": null,
    "items": [
      {
        "ref": {"kind": "Standard", "namespace": "root", "name": "commit-messages"},
        "uri": "processkit://root/Standard/commit-messages",
        "trust": "instruction",
        "basis": [
          {"type": "trigger", "value": "commit"},
          {"type": "trigger", "value": "commit message"}
        ]
      }
    ],
    "excluded": {"items": []}
  },
  "diagnostics": []
}
```

Each entry also has `item` (the content at the requested level) and
`status` (validation, digest, source path, provenance). The server ends
with exit code 0 when its input ends.

## What you have

- A repository that holds governance content as reviewed files.
- A check (`processkit validate`) that you can run before every commit.
- A server that gives an agent the rules that apply to its task, with
  the reason for each match.

## Known limitation

A client that validates tool results against the published
`outputSchema` without network access rejects every tool result. The
`mcp` Python SDK client is such a client. See
[MCP setup](mcp-setup.md#known-limitation-clients-that-validate-tool-results).

## Next

- [Concepts](concepts.md): the model behind these steps.
- [Journeys](journeys.md): more kinds, a process, inheritance, the
  shared server.
- [Authoring](authoring.md): write content that validates and matches.
