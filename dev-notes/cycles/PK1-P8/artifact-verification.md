# PK1-P8 — artifact-based verification (WP8-02)

Run by the integration owner's session on 2026-11-12 and 2026-11-13 in
the development container. Rows: PK-REL-002 (mechanism), PK-CLI-016,
-018, -045 (the Linux arm64 part of each), the artifact half of
PK-CLI-017. Handover for the other targets:
[`host-handover.md`](host-handover.md).

**This record describes the candidate `d25f0450`.** It is the commit
that the records of this cycle describe: it holds the corrections of
the implementation track for the verification findings V1-01 and V1-06
to V1-09 (merged with `0c77171a`) and the records brought to that
state. The earlier runs at `5763ed60` are replaced by the numbers here
(section 8 keeps their summary). No verifier has seen `d25f0450`.

Bottom line:

1. The release build passed all 23 gates on a clean tree at
   `d25f0450`, among them the new gate `locked-digests` and the
   reworded `spec-freeze`; two builds were byte-identical.
2. The complete acceptance suite passed against the installed wheel
   with the extra `server` on CPython 3.12.11, 3.13.5, and 3.14.10:
   3 × 1827 passed, no failure, no skip, no rerun.
3. The base installation passed 1587 tests on CPython 3.12.11 (the
   suite without `tests/acceptance/access`) and reports
   `cli.server-extra-missing` for `mcp serve --http`.
4. **One failure, in the unit suite from source on CPython 3.13 and
   3.14**, the same test on both, a test of the correction of V1-06
   (`real_path`). Classified as product (section 3). It was not
   corrected. On CPython 3.12 the test passes.
5. The slow unit tests passed on CPython 3.12: 60 passed.
6. Limits: one platform (Linux arm64); a development version
   (`1.0.0b1.dev0`), not the final beta artifacts; the tests need the
   `openssl` program beside Git; nothing is signed.

## 1. Build

```sh
cd <worktree of feat/pk1-p8-beta at d25f0450, clean>
uv run python -m tools.release.build
```

| Fact | Value |
|---|---|
| Commit | `d25f04501bbe4335af66e72fcd4535fff3bd24f2` |
| Tree | `1c0c3f9af8ba36d853e55c4b0bd6a65135df3c81` |
| Version | `1.0.0b1.dev0`; `processkit version` reports `release: 1.0.0-beta.1.dev.0` |
| Started, finished | 2026-11-12T20:04:22Z, 20:04:43Z (22 s, warm package cache) |
| Result | `passed`; 23 gates, all `pass` |
| `spec-freeze` | 9 frozen versions, 100 files; every version equals the tree of its tag `spec/<slug>/v1`; all nine tags point at `ee2efce4` |
| `locked-digests` | 459 files of `uv.lock` and 635 digests of the two hashed requirement files compared with `https://pypi.org/simple`; no difference |
| Evidence directory (ignored by Git) | `dist/release-evidence/1.0.0b1.dev0/d25f04501bbe4335af66e72fcd4535fff3bd24f2/` in the worktree |
| Toolchain | `uv` 0.7.22, Git 2.47.3, CPython 3.12.11 with OpenSSL 3.0.16, `hatchling` 1.33.0 |
| Scans | advisories: 12 runtime and 6 build packages, no finding; static analysis: 0 high, 2 medium (both reviewed, B108), 51 low (22 962 lines); secret scan: no finding |
| Signatures | none (`signatures.present: false`) |

| File | Bytes | SHA-256 |
|---|---|---|
| `processkit-1.0.0b1.dev0-py3-none-any.whl` | 507371 | `6aa45ec1135cee4457f3e2c9347d98862d18bd907f9571c76e5653d80a7c5c7d` |
| `processkit-1.0.0b1.dev0.tar.gz` | 422746 | `2049fe09447dcb7a60200e7ce782f9a8412257a64c78c62cd45f283dd2300d85` |
| `processkit-1.0.0b1.dev0.cdx.json` | 131578 | `6bced3d8c3f016a1cec37cde7c06e44744a655e8c192a6d8feec8f165810bd03` |
| `requirements-base.txt` | 13174 | `4ebc7c643a90b71a1bd7d7d5b9d123dac8f7d95477296a895009eb78b0409371` |
| `requirements-server.txt` | 24860 | `0ccc2b17e9f5e074102926c1e8a733c908886a0a7bc2e0766851aafdeb028bf9` |
| `SHA256SUMS` | 481 | `0c695e4bf050fdb8ca60cadddbdf1c1434cd2db7ea6be1f4bcbec9c76fca989d` |
| `build-record.json` | 20422 | `ca40ea42516c39efd4697a87cd8abb03878be252acb0672aa933d67b07168f2e` |

These are digests of a development version. They are not release
digests: the release commit sets the final version and is built again
(OD-88).

