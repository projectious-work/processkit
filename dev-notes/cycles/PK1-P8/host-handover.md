# PK1-P8 — host handover for the beta candidate

Producer: the integration owner's session in the development container
(restricted environment). Recipient: the human operator on the
human-controlled host, and the product owner. Standards:
`.standards/human-controlled-host-phase-execution.md`,
`.standards/host-gated-release-conformance.md`. Container evidence:
[`artifact-verification.md`](artifact-verification.md).

Bottom line:

1. This handover is fit for a **host dry run** of work package WP8-10
   (platform matrix on x86_64 Linux and macOS). It is **not** a
   publication handover: the candidate has the development version
   `1.0.0b1.dev0`, nothing is signed, and the owner decisions of
   section 6 are open.
2. The container signed, tagged, pushed, and published nothing, and
   contacted no release infrastructure.
3. processkit has no host gate program for the v1 package. The host
   steps below are commands for the operator, not an automated gate.
   Section 7 states which conformance cases of the host standard are
   therefore not met.

## 1. Candidate identity

| Fact | Value |
|---|---|
| Package | `processkit` |
| Version of the candidate | `1.0.0b1.dev0` (`processkit version`: `release: 1.0.0-beta.1.dev.0`) |
| Intended release and tag | `1.0.0-beta.1`, tag `v1.0.0-beta.1`, on the squash commit of `release/v1.0.0-beta.1`. Neither exists |
| Source repository | `https://github.com/projectious-work/processkit` |
| Source commit | `75e761a119ce0a6137fc55e40849a6baa0c66f1a` (branch `feat/pk1-p8-beta`, local and unpushed at the time of the build) |
| Source tree | `14704f2387f0abe1a3252afae7b23dd04ae7b9c8` |
| Producer | development container, Debian 13 (trixie), Linux aarch64, glibc 2.41 |
| Toolchain | `uv` 0.7.22; Git 2.47.3; build interpreter CPython 3.12.11 (OpenSSL 3.0.16); `hatchling` 1.33.0 with the pinned closure of `tools/release/build-constraints.txt`; scanners `pip-audit` 2.10.1, `bandit` 1.9.4, `detect-secrets` 1.5.0, `cyclonedx-python-lib` 11.12.0 |
| Build | `uv run python -m tools.release.build`, 2026-11-13T13:57:06Z to 13:57:27Z, result `passed`, 23 gates passed (among them `locked-digests` and `spec-freeze` against the freeze tags), two byte-identical builds |
| Bundle locator (relative to the repository root) | `dist/release-evidence/1.0.0b1.dev0/75e761a119ce0a6137fc55e40849a6baa0c66f1a/` |

The commit is not on `origin`. The host needs it by a bundle or a push
that the owner authorizes (section 3, step 1).

`75e761a1` is the candidate that the records of this cycle describe:
it holds the corrections after PK1-P8 verification round 2 (V2-01,
V2-02, V2-03, OD-100; merged with `9b453f70`) and the records brought
to that state. It replaces the earlier candidates `5763ed60`,
`d25f0450`, and `ef6b43a4`, whose handovers are void. Round 2 judged
`ef6b43a4`; the corrections since are not independently verified.

The commit that holds this file follows `75e761a1` and changes records
only: `dev-notes/cycles/PK1-P8/artifact-verification.md`,
`dev-notes/cycles/PK1-P8/host-handover.md`,
`dev-notes/PK1-P8-beta-conformance.md`, and
`release-notes/v1.0.0-beta.1.md`. None is a member of an artifact. A
build of that commit differs from the tested one by the stamp only,
and is still another candidate with other digests.

**This handover describes `75e761a1` and does not carry over.** No
verifier has seen that commit; verification round 2 may ask for
changes, and the release commit sets the final version. Each of them
needs a new build, the artifact runs of `artifact-verification.md`
again, and a new handover with its own digests. A host dry run on
`75e761a1` exercises the procedure and gives platform evidence for
this development candidate only.

