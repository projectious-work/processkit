# PK1-P1/P2 — closure after verification round 2

The review gate ran its two rounds (`verification-1.md`,
`verification-2.md`; verifier: Claude Opus 5.5, `claude-opus-5-5`,
Anthropic). Round 2 left two major and two minor findings. The
implementation track corrected them (`6e1c2873`). Under the execution
budget there is no third review round; the integration owner re-checked
the two major findings with the verifier's reproductions.

| Finding | Re-check by the integration owner | Result |
|---|---|---|
| R-01 link created while the prompt waits | `apply -f DIR -o json` on a pseudo-terminal with a replace and a create in a not-yet-existing `context/processes`; the directory becomes a link to an outside directory at the prompt; answer `y` | `storage.symlink-escape`, outcome `failed`, nothing written outside, replace target unchanged |
| R-01 link present before the command | `create proc p --yes` with `context/processes` a link | `storage.symlink-escape`, nothing written outside |
| R-02 file name that is not UTF-8 | a Standard copied to `x\xff.json`; `validate -o json` | one `storage.invalid-encoding`, one envelope, the valid item still listed |
| R-02 argument that is not UTF-8 | `get std a\xffb -o json`; `\xff` as first operand | `cli.unexpected-argument` with one envelope; `cli.unknown-command`, exit 2, no traceback |

Suites after the corrections: 375 unit tests and 979 acceptance tests
pass, without skips.

## Residual risk (owned follow-up)

Between the last containment check and a write, an ancestor directory
above the destination directory can still be replaced by a link; the
destination directory and the file cannot. Closing it needs a descriptor
walk over every path component. Owner: implementation track, before the
release candidate (PK1-P9). Severity: low (needs a local attacker who
already writes in the working copy during the command).

## Open for the owner

The interim readings in `plan-amendments.md` (both tables), the agent
proposals for the 90 concept descriptions and concept schemas, the
kind-to-concept mapping, and the `sourceCommit` deferral to PK1-P8.
