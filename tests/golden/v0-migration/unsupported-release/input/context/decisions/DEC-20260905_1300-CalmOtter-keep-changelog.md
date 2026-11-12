---
apiVersion: processkit.projectious.work/v1
kind: DecisionRecord
metadata:
  id: DEC-20260905_1300-CalmOtter-keep-changelog
  created: 2026-09-01T09:00:00Z
  labels:
    area: delivery
spec:
  title: Keep a changelog
  state: accepted
  context: Changes reached the main branch without a second reader.
  decision: Keep a changelog.
  consequences: Every change waits for a reviewer.
  deciders:
    - ACTOR-ada
  decided_at: 2026-09-01T09:00:00Z
  v1:
    spec:
      triggers:
        - Opening a pull request
---
