# PK1-P8 — artifact-based verification (WP8-02)

Run by the integration owner's session on 2026-11-13 in the
development container. Rows: PK-REL-002 (mechanism), PK-CLI-016, -018,
-045 (the Linux arm64 part of each), the artifact half of PK-CLI-017.
Handover for the other targets: [`host-handover.md`](host-handover.md).

**This record describes the candidate `ef6b43a4`.** It is the commit
that the records of this cycle describe: it holds the corrections of
the implementation track for the verification findings V1-01 and V1-06
to V1-09 (merged with `0c77171a`), the second correction of V1-06 for
CPython 3.13 and 3.14 (merged with `ad763eb9`; `implementation-log.md`
section 10), and the records brought to that state. The runs at
`d25f0450` and `5763ed60` are replaced by the numbers here (section 8
keeps their summary). No verifier has seen `ef6b43a4`.

Bottom line:

1. The release build passed all 23 gates on a clean tree at
   `ef6b43a4`, among them `locked-digests` and `spec-freeze` against
   the freeze tags; two builds were byte-identical.
2. The complete acceptance suite passed against the installed wheel
   with the extra `server` on CPython 3.12.11, 3.13.5, and 3.14.10:
   3 × 1827 passed, no failure, no skip, no rerun.
3. The base installation passed 1587 tests on CPython 3.12.11 (the
   suite without `tests/acceptance/access`) in an uninterrupted run,
   and reports `cli.server-extra-missing` for `mcp serve --http` on all
   three versions.
4. The unit suite from source passed on all three versions: 1745
   passed and 1 skipped on 3.12.11 (the test that needs 3.13), 1746
   passed on 3.13.5 and on 3.14.10. The slow unit tests passed on
   3.12.11 (60). The failure that the runs at `d25f0450` found on 3.13
   and 3.14 does not occur.
5. A first use with a read-only home directory passed on all three
   versions.
6. **There is no failure to classify.**
7. Limits: one platform (Linux arm64); a development version
   (`1.0.0b1.dev0`), not the final beta artifacts; the tests need the
   `openssl` program beside Git; nothing is signed. Two open points of
   the implementation track's own assessment are not corrected and are
   not tested by these runs: reads open a checked path by path (OD-99)
   and a vanishing `processkit.toml` during root selection (OD-100).

## 1. Build

```sh
cd <worktree of feat/pk1-p8-beta at ef6b43a4, clean>
uv run python -m tools.release.build
```

| Fact | Value |
|---|---|
| Commit | `ef6b43a456a0f63e5af26c2a8bb566447effdf2f` |
| Tree | `beb8a733bc5cf9874c70f2f0fb83e42a0e30d8c7` |
| Version | `1.0.0b1.dev0`; `processkit version` reports `release: 1.0.0-beta.1.dev.0` |
| Started, finished | 2026-11-13T10:28:12Z, 10:28:32Z (20 s, warm package cache) |
| Result | `passed`; 23 gates, all `pass` |
| `spec-freeze` | 9 frozen versions, 100 files; every version equals the tree of its tag `spec/<slug>/v1`; all nine tags point at `ee2efce4` |
| `locked-digests` | 459 files of `uv.lock` and 635 digests of the two hashed requirement files compared with `https://pypi.org/simple`; no difference |
| Evidence directory (ignored by Git) | `dist/release-evidence/1.0.0b1.dev0/ef6b43a456a0f63e5af26c2a8bb566447effdf2f/` in the worktree |
| Toolchain | `uv` 0.7.22, Git 2.47.3, CPython 3.12.11 with OpenSSL 3.0.16, `hatchling` 1.33.0 |
| Scans | advisories: 12 runtime and 6 build packages, no finding; static analysis: 0 high, 2 medium (both reviewed, B108), 51 low (23 029 lines); secret scan: no finding |
| Signatures | none (`signatures.present: false`) |

