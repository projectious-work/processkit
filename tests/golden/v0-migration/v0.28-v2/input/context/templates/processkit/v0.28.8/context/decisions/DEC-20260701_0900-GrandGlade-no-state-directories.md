---
apiVersion: processkit.projectious.work/v2
kind: DecisionRecord
metadata:
  id: DEC-20260701_0900-GrandGlade-no-state-directories
  created: '2026-07-01T09:00:00+00:00'
spec:
  title: No state-based directories for entity kinds
  state: accepted
  decision: Entities of a kind stay in one directory tree, whatever their state.
  context: Moving a file on every state change breaks references to its path.
  consequences: Queries by state go through the index.
  deciders:
  - TEAMMEMBER-thrifty-otter
  decided_at: '2026-07-01T09:00:00+00:00'
  v1:
    spec:
      triggers:
      - Choosing a directory layout for entity files
      applicability:
        profiles:
        - '*'
---
