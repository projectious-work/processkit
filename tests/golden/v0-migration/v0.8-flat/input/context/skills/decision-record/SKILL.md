---
name: decision-record
description: |
  Record decisions with their context, alternatives, and consequences.
  Use when a consequential choice is made.
metadata:
  processkit:
    apiVersion: processkit.projectious.work/v1
    id: SKILL-decision-record
    version: "1.0.0"
    created: 2026-04-06T00:00:00Z
    category: process
    layer: 2
    uses:
      - skill: event-log
        purpose: Log an event after every decision that is recorded.
    provides:
      primitives: [DecisionRecord]
      templates: [decisionrecord]
    v1:
      spec:
        triggers:
          - Recording a decision
        sideEffects: project-mutating
---

# Decision Record

## Intro

Write one file per decision. See `references/adr-template.md`.