Known before the hand-over, from the container runs: every run passed
(`artifact-verification.md` sections 2 and 3). Open and not tested by
any run: the remaining window of repository reads (OD-99), which on
macOS adds to the window of the `fetch` scratch directory (OD-96).

## 2. Transferred files

Every path is relative to the bundle locator. `SHA256SUMS` covers the
first five; the digest of `build-record.json` is bound here.

| Path | Bytes | SHA-256 |
|---|---|---|
| `processkit-1.0.0b1.dev0-py3-none-any.whl` | 510896 | `42a445f0c7e716d26cece0b4124f798749ba81ec5c0315aaf24627c0d864de6c` |
| `processkit-1.0.0b1.dev0.tar.gz` | 426358 | `441fc65aa946db4058bc33b95334c00f6893d9d4781420a72f25ead2032d694e` |
| `processkit-1.0.0b1.dev0.cdx.json` | 131578 | `8c0b50e8f20a54ac93420477e0f23c13077e6503750e812de0ecb72d287ee57b` |
| `requirements-base.txt` | 13174 | `4ebc7c643a90b71a1bd7d7d5b9d123dac8f7d95477296a895009eb78b0409371` |
| `requirements-server.txt` | 24860 | `0ccc2b17e9f5e074102926c1e8a733c908886a0a7bc2e0766851aafdeb028bf9` |
| `SHA256SUMS` | 481 | `e29f142fa371be2af70bee5cfcebcaf24eb5c485446cc5ba07cde4db6e967943` |
| `build-record.json` | 20422 | `610ab2ebbe685ce636605679813d8df9371fa881b51349aefe12aa54d3c31327` |

`logs/` (raw scanner and build output) travels with the directory as
evidence metadata and is not an input of any host step.

The handover document in the form of
`.standards/schemas/host-gated-release-handover-v1.schema.json`
(validated against that schema in the container with `jsonschema`
4.26.0). `release.version` is the version of the artifacts; the tag is
the intended one and does not exist:

