PAIRS = [
("""journey 11 (it declares `company` at `v1.0.0`), with these
`[downstream]` tables, each committed, and every upstream fetched and
locked at the commit that holds its table:""",
"""journey 11 (it declares `company` at `v1.0.0`), with these
`[downstream]` tables, each committed before the commit that its
downstream repositories lock (in `company`, before the tag `v1.0.0`), and
every upstream fetched and locked:"""),
("""6. In `company`, add `public = ["Standard/incident-runbook"]`, commit, and
   in `security` run `processkit validate -o json`. Then, in `security`,
   move `company` to that commit (`processkit fetch`,
   `processkit lock --update company`, commit), and in `payments-api` run
   `processkit fetch`, `processkit lock --update security`, and
   `processkit validate -o json`.""",
"""6. In `company`, add `public = ["Standard/incident-runbook"]`, commit,
   tag `v1.0.1`, and run `processkit validate -o json` there. In
   `security`, set the `ref` of `company` to `v1.0.1`, run
   `processkit fetch`, `processkit lock --update company`,
   `processkit validate -o json`, and
   `processkit describe Standard incident-runbook -o json`."""),
("""- 6: in `security`, validation fails with
  `inheritance.visibility-widened` for `Standard/incident-runbook`,
  evidence reason `restricted`... in `company`'s own `validate`, not in
  `security`'s: `security`'s validation succeeds. In `payments-api`,
  validation succeeds with no `inheritance.upstream-invalid`, and
  `incident-runbook` is still `internal`.""",
"""- 6: in `company`, validation fails with
  `inheritance.visibility-widened` for `Standard/incident-runbook`,
  evidence reason `restricted`. In `security`, validation succeeds with no
  `inheritance.upstream-invalid`, and `incident-runbook` is `internal`
  with `restricted` `true`."""),
]