| File | Bytes | SHA-256 |
|---|---|---|
| `processkit-1.0.0b1.dev0-py3-none-any.whl` | 508362 | `27741fdd600045ed9617a1a09cbd0fc8aee0fb468849978dc93278a7d334a954` |
| `processkit-1.0.0b1.dev0.tar.gz` | 423642 | `69de0e0f60533e88e73ed1196eee7f9da87e4f64f79ddc08f25afda4e3508b00` |
| `processkit-1.0.0b1.dev0.cdx.json` | 131578 | `2d8a6dbf4ab25aed66578cf8076a7befc9daeecde65375b541c057385085cec6` |
| `requirements-base.txt` | 13174 | `4ebc7c643a90b71a1bd7d7d5b9d123dac8f7d95477296a895009eb78b0409371` |
| `requirements-server.txt` | 24860 | `0ccc2b17e9f5e074102926c1e8a733c908886a0a7bc2e0766851aafdeb028bf9` |
| `SHA256SUMS` | 481 | `649d656fc1c1855e5220d9aa14921e1e1011ae9aa63de92ccd908aad8a278256` |
| `build-record.json` | 20422 | `dcebbb03ca9492f2a7d8e2079f1aa40826341b1ae11a5fa06a1596ef5a25e0c8` |

These are digests of a development version. They are not release
digests: the release commit sets the final version and is built again
(OD-88).

**The commit that holds this record changes records only.** It follows
`ef6b43a4` and changes exactly four files:
`dev-notes/cycles/PK1-P8/artifact-verification.md`,
`dev-notes/cycles/PK1-P8/host-handover.md`,
`dev-notes/PK1-P8-beta-conformance.md`, and
`release-notes/v1.0.0-beta.1.md`. None of them is a member of the
wheel or of the source distribution, so the package content of a build
of that commit equals the tested one except for the stamp, which holds
the commit; its digests differ for that reason only.

## 2. Runs

Host of every run: Debian GNU/Linux 13.7 (trixie), glibc 2.41,
container kernel Linux 7.2.12 (OrbStack), aarch64, 8 CPUs, 10 GiB RAM,
overlay filesystem (case-sensitive). Git 2.47.3. `openssl` program
3.5.7. The runs ran one after another; nothing else ran beside them.

### Acceptance suite against the installed wheel

| Run | Install | Interpreter | OpenSSL of the interpreter | Passed | Failed | Errors | Skipped | Duration | Start (UTC) |
|---|---|---|---|---|---|---|---|---|---|
| `server-3.12` | `processkit[server]` | CPython 3.12.11 (`uv`-managed) | 3.0.16 11 Feb 2025 | 1827 | 0 | 0 | 0 | 1039 s (17 min 19 s) | 2026-11-13 10:28:41 |
| `server-3.13` | `processkit[server]` | CPython 3.13.5 (Debian system) | 3.5.7 9 Jun 2026 | 1827 | 0 | 0 | 0 | 1007 s (16 min 47 s) | 10:46:00 |
| `server-3.14` | `processkit[server]` | CPython 3.14.10 (final; standalone build, passed by path) | 3.5.9 29 Sep 2026 | 1827 | 0 | 0 | 0 | 1013 s (16 min 53 s) | 11:02:48 |
| `base-3.12-rerun` | `processkit` (no extra) | CPython 3.12.11 | 3.0.16 11 Feb 2025 | 1587 | 0 | 0 | 0 | 787 s (13 min 7 s) | 12:15:04 |

`base-3.12-rerun` excludes only `tests/acceptance/access` (240 tests,
the shared server). It is the run of record for the base install, and
it was uninterrupted: its wall-clock span (12:15:04 to 12:28:11, 13 min
7 s) equals the duration that `pytest` measured (13 min 6 s). For the
three `server` runs the two agree as well.

The first base run of the sequence, `base-3.12`, also passed (1587
passed, 0 failed), but it was interrupted: its wall-clock span was 38
min (11:19:41 to 11:57:41) against 13 min 33 s measured by `pytest`.
The kernel's suspend counter (`CLOCK_BOOTTIME` minus
`CLOCK_MONOTONIC`) read 0, so the guest did not suspend; the gap is
consistent with a pause of the virtual machine on the host, which that
counter cannot see. It is kept as a log and not counted. Failures in
both base runs: none. Reruns of a failing run: none.

