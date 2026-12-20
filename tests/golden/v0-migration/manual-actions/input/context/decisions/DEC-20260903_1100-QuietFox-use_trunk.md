---
apiVersion: processkit.projectious.work/v1
kind: DecisionRecord
metadata:
  id: DEC-20260903_1100-QuietFox-use_trunk
  created: 2026-09-01T09:00:00Z
  labels:
    area: delivery
spec:
  title: Develop on one trunk
  state: accepted
  context: Changes reached the main branch without a second reader.
  decision: Develop on one trunk.
  consequences: Every change waits for a reviewer.
  deciders:
    - ACTOR-ada
  decided_at: 2026-09-01T09:00:00Z
  v1:
    spec:
      triggers:
        - Opening a pull request
---
