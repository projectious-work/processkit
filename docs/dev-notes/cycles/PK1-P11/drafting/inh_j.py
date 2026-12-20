PAIRS = [
("""Journey 1 is release acceptance journey 4 of the #197 baseline. The others
exercise failure handling, final items, competing upstreams, upstream
changes, offline operation, inherited access, the lock file, override
effects, transitive upstreams, and configuration checks. Every journey uses
synthetic data, temporary local Git repositories as upstream sources (an
absolute local path source stands in for a remote), and no ambient
credentials or user configuration. Commands are those of `cli@v1`; codes""",
"""Journey 1 is release acceptance journey 4 of the #197 baseline. The others
exercise failure handling, final items, competing upstreams, upstream
changes, offline operation, inherited access, the lock file, override
effects, transitive upstreams, configuration checks, classification, and
the tracking policy. Every journey uses
synthetic data, temporary local Git repositories as upstream sources (an
absolute local path source stands in for a remote), and no ambient
credentials or user configuration. Commands are those of `cli@v2`; codes"""),
("""Covers: PK-INH-001, PK-INH-032, PK-INH-033, PK-INH-034

## Verified by component tests only
""",
"""Covers: PK-INH-001, PK-INH-032, PK-INH-033, PK-INH-034

## 13. Classification across three levels

Preconditions: the common fixture and the repository `security` of
journey 11 (it declares `company` at `v1.0.0`), with these
`[downstream]` tables, each committed, and every upstream fetched and
locked at the commit that holds its table:

- `company`: `visibility = "public"`, `internal = ["Standard/code-review"]`,
  and a third Standard `incident-runbook` listed in `restricted`;
- `platform`: no key `visibility`, `internal = ["Standard/secure-coding"]`,
  `public = ["Standard/release-notes"]`;
- `security`: `visibility = "public"`;
- a project repository `payments-api` declaring `platform` and `security`,
  with `[downstream] visibility = "public"`, a local Standard
  `payments-style`, and the `amend` override of `api-design` of journey 1
  step 7.

Steps:

1. In `payments-api`, run `processkit get Standard -o json` and
   `processkit describe Standard NAME -o json` for every listed Standard.
   Record the item list.
2. Remove the whole `[downstream]` table from `payments-api` and repeat the
   `get` of step 1.
3. Restore it. Add `public = ["Standard/code-review"]` and run
   `processkit validate -o json` and
   `processkit describe Standard code-review -o json`.
4. Replace it by `visibility = "internal"` and
   `public = ["Standard/api-design", "Standard/payments-style"]`. Run
   `processkit validate -o json` and `processkit describe` for both items.
5. Replace it by `visibility = "public"` and
   `internal = ["Standard/missing"]`. Run `processkit validate -o json`.
6. In `company`, add `public = ["Standard/incident-runbook"]`, commit, and
   in `security` run `processkit validate -o json`. Then, in `security`,
   move `company` to that commit (`processkit fetch`,
   `processkit lock --update company`, commit), and in `payments-api` run
   `processkit fetch`, `processkit lock --update security`, and
   `processkit validate -o json`.

Expected results:

- 1: every `status.provenance` validates against
  `schemas/provenance.schema.json` and carries `visibility`.
  `secure-coding` is `internal` (company classifies it public, but
  `platform` tightens it, and the identical candidate from `security` does
  not widen it: the most restrictive candidate counts); `code-review` is
  `internal` (company); `incident-runbook` is `internal` with
  `restricted` `true`; `api-design` is `internal` (platform has no
  `visibility`, so the default `internal` applies, and the project's
  override cannot widen it); `release-notes` is `public` (platform's
  `public` list); `payments-style` is `public`.
- 2: the item list is identical to step 1: the classification never
  changes which items are served.
- 3: validation fails (exit code 1) with
  `inheritance.visibility-widened` for `Standard/code-review`, evidence
  reason `inherited`; `code-review` is still `internal`.
- 4: validation fails with `inheritance.visibility-widened` for
  `Standard/api-design`, evidence reason `internal-upstream`, and with no
  diagnostic for `payments-style`; `api-design` is `internal` and
  `payments-style` is `public`.
- 5: validation succeeds (exit code 0) and reports
  `inheritance.visibility-unknown-item` as a warning for
  `Standard/missing`, evidence list `internal`.
- 6: in `security`, validation fails with
  `inheritance.visibility-widened` for `Standard/incident-runbook`,
  evidence reason `restricted`... in `company`'s own `validate`, not in
  `security`'s: `security`'s validation succeeds. In `payments-api`,
  validation succeeds with no `inheritance.upstream-invalid`, and
  `incident-runbook` is still `internal`.

Covers: PK-INH-055, PK-INH-064, PK-INH-065, PK-INH-066

## 14. Tracking policy declarations

Preconditions: `payments-api` from journey 1 after step 6, with the lock
committed; `company` also tagged `v1.0.0-rc.1`.

Steps:

1. Set `track = "minor"` on the `platform` upstream (ref `main`). Run
   `processkit validate -o json`, `processkit get Standard -o json`,
   `processkit fetch -o json`, and `processkit lock -o json`.
2. Set `track = "pin"`, run `processkit validate`; remove `track`, run
   `processkit validate`.
3. Set `track = "latest"`. Run `processkit validate -o json`.
4. Declare a second upstream `company` with the `company` source and,
   one at a time, these values, running `processkit validate -o json`
   after each: `ref = "v1.0.0"` without `track`; `ref = "v1.0.0"` with
   `track = "patch"`; `ref = "v1.0.0-rc.1"` with `track = "minor"`;
   `ref = "refs/tags/v1.0.0"` with `track = "major"`.
5. With `ref = "v1.0.0"` and `track = "patch"`, run `processkit fetch`
   and `processkit lock`; then change only `track` to `"major"` and run
   `processkit lock -o json`.

Expected results:

- 1: `validate` fails (exit code 1) with `inheritance.track-ref-invalid`
  for `platform`, evidence `{upstream: "platform", track: "minor",
  ref: "main"}`; `get`, `fetch`, and `lock` succeed and each reports the
  same code as a warning; `lock` has an empty plan.
- 2: both validations succeed (an absent `track` with a branch ref means
  `pin`).
- 3: validation fails with `cli.config-invalid-value`.
- 4: the first two succeed; the last two fail with
  `inheritance.track-ref-invalid` (a prerelease tag and a full reference
  name are not release tags).
- 5: the second `lock` has an empty plan and `processkit.lock` is
  byte-identical: `track` is not part of the lock and changes no
  resolution.

Covers: PK-INH-063, PK-INH-032, PK-INH-042

## Verified by component tests only
"""),
("""Determinism of resolution (PK-INH-010) is additionally covered by""",
"""- PK-INH-063 (`tracking.admits`): the relation between a release tag R
  and the locked release tag L for each policy is a pure function;
  component tests check it over a table that includes major version 0,
  equal tags, and lower tags. Its use by `processkit deliver` is
  verified by the journeys of `pull-request-delivery@v1`.
- PK-INH-002, PK-INH-003, PK-INH-034 (the clauses about
  `processkit deliver`): verified by the journeys of
  `pull-request-delivery@v1` (fake forge), which observe that target
  locks equal those that `fetch` and `lock --update` produce in a clean
  working copy of the target, that no Git process and no Git credential
  mechanism is used, and that the selected root's local cache and files
  are unchanged. Journey 7 observes that serving, validation, and `lock`
  stay offline.

Determinism of resolution (PK-INH-010) is additionally covered by"""),
]