**The commit that holds this record changes records only.** It follows
`d25f0450` and changes exactly four files:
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
| `server-3.12` | `processkit[server]` | CPython 3.12.11 (`uv`-managed) | 3.0.16 11 Feb 2025 | 1827 | 0 | 0 | 0 | 1045 s (17 min 25 s) | 2026-11-12 20:05:29 |
| `server-3.13` | `processkit[server]` | CPython 3.13.5 (Debian system) | 3.5.7 9 Jun 2026 | 1827 | 0 | 0 | 0 | 1004 s (16 min 44 s) | 20:22:55 |
| `server-3.14` | `processkit[server]` | CPython 3.14.10 (final; standalone build, passed by path) | 3.5.9 29 Sep 2026 | 1827 | 0 | 0 | 0 | 1073 s (17 min 53 s) | 20:39:39 |
| `base-3.12` | `processkit` (no extra) | CPython 3.12.11 | 3.0.16 11 Feb 2025 | 1587 | 0 | 0 | 0 | 983 s (16 min 22 s) | 20:57:33 |

`base-3.12` excludes only `tests/acceptance/access` (240 tests, the
shared server). Failures: none. Reruns: none. Each run was started
once.

One irregularity of `base-3.12`: its wall-clock end is 2026-11-13
09:42:28, while `pytest` reports 983 s. The machine was suspended
during that run and resumed the next morning. The run passed; it was
not repeated. The three `server` runs ended before that.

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

