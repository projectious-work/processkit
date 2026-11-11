# PK1-P1/P2 — implementation log

Kept by the implementation track. One section per wave; per work package:
requirements addressed, files, tests, deviations, risks, proposed
specification changes. The acceptance suite is never read or run here
(amendment F-02); all tests of this track live under `tests/unit/`
(the task brief narrows the plan's `tests/component` and
`tests/conformance` directories to `tests/unit/`).

## Wave 0 — foundations (WP-01, WP-02, WP-03) and WP-06

### WP-01 Skeleton, tooling, architecture guard

- Requirements: PK-SEC-005 (part), PK-SEC-011/-031 (repository part),
  PK-ARCH-001, -002, -010, -011, -014, -015.
- Files: `pyproject.toml` (ruff, line length 80), `uv.lock`,
  `src/processkit/core/ports.py`, package skeleton, `tests/fakes/`,
  `tests/unit/test_architecture.py`, `docs/dependencies.md`.
- Deviation: the `Upstreams` port is `missing(names) -> names` and the
  `AccessPolicy` port is `readable(verb, kind, namespace, name)`; the
  plan's wider signatures arrive with P4 and P5. `Confirmer` gained
  `present(plan, dry_run)` so the plan is shown before the
  committed-target check (I-11 step 2).

### WP-02 Result and diagnostic kernel

- Requirements: PK-CLI-003, -027, -028; PK-OUT-004, -006, -007, -009;
  PK-SEC-022.
- Files: `src/processkit/core/kernel/*`; tests `tests/unit/kernel/`.
- Deviation: `storage.path-traversal`, `.symlink-escape`,
  `.special-file`, `.case-collision` take their category from the caller
  (`usage` from an argument, `validation` in the repository), as
  repository-storage@v1 `paths.category` states; I-01 named only the
  severity override.
- Risk: operator `redaction.patterns` are arbitrary regular expressions;
  facts are cut to 8192 characters before redaction to bound the cost.

### WP-03 Release data generator and catalogs

- Requirements: PK-MODEL-004; PK-STORE-030; PK-PROC-006; PK-ARCH-013.
- Files: `tools/generate.py`, `tools/gen/docs.py`, `ontology/source/
  {kinds,diagnostics,config-keys,release}.json`, `src/processkit/_data/`,
  `docs/reference/`, `src/processkit/adapters/release_data.py`.
- Notes: every schema of every frozen specification is packaged by
  `$id` (v0-migration included; harmless and needed by P7). Discriminator
  fixtures are packaged under `_data/fixtures/` (F-11). The catalog also
  lists the HTTP rejection codes of security@v1 (used from P5).
- Interim, non-contract values (F-18): `cli.command-unavailable`;
  `sourceCommit` of forty zeros in an unstamped tree.

### WP-06 Ontology source, registry, concept schemas

- Requirements: PK-PROD-003; PK-MODEL-001, -002, -005, -006, -016, -030,
  -051 to -056, -058 to -060; PK-STD-004.
- Files: `ontology/source/concepts.json`, `relation-types.json`,
  `tools/gen/ontology.py`, `fixtures/discriminators/`, tests
  `tests/unit/ontology/` (written by a sub-agent, gate re-run here).
- Agent proposals awaiting owner sign-off (N-08): all 90 descriptions
  and every authored concept schema and fragment.
- Readings chosen: a concept's `relations` lists only relation types
  that name it explicitly; Container and its discriminators list
  `hierarchy` (registry example entry) although Bindings of that type
  exclude Containers; the Lifecycle fragment is an object while the
  frozen Container schema uses a bare enum.

Tests after wave 0: `uv run pytest -q` 75 passed; `ruff` clean;
`tools/generate.py --check` clean; freeze check clean.
