# Runtime dependencies

One row per direct runtime dependency of `processkit`
(`[project].dependencies` in `pyproject.toml`), as security@v1 PK-SEC-011
and PK-SEC-031 require. `uv.lock` pins every version and digest.

| Package | Purpose | License | Reviewed |
|---|---|---|---|
| `jsonschema` | JSON Schema 2020-12 validation of content, configuration, and results against the packaged schemas, with `$ref` across them (brings `referencing`, `attrs`, `rpds-py`, `jsonschema-specifications`) | MIT | 2026-11-11 |
| `pyyaml` | Event stream of YAML front matter; the safe subset, YAML 1.2 core scalar typing, and duplicate-key rejection are built on the events | MIT | 2026-11-11 |

Development-only dependencies (`[dependency-groups].dev`): `pytest`,
`ruff`, and `mcp` (the MCP Python SDK, used only by the unit tests as an
independent client of `processkit mcp serve --stdio`). No module under
`src/` imports `mcp`; an architecture test enforces this. The SDK brings
an HTTP stack into the development environment only.

## External runtime prerequisites

Programs that processkit starts but does not ship (company security
standard, "external runtime prerequisites are inventoried").

| Program | Used by | Minimum version | Why this floor | Reviewed |
|---|---|---|---|---|
| `git` | every command, read-only (`rev-parse`, `status`); `processkit fetch` for upstream sources (`ls-remote`, `fetch`, `ls-tree`, `cat-file` in a private bare repository) | 2.47.0 for `fetch` (probed with `git version`; older versions fail with `inheritance.upstream-unreachable`, reason `git-version`) | contains the fixes of 2.45.1 for untrusted local repositories (among them CVE-2024-32004) and is the version line tested in the development container (2.47.3); the platform matrix of supported versions is PK1-P8 | 2026-11-11 |

`processkit fetch` passes no credential to Git and adds none to its
environment or configuration; Git uses the credential configuration of
the operating-system user. The fixed arguments, variables, and bounds
are listed in `docs/reference/inheritance.md`.
