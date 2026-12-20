# PK1-P4 — Inherit content across governing repositories (development note)

Status (refreshed on 2026-11-12 under PK1-P8, FU-19): implemented and
merged into `feat/pk1-p8-beta`. Both verification rounds ran
(`dev-notes/cycles/PK1-P4/verification-1.md`, `verification-2.md`).
Finding R-01 of round 2 was corrected after that round (`942e3d11`)
and re-verified in PK1-P8 verification round 1; its reading is the
open owner decision OD-89. Not merged to `main`; the roadmap status
stays `planned` until the product owner approves the merge (PK1-P8
baseline, A8-12). The earlier header said that the phase awaited the
repeated acceptance run and the second verification round.
Details per work package, the landing check, and the contract defects:
`dev-notes/cycles/PK1-P4/implementation-log.md`.

## 2026-11-12 State of the phase

### What exists

- Declarations in `processkit.toml`: `[[upstream]]` (name, source,
  ref), `[[winner]]`, `[downstream] restricted`. Sources are an
  absolute path, `file://`, `https://`, `ssh://`, or `user@host:path`;
  a credential in a source is `cli.config-forbidden-key` and is never
  echoed.
- `processkit fetch`: the only command that reaches a Git source. It
  resolves refs, stores every needed commit as an exported tree in
  `.processkit/upstreams/v1/`, verifies content digests, and reports
  what it resolved and stored (`fetch-result.schema.json`).
- `processkit lock [--update] [UPSTREAM...]`: resolves only from the
  local cache, reports the change summary (`lock-result.schema.json`),
  and writes `processkit.lock` through the plan pipeline.
- Reads (`get`, `describe`, `validate`, `get context`, the MCP tools,
  resources, health) resolve inherited items offline from the lock and
  the cache: several levels, `replace` and `amend` overrides, final
  items and rules, winners, stale overrides, restricted marks, and
  provenance on every served item, identical in CLI and MCP.
- A new core package `processkit.core.inheritance` (pure), the cache
  adapter `adapters/upstream_cache_fs.py`, and the Git adapter
  `adapters/git_fetch.py`, which only `cli/main.py` can construct.

### Check it

```sh
uv run pytest -q
uv run python tools/generate.py --check
uv run pytest -q tests/unit/cli/test_lock_fetch.py   # real Git, three levels
```

By hand, in a repository that declares an upstream:

```sh
processkit fetch && processkit lock
processkit get standards -o wide          # ORIGIN column
processkit describe standard NAME -o json # status.provenance
processkit lock --update --dry-run        # change summary, nothing written
```

### Decisions and defaults applied

- ADR 0003 (proposed): the cache stores exported trees, not Git
  repositories.
- Interim readings E-01, E-02, E-03 of `plan-amendments.md`; every
  finding F-01 to F-19 of the plan review; defaults N-01 to N-35 of the
  baseline as corrected. Where the code reads a default more narrowly,
  the implementation log says so per work package.
- Change to the PK1-P3 reading N-10 (review F-06): an outdated or
  invalid lock makes health `blocked` while tools keep serving; only a
  locked commit that is not usable from the cache gives `data` null.
- Changes to PK1-P2 and PK1-P3 behavior: the health check `lock` is
  evaluated; a declared upstream without a lock is
  `inheritance.lock-outdated`, not `cli.upstream-not-fetched`; a
  well-formed override without a target is
  `inheritance.override-target-not-found`; `lock` and `fetch` left the
  stub list.

### Integration and verification

- Integration loop 1 (four findings, all fixed): `lock` fails with
  `inheritance.digest-mismatch` when a cached commit does not match its
  locked digest; a commit-ID ref that the source lacks resolves to null
  in `fetch` data; `validate` reports an outdated lock as an error also
  in a blocked state; and the IL4-06 rule for findings that concern one
  item.
- IL4-06 rule, as built: findings an item carries (conflict, rejected
  or stale override) are in that item's status and are result
  diagnostics only in `validate`. `inheritance.winner-missing` and an
  `inheritance.upstream-invalid` that names an item are errors in
  `validate`; a single-item read reports them only for the identity it
  addresses; results with many items carry them as warnings.
  Repository-scoped findings (lock invalid or outdated, upstream not
  fetched, upstream errors without an item) are reported by every
  command.
- Verification round 1 (three major, four minor findings, three
  decided observations, all fixed): the serving lock's digests are
  never replaced by those of an upstream's lock; lock entries that no
  upstream on their path declares are never fetched, copied, or served,
  and such an upstream lock is `inheritance.upstream-lock-invalid`
  (reason `outdated`); a damaged stored blob is replaced by `fetch`;
  schemes are classified in any letter case; a dry run leaves no cache
  directory; a linked cache directory is an environment failure; a
  query or fragment of a source is never shown; URL components that
  start with `-` are rejected.
- The health check `lock` passes only for a lock that is valid for the
  declarations, or for no lock and no declaration (unit tests).
- The stdio shutdown defect of PK1-P3 (D-11) is closed by the merged
  PK1-P3 fixes.
- Unit tests at this state: 722 passed. The acceptance suite is run by
  the integration owner only.

### Security notes

- Untrusted input: upstream trees, upstream locks and configuration,
  sources and refs from any lock, and the output of Git. Sources and
  refs are classified where they enter and again in the Git adapter;
  output of Git reaches no result (debug log only, cut and redacted).
- Git runs in a private bare repository with `--git-dir`, a private
  working directory, `GIT_CEILING_DIRECTORIES`, an empty hooks
  directory, `GIT_NO_LAZY_FETCH=1`, transports `file:https:ssh`, no
  redirects, time limits, and a size bound; the serving repository's
  `.git` is byte-identical afterwards (tested).
- The cache never uses an upstream path as a file name; cache writes
  never follow a link; a commit appears only after its digest is
  verified.
- Open: the Git floor (2.47.0) needs the owner's confirmation; an
  authenticated source was not tested.

### What remains

- Repeated acceptance run and verification round 2 (integration
  owner); the `devNote` evidence link in `roadmap.yaml`.
- Owner items O-1, O-4, O-5, O-7 of the verification report.
- Owner decisions: E-01 to E-03, the hand-off table, ADR 0003, the Git
  floor, and the defects D-01 to D-11 of the implementation log.
- Corpus generator with two locked upstreams and the smoke measurement
  (PK-PERF-002).
- PK1-P5: access rules of upstreams, filtering of restricted items,
  the import of `inheritance.import-access-rules`.
