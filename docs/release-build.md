# Release build of the v1 package

> **Prerelease.** This page describes the build of the v1 Python package
> (`processkit` 1.0.0 beta line). The v0 and alpha release scripts under
> `scripts/` and `release/` do not build it and are not used by it.

`tools/release` builds the wheel and the source distribution in the
development container, checks them, and writes an unsigned evidence
directory. It never signs, tags, publishes, pushes, or contacts release
infrastructure. Those steps belong to the human-controlled host
(section "Host handover").

## Commands

```sh
# source gates only; builds nothing
uv run python -m tools.release.build --check-only

# full build; evidence in dist/release-evidence/<version>/<commit>/
uv run python -m tools.release.build

# clean environments with the built wheel, for artifact tests
uv run python -m tools.release.artifact_env \
    --artifacts dist/release-evidence/<version>/<commit> \
    --work <new directory> --python 3.12 --python 3.13

# tests of the tooling
uv run pytest -q tests/unit/release            # fast, part of the default run
uv run pytest -q -m slow tests/unit/release    # builds on a copy; about 20 s
```

Needs: `uv`, Git, the network (package index and advisory database), a
committed, clean worktree, and the freeze tags `spec/<slug>/v<N>` in the
repository (`git fetch --tags`). The full build needs the package index
before it builds anything: the gate `locked-digests` asks it for the
digest of every locked file. `--check-only` works without the index and
does not run that gate; it still needs the freeze tags. `dist/` is
ignored by Git. The exit code is 0 only when every gate passed. A failed
build leaves no artifact, only `<commit>-failed/build-record.json`. An
existing evidence directory is never overwritten (PK-REL-003).

## What the build does

1. **Source gates.** All run, so one report names every problem.
   `--check-only` ends here. The full build then runs
   `locked-digests`; when a source gate or that gate fails, nothing is
   built.
2. **Export.** `git archive` of `HEAD` into a temporary directory. The
   build never reads the worktree, so an ignored or untracked file
   cannot reach an artifact.
3. **Stamp.** `src/processkit/_stamp.json` with `sourceCommit` and
   `sourceTree` is written into the exported copy only. The source
   distribution carries it, and the wheel is built from the source
   distribution, so both report the same identity. `processkit version`
   of the installed wheel reports `sourceCommit`; a source tree and an
   editable install have no stamp and report forty zeros with a note.
4. **Build.** `uv build --require-hashes --build-constraints
   tools/release/build-constraints.txt` with `SOURCE_DATE_EPOCH` set to
   the commit time and an environment without `PYTHONPATH`,
   `VIRTUAL_ENV`, or index overrides. Steps 2 to 4 run twice, from two
   exports.
5. **Artifact gates**, the bill of materials, the checksums, and the
   build record.

## Gates

