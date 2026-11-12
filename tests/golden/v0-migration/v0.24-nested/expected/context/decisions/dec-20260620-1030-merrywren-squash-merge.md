---json
{
  "apiVersion": "processkit.projectious.work/v1",
  "kind": "DecisionRecord",
  "metadata": {
    "annotations": {
      "v0.processkit.projectious.work/apiVersion": "\"processkit.projectious.work/v1\"",
      "v0.processkit.projectious.work/metadata/created": "\"2026-06-20T10:30:00+02:00\"",
      "v0.processkit.projectious.work/metadata/id": "\"DEC-20260620_1030-MerryWren-squash-merge\"",
      "v0.processkit.projectious.work/spec/supersedes": "[]"
    },
    "labels": {
      "area": "delivery",
      "team": "platform"
    },
    "name": "dec-20260620-1030-merrywren-squash-merge"
  },
  "spec": {
    "consequences": "The commits of a branch are lost after the merge.",
    "context": "The history of the main branch was hard to read.",
    "date": "2026-06-20",
    "deciders": [
      "TEAMMEMBER-merry-wren"
    ],
    "decision": "Every pull request is merged as one commit.",
    "status": "accepted",
    "summary": "Squash-merge every pull request",
    "title": "Squash-merge every pull request",
    "triggers": [
      "Merging a pull request"
    ]
  }
}
---
## Rationale

One commit per change keeps the history readable.
