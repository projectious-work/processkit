---json
{
  "apiVersion": "processkit.projectious.work/v1",
  "kind": "DecisionRecord",
  "metadata": {
    "annotations": {
      "v0.processkit.projectious.work/apiVersion": "\"processkit.projectious.work/v2\"",
      "v0.processkit.projectious.work/metadata/created": "\"2026-07-01T09:00:00+00:00\"",
      "v0.processkit.projectious.work/metadata/id": "\"DEC-20260701_0900-GrandGlade-no-state-directories\""
    },
    "name": "dec-20260701-0900-grandglade-no-state-directories"
  },
  "spec": {
    "applicability": {
      "profiles": [
        "*"
      ]
    },
    "consequences": "Queries by state go through the index.",
    "context": "Moving a file on every state change breaks references to its path.",
    "date": "2026-07-01",
    "deciders": [
      "TEAMMEMBER-thrifty-otter"
    ],
    "decision": "Entities of a kind stay in one directory tree, whatever their state.",
    "status": "accepted",
    "summary": "No state-based directories for entity kinds",
    "title": "No state-based directories for entity kinds",
    "triggers": [
      "Choosing a directory layout for entity files"
    ]
  }
}
---
