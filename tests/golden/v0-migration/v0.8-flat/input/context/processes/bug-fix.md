---
apiVersion: processkit.projectious.work/v1
kind: Process
metadata:
  id: PROC-bug-fix
  version: "1.0.0"
  created: 2026-04-07T00:00:00Z
spec:
  name: bug-fix
  description: "Diagnose, reproduce, fix, and verify a defect."
  triggers:
    - bug.reported
  roles:
    - developer
    - reviewer
  steps:
    - name: reproduce
      role: developer
      description: Reproduce the defect and note expected and actual behavior.
      uses_skill: event-log
    - name: fix
      role: developer
      description: Make the smallest change that removes the defect.
    - name: review
      role: reviewer
      description: Review the change.
      gates:
        - GATE-code-review-passed
  definition_of_done: >
    The defect no longer occurs and the change is reviewed and merged.
  parallel: false
  retryable: true
  v1:
    spec:
      status: active
      owner: Engineering leads
      workItemType: bug
      applicability:
        profiles: ["*"]
      stateMachine:
        initial: reported
        states:
          - id: reported
            title: Reported
          - id: fixed
            title: Fixed
            terminal: true
        transitions:
          - from: reported
            to: fixed
            roles:
              - Role/developer
---

# Bug fix

A defect is reproduced, fixed, and reviewed.
