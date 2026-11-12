---
apiVersion: processkit.projectious.work/v1
kind: DecisionRecord
metadata:
  id: DEC-20260620_1030-MerryWren-squash-merge
  created: 2026-06-20T10:30:00+02:00
  labels:
    area: delivery
    team: platform
spec:
  title: Squash-merge every pull request
  state: accepted
  context: The history of the main branch was hard to read.
  decision: Every pull request is merged as one commit.
  rationale: "  One commit per change keeps the history readable.  "
  consequences: The commits of a branch are lost after the merge.
  deciders:
    - TEAMMEMBER-merry-wren
  decided_at: "2026-06-20T10:30:00+02:00"
  supersedes: []
  v1:
    spec:
      triggers:
        - Merging a pull request
---
