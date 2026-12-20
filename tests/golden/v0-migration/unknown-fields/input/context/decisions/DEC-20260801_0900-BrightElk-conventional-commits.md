---
apiVersion: processkit.projectious.work/v2
kind: DecisionRecord
owner_team: platform
metadata:
  id: DEC-20260801_0900-BrightElk-conventional-commits
  created: '2026-08-01T09:00:00+00:00'
  reviewed_by: ACTOR-ada
  labels:
    area: delivery
spec:
  title: Use Conventional Commits
  state: accepted
  decision: Every commit message follows Conventional Commits.
  context: Release notes were written by hand from unstructured messages.
  consequences: A commit hook rejects other messages.
  deciders:
  - ACTOR-ada
  decided_at: '2026-08-01T09:00:00+00:00'
  related:
  - DEC-20260620_1030-MerryWren-squash-merge
  - BACK-20260802_0900-NeatSwan-follow-up
  v1:
    spec:
      triggers:
      - Writing a commit message
---
