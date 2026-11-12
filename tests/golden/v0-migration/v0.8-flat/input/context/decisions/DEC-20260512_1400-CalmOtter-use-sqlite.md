---
apiVersion: processkit.projectious.work/v1
kind: DecisionRecord
metadata:
  id: DEC-20260512_1400-CalmOtter-use-sqlite
  created: 2026-05-12T14:00:00Z
spec:
  title: Use SQLite for the entity index
  state: accepted
  context: Running a database server on every developer machine proved too costly.
  decision: The entity index is stored in one SQLite file per repository.
  alternatives: []
  consequences:
    - The index is rebuilt from the entity files when it is missing.
    - Only one process writes to the index at a time.
  deciders:
    - ACTOR-ada
    - ACTOR-grace
  decided_at: "2026-05-12T14:00:00+00:00"
  supersedes: DEC-20260410_0900-BoldHeron-use-postgres
  v1:
    spec:
      triggers:
        - Choosing where the entity index is stored
        - Rebuilding the entity index
      applicability:
        profiles: ["*"]
---

The measurements are in the storage note.
