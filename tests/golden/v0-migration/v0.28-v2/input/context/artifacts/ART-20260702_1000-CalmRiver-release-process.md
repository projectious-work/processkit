---
apiVersion: processkit.projectious.work/v2
kind: Artifact
metadata:
  id: ART-20260702_1000-CalmRiver-release-process
  created: '2026-07-02T10:00:00+00:00'
  updated: '2026-07-05T08:30:00+00:00'
  labels:
    area: delivery
spec:
  name: Release process
  kind: process-definition
  format: markdown
  version: 1.2.0
  owner: TEAMMEMBER-thrifty-otter
  produced_by: ACTOR-codex
  produced_at: '2026-07-02T10:00:00+00:00'
  tags:
  - release
  - process
  v1:
    name: release-process
    spec:
      status: active
      summary: How a release is prepared, checked, and published.
      triggers:
      - Preparing a release
      workItemType: release
      stateMachine:
        initial: published
        states:
        - id: published
          title: Published
          terminal: true
        transitions: []
---

# Release process

1. Freeze the branch.
2. Run the release checks.
3. Publish.
