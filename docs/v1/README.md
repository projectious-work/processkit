# processkit v1

> **Prerelease.** processkit v1 is under development; nothing of it is
> published. The supported release line is v0.x on `lts/v0`. User
> documentation of the prerelease: [`docs/guide/`](../guide/README.md).

processkit v1 is a provider-neutral context framework. Its normative
contract is a set of feature specifications under [`spec/`](../../spec/),
laid out per the company specification-layout standard
(`.standards/specification-layout-and-lifecycle.md`). This directory holds
the non-normative product documentation around them.

Until #206 the contract was one monolithic draft in `spec/doc/v1/`
(baseline #197). It was cut into the specifications below without changing
any requirement's meaning; every requirement kept its ID. All nine
specifications are frozen at version 1 (#212, 2026-11-11): each has a
`FREEZE.sha256` and a tag `spec/<slug>/v1`, and together they hold 474
numbered requirements. A frozen version is never edited; a change needs
a new version (`<slug>@v2`).

The implementation in `src/processkit` follows these specifications.
Where they leave a choice or contradict themselves, it uses an interim
reading or a provisional default of the integration owner, recorded
for the product owner; the list is in
[`dev-notes/cycles/PK1-P8/baseline.md`](../../dev-notes/cycles/PK1-P8/baseline.md),
section 5. None of those choices is an owner decision yet.

## Specifications

| Specification | Scope | Roadmap |
| --- | --- | --- |
| [`ontology@v1`](../../spec/ontology/v1/overview.md) | Ontology, registry, resource envelope, labels, selectors, Containers | PK1-P1 |
| [`repository-storage@v1`](../../spec/repository-storage/v1/overview.md) | Repository layout, files, serialization, the Git boundary | PK1-P1 |
| [`content-kinds@v1`](../../spec/content-kinds/v1/overview.md) | Standards, skills, process specifications, decisions, documents, MCP catalog | PK1-P1, PK1-P6 |
| [`cli@v1`](../../spec/cli/v1/overview.md) | Commands, root discovery, reviewed plans, configuration, output, platforms | PK1-P2 |
| [`mcp-context-serving@v1`](../../spec/mcp-context-serving/v1/overview.md) | MCP tools, briefing, deterministic assembly, pinned profiles, health | PK1-P3 |
| [`inheritance@v1`](../../spec/inheritance/v1/overview.md) | Upstreams, lock, overrides, final items, provenance | PK1-P4 |
| [`access-control@v1`](../../spec/access-control/v1/overview.md) | Authenticators, Roles, Bindings, the shared server | PK1-P5 |
| [`security@v1`](../../spec/security/v1/overview.md) | Threat model, input limits, release trust, transport hardening | PK1-P2, P3, P5 |
| [`v0-migration@v1`](../../spec/v0-migration/v1/overview.md) | Contract versioning and conversion of v0 content | PK1-P7 |

The roadmap is [`roadmap.yaml`](../../roadmap.yaml). Each phase lists the
specifications it delivers.

## Documentation

- [User guide](../guide/README.md) (prerelease): install, quick start,
  concepts, journeys, authoring, MCP setup, shared server, migration,
  security, troubleshooting.
- [Reference](../guide/README.md#pages), generated: commands,
  diagnostics, exit codes, configuration, kinds, ontology, MCP,
  inheritance, shared server, migration.
- [Release build](../release-build.md) and
  [runtime dependencies](../dependencies.md).
- [Product definition](product-definition.md): purpose, scope, non-goals.
- [Architecture](architecture.md): language and module structure.
- [Verification and release](verification-and-release.md): test strategy,
  release-wide acceptance journeys, and release rules.
- [Decisions](decisions.md): the decisions C1–C10 the specifications cite.
- Product profiles and Twelve-Factor deviations:
  [applicability record](../applicability-record.md).

## Contract hierarchy

Where documents disagree, a specification's schemas and fixtures govern
structure, its numbered requirements govern semantics, and prose explains
intent. Documentation in this directory never overrides a specification. A
contradiction is a specification defect and needs a new specification
version before affected implementation continues.

## Validation

```sh
python3 .standards/standards.py check-specs
uv run scripts/validate-v1-spec.py
uv run python tools/generate.py --check    # also verifies every FREEZE.sha256
```
