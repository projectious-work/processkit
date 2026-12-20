# PK1-P2 — CLI for authoring and validation (development note)

Status: in verification. Implemented on the implementation track branch
`feat/pk1-p2-cli-impl`, which the integration owner merges into
`feat/pk1-p2-cli`. Integration loop 1 and independent verification
round 1 returned findings; both sets are corrected (see the
implementation log). Open: repeated verification, owner decisions, and
the roadmap status change, which follows the product owner's approval
in a separate `chore/` pull request (PK1-P8 baseline, A8-12).

## 2026-11-12 State of the phase

### What exists

- `processkit` and `python -m processkit` with the style-B grammar of
  `cli@v1` for every command; `init`, `create`, `apply`, `validate`,
  `format`, `get`, `describe`, `api-resources`, `explain`,
  `config view`, and `version` are implemented.
- One application core (`processkit.core`) behind ports; the CLI is a
  thin adapter. An architecture test enforces the dependency rule and
  that no module imports a network module.
- Result envelope in JSON and YAML, `-o name`, text output, text
  diagnostics on standard error, structured logs, redaction.
- Write plans with digests, the committed-target check, confirmation,
  the staleness check, atomic replace, and the three dry-run modes.

### Check it

```sh
uv run pytest -q
uv run processkit version -o json
uv run processkit --help
```

### Interim, non-contract values (to remove before PK1-P8)

- `cli.command-unavailable` for `get context`, `mcp serve` (PK1-P3),
  `lock`, `fetch` (PK1-P4), `auth whoami`, `auth can-i` (PK1-P5), and
  `migrate` (PK1-P7); a conformance test pins this list.
- `sourceCommit` of forty zeros in an unstamped source tree; the text
  output of `version` says so. PK-OUT-005 needs the commit the release
  was built from, which only the release build knows; stamping is
  proposed as a deferral to PK1-P8 (baseline N-11, PK-SEC-030 release
  workflow) and needs the owner's authorization in
  `release-deferrals/` before PK1-P2 is set to done.

### Decisions on the essential ambiguities (interim)

- E-01: `create container NAME` fails with `content-kinds.no-template`.
- E-02: `validate` data is `{outcome, items[{ref, status}]}`; writing
  commands return `data` null.
- N-03: flat locations; the same kind and name in any namespace is
  `ontology.duplicate-name`.

### Ports later phases plug into

- `Upstreams` (P4): `open_snapshot` asks it before every read; the
  no-upstream adapter reports `cli.upstream-not-fetched`.
- `AccessPolicy` (P5): listing, `get`, and `describe` ask it; its digest
  is part of the cache key.
- Operations return `data`, `diagnostics`, `revision`, and `generation`;
  request objects mirror the MCP tool inputs (P3).

### Remaining

See `dev-notes/cycles/PK1-P2/implementation-log.md`.
