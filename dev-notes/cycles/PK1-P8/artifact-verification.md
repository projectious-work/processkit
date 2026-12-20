# PK1-P8 — artifact-based verification (WP8-02)

Run by the integration owner's session on 2026-11-13 in the
development container. Rows: PK-REL-002 (mechanism), PK-CLI-016, -018,
-045 (the Linux arm64 part of each), the artifact half of PK-CLI-017.
Handover for the other targets: [`host-handover.md`](host-handover.md).

**This record describes the candidate `75e761a1`.** It is the commit
that the records of this cycle describe: it holds the corrections
after PK1-P8 verification round 2 (V2-01, V2-02, V2-03, OD-100; merged
with `9b453f70`; `implementation-log.md` section 11) and the records
brought to that state, among them the six matrix corrections of round
2. Round 2 judged `ef6b43a4`; no verifier has seen `75e761a1`, and no
verification round is left in PK1-P8. The runs at `ef6b43a4`,
`d25f0450`, and `5763ed60` are replaced by the numbers here (section 8
keeps their summary).

Bottom line:

1. The release build passed all 23 gates on a clean tree at
   `75e761a1`; two builds were byte-identical.
2. The complete acceptance suite passed against the installed wheel
   with the extra `server` on CPython 3.12.11, 3.13.5, and 3.14.10:
   3 × 1827 passed, no failure, no skip, no rerun.
3. The base installation passed 1587 tests on CPython 3.12.11 (the
   suite without `tests/acceptance/access`) and reports
   `cli.server-extra-missing` for `mcp serve --http` on all three
   versions.
4. The unit suite from source passed on all three versions: 1772
   passed and 1 skipped on 3.12.11 (the test that needs 3.13), 1773
   passed on 3.13.5 and on 3.14.10. The slow unit tests passed on
   3.12.11 (87).
5. A first use with a read-only home directory passed on all three
   versions.
6. **There is no failure to classify.** No run was paused: for every
   run the wall-clock span equals the duration `pytest` measured, to
   within two seconds, so none was repeated.
7. Limits: one platform (Linux arm64); a development version
   (`1.0.0b1.dev0`), not the final beta artifacts; the tests need the
   `openssl` program beside Git; nothing is signed. These runs are not
   a verification of the corrections after round 2: they show that the
   suites pass, not that the remaining window of OD-99 is acceptable.

## 1. Build

```sh
cd <worktree of feat/pk1-p8-beta at 75e761a1, clean>
uv run python -m tools.release.build
```

| Fact | Value |
|---|---|
| Commit | `75e761a119ce0a6137fc55e40849a6baa0c66f1a` |
| Tree | `14704f2387f0abe1a3252afae7b23dd04ae7b9c8` |
| Version | `1.0.0b1.dev0`; `processkit version` reports `release: 1.0.0-beta.1.dev.0` |
| Started, finished | 2026-11-13T13:57:06Z, 13:57:27Z (21 s, warm package cache) |
| Result | `passed`; 23 gates, all `pass` |
| `spec-freeze` | 9 frozen versions, 100 files; every version equals the tree of its tag `spec/<slug>/v1`; all nine tags point at `ee2efce4` |
| `locked-digests` | 459 files of `uv.lock` and 635 digests of the two hashed requirement files compared with `https://pypi.org/simple`, each requirement digest against a file of its pinned version (V2-03); no difference |
| Evidence directory (ignored by Git) | `dist/release-evidence/1.0.0b1.dev0/75e761a119ce0a6137fc55e40849a6baa0c66f1a/` in the worktree |
| Toolchain | `uv` 0.7.22, Git 2.47.3, CPython 3.12.11 with OpenSSL 3.0.16, `hatchling` 1.33.0 |
| Scans | advisories: 12 runtime and 6 build packages, no finding; static analysis: 0 high, 2 medium (both reviewed, B108), 51 low (23 286 lines); secret scan: no finding |
| Signatures | none (`signatures.present: false`) |

| File | Bytes | SHA-256 |
|---|---|---|
| `processkit-1.0.0b1.dev0-py3-none-any.whl` | 510896 | `42a445f0c7e716d26cece0b4124f798749ba81ec5c0315aaf24627c0d864de6c` |
| `processkit-1.0.0b1.dev0.tar.gz` | 426358 | `441fc65aa946db4058bc33b95334c00f6893d9d4781420a72f25ead2032d694e` |
| `processkit-1.0.0b1.dev0.cdx.json` | 131578 | `8c0b50e8f20a54ac93420477e0f23c13077e6503750e812de0ecb72d287ee57b` |
| `requirements-base.txt` | 13174 | `4ebc7c643a90b71a1bd7d7d5b9d123dac8f7d95477296a895009eb78b0409371` |
| `requirements-server.txt` | 24860 | `0ccc2b17e9f5e074102926c1e8a733c908886a0a7bc2e0766851aafdeb028bf9` |
| `SHA256SUMS` | 481 | `e29f142fa371be2af70bee5cfcebcaf24eb5c485446cc5ba07cde4db6e967943` |
| `build-record.json` | 20422 | `610ab2ebbe685ce636605679813d8df9371fa881b51349aefe12aa54d3c31327` |

These are digests of a development version. They are not release
digests: the release commit sets the final version and is built again
(OD-88).

**The commit that holds this record changes records only.** It follows
`75e761a1` and changes exactly four files:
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