| Gate | Check | Requirement |
|---|---|---|
| `clean-tree` | The directory is the root of a Git worktree without modified, staged, or untracked files and without a stamp file. Records commit, tree ID, commit time, `git describe`, and the exact tag if one exists | PK-REL-001 |
| `lock-check` | `uv lock --check` | PK-SEC-031 |
| `immutable-inputs` | Every package in `uv.lock` comes from `https://pypi.org/simple` with SHA-256 digests; no Git, URL, or path source; `[build-system].requires` holds exact pins; the build closure and the tool closure are pinned with digests | PK-SEC-011 |
| `dependency-record` | `docs/dependencies.md` has exactly one row per direct runtime dependency (base and extras) with purpose, license, and review date; the license equals the license review | PK-SEC-011, PK-SEC-031 |
| `license-review` | Every package of the locked runtime closure has a reviewed, allowed license in `tools/release/licenses.json` | PK-SEC-011 |
| `generator-drift` | `tools/generate.py --check` | PK-ARCH-013 |
| `spec-freeze` | Two proofs, both required. Every file listed in a `docs/specs/*/v*/FREEZE.sha256` has its digest. Every frozen version directory `docs/specs/<slug>/v<N>/` equals the version in the tree of its tag `spec/<slug>/v<N>`, which older tags store at `spec/<slug>/v<N>/`: each file by its Git blob ID, and no file that only one side has. A version is frozen when it has a digest file or a tag, so dropping the digest file does not leave the gate. A missing tag fails the gate. Records the commit of each tag | PK-ARCH-013 |
| `version-consistency` | The package version, `_data/release.json`, and `uv.lock` denote one version | PK-OUT-005 |
| `security-policy` | `SECURITY.md` names the private reporting channel; a test names every advisory in `tools/release/advisories.json` | PK-SEC-012 |
| `locked-digests` | Full build only, after the source gates and before anything is built; needs the package index. Asks `https://pypi.org/simple` (JSON form of the simple repository API) for the SHA-256 of every file of every locked project and compares every file of `uv.lock` by name, and every digest of `tools/release/build-constraints.txt` and `tools/release/tools-requirements.txt`. A differing digest, a file that the index does not list, and an index that cannot be read each fail the gate. No file is downloaded | PK-SEC-011 |
| `build` | Both builds finish | PK-REL-001 |
| `reproducible-build` | The two builds are byte-identical | verification standard |
| `artifact-content` | Exactly one `py3-none-any` wheel and one source distribution; every member is on the allow-list and every allowed file is present; no forbidden tree, hidden file, link, key file, or secret pattern; the stamp equals the source identity; name, version, dependencies, and long description of the metadata equal `pyproject.toml` and `docs/package-readme.md`; each artifact is below 2 MiB | PK-CLI-047, PK-PROD-002, PK-OUT-005 |
| `lock-export` | Hashed exports of the lock (`requirements-base.txt`, `requirements-server.txt`) | PK-SEC-011 |
| `scanner-tools` | The pinned scanners install with `--require-hashes` | security standard |
| `advisory-scan-runtime`, `advisory-scan-build` | `pip-audit` on the runtime export and on the build closure. A finding with a fixed version fails; a finding without one warns; a scanner without a report fails | security standard |
| `static-analysis` | `bandit` on the package of the built wheel. High severity fails; medium severity fails unless reviewed in `tools/release/static-analysis-review.json`; low severity is counted | security standard |
| `secret-scan` | `detect-secrets` on both unpacked artifacts (the two entropy plugins are off, because digests are not secrets); any finding fails | security standard |
| `sbom` | CycloneDX 1.6 JSON from `uv.lock`, validated against the CycloneDX schema | PK-REL-001 |
| `installed-artifact` | The wheel installs into an empty environment with the hashed export as constraints; `processkit` resolves into its `site-packages`; `version -o json` reports the commit and the release; `init` and `validate` succeed with only `git` on `PATH` | PK-OUT-005, PK-REL-002 |
| `license-metadata` | The license metadata of every installed distribution equals the reviewed value | PK-SEC-011 |
| `checksums` | `SHA256SUMS` is written and verifies | PK-REL-001 |

## Evidence directory

```text
dist/release-evidence/<version>/<commit>/
  processkit-<version>-py3-none-any.whl
  processkit-<version>.tar.gz
  processkit-<version>.cdx.json     bill of materials
  requirements-base.txt             hashed lock export, base install
  requirements-server.txt           hashed lock export, extra server
  SHA256SUMS                        over the five files above
  build-record.json                 inputs, toolchain, gates, digests
  logs/                             raw scanner and build output
```

`build-record.json` holds the version, `sourceCommit`, `sourceTree`,
the digests of the inputs, the toolchain (`uv`, Git, interpreters,
OpenSSL, build closure, scanners, platform), every gate with its
outcome and evidence, the contract versions that the installed program
reports, and `signatures.present: false` with the reason.

The bill of materials describes the locked runtime closure for every
supported platform, not one installation: each component lists all
locked distribution files with their digests, and components of the
extra `server` have the scope `optional`. CPython, OpenSSL, and Git are
separate components with the role `external-runtime-prerequisite`.

## Allow-lists

The source distribution holds what building the package needs:
`src/processkit`, `pyproject.toml`, `uv.lock`,
`tools/release/build-constraints.txt`, `LICENSE`, `CHANGELOG.md`,
`docs/package-readme.md`, the stamp, `PKG-INFO`, and `.gitignore`
(hatchling adds it and reads it). The wheel holds `processkit/` and its
metadata. The lists are in `pyproject.toml`
(`[tool.hatch.build.targets.*].only-include`) and again in
`tools/release/gates.py`; the gate fails when they differ.

Tests are not in the source distribution. The unit tests need `docs/specs/`,
`ontology/`, `fixtures/`, `examples/`, and `tools/`, and the candidate
is tested from its artifacts with the suite of the repository
(PK-REL-002).

## Pinned inputs and how to update them

| File | Content | Update |
|---|---|---|
| `uv.lock` | runtime and development closure | `uv lock` |
| `tools/release/build-constraints.txt` | closure of the build backend | see below |
| `tools/release/tools-requirements.txt` | closure of the scanners | see below |
| `tools/release/licenses.json` | license review of the runtime closure | by hand, after reading the license of the new version |
| `tools/release/static-analysis-review.json` | reviewed medium findings | by hand, with the reason |
| `tools/release/advisories.json` | published advisories of processkit | by hand, with the regression test |