```json
{
  "schema_version": "1.0",
  "release": {
    "version": "1.0.0b1.dev0",
    "tag": "v1.0.0-beta.1"
  },
  "source": {
    "repository": "https://github.com/projectious-work/processkit",
    "commit": "75e761a119ce0a6137fc55e40849a6baa0c66f1a"
  },
  "producer": {
    "identity": "processkit development container (Debian 13, Linux aarch64), tools.release.build, integration owner session of PK1-P8",
    "toolchain": [
      {
        "name": "uv",
        "version": "0.7.22"
      },
      {
        "name": "git",
        "version": "2.47.3"
      },
      {
        "name": "cpython",
        "version": "3.12.11"
      },
      {
        "name": "openssl",
        "version": "3.0.16"
      },
      {
        "name": "hatchling",
        "version": "1.33.0"
      },
      {
        "name": "pip-audit",
        "version": "2.10.1"
      },
      {
        "name": "bandit",
        "version": "1.9.4"
      },
      {
        "name": "detect-secrets",
        "version": "1.5.0"
      },
      {
        "name": "cyclonedx-python-lib",
        "version": "11.12.0"
      }
    ]
  },
  "artifacts": [
    {
      "path": "processkit-1.0.0b1.dev0-py3-none-any.whl",
      "sha256": "sha256:42a445f0c7e716d26cece0b4124f798749ba81ec5c0315aaf24627c0d864de6c",
      "size": 510896,
      "media_type": "application/zip"
    },
    {
      "path": "processkit-1.0.0b1.dev0.tar.gz",
      "sha256": "sha256:441fc65aa946db4058bc33b95334c00f6893d9d4781420a72f25ead2032d694e",
      "size": 426358,
      "media_type": "application/gzip"
    },
    {
      "path": "processkit-1.0.0b1.dev0.cdx.json",
      "sha256": "sha256:8c0b50e8f20a54ac93420477e0f23c13077e6503750e812de0ecb72d287ee57b",
      "size": 131578,
      "media_type": "application/json"
    },
    {
      "path": "requirements-base.txt",
      "sha256": "sha256:4ebc7c643a90b71a1bd7d7d5b9d123dac8f7d95477296a895009eb78b0409371",
      "size": 13174,
      "media_type": "text/plain"
    },
    {
      "path": "requirements-server.txt",
      "sha256": "sha256:0ccc2b17e9f5e074102926c1e8a733c908886a0a7bc2e0766851aafdeb028bf9",
      "size": 24860,
      "media_type": "text/plain"
    },
    {
      "path": "SHA256SUMS",
      "sha256": "sha256:e29f142fa371be2af70bee5cfcebcaf24eb5c485446cc5ba07cde4db6e967943",
      "size": 481,
      "media_type": "text/plain"
    },
    {
      "path": "build-record.json",
      "sha256": "sha256:610ab2ebbe685ce636605679813d8df9371fa881b51349aefe12aa54d3c31327",
      "size": 20422,
      "media_type": "application/json"
    }
  ],
  "validation": {
    "manifest_schema": "processkit build-record recordVersion 1",
    "mandatory_checks": [
      "source-tree-equals-handover",
      "sha256sums",
      "build-record-digest",
      "artifact-environments-base-and-server",
      "import-processkit-fails-in-runner",
      "acceptance-suite-server-cpython-3.12",
      "acceptance-suite-server-cpython-3.13",
      "acceptance-suite-server-cpython-3.14",
      "acceptance-suite-base-cpython-3.12",
      "server-extra-missing-diagnostic"
    ],
    "conditional_surfaces": [
      {
        "id": "linux-x86_64",
        "disposition": "selected",
        "reason": "release target not run in the container (PK-CLI-016, -018, -045)"
      },
      {
        "id": "macos-x86_64",
        "disposition": "selected",
        "reason": "release target not run in the container (PK-CLI-016, -018, -045)"
      },
      {
        "id": "macos-arm64",
        "disposition": "selected",
        "reason": "release target not run in the container (PK-CLI-016, -018, -045)"
      },
      {
        "id": "linux-arm64",
        "disposition": "skipped",
        "reason": "run in the container; see artifact-verification.md"
      },
      {
        "id": "case-insensitive-filesystem-signals-terminal",
        "disposition": "selected",
        "reason": "PK-CLI-019 and PK-CLI-020; no host test exists yet"
      },
      {
        "id": "signing",
        "disposition": "skipped",
        "reason": "blocked by the owner decision A8-02; nothing is signed"
      },
      {
        "id": "publication",
        "disposition": "skipped",
        "reason": "dry run only; blocked by the owner decision OD-75"
      },
      {
        "id": "windows",
        "disposition": "skipped",
        "reason": "not a release target of v1 (PK-CLI-047)"
      }
    ]
  },
  "metadata": {
    "status": "dry-run handover of a development candidate; not a publication handover",
    "intendedRelease": "1.0.0-beta.1",
    "tagNote": "the tag does not exist and must not be put on this development candidate; the release commit produces a new candidate and a new handover",
    "reportedRelease": "1.0.0-beta.1.dev.0",
    "sourceTree": "14704f2387f0abe1a3252afae7b23dd04ae7b9c8",
    "sourceBranch": "feat/pk1-p8-beta",
    "bundleLocator": "dist/release-evidence/1.0.0b1.dev0/75e761a119ce0a6137fc55e40849a6baa0c66f1a/",
    "buildStartedAt": "2026-11-13T13:57:06Z",
    "buildFinishedAt": "2026-11-13T13:57:27Z",
    "signaturesPresent": false,
    "targetClaims": {
      "tested": [
        "linux-arm64: CPython 3.12, 3.13, 3.14"
      ],
      "untested": [
        "linux-x86_64",
        "macos-x86_64",
        "macos-arm64"
      ],
      "notATarget": [
        "windows"
      ]
    }
  }
}
```

The evidence directory is ignored by Git, and producer and host share
no storage. Export: copy the directory unchanged (for example as one
archive that the operator creates and transports). Import: unpack it
at the bundle locator inside a checkout of the source commit and
revalidate it (section 3, step 2). The host never rebuilds the
artifacts and never compiles.

## 3. What the host does: the platform matrix (WP8-10)

