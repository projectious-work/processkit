---
apiVersion: processkit.projectious.work/v1
kind: DecisionRecord
metadata:
  id: DEC-20260901_0900-AmberWolf-review-every-change
  created: 2026-09-01T09:00:00Z
  labels:
    area: delivery
spec:
  title: Review every change
  state: accepted
  context: Changes reached the main branch without a second reader.
  decision: Review every change.
  consequences: Every change waits for a reviewer.
  deciders:
    - ACTOR-ada
  decided_at: 2026-09-01T09:00:00Z
  v1:
    triggers:
      - Opening a pull request
---
