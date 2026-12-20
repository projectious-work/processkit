# Specification architecture: standards delivery by pull request (#220)

Status: design for spec drafters, 2026-11-14. Author: specification
architect. Not a specification; drafters write the versions listed in
section 1. Worktree read: `feat/pk1-p8-beta` at `d081a44e`.

Inputs read: issue #220 with the owner comment (S5 approved), issue
#219, `dev-notes/cycles/PK1-P8/baseline.md` section 5 (owner decisions
of 2026-11-14), `roadmap.yaml`, the nine frozen specifications (fully:
`inheritance@v1`, `cli@v1` requirements and interfaces,
`mcp-context-serving@v1` requirements, overview and the relevant
interface sections, `repository-storage@v1`, `security@v1` and
`content-kinds@v1` requirements), `.standards/` (layout, cycle 0-5, CLI,
configuration, security, agent interfaces, roadmap, compatibility,
documentation), `.standards/standards.py` and `lock.json` (the vendoring
being replaced), the CHANGELOG of `projectious-work/standards`, and
projectious-work/standards#10 (OPEN).

BLUF:

1. Seven new versions: two new slugs, `repository-generation@v1` and
   `pull-request-delivery@v1`, and five full copies, `cli@v2`,
   `inheritance@v2`, `mcp-context-serving@v2`, `repository-storage@v2`,
   `security@v2`. `ontology`, `content-kinds`, `access-control`, and
   `v0-migration` stay at v1.
2. New verbs `processkit generate` and `processkit deliver`, and the new
   value `processkit migrate --from standards`. There is no `check`
   verb: `processkit validate` does the drift check, because the CLI
   standard (baseline rule 10) forbids near-synonyms.
3. Five questions for the owner (section 5.1). Everything else has a
   default (section 5.2).
4. Five roadmap items, PK1-P11 to PK1-P15. PK1-P9 depends on PK1-P14,
   and on PK1-P15 if the owner answers Q5 that way.

## 1. Spec map

### 1.1 Versions to create

