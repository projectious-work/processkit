# PK1-P1 — ontology and content model (development note)

Status: in verification. Implemented on the implementation track branch
`feat/pk1-p2-cli-impl`, which the integration owner merges into
`feat/pk1-p2-cli`. Integration loop 1 and independent verification
round 1 returned findings; both sets are corrected (see the
implementation log). Open: repeated verification, owner decisions, and
the roadmap status change, which follows the product owner's approval
in a separate `chore/` pull request (PK1-P8 baseline, A8-12).

## 2026-11-12 State of the phase

### What exists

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

### Check it

```sh
uv run pytest -q
uv run python tools/generate.py --check
uv run processkit api-resources -o json
```

### Agent proposals that need owner sign-off

- All 90 concept descriptions and every concept schema or fragment
  without a frozen source (baseline N-08).
- The kind-to-concept mapping (N-07), in particular OntologyExtension to
  SchemaSpecification (F-14e).

### Recorded inspections

- PK-MODEL-030 (should): the authored concept schemas and fragments use
  `title`, `description`, `owner`, and `version` with the meaning of
  Dublin Core `title`, `description`, `publisher`/`creator`, and
  `hasVersion` only where the meaning fits; no other descriptive term is
  introduced. Provenance is the frozen `inheritance@v1` shape
  (`origin`, `overrides`), which maps to PROV `wasDerivedFrom` and
  `wasRevisionOf`; the cycle adds no competing provenance member. No
  RDF, OWL, SHACL, or JSON-LD dependency exists (architecture test:
  runtime imports are `jsonschema`, `referencing`, `yaml`).
- PK-MODEL-050: items are selected only by kind, namespace, label
  selector, and the `AccessPolicy` port (`core/serving/listing.py`,
  `core/operations/common.py`). The key catalog has no visibility or
  hiding key, no schema has such a field, and no command has such an
  option. Items that fail identity or envelope checks are not served,
  but `validate` reports each of them; that is validation, not hiding.

### Defaults applied and open defects

See `dev-notes/cycles/PK1-P2/implementation-log.md` ("Contract defects
and open readings", "Not satisfied or only in part") and
`plan-amendments.md` (E-01, E-02, N-03).
