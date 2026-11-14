# Mockup: AGENTS.md with two generated blocks

Non-normative. The bytes are fixed by `interfaces.yaml` (`markers`,
`block_format`, `placement`); this mockup shows how a repository's own text
and two generated upstreams (`company` and `platform`) sit together.

````markdown
# App

Own instructions of this repository. processkit never changes this text.

## Build

Run `make test` before every push.

<!-- BEGIN PROCESSKIT source=company version=v2.4.0 commit=0123456789ab; generated, do not edit -->
<!-- processkit: generated from processkit.toml and processkit.lock; check with processkit validate, update with processkit generate -->

### Agent communication (Standard/root/agent-communication 1.3.0)
- COMM-1 MUST: Answer in the language of the request, briefly.

### Execution budget (Standard/root/agent-execution-budget 1.0.0)
- BUDGET-1 SHOULD: Stop and report when the budget is spent.

Skills: .agents/skills/standard-* (full standards in each skill's references/).
<!-- END PROCESSKIT source=company -->

<!-- BEGIN PROCESSKIT source=platform version=v1.0.3 commit=89abcdef0123; generated, do not edit -->
<!-- processkit: generated from processkit.toml and processkit.lock; check with processkit validate, update with processkit generate -->

Skills: .agents/skills/platform-* (full standards in each skill's references/).
<!-- END PROCESSKIT source=platform -->
````

Notes:

- `platform` provides no always-on Standard, so its block has no rule part.
- The blocks follow the repository's text, one empty line before each, in
  code-point order of the source, because they were appended. A block that
  a person moves elsewhere in the file is updated where it is.
- Both blocks together count against `always-on-budget-bytes` (4096 by
  default); the text outside them does not.
