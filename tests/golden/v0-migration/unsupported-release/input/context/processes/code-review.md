---
apiVersion: processkit.projectious.work/v1
kind: Process
metadata:
  id: PROC-code-review
  version: "1.0.0"
  created: 2026-04-07T00:00:00Z
  labels:
    area: delivery
spec:
  name: code-review
  description: Review a change before it is merged.
  triggers:
    - pull-request.opened
  roles:
    - reviewer
  steps:
    - name: read
      role: reviewer
      description: Read the change and its tests.
  definition_of_done: The change is approved or sent back.
  v1:
    spec:
      status: active
      owner: Engineering leads
      workItemType: review
      stateMachine:
        initial: done
        states:
        - id: done
          title: Done
          terminal: true
        transitions: []
---

# Code review

A reviewer reads every change.
