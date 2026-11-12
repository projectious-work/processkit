---
name: event-log
description: Append an entry to the event log after a change to an entity.
license: MIT
metadata:
  processkit:
    apiVersion: processkit.projectious.work/v1
    id: SKILL-event-log
    version: "1.1.0"
    created: 2026-04-06T00:00:00Z
    category: process
    layer: 1
    v1:
      spec:
        triggers:
          - Writing or changing an entity
        sideEffects: project-mutating
        dependencies: []
---

# Event Log

Append one log entry per change. Never edit an entry.