The missing extra, in an initialized repository, on the base
installations of all three versions:

```text
$ processkit mcp serve --http --listen 127.0.0.1:8443
error: cli.server-extra-missing: The shared server needs the optional dependencies of the extra processkit[server]; the module h11 is not installed.
  fix: Install the extra: processkit[server].
exit 3
```

This is the diagnostic that `docs/guide/install.md` documents. The
code is an interim code outside the contract (OD-80).

First use with a read-only home directory (PK-CLI-017), `PATH` of
`git` and `openssl`, home directory with mode 0555 (a write into it
fails with "Permission denied"): `version`, `init --yes`, `create
standard ro-check --yes`, `validate`, and one stdio session
(`initialize`, `tools/list`) all ended with exit code 0, and the home
directory stayed empty, on CPython 3.12.11 (base install), 3.13.5 and
3.14.10 (base and `server` each). Run after the timed runs, once per
combination.

### Unit suite from the source tree (not artifact evidence)

| Run | Interpreter | OpenSSL | Passed | Failed | Skipped | Deselected | Duration |
|---|---|---|---|---|---|---|---|
| `unit-3.12` | CPython 3.12.11 | 3.0.16 | 1745 | 0 | 1 | 60 (`slow`) | 192 s |
| `unit-3.13` | CPython 3.13.5 | 3.5.7 | 1746 | 0 | 0 | 60 (`slow`) | 186 s |
| `unit-3.14` | CPython 3.14.10 | 3.5.9 | 1746 | 0 | 0 | 60 (`slow`) | 187 s |
| `slow-3.12` | CPython 3.12.11 | 3.0.16 | 60 | 0 | 0 | 1746 (not `slow`) | 453 s |

The skipped test on 3.12 is `tests/unit/server/test_tls.py:287`, "needs
Python 3.13 (R-03)"; it runs and passes on 3.13 and 3.14. The test that
failed on 3.13 and 3.14 at `d25f0450`
(`test_v106_real_path_survives_a_component_that_changes`) and the
seven tests the correction added pass on all three versions. The runs
print 8 (3.12) and 9 (3.13, 3.14) deprecation warnings from test code.
The intermittent failures of `tests/unit/server/test_serve_process.py`
and `test_serve_modes.py` (OD-97) did not occur in these runs.

## 3. Failures

None. Every run of section 2 ended with exit code 0 and no failed,
errored, or skipped test except the one skip of 3.12 named above.

What these runs do not cover, from the implementation track's own
assessment (`implementation-log.md` section 10), neither corrected:

- OD-99: a reader checks a path and then opens it by path, so a local
  writer who replaces the checked path by a link between the check and
  the open makes processkit read through it. Writes are not affected.
  No test of these runs provokes it.
- OD-100: `core/repository/root.py` reads an ancestor's
  `processkit.toml` after an existence test without handling a file
  that vanishes in between; that would end as `cli.internal-error`.
  Not provoked by any test.

## 4. How the runs were isolated (plan review finding 9)