Targets that the container could not run: **x86_64 Linux**, **macOS
x86_64**, **macOS arm64**; on each CPython 3.12, 3.13, and 3.14, base
install and extra `server` (PK-CLI-016, -018, -045). The commands
below are the ones of the container run with the paths made relative.
They were executed on Linux arm64 only; on the other targets they are
unverified.

Network: steps 3 and 4 download the locked dependency wheels from the
package index (digests are enforced by `--require-hashes`) and, when
needed, an interpreter. No step needs a credential. No step installs
a system package, changes the user's `PATH`, or needs elevation.
Prerequisites that the operator supplies: Git 2.47.0 or later, `uv`,
the program `openssl` (used by the test fixtures, not by the product),
and CPython 3.12, 3.13, and a final 3.14 (through `uv` or by path).

1. Check out the source commit and compare the tree.

   ```sh
   git switch --detach 75e761a119ce0a6137fc55e40849a6baa0c66f1a
   git rev-parse 'HEAD^{tree}'
   # must print 14704f2387f0abe1a3252afae7b23dd04ae7b9c8
   git status --short            # must print nothing
   ```

2. Revalidate the imported bundle. Stop on any difference.

   ```sh
   E=dist/release-evidence/1.0.0b1.dev0/75e761a119ce0a6137fc55e40849a6baa0c66f1a
   (cd "$E" && sha256sum -c SHA256SUMS)       # macOS: shasum -a 256 -c SHA256SUMS
   sha256sum "$E/SHA256SUMS" "$E/build-record.json"   # compare with section 2
   ```

3. Create the artifact environments. The helper verifies `SHA256SUMS`
   again, installs the wheel by digest with `requirements-server.txt`
   as constraints, proves that `processkit` resolves into each
   environment, and smokes `version`, `init`, and `validate` with only
   Git on `PATH`.

   ```sh
   W="$PWD/../pk-host-run"       # a new directory outside the checkout
   uv run python -m tools.release.artifact_env \
       --artifacts "$E" --work "$W/envs" \
       --python 3.12 --python 3.13 --python 3.14
   ```

   If `uv` offers only a prerelease of 3.14, pass the path of a final
   3.14 interpreter instead of `3.14` (`docs/release-build.md`,
   "Artifact environments"). The environment directories are then
   named after the interpreter file, for example `py3.14-server`.
   Keep `$W/envs/artifact-envs.json`.

4. Create one runner environment per Python version, without
   `processkit`, with the locked versions of the test tools.

   ```sh
   uv export --frozen --no-emit-project --all-extras --no-hashes \
       -o "$W/dev-constraints.txt"
   for V in 3.12 3.13 3.14; do
     uv venv --python "$V" "$W/runner-$V"
     uv pip install --python "$W/runner-$V/bin/python" \
         -c "$W/dev-constraints.txt" pytest jsonschema pyyaml
   done
   ```

5. Build the minimal `PATH`: a directory with links to `git` and
   `openssl` and nothing else.

   ```sh
   mkdir "$W/tools-path"
   ln -s "$(command -v git)" "$W/tools-path/git"
   ln -s "$(command -v openssl)" "$W/tools-path/openssl"
   ```

   On macOS `/usr/bin/git` is a launcher of the developer tools and may
   not work through a link with an empty environment; link a real Git
   binary (for example of a package manager) and record which.

6. Run the complete acceptance suite against the installed program
   with the extra `server`, once per Python version, **one after
   another** (the server tests are sensitive to load). The working
   directory is outside the checkout; the environment is empty except
   for the named variables; `PYTHONPATH` and `VIRTUAL_ENV` are unset.

   ```sh
   SRC="$PWD"
   for V in 3.12 3.13 3.14; do
     mkdir -p "$W/cwd-$V" "$W/home-$V" "$W/logs"
     ( cd "$W/cwd-$V" &&
       env -i HOME="$W/home-$V" LANG=C.UTF-8 LC_ALL=C.UTF-8 \
           PATH="$W/tools-path" \
           "$W/runner-$V/bin/python" -c "import processkit" ;
       # must fail with ModuleNotFoundError
       env -i HOME="$W/home-$V" LANG=C.UTF-8 LC_ALL=C.UTF-8 \
           PATH="$W/tools-path" \
           PROCESSKIT_TEST_CMD="$W/envs/py$V-server/bin/processkit" \
           "$W/runner-$V/bin/pytest" "$SRC/tests/acceptance" \
           -p no:cacheprovider -q -rfEs \
           --junitxml="$W/logs/server-$V.xml" \
           > "$W/logs/server-$V.log" 2>&1 )
   done
   ```

