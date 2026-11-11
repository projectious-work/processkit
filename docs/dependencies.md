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
