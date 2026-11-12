---
apiVersion: processkit.projectious.work/v1
kind: DecisionRecord
metadata:
  id: DEC-20260410_0900-BoldHeron-use-postgres
  created: 2026-04-10T09:00:00Z
  updated: 2026-05-12T14:00:00Z
  labels:
    area: storage
spec:
  title: Use PostgreSQL for the entity index
  state: superseded
  context: The entity index needs a query engine that several agents can use.
  decision: The entity index is stored in a PostgreSQL database.
  rationale: |
    PostgreSQL is already operated by the team and supports concurrent
    writers.
  alternatives:
    - option: SQLite
      rejected_because: A single writer was seen as too limiting.
  consequences: Every developer machine needs a running PostgreSQL server.
  deciders:
    - ACTOR-ada
  decided_at: 2026-04-10T09:00:00Z
  superseded_by: DEC-20260512_1400-CalmOtter-use-sqlite
  supersedes: null
  related_workitems:
    - BACK-20260411_1000-SwiftLynx-migrate-storage
  v1:
    spec:
      triggers:
        - Choosing where the entity index is stored
---


See the storage note for the measurements.
