# PK1-P7 — migrate v0 governance content

Roadmap phase PK1-P7. Contract: `spec/v0-migration/v1` (frozen).
Cycle notes: `dev-notes/cycles/PK1-P7/` (baseline, plan, review,
amendments, implementation log, traceability).

## What works

- `processkit migrate --from v0` converts tracked v0 decision
  records, skills, and process definitions below `context/` to v1
  content, by the table `ontology/source/v0-mapping.json`. It shows a
  plan, always asks for confirmation, checks that every replaced or
  deleted file is committed, writes before it deletes, and removes
  the directories it emptied. It makes no backup.
- `--dry-run`, `--dry-run=server`, `--yes`, `-o json` as for the
  other writing commands. `data` has the shape of
  `migrate-result.schema.json`.
- A value that no row carries becomes an annotation or stops the run.
  A v1 value without a v0 counterpart comes from the v1 supplement in
  the v0 source.
- `processkit migrate` without `--from` rewrites items of an older
  supported content API version. v1 has one version, so it reports
  `migration.nothing-to-migrate`.
- Reference: `docs/reference/migration.md` (generated).

## How to check it

```sh
uv run pytest tests/unit -q
uv run python tools/generate.py --check
uv run ruff check src tools tests/unit tests/fakes
```

The corpus proofs are `tests/unit/cli/test_migrate_cli.py` (real Git
repositories) and `tests/unit/operations/test_migrate.py` (recording
file system). By hand, in a copy of a corpus:

```sh
cp -r tests/golden/v0-migration/v0.24-nested/input /tmp/demo
cd /tmp/demo && git init -q && git add -A && git commit -qm input
processkit migrate --from v0 --dry-run
processkit migrate --from v0 --yes && processkit validate
```

## Landing check

Plan section 3 was checked on the phase branch before the first
change; every assumption held (details in the implementation log).
The phase started from the PK1-P4 code; PK1-P5 ran in parallel.

## Readings applied

Essential readings E-01 to E-06 and the defaults N-01 to N-34 are
applied as provisional defaults of the integration owner; none is an
owner approval. Each corpus README lists the golden outputs that
depend on a reading. Candidates for `v0-migration@v2`: E-01, E-02,
E-05, E-06, N-28 to N-32.

## Known migration burdens (for the owner)

The contract makes these necessary; the command reports each as a
manual action and lists all of them in one dry run.

- Every real v0 item needs a v1 supplement: decision records
  `triggers`; skills `triggers` and `sideEffects`; process
  definitions `status`, `owner`, `workItemType`, `stateMachine` (and
  for Artifacts `summary`, `triggers`). Migration is all or nothing.
- A v0 skill without `uses` also needs `dependencies` in its
  supplement, because the v1 schema requires the field.
- A decision record or process definition without labels needs
  `applicability` in its supplement
  (`content-kinds.applicability-missing`).
- A state machine with a transition names a Role; that Role must
  exist as v1 content before the run (`ontology.unresolved-reference`
  otherwise).
- Front matter with YAML anchors (written by the v0 tools for shared
  lists) is unreadable; in `context/artifacts/` that blocks the run
  (E-05).
- A body or value over 4096 characters cannot be annotated.
- A moved skill script loses its executable bit (N-11).

## Open

- Owner decisions on E-01 to E-06 and on the burdens above.
- Proposed `cli@v2` clarification: outcome `refused` with non-empty
  `changes` when a source changes between the first write and its
  delete.
- PK-COMPAT-002, PK-COMPAT-005, and the release-notes half of
  PK-COMPAT-004 belong to PK1-P8.
- Run time and envelope size on a large v0 tree were not measured.
