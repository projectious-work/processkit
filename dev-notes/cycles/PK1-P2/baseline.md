# PK1-P1 and PK1-P2 — baseline

Step 0 of the spec-driven development cycle
(`.standards/spec-driven-development-cycle.md`). Companion files:
[`traceability.md`](traceability.md) (requirement inventory) and
[`plan.md`](plan.md) (implementation plan). Status: draft for review by the
integration owner. Nothing here changes a specification.

## 1. Frozen specification versions

All five were frozen in #212 (commit `ee2efce4`, `status = "frozen"` in each
`SPEC.toml`, digests in each `FREEZE.sha256`).

| Version | Roadmap phase | Role in this cycle |
|---|---|---|
| `ontology@v1` | PK1-P1 | contract |
| `repository-storage@v1` | PK1-P1 | contract |
| `content-kinds@v1` | PK1-P1 | contract |
| `cli@v1` | PK1-P2 | contract |
| `security@v1` | PK1-P2 (also P3, P5) | contract for the parts a CLI without server, upstreams, and release uses |

The implementing agent verifies the freeze before wave 0 and at every
integration checkpoint:

```sh
for s in ontology repository-storage content-kinds cli security; do
  (cd spec/$s/v1 && sha256sum -c FREEZE.sha256 --quiet) || echo "DRIFT $s"
done
```

## 2. Scope

In scope: everything the five versions make observable through the
commands `init`, `create`, `apply`, `validate`, `format`, `get TYPE`,
`get TYPE NAME`, `describe`, `api-resources`, `explain`, `config view`,
`version`, and `--version`, `--help`; the application core they need; the
published registry, schemas, templates, and fixtures as release-owned
package data; and the argument grammar of every `cli@v1` command, so
parse-level rules hold for the whole command set.

Out of scope, owned by later phases:

| Later phase | Owns | This cycle leaves |
|---|---|---|
| PK1-P3 `mcp-context-serving@v1` | `get context`, MCP adapter, briefing, pinned profiles, request limits | operations return tool-shaped `data`, `diagnostics`, `revision`, `generation`; the `get context` and `mcp serve` grammar is parsed and answers "not available" (N-12) |
| PK1-P4 `inheritance@v1` | upstreams, `lock`, `fetch`, overrides, winners, provenance of inherited items | an `Upstreams` port with a no-upstream adapter; `status.provenance` with a local origin; override shapes validated by schema only |
| PK1-P5 `access-control@v1` | authenticators, Role and Binding authorization, `auth`, shared server, transport hardening | an `AccessPolicy` port with the `local` allow-all adapter (PK-ACC-046) |
| PK1-P7 `v0-migration@v1` | `migrate` | grammar parsed; answers "not available" |
| PK1-P8 | release build, signing, platform matrix, dependency gate | `docs/dependencies.md` and `uv.lock` kept current |

Requirement counts: 268 normative requirements; 202 in scope, 36 in scope
in part, 28 deferred (P3 2, P4 5, P5 9, P8 12), 2 not applicable. Rows:
`traceability.md`.

## 3. Applicable files

For each of the five versions: `requirements.md` (normative),
`interfaces.yaml` (interface catalog, normative where a requirement cites
it), `journeys.md` (acceptance journeys), `schemas/`, `examples/` (only
`content-kinds@v1` has examples), `overview.md` (explanatory; reviewed for
contradiction only).

| Version | Schemas | Examples | Journeys |
|---|---|---|---|
| `ontology@v1` | `resource-metadata`, `container`, `status`, `ontology-extension`, `ontology-registry` | — | J1 to J10 |
| `repository-storage@v1` | `content-config`, `file-change`, `revision` | — | 1 to 14 |
| `content-kinds@v1` | `content-common`, `standard`, `process-specification`, `skill`, `mcp-server`, `decision-record`, `document`, `document-sources`, `resource-metadata` (byte-identical copy) | five templates, `skill.template.md`, one worked example | 1 to 11 |
| `cli@v1` | `result-envelope`, `diagnostic`, `plan`, `config-report`, `version`, `log-record` | — | 1 to 14 |
| `security@v1` | `http-rejection` (P5) | — | 1 to 9; this cycle: CLI steps of 1, 3, 5 (steps 1 and 6), 8 (step 5) |

Journeys whose preconditions need a later phase (ontology J7, storage 3,
cli 4 and 5, content-kinds 11, security 2, 6, 7, 9) are run by the phase
that delivers the missing interface. Journeys with mixed steps run their
CLI steps now.

### Consumed contracts of other frozen versions

