---json
{
  "apiVersion": "processkit.projectious.work/v1",
  "kind": "DecisionRecord",
  "metadata": {
    "annotations": {
      "v0.processkit.projectious.work/apiVersion": "\"processkit.projectious.work/v1\"",
      "v0.processkit.projectious.work/metadata/created": "\"2026-05-12T14:00:00Z\"",
      "v0.processkit.projectious.work/metadata/id": "\"DEC-20260512_1400-CalmOtter-use-sqlite\"",
      "v0.processkit.projectious.work/spec/alternatives": "[]"
    },
    "name": "dec-20260512-1400-calmotter-use-sqlite"
  },
  "spec": {
    "applicability": {
      "profiles": [
        "*"
      ]
    },
    "consequences": "- The index is rebuilt from the entity files when it is missing.\n- Only one process writes to the index at a time.",
    "context": "Running a database server on every developer machine proved too costly.",
    "date": "2026-05-12",
    "deciders": [
      "ACTOR-ada",
      "ACTOR-grace"
    ],
    "decision": "The entity index is stored in one SQLite file per repository.",
    "status": "accepted",
    "summary": "Use SQLite for the entity index",
    "supersedes": [
      "DecisionRecord/dec-20260410-0900-boldheron-use-postgres"
    ],
    "title": "Use SQLite for the entity index",
    "triggers": [
      "Choosing where the entity index is stored",
      "Rebuilding the entity index"
    ]
  }
}
---

The measurements are in the storage note.