| Run | Install | Interpreter | OpenSSL of the interpreter | Passed | Failed | Errors | Skipped | Duration (`pytest`) | Wall clock (UTC) |
|---|---|---|---|---|---|---|---|---|---|
| `server-3.12` | `processkit[server]` | CPython 3.12.11 (`uv`-managed) | 3.0.16 11 Feb 2025 | 1827 | 0 | 0 | 0 | 1030 s (17 min 10 s) | 13:57:35 to 14:14:45 |
| `server-3.13` | `processkit[server]` | CPython 3.13.5 (Debian system) | 3.5.7 9 Jun 2026 | 1827 | 0 | 0 | 0 | 1001 s (16 min 41 s) | 14:14:45 to 14:31:26 |
| `server-3.14` | `processkit[server]` | CPython 3.14.10 (final; standalone build, passed by path) | 3.5.9 29 Sep 2026 | 1827 | 0 | 0 | 0 | 1020 s (17 min 0 s) | 14:31:26 to 14:48:27 |
| `base-3.12` | `processkit` (no extra) | CPython 3.12.11 | 3.0.16 11 Feb 2025 | 1587 | 0 | 0 | 0 | 792 s (13 min 12 s) | 14:48:27 to 15:01:39 |

`base-3.12` excludes only `tests/acceptance/access` (240 tests, the
shared server). Failures: none. Reruns: none. Each run was started
once and was not paused (the two durations agree).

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
`git` and `openssl`, home directory with mode 0555: `version`, `init
--yes`, `create standard ro-check --yes`, `validate`, and one stdio
session (`initialize`, `tools/list`) all ended with exit code 0, and
the home directory stayed empty, on CPython 3.12.11 (base install),
3.13.5 and 3.14.10 (base and `server` each). Run after the timed runs,
once per combination.

### Unit suite from the source tree (not artifact evidence)

| Run | Interpreter | OpenSSL | Passed | Failed | Skipped | Deselected | Duration |
|---|---|---|---|---|---|---|---|
| `unit-3.12` | CPython 3.12.11 | 3.0.16 | 1772 | 0 | 1 | 87 (`slow`) | 200 s |
| `unit-3.13` | CPython 3.13.5 | 3.5.7 | 1773 | 0 | 0 | 87 (`slow`) | 191 s |
| `unit-3.14` | CPython 3.14.10 | 3.5.9 | 1773 | 0 | 0 | 87 (`slow`) | 192 s |
| `slow-3.12` | CPython 3.12.11 | 3.0.16 | 87 | 0 | 0 | 1773 (not `slow`) | 550 s |

The skipped test on 3.12 is `tests/unit/server/test_tls.py:287`, "needs
Python 3.13 (R-03)"; it runs and passes on 3.13 and 3.14. The read-race
tests of the V2-01 correction (`tests/unit/cli/test_read_race.py`, the
`test_v201_*` tests of `tests/unit/adapters/test_adapters.py`) ran in
these runs; the slow ones on 3.12 only. The runs print 8 (3.12) and 9
(3.13, 3.14) deprecation warnings from test code. The intermittent
failures of `tests/unit/server/test_serve_process.py` and
`test_serve_modes.py` (OD-97) did not occur.

## 3. Failures

None. Every run of section 2 ended with exit code 0 and no failed,
errored, or skipped test except the one skip of 3.12 named above.

Not covered by these runs: the remaining window of repository reads
that `implementation-log.md` section 11 states (checks before a read
and the serving stamps go by path; a link redirected inside its
boundary; the root opened by path; Git's own reads; OD-99). No test of
these runs provokes it.

## 4. How the runs were isolated (plan review finding 9)

| Property | How | Evidence |
|---|---|---|
| The tested versions are the locked ones | The helper installs the wheel by path and digest with `--require-hashes` and `requirements-server.txt` as constraints | `artifact-envs.json`: `cryptography` 50.0.2, `h11` 0.16.0, `pyjwt` 2.15.1, `jsonschema` 4.26.0, `pyyaml` 6.0.3, `attrs` 26.1.0, `referencing` 0.37.0, `rpds-py` 2026.9.1, `jsonschema-specifications` 2025.9.1, `cffi` 2.1.1, `pycparser` 3.12, `typing-extensions` 4.16.0 (3.12 only) |
| Base and `server` are both installed | Six environments: three versions, two variants; the server modules are present exactly in `server` | helper output, `artifact-envs.json` |
| `processkit` resolves into the environment | The helper's probe, run from an empty directory | `module` in `artifact-envs.json` is below each environment's `site-packages`; `sourceCommit` is `75e761a1…` in all six |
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

No probe ran before the recorded runs at `75e761a1`. The need for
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
the one before. No run needed a repetition.

## 6. Logs and records (scratch, not in the repository)

Directory `A`:
`/tmp/claude-1000/-workspace/14787579-6889-4ce9-b1f4-35e1fe11af39/scratchpad/p8av4`.
It is session storage and may not outlive the session; the numbers
above are the record.

| Path below `A` | Content |
|---|---|
| `build.log` | output of the release build |
| `evidence-copy/` | copy of the evidence directory |
| `artifact-env.log`, `envs/artifact-envs.json` | helper output and its record of the six environments |
| `run.sh`, `all.sh`, `all.log` | the runner script, the sequence, start and end times with exit codes |
| `logs/server-3.12.log`, `.xml` and the same for `server-3.13`, `server-3.14`, `base-3.12` | `pytest` output and JUnit XML |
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

At `ef6b43a4` (tree `beb8a733`, 2026-11-13, before the corrections
after verification round 2; round 2 re-read these logs): build with
23 gates passed; `server` runs on CPython 3.12.11, 3.13.5, 3.14.10
with 1827 passed each (1039 s, 1007 s, 1013 s); `base-3.12` 1587
passed in an uninterrupted rerun (787 s; a first run was paused by
the host); unit suite from source 1745 passed and 1 skipped on 3.12,
1746 passed on 3.13 and 3.14; slow unit tests 60 passed on 3.12; the
read-only home run passed on all three versions. Logs: the scratch
directory `p8av3`.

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