| Version | Why | Carries |
|---|---|---|
| `repository-generation@v1` (new) | Writing effective upstream content into committed repository files is a new feature with its own command, files, checks, and migration. Removes the conflict with PK-PROD-023 | #220 part 1 (generation, markers, skills, links, budget, drift check), the generation side of part 4 (`allow-internal`), part 6 (migration from `.standards/`, local command and the core that the bootstrap PR uses), `[publish] skill-prefix` |
| `pull-request-delivery@v1` (new) | The deliverer adds a forge port, credentials, remote writes, a registry, a report, and a workflow. That is a separate trust boundary and has its own threat model | #220 part 3 (deliverer, tracking policy, bootstrap PR, PR body, superseding), part 4 (confidentiality guard), part 5 (delivery report), part 7 (release workflow, as a maintained example and product-side checks), the bootstrap side of part 6 |
| `mcp-context-serving@v2` | Owns profiles, pinning, excluded-item reporting, tool schemas, and the performance objectives. PK-PROD-023 forbids generation | #220 part 2 (selection per repository: one consumption set for MCP and generation), OD-19 (self-contained tool schemas), OD-71 (request-rate load model), retirement of PK-PROD-023 |
| `inheritance@v2` | Owns `[[upstream]]`, `[downstream]`, provenance, and the lock. PK-INH-003 and PK-INH-034 forbid upstream reads outside `fetch` | `[[upstream]] track` (#220 part 3.1), item classification `public`/`internal` (#220 part 4), `provenance.visibility`, network and credential scope for `deliver` |
| `cli@v2` | Owns the command table, the non-resource list, writing commands, confirmation, the envelope, and PK-CLI-006 ("never opens pull requests") | Command table and grammar for `generate`, `deliver`, `migrate --from standards`; envelope v2; outcome rule for remote changes; key ownership tables |
| `repository-storage@v2` | PK-STORE-040 forbids commits, branches, and pushes without scope. The file-change shape has no symbolic links. Generation writes symbolic links and removes generated directories | Git-boundary scope, symbolic-link writes, directory removal, absent content directory |
| `security@v2` | PK-SEC-005 allows the network only for `fetch` and the shared server. PK-SEC-028 forbids credentials for upstream reads. The threat model has no deliverer | Threat-model rows for the deliverer, network scope, credential scope, target content as untrusted input |

Not changed, with the reason:

- `content-kinds@v1`: Skill and Standard already carry everything that
  generation needs (Skill `spec.dependencies` lists the Standards of a
  group; Standard sections give the full text; `spec.alwaysOn` gives the
  always-on rules). Item classification is configuration
  (`[downstream]`, `inheritance@v2`), not an item field. One explanatory
  sentence in its requirements prose ("serves skills over MCP instead
  of copying them into harness skill directories") is outdated.
  `repository-generation@v1` `overview.md` records that it supersedes
  that sentence. No `content-kinds@v2` is made for one non-normative
  sentence (default D-27).
- `ontology@v1`, `access-control@v1`: the shared server does not apply
  the selection (PK-MCP-100). No envelope, label, or access change.
- `v0-migration@v1`: `--from v0` is unchanged. `--from standards` is
  owned by `repository-generation@v1` and listed in the `cli@v2`
  command table.

Not carried (the feature freeze of A8-08 admits only #220 and OD-19):
every other proposed `@v2` change in the PK1-P8 owner list (OD-55,
OD-94, C4 and others); #219 delta 1 (MCP briefing budget default about
2 KB; the default stays 16384, D-24); #219 delta 4 (`export skills` to
the home directory, replaced by repository generation); #219 delta 5
(MCP bootstrap block, replaced by the generated blocks).

### 1.2 Placement decisions and the one home of each topic

| Topic of #220 | Home | Cited by |
|---|---|---|
| Generation (blocks, skills, links, budget, ownership, drift check) | `repository-generation@v1` PK-GEN | `pull-request-delivery@v1`, `cli@v2` |
| Selection (`[selection]`, consumption set, auto-pin, exclusions) | `mcp-context-serving@v2` PK-MCP-093 to -101 | `repository-generation@v1` (uses the consumption set) |
| Tracking policy key `track` | `inheritance@v2` (key, values, default, validation) | `pull-request-delivery@v1` (how it is applied) |
| Item classification and effective visibility | `inheritance@v2` | `repository-generation@v1` (`allow-internal`), `pull-request-delivery@v1` (guard) |
| Confidentiality guard (forge visibility, fail closed) | `pull-request-delivery@v1` | `security@v2` threat model |
| Delivery report | `pull-request-delivery@v1` | none |
| Migration from `.standards/` | `repository-generation@v1` (operation and local command) | `pull-request-delivery@v1` (bootstrap PR calls the same operation) |
| Release workflow | `pull-request-delivery@v1` (`examples/deliver-workflow.yml` plus product checks PK-DLV-001, -024) | none |
| Deliverer credentials and token scope | `pull-request-delivery@v1` | `security@v2` (threat model row, PK-SEC-005 and -028 scope) |
| CLI grammar, envelope, confirmation for the new commands | `cli@v2` | both new slugs |
| Symbolic-link writes, directory removal | `repository-storage@v2` | `repository-generation@v1` |

Citation rule: a new version cites the new versions of this set
(`cli@v2`, not `cli@v1`). Unchanged v1 specifications keep their
citations; the lifecycle rule "work in flight" applies to them.

Product-goal conflicts that the set resolves:

| v1 text | Resolution |
|---|---|
| PK-PROD-023 (`mcp-context-serving@v1`): no instruction files, skill directories as a product requirement | Retired in `mcp-context-serving@v2`; replaced by PK-PROD-027 in `repository-generation@v1` |
| PK-CLI-006: CLI never opens pull requests | Changed in `cli@v2`: only `deliver`, only in remote targets, only through the forge port |
| PK-STORE-040: processkit never commits, branches, pushes | Changed in `repository-storage@v2`: scope is the selected working copy; remote writes only by `deliver` |
| PK-PROD-026 (`inheritance@v1`): no implicit commits, branches, PRs, pushes, fetches | Unchanged; `deliver` is explicit. PK-PROD-028 (new, `pull-request-delivery@v1`) states the positive rule |
| PK-INH-003, PK-INH-034, PK-SEC-005, PK-SEC-028: upstream reads and network only in `fetch` | Changed in `inheritance@v2` and `security@v2` to admit `deliver` |
| PK-MCP-010 to -012, C4 "no harness outputs" in the overview | Overview of `mcp-context-serving@v2` updated: MCP is the additional route |
| PK1-P6 summary (replace harness files with the MCP server) | Roadmap history; not edited. Its dogfooding part is OD-58, still open |

## 2. Shared identifiers (use verbatim)

### 2.1 CLI commands (owned by `cli@v2`, semantics as noted)

Style B is unchanged. Both new commands are non-resource commands.

```text
processkit generate [--dry-run[=none|client|server]] [--yes]
processkit deliver --release TAG [--target OWNER/NAME]...
                   [--report-out PATH]
                   [--dry-run[=none|client|server]] [--yes]
processkit migrate [--from v0|standards] [--ref REF]
processkit validate            # unchanged synopsis; also checks generation
```

| Item | Value |
|---|---|
| `non_resource_commands` (PK-CLI-021) | `init, fetch, lock, generate, deliver, migrate, mcp serve, config view, version, api-resources, auth whoami` |
| `generate` | Writes repository files; offline; semantics `repository-generation@v1`. Confirmation per PK-CLI-014 (it replaces instruction files it did not create). Plan and `changes` like every writing command |
| `deliver` | Writes no repository file of the selected root; writes remote state through the forge port; semantics `pull-request-delivery@v1`. Always requires confirmation (like `init` and `migrate`). Envelope has no `plan` or `changes`; `data` is `deliver-result.schema.json` |
| `deliver --release TAG` | Required. A release tag `vMAJOR.MINOR.PATCH` that points at HEAD of the selected root |
| `deliver --target OWNER/NAME` | Repeatable; restricts the run to these registry entries. Intended for operator runs on a trusted host |
| `deliver --report-out PATH` | Also writes the full report to a local file (mode 0600, created exclusively). The only way to see the report in a dry run |
| `deliver --dry-run` | `client`: all forge reads and all computation, no forge write, no report write. `server`: as `client`, and also mints every write-scoped token to prove permission, then revokes it |
| `migrate --from standards [--ref REF]` | Converts `.standards/` vendoring (`repository-generation@v1`). `--ref` only with `--from standards`; default ref is `lock.json` `version` |
| `--from` values | `v0`, `standards` |
| `-o` on `generate` and `deliver` | `json`, `yaml`, `wide`. `name` is `cli.option-not-applicable` |
| Exit codes | Unchanged: 0, 1, 2, 3, 4, 5, 130, 143, same categories and priority |
| Envelope | `apiVersion: cli.processkit.projectious.work/v2`; `command` enum adds `generate`, `deliver`; `migrate` stays one value (the `--from` value is in `data`) |
| Outcome for `deliver` | `partial` when at least one target got a remote change (branch, commit, PR, PR close) and the exit code is not 0; otherwise as PK-OUT-006 |
| `version -o json` | `resultContractVersion: cli.processkit.projectious.work/v2`, `mcpToolContractVersion: mcp.processkit.projectious.work/v2`, `lockFormatVersion` unchanged (`lock.processkit.projectious.work/v1`) |

No new environment variable. The deliverer's confidential locations go
into the operator configuration file (section 2.4).

### 2.2 `processkit.toml` keys (project configuration, committed)

| Table and key | Type, default | Owner |
|---|---|---|
| `[[upstream]] track` | `"major" \| "minor" \| "patch" \| "pin"`; absent means `"minor"` when `ref` is a release tag, else `"pin"` | `inheritance@v2` |
| `[downstream] visibility` | `"public" \| "internal"`, default `"internal"`: classification of every local item | `inheritance@v2` |
| `[downstream] public` | list of typed names, default `[]`: local items classified public when `visibility = "internal"` | `inheritance@v2` |
| `[downstream] internal` | list of typed names, default `[]`: items classified internal; may name inherited items (tightening only) | `inheritance@v2` |
| `[downstream] restricted` | unchanged; a restricted item is always internal | `inheritance@v2` |
| `[selection] profiles` | list of profile names, default `[]` (application profiles and overlays) | `mcp-context-serving@v2` |
| `[selection] languages` | list of profile names, default `[]` (language profiles) | `mcp-context-serving@v2` |
| `[[selection.exclude]] item` | typed name `<kind>/<name>` or `<kind>/<namespace>/<name>`, required | `mcp-context-serving@v2` |
| `[[selection.exclude]] reason` | string, 1 to 600 characters, required | `mcp-context-serving@v2` |
| `[generation]` | presence enables generation; absent means no generated files and no drift check | `repository-generation@v1` |
| `[generation] instruction-files` | list, default `["AGENTS.md"]`; values only from the closed set `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `.github/copilot-instructions.md` | `repository-generation@v1` |
| `[generation] skill-links` | list of repository-relative directories, default `[]` (for example `[".claude/skills"]`) | `repository-generation@v1` |
| `[generation] always-on-budget-bytes` | integer, default 4096, range 1024 to 65536; UTF-8 bytes of all blocks of one instruction file together | `repository-generation@v1` |
| `[generation] upstreams` | list of declared upstream names, default: every declared upstream | `repository-generation@v1` |
| `[generation] allow-internal` | boolean, default `false` | `repository-generation@v1` |
| `[publish] skill-prefix` | string matching `^[a-z][a-z0-9]*(-[a-z0-9]+)*-$`, at most 32 characters; required in a repository whose items are generated downstream | `repository-generation@v1` |

Rules:

- Languages are profiles. A name in `languages` must be a known profile
  (PK-MCP-090: the repository's `profiles` key and those of locked
  upstreams). This depends on no content of standards#10. When the
  standards repository publishes language profiles, they become known
  profiles through the lock.
- Selected profile set P = `profiles` union `languages`. A selection pins
  only when P is not empty.
- The project layer still forbids credentials, executables, listen
  addresses, limits, and network destinations. No new project key names
  a network destination.

`processkit.lock`: format unchanged (`lock.processkit.projectious.work/v1`,
`schemas/lock.schema.json` byte-identical in `inheritance@v2`). Generated
files are not recorded in the lock.

### 2.3 Generated files, marker syntax, paths (`repository-generation@v1`)

Marker lines, each on a line of its own, exactly:

```markdown
<!-- BEGIN PROCESSKIT source=<source>; generated, do not edit -->
<!-- END PROCESSKIT source=<source> -->
```

`<source>` is the `[[upstream]] name` in the generating repository
(pattern `^[a-z][a-z0-9]*(?:-[a-z0-9]+)*$`). Legacy marker recognized
only by migration: `<!-- BEGIN COMPANY_STANDARDS` ... `<!-- END
COMPANY_STANDARDS -->` (the full lines of `.standards/standards.py`).

| Path | Rule |
|---|---|
| `<instruction file>` | One block per generated upstream; text outside markers belongs to the repository and is kept byte for byte. Missing blocks are appended at the end of the file, one empty line before each, in upstream-name order. Blocks of upstreams no longer generated are removed. An absent file is created with the blocks only |
| `.agents/skills/<skill>/SKILL.md` | Front matter `name: <skill>` and `description: <spec.summary>`, then the line `<!-- generated by processkit from <source> <ref>; do not edit -->`, then the Skill's `SKILL.md` body without its own front matter |
| `.agents/skills/<skill>/<file>` | Every additional file of the Skill item, bytes unchanged, never executable |
| `.agents/skills/<skill>/references/<standard-name>.md` | Full text of each Standard in the Skill's `spec.dependencies` in the rendering of `interfaces.yaml` `standard_rendering` (title, version, summary, rules, every section in order) |
| `<link-dir>/<skill>` | Relative symbolic link to `.agents/skills/<skill>` for every directory in `skill-links` |

- `<skill>` is the Skill's `metadata.name` and must start with the
  providing upstream's `[publish] skill-prefix`.
- Ownership: `.agents/skills/<prefix>*` and `<link-dir>/<prefix>*` belong
  to the generation of the upstream with that prefix. `generate` removes
  an entry there that it does not expect. Nothing else under
  `.agents/skills/` is touched.
- Forbidden for instruction files, link directories, and every generated
  path: absolute paths, `..` segments, anything under `.git/`,
  `.processkit/`, `.github/workflows/`, or the content directory.
- Block body, in order: a header line; the always-on rules of the
  selected always-on Standards that the upstream provides, in exactly
  the line format of the `## Always-on rules` section of the
  `mcp-context-serving@v2` briefing; a skills line. The drafter fixes
  the bytes in `interfaces.yaml` `block_format`:

```markdown
<!-- BEGIN PROCESSKIT source=company; generated, do not edit -->
<!-- processkit: upstream company v2.4.0 (0123456789ab); check with processkit validate -->
### <spec.title> (Standard/<namespace>/<name> <spec.version>)
- <rule.id> <rule.level>: <rule.text>
Skills: .agents/skills/standard-* (full standards in each skill's references/).
<!-- END PROCESSKIT source=company -->
```

### 2.4 Operator configuration keys (`pull-request-delivery@v1`)

| Key | Type, default |
|---|---|
| `delivery.forge` | `"github"`, the only value in v1; default `"github"` |
| `delivery.github.api-url` | `https://` URL, default `https://api.github.com` |
| `delivery.github.app-id` | integer, required for `deliver` |
| `delivery.github.private-key-file` | absolute path, required; a credential file (security PK-SEC-016, -029) |
| `delivery.source` | `OWNER/NAME` of the source repository on the forge, required |
| `delivery.registry.repository` | `OWNER/NAME`, required; confidential |
| `delivery.registry.path` | repository-relative path, default `processkit-registry.toml`; confidential |
| `delivery.registry.ref` | branch, default: the repository's default branch |
| `delivery.report.kind` | `"file" \| "issue"`, default `"file"` |
| `delivery.report.repository` | `OWNER/NAME`, required; confidential |
| `delivery.report.path` | default `processkit-delivery/<source name>.json` (`kind = "file"`) |
| `delivery.report.branch` | default: the repository's default branch (`kind = "file"`) |
| `delivery.request-timeout-seconds` | default 30, ceiling 300 (limit rules of `security@v2`) |
| `delivery.max-targets` | default 500, ceiling 5000 |

Confidential values are shown as `[REDACTED]` by `config view` and never
written to standard output, standard error, or a log sink.

Registry file (`schemas/registry.schema.json`, TOML, closed schema):

```toml
schema-version = 1
internal-owners = ["projectious-work"]  # default: owner of delivery.source

[defaults.bootstrap]                     # optional
upstream-name = "company"                # default "company"
track = "minor"
profiles = []
languages = []
instruction-files = ["AGENTS.md"]
skill-links = []
allow-internal = false

[[target]]
repository = "projectious-work/internal"
read = []          # extra upstream repositories the deliverer may read
[target.bootstrap] # optional; overrides defaults.bootstrap
profiles = ["cli"]
```

Delivery report: `schemas/delivery-report.schema.json`, `apiVersion:
delivery.processkit.projectious.work/v1`, `kind: DeliveryReport`.
Members: `source`, `release`, `sourceCommit`, `processkitRelease`,
`startedAt`, `finishedAt`, `dryRun`, `counts`, `targets[]` with
`repository`, `status`, `reason`, `lockedBefore`, `lockedAfter`,
`pullRequest` (`number`, `url`, `branch`, or null),
`supersededPullRequests[]`, `localEditsOverwritten[]`, `withheld`
(count of internal items not written), `diagnostics[]`.

Target status values: `up-to-date`, `pr-open`, `pinned`, `failed`.
Reason values for `pinned`: `track-pin`, `outside-track`,
`ref-not-release`. Reason for `failed`: the error diagnostic code.

Branch: `chore/standards-<source>-<release>` (for example
`chore/standards-company-v2.4.0`). Commit message and PR title:
`chore(standards): update <source> to <release>`; bootstrap:
`chore(standards): adopt <source> <release>`.

PR body headings, in this order, each present (empty ones say `None.`):
`## Summary`, `## Changelog`, `## Breaking changes`, `## Selection`,
`## Overrides and final conflicts`, `## Local edits overwritten`,
`## Validation`.

`deliver` data (`schemas/deliver-result.schema.json`): `release`,
`source`, `counts` (`upToDate`, `prOpen`, `pinned`, `failed`),
`report` (`written`, `kind`; never the location). Target diagnostics
in the job log carry `evidence: {target: <1-based registry ordinal>}`
and nothing else that identifies the target.

### 2.5 MCP fields (`mcp-context-serving@v2`)

| Field | Value |
|---|---|
| Tool contract version | `mcp.processkit.projectious.work/v2` |
| `tools/list` `inputSchema`, `outputSchema` | Self-contained per tool: `schemas/input-<tool>.schema.json`, `schemas/output-<tool>.schema.json` (for example `output-get_context.schema.json`). Every `$ref` is a same-document JSON pointer (`#/...`) |
| `excluded.selection` | `{count, digest}`: readable items that only the selection's exclusions leave out; `digest` is `sha256:` over the RFC 8785 serialization of the sorted exclusion list |
| Excluded entry `reason` | adds `selection` (with `excluded` true) |
| `explain` `applicability` | adds `withinSelection` (boolean) and `exclusionReason` (string or null) |
| `status.provenance.visibility` | `"public" \| "internal"` (schema owned by `inheritance@v2`) |
| Briefing | unchanged format; while the selection pins, the `Pinned profiles:` line lists P |

### 2.6 Diagnostic codes

New areas `generation.` and `delivery.`. Category in brackets; scope
after the slash.

`repository-generation@v1`:

| Code | Category / scope | Condition |
|---|---|---|
| `generation.not-configured` | refused / configuration | `generate` without `[generation]` |
| `generation.forbidden-path` | validation / configuration | instruction file, link directory, or generated path breaks the path rules |
| `generation.marker-invalid` | validation / file | unpaired, duplicated, nested, or out-of-order markers; the file is not written |
| `generation.out-of-date` | validation / file | a generated path differs from what `generate` would write; `evidence.reason`: `differs`, `missing`, `unexpected` |
| `generation.always-on-over-budget` | validation / file | `evidence: {bytes, budget}` |
| `generation.skill-prefix-missing` | validation / upstream | a generated upstream has no `[publish] skill-prefix` |
| `generation.skill-prefix-conflict` | validation / configuration | one prefix is a prefix of another (or equal) |
| `generation.skill-prefix-mismatch` | validation / item | a Skill's name lacks its repository's prefix; also in the providing repository's own `validate` |
| `generation.path-collision` | validation / file | a generated path collides with an authored file, a case-folded path, or a non-generated entry |
| `generation.item-omitted` | warning / item | an invalid item is left out; `evidence.code` is its error code |
| `generation.internal-omitted` | warning / item | an internal item is left out because `allow-internal` is false |
| `generation.vendoring-not-found` | refused / invocation | `migrate --from standards` without `.standards/lock.json` |
| `generation.vendoring-invalid` | validation / file | `lock.json` unreadable or not the standards.py shape |
| `generation.vendoring-modified` | warning / file | a vendored file differs from its `lock.json` digest; it is still removed |

`pull-request-delivery@v1`:

| Code | Category / scope | Condition |
|---|---|---|
| `delivery.release-mismatch` | refused / invocation | `--release` is not a release tag, does not point at HEAD, the tree is not clean, or the forge resolves it to another commit |
| `delivery.credential-unavailable` | environment / invocation | key file missing or unreadable, or the App cannot authenticate (permissions: `security.credential-file-permissions`) |
| `delivery.registry-unavailable` | environment / invocation | registry cannot be read |
| `delivery.registry-invalid` | validation / invocation | registry violates its schema |
| `delivery.forge-unavailable` | environment / target | forge call failed after retries or timed out |
| `delivery.forge-permission-denied` | environment / target | App not installed or permission missing |
| `delivery.visibility-unknown` | environment / target | visibility could not be read (fail closed) |
| `delivery.confidentiality-violation` | refused / target | an internal item or a non-public lock entry would reach a public target, `allow-internal = true` in a public target, or an internal item would reach an owner outside `internal-owners` |
| `delivery.target-not-subscribed` | validation / target | target has `processkit.toml` without an upstream for the source |
| `delivery.target-config-invalid` | validation / target | target configuration or lock fails; `evidence.code` |
| `delivery.config-not-editable` | validation / target | `ref` of the upstream cannot be changed by the byte-preserving edit |
| `delivery.upstream-unavailable` | environment / target | a target upstream is not on the forge or not readable |
| `delivery.upstream-not-permitted` | refused / target | a target upstream fails the read rule (section 4.2) |
| `delivery.workflow-path` | refused / target | a change would touch `.github/workflows/` (defensive) |
| `delivery.report-unwritable` | environment / invocation | the report could not be written |
| `delivery.pr-superseded` | info / target | an older PR was closed |

Changed specifications:

| Code | Owner | Condition |
|---|---|---|
| `inheritance.track-ref-invalid` | `inheritance@v2` (validation / configuration) | `track` given, not `pin`, and `ref` is not a release tag |
| `inheritance.visibility-widened` | `inheritance@v2` (validation / configuration) | `[downstream] public` names an inherited item, or names an item that an upstream classifies internal |
| `inheritance.visibility-unknown-item` | `inheritance@v2` (warning / configuration) | a typed name in `public` or `internal` names no item |
| `mcp-context-serving.selection-unknown-profile` | `mcp-context-serving@v2` (validation / configuration) | a `profiles` or `languages` entry is not a known profile |
| `mcp-context-serving.exclusion-final` | `mcp-context-serving@v2` (validation / configuration) | an exclusion names a `final` item; the exclusion is not applied |
| `mcp-context-serving.exclusion-unknown-item` | `mcp-context-serving@v2` (warning / configuration) | an exclusion names no item |
| `mcp-context-serving.profile-outside-selection` | `mcp-context-serving@v2` (usage, exit 2) | `mcp serve --stdio --profile P` with P outside a non-empty selection |

Reused unchanged: `cli.config-*`, `cli.confirmation-required`,
`cli.upstream-not-fetched`, `storage.target-not-committed`,
`security.credential-file-permissions`, `security.limit-exceeded`,
`inheritance.digest-mismatch`.

### 2.7 Requirement IDs

Checked by script over `spec/`, `docs/`, `dev-notes/`, and `roadmap.yaml`,
including the governance-draft IDs cited in HTML comments
(PK-CONFIG-009, PK-PERF-010, PK-PERF-015 are taken that way).

| Prefix | Highest used | First new | Spec |
|---|---|---|---|
| PK-PROD | 026 | 027 | 027 `repository-generation@v1`, 028 `pull-request-delivery@v1` |
| PK-GEN | none | 001 | `repository-generation@v1` (new prefix) |
| PK-DLV | none | 001 | `pull-request-delivery@v1` (new prefix) |
| PK-MCP | 092 | 093 | `mcp-context-serving@v2` |
| PK-PERF | 004 (draft: 010, 015) | 005 (not needed; PK-PERF-003 is changed) | `mcp-context-serving@v2` |
| PK-INH | 062 | 063 | `inheritance@v2` |
| PK-CLI | 055 | 056 | `cli@v2` |
| PK-OUT | 010 | 011 | `cli@v2` |
| PK-CONFIG | 008 (draft: 009) | 010 | `cli@v2` |
| PK-STORE | 062 | 063 | `repository-storage@v2` |
| PK-SEC | 031 | 032 | `security@v2` |

### 2.8 Version mechanics

- `SPEC.toml` of a v2: `version = 2`, `status = "draft"`,
  `supersedes = "<slug>@v1"`, `issues` adds `"220"` (and `"219"` where
  selection is carried), `decisions` adds `"owner 2026-11-14 #220"`
  and, for `mcp-context-serving@v2`, `"OD-19"` and `"OD-71"`.
- `roadmap` of each SPEC.toml: see section 6.
- A v2 starts as a byte copy of v1 without `FREEZE.sha256`, then
  changes. `CHANGES.md` lists added, changed, and retired IDs, every
  differing file, and one line of rationale each.
- Schema `$id`: unchanged files stay byte-identical, `$id` included. A
  changed schema gets `https://schemas.projectious.work/processkit/v1/<slug>/v2/<file>`.
  A new slug uses `https://schemas.projectious.work/processkit/v1/<slug>/<file>`.
  Two specification versions never publish different content under
  one `$id`.
- Branches: `spec/220-<slug>-v<N>` (for example
  `spec/220-repository-generation-v1`). Tags: `spec/<slug>/v<N>`.

## 3. Per specification version

Notation: `+` added, `~` changed, `-` retired. One line each; the
drafter writes the EARS text.

### 3.1 `repository-generation@v1` (new; PK-PROD-027, PK-GEN)

- `+ PK-PROD-027` processkit shall deliver the effective upstream
  content as committed, harness-readable files (instruction-file
  blocks and Agent Skills) as the default route; MCP stays an
  additional route.
- `+ PK-GEN-001` `[generation]` table, keys, defaults; absent means no
  generation and no drift check.
- `+ PK-GEN-002` Closed set of instruction files; path rules
  (`generation.forbidden-path`).
- `+ PK-GEN-003` Exact marker syntax; one block per generated upstream
  per instruction file; text outside markers is unchanged byte for
  byte.
- `+ PK-GEN-004` Adding missing blocks, removing stale blocks, creating
  absent files (placement rule of section 2.3).
- `+ PK-GEN-005` Malformed markers: `generation.marker-invalid`; that
  file is not written.
- `+ PK-GEN-006` Block body format; the always-on lines equal the
  briefing's always-on section for the same items (one renderer).
- `+ PK-GEN-007` One always-on budget per instruction file over all
  blocks; over budget fails, nothing is truncated.
- `+ PK-GEN-008` `[publish] skill-prefix` in the providing repository;
  missing, conflicting, or mismatching prefixes.
- `+ PK-GEN-009` Generated Skills: every Skill in the consumption set
  (PK-MCP-096) that the upstream provides after winners.
- `+ PK-GEN-010` Skill directory content: SKILL.md rendering, extra
  files verbatim, never executable.
- `+ PK-GEN-011` `references/<standard>.md` rendering of each Standard
  dependency (`standard_rendering`).
- `+ PK-GEN-012` Skill links: relative symbolic links in each
  `skill-links` directory.
- `+ PK-GEN-013` Ownership of `<prefix>*` paths; removal of unexpected
  entries.
- `+ PK-GEN-014` Input set: the consumption set of the local principal;
  invalid items left out with `generation.item-omitted`.
- `+ PK-GEN-015` Internal items only when `allow-internal = true`;
  otherwise `generation.internal-omitted`.
- `+ PK-GEN-016` Determinism: the output is a function of the revision,
  `processkit.toml`, the lock, and the cached upstream commits only;
  byte-identical for equal inputs. The operation works on a file view,
  so `deliver` can run it on a target without a working copy.
- `+ PK-GEN-017` `processkit generate`: offline; plan, committed-target
  check, confirmation, write (through `cli@v2`).
- `+ PK-GEN-018` `processkit validate` reports `generation.out-of-date`
  for every generated path that differs, is missing, or is unexpected
  (#220 "check": drift and local edits).
- `+ PK-GEN-019` `[generation] upstreams` subset.
- `+ PK-GEN-020` `migrate --from standards`: detects `.standards/lock.json`;
  plans `processkit.toml` (`[[upstream]]` from `lock.json` `source` and
  `version` or `--ref`, `track = "minor"`, `[generation]`), removal of
  `.standards/`, and the `.gitignore` block; always confirms.
- `+ PK-GEN-021` Legacy marker block replaced in place by the PROCESSKIT
  block; `skill-links = [".claude/skills"]` when generated links
  existed; `.agents/skills/standard-*` generated by standards.py are
  taken over by prefix ownership.
- `+ PK-GEN-022` `migrate --from standards` adds to an existing
  `processkit.toml` by appending tables only; it refuses if an upstream
  with the same source exists.

Journeys to write:

1. First generation in a project with the company upstream: blocks,
   skills, references, links; `validate` clean; second `generate`
   plans nothing.
2. Local edit inside a block and inside a generated skill fails
   `validate`; an edit outside the markers passes; `generate` restores
   after confirmation.
3. Missing markers are added; malformed markers refuse that file.
4. Always-on budget exceeded: `validate` and `generate` fail, nothing
   written.
5. Upstream release: `fetch`, `lock --update company`, `validate`
   reports out-of-date, `generate` updates blocks and skills, removes a
   skill dropped upstream.
6. Prefix missing, prefix conflict, prefix mismatch.
7. Internal items with `allow-internal` false and true.
8. Push equals pull: block rule lines equal the stdio briefing's
   always-on section; the set of generated Skills equals the Skills of
   `processkit get context --kind Skill` under the same selection.
9. Selection exclusion removes a skill and its block lines.
10. `migrate --from standards` on a fixture vendoring `v2.2.0` with
    legacy markers and `.claude/skills` links, then `fetch`, `lock`,
    `generate`, `validate`.
11. Removing an upstream from `[generation] upstreams` removes its
    blocks, skills, and links.

`design/`: one mockup of an `AGENTS.md` with two blocks and the
repository's own text, and of one generated skill directory.

### 3.2 `pull-request-delivery@v1` (new; PK-PROD-028, PK-DLV)

- `+ PK-PROD-028` processkit shall create branches, commits, and pull
  requests only in remote target repositories, only through `processkit
  deliver`, and shall never merge, approve, or enable auto-merge.
- `+ PK-DLV-001` `deliver` preconditions: `--release` is a release tag
  at HEAD of a clean selected root, the forge resolves it to the same
  commit, the root is the `delivery.source` repository; otherwise
  `delivery.release-mismatch`. Prerelease tags are never delivered.
- `+ PK-DLV-002` Operator keys and the App key as a credential file.
- `+ PK-DLV-003` Forge port: every target and upstream access goes
  through it; GitHub adapter only; no `git` subprocess; no write to any
  working copy for a target.
- `+ PK-DLV-004` Authentication and per-operation tokens (section 4.2);
  no `workflows` permission; tokens revoked at the end; never logged.
- `+ PK-DLV-005` Registry: location, schema, validation, order.
- `+ PK-DLV-006` Targets processed in registry order, isolated: one
  target's failure does not change another target's result.
- `+ PK-DLV-007` Subscription: the target's `[[upstream]]` whose
  `source` names the source repository (canonical identity over
  `https`, `ssh`, and SCP-like forms); none means
  `delivery.target-not-subscribed`.
- `+ PK-DLV-008` Tracking policy (`inheritance@v2` `track`): release
  R against locked ref L; `pinned` with `track-pin`, `outside-track`,
  or `ref-not-release`; R not newer than L means `up-to-date`.
- `+ PK-DLV-009` Update: change only the `ref` value of that
  `[[upstream]]` (byte-preserving, else `delivery.config-not-editable`),
  then compute the lock and the generated files exactly as `fetch`,
  `lock --update <source>`, and `generate` would in a clean working
  copy of the target's default-branch head; no difference means
  `up-to-date`.
- `+ PK-DLV-010` Upstream reads for a target through the forge port,
  digest-verified (PK-INH-037, -038), subject to the read rule.
- `+ PK-DLV-011` Bootstrap PR for a target without `processkit.toml`:
  configuration from the registry bootstrap values, lock, generated
  files, `.gitignore` block, and the PK-GEN-020 conversion when
  `.standards/` exists. No content directory is created.
- `+ PK-DLV-012` One commit on the default-branch head, branch name,
  commit message, PR title; rerun updates the branch only if the tree
  differs (idempotent).
- `+ PK-DLV-013` PR body sections and their content.
- `+ PK-DLV-014` Changelog excerpt: `## [X.Y.Z]` sections of the
  source's `CHANGELOG.md` (Keep a Changelog) with L < X.Y.Z <= R.
  Breaking changes: excerpt subsections titled `Breaking changes`, a
  major version increase, and the removed and newly conflicting items
  of the lock change summary (PK-INH-057).
- `+ PK-DLV-015` Superseding: open PRs by the App whose branch starts
  with `chore/standards-<source>-` for an older release are closed
  with a comment naming the new PR; the branch is deleted only if every
  commit on it is the App's.
- `+ PK-DLV-016` Never push to a default branch, never merge, approve,
  request auto-merge, or change repository settings.
- `+ PK-DLV-017` Confidentiality guard: visibility read from the forge
  before computing and again before opening or updating the PR; unknown
  means failed; the rules of section 4.3; a violation fails that
  target and writes nothing for it.
- `+ PK-DLV-018` Internal items reach only private targets whose owner
  is in `internal-owners` (pending Q3).
- `+ PK-DLV-019` Delivery report: schema, statuses, file or issue,
  written through the App; failure is `delivery.report-unwritable`
  (exit 3), with no fallback to any output stream.
- `+ PK-DLV-020` Output confidentiality: standard output, standard
  error, log records at every level, and the envelope carry only the
  source, release, counts, codes, and target ordinals.
- `+ PK-DLV-021` Dry-run modes and `--report-out`.
- `+ PK-DLV-022` Retries, timeouts, idempotency: bounded retries for
  reads; before retrying a write, re-read its state; per-target partial
  effects recorded in the report (PW-AGENT-050 to -053).
- `+ PK-DLV-023` Confirmation always; non-interactive only with `--yes`.
- `+ PK-DLV-024` Release workflow example `examples/deliver-workflow.yml`
  and the properties it must have (section 4.6).
- `+ PK-DLV-025` Exit code and outcome mapping (`cli@v2`).
- `+ PK-DLV-026` A public target with `allow-internal = true` or with
  generated internal content fails with
  `delivery.confidentiality-violation` and the report flags it (a
  repository made public after delivery).

Journeys (fake forge from `tests/fakes`, synthetic owners, reserved
domains):

1. Bootstrap PR into a target vendoring `.standards/` v2.2.0.
2. Update PR on a minor release with `track = "minor"`; PR body
   sections present.
3. `track = "pin"`, outside-track major release, and a branch ref:
   `pinned` with the three reasons; nothing written.
4. Up-to-date target: no branch, no PR.
5. Older PR superseded and closed; branch kept when a person pushed to
   it.
6. Public target with internal items and `allow-internal = true`:
   failed, nothing written, no internal name in the PR body, branch,
   commit, log, or envelope.
7. Log scan: no registry repository name, report location, item name,
   path, or URL in standard output, standard error, or any log record,
   at log level `debug`.
8. Report unwritable: exit 3, PRs already opened stay, rerun is
   idempotent.
9. Confused deputy: a target declares an upstream of another owner
   that is not public and not in `read`: `delivery.upstream-not-permitted`.
10. Token scope: the fake forge records each token request; every token
    names one repository and only the permissions of section 4.2;
    `workflows` is never requested.
11. Release mismatch: tag not at HEAD, dirty tree, prerelease tag.
12. Dry run writes nothing remote; `--report-out` holds the report.
13. Local edits in a target's generated files are overwritten and
    listed in the PR body and the report.
14. Host journey (PK1-P12 host phase, not the container): one real
    delivery in a sandbox organization with a test App, from the
    example workflow.

`design/`: PR body mockup for a public and a private target, and the
report rendered as a file and as an issue; three alternatives for the
PR body (full lists, summary plus report link, collapsed details) with a
recommendation (cycle standard, user-facing behaviour).

### 3.3 `mcp-context-serving@v2`

- `- PK-PROD-023` Retired; replaced by PK-PROD-027.
- `~ PK-MCP-058` Every tool result validates against that tool's
  self-contained output schema (OD-19).
- `~ PK-MCP-065` `explain` applicability adds `withinSelection` and
  `exclusionReason`.
- `~ PK-PERF-003` Request-rate load model: 50 principals, each sending
  one `get_context` request per second (open loop: a late response does
  not shift the next send), at the latencies of PK-PERF-002 (OD-71).
  `performance.method` `concurrency` changes to match; reference host
  unchanged.
- `+ PK-MCP-093` Every `inputSchema` and `outputSchema` in `tools/list`
  is self-contained (only same-document `$ref`); the published files
  of section 2.5.
- `+ PK-MCP-094` A client that validates `structuredContent` offline
  with no schema registry accepts every result (journey with the pinned
  `mcp` Python SDK client; release journey 5).
- `+ PK-MCP-095` `[selection]` keys and validation
  (`selection-unknown-profile`).
- `+ PK-MCP-096` Consumption set: the effective set minus exclusions,
  within P (PK-MCP-074), for stdio, the CLI, and `repository-generation@v1`.
- `+ PK-MCP-097` Stdio and CLI pin P when no `--profile` is given;
  `--profile` outside a non-empty P refuses to start
  (`profile-outside-selection`).
- `+ PK-MCP-098` `excluded.selection` count and digest; entries with
  reason `selection` only with `excluded` true.
- `+ PK-MCP-099` Exclusion of a final item fails
  (`exclusion-final`) and is not applied; unknown item warns.
- `+ PK-MCP-100` The shared server does not apply the selection.
- `+ PK-MCP-101` The selection changes only what this repository
  consumes, never the effective item set it provides downstream
  (`inheritance@v2` PK-INH-046).

Changed files: `requirements.md`, `interfaces.yaml` (`protocol`,
`tools`, `selection`, `performance`, `errors`), `overview.md` (C4:
additional route), `journeys.md`, `schemas/project-config.schema.json`,
`schemas/context-result.schema.json`, `schemas/list-result.schema.json`,
`schemas/explain-result.schema.json`, new per-tool input and output
schemas, `SPEC.toml`, `CHANGES.md`.

Journeys to add:

14. Validating client: the pinned `mcp` SDK client calls all six tools
    offline and validates every result.
15. Selection pin: stdio without `--profile` serves only P; briefing
    shows P; `get context` equals stdio.
16. Exclusion: reported with reason `selection`; exclusion of a final
    item fails `validate`.
17. `--profile` outside the selection refuses to start (exit 2).

### 3.4 `inheritance@v2`

- `~ PK-INH-002` `lock` resolves from data that `fetch`, or `deliver`
  for a target, stored in the cache.
- `~ PK-INH-003` Upstream content is fetched only by `fetch`, and by
  `deliver` for its targets.
- `~ PK-INH-034` The credential rule is scoped to `fetch`; `deliver`
  reads upstreams with the tokens of `pull-request-delivery@v1`.
- `~ PK-INH-055` Provenance adds `visibility`.
- `+ PK-INH-063` `[[upstream]] track`: values, default, and
  `inheritance.track-ref-invalid`.
- `+ PK-INH-064` `[downstream] visibility`, `public`, `internal`;
  default `internal`.
- `+ PK-INH-065` Effective visibility: the classification of the origin
  repository at its locked commit, tightened by every `internal` list
  along the chain; restricted implies internal; an override's
  visibility is the most restrictive of the overridden and the
  overriding item.
- `+ PK-INH-066` `inheritance.visibility-widened` and
  `inheritance.visibility-unknown-item`.

Interfaces: `configuration` (new keys), `results.provenance`,
`git_boundary` (working copy only; remote writes by `deliver`),
`errors`. Schemas: `inheritance-config.schema.json`,
`provenance.schema.json` changed; `lock.schema.json` unchanged.

Journeys to add:

14. Classification across `company` (public default with one internal
    item), `platform` (internal default, tightens one inherited item),
    and a project: `describe` shows `visibility`; widening fails.
15. `track` validation: `track = "minor"` with `ref = "main"` fails;
    absent `track` with a branch ref is valid.

### 3.5 `cli@v2`

- `~ PK-CLI-004` `generate` writes repository files; `deliver` writes
  only remote state; both support `--dry-run`.
- `~ PK-CLI-006` No command stages, commits, or pushes in a working
  copy; only `deliver` opens pull requests, in remote targets.
- `~ PK-CLI-021` Non-resource command list.
- `~ PK-CLI-034` `deliver` always requires confirmation.
- `~ PK-CLI-052` `--dry-run=server` for `deliver` (section 2.1).
- `~ PK-OUT-006` Envelope `apiVersion` v2; `partial` for `deliver`.
- `+ PK-CLI-056` `generate`: CLI contract (options, plan, confirmation,
  `-o name` not applicable).
- `+ PK-CLI-057` `deliver`: CLI contract (required `--release`,
  `--target`, `--report-out`, no `plan` or `changes` members).
- `+ PK-CLI-058` `migrate --from standards` and `--ref` (usage errors:
  `--ref` without `--from standards` is `cli.option-not-applicable`).
- `+ PK-CONFIG-010` Key ownership: project keys of
  `repository-generation@v1` and `mcp-context-serving@v2`; operator
  keys of `pull-request-delivery@v1`; confidential operator values
  redacted in `config view`.

Command table, `interfaces.yaml` (`command_style`, `commands`,
`writing_options.applies_to`, `writing_commands`, `git_boundary`,
`interactivity`, `configuration`, `result_envelope`),
`schemas/result-envelope.schema.json`, `schemas/version.schema.json`.

Journeys to add:

16. `generate --dry-run`, then non-interactive without `--yes`
    (refused, exit 4), then `--yes`.
17. `deliver` non-interactive without `--yes` refuses before any forge
    write; envelope carries counts only.
18. `-o json` of `generate` and `deliver` validates against the v2
    envelope; `processkit version -o json` reports the v2 contract
    versions.

### 3.6 `repository-storage@v2`

- `~ PK-STORE-040` The Git rule applies to the working copy of the
  selected root; remote writes only by `deliver`.
- `+ PK-STORE-063` Symbolic-link writes: only where a generation plan
  names one, relative target inside the repository, atomic replace;
  the file-change shape gains `type` (`file` or `symlink`), and the
  digest of a link is over its target string.
- `+ PK-STORE-064` Removal of generated directories: each file is a
  `delete` entry; directories left empty are removed.
- `+ PK-STORE-065` An absent content directory means no local items, not
  an error (bootstrapped consumers have none).

Schema: `file-change.schema.json` changed. Journeys to add: symbolic
link create, replace, and refusal of a link that escapes the root;
absent content directory.

### 3.7 `security@v2`

- `~ PK-SEC-001` Content of delivery targets read by `deliver` is
  untrusted data like repository and upstream content.
- `~ PK-SEC-005` Network only for `fetch`, the shared server, and
  `deliver`.
- `~ PK-SEC-028` Scoped to `fetch`; `deliver` uses App tokens as
  `pull-request-delivery@v1` states and never passes a credential to a
  Git process (it starts none).
- `+ PK-SEC-032` `deliver` applies the input limits of `limits` to
  every file it reads from a forge, before parsing.
- Threat-model table: the rows of section 4.1.

Journeys to add: network use only during `fetch`, the shared server,
and `deliver` (socket audit); a target `processkit.toml` with
`instruction-files = ["../../x"]` and an oversized file is refused for
that target only; the App key file with group-readable permissions is
refused.

## 4. Security design of the deliverer

### 4.1 Threat model (STRIDE, summary)

Assets: the App private key and installation tokens; internal items;
the names of private repositories, the registry, and the report; the
integrity of every target's default branch; the source release.

Trust boundaries: the public workflow run (public log); the forge API;
each target repository (untrusted input, possibly another tenant); each
upstream repository; the private registry and report repository.

| Threat | Control |
|---|---|
| S: a forged or moved release triggers delivery | Tag-only trigger; environment with a deployment tag rule; PK-DLV-001 checks tag, HEAD, clean tree, forge commit; prerelease tags refused |
| S: a workflow on another ref steals the key | Key only in an environment secret restricted to release tags; optional required reviewer; `GITHUB_TOKEN` read-only; no `pull_request_target` |
| T: a delivery writes to a default branch or a workflow | Commits only on `chore/standards-*` branches; no `workflows` permission; PK-DLV-016; `delivery.workflow-path` |
| T: a malicious target configuration exploits the deliverer | Target files are untrusted input: closed schemas, path rules, size limits before parsing, no `git`, no execution, no URL following |
| T: tampered upstream content | Digest verification of every commit read (PK-INH-037, -038) |
| R: no record of what was delivered | Delivery report per run in the private repository; PRs and commits by the App |
| I: internal items reach a public repository | Classification (fail closed: default internal), forge visibility read twice, `allow-internal` default false, lock-entry check, PR body and branch rules |
| I: names leak through the public job log | PK-DLV-020: only source, release, counts, codes, ordinals on every stream and level; forge error messages are never rendered |
| I: confused deputy across tenants | Upstream read rule (section 4.2); `internal-owners` |
| D: one target blocks the run | Per-target isolation, timeouts, bounded retries, `delivery.max-targets` |
| E: a token used beyond its purpose | One token per repository and operation with minimal permissions; revoked at the end; never in a process environment or argument |

### 4.2 Credentials and what a token may do

- The App has, at most: Contents read and write, Pull requests read and
  write, Metadata read; Issues read and write only if any report uses
  `kind = "issue"`. Never `workflows`, administration, members,
  secrets, or actions.
- processkit reads the private key once from
  `delivery.github.private-key-file` (owner-only permissions, PK-SEC-016,
  -029), signs App JWTs valid at most 9 minutes, and requests one
  installation token per repository and purpose, with `repositories`
  set to that one repository and `permissions` reduced to:

| Purpose | Permissions |
|---|---|
| Target: read files, visibility | `contents: read`, `metadata: read` |
| Target: branch, commit, PR, close older PR | `contents: write`, `pull_requests: write`, `metadata: read` |
| Upstream read | `contents: read`, `metadata: read` |
| Registry read | `contents: read` |
| Report as file | `contents: write` |
| Report as issue | `issues: write` |

- Write tokens are requested only after the guard passed for that
  target. Every token is revoked when its target or step ends, and all
  at process exit, also on failure.
- Tokens and the JWT live in process memory only: never in the
  environment, a file, a process argument, a URL, a diagnostic, or a
  log record. HTTP client logging is off at every level. The
  `Authorization` header is never logged (as PK-SEC-027).
- Upstream read rule for a target T (confused deputy): the deliverer
  reads an upstream U for T only if U is public, or U has the same
  forge owner as T, or the registry entry of T lists U in `read`.
  Otherwise `delivery.upstream-not-permitted`. Anonymous reads are used
  for public upstreams where the App is not installed.

### 4.3 Confidentiality guard

1. Classification comes from `inheritance@v2` (effective visibility;
   default internal; restricted implies internal).
2. For each target, the deliverer reads the visibility from the forge
   (`GET /repos/{owner}/{repo}`); only `public` is public, every other
   value (`private`, `internal`) is non-public; an unreadable value
   fails the target (`delivery.visibility-unknown`).
3. Public target: no internal item in any written file, in the PR
   title, body, branch name, or commit message; the PR body gives no
   count of withheld items; `allow-internal = true` is a violation; a
   lock entry whose source is non-public and is not declared in the
   target's own `processkit.toml` is a violation (transitive private
   sources would leak their names).
4. Non-public target: internal items only when `allow-internal = true`
   and the owner is in `internal-owners` (Q3); otherwise they are left
   out and counted in the report.
5. Changelog excerpts only from a source that the forge reports public,
   for public targets.
6. The visibility is read again immediately before the PR is opened or
   updated; a change aborts that target. Residual risk, documented: a
   repository made public after the merge exposes what it holds;
   PK-DLV-026 detects it on the next run.

### 4.4 What may appear in the public job log

Only: the source repository (public), the release tag, processkit's own
release, the four status counts, diagnostic codes with severity and
category, target ordinals (`evidence.target`), whether the report was
written, and fixed message texts. Never: target or upstream repository
names, registry or report locations, item names, file paths of targets,
URLs, PR numbers, forge error bodies, token metadata. The rule holds for
standard output, standard error, every log level, `-o json` and `-o
yaml`, and the confirmation prompt. Internal errors print
`cli.internal-error` without a stack trace or exception text.

### 4.5 Failure behaviour

- Per target: a failure stops that target before its next write; the
  report records completed effects (branch created, PR opened, older PR
  closed), the failing step, and whether a rerun is safe (always, by
  PK-DLV-012 idempotency). Other targets continue.
- Run level: a registry, credential, or release failure stops before
  any target; exit code by category (environment 3, refused 4,
  validation 1).
- Report failure: exit 3, `delivery.report-unwritable`; no fallback to
  the log; effects stay; a rerun reproduces the same branches and PRs
  and writes the report.
- Interruption: SIGINT or SIGTERM stops before the next forge write,
  revokes tokens, and tries to write the report with the targets done.

### 4.6 Release workflow (maintained example)

`examples/deliver-workflow.yml` in `pull-request-delivery@v1`:
`on: push: tags: ['v[0-9]+.[0-9]+.[0-9]+']`; one job with
`environment: processkit-deliver` (deployment tag rule `v*.*.*`,
optional required reviewer); `permissions: contents: read`;
`concurrency: {group: processkit-deliver, cancel-in-progress: false}`;
actions pinned by commit SHA; `actions/checkout` at the tag with
`persist-credentials: false`; install a pinned processkit release with
signature verification (`security@v2` PK-SEC-030); write the operator
configuration and the key from environment secrets to `$RUNNER_TEMP`
with `umask 077`; run `processkit deliver --release "$GITHUB_REF_NAME"
--yes --config "$RUNNER_TEMP/deliver.toml"`; remove both files in an
`always()` step. Receiving repositories need no workflow.

## 5. Owner questions and defaults

### 5.1 Questions only the owner can answer

| # | Question | Recommended answer |
|---|---|---|
| Q1 | `.standards/standards.py check-specs` is the spec-layout check that every repository's spec process uses (also this one, `AGENTS.md`). #220 removes `.standards/`. Where does the checker live afterwards? | The standards repository ships it as a script of the generated skill `standard-spec-driven-development` (`scripts/check_specs.py`) and updates the layout standard's text to run it from there. processkit generates it as a file and never runs it (PK-SKILL-003). No processkit command |
| Q2 | Private sources (department, team, client) cannot use environment protection on GitHub Free. How are their releases delivered? | v1 automates tag-triggered delivery only for public source repositories. A private source's release is delivered by an operator running the same `processkit deliver` on a trusted host, with the same registry and report. Revisit when a paid plan exists |
| Q3 | Does `internal` mean "not in public repositories" only, or also "only inside our own organization"? Private client repositories may subscribe to company sources | Internal items reach only non-public targets whose owner is in the registry's `internal-owners` (default: the owner of the source repository) |
| Q4 | Delivery needs `projectious-work/standards` in processkit form: Standard and Skill items, `[publish] skill-prefix = "standard-"`, `[downstream] visibility = "public"`, language profiles as profiles. Who converts it, and under which version? | The standards repository converts in its own release `v3.0.0` (major: consumers change mechanism), tracked as an external dependency of PK1-P15; processkit supplies the target format and fixtures, not the conversion |
| Q5 | Does the beta wait for the production pilot (PK1-P15: real bootstrap PRs into `projectious-work/internal` and processkit), or only for the implementation verified against the fake forge plus one host journey in a sandbox organization? | The beta waits for PK1-P11 to -P14, including the sandbox host journey (`pull-request-delivery@v1` journey 14). The production pilot follows the beta and gates PK1-P10 |

### 5.2 Defaults chosen (listed, not asked)

| # | Default |
|---|---|
| D-01 | Verbs `generate` and `deliver` (#220's `deploy` and `check` were examples). `deliver` matches "delivery report" and avoids the GitHub "deployment" term; `check` would be a near-synonym of `validate` |
| D-02 | Drift and local edits are one check, `generation.out-of-date` in `validate`; telling an edit from a stale generation would need a record of generated digests. The deliverer lists overwritten edits by comparing with the generation of the target's old lock |
| D-03 | Generation is opt-in by the `[generation]` table; bootstrap and migration write it |
| D-04 | Closed set of four instruction files; skills fixed at `.agents/skills/`; `skill-links` default `[]` (migration keeps `.claude/skills`) |
| D-05 | Always-on budget 4096 bytes (today's vendored block is 1834); over budget fails instead of summarizing |
| D-06 | One skill per Skill item of the upstream ("standard group" = Skill whose `spec.dependencies` lists the Standards); Standards without a Skill reach agents through MCP only |
| D-07 | Local items of the generating repository are not generated |
| D-08 | Invalid items are left out of generation with a warning; `deliver` still opens the PR and lists the conflicts |
| D-09 | Languages are profiles; no dependency on standards#10 content |
| D-10 | The selection is a consumption filter: not applied by the shared server, not applied to what a repository provides downstream; a final item cannot be excluded |
| D-11 | `--profile` on stdio must stay within a non-empty selection |
| D-12 | Classification default `internal` (fail closed); restricted implies internal; tightening only along the chain |
| D-13 | `allow-internal` default false, so local generation never writes internal items unless asked |
| D-14 | `track` default `minor` for release-tag refs, `pin` otherwise; outside-track releases are `pinned` with a reason; prerelease tags never delivered |
| D-15 | The deliverer edits only the `ref` value in `processkit.toml` |
| D-16 | Bootstrap only for targets without `processkit.toml`; a target with `processkit.toml` but without the source fails as not subscribed |
| D-17 | Report default `kind = "file"`, so the App needs no Issues permission |
| D-18 | Confidential locations live in the operator file written from an environment secret; no new environment variable |
| D-19 | App key as an owner-only file; per-repository, per-purpose tokens; anonymous reads for public upstreams without installation |
| D-20 | Forge access only through the API; no clone, no `git` process with a token |
| D-21 | Changelog fixed at `CHANGELOG.md` of the source (Keep a Changelog); missing changelog is stated, not a failure |
| D-22 | Older PRs closed with a comment; their branch deleted only if all commits are the App's |
| D-23 | Contract versions bump: `cli.processkit.projectious.work/v2`, `mcp.processkit.projectious.work/v2`; lock format stays v1 (nothing is published, so the bump costs nothing externally) |
| D-24 | MCP briefing budget default stays 16384 (#219 delta 1 not carried) |
| D-25 | PK-PERF-003 uses an open-loop schedule of one request per principal per second |
| D-26 | Exit codes unchanged; target failures map by category |
| D-27 | No `content-kinds@v2`; `repository-generation@v1` overview records the superseded sentence |
| D-28 | Migration converts `.standards/` only in the bootstrap PR and in local `migrate --from standards` |

## 6. Roadmap proposal

New items for `roadmap.yaml` (group `release` unless noted; ids follow
PK1-P10; none reused). Status `planned`: the owner agreed outcome and
scope ("implement all"); `specs` names versions to be frozen, required
before `in_progress`.

```yaml
  - id: delivery
    title: Standards delivery by pull request
    items:
      - id: PK1-P11
        title: Generate effective standards into repository files
        summary: >-
          A repository selects profiles, languages, and exclusions once
          in processkit.toml, and processkit writes the selected upstream
          standards as committed instruction-file blocks and Agent Skills
          that every harness reads, checks them for drift, and migrates
          repositories from vendored .standards/. MCP serves the same
          selected set.
        status: planned
        issues: ["220", "219"]
        decisions: ["owner 2026-11-14 #220"]
        specs:
          - repository-generation@v1
          - mcp-context-serving@v2
          - inheritance@v2
          - cli@v2
          - repository-storage@v2
          - security@v2
        dependencies: [PK1-P4]
      - id: PK1-P12
        title: Deliver standards to subscribed repositories by pull request
        summary: >-
          On every release of a source, one tag-triggered workflow opens
          or updates one reviewed pull request per subscribed repository,
          bootstraps repositories without processkit, never writes
          internal content into public repositories, never reveals
          private names in public logs, and records every target's state
          in a private delivery report.
        status: planned
        issues: ["220"]
        decisions: ["owner 2026-11-14 #220"]
        specs:
          - pull-request-delivery@v1
          - repository-generation@v1
          - inheritance@v2
          - cli@v2
          - security@v2
          - repository-storage@v2
        dependencies: [PK1-P11]
      - id: PK1-P13
        title: Serve tool results that validating MCP clients accept
        summary: >-
          Every tool declares self-contained input and output schemas,
          so MCP clients that validate results offline accept every
          result, and the concurrency objective is stated as a request
          rate of one request per second for each of 50 principals.
        status: planned
        decisions: ["OD-19", "OD-71"]
        specs:
          - mcp-context-serving@v2
        dependencies: [PK1-P3]
      - id: PK1-P14
        title: Complete beta conformance for standards delivery
        summary: >-
          Pass one conformance matrix over the latest version of every
          specification, including generation, delivery, and the v2
          contracts, with the sandbox delivery journey on the host, so
          the beta can be cut.
        status: planned
        specs:
          - ontology@v1
          - repository-storage@v2
          - content-kinds@v1
          - cli@v2
          - mcp-context-serving@v2
          - inheritance@v2
          - access-control@v1
          - security@v2
          - v0-migration@v1
          - repository-generation@v1
          - pull-request-delivery@v1
        dependencies: [PK1-P8, PK1-P11, PK1-P12, PK1-P13]
      - id: PK1-P15
        title: Pilot pull-request delivery from the company standards
        summary: >-
          The company standards release in processkit form and deliver
          bootstrap pull requests to the pilot repositories, which
          replace their vendored .standards/ with processkit.toml,
          processkit.lock, and generated files.
        status: planned
        issues: ["220"]
        specs:
          - pull-request-delivery@v1
          - repository-generation@v1
        dependencies: [PK1-P12]
```

Latest specification list (for PK1-P14, PK1-P9, PK1-P10):
`ontology@v1`, `repository-storage@v2`, `content-kinds@v1`, `cli@v2`,
`mcp-context-serving@v2`, `inheritance@v2`, `access-control@v1`,
`security@v2`, `v0-migration@v1`, `repository-generation@v1`,
`pull-request-delivery@v1`.

Changes to existing items:

- PK1-P9: `dependencies: [PK1-P8, PK1-P14]` (add PK1-P15 if Q5 is
  answered "beta waits for the pilot"); `specs` replaced by the latest
  list.
- PK1-P10: `dependencies: [PK1-P9, PK1-P15]` under the recommended Q5
  answer; `specs` replaced by the latest list.
- PK1-P8: unchanged (v1 conformance; its container part stands). The
  beta is cut after PK1-P14, not after PK1-P8.
- SPEC.toml `roadmap`: `repository-generation@v1` [PK1-P11, PK1-P12,
  PK1-P15]; `pull-request-delivery@v1` [PK1-P12, PK1-P15];
  `mcp-context-serving@v2` [PK1-P11, PK1-P13]; `inheritance@v2`,
  `cli@v2`, `security@v2`, `repository-storage@v2` [PK1-P11, PK1-P12].
- External dependency to record in PK1-P15's dev note: the standards
  repository release of Q4 and the GitHub App installation (owner
  action).

## 7. Drafting split and order

Three drafters, each owning whole directories; nobody edits another
drafter's directory. This document freezes the shared identifiers; a
drafter who needs a new shared identifier asks the integration owner,
who amends this design and tells the other two.

| Drafter | Owns | Model class |
|---|---|---|
| A: contracts of serving and inheritance | `spec/mcp-context-serving/v2/`, `spec/inheritance/v2/` | deep reasoning (selection semantics, schema bundling, visibility rules) |
| B: generation and the local surface | `spec/repository-generation/v1/`, `spec/cli/v2/`, `spec/repository-storage/v2/` | deep reasoning for generation; the cli and storage deltas are bounded |
| C: delivery and security | `spec/pull-request-delivery/v1/`, `spec/security/v2/` | deep reasoning (threat model, forge port, guard) |

Order:

1. Wave 1, in parallel. Each drafter copies its v1 directories
   (v2 only), sets `SPEC.toml`, and drafts against section 2. A
   starts with PK-MCP-093 to -101 and PK-INH-063 to -066 (cited by B
   and C); B starts with PK-GEN-001 to -016 (cited by C); C starts with
   PK-DLV-001 to -005 and section 4, which depend on nobody.
2. Checkpoint: A and B hand their requirement IDs and interface keys to
   the integration owner, who checks them against section 2 and passes
   them to C.
3. Wave 2: C writes PK-DLV-007 to -026 citing the frozen IDs of A and
   B; B finishes PK-GEN-017 to -022 and the `cli@v2` rows for `deliver`
   from section 2.1; A finishes journeys and the OD-19 schemas.
4. Cross-read: each drafter reads one other drafter's versions for
   citations only (A reads B, B reads C, C reads A). Then the plan
   review of cycle section 4 by a reviewer other than the three, then
   owner approval and freeze. Merge order for the tags: A's two, B's
   three, C's two, so citations point at frozen versions.

Each version is test-ready on its own: a drafter repeats in its
`interfaces.yaml` the identifiers it uses from another slug only as a
citation (`owner: <slug>@vN`), never as a second definition.
