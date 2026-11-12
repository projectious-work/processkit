# MCP setup

> **Prerelease.** This page describes processkit v1, which is under
> development and not published. The supported release line is v0.x
> (`lts/v0`); its MCP servers are another product and are registered
> differently.

How to connect an AI harness to a governing repository on your machine.
The harness starts `processkit mcp serve --stdio` as a child process
and speaks MCP with it over standard input and output.

## What the harness gets

- **Server instructions**: the briefing (always-on rules, an index, and
  the instruction to call `get_context`).
- **Six tools**, fixed by the release: `get_context`, `list`, `get`,
  `explain`, `validate`, `ontology`
  ([mcp-tools.md](../reference/mcp-tools.md)). All are read-only.
- **Resources**: every item as `processkit://<namespace>/<kind>/<name>`,
  and `processkit:health`.
- **Prompts**: every Skill and ProcessSpecification.

The server writes nothing, opens no network connection, and needs no
credential. The harness needs no instruction file and no skill file
for this content. Protocol versions `2025-06-18` and `2025-11-25`;
details in [mcp-server.md](../reference/mcp-server.md).

## The command

```sh
processkit mcp serve --stdio
```

The server serves the repository of its working directory. When the
harness starts servers in another directory, name the repository:

```sh
processkit mcp serve --stdio --root /path/to/governing-repository
```

Options that matter here:

| Option | Effect |
|---|---|
| `--root PATH` | the repository to serve |
| `--profile NAME` (repeatable) | pin the server to profiles; an unknown profile refuses the start with `mcp-context-serving.unknown-profile`, exit code 2 |
| `--log-level info` | log one record per request on standard error, with `cache-hit` or `cache-miss` |
| `--config PATH` | an operator file, for request limits |

Standard output carries protocol messages only. Logs go to standard
error.

## Status per harness

| Client | Version | What was verified for this guide |
|---|---|---|
| Raw JSON-RPC lines over a pipe | — | initialize, briefing, all calls of the [journeys](journeys.md): verified |
| `mcp` Python SDK client | 2.3.0 | initialize, `tools/list`, `resources/read`, `prompts/list`, `prompts/get`: verified. Tool calls: **rejected by the client**, see the limitation below |
| Claude Code | 2.1.322 | registration and the connection check (`claude mcp list` reports "Connected"): verified. A session in which the model calls the tools: not verified in this release |
| Codex CLI | 0.167.1 | registration (`codex mcp add`, `codex mcp list`): verified. Connection and a session: not verified in this release |
| Other harnesses | — | not verified in this release |

Whether Claude Code and Codex validate tool results against the output
schema, and so meet the limitation below, is not known.

## Claude Code

In the governing repository, or in any project that should use it:

```sh
claude mcp add processkit -- processkit mcp serve --stdio
claude mcp list
```

```text
Added stdio MCP server processkit with command: processkit mcp serve --stdio to local config
...
processkit: processkit mcp serve --stdio - ✔ Connected
```

To share the registration with everyone who works in the project, use
the project scope. It writes `.mcp.json`, which you commit:

```sh
claude mcp add --scope project processkit -- processkit mcp serve --stdio
```

```json
{
  "mcpServers": {
    "processkit": {
      "type": "stdio",
      "command": "processkit",
      "args": [
        "mcp",
        "serve",
        "--stdio"
      ],
      "env": {}
    }
  }
}
```

Claude Code asks each user to approve a server from `.mcp.json` before
it starts it; until then `claude mcp list` shows "Pending approval".

## Codex CLI

```sh
codex mcp add processkit -- processkit mcp serve --stdio
codex mcp list
```

```text
Added global MCP server 'processkit'.
Name        Command     Args               Env  Cwd  Status   Auth
processkit  processkit  mcp serve --stdio  -    -    enabled  Unsupported
```

The entry in the Codex configuration file (`config.toml`):

```toml
[mcp_servers.processkit]
command = "processkit"
args = ["mcp", "serve", "--stdio"]
```

This registration is global, so add `--root` with the path of the
governing repository to the arguments. Not verified in this release:
that Codex connects and calls the tools.

## A generic client

Any MCP client that can start a stdio server needs three facts:

| Fact | Value |
|---|---|
| command | `processkit` |
| arguments | `mcp`, `serve`, `--stdio`, and optionally `--root`, `PATH` |
| environment | nothing; Git must be on `PATH` |

The server follows the MCP lifecycle: `initialize` first, then
requests. It does not wait for `notifications/initialized`. A raw
session is shown in the
[quick start](quick-start.md#5-serve-it-over-stdio).

## Known limitation: clients that validate tool results

Open decision; it blocks release journey 5 for the clients concerned.

Every tool publishes an `outputSchema`. That schema refers to two other
published schemas by absolute URL
(`https://schemas.projectious.work/processkit/v1/revision.schema.json`
and the diagnostic schema). A client that validates
`structuredContent` against `outputSchema` and does not fetch those
URLs cannot resolve the references and rejects the result, although
the result is correct.

Observed with the `mcp` Python SDK 2.3.0 (`ClientSession.call_tool`):

```text
initialize ok: processkit 2025-11-25
tools: ['get_context', 'list', 'get', 'explain', 'validate', 'ontology']
call_tool failed: RuntimeError Invalid schema for tool get_context: Unresolvable: https://schemas.projectious.work/processkit/v1/revision.schema.json
```

This happens for every tool. Initialization, the briefing, tool
discovery, resources, and prompts are not affected.

What you can do today:

- Use a client that does not validate results against `outputSchema`,
  or switch that validation off where the client allows it.
- Read content through resources (`resources/read` of
  `processkit://...`) or prompts, which carry no output schema.
- Use the CLI (`processkit get context ... -o json`), which returns the
  same `data` and diagnostics.

The schema is published as the frozen specification states it. The
proposed correction is a self-contained output schema in a later
version of the specification; the product owner has not decided.

## Check the connection

1. `processkit validate` in the repository: exit code 0.
2. The raw `initialize` of the quick start prints one line with
   `"instructions"`.
3. In the harness, ask for the context of a task and compare with
   `processkit get context --task "..."`.
4. Read the resource `processkit:health`; anything but `healthy` is
   explained in [Troubleshooting](troubleshooting.md#health-is-degraded-or-blocked).

If the server does not start, run the command of the registration by
hand in a terminal. A refused start prints one diagnostic on standard
error and nothing on standard output.