7. Run the suite once against the base install, without the access
   directory, and show the diagnostic of the missing extra.

   ```sh
   ( cd "$W/cwd-3.12" &&
     env -i HOME="$W/home-3.12" LANG=C.UTF-8 LC_ALL=C.UTF-8 \
         PATH="$W/tools-path" \
         PROCESSKIT_TEST_CMD="$W/envs/py3.12-base/bin/processkit" \
         "$W/runner-3.12/bin/pytest" "$SRC/tests/acceptance" \
         --ignore="$SRC/tests/acceptance/access" \
         -p no:cacheprovider -q -rfEs \
         --junitxml="$W/logs/base-3.12.xml" \
         > "$W/logs/base-3.12.log" 2>&1 ;
     mkdir repo && cd repo &&
     env -i HOME="$W/home-3.12" PATH="$W/tools-path" \
         git init -q -b main . &&
     env -i HOME="$W/home-3.12" PATH="$W/tools-path" \
         "$W/envs/py3.12-base/bin/processkit" init --yes &&
     env -i HOME="$W/home-3.12" PATH="$W/tools-path" \
         "$W/envs/py3.12-base/bin/processkit" \
         mcp serve --http --listen 127.0.0.1:8443 )
   # expected: error: cli.server-extra-missing ..., exit code 3
   # (outside a repository the command reports cli.root-not-found)
   ```

8. Record per run, as `artifact-verification.md` does: operating
   system and version, architecture, interpreter version, the OpenSSL
   version of that interpreter
   (`python -c "import ssl; print(ssl.OPENSSL_VERSION)"`), the versions
   of Git and of the `openssl` program, the filesystem and whether it
   is case-sensitive, counts of passed, failed, and skipped tests, the
   duration, and for every failure the test ID and the first assertion
   line. Do not correct a failure on the host; return it.

9. Platform cases that Linux results do not cover (PK-CLI-019,
   PK-CLI-020), by explicit black-box runs on the target: a
   case-insensitive filesystem (macOS default; on Linux an ext4 or
   tmpfs directory with `casefold`), path handling, file locking, file
   replacement, signals, and terminal behaviour. No test for these
   exists for the host yet; this is open work, and OD-46 is observable
   only there.

10. Further host evidence named by the plan: `processkit fetch` over
    `ssh` and from a real authenticated remote; other Git versions
    from 2.47.0 (OD-35).

11. On macOS, the scratch directory of `fetch` (OD-96). macOS has no
    descriptor paths, so Git reaches the private directory by an
    absolute path; a component that becomes a link while Git runs is
    detected after that Git process, not prevented. Run the unit
    tests of the fetch adapter and the race tests there
    (`tests/unit/adapters/test_git_fetch_pinned.py`, and with
    `-m slow` `tests/unit/cli/test_fetch_race.py`) and record whether
    any file appears outside the repository. Not run anywhere but
    Linux.

12. On every target, the unit suite from the source tree on CPython
    3.12, 3.13, and 3.14. The link resolution of `real_path` differed
    between interpreters before `ad763eb9`; its tests
    (`tests/unit/adapters/test_adapters.py`, `tests/unit/cli/`
    `test_main.py`) are the ones to watch on macOS.

The release build itself stays in the container. If it is ever
repeated elsewhere, it needs the package index and the freeze tags
`spec/<slug>/v1` in the repository (`git fetch --tags`; OD-98). The
host steps above need neither the tags nor a build.

Expected results, from the container on Linux arm64: section 2 of
`artifact-verification.md`.

## 4. Signing

