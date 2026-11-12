# PK1-P8 — artifact-based verification (WP8-02)

Run by the integration owner's session on 2026-11-12 in the development
container. Rows: PK-REL-002 (mechanism), PK-CLI-016, -018, -045 (the
Linux arm64 part of each), the artifact half of PK-CLI-017. Handover
for the other targets: [`host-handover.md`](host-handover.md).

Bottom line:

1. The release build passed all 22 gates on a clean tree at
   `5763ed60`; two builds were byte-identical.
2. The complete acceptance suite passed against the installed wheel
   with the extra `server` on CPython 3.12.11, 3.13.5, and 3.14.10:
   3 × 1827 passed, no failure, no skip, no rerun.
3. The base installation passed 1587 tests on CPython 3.12.11 (the
   suite without `tests/acceptance/access`) and reports
   `cli.server-extra-missing` for `mcp serve --http`.
4. There is no failure to classify.
5. Limits: one platform (Linux arm64); a development version
   (`1.0.0b1.dev0`), not the final beta artifacts; the tests need the
   `openssl` program beside Git; nothing is signed.

## 1. Build

```sh
cd <worktree of feat/pk1-p8-beta at 5763ed60, clean>
uv run python -m tools.release.build
```

| Fact | Value |
|---|---|
| Commit | `5763ed605c89315ec4826098af419fbe2413d9b3` |
| Tree | `0acf0331d3c75ae131d1a29c8c8069e19880756f` |
| Version | `1.0.0b1.dev0`; `processkit version` reports `release: 1.0.0-beta.1.dev.0` |
| Started, finished | 2026-11-12T14:02:48Z, 14:03:07Z (20 s, warm package cache) |
| Result | `passed`; 22 gates, all `pass` |
| Evidence directory (ignored by Git) | `dist/release-evidence/1.0.0b1.dev0/5763ed605c89315ec4826098af419fbe2413d9b3/` in the worktree |
| Toolchain | `uv` 0.7.22, Git 2.47.3, CPython 3.12.11 with OpenSSL 3.0.16, `hatchling` 1.33.0 |
| Scans | advisories: 12 runtime and 6 build packages, no finding; static analysis: 0 high, 2 medium (both reviewed, B108), 52 low; secret scan: no finding |
| Signatures | none (`signatures.present: false`) |

| File | Bytes | SHA-256 |
|---|---|---|
| `processkit-1.0.0b1.dev0-py3-none-any.whl` | 503875 | `af08954ef30612d994a234acf559c4a38d691e34f3b2ae80b6002cf302b97660` |
| `processkit-1.0.0b1.dev0.tar.gz` | 418359 | `d653b6a26b28c979103ef2ba8f1346d6d8904fc00202727e74d622288d35a2f2` |
| `processkit-1.0.0b1.dev0.cdx.json` | 131578 | `0bb0d5425914ab5f70aa7d8d0396d50a1b6ae9b45dba8b57e5a4bfd12efc1297` |
| `requirements-base.txt` | 13174 | `4ebc7c643a90b71a1bd7d7d5b9d123dac8f7d95477296a895009eb78b0409371` |
| `requirements-server.txt` | 24860 | `0ccc2b17e9f5e074102926c1e8a733c908886a0a7bc2e0766851aafdeb028bf9` |
| `SHA256SUMS` | 481 | `f0448522e2ce697c3d5e7570aabb9d639edceba9a6b9ea1e1f5fc7a9672d8f58` |
| `build-record.json` | 17418 | `e2d6ec9a78424c84f0834dc4a4a3d9769b4ce8a22571133247b18dd429814ba7` |

