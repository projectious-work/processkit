# ontology@v2 — changes from ontology@v1

Rationale: `inheritance@v2` adds the required member `visibility` to item
provenance (owner decision 2026-11-14 on issue #220, owner decision Q3 of
2026-11-15). The v1 status schema refers to the closed provenance schema
of `inheritance@v1` and would reject that member, so the status schema
now refers to the provenance schema of `inheritance@v2`. Nothing else
changes.

## Requirements

Added: none. Changed: none (PK-MODEL-062 keeps its text; the schema it
names is the one of this version). Retired: none.

## Files

- `SPEC.toml`: version 2, draft, supersedes, roadmap PK1-P11, issue 220,
  decision `owner 2026-11-14 #220`.
- `schemas/status.schema.json`: `provenance` and
  `references[].origin` refer to
  `https://schemas.projectious.work/processkit/v1/inheritance/v2/provenance.schema.json`;
  new `$id`
  `https://schemas.projectious.work/processkit/v1/ontology/v2/status.schema.json`.
- `interfaces.yaml`: `version` 2; the `$id` of the status schema; the
  provenance member of `status` cites `inheritance@v2`.

Every other file is byte-identical to `ontology@v1`.