`cli@v1` gives the semantics of three commands to other versions
(`interfaces.yaml` `commands[].semantics_owner`), and two in-cycle schemas
reference schemas of other versions. This cycle therefore consumes the
following parts, read-only, exactly as frozen. Their owning phases trace
and verify them; here they are interface data. See N-01.

| Consumed | From | Needed for |
|---|---|---|
| `schemas/list-result.schema.json`, `context-result.schema.json` `$defs/entry`, `ref`, `excluded` | `mcp-context-serving@v1` | `data` of `get TYPE` (PK-MCP-059, -060, -087) |
| `tools.get.data`, level defaults (PK-MCP-061), `mcp-context-serving.item-not-found`, `.invalid-argument` | `mcp-context-serving@v1` | `get TYPE NAME` |
| `schemas/explain-result.schema.json` (PK-MCP-065) | `mcp-context-serving@v1` | `describe` |
| `schemas/validate-result.schema.json` (PK-MCP-064) | `mcp-context-serving@v1` | `validate -f -` |
| ordering (PK-MCP-083, list part), limit and cursor (PK-MCP-062, -063), `cache_key`, `generations`, operator key `mcp.list-max-items` | `mcp-context-serving@v1` | `get TYPE --limit --cursor`, `cacheKey`, `nextCursor` |
| `schemas/project-config.schema.json` (`profiles`, `[briefing]`) | `mcp-context-serving@v1` | closed `processkit.toml` schema; PK-CONT-021 |
| `schemas/provenance.schema.json` | `inheritance@v1` | `$ref` target of `status.schema.json` |
| `schemas/inheritance-config.schema.json` (`[[upstream]]`, `[[winner]]`, `[downstream]`) | `inheritance@v1` | closed `processkit.toml` schema; PK-SEC-028 |
| `schemas/role.schema.json`, `schemas/binding.schema.json`, `access.schema-violation`, `access.invalid-validity` | `access-control@v1` | structural validation of Role and Binding items (PK-MODEL-070, PK-PROC-003) |
| `access_set.local_principal`, `access_set.digest`, PK-ACC-046 | `access-control@v1` | local principal; `accessSetDigest` in the cache key |
| operator key names and types (`operator_configuration`, `limits`, `transport.*`, `inheritance.import-access-rules`) | `access-control@v1`, `mcp-context-serving@v1`, `security@v1`, `inheritance@v1` | closed operator schema and `config view` (N-13) |

## 4. Governing decisions and standards

- Product decisions `docs/v1/decisions.md`: C1 (context, not memory), C2
  (full ontology), C3 (decision records stay), C4 (MCP is the agent
  interface), C5 (deterministic assembly), C8 (read-only serving), C10
  (Python, one application core).
- ADR `docs/adr/0001-cli-command-style.md`: style B, verb–resource. It is
  the approved user-facing model of the CLI; this cycle introduces no new
  mental model, so no further alternatives are drawn. Text and `wide`
  output are not a contract (PK-CLI-050).
- ADR `docs/adr/0002-lock-resolves-from-fetched-data.md`: applies in P4.
- Architecture `docs/v1/architecture.md`, binding for the plan:
  PK-ARCH-001 (Python 3.12 or later only), PK-ARCH-002 (new
  implementation; nothing copied from v0, `installer/`, `archive/`, or
  `src/context/`), PK-ARCH-010 (thin CLI and MCP adapters over one core),
  PK-ARCH-011 (filesystem, Git, clock, network, identity through ports),
  PK-ARCH-012 (behavior defined by schemas and fixtures), PK-ARCH-013
  (one source of truth, drift check), PK-ARCH-014 (no database; disposable
  caches), PK-ARCH-015 (usable without aibox).
- Verification `docs/v1/verification-and-release.md`: PK-TEST-001
  (fixtures for every schema; templates validate), PK-TEST-002 (registry
  coverage), PK-TEST-007 (path, symlink, size, malformed input, embedded
  instructions, credential patterns), PK-TEST-008 (synthetic data,
  temporary repositories, no ambient credentials). PK-TEST-003 to -006
  belong to P3 to P5.
- Company standards v2.2.0 in `.standards/`. The implementing agent loads
  the matching `standard-*` skill before a work package that touches the
  area: spec-driven development cycle; software architecture and code
  design (hexagonal boundary, deep modules, acyclic packages, design by
  contract in the core, defensive checks in adapters); command-line
  interface design; application configuration; application output,
  logging, and evidence; compatibility and machine interfaces; security
  and software supply chain; software verification and release
  engineering (test layers, TDD Chicago school); agent-native product
  interfaces (one core for CLI and MCP); product roadmap and development
  evidence; Git branching; agent execution budget.
