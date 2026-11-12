---
name: decision-record
description: |
  Record decisions with rationale, alternatives, and consequences.
metadata:
  processkit:
    apiVersion: processkit.projectious.work/v2
    id: SKILL-decision-record
    version: "1.4.0"
    created: 2026-04-06T00:00:00Z
    category: processkit
    layer: 2
    uses:
      - skill: event-log
        purpose: "Log an event after every write."
    provides:
      primitives: [DecisionRecord]
      mcp_tools: [record_decision, query_decisions]
      assets: [decisionrecord]
    commands:
      - name: decision-record-write
        args: "decision-title"
        description: "Record a new decision with the given title"
    v1:
      spec:
        triggers:
          - Recording a decision
        sideEffects: project-mutating
---

# Decision Record

Use the asset `assets/decisionrecord.yaml` as the starting point.
