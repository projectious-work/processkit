# Handover: meet the ten unmet rules of standards v3.4.0

Paused 2026-12-21. Coordinating branch: `chore/standards-inventory-gates`.
Remove this file in the change that completes the work (AUS-021).

## 1. Goal and scope

The owner asked on 2026-12-20: "Revise everything so that the company rules
are met. Very simple. No exceptions." The rules are the ten listed in
`docs/applicability-record.md`, "Rules of standards v3.4.0 not met yet":
ANI-064, ANI-054, ANI-055, ANI-065, ANI-067, ANI-068, VER-044, SSC-026,
ABL-013/ABL-014, SPL-005. No entry in `repository.exceptions`.

## 2. Branches (all from `main` 880c7507, pushed at pause, no PR open)

| Branch | Commit | Rules |
|---|---|---|
| `chore/standards-inventory-gates` | see `git log` (this handover on top of 10a5578f) | ABL-013, ABL-014, ABL-015 models, SSC-026 |
| `chore/mcp-conformance-tests` | 08afdbe6 | ANI-065, ANI-067 |
| `chore/property-tests` | ea592bdc | VER-044 |
| `feat/mcp-official-sdk` | c98dda81 (on 4f8f4244) | ANI-064 |

The branches touch shared files (`CONTRIBUTING.md`, `uv.lock`,
`pyproject.toml`, `docs/applicability-record.md`); expect small merge
conflicts when they land one after another.

## 3. Done, with checks

- Inventory and gates: `.agents/inventory.toml` (4 agents), named in
  `AGENTS.md`; `standards.toml` declares `worker = "claude-sonnet-5-5"` and
  `codex = "gpt-5.6-sol"`; `python -m tools.static_analysis` (pinned
  bandit 1.9.4, reviewed findings) passes: high 0, medium 2 reviewed, low 52.
  Unit 1824 passed, 1 skipped (three parallel parts); ruff, format, lock,
  generate, standards check, release source gates passed.
- Conformance: golden `tests/fixtures/mcp/{tools,resources,prompts}-list.json`,
  SDK-client test and raw stdout framing test. Verified by the primary
  agent: `tests/unit/mcp` 48 passed. Sub-agent: unit 1830 passed, 1 skipped.
- Property tests: 13 parsers, inventory in
  `docs/dev-notes/2026-12-20-property-tests.md`; `hypothesis` in the dev
  group only. Verified: `tests/unit/property` 32 passed in 2.6 s;
  `uv lock --check` passed. No crash found (also 2000-example run).
- Official SDK: `mcp>=2.3.0,<3` in base dependencies; revisions 2025-06-18
  and 2025-11-25 documented and tested. Verified by the primary agent:
  full acceptance 454 + 686 + 687 = 1827 passed on c98dda81. Sub-agent:
  unit 1831 passed, 1 skipped; release source gates passed.

## 4. In progress

Nothing uncommitted. Not started: ANI-054, ANI-055, SPL-005, ANI-068.

## 5. Decisions

Taken:
- Owner, 2026-12-20: no exceptions; meet every rule.
- Owner, 2026-11-15: Q3 visibility classes as proposed (public, internal,
  restricted; default internal). Pull (chosen 2026-12-13) does not reopen it.
- Primary agent: ANI-054/ANI-055 go into `mcp-context-serving@v2` (tool
  names are frozen in v1, PK-MCP-024), together with the #220 rework.

Open for the owner (asked 2026-12-20, no answer yet):
1. May the agent open a PR per finished branch and squash-merge it when
   its tests pass?
2. Accept the SDK branch's side effects: base install grows from 7 to 29
   packages (the SDK brings starlette, uvicorn, pydantic, httpx), the
   base and server installs no longer differ in modules, and
   `tests/acceptance/mcp/test_mcp_protocol.py` now accepts the event
   loop's unnamed wake-up socket pair (still rejects network and listening
   sockets; PK-MCP-002 and PK-MCP-043 only rule out network transport).

## 6. Next actions

1. Ask the owner the two open questions above (2 minutes).
2. After yes: open the four PRs in the order inventory, conformance,
   property, SDK; rebase each on the new `main`, rerun its checks, merge.
3. Fix the tool `outputSchema` references: they `$ref`
   `https://schemas.projectious.work/...`, which does not resolve, so a
   stock SDK client's `call_tool` fails. Inline the referenced schemas.
4. Fix the flaky `tests/unit/adapters/test_git_fetch_pinned.py::
   test_v101_an_ancestor_swapped_at_a_call_is_never_followed` (fails under
   machine load).
5. Draft the architecture specification with a `## Concept` section
   (SPL-005); it must freeze before any v2 feature spec.
6. Move the six `spec/220-*` branches to `docs/specs/`, rework them for the
   pull model, and add prefixed tool names and parameter descriptions to
   `mcp-context-serving@v2` (ANI-054, ANI-055).
7. Build the agent evaluation (ANI-068): fixed tasks, pinned model,
   code-checked outcomes; it costs API calls per run.
8. Update `docs/applicability-record.md` as each rule lands; remove this
   handover in the last change.

## 7. Risks and unverified claims

- The four branches have not been tested together; run the full suites
  after each merge.
- Sub-agent unit counts above for the conformance and SDK branches were
  not rerun by the primary agent in full.
- The SDK branch replaced the event loop handling and SIGTERM handling;
  a rare shutdown traceback was fixed by the sub-agent and covered by one
  unit test only.
- The scratchpad worktree of this branch may vanish after a reboot; the
  branch itself is pushed.
