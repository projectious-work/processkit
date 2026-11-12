---
apiVersion: processkit.projectious.work/v1
kind: Process
metadata:
  id: PROC-release
  version: "1.3.0"
  created: 2026-04-07T00:00:00Z
  labels:
    area: delivery
spec:
  name: release
  description: |
    Prepare, check, and publish a version.
  roles:
    - release-manager
  steps:
    - name: freeze
      role: release-manager
      description: Stop merging to the main branch.
    - name: publish
      role: release-manager
      description: Tag the version and publish the notes.
      uses_skill: release-notes
      on_failure: halt
  definition_of_done: The version is tagged and the notes are published.
  cadence: weekly
  v1:
    spec:
      status: active
      owner: Release managers
      workItemType: release
      triggers:
        - Publishing a version
      stateMachine:
        initial: published
        states:
          - id: published
            title: Published
            terminal: true
        transitions: []
---

# Release

The release manager freezes the branch, then publishes.