Nothing is signed, and the container may not sign. `security@v1`
(PK-SEC-010, PK-SEC-030, `release_signing`) requires one Sigstore
bundle `<file>.sigstore.json` beside each of the wheel, the source
distribution, the bill of materials, and `SHA256SUMS`, signed keyless
by the identity
`https://github.com/projectious-work/processkit/.github/workflows/release.yml@refs/tags/v<version>`
with the issuer `https://token.actions.githubusercontent.com`. That
workflow does not exist, and `MAINTENANCE.md` says that GitHub Actions
are not used.

The owner decides (A8-02), before any signing:

1. introduce the release workflow identity as `security@v1` states
   (the container may draft the workflow, never run it); or
2. change the identity in `security@v2` (for example a signature made
   on the human-controlled host) and publish that version first; or
3. publish an unsigned beta as a recorded exception to PK-SEC-010 and
   PK-SEC-030, with the statement that no artifact can be
   authenticated.

Signing happens only after the last change to the candidate and after
the owner's authorization. If a covered file changes afterwards, the
handover, the validation, the authorization, and the signatures are
void.

## 5. Tag, release branch, publication, verification

In this order, each step by the operator with the owner's
authorization. None is prepared beyond this list.

1. **Release branch.** `release/v1.0.0-beta.1` from the accepted
   branch; one commit sets the version `1.0.0b1` in `pyproject.toml`
   and the generated release data, finalizes
   `release-notes/v1.0.0-beta.1.md` (status, digests, `Tested
   platforms` with the host rows) and the `CHANGELOG.md` entry with
   its date.
2. **New candidate.** In the container: the release build on that
   commit, the artifact runs of `artifact-verification.md`, and a new
   handover with the new digests. This handover does not carry over.
3. **Host validation** (section 3) on the new candidate, credential
   free, then the release record: approvals, checks, tool versions,
   artifacts, digests, warnings.
4. **Squash merge** to `main` after the owner's approval.
5. **Tag.** The annotated tag `v1.0.0-beta.1` on the squash commit,
   after checking that the tree of the tag equals `source.sourceTree`
   of the build record (the release-branch commit is not reachable
   from `main` after the squash merge).
6. **Signatures**, per the decision of section 4.
7. **Publication** of exactly the files of the finalized handover to
   the fixed destination (GitHub release of the repository; a package
   index only if the owner decides so), marked as a prerelease.
   Retryable: on a retry, compare what exists remotely with the
   handover digests; reuse only what matches; stop on a conflict.
8. **Post-publication verification** from a clean machine with the
   documented installation of `docs/guide/install.md`: download,
   verify the signature (or state the exception), check `SHA256SUMS`,
   install, `processkit version` (the reported `sourceCommit` and
   release), `init`, `validate`.
9. **Records.** The release record with destinations and receipts;
   `roadmap.yaml` status changes in a separate `chore/` pull request.
   Tags and published artifacts are immutable (PK-REL-003); a
   correction is a new version.

## 6. Owner decisions that gate a publication

Full list: [`baseline.md`](baseline.md), sections 5 and 6, and
`plan-review.md`, "Decisions only the product owner can make before a
beta can be published". The ones that gate the steps above:

| Decision | Reference | Gates |
|---|---|---|
| Whether a beta is published, its number, and whether with a stated partial platform matrix | OD-75, A8-06 | everything in section 5 |
| Signing identity, or a recorded exception for an unsigned beta | A8-02, PK-SEC-010, PK-SEC-030 | step 6, step 7 |
| The shared server: a third independent verification round, or written acceptance of the state "corrected, not independently re-verified" | OD-76 | step 1 |
| Proxy fall-through and unreserved `system:` names shipping as documented residuals | OD-55 (V-08, V-09) | step 1 |
| The output schema that validating MCP clients reject (release journey 5) | OD-19 | step 1 |
| Migration statement for the step from `v1.0.0-alpha.5` | OD-69, PK-COMPAT-002 | step 1 (the notes) |
| Acceptance of the interim readings and of the conformance matrix | OD-01 to OD-100 | step 4 |
| Performance: reference host, load model, missed objective under 50 principals | A8-03, OD-56, OD-71 | step 1 (the notes), PK-PERF-001 to -004 |
| Dependencies and platforms: the extra `server`, the Python 3.12 restriction, the Git floor, tested dependency versions | OD-38, OD-39, OD-35, OD-72 | step 1 |
| Triage of the static analysis and the license allow-list | OD-82, OD-83 | step 3 |
| v0.x support during the beta; the documentation site | OD-74, A8-14 | step 7 |
| Deferral authority for the rows that leave PK1-P8 | OD-12, OD-51, OD-52, A8-02, A8-03 | step 4 |
| Squash merge, roadmap status, approval of the release branch, the tag, and the host phase | A8-12 | steps 1, 4, 5 |

