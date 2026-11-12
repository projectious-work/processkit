---
name: release-notes
description: >
  Write the release notes of a version from the merged pull requests.
compatibility: Works with any harness that reads Agent Skills.
metadata:
  processkit:
    apiVersion: processkit.projectious.work/v1
    id: SKILL-release-notes
    version: "2.0.1"
    created: 2026-05-01T00:00:00Z
    category: process
    layer: 3
    uses:
      - skill: changelog
        purpose: Read the unreleased entries.
    provides:
      mcp_tools: []
    v1:
      spec:
        triggers:
          - Preparing a release
          - Writing release notes
        sideEffects: read-only
---

Intro text before the first heading.

# Release Notes

Run `scripts/collect.sh` and group the entries by type.