| Property | How | Evidence |
|---|---|---|
| The tested versions are the locked ones | The helper installs the wheel by path and digest with `--require-hashes` and `requirements-server.txt` as constraints | `artifact-envs.json`: `cryptography` 50.0.2, `h11` 0.16.0, `pyjwt` 2.15.1, `jsonschema` 4.26.0, `pyyaml` 6.0.3, `attrs` 26.1.0, `referencing` 0.37.0, `rpds-py` 2026.9.1, `jsonschema-specifications` 2025.9.1, `cffi` 2.1.1, `pycparser` 3.12, `typing-extensions` 4.16.0 (3.12 only) |
| Base and `server` are both installed | Six environments: three versions, two variants; the server modules are present exactly in `server` | helper output, `artifact-envs.json` |
| `processkit` resolves into the environment | The helper's probe, run from an empty directory | `module` in `artifact-envs.json` is below each environment's `site-packages`; `sourceCommit` is `ef6b43a4…` in all six |
| The runner cannot import `processkit` | One runner environment per version with `pytest` 9.2.0, `jsonschema` 4.26.0, `pyyaml` 6.0.3 and their dependencies only (versions of `uv.lock`) | `python -c "import processkit"` in the runner, same environment and directory as the run: `ModuleNotFoundError`. A collection of the suite needed no further package; the helpers needed none at run time |
| No source tree on the path | `pytest` started by its absolute path (not `python -m pytest`), working directory an empty scratch directory outside the worktree; the tests are named by absolute path | `run.sh` |
| `PYTHONPATH` and `VIRTUAL_ENV` unset | `env -i`: the environment holds only `HOME`, `LANG`, `LC_ALL`, `PATH`, `PROCESSKIT_TEST_CMD` | `run.sh` |
| Minimal `PATH` | One directory with two links: `git` and `openssl` | at `5763ed60` a first attempt with Git only failed at the first shared-server fixture: `FileNotFoundError: [Errno 2] No such file or directory: 'openssl'` |

`openssl` is the only system tool beside Git that the suite needed.
The fixtures of `tests/acceptance/access` call it to make certificates;
it is a need of the tests. The helper's smoke of the installed program
(`version`, `init`, `validate`) runs with Git alone. Whether the
product itself ever calls the program was not examined here.

The repository's `pyproject.toml` still configures `pytest` (root
directory, markers, `-m 'not slow'`), because the tests are read from
the worktree. Tests are not part of the source distribution (OD-84).

No probe ran before the recorded runs at `ef6b43a4`. The need for
`openssl` was found at `5763ed60` by a probe that is not evidence.

## 5. Commands

`A` is the scratch directory of section 6, `SRC` the worktree, `E` the
evidence directory.

```sh
# environments (six), with a final CPython 3.14 by path
uv run python -m tools.release.artifact_env --artifacts "$E" \
    --work "$A/envs" --python 3.12 --python 3.13 \
    --python <py>/cpython-3.14.10-linux-aarch64-gnu/bin/python3.14

# runners, one per version V
uv export --frozen --no-emit-project --all-extras --no-hashes \
    -o "$A/dev-constraints.txt"
uv venv -q --python "$V" "$A/runner-$V"
uv pip install -q --python "$A/runner-$V/bin/python" \
    -c "$A/dev-constraints.txt" pytest jsonschema pyyaml

# minimal PATH
ln -s /usr/bin/git "$A/tools-path/git"
ln -s /usr/bin/openssl "$A/tools-path/openssl"

# one run (run.sh); VAR is server or base
cd "$A/cwd-$LABEL"
env -i HOME="$A/home-$LABEL" LANG=C.UTF-8 LC_ALL=C.UTF-8 \
    PATH="$A/tools-path" \
    PROCESSKIT_TEST_CMD="$A/envs/py$V-$VAR/bin/processkit" \
    "$A/runner-$V/bin/pytest" "$SRC/tests/acceptance" \
    -p no:cacheprovider -q -rfEs --junitxml="$A/logs/$LABEL.xml" \
    > "$A/logs/$LABEL.log" 2>&1
# base run: add --ignore="$SRC/tests/acceptance/access"

# unit suite from source, V in 3.12, 3.13, 3.14 (path)
cd "$SRC"
env -u PYTHONPATH -u VIRTUAL_ENV UV_PROJECT_ENVIRONMENT="$A/unit-$V" \
    uv run --frozen --python "$V" pytest -q -rs -p no:cacheprovider

# slow unit tests, CPython 3.12
env -u PYTHONPATH -u VIRTUAL_ENV UV_PROJECT_ENVIRONMENT="$A/unit-3.12" \
    uv run --frozen --python 3.12 pytest -q -m slow tests/unit \
    -p no:cacheprovider
```

The four acceptance runs, the three unit runs, and the slow run were
started by one script (`all.sh`) in this order, each after the end of
the one before. The base run was then repeated alone (`base2.sh`),
with the suspend counter read before and after it (`suspend.py`).