```sh
cd tools/release
uv pip compile --generate-hashes --universal --python-version 3.12 \
    --no-header build-requirements.in -o build-constraints.txt
uv pip compile --generate-hashes --universal --python-version 3.12 \
    --no-header tools-requirements.in -o tools-requirements.txt
```

The pin in `build-requirements.in` and in `[build-system].requires`
must be equal; the gate `immutable-inputs` checks it. A changed closure
is reviewed like a dependency change.

## Artifact environments

`tools.release.artifact_env` first verifies `SHA256SUMS`. For every
`--python` (a version that `uv` finds, or the path of an interpreter)
and every variant (`base`, `server`) it then:

1. creates an empty virtual environment;
2. installs the wheel by path and digest with `--require-hashes` and
   `requirements-server.txt` as constraints, so the installed versions
   are the locked ones;
3. runs the interpreter without `PYTHONPATH` and `VIRTUAL_ENV` from an
   empty directory and fails unless `processkit` resolves into the
   `site-packages` of that environment, and unless the modules that the
   shared server imports (`cryptography`, `h11`, `jwt`) are present in
   both variants (the MCP SDK, a base dependency, brings them);
4. smokes `version -o json`, `init --yes`, and `validate` with a
   `PATH` that is a directory holding only a link to `git`;
5. prints `PROCESSKIT_TEST_CMD=<environment>/bin/processkit` and
   `PATH=<directory with git>` and writes `artifact-envs.json`.

To run the acceptance suite against one environment, start `pytest` of
a runner environment without `processkit` by its absolute path, with
exactly these two variables set and `PYTHONPATH` and `VIRTUAL_ENV`
unset.

CPython 3.14: `uv` 0.7.22 of the container offers only 3.14.0b4, which
is no evidence. A final 3.14 is obtained with a newer `uv` that only
installs the interpreter, and is passed by path:

```sh
UV_PYTHON_INSTALL_DIR=<directory> \
    uvx --from uv==0.13.7 uv python install --no-bin 3.14
uv run python -m tools.release.artifact_env ... \
    --python <directory>/cpython-3.14.<n>-<platform>/bin/python3.14
```

## Proven in the container, and not

Proven on Linux arm64, for one commit: clean tree, locked and hashed
inputs, reproducible artifacts with the reviewed content, the real
`sourceCommit` in the installed program, checksums, bill of materials,
advisory, static-analysis, secret, and license gates, installation on
CPython 3.12, 3.13, and 3.14.

Not proven here:

- **Signatures** (PK-SEC-010, PK-SEC-030). Nothing is signed. The
  specification requires Sigstore bundles of the release workflow
  identity; whether that workflow is introduced is an open owner
  decision (A8-02 of the PK1-P8 baseline).
- **An exact annotated tag** (PK-REL-001). The build records the commit
  and the tree ID. After the squash merge the release-branch commit is
  no longer reachable from `main`, so the tree ID is the durable
  identity: the tag tree must equal `source.sourceTree` (M-01, owner
  decision whether the artifact also reports the tree ID).
- **A moved freeze tag.** `spec-freeze` trusts the tags of the local
  repository. Who can move a tag there can freeze other content.
- **The index itself.** `locked-digests` compares the committed
  digests with what the package index states at build time; it proves
  that both agree, not that the index is right.
- **Other platforms**: x86_64 Linux and macOS (PK-CLI-016, -018).
- **Publication** and post-publication verification.
- The build environment itself is pinned by digests but is not
  hermetic: it uses the network, the `uv` cache, and the interpreter
  that `uv` provides.

## Host handover

The human-controlled host receives the evidence directory unchanged. It
never compiles and never rebuilds the artifacts. It adds:

| Input from the container | What the host adds |
|---|---|
| wheel, source distribution, bill of materials, `SHA256SUMS` | validation of `SHA256SUMS` and of `build-record.json` against the handover; one Sigstore bundle `<file>.sigstore.json` for each of the four (security@v1 `release_signing`), after the owner decision A8-02 |
| `source.sourceCommit`, `source.sourceTree` | the annotated tag `v<version>` on the squash commit, after checking that the tag tree equals `sourceTree` |
| `requirements-server.txt`, `tools.release.artifact_env` | the artifact run on x86_64 Linux and on macOS (x86_64 and arm64), CPython 3.12 to 3.14, base and `server`; the platform cases of PK-CLI-019 and PK-CLI-020 |
| `build-record.json` (`notProven`) | the release record: approvals, tag, signatures, destinations, receipts |
| — | publication of the release assets and the post-publication verification with the documented installation |

The schema-bound handover document of the host-phase standard is
produced by the evidence work package (WP8-08) from this directory.