The tested candidate is `5763ed60`. Later commits of this branch
(refreshed on 2026-11-12 after verification round 1, finding V1-13;
the earlier text said "`release-notes/`, `CHANGELOG.md`, and
`dev-notes/` only", which became false with `a098a2d0`):

| Commit | What changed | In an artifact |
|---|---|---|
| `c674e4a7` | `CHANGELOG.md`, `release-notes/` (2 files) | `CHANGELOG.md` is a member of the source distribution |
| `7bd0e563`, `c147aa87`, `b4d61ef4` | `dev-notes/` | no |
| `a098a2d0` | `tools/perf/` (`corpus.py`, `mcp_smoke.py`, `server_smoke.py`, `stages.py`, `stats.py`), `tests/unit/perf/` (4 files) | no |
| `70901cc1` | `tools/perf/server_smoke.py`, `tests/unit/perf/test_server_load.py` | no |
| Records corrections after verification round 1 (`add69fb5` and the commits that follow it on the branch) | `dev-notes/`, `docs/guide/`, `release-notes/`, `tools/gen/pages/shared-server-security.md` with its generated page `docs/reference/shared-server-security.md`, and the `devNote` lines of `roadmap.yaml` | no |

`git log --stat 5763ed60..HEAD -- src tools pyproject.toml uv.lock`
lists exactly `a098a2d0` and `70901cc1` (`tools/perf/`) and `add69fb5`
(the generator page). `src/`, `pyproject.toml`, `uv.lock`, and
`tools/release/` are unchanged since `5763ed60` on this branch, so the
package content of a build of the branch tip equals that of the tested
candidate except for the stamp, which holds the commit, and
`CHANGELOG.md` in the source distribution. The digests therefore
differ, and such a build is another candidate.

**The artifact runs of this record must be repeated on the final
candidate.** The corrections of the implementation track for
verification findings V1-01 and V1-06 to V1-09 change `src/` and
`tools/release/` on another branch; once they are merged, the evidence
of this record no longer covers the product code. The final candidate
is the commit that the second verification round accepts; it needs the
release build and the four acceptance runs and two unit runs of
section 2 again, and its numbers replace the ones here. The release
commit, which sets the final version, needs them once more (OD-88).

## 2. Runs

Host of every run: Debian GNU/Linux 13.7 (trixie), glibc 2.41,
container kernel Linux 7.2.12 (OrbStack), aarch64, 8 CPUs, 10 GiB RAM,
overlay filesystem (case-sensitive). Git 2.47.3. `openssl` program
3.5.7. The runs ran one after another; nothing else ran beside them.

### Acceptance suite against the installed wheel

| Run | Install | Interpreter | OpenSSL of the interpreter | Passed | Failed | Errors | Skipped | Duration | Start (UTC) |
|---|---|---|---|---|---|---|---|---|---|
| `server-3.12` | `processkit[server]` | CPython 3.12.11 (`uv`-managed) | 3.0.16 11 Feb 2025 | 1827 | 0 | 0 | 0 | 1062 s (17 min 42 s) | 14:09:18 |
| `server-3.13` | `processkit[server]` | CPython 3.13.5 (Debian system) | 3.5.7 9 Jun 2026 | 1827 | 0 | 0 | 0 | 1029 s (17 min 09 s) | 14:27:00 |
| `server-3.14` | `processkit[server]` | CPython 3.14.10 (final; standalone build, passed by path) | 3.5.9 29 Sep 2026 | 1827 | 0 | 0 | 0 | 1050 s (17 min 30 s) | 14:44:10 |
| `base-3.12` | `processkit` (no extra) | CPython 3.12.11 | 3.0.16 11 Feb 2025 | 1587 | 0 | 0 | 0 | 825 s (13 min 45 s) | 15:01:41 |

`base-3.12` excludes only `tests/acceptance/access` (240 tests, the
shared server). Failures: none. Reruns: none. Each run was started
once.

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

### Unit suite from the source tree (not artifact evidence)

| Run | Interpreter | OpenSSL | Passed | Skipped | Deselected (`slow`) | Duration |
|---|---|---|---|---|---|---|
| `unit-3.13` | CPython 3.13.5 | 3.5.7 | 1674 | 0 | 10 | 159 s |
| `unit-3.14` | CPython 3.14.10 | 3.5.9 | 1674 | 0 | 10 | 161 s |

On CPython 3.12 the suite has 1673 passed and 1 skipped
(`tests/unit/server/test_tls.py`, "needs Python 3.13"). On 3.13 and
3.14 that test runs and passes; nothing is skipped. Both runs print 9
deprecation warnings from test code (`ssl.TLSVersion.TLSv1_1`, a
`cryptography` call).

## 3. How the runs were isolated (plan review finding 9)

| Property | How | Evidence |
|---|---|---|
| The tested versions are the locked ones | The helper installs the wheel by path and digest with `--require-hashes` and `requirements-server.txt` as constraints | `artifact-envs.json`: `cryptography` 50.0.2, `h11` 0.16.0, `pyjwt` 2.15.1, `jsonschema` 4.26.0, `pyyaml` 6.0.3, `attrs` 26.1.0, `referencing` 0.37.0, `rpds-py` 2026.9.1, `jsonschema-specifications` 2025.9.1, `cffi` 2.1.1, `pycparser` 3.12, `typing-extensions` 4.16.0 (3.12 only) |
| Base and `server` are both installed | Six environments: three versions, two variants; the server modules are present exactly in `server` | helper output, `artifact-envs.json` |
| `processkit` resolves into the environment | The helper's probe, run from an empty directory | `module` in `artifact-envs.json` is below each environment's `site-packages`; `sourceCommit` is `5763ed60…` in all six |
| The runner cannot import `processkit` | One runner environment per version with `pytest` 9.2.0, `jsonschema` 4.26.0, `pyyaml` 6.0.3 and their dependencies only (versions of `uv.lock`) | `python -c "import processkit"` in the runner, same environment and directory as the run: `ModuleNotFoundError`. A collection of the suite needed no further package; the helpers needed none at run time |
| No source tree on the path | `pytest` started by its absolute path (not `python -m pytest`), working directory an empty scratch directory outside the worktree; the tests are named by absolute path | `run.sh` |
| `PYTHONPATH` and `VIRTUAL_ENV` unset | `env -i`: the environment holds only `HOME`, `LANG`, `LC_ALL`, `PATH`, `PROCESSKIT_TEST_CMD` | `run.sh` |
| Minimal `PATH` | One directory with two links: `git` and `openssl` | first attempt with Git only failed at the first shared-server fixture: `FileNotFoundError: [Errno 2] No such file or directory: 'openssl'` |

`openssl` is the only system tool beside Git that the suite needed.
The fixtures of `tests/acceptance/access` call it to make certificates;
it is a need of the tests. The helper's smoke of the installed program
(`version`, `init`, `validate`) runs with Git alone. Whether the
product itself ever calls the program was not examined here.

The repository's `pyproject.toml` still configures `pytest` (root
directory, markers, `-m 'not slow'`), because the tests are read from
the worktree. Tests are not part of the source distribution (OD-84).

