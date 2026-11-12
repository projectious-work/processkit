---json
{
  "apiVersion": "processkit.projectious.work/v1",
  "kind": "DecisionRecord",
  "metadata": {
    "annotations": {
      "v0.processkit.projectious.work/apiVersion": "\"processkit.projectious.work/v1\"",
      "v0.processkit.projectious.work/metadata/created": "\"2026-04-10T09:00:00Z\"",
      "v0.processkit.projectious.work/metadata/id": "\"DEC-20260410_0900-BoldHeron-use-postgres\"",
      "v0.processkit.projectious.work/metadata/updated": "\"2026-05-12T14:00:00Z\"",
      "v0.processkit.projectious.work/spec/related_workitems": "[\"BACK-20260411_1000-SwiftLynx-migrate-storage\"]",
      "v0.processkit.projectious.work/spec/superseded_by": "\"DEC-20260512_1400-CalmOtter-use-sqlite\"",
      "v0.processkit.projectious.work/spec/supersedes": "null"
    },
    "labels": {
      "area": "storage"
    },
    "name": "dec-20260410-0900-boldheron-use-postgres"
  },
  "spec": {
    "alternatives": [
      {
        "reason": "A single writer was seen as too limiting.",
        "title": "SQLite"
      }
    ],
    "consequences": "Every developer machine needs a running PostgreSQL server.",
    "context": "The entity index needs a query engine that several agents can use.",
    "date": "2026-04-10",
    "deciders": [
      "ACTOR-ada"
    ],
    "decision": "The entity index is stored in a PostgreSQL database.",
    "status": "superseded",
    "summary": "Use PostgreSQL for the entity index",
    "title": "Use PostgreSQL for the entity index",
    "triggers": [
      "Choosing where the entity index is stored"
    ]
  }
}
---
## Rationale

PostgreSQL is already operated by the team and supports concurrent
writers.

See the storage note for the measurements.
