# PK1-P1 — ontology and content model (development note)

Status: implemented on `feat/pk1-p2-cli-impl`; awaiting the integration
owner's acceptance run and the independent conformance review. The
roadmap status is unchanged.

## What exists

- One source of truth: `ontology/source/` and the frozen `spec/` trees.
  `tools/generate.py` writes `src/processkit/_data/` (registry, schemas,
  templates, catalogs, discriminator fixtures, manifest) and
  `docs/reference/`; `--check` reports drift and verifies every
  `FREEZE.sha256`.
- The registry with exactly 90 concepts (20 T, 22 P, 24 D, 24 C; 68
  definition, 22 instance) and eight relation types, ontology version
  `1.0.0`.
- The validation engine: envelope, Containers, namespaces, typed
  references, relations, extensions, and the rules of the six content
  kinds, with the diagnostic codes of the frozen `errors` blocks.
- Deterministic serialization, the safe YAML subset, front matter
  delimiters, bounded parsing, and path containment.

## Check it

```sh
uv run pytest -q
uv run python tools/generate.py --check
uv run processkit api-resources -o json
```

## Agent proposals that need owner sign-off

- All 90 concept descriptions and every concept schema or fragment
  without a frozen source (baseline N-08).
- The kind-to-concept mapping (N-07), in particular OntologyExtension to
  SchemaSpecification (F-14e).

## Defaults applied and open defects

See `dev-notes/cycles/PK1-P2/implementation-log.md` ("Contract defects
and open readings", "Not satisfied or only in part") and
`plan-amendments.md` (E-01, E-02, N-03).