Before the four recorded runs, two probes ran and are not evidence:
the collection (1827 tests), and a run of the access and inheritance
directories that was stopped by its time limit after 280 s without a
failure, to find missing tools.

## 4. Commands

`A` is the scratch directory of section 5, `SRC` the worktree, `E` the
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
```

The four acceptance runs and the two unit runs were started by one
script (`all.sh`) in this order, each after the end of the one before.

## 5. Logs and records (scratch, not in the repository)

Directory `A`:
`/tmp/claude-1000/-workspace/14787579-6889-4ce9-b1f4-35e1fe11af39/scratchpad/p8av`.
It is session storage and may not outlive the session; the numbers
above are the record.

| Path below `A` | Content |
|---|---|
| `build.log` | output of the release build |
| `evidence-copy/` | copy of the evidence directory |
| `artifact-env.log`, `envs/artifact-envs.json` | helper output and its record of the six environments |
| `run.sh`, `all.sh`, `all.log` | the runner script, the sequence, start and end times with exit codes |
| `logs/server-3.12.log`, `.xml` and the same for `server-3.13`, `server-3.14`, `base-3.12` | `pytest` output and JUnit XML |
| `logs/unit-3.13.log`, `logs/unit-3.14.log` | unit runs |
| `logs/extra-missing-3.12.txt`, `-3.13`, `-3.14` | the diagnostic of the base installation |
| `summary.json` | counts taken from the JUnit files |
| `handover.json`, `handover.py` | the handover document and its schema check |

## 6. What this does and does not show

| Row | After this run |
|---|---|
| PK-REL-002 | The mechanism is shown on Linux arm64 for a development candidate. The release candidates and the seven release journeys on every target are PK1-P9 |
| PK-CLI-045 | CPython 3.12, 3.13, 3.14 shown on Linux arm64 only |
| PK-CLI-016, PK-CLI-018 | Linux arm64 only. x86_64 Linux and macOS: not run (host, WP8-10) |
| PK-CLI-017, artifact half | The installed program ran the whole suite with a `PATH` of Git and `openssl`, without a shell profile, with an empty home directory per run. A read-only home directory was not tried here |
| PK-CLI-046, PK-CLI-047 | The draft notes list exactly the four rows of section 2 and state that Windows is not a target |
| PK-SEC-010, PK-SEC-030 | Not satisfied. Nothing is signed |

Not done from the plan's WP8-02: `tools/release/verify.py` and
`matrix-record.json` do not exist (this record and `summary.json` hold
the facts instead); the first-use sequence with a read-only home
directory; rebuilding the wheel from the source distribution outside
the build (the build itself builds the wheel from the source
distribution, twice); `tools/release/notes_check.py`.