## 6. Logs and records (scratch, not in the repository)

Directory `A`:
`/tmp/claude-1000/-workspace/14787579-6889-4ce9-b1f4-35e1fe11af39/scratchpad/p8av3`.
It is session storage and may not outlive the session; the numbers
above are the record.

| Path below `A` | Content |
|---|---|
| `build.log` | output of the release build |
| `evidence-copy/` | copy of the evidence directory |
| `artifact-env.log`, `envs/artifact-envs.json` | helper output and its record of the six environments |
| `run.sh`, `all.sh`, `all.log` | the runner script, the sequence, start and end times with exit codes |
| `base2.sh`, `base2.log`, `suspend.py` | the uninterrupted base run with the suspend counter before and after |
| `logs/server-3.12.log`, `.xml` and the same for `server-3.13`, `server-3.14`, `base-3.12-rerun`, `base-3.12` (interrupted) | `pytest` output and JUnit XML |
| `logs/unit-3.12.log`, `logs/unit-3.13.log`, `logs/unit-3.14.log`, `logs/slow-3.12.log` | unit runs |
| `logs/readonly-home.txt` | the first-use runs with a read-only home directory |
| `logs/extra-missing-3.12.txt`, `-3.13`, `-3.14` | the diagnostic of the base installation |
| `summary.json` | counts taken from the JUnit files |
| `handover.json`, `handover.py` | the handover document and its schema check |

## 7. What this does and does not show

| Row | After this run |
|---|---|
| PK-REL-002 | The mechanism is shown on Linux arm64 for a development candidate. The release candidates and the seven release journeys on every target are PK1-P9 |
| PK-CLI-045 | CPython 3.12, 3.13, 3.14 shown on Linux arm64 only |
| PK-CLI-016, PK-CLI-018 | Linux arm64 only. x86_64 Linux and macOS: not run (host, WP8-10) |
| PK-CLI-017, artifact half | The installed program ran the whole suite with a `PATH` of Git and `openssl`, without a shell profile, with an empty home directory per run. A first-use run with a read-only home directory passed on CPython 3.12, 3.13, and 3.14 (section 2) |
| PK-CLI-046, PK-CLI-047 | The draft notes list exactly the four rows of section 2 and state that Windows is not a target |
| PK-SEC-010, PK-SEC-030 | Not satisfied. Nothing is signed |

Not done from the plan's WP8-02: `tools/release/verify.py` and
`matrix-record.json` do not exist (this record and `summary.json` hold
the facts instead); rebuilding the wheel
from the source distribution outside the build (the build itself builds
the wheel from the source distribution, twice);
`tools/release/notes_check.py`.

## 8. Earlier runs, replaced by this record

At `d25f0450` (tree `1c0c3f9a`, 2026-11-12 and 2026-11-13, with the
corrections for V1-01 and V1-06 to V1-09 but before the second
correction of V1-06): build with 23 gates passed; `server` runs on
CPython 3.12.11, 3.13.5, 3.14.10 with 1827 passed each (1045 s,
1004 s, 1073 s); `base-3.12` 1587 passed (983 s, interrupted by a
pause of the machine); unit suite from source 1735 passed and **1
failed** on 3.13 and on 3.14 (`test_v106_real_path_survives_a_`
`component_that_changes`, classified as product; corrected since by
`9f0160fd`, merged with `ad763eb9`); slow unit tests 60 passed on
3.12. Logs: the scratch directory `p8av2` beside the one of section 6.

At `5763ed60` (tree `0acf0331`, 2026-11-12, before the corrections for
V1-01 and V1-06 to V1-09): build with 22 gates passed; `server` runs
on CPython 3.12.11, 3.13.5, 3.14.10 with 1827 passed each (1062 s,
1029 s, 1050 s); `base-3.12` 1587 passed (825 s); unit suite from
source 1674 passed on 3.13 and on 3.14, no failure. Logs: the scratch
directory `p8av` beside the one of section 6. PK1-P8 verification
round 1 re-read those logs.
