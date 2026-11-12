---
apiVersion: processkit.projectious.work/v2
kind: Artifact
metadata:
  id: ART-20260803_0900-KindDove-hotfix-process
  created: '2026-08-03T09:00:00+00:00'
  labels:
    area: delivery
spec:
  name: Hotfix process
  kind: process-definition
  version: 1.0.0
  owner: TEAMMEMBER-kind-dove
  v1:
    name: hotfix
    spec:
      status: active
      summary: How an urgent fix reaches production.
      triggers:
      - Fixing a production defect
      workItemType: hotfix
      stateMachine:
        initial: done
        states:
        - id: done
          title: Done
          terminal: true
        transitions: []
---

# Hotfix process

Fix on a branch, review, release.