## 7. Conformance with the host standard: what is met and what is not

| Requirement of the standard | State |
|---|---|
| Normative security boundary: candidate-controlled data must not select commands, executable paths, environment assignments, or repository coordinates; host tools run with an allow-listed environment, bounded arguments, timeouts, captured output, and exact cleanup; inputs are validated before execution and again before use | **Not met; exception to be recorded by the owner before any host run.** The host steps of section 3 run candidate-controlled code: step 3 runs `uv run python -m tools.release.artifact_env` from the candidate checkout (the candidate's own tooling selects what is installed and run), `uv run` builds an environment from the candidate's `pyproject.toml` and `uv.lock`, and steps 6 and 7 run the candidate's test suite, whose fixtures start `git`, `openssl`, and the installed program. For a platform matrix, running the candidate's tests on the target is the property under test and cannot be removed. What can be kept out of the candidate is the tooling that selects the commands: a host gate program at a fixed location outside the candidate, with the commands of section 3 as its fixed content, does not exist (row "Lifecycle states" below). Until it exists, the operator runs the steps only on a commit he has reviewed, in an account without credentials and without access to release infrastructure, and treats the run as execution of untrusted code. No timeouts and no exact cleanup are enforced by a program; the operator removes `$W` by hand. The container side of the boundary is met: the container received no host shell, socket, credential, or mount |
| Deterministic preparation and every check that can run in the restricted environment stay there | Met for the build, its 23 gates, and the Linux arm64 artifact runs |
| The handover binds version and intended tag, repository and tree, producer and toolchain, every path and digest, the manifest schema version, and the target claims | Met by sections 1 and 2 for a dry run. The intended tag does not exist; the version is a development version |
| Version-bound or relative locator; producer-local paths only as metadata | Met: the locator is relative to the repository root. Scratch paths appear only in `artifact-verification.md` |
| Portable export and import with revalidation | Described (section 2; section 3, step 2). No program does it; the operator copies the directory |
| Target artifacts prepared before the handover; the host does not compile | Met: one pure-Python wheel. The host downloads locked dependency wheels by digest |
| Validation without credentials | Met by design of the steps; not run |
| Lifecycle states, exclusive evidence creation, refusal of run reuse, exact cleanup, manifest finalization, publication journal | **Not met.** No host gate program exists for the v1 package; the alpha tooling under `scripts/` does not apply |
| Bootstrap and executable resolution from fixed locations, allow-listed environment | **Not met** as a program. The steps use `env -i` and a `PATH` of two links; the operator resolves `uv`, `git`, and `openssl` |
| Conformance cases of `host-gated-release-conformance.md` (handover and lifecycle, bootstrap, coverage, vulnerabilities and caches, publication and cleanup, operator presentation, dry run) | **Not run.** Capability adapters do not apply (no container engine). The plan leaves the host gate itself to PK1-P9 (plan section 8); plan review finding 7 asked for the producer-side cases in PK1-P8, and they were not done in this work package |
| Vulnerability results distinguish blockers, warnings, scanner failure, and reviewed exceptions; raw output kept | Met by the build: `logs/` and the gates `advisory-scan-runtime` and `advisory-scan-build` (no finding) |

Next action for the operator: none before the owner answers OD-75.
After a "yes, as a dry run", start with section 3, step 1.