First use with a read-only home directory (PK-CLI-017), base
installation on CPython 3.12.11, `PATH` of `git` and `openssl`, home
directory with mode 0555 (a write into it fails with "Permission
denied"): `version`, `init --yes`, `create standard ro-check --yes`,
`validate`, and one stdio session (`initialize`, `tools/list`) all
ended with exit code 0; the home directory stayed empty. Run once, on
this version only.

### Unit suite from the source tree (not artifact evidence)

| Run | Interpreter | OpenSSL | Passed | Failed | Skipped | Deselected | Duration |
|---|---|---|---|---|---|---|---|
| `unit-3.13` | CPython 3.13.5 | 3.5.7 | 1735 | 1 | 0 | 60 (`slow`) | 189 s |
| `unit-3.14` | CPython 3.14.10 | 3.5.9 | 1735 | 1 | 0 | 60 (`slow`) | 186 s |
| `slow-3.12` | CPython 3.12.11 | 3.0.16 | 60 | 0 | 0 | 1736 (not `slow`) | 454 s |

On CPython 3.12 the default suite has 1735 passed and 1 skipped
(`tests/unit/server/test_tls.py`, "needs Python 3.13"; the number is
the integration owner's from the merged tip, not rerun here). On 3.13
and 3.14 that test runs and passes; nothing is skipped; one other test
fails (section 3). Both runs print 9 deprecation warnings from test
code. The intermittent failures of
`tests/unit/server/test_serve_process.py` and `test_serve_modes.py`
(OD-97) did not occur in these three runs.

## 3. Failures

One failure, identical on CPython 3.13.5 and 3.14.10, deterministic
(reproduced outside `pytest` with a ten-line script), not corrected.

| Fact | Value |
|---|---|
| Test | `tests/unit/adapters/test_adapters.py::test_v106_real_path_survives_a_component_that_changes` (requirements PK-CLI-027, PK-SEC-004; added with the correction of V1-06, `71313b43`) |
| First assertion line | `E       AssertionError: assert '/tmp/pytest-...es_a0/context' == '/'` (line 70 of the test: `assert FS.real_path(str(link)) == "/"`) |
| Runs | fails in `unit-3.13` and `unit-3.14`; passes on CPython 3.12 |
| Classification | **product**, not environment |

Cause. `LocalFileSystem.real_path` (`src/processkit/adapters/`
`fs_local.py`) calls `os.path.realpath(path)` and relies on an
exception when a link cannot be read: it then resolves again, and
after eight attempts returns `/`, "which lies inside no repository".
With a link whose `os.readlink` raises `FileNotFoundError`:

| Interpreter | `os.path.realpath(link)` (not strict) |
|---|---|
| CPython 3.12.11 | raises `FileNotFoundError` |
| CPython 3.13.5 | returns the path of the link, unresolved |
| CPython 3.14.10 | returns the path of the link, unresolved |

So on CPython 3.13 and 3.14 the function never retries and never
returns `/` for this case. It returns a path that still contains the
link, as if it were resolved. The property that the correction of
V1-06 states ("A path that keeps changing resolves to `/`, so every
caller treats it as outside") holds on 3.12 only.

Why product and not environment: nothing of the machine is involved;
the product code depends on behaviour of the standard library that
differs between supported Python versions (PK-CLI-045 names all
three), and the test states the intended property.

Not examined, and open for verification round 2: whether a caller on
3.13 or 3.14 can be led to treat a path behind a link as inside the
repository. The writes go through directory descriptors without
following links (FU-01), which is a second barrier, and the acceptance
suite passed on both versions; neither is a proof for this case. The
race sweeps of the implementation track (`tests/unit/cli/`
`test_racing_swap.py`) ran on 3.13 and 3.14 in these runs and passed.

Consequence for the records: the row PK-CLI-027 and the row PK-SEC-004
stay "corrected, closure not independently verified"; this failure is
evidence against the closure of V1-06 on CPython 3.13 and 3.14.

## 4. How the runs were isolated (plan review finding 9)

| Property | How | Evidence |
|---|---|---|
| The tested versions are the locked ones | The helper installs the wheel by path and digest with `--require-hashes` and `requirements-server.txt` as constraints | `artifact-envs.json`: `cryptography` 50.0.2, `h11` 0.16.0, `pyjwt` 2.15.1, `jsonschema` 4.26.0, `pyyaml` 6.0.3, `attrs` 26.1.0, `referencing` 0.37.0, `rpds-py` 2026.9.1, `jsonschema-specifications` 2025.9.1, `cffi` 2.1.1, `pycparser` 3.12, `typing-extensions` 4.16.0 (3.12 only) |
| Base and `server` are both installed | Six environments: three versions, two variants; the server modules are present exactly in `server` | helper output, `artifact-envs.json` |
| `processkit` resolves into the environment | The helper's probe, run from an empty directory | `module` in `artifact-envs.json` is below each environment's `site-packages`; `sourceCommit` is `d25f0450…` in all six |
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

No probe ran before the four recorded runs at `d25f0450`. The need for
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

# unit suite from source, V in 3.13, 3.14 (path)
cd "$SRC"
env -u PYTHONPATH -u VIRTUAL_ENV UV_PROJECT_ENVIRONMENT="$A/unit-$V" \
    uv run --frozen --python "$V" pytest -q -rs -p no:cacheprovider

# slow unit tests, CPython 3.12 (the environment of the worktree)
env -u PYTHONPATH -u VIRTUAL_ENV \
    uv run --frozen pytest -q -m slow tests/unit -p no:cacheprovider
```

The four acceptance runs, the two unit runs, and the slow run were
started by one script (`all.sh`) in this order, each after the end of
the one before.

## 6. Logs and records (scratch, not in the repository)

Directory `A`:
`/tmp/claude-1000/-workspace/14787579-6889-4ce9-b1f4-35e1fe11af39/scratchpad/p8av2`.
It is session storage and may not outlive the session; the numbers
above are the record.

| Path below `A` | Content |
|---|---|
| `build.log` | output of the release build |
| `evidence-copy/` | copy of the evidence directory |
| `artifact-env.log`, `envs/artifact-envs.json` | helper output and its record of the six environments |
| `run.sh`, `all.sh`, `all.log` | the runner script, the sequence, start and end times with exit codes |
| `logs/server-3.12.log`, `.xml` and the same for `server-3.13`, `server-3.14`, `base-3.12` | `pytest` output and JUnit XML |
| `logs/unit-3.13.log`, `logs/unit-3.14.log`, `logs/slow-3.12.log` | unit runs |
| `logs/readonly-home.txt` | the first-use run with a read-only home directory |
| `logs/extra-missing-3.12.txt`, `-3.13`, `-3.14` | the diagnostic of the base installation |
| `summary.json` | counts taken from the JUnit files |
| `handover.json` | the handover document; `handover.py` of the earlier directory `p8av` made and checked it |

## 7. What this does and does not show

| Row | After this run |
|---|---|
| PK-REL-002 | The mechanism is shown on Linux arm64 for a development candidate. The release candidates and the seven release journeys on every target are PK1-P9 |
| PK-CLI-045 | CPython 3.12, 3.13, 3.14 shown on Linux arm64 only |
| PK-CLI-016, PK-CLI-018 | Linux arm64 only. x86_64 Linux and macOS: not run (host, WP8-10) |
| PK-CLI-017, artifact half | The installed program ran the whole suite with a `PATH` of Git and `openssl`, without a shell profile, with an empty home directory per run. A first-use run with a read-only home directory passed on CPython 3.12 (section 2) |
| PK-CLI-046, PK-CLI-047 | The draft notes list exactly the four rows of section 2 and state that Windows is not a target |
| PK-SEC-010, PK-SEC-030 | Not satisfied. Nothing is signed |

Not done from the plan's WP8-02: `tools/release/verify.py` and
`matrix-record.json` do not exist (this record and `summary.json` hold
the facts instead); the first-use sequence with a read-only home
directory on every version (it ran on 3.12 only); rebuilding the wheel
from the source distribution outside the build (the build itself builds
the wheel from the source distribution, twice);
`tools/release/notes_check.py`.

## 8. Earlier runs, replaced by this record

At `5763ed60` (tree `0acf0331`, 2026-11-12, before the corrections for
V1-01 and V1-06 to V1-09): build with 22 gates passed; `server` runs
on CPython 3.12.11, 3.13.5, 3.14.10 with 1827 passed each (1062 s,
1029 s, 1050 s); `base-3.12` 1587 passed (825 s); unit suite from
source 1674 passed on 3.13 and on 3.14, no failure. Logs: the scratch
directory `p8av` beside the one of section 6. PK1-P8 verification
round 1 re-read those logs.
