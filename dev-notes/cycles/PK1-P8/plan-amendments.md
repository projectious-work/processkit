# PK1-P8 — plan amendments after review (plan revision 2)

Integration owner: the primary session. Designated plan reviewer: Claude
Opus 5.5 (`claude-opus-5-5`, Anthropic), a separate agent without the
author's reasoning. Review: `plan-review.md`, verdict "approve with
amendments", 1 round (1 blocking, 12 major, 9 minor findings).

This file amends `plan.md`, `baseline.md`, and `conformance-matrix.md`;
where it disagrees with them, this file governs. Findings F1 to F22 of
`plan-review.md` are accepted with the amendment stated there. The points
that change the work most:

| Finding | Amendment |
|---|---|
| F1 | WP8-00 is replaced by entry gate E0: PK1-P5 closes in its own cycle (verification round 2 by the PK1-P5 verifier, records on `feat/pk1-p5-access`); PK1-P8 then merges that branch tip and owns no PK1-P5 row. The PK1-P5 tracks count in the three-agent cap. |
| F1 (V-08, V-09) | Correction by the integration owner: the instruction to the PK1-P5 implementation track to implement V-08 and V-09 as "restrictive interim readings" was wrong and is withdrawn. Both change behavior that numbered requirements of `access-control@v1` state (PK-ACC-012, -035, -037, -039); an interim reading resolves an ambiguity and may not override a requirement. The track restores the contract behavior; V-08 and V-09 stay open owner decisions with a proposed `access-control@v2` change. |
| F2 | The matrix gains PK-PROD-002, -013, -024 (496 rows). |
| F3 | Rows whose closure no verifier re-checked carry the qualifier "closure not independently verified" and are mandatory targets of the PK1-P8 verification. |
| F5 | PK-SEC-010/-030 and PK-PERF-001 to -004 are "blocked by an owner decision" (signing, reference host), not deferred. WP8-10 is the host phase, run by the human operator. |
| F7 | The host handover and its dry-run case are produced in PK1-P8; the documentation-site build, a secret scan, and an `https` fetch fixture are attempted in the container. |
| F8 | Release build: an explicit allow-list for the source distribution (no `archive/`, `src/context`, `.standards`, harness directories, or the alpha key), the pinned and hashed build-requirement closure, a static security analysis gate, a license review of the locked closure, an SBOM from the lock, a version-consistency gate, and the tree ID as source identity. |
| F9 | The artifact run installs with the hashed lock export as constraints, tests the base install and the `server` extra, unsets `PYTHONPATH` and `VIRTUAL_ENV`, asserts the module resolves into the installed `site-packages`, and uses a PATH that holds only `git`. |
| F10 | Performance is measured by the literal method after E0 on an idle container, with the five investigations the review lists; each cause is classified as defect, frozen-design cost, or owner question (load model). |
| F11 | H-03 (the code for a well-formed reference of a kind that is not allowed) is not a wording change; it goes to the owner list. H-04 (listing allowed values) needs the differential non-disclosure oracle. Removing the dead later-phase stub mechanism is contract-neutral. |
| F12 | v0.x stays the supported default in README, SECURITY.md, and MAINTENANCE.md; v1 documentation is labelled prerelease. |

## Owner-decision list

The thirteen items the review found missing or misstated are added to
`baseline.md` section 5 by the documentation work package, including the
correction that records of earlier cycles which say "owner decision" for
a choice of the integration owner are reworded: until the owner answers,
every such choice is an interim reading or a provisional default of the
integration owner.

## What the integration owner may and may not decide

Recorded after F1, for the remaining work: the integration owner chooses
between readings where the frozen contract is silent or contradicts
itself, by the contract hierarchy, and records the choice for the owner.
The integration owner does not change behavior that a numbered
requirement states, does not accept residual security risk on the
owner's behalf, and does not sign, tag, publish, or merge to `main`.