- Repository rules `AGENTS.md`: wrap Markdown, Python, and YAML at 80
  columns; Conventional Commits; never `--no-verify`; one PR per explicit
  instruction.

## 5. Ambiguities and contradictions

"Essential" means implementation or the acceptance contract cannot be
settled without a decision. Each non-essential item states the default the
plan uses; the implementing agent lists the defaults it applied in the
development note.

### Essential

**E-01 — `create container` has no published template.**
`cli@v1` `journeys.md` journey 13 step 1 runs
`processkit create container team-a --yes` and expects exit code 0.
`content-kinds@v1` PK-CONT-020 and `interfaces.yaml`
`operations[create].templates` ("other kinds: content-kinds.no-template
unless the owning specification publishes a template") require
`content-kinds.no-template` for a kind without a published template.
`ontology@v1` publishes no template for Container (no `examples/`
directory; `interfaces.yaml` `containers.example` is an example whose
`spec.parent` would not resolve). Journey and requirement contradict each
other. Blocks: the Container branch of `create` (WP-15) and cli/J13.
Options: (a) a next `ontology` version that publishes a Container
template, through the small-change path; (b) the acceptance test arranges
the Container with a file write and the journey text is corrected in the
next `cli` version. Until the owner decides, the plan implements
PK-CONT-020 as written (`content-kinds.no-template`), and the kind table
already has a template slot per kind, so option (a) is data only.

**E-02 — `data` is not specified for several commands.**
`cli@v1` `schemas/result-envelope.schema.json` calls `data` a
"command-specific payload". A shape exists for `version`, `config view`,
`get`, `get item`, `describe`, `api-resources`, `explain`, and
`validate -f -`. No shape exists for `validate` in its repository, TYPE,
and `-f PATH` forms, nor for `init`, `create`, `apply`, and `format`.
Yet cli/J2 steps 2 and 8 expect that "the envelope reports the edited
item" and "reports `example-rule` as valid", and PK-CLI-002 forbids text
output from being the only source of names. The two tracks cannot agree
on assertions without a shape. Blocks: contract freeze for WP-14 and
WP-15 results. Proposed shapes for owner approval (the plan uses them):

- `validate` without `-f -`:
  `{"outcome": "valid" | "invalid", "items": [{"ref": {"kind",
  "namespace", "name"}, "file": "<path>", "outcome": "valid" |
  "invalid"}]}`; `items` holds every validated item, ordered by kind in
  `type_names` order, then namespace, then name; `ref` uses the shape of
  `context-result.schema.json` `$defs/ref`; a file that yields no item
  (unparsable, no kind) appears with `ref` null. Diagnostics stay in the
  envelope's `diagnostics`.
- `create`, `apply`, `format`:
  `{"items": [{"ref": {...}, "files": ["<path>", ...]}]}`, the items the
  command wrote or, in a dry run, would write, in the order of `-o name`.
- `init`: `null`.

### Not essential (default stated)

**N-01 — the roadmap lists five versions, the CLI contract reaches into
three more.** See "Consumed contracts". `cli@v1` names the owners
explicitly and all versions are frozen, so the reading is not in doubt;
the integration owner acknowledges the extended baseline. Default: consume
as listed.

**N-02 — `status` on list entries.** `ontology@v1` journey J3 step 9
("the list items have no `status`") and `interfaces.yaml`
`envelope.fields[status].absent_from` against PK-MODEL-062,
`mcp-context-serving@v1` PK-MCP-060, and storage journey 9 step 2 (a list
shows `status.uncommitted`). Default: an entry carries `status` in the
`listStatus` shape beside `item`; `item` itself has no `status` member.
Both texts then hold.

**N-03 — one file per name, or subdirectories.**
`repository-storage@v1` `interfaces.yaml`
`location_rules.name_matches_file.consequence` ("a name is unique per kind
across namespaces") against ontology J3 steps 2 and 3 (a second
`git-branching` in another Container is valid; a file may move "to another
path within the declared standards location") and
`root.nested_repositories.inside_a_declared_location` ("not descended
into", which implies descent otherwise). Default: a declared location is
read recursively; the stem rule (PK-STORE-046) applies at any depth; the
duplicate check is per kind, namespace, and name (PK-MODEL-010). `create`
and `apply` write to the file that already holds the same kind, namespace,
and name, else to `<location>/<name>.<ext>`; if that path holds an item of
another namespace, the plan shows a `replace` and needs confirmation.

**N-04 — `create -n N`.** `content-kinds@v1` `operations[create]
.substitution` ("nothing else changes") against cli/J13 step 1 (the item
"declares `metadata.namespace` `team-a`"). Default: with `-n N` other
than `root`, `create` also sets `metadata.namespace`; in a Markdown
template it inserts the line after `name`.

**N-05 — `init` on an initialized root.** PK-CLI-038
(`cli.already-initialized`, refusal) against storage journey 7 step 4 (the
plan lists `processkit.toml` with action `replace`, then refusal).
Default: compute and report the plan, then refuse with
`cli.already-initialized`; nothing is written.

**N-06 — unknown field or schema violation.** PK-MODEL-015 and ontology
J3 step 7 (`spec.foo` gives `ontology.unknown-field`) against
content-kinds journey 11 step 2 (`title` in an amending `spec` gives
`content-kinds.schema-violation`). Default: an `additionalProperties`
failure reports `ontology.unknown-field` when no branch of the owning
schema declares the member at that position, else the owner's
`schema-violation`.

**N-07 — the concept of a kind that is not in the inventory.**
PK-CLI-049 ("the concept the kind declares"), cli/J12 step 5 (`explain
std` equals MCP `ontology` with concept `Standard`), and
`content-kinds@v1` `kinds[].ontology`. Standard, MCPServer, Document, and
OntologyExtension are not among the 90 concepts, and J1 requires exactly
90. Default: the kind table maps Standard to Policy, MCPServer to Service,
Document to Artifact, OntologyExtension to SchemaSpecification, every
other kind to the concept of its own name; `explain Standard` returns the
Policy entry. To confirm before P3.

**N-08 — content of 90 descriptions and of the schemas no specification
writes.** PK-MODEL-001, -052, -054 and `interfaces.yaml`
`registry.entry_fields` require a description, and a closed schema or
fragment, for every concept. Field content exists only for Container,
Role, Binding, Skill, ProcessSpecification, and DecisionRecord. Journeys
check count, class, side, schema form, and URI only. Default: WP-06
authors the descriptions and minimal schemas (envelope plus a closed
`spec` composed from the foundational fragments); they are marked agent
proposal and need owner sign-off before PK1-P1 is set to `done`. Nothing
is copied from `src/context/` or the documentation site (PK-ARCH-002).

**N-09 — `format` keywords.** The schemas use `format` `date`, `uri`,
and `date-time`; JSON Schema 2020-12 treats `format` as annotation unless
stated. Default: assert `date` (a real calendar date), `date-time` (RFC
3339), and `uri` (RFC 3986 with a scheme), implemented in the core
without a further dependency.

**N-10 — envelope on invocation errors.** PK-OUT-001 ("exactly one
envelope") against cli/J10 step 6, J12 step 9, and J13 step 6 ("writes
nothing to standard output"); the envelope's `command` enum has no value
for an unknown command. Default: an error found while parsing the
invocation (the `cli.*` usage codes) writes text diagnostics to standard
error and nothing to standard output; every error of an operation,
including usage-category codes such as `content-kinds.unknown-kind`,
produces the envelope.

**N-11 — `release` and `sourceCommit`.**
`cli@v1` `schemas/version.schema.json` requires SemVer for `release` and
40 hex digits for `sourceCommit`; `pyproject.toml` has the PEP 440 version
`1.0.0b1.dev0`, and a source tree has no build stamp. Default: `release`
is the PEP 440 version rewritten to SemVer (`1.0.0-beta.1.dev.0`);
`sourceCommit` is forty zeros in an unstamped tree, and the release build
(P8) stamps the commit.

**N-12 — commands of later phases in a pre-release build.** No
specification says what `get context`, `lock`, `fetch`, `auth`,
`mcp serve`, and `migrate` do before their phase. Default: their grammar
is parsed in full (so cli/J10 steps 4 and 6 hold); the handler reports
the interim diagnostic `cli.command-unavailable` (category environment,
exit code 3) that names the roadmap phase. The code is not part of any
contract; a conformance test lists the remaining stubs and must be empty
before PK1-P8.

**N-13 — which configuration keys a P2 build supports.** PK-CONFIG-007
("every supported key exactly once") and cli/J8 (an operator file with an
authenticator setting must load; a listen address or authenticator in
`processkit.toml` gives `cli.config-forbidden-key`). Default: the key
catalog holds every project and operator key of all frozen versions;
keys of later phases are checked for type and reported by `config view`,
their range and meaning are added by the owning phase. A project key is
forbidden when it is an operator key or lies in the tables `auth`, `tls`,
`access`, `limits`, `transport`, `logging`, `redaction`, or is named
`listen`, `listen-address`, `command`, `executable`, `password`, `token`,
`secret`, or `credentials`; `mcp.*` stays `cli.config-unknown-key`
(`mcp-context-serving@v1` `limits`).

**N-14 — malformed or missing NAME.** cli/J12 step 3 expects
`mcp-context-serving.item-not-found` for `Example-Rule`, although the MCP
input schema would reject the pattern as `invalid-argument`. Default: the
core operation does not check the name pattern; a name that matches no
item is `item-not-found` in `get`, `describe`, `validate TYPE NAME`, and
`format TYPE NAME`. Input-schema checks are the MCP adapter's job in P3.

**N-15 — what `apply -f DIR` reads.** PK-CLI-053 ("every item file below
a directory") does not say what an item file is outside a declared
location. Default: every `*.json` file and every `*.md` file with front
matter, except `SKILL.md` and other files beside a `skill.json`; a Skill
is applied as `skill.json` plus the `SKILL.md` beside it; a file without
`kind` fails with `ontology.missing-field`; Documents cannot be applied.

**N-16 — levels of kinds outside `content-kinds@v1`.** `levels` lists six
kinds; `get ctr`, `get rl`, `get bd`, `get ext`, and extension kinds need
a level content too. Default: level 0 is `kind`, `metadata`,
`spec.title` when present, and `disclosure.level`; level 1 adds the whole
`spec`; there are no sections.

**N-17 — items with `spec.overrides` before P4.** Default: the schema
shape is validated; the item is passed to the `Upstreams` port unchanged;
serving emits only the members that exist. Inheritance diagnostics come
with P4.

**N-18 — `metadata` of a served item.** `content-kinds@v1` `levels`
lists `metadata.name`, `metadata.namespace`, and `metadata.labels` and no
annotations; PK-CONT-013 says "exactly the members". Default: a served
item carries `metadata.namespace` always (`root` when the file omits it),
`metadata.labels` always (`{}` when none), and never
`metadata.annotations` or `apiVersion`.

**N-19 — the `schema` of an extension content kind.**
`ontology@v1` `schemas/ontology-extension.schema.json`
(`contentKinds[].schema`, any object) does not say what it validates.
Default: the envelope rules of `ontology@v1` validate the item, and the
extension's schema validates its `spec`. References from that schema to
anything outside the document are not followed.

**N-20 — `init --governing` against `init --project`.** No specification
states a difference in what `init` writes (`repository-storage@v1`
`init_command`, PK-STORE-060; `cli@v1` PK-CLI-038). Default: both write
the same `processkit.toml` (`schema-version = 1`, `[content] directory =
"context"`) and the same `.gitignore` block; giving both options is
`cli.conflicting-options`.

## 6. Blockers

E-01 and E-02 are essential, so under the cycle standard they stop the
contract freeze until the owner decides them. Their reach is narrow:
E-02 touches the result shapes of WP-14 and WP-15, E-01 one branch of
`create` and cli/J13. Waves 0 to 3 do not depend on either. Whether
those waves start before the decisions is the integration owner's call;
the plan records an interim behavior for both so that a start is
possible. No other blocker is known.

## 7. Evidence required for completion

1. `traceability.md` complete: every in-scope row has a passing test or a
   recorded inspection; every deferred row names its phase.
2. Unit, component, and conformance suites green:
   `uv run pytest tests/unit tests/component tests/conformance`.
3. Acceptance suite of the acceptance track green for the CLI steps of
   this cycle: `uv run pytest tests/acceptance`; every skip names the
   later phase or the open ambiguity.
4. Drift check green: `uv run python tools/generate.py --check`; freeze
   check of section 1 green.
5. Formatter and linter green: `uv run ruff format --check .` and
   `uv run ruff check .` on `src/processkit`, `tools`, and the new tests.
6. PK-TEST-001: a valid and an invalid fixture for every packaged schema,
   and every template validates. PK-TEST-002: registry coverage test.
   PK-TEST-007: path traversal, symlink escape, oversized and malformed
   input, credential patterns. PK-TEST-008: no test uses ambient
   credentials or user configuration.
7. Independent conformance review of the implementation against the
   complete applicable specification (two review rounds at most).
8. Development note `dev-notes/PK1-P2-cli-authoring-and-validation.md`
   (and the P1 note) with the defaults applied for N-01 to N-20, the
   decisions on E-01 and E-02, and what remains; `roadmap.yaml` status
   changes only with that evidence and owner approval.
