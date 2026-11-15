# inheritance@v2 — changes from inheritance@v1

Rationale: owner decision 2026-11-14 on issue #220 (standards delivery by
pull request) and owner decision Q3 of 2026-11-15 (three classification
classes). Inheritance stays the accumulator; it gains the tracking
policy, the item classification, the effective class in provenance, and
`processkit deliver` as the second command that reads upstreams.

## Requirements

Added:

- PK-INH-063: `[[upstream]] track` (`major`, `minor`, `patch`, `pin`),
  its default, the admits relation, and `inheritance.track-ref-invalid`.
- PK-INH-064: classes `public`, `internal`, `restricted` (widest first);
  `[downstream] visibility`, `public`, `internal`, and the existing
  `restricted`; default `internal`; classification of local items.
- PK-INH-065: effective class along the inheritance chain (narrowing
  only; `restricted` exactly when `provenance.restricted` is true;
  overrides and merged candidates take the narrowest class; no order
  dependence).
- PK-INH-066: `inheritance.visibility-widened` and
  `inheritance.visibility-unknown-item`; neither makes an upstream invalid.

Changed:

- PK-INH-002: `processkit deliver` computes target locks by the same rules
  from the upstream data it read for the target.
- PK-INH-003: upstream reads only in `processkit fetch` and, for its
  targets, `processkit deliver`; `processkit lock` named as offline.
- PK-INH-034: credential rule scoped to `fetch`; `deliver` uses the
  credentials of `pull-request-delivery@v1`.
- PK-INH-055: provenance gains `visibility`; status is that of
  `ontology@v2`.
- PK-INH-040, PK-INH-044, PK-INH-054: citations only (`cli@v2`,
  `repository-storage@v2`); behaviour unchanged.

Retired: none.

## Files

- `SPEC.toml`: version 2, draft, supersedes, roadmap PK1-P11 and PK1-P12,
  issue 220, decisions `owner 2026-11-14 #220` and `owner 2026-11-15 Q3`.
- `requirements.md`: the requirements above; new sections "Tracking
  policy" and "Classification"; scope paragraph names the v2 versions.
- `interfaces.yaml`: `track` key; `[downstream]` keys; new sections
  `tracking`, `classification`, `delivery_reads`; `visibility` in
  `results.provenance`; three new codes in `errors`; `git_boundary` scope
  and remote writes by `deliver`; citations of the v2 versions; one open
  owner point in `open` (the delivery trigger model).
- `journeys.md`: journeys 13 (classification across three levels) and 14
  (tracking policy declarations); component-test notes for the admits
  relation and the `deliver` clauses; commands are those of `cli@v2`.
- `overview.md`: owner goal of version 2, boundaries citing the v2
  versions and the two new slugs, design notes, the open owner point.
- `schemas/inheritance-config.schema.json`: `track`, `visibility`,
  `public`, `internal`; new `$id`
  `https://schemas.projectious.work/processkit/v1/inheritance/v2/inheritance-config.schema.json`.
- `schemas/provenance.schema.json`: required member `visibility`
  (`public`, `internal`, `restricted`; `restricted` exactly when
  `restricted` is true); new `$id`
  `https://schemas.projectious.work/processkit/v1/inheritance/v2/provenance.schema.json`.

Every other file is byte-identical to `inheritance@v1`; the lock format
and its schema are unchanged.
